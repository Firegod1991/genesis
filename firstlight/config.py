"""Where Firstlight keeps things, and the few choices a person can make.

Choices come from /etc/firstlight.conf (one KEY=value per line), then from the kernel command line
(firstlight.KEY=value, so a boot menu entry can change them), then from FIRSTLIGHT_KEY in the
environment. The last one said wins.
"""

import os
import re

RUN = os.environ.get("FIRSTLIGHT_RUN", "/run/firstlight")
MOUNT = os.environ.get("FIRSTLIGHT_MOUNT", "/media/genesis")
# The Genesis the stick carries: its code always, and a vault too when the image was built with one.
POCKET = os.environ.get("FIRSTLIGHT_POCKET", "/opt/genesis")
CONF = os.environ.get("FIRSTLIGHT_CONF", "/etc/firstlight.conf")
CMDLINE = os.environ.get("FIRSTLIGHT_CMDLINE", "/proc/cmdline")

# Genesis answers on these when it runs with no Docker (genesis/box.py).
DASHBOARD_PORT, KIWIX_PORT, OLLAMA_PORT = 8080, 8081, 11435

DEFAULTS = {
    "hotspot": "auto",  # auto: when there is no network and there is a WiFi card. on, or off
    "wait": "20",       # seconds to wait for a Genesis drive before the stick's own Genesis starts
    "vault": "",        # a vault to use, by path, before looking on any drive
    "console": "tty1",  # where the console runs
}

_LINE = re.compile(r"^\s*([A-Za-z_][\w]*)\s*=\s*(.*?)\s*$")


def _conf_file(path):
    out = {}
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                if line.lstrip().startswith("#"):
                    continue
                m = _LINE.match(line)
                if m:
                    out[m.group(1).lower()] = m.group(2).strip("\"'")
    except OSError:
        pass
    return out


def _cmdline(path):
    out = {}
    try:
        with open(path, encoding="utf-8") as f:
            words = f.read().split()
    except OSError:
        return out
    for word in words:
        if word.startswith("firstlight."):
            key, _, value = word[len("firstlight."):].partition("=")
            if key:
                out[key.lower()] = value or "1"
    return out


def settings():
    out = dict(DEFAULTS)
    out.update(_conf_file(CONF))
    out.update(_cmdline(CMDLINE))
    for key in list(DEFAULTS) + ["serial"]:
        value = os.environ.get("FIRSTLIGHT_" + key.upper())
        if value is not None:
            out[key] = value
    return out


def number(value, default):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def state_path():
    return os.path.join(RUN, "state.json")
