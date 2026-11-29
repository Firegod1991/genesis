"""Starting and stopping Genesis, the way Genesis starts itself with no Docker: `genesis start`.

Firstlight never reaches inside Genesis. It runs the Genesis program that came with the drive (or the one
the stick carries, when the drive has none) with the drive's vault, so a drive filled and updated on any
machine starts here exactly as it does on a Pi.
"""

import os
import shutil
import socket

from . import config
from .util import run


def environment(extra=None):
    """What Genesis runs with here: its notes about what it started live in Firstlight's own folder,
    so the console, the boot service and `genesis stop` all find the same ones."""
    env = dict(os.environ)
    env.update({"XDG_RUNTIME_DIR": config.RUN, "GENESIS_PORT": str(config.DASHBOARD_PORT),
                "HOME": env.get("HOME") or "/root", "PYTHONUNBUFFERED": "1", "LANG": env.get("LANG") or "C.UTF-8"})
    env.pop("DISPLAY", None)  # no browser to open on this screen: the console is the screen
    env.pop("WAYLAND_DISPLAY", None)
    if extra:
        env.update(extra)
    return env


def command(code, *args):
    shell = shutil.which("sh") or "/bin/sh"
    return [shell, os.path.join(code, "bin", "genesis")] + list(args)


def start(code, vault):
    """Start the dashboard, the book reader and the assistant from this vault. Genesis leaves them
    running and returns. (exit code, what it said)"""
    os.makedirs(config.RUN, exist_ok=True)
    # A drive filled on another kind of machine unpacks this machine's programs on its first start here:
    # minutes from a hard disk, so the wait is long.
    return run(command(code, "start", "--no-browser", "--no-ask", "--vault", vault), timeout=900,
               env=environment())


def stop(code, vault):
    return run(command(code, "stop", "--vault", vault), timeout=60, env=environment())


def hotspot(code, vault, action="start"):
    return run(command(code, "hotspot", action, "--vault", vault), timeout=150, env=environment())


def listening(port, host="127.0.0.1"):
    try:
        with socket.create_connection((host, port), timeout=0.5):
            return True
    except OSError:
        return False


def running():
    """Which parts of Genesis answer right now."""
    return {"dashboard": listening(config.DASHBOARD_PORT), "library": listening(config.KIWIX_PORT),
            "assistant": listening(config.OLLAMA_PORT)}


def hotspot_now():
    """The hotspot Genesis runs right now, as `genesis hotspot` wrote it down, or None."""
    from .util import read_json
    who = os.getuid() if hasattr(os, "getuid") else "box"  # as Genesis names its own folder there
    return read_json(os.path.join(config.RUN, "genesis-%s" % who, "hotspot.json"))
