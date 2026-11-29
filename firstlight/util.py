"""Small things every part of Firstlight uses: JSON on disk, sizes for people, the clock since power on,
and running a program without ever hanging on it."""

import json
import os
import subprocess
import sys
import time


def log(msg):
    """One line to the journal. systemd stamps the time."""
    print(msg, file=sys.stderr, flush=True)


def read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def write_json(path, data):
    """Write whole or not at all: a reader never sees half a file."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, sort_keys=True)
    os.replace(tmp, path)


def human(n):
    """Bytes as people say them: 1.1 TB, 523 MB."""
    if n is None:
        return "?"
    n = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1000 or unit == "TB":
            return ("%.0f %s" if unit in ("B", "KB") or n >= 100 else "%.1f %s") % (n, unit)
        n /= 1000.0
    return "?"


def uptime():
    """Seconds since the kernel started, or None where this system will not say."""
    try:
        with open("/proc/uptime") as f:
            return float(f.read().split()[0])
    except (OSError, ValueError, IndexError):
        return None


def memory():
    """Total and available memory in bytes, or (None, None)."""
    try:
        mem = {}
        with open("/proc/meminfo") as f:
            for line in f:
                key, value = line.split(":", 1)
                mem[key] = int(value.split()[0]) * 1024
        return mem.get("MemTotal"), mem.get("MemAvailable")
    except (OSError, ValueError, IndexError):
        return None, None


def run(cmd, timeout=60, env=None, data=None):
    """Run a program. Returns (exit code, what it printed). A program that is missing or hangs is an
    exit code too, never an exception: nothing at boot may stop on one stuck disk."""
    try:
        done = subprocess.run(cmd, input=data, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                              encoding="utf-8", errors="replace", timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        return 124, "%s did not finish in %d s" % (os.path.basename(cmd[0]), timeout)
    except OSError as e:
        return 127, str(e)
    return done.returncode, (done.stdout or "").strip()


class Clock:
    """Seconds since a start, for saying how long things took."""

    def __init__(self):
        self.start = time.monotonic()

    def __call__(self):
        return time.monotonic() - self.start
