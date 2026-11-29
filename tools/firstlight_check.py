#!/usr/bin/env python3
"""Start Firstlight in a virtual PC, the way a person starts a real one, and use it.

    python3 tools/firstlight_check.py --iso dist/firstlight-amd64.iso --drive drive.img [--uefi] [--secure-boot]
    python3 tools/firstlight_check.py --iso dist/firstlight-amd64-pocket.iso --find water
    python3 tools/firstlight_check.py --make-drive DIR --drive drive.img

The image goes in as a USB stick and the Genesis drive as a second USB disk, with no network at all. The check
picks the serial line entry from the boot menu, waits for the console, asks a question, opens /drive and powers
off from the console. It fails when the drive is not found, Genesis does not come up, the answer is empty or
names no source, or the machine does not power off cleanly. Everything the screen showed is kept in a transcript.
A virtual PC whose firmware never shows the boot menu is switched off and started again, three starts in all.
With no --drive the stick's own Genesis has to start instead. The drive image is never changed: what Genesis
writes while the check runs goes to a scratch copy.

--make-drive turns a folder holding genesis/ and vault/ into an ext4 disk image with no root and no mounting.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import threading
import time

ANSI = re.compile(r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b[@-Z\\-_]")
OVMF = ("/usr/share/OVMF/OVMF_CODE_4M.fd", "/usr/share/OVMF/OVMF_VARS_4M.fd")
OVMF_SB = ("/usr/share/OVMF/OVMF_CODE_4M.secboot.fd", "/usr/share/OVMF/OVMF_VARS_4M.ms.fd")
# A virtual PC's firmware now and then never gets as far as the stick: nothing on the screen at all, or the stick's
# boot program read wrong. A person switches it off and on again, and so does the check, this many times in all.
STARTS = 3


def make_drive(folder, image, label="My Passport"):
    used = int(subprocess.check_output(["du", "-sb", folder]).split()[0])
    size = int(used * 1.15) + 512 * 1024 * 1024
    if os.path.exists(image):
        os.remove(image)
    with open(image, "wb") as f:
        f.truncate(size)
    subprocess.check_call(["mkfs.ext4", "-q", "-F", "-L", label, "-d", folder, image])
    print("drive image %s: %.1f GB, from %s" % (image, size / 1e9, folder))


class Machine:
    def __init__(self, cmd, transcript):
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.raw, self.lock = b"", threading.Lock()
        self.transcript = open(transcript, "wb")
        self.pump = threading.Thread(target=self._pump, daemon=True)
        self.pump.start()

    def _pump(self):
        while True:
            data = self.proc.stdout.read1(65536)
            if not data:
                return
            with self.lock:
                self.raw += data
            self.transcript.write(data)
            self.transcript.flush()

    def text(self):
        """What a person would read: escape codes gone, and of every line rewritten in place (a spinner, a line
        being typed), only what was written last."""
        with self.lock:
            plain = ANSI.sub("", self.raw.decode("utf-8", "replace"))
        return "\n".join(line.rstrip("\r").rsplit("\r", 1)[-1] for line in plain.split("\n"))

    def wait_for(self, pattern, timeout, after=0):
        """Wait until the screen shows the pattern after a point. Returns where it ends."""
        until = time.monotonic() + timeout
        rx = re.compile(pattern)
        while time.monotonic() < until:
            m = rx.search(self.text(), after)
            if m:
                return m.end()
            if self.proc.poll() is not None:
                raise SystemExit("FAIL: the machine stopped while waiting for %r" % pattern)
            time.sleep(0.5)
        raise SystemExit("FAIL: waited %d s for %r. The screen ended with:\n%s" % (timeout, pattern, self.text()[-3000:]))

    def shows(self, pattern, timeout):
        """True once the screen shows the pattern; False when the time runs out or the machine stops first."""
        until, rx = time.monotonic() + timeout, re.compile(pattern)
        while time.monotonic() < until and self.proc.poll() is None:
            if rx.search(self.text()):
                return True
            time.sleep(0.5)
        return bool(rx.search(self.text()))

    def off(self):
        """Switched off at the wall."""
        if self.proc.poll() is None:
            self.proc.kill()
        self.proc.wait()
        self.pump.join(5)
        self.transcript.close()

    def type(self, text, slow=0.05):
        for ch in text:
            self.proc.stdin.write(ch.encode("utf-8"))
            self.proc.stdin.flush()
            time.sleep(slow)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--iso")
    ap.add_argument("--drive")
    ap.add_argument("--make-drive", metavar="DIR")
    ap.add_argument("--uefi", action="store_true")
    ap.add_argument("--secure-boot", action="store_true")
    ap.add_argument("--memory", default="4096")
    ap.add_argument("--question", default="How do I make water safe to drink?", help="empty: ask nothing")
    ap.add_argument("--find", help="words for /find, which needs no assistant")
    ap.add_argument("--timeout", type=int, default=1800, help="seconds for the slowest step, for a machine with no KVM")
    ap.add_argument("--menu-wait", type=int, help="seconds to wait for the boot menu before starting again "
                                                   "(default 120 with KVM, 600 without)")
    ap.add_argument("--transcript", default="firstlight-screen.txt")
    args = ap.parse_args()
    if args.make_drive:
        if not args.drive:
            ap.error("--make-drive needs --drive, the image to write")
        return make_drive(args.make_drive, args.drive)
    if not args.iso:
        ap.error("--iso is needed to start the machine")

    kvm = os.access("/dev/kvm", os.R_OK | os.W_OK)
    cmd = ["qemu-system-x86_64", "-machine", "q35" + (",smm=on" if args.secure_boot else ""),
           "-m", args.memory, "-smp", "2", "-cpu", "host" if kvm else "max", "-display", "none", "-monitor", "none",
           "-serial", "stdio", "-nic", "none", "-device", "qemu-xhci",
           "-drive", "if=none,id=stick,format=raw,readonly=on,file=" + args.iso,
           "-device", "usb-storage,drive=stick,bootindex=0"] + (["-enable-kvm"] if kvm else [])
    if args.drive:
        cmd += ["-drive", "if=none,id=passport,format=raw,snapshot=on,file=" + args.drive,
                "-device", "usb-storage,drive=passport"]
    varsfile = own = None
    if args.uefi or args.secure_boot:
        code, varsfile = OVMF_SB if args.secure_boot else OVMF
        own = os.path.abspath(args.transcript) + ".vars.fd"
        shutil.copy(varsfile, own)
        cmd += ["-drive", "if=pflash,format=raw,unit=0,readonly=on,file=" + code,
                "-drive", "if=pflash,format=raw,unit=1,file=" + own]
        if args.secure_boot:
            cmd += ["-global", "driver=cfi.pflash01,property=secure,value=on"]
    how = "Secure Boot" if args.secure_boot else ("UEFI" if args.uefi else "BIOS")
    print("starting a virtual PC (%s, %s): %s" % (how, "KVM" if kvm else "no KVM, slow", " ".join(cmd)), flush=True)
    began = time.monotonic()
    m = Machine(cmd, args.transcript)
    try:
        for start in range(1, STARTS + 1):
            if m.shows(r"start Genesis", args.menu_wait or (120 if kvm else 600)):
                break
            screen = m.text()[-3000:]
            if start == STARTS:
                raise SystemExit("FAIL: no boot menu in %d starts. The screen ended with:\n%s" % (STARTS, screen))
            print("no boot menu after %.0f s, the screen ended with %r: switched off and started again (%d of %d)"
                  % (time.monotonic() - began, screen[-200:], start + 1, STARTS), flush=True)
            m.off()
            if varsfile:  # the firmware's settings as they came, too
                shutil.copy(varsfile, own)
            m = Machine(cmd, args.transcript)
        m.type("s")
        print("boot menu: picked the serial line entry after %.0f s" % (time.monotonic() - began), flush=True)
        at = m.wait_for(r"Let there be light", args.timeout)
        print("console on the screen after %.0f s" % (time.monotonic() - began), flush=True)
        if args.drive:
            at = m.wait_for(r"Found [^\n]*: \d+ books?\b", args.timeout, at)
        else:
            at = m.wait_for(r"the Genesis this stick carries starts", args.timeout, at)
        at = m.wait_for(r"(Ready|Up) [\d.]+ s after|Genesis is up", args.timeout, at)
        at = m.wait_for(r"ask \S ", args.timeout, at)
        up = time.monotonic() - began
        print("Genesis up and the console asking after %.0f s" % up, flush=True)
        time.sleep(2)
        end = at
        if args.find:
            m.type("/find %s\r" % args.find)
            end = m.wait_for(r"/read and a number opens one|Nothing in the books matched", args.timeout, at)
            found = m.text()[at:end]
            print("/find %s:\n%s" % (args.find, "\n".join("    " + line for line in found.strip().splitlines())), flush=True)
            if not re.search(r"\n\s+1  \S", found):
                raise SystemExit("FAIL: /find %s found nothing" % args.find)
            at = end = m.wait_for(r"ask \S ", 120, end)
        if args.question:
            m.type(args.question + "\r")
            end = m.wait_for(r"s in all", args.timeout, at)
            answer = m.text()[at:end]
            print("asked: %s\n%s" % (args.question, "\n".join("    " + line for line in answer.strip().splitlines())),
                  flush=True)
            # The list of sources under the answer, not the answer's own words, which may name the library too.
            head = re.search(r"From the library\s+\(/read", answer)
            if not head:
                raise SystemExit("FAIL: the answer named no source from the library")
            words = answer[:head.start()].split(args.question, 1)[-1]
            if len(re.findall(r"[A-Za-z]{3,}", words)) < 5:
                raise SystemExit("FAIL: the answer was empty")
        if end != at:
            at = m.wait_for(r"ask \S ", 120, end)
        m.type("/drive\r")
        at = m.wait_for(r"Vault +\S+", 120, at)
        at = m.wait_for(r"ask \S ", 120, at)
        m.type("/off\r")
        m.wait_for(r"y or n", 120, at)
        m.type("y")
        m.proc.wait(timeout=300)
        print("powered off from the console after %.0f s in all, exit code %d" % (time.monotonic() - began,
                                                                                  m.proc.returncode), flush=True)
        if m.proc.returncode != 0:
            raise SystemExit("FAIL: the machine did not power off cleanly")
    finally:
        if m.proc.poll() is None:
            m.proc.kill()
    print("PASS: %s start, %s, Genesis up in %.0f s,%s%s clean power off" % (
        how, "drive found" if args.drive else "the stick's own Genesis", up, " searched," if args.find else "",
        " answered from the library," if args.question else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
