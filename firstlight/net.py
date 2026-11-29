"""The network: whether there is one, the addresses phones reach this box on, and joining a WiFi.

Making the box a WiFi network of its own is Genesis's job (`genesis hotspot`); this only decides when.
"""

import ipaddress
import os
import re
import shutil
import socket

from .util import run


def online():
    """True when there is a way out: a default route that is up."""
    try:
        with open("/proc/net/route") as f:
            next(f, None)
            for line in f:
                fields = line.split()
                if len(fields) > 3 and fields[1] == "00000000" and int(fields[3], 16) & 1:
                    return True
    except (OSError, ValueError):
        pass
    return False


def wifi_devices():
    base = "/sys/class/net"
    try:
        names = sorted(os.listdir(base))
    except OSError:
        return []
    return [n for n in names if os.path.isdir(os.path.join(base, n, "wireless"))
            or os.path.exists(os.path.join(base, n, "phy80211"))]


def _usable(ip):
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return a.version == 4 and not (a.is_loopback or a.is_link_local or a.is_unspecified or a.is_multicast)


def addresses():
    """This machine's IPv4 addresses that other machines can reach, private ones first."""
    found = []
    code, out = run(["ip", "-4", "-o", "addr", "show", "scope", "global"], timeout=5)
    if code == 0:
        found += re.findall(r"\binet (\d+\.\d+\.\d+\.\d+)/", out)
    for probe in ("10.255.255.255", "192.168.255.255", "172.31.255.255"):
        try:  # the address the machine would leave by: nothing is sent
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect((probe, 9))
                found.append(s.getsockname()[0])
        except OSError:
            pass
    seen, out = set(), []
    for ip in found:
        if _usable(ip) and ip not in seen:
            seen.add(ip)
            out.append(ip)
    return sorted(out, key=lambda ip: not ipaddress.ip_address(ip).is_private)


def links(port, first=None):
    found = addresses()
    if first:
        found = [first] + [ip for ip in found if ip != first]
    return ["http://%s%s/" % (ip, "" if port == 80 else ":%d" % port) for ip in found]


def _fields(line):
    """nmcli's terse lines: fields split on colons, with a colon inside a field written as \\:."""
    out, cur, esc = [], "", False
    for ch in line:
        if esc:
            cur, esc = cur + ch, False
        elif ch == "\\":
            esc = True
        elif ch == ":":
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return out


def wifi_networks():
    """The WiFi networks in reach, strongest first: (name, signal, secured, in use)."""
    nmcli = shutil.which("nmcli")
    if not nmcli:
        return []
    code, out = run([nmcli, "-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "device", "wifi", "list", "--rescan", "yes"],
                    timeout=40)
    if code != 0:
        return []
    best = {}
    for line in out.splitlines():
        parts = _fields(line)
        if len(parts) < 4 or not parts[1]:
            continue
        try:
            signal = int(parts[2] or 0)
        except ValueError:
            signal = 0
        name = parts[1]
        if name not in best or signal > best[name][1]:
            best[name] = (name, signal, bool(parts[3].strip() and parts[3].strip() != "--"), parts[0].strip() == "*")
    return sorted(best.values(), key=lambda n: -n[1])


def wifi_join(name, password=None):
    nmcli = shutil.which("nmcli")
    if not nmcli:
        return 127, "NetworkManager is not installed"
    cmd = [nmcli, "device", "wifi", "connect", name] + (["password", password] if password else [])
    return run(cmd, timeout=60)
