"""The boot service: find the Genesis drive, start Genesis from it, keep it running, make the box a WiFi
network when there is no other, and let go of the drive cleanly when the machine powers off.

Everything it learns goes into state.json in Firstlight's run folder. The console reads that file and
never has to ask.
"""

import os
import signal
import time

from . import box, config, drives, net
from .util import log, read_json, uptime, write_json

LOOK_EVERY = 2        # seconds between looks at the disks while there is no drive
CHECK_EVERY = 10      # seconds between checks that every part of Genesis still answers
NET_GRACE = 25        # seconds with no network before the box becomes a WiFi network of its own
HOTSPOT_RETRY = 300   # seconds before trying the hotspot again after it failed


def wishes():
    """What the person at the console asked for, which the service honors over its own choices."""
    return read_json(os.path.join(config.RUN, "wish.json"), {}) or {}


class State:
    """state.json: what is happening now, and the last few things that happened, numbered."""

    def __init__(self, path):
        self.path = path
        old = read_json(path, {}) or {}
        self.data = {"phase": "looking", "mode": None, "drive": None, "genesis": {}, "network": {},
                     "boot": {"service_at": uptime()}, "events": [], "seq": int(old.get("seq") or 0),
                     "pid": os.getpid()}
        self.save()

    def save(self):
        write_json(self.path, self.data)

    def set(self, **changes):
        self.data.update(changes)
        self.save()

    def event(self, text, kind="info"):
        self.data["seq"] += 1
        entry = {"n": self.data["seq"], "t": round(uptime() or 0, 1), "text": text, "kind": kind}
        self.data["events"] = (self.data["events"] + [entry])[-40:]
        log(text)
        self.save()


def _fingerprint():
    """What disks there are, so the disks are looked through again only when one comes or goes."""
    return tuple(sorted((d.name, d.fstype or "", d.size or 0) for d in drives.disks()))


def _said(text):
    """The lines of `genesis start` worth showing: what it started and what it could not."""
    keep = [line.strip() for line in (text or "").splitlines()
            if line.strip().startswith(("started", "not started", "unpacked", "Genesis is up", "another program",
                                        "the book list", "could not"))]
    return keep[-12:]


class Supervisor:
    def __init__(self, settings=None):
        self.settings = settings or config.settings()
        os.makedirs(config.RUN, exist_ok=True)
        self.state = State(config.state_path())
        self.probe_dir = os.path.join(config.RUN, "probe")
        self.current, self.code, self.parts = None, None, {}
        self.stopping, self.print_ = False, None
        self.offline_since, self.hotspot_failed_at = None, None
        self.last_check = 0.0

    # ---------------------------------------------------------------- the loop

    def quit(self, *_):
        self.stopping = True

    def run(self):
        signal.signal(signal.SIGTERM, self.quit)
        signal.signal(signal.SIGINT, self.quit)
        os.makedirs(self.probe_dir, exist_ok=True)
        began = time.monotonic()
        wait = config.number(self.settings.get("wait"), 20)
        self.state.event("Looking for the Genesis drive")
        named = self.settings.get("vault")
        if named:
            found = drives.vault_at(named)
            if found:
                self.use(found)
            else:
                self.state.event("No vault at %s, the folder named in the settings. Looking on the disks" % named, "warn")
        while not self.stopping:
            try:
                self.step(began, wait)
            except Exception as e:  # the service keeps going: one bad disk or one odd answer is never the end
                self.state.event("Something went wrong and was put aside: %s: %s" % (type(e).__name__, e), "error")
                time.sleep(LOOK_EVERY)
            self._sleep(LOOK_EVERY)
        self.shutdown()
        return 0

    def _sleep(self, seconds):
        end = time.monotonic() + seconds
        while not self.stopping and time.monotonic() < end:
            time.sleep(0.2)

    def step(self, began, wait):
        if self.current is None or self.current.pocket:
            print_ = _fingerprint()
            if print_ != self.print_:
                self.print_ = print_
                found = drives.best(drives.scan(self.probe_dir))
                if found:
                    if self.current is not None:  # a drive came while the stick's own Genesis ran
                        self.state.event("A Genesis drive came: moving to it")
                        self.release()
                    self.use(found)
            if self.current is None and time.monotonic() - began >= wait:
                if self.state.data.get("phase") != "waiting":
                    carried = drives.pocket(config.POCKET)
                    if carried:
                        self.state.event("No Genesis drive found, so the Genesis this stick carries starts")
                        self.use(carried)
                    else:
                        self.state.set(phase="waiting", mode=None)
                        self.state.event("No Genesis drive yet. Plug it in at any time: it is picked up by itself", "warn")
        elif not drives.still_there(self.current):
            self.state.event("The Genesis drive went away. Plug it back in to go on", "warn")
            self.release(gone=True)
            self.print_ = None
        elif time.monotonic() - self.last_check >= CHECK_EVERY:
            self.last_check = time.monotonic()
            self.keep_running()
        self.network()

    # ---------------------------------------------------------------- a drive

    def use(self, found):
        try:
            if found.probe:
                found = drives.attach(found, config.MOUNT)
        except OSError as e:
            self.state.event(str(e), "error")
            return
        code = found.code if drives.is_code(found.code) else (config.POCKET if drives.is_code(config.POCKET) else None)
        mode = "pocket" if found.pocket else "drive"
        self.state.set(phase="starting", mode=mode, drive=found.as_dict(),
                       genesis={"code": code, "vault": found.vault, "own_code": bool(found.code)})
        if not found.pocket:
            self.state.event("Found %s" % found.describe())
            if not found.rw:
                self.state.event("The drive opened read only, so notes and downloads cannot be kept on it. "
                                 "It was probably not shut down cleanly: let a Pi or Linux PC check it", "warn")
        if not code:
            self.state.set(phase="error")
            self.state.event("This drive holds a vault but no Genesis program, and the stick carries none", "error")
            self.current = found
            return
        if not found.code and not found.pocket:
            self.state.event("The drive has no Genesis program of its own: the one on the stick runs it")
        self.current, self.code = found, code
        self.state.event("Starting the library, the maps and the assistant")
        rc, said = box.start(code, found.vault)
        try:
            with open(os.path.join(config.RUN, "genesis-start.log"), "a", encoding="utf-8") as f:
                f.write(said + "\n")
        except OSError:
            pass
        self.parts = box.running()
        genesis = dict(self.state.data.get("genesis") or {})
        genesis.update({"said": _said(said), "parts": self.parts, "exit": rc})
        if self.parts.get("dashboard"):
            at = uptime()
            boot = dict(self.state.data.get("boot") or {})
            boot.setdefault("ready_at", at)
            self.state.set(phase="ready", genesis=genesis, boot=boot)
            self.state.event("Genesis is up%s" % (" %.1f s after power on" % at if at else ""), "ok")
        else:
            self.state.set(phase="error", genesis=genesis)
            self.state.event("Genesis did not start. What it said is in %s"
                             % os.path.join(config.RUN, "genesis-start.log"), "error")
        self.last_check = time.monotonic()

    def keep_running(self):
        """Start again any part that was running and stopped. Genesis start leaves alone what still runs."""
        now = box.running()
        dropped = [name for name, up in self.parts.items() if up and not now.get(name)]
        if not dropped or not self.code:
            return
        self.state.event("The %s stopped: starting it again" % " and the ".join(dropped), "warn")
        box.start(self.code, self.current.vault)
        self.parts = box.running()
        genesis = dict(self.state.data.get("genesis") or {})
        genesis["parts"] = self.parts
        self.state.set(genesis=genesis)

    def release(self, gone=False):
        """Stop Genesis and let go of the drive: every program off it first, so nothing holds a file open."""
        if self.current and self.code:
            box.stop(self.code, self.current.vault)
            for _ in range(60):
                if not any(box.running().values()):
                    break
                time.sleep(0.25)
        if self.current and not self.current.pocket and os.path.ismount(config.MOUNT):
            drives.unmount(config.MOUNT, lazy=True)
        self.current, self.code, self.parts = None, None, {}
        self.state.set(phase="looking", mode=None, drive=None, genesis={})

    # ---------------------------------------------------------------- the network

    def network(self):
        spot, online, wifi = box.hotspot_now(), net.online(), net.wifi_devices()
        self.state.data["network"] = {"online": online, "wifi": wifi, "hotspot": spot, "addresses": net.addresses()}
        self.state.save()
        if self.state.data.get("phase") != "ready" or not self.code or spot:
            self.offline_since = None
            return
        choice = (wishes().get("hotspot") or self.settings.get("hotspot") or "auto").lower()
        if choice == "off" or not wifi:
            return
        if online and choice != "on":
            self.offline_since = None
            return
        self.offline_since = self.offline_since or time.monotonic()
        waited = time.monotonic() - self.offline_since
        if choice == "auto" and waited < NET_GRACE:
            return
        if self.hotspot_failed_at and time.monotonic() - self.hotspot_failed_at < HOTSPOT_RETRY:
            return
        self.state.event("No network here, so this box becomes one: starting the WiFi hotspot")
        rc, said = box.hotspot(self.code, self.current.vault, "start")
        spot = box.hotspot_now()
        if rc == 0 and spot:
            self.hotspot_failed_at = None
            self.state.data["network"]["hotspot"] = spot
            self.state.event("WiFi %s is on, password %s. Phones that join it open Genesis by themselves"
                             % (spot.get("name"), spot.get("password")), "ok")
        else:
            self.hotspot_failed_at = time.monotonic()
            last = (said or "").strip().splitlines()[-1:] or ["no reason given"]
            self.state.event("The hotspot did not start: %s" % last[0], "warn")

    # ---------------------------------------------------------------- power off

    def shutdown(self):
        self.state.set(phase="stopping")
        self.state.event("Stopping Genesis and letting go of the drive")
        try:
            self.release()
        finally:
            for name in os.listdir(self.probe_dir) if os.path.isdir(self.probe_dir) else []:
                where = os.path.join(self.probe_dir, name)
                if os.path.ismount(where):
                    drives.unmount(where, lazy=True)
            self.state.set(phase="stopped")


def main():
    return Supervisor().run()


def down():
    """Stop Genesis and unmount the drive, for a person at a shell. The service does this itself at power off."""
    state = read_json(config.state_path(), {}) or {}
    genesis = state.get("genesis") or {}
    if genesis.get("code") and genesis.get("vault"):
        box.stop(genesis["code"], genesis["vault"])
    if os.path.ismount(config.MOUNT):
        drives.unmount(config.MOUNT, lazy=True)
    write_json(os.path.join(config.RUN, "state.json"), dict(state, phase="stopped"))
    return 0
