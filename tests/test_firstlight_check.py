"""The check that starts Firstlight in a virtual PC: a start whose firmware never shows the boot menu is switched
off and tried again, and three such starts fail the check. QEMU is stood in for by a script that goes silent on
its first starts, then behaves like Firstlight."""

import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECK = os.path.join(ROOT, "tools", "firstlight_check.py")

FAKE_QEMU = textwrap.dedent('''\
    import os, sys, time
    here = os.path.dirname(os.path.abspath(__file__))
    starts = os.path.join(here, "starts")
    n = (int(open(starts).read()) if os.path.exists(starts) else 0) + 1
    open(starts, "w").write(str(n))

    def say(text):
        os.write(1, text.encode("utf-8"))

    def line():
        got = b""
        while not got.endswith(b"\\r"):
            c = os.read(0, 1)
            if not c:
                sys.exit(1)
            got += c
        return got[:-1].decode("utf-8")

    if n < int(os.environ["FAKE_GOOD_START"]):
        say("BdsDxe: loading Boot0002\\r\\n")
        time.sleep(600)
    say("GNU GRUB\\r\\n  Firstlight: start Genesis\\r\\n")
    if os.read(0, 1) != b"s":
        sys.exit(1)
    say("And God said, Let there be light\\r\\n  Found My Passport (sdb, ext4, 1.0 GB): 1 book, 1 model\\r\\n"
        "  Genesis is up 1.0 s after power on\\r\\n\\r\\nask > ")
    line()
    say("\\r\\n  Bring the water to a rolling boil for one full minute, then let it cool.\\r\\n\\r\\n"
        "  From the library  (/read and a number opens one)\\r\\n   1  Water\\r\\n  fake model, 1 s in all\\r\\n\\r\\nask > ")
    if line() != "/drive":
        sys.exit(1)
    say("\\r\\n  Vault     /media/x/vault\\r\\n\\r\\nask > ")
    if line() != "/off":
        sys.exit(1)
    say("\\r\\n  Powering off now? Genesis stops and the drive is let go first. y or n: ")
    sys.exit(0 if os.read(0, 1) == b"y" else 1)
''')


@unittest.skipIf(os.name == "nt", "the stand in for QEMU is a script a POSIX system runs by name")
class StartingAgain(unittest.TestCase):
    def setUp(self):
        self.bin = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.bin, ignore_errors=True)
        qemu = os.path.join(self.bin, "qemu-system-x86_64")
        with open(qemu, "w") as f:
            f.write("#!%s\n%s" % (sys.executable, FAKE_QEMU))
        os.chmod(qemu, 0o755)

    def check(self, good_start):
        env = dict(os.environ, PATH=self.bin + os.pathsep + os.environ.get("PATH", ""), FAKE_GOOD_START=str(good_start))
        done = subprocess.run([sys.executable, CHECK, "--iso", "stick.iso", "--drive", "drive.img", "--menu-wait", "2",
                               "--timeout", "30", "--transcript", os.path.join(self.bin, "screen.txt")],
                              env=env, capture_output=True, text=True, timeout=120)
        with open(os.path.join(self.bin, "starts")) as f:
            return done.returncode, done.stdout + done.stderr, int(f.read())

    def test_a_start_that_never_shows_the_menu_is_switched_off_and_tried_again(self):
        code, said, starts = self.check(good_start=3)
        self.assertEqual((code, starts), (0, 3), said)
        self.assertIn("switched off and started again (2 of 3)", said)
        self.assertIn("switched off and started again (3 of 3)", said)
        self.assertIn("PASS: BIOS start, drive found", said)

    def test_three_starts_with_no_menu_fail_the_check(self):
        code, said, starts = self.check(good_start=99)
        self.assertEqual((code != 0, starts), (True, 3), said)
        self.assertIn("FAIL: no boot menu in 3 starts", said)
        self.assertIn("BdsDxe: loading Boot0002", said)


if __name__ == "__main__":
    unittest.main()
