"""firstlight: the command line.

  firstlight console              the console on this screen
  firstlight console --at URL     the console, for a Genesis on another machine
  firstlight ask "a question"     one answer from the books, printed, and done
  firstlight drives               the Genesis drives this machine sees (only reads)
  firstlight status               what the boot service knows
  firstlight up                   the boot service itself (systemd starts it)
  firstlight down                 stop Genesis and let go of the drive
"""

import argparse
import json
import os
import sys
import tempfile

from . import __version__, config


def cmd_drives(_):
    from . import drives
    if hasattr(os, "geteuid") and os.geteuid() != 0:
        print("Looking only where the system already mounted something. As root every disk is looked at.")
    probe = tempfile.mkdtemp(prefix="firstlight-probe-")
    try:
        found = drives.scan(probe)
        seen = drives.candidates()
        print("Disks looked at: %d" % len(seen))
        for d in seen:
            print("  %s" % d.describe())
        if not found:
            print("No Genesis on any of them.")
            return 1
        print("Genesis found:")
        best = drives.best(found)
        for f in found:
            print("  %s %s\n      vault %s\n      program %s" % ("*" if f is best else " ", f.describe(),
                                                                os.path.relpath(f.vault, f.probe) if f.probe else f.vault,
                                                                "on the drive" if f.code else "none: the stick's runs it"))
        return 0
    finally:
        for name in os.listdir(probe):
            drives.unmount(os.path.join(probe, name))
        try:
            os.rmdir(probe)
        except OSError:
            pass


def cmd_status(args):
    from .util import read_json
    st = read_json(config.state_path())
    if not st:
        print("The boot service has not written anything to %s." % config.state_path())
        return 1
    if args.json:
        print(json.dumps(st, indent=1, sort_keys=True))
        return 0
    drive = st.get("drive") or {}
    print("phase %s, %s" % (st.get("phase"), {"drive": "Genesis from a drive", "pocket": "the stick's own Genesis"}
                                                .get(st.get("mode"), "no Genesis running")))
    if drive:
        print("drive %s" % drive.get("describe"))
    for e in (st.get("events") or [])[-12:]:
        print("  %6.1f s  %s" % (e.get("t") or 0, e.get("text")))
    return 0


def build_parser():
    ap = argparse.ArgumentParser(prog="firstlight", description="Power on any machine, and Genesis is there.")
    ap.add_argument("--version", action="version", version="firstlight " + __version__)
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("console", help="the console on this screen")
    p.add_argument("--at", help="a Genesis on another machine, such as http://192.168.1.50:8080")
    p = sub.add_parser("ask", help="one answer from the books, printed")
    p.add_argument("--at", help="a Genesis on another machine")
    p.add_argument("question", nargs="+")
    sub.add_parser("drives", help="the Genesis drives this machine sees")
    p = sub.add_parser("status", help="what the boot service knows")
    p.add_argument("--json", action="store_true")
    sub.add_parser("up", help="the boot service (systemd starts it)")
    sub.add_parser("down", help="stop Genesis and let go of the drive")
    return ap


def _term():
    """The kind of terminal, when whatever started the console did not say: the Linux console or a serial line."""
    if os.environ.get("TERM"):
        return
    try:
        name = os.ttyname(0)
    except (OSError, AttributeError):  # not a terminal, or Windows, which names none
        return
    os.environ["TERM"] = "linux" if name.startswith("/dev/tty") and name[8:].isdigit() else "vt220"


def main(argv=None):
    args = build_parser().parse_args(argv)
    _term()
    if args.cmd in (None, "console"):
        from .console import main as console
        return console(getattr(args, "at", None))
    if args.cmd == "ask":
        from .console import main as console
        return console(args.at, " ".join(args.question))
    if args.cmd == "up":
        from .up import main as up
        return up()
    if args.cmd == "down":
        from .up import down
        return down()
    return {"drives": cmd_drives, "status": cmd_status}[args.cmd](args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
