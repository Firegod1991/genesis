#!/usr/bin/env python3
"""Genesis dashboard: one small web server, standard library only.

Serves the pages, the offline maps (with HTTP range requests, which PMTiles
needs), the manuals with their covers, the scripture library, phone apps and
programs, and a JSON API: services, system health, what is on the drive, the
survival layers, search across the library, ways along the roads of the map,
and the local assistant. It reads the vault and writes three things only: the
notes people keep on the box, Genesis's own guides, put on the shelves when it
starts, and the downloads someone at the box itself asks for. The safe is never
opened from here: this server says whether one exists, and nothing more.
"""

import http.client
import ipaddress
import json
import mimetypes
import os
import re
import shutil
import socket
import sys
import threading
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, unquote, urlencode, urlsplit

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from genesis import __version__, appicons, catalog, guides, hotspot, maps, phone, picker, pmtiles, poi, route, safe  # noqa: E402
from genesis import selfupdate  # noqa: E402
from genesis.util import memory, read_json, uptime, write_json  # noqa: E402

STATIC = os.path.join(HERE, "static")
PORT = 8080  # the port this server answers on, set when it starts
mimetypes.add_type("application/manifest+json", ".webmanifest")
VAULT = os.path.abspath(os.environ.get("GENESIS_VAULT") or os.path.join(ROOT, "vault"))
# Folders of the vault that may be read over HTTP. Nothing else is reachable.
MOUNTS = {"maps": "maps", "scripture": "scripture", "apps": "apps", "documents": "documents", "tools": "tools",
          "isos": "isos", "covers": os.path.join(".genesis", "covers")}
NOTES = os.path.join(VAULT, "files", "notes")
NOTE_NAME = re.compile(r"[\w][\w .()-]{0,80}\.(md|txt)")
# Where the book reader and the model server answer: inside compose by name, on a bare box by port.
# Started by `genesis start` there is no compose network, and a name is never looked up: with no
# network behind it, looking one up can hang for seconds on every click.
BARE = os.environ.get("GENESIS_BARE") == "1"
KIWIX = [("127.0.0.1", 8081)] if BARE else [("kiwix", 8080), ("127.0.0.1", 8081)]
# The drive's own assistant answers on 11435, so an Ollama installed on the machine keeps 11434 beside it.
OLLAMA = [("127.0.0.1", 11435), ("127.0.0.1", 11434)] + ([] if BARE else [("ollama", 11434)])
# Full text search reads these books first: the ones a person in trouble needs an answer from.
SEARCH_FIRST = ("survival", "medical")
SEARCH_BOOKS, SEARCH_WAIT = 24, 12
# What each kind of model on the drive is for, plainest first. The first match names it.
MODELS = (("ocr", None), ("embed", None), ("coder", "writing code"), ("code", "writing code"),
          ("translate", "translating"), ("medgemma", "medical questions"), ("deepseek-r1", "hard problems, slowly"))
ASSISTANT = ("You are the Genesis assistant. You run on this box with no internet. Be practical, plain and brief. "
             "When excerpts from the library are given, answer from them and name the book each fact came from. "
             "If the library does not cover the question, say so, then answer from what you know and say that it is "
             "from memory. Never guess about doses, wild plants or mushrooms: point to the manual instead. "
             "Give every amount with its unit exactly as the excerpt gives it, and never move a number from one row "
             "of a table to another: 2 drops a quart is not 2 drops a gallon.")
# How long an answer may run. A small model can fall into saying one line over and over and would never stop by
# itself; the model kept for hard problems reasons before it answers, and gets room for that.
ANSWER_TOKENS, REASONING_TOKENS = 2048, 8192
REPEATING = "\n\n(Stopped here: the assistant kept saying the same thing. Ask again, or pick another model.)"
CUT_SHORT = "\n\n(Cut short: the answer reached the longest an answer may be.)"
# Which Genesis this server is, as it started: once the program on the drive is newer, it starts again with it.
RUNNING = selfupdate.running(ROOT)
RESTART = threading.Event()
ANCIENT = ["hbo", "arc", "grc", "lat", "cop", "syc", "got", "chu", "gez"]
mimetypes.add_type("application/vnd.android.package-archive", ".apk")
mimetypes.add_type("application/octet-stream", ".pmtiles")
mimetypes.add_type("application/x-protobuf", ".pbf")
mimetypes.add_type("text/javascript", ".mjs")
mimetypes.add_type("font/woff2", ".woff2")

_cache, _cache_lock = {}, threading.Lock()


def cached(key, ttl, fn):
    now = time.time()
    with _cache_lock:
        hit = _cache.get(key)
        if hit and now - hit[0] < ttl:
            return hit[1]
    value = fn()
    with _cache_lock:
        _cache[key] = (now, value)
    return value


def _port_open(host, port):
    try:
        with socket.create_connection((host, port), timeout=0.6):
            return True
    except OSError:
        return False


def services():
    reg = read_json(os.path.join(HERE, "services.json"), [])

    def check(s):
        # Inside compose the service name resolves; on a bare host fall back to the published port.
        up = (not BARE and _port_open(s["host"], s["port"])) or _port_open("127.0.0.1", s["public"])
        return dict(s, up=up)
    with ThreadPoolExecutor(max_workers=16) as pool:
        return list(pool.map(check, reg))


def system():
    info = {"genesis": __version__, "cpus": os.cpu_count()}
    try:
        info["load"] = round(os.getloadavg()[0], 2)
    except (OSError, AttributeError):  # Windows has no load average at all
        pass
    total, free = memory()
    if total:
        info["ram_total"], info["ram_free"] = total, free
    up = uptime()
    if up is not None:
        info["uptime"] = up
    temps = []
    base = "/sys/class/thermal"
    if os.path.isdir(base):
        for zone in os.listdir(base):
            try:
                with open(os.path.join(base, zone, "temp")) as f:
                    temps.append(int(f.read().strip()) / 1000.0)
            except (OSError, ValueError):
                pass
    if temps:
        info["temp_c"] = round(max(temps), 1)
    power = "/sys/class/power_supply"
    if os.path.isdir(power):
        for name in os.listdir(power):
            try:
                with open(os.path.join(power, name, "capacity")) as f:
                    info["battery"] = int(f.read().strip())
                with open(os.path.join(power, name, "status")) as f:
                    info["battery_status"] = f.read().strip()
            except (OSError, ValueError):
                pass
    probe = VAULT
    while not os.path.exists(probe):
        probe = os.path.dirname(probe)
    du = shutil.disk_usage(probe)
    info["disk_total"], info["disk_free"] = du.total, du.free
    return info


def vault():
    state = read_json(os.path.join(VAULT, ".genesis", "state.json"), {})
    meta = read_json(os.path.join(catalog.LOCK_DIR, "_meta.json"), {})
    locked = {iid: (pack, entry) for pack, iid, entry in catalog.all_locked()}
    packs = {}
    for iid, st in state.items():
        if not st.get("files") and not st.get("model"):
            continue  # a record an older Genesis left for an item that put nothing on the drive
        pack, entry = locked.get(iid, (st.get("pack", "other"), {}))
        p = packs.setdefault(pack, {"items": 0, "outdated": 0, "list": []})
        p["items"] += 1
        newest = entry.get("version")
        outdated = bool(newest and newest != st.get("version"))
        p["outdated"] += outdated
        p["list"].append({"id": iid, "title": entry.get("title") or iid, "version": st.get("version"),
                          "kind": entry.get("kind"), "outdated": outdated})
    for p in packs.values():
        p["list"].sort(key=lambda x: x["title"].lower())
    # Names that start with a dot are the folder pictures and other housekeeping, never content.
    apps = sorted(f for f in os.listdir(os.path.join(VAULT, "apps")) if not f.startswith(".")) if os.path.isdir(os.path.join(VAULT, "apps")) else []
    docs = []
    for folder, _, files in os.walk(os.path.join(VAULT, "documents")):
        for name in sorted(files):
            if not name.startswith("."):
                docs.append(os.path.relpath(os.path.join(folder, name), VAULT).replace(os.sep, "/"))
    return {"catalog_refreshed": meta.get("refreshed"), "packs": packs, "apps": apps, "documents": docs,
            "config": read_json(os.path.join(VAULT, ".genesis", "config.json"), {})}


def _notes_of_packs():
    out = {}
    for name in catalog.pack_names():
        for item in catalog.load_pack(name)["items"]:
            if item.get("note") and item.get("id"):
                out[item["id"]] = item["note"]
    return out


def shelves():
    """The manuals on the drive, shelf by shelf: title, what each one is, and its cover when one was drawn."""
    known = {}
    for _, iid, entry in catalog.all_locked():
        if str(entry.get("dest", "")).startswith("documents"):
            for f in entry.get("files", []):
                known[entry["dest"] + "/" + f["filename"]] = (iid, entry)
    notes, out = cached("packnotes", 600, _notes_of_packs), {}
    for folder, _, files in os.walk(os.path.join(VAULT, "documents")):
        for name in sorted(files):
            if name.startswith(".") or name.endswith(".part"):
                continue
            path = os.path.join(folder, name)
            rel = os.path.relpath(path, VAULT).replace(os.sep, "/")
            iid, entry = known.get(rel, (None, {}))
            title, note = entry.get("title"), notes.get(iid, "")
            if not title and name.endswith(".html"):  # a guide Genesis wrote itself: its page says what it is
                title, note = guides.heading(path)
            cover = rel.rsplit(".", 1)[0] + ".jpg"
            out.setdefault(rel.split("/")[1] if rel.count("/") > 1 else "other", []).append({
                "id": iid, "file": name, "href": "/" + quote(rel), "title": title or name,
                "note": note, "license": entry.get("license"), "bytes": os.path.getsize(path),
                "cover": "/covers/" + quote(cover) if os.path.isfile(
                    os.path.join(VAULT, ".genesis", "covers", *cover.split("/"))) else None})
    return out


def _first_open(candidates):
    for host, port in candidates:
        if _port_open(host, port):
            return host, port
    return None


def _get(where, path, timeout=8):
    conn = http.client.HTTPConnection(where[0], where[1], timeout=timeout)
    try:
        conn.request("GET", path, headers={"Accept": "*/*"})
        r = conn.getresponse()
        return r.status, r.read()
    finally:
        conn.close()


def _reader_catalog():
    """What the book reader says about each book: its title, a line about it, its picture, and where it opens."""
    where = _first_open(KIWIX)
    if not where:
        return None
    try:
        status, body = _get(where, "/catalog/v2/entries?count=-1", timeout=30)
        root = ET.fromstring(body) if status == 200 else None
    except (OSError, ET.ParseError, http.client.HTTPException):
        return None
    out, ns = {}, "{http://www.w3.org/2005/Atom}"
    for e in root.iter(ns + "entry") if root is not None else []:
        info = {"title": e.findtext(ns + "title"), "about": e.findtext(ns + "summary") or "",
                "search": "_ftindex:yes" in (e.findtext(ns + "tags") or "")}
        for link in e.iter(ns + "link"):
            href = link.get("href", "")
            if link.get("type") == "text/html":
                info["path"] = href
            elif "thumbnail" in link.get("rel", ""):
                info["icon"] = href
        if info.get("path"):
            out[info["path"].rstrip("/").rsplit("/", 1)[-1]] = info
    return out


def books():
    """Every book on the drive. With the reader running each one has a picture and opens with a click."""
    locked = {}
    for pack, iid, entry in catalog.all_locked():
        if entry.get("kind") == "zim":
            for f in entry.get("files", []):
                locked[f["filename"]] = (pack, iid, entry)
    live, out, folder = cached("reader", 60, _reader_catalog), [], os.path.join(VAULT, "zim")
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if not name.endswith(".zim"):
            continue
        stem = name[:-4]
        pack, iid, entry = locked.get(name, ("other", stem, {}))
        k = (live or {}).get(stem, {})
        out.append({"id": iid, "name": stem, "pack": pack, "title": k.get("title") or entry.get("title") or stem,
                    "about": k.get("about", ""), "icon": k.get("icon"), "path": k.get("path"), "search": k.get("search", False),
                    "bytes": os.path.getsize(os.path.join(folder, name)), "tags": entry.get("tags", [])})
    return {"reader": live is not None, "books": out}


def software():
    """Programs for other computers and apps for phones, with the names people know them by."""
    known = {}
    for pack, iid, entry in catalog.all_locked(["tools", "apps", "isos"]):
        for f in entry.get("files", []):
            known[f["filename"]] = (pack, iid, entry, f)
    notes, out = cached("packnotes", 600, _notes_of_packs), {"tools": [], "apps": [], "isos": []}
    for kind in out:
        folder = os.path.join(VAULT, kind)
        for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            path = os.path.join(folder, name)
            if not os.path.isfile(path) or name.startswith(".") or name.endswith(".part"):
                continue
            _, iid, entry, f = known.get(name, (kind, None, {}, {}))
            out[kind].append({"file": name, "href": "/%s/%s" % (kind, quote(name)), "title": entry.get("title") or name,
                              "note": notes.get(iid, ""), "platform": f.get("platform"), "bytes": os.path.getsize(path)})
    return out


def repeating(text, times=6):
    """True when an answer has fallen into saying the same thing over and over, as a small model can: the same line
    or sentence six times running. A list whose lines differ only in a number (Day 1, Day 2) is not that."""
    pieces = [re.sub(r"^(?:[-*•>#]+|\d+[.)])\s*", "", p.strip()) for p in re.split(r"\n+|(?<=[.!?])\s+", text[-1500:])]
    pieces = [p for p in pieces[:-1] if re.search(r"[^\W\d_]{2}", p)]  # the last may still be arriving
    return len(pieces) >= times and len(set(pieces[-times:])) == 1


def _score(words, *texts):
    text = " ".join(t for t in texts if t).lower()
    return sum((3 if re.search(r"\b%s" % re.escape(w), text) else 1) for w in words if w in text)


def _search_book(where, book, q):
    try:
        status, body = _get(where, "/search?" + urlencode({"pattern": q, "books.name": book["name"],
                                                            "pageLength": 3, "format": "xml"}), timeout=SEARCH_WAIT)
        root = ET.fromstring(body) if status == 200 else None
    except (OSError, ET.ParseError, http.client.HTTPException):
        return []
    out = []
    for item in root.iter("item") if root is not None else []:
        about = item.find("description")  # the reader marks the words it found with <b>, as tags of its own
        text = re.sub(r"<[^>]+>", "", "".join(about.itertext())) if about is not None else ""
        out.append({"kind": "page", "title": item.findtext("title"), "path": item.findtext("link"),
                    "text": " ".join(text.split()).strip(". ")[:320], "book": book["title"]})
    return out


def _inside_books(q, limit):
    """Full text search inside the books, through the reader: the survival and medical shelves first, then the
    encyclopedia. Quietly nothing when the reader is not running, and never a long wait on a slow disk."""
    where = _first_open(KIWIX)
    if not where:
        return []
    shelf = [b for b in books()["books"] if b["path"] and b["search"]]
    first = [b for b in shelf if b["pack"] in SEARCH_FIRST] + [b for b in shelf if b["name"].startswith("wikipedia_en_all")]
    pool, until, found = ThreadPoolExecutor(4), time.time() + SEARCH_WAIT, []
    asked = [pool.submit(_search_book, where, b, q) for b in first[:SEARCH_BOOKS]]
    for a in asked:
        try:
            found.append(a.result(timeout=max(0.05, until - time.time())))
        except Exception:  # still reading when the wait ran out: go on with what the others found
            found.append([])
    pool.shutdown(wait=False, cancel_futures=True)
    # The best page of every book before the second best of any.
    return [hits[i] for i in range(3) for hits in found if i < len(hits)][:limit]


def find(q):
    """One question, every shelf: manuals and books by what they are called, then the pages inside the books."""
    words = [w for w in re.findall(r"\w+", q.lower()) if len(w) > 2]
    if not words:
        return {"q": q, "hits": []}
    hits = []
    for shelf, items in cached("shelves", 30, shelves).items():
        for d in items:
            score = _score(words, d["title"], d["note"], shelf)
            if score:
                hits.append((score + 2, {"kind": "manual", "title": d["title"], "href": d["href"], "text": d["note"], "shelf": shelf}))
    for b in books()["books"]:
        score = _score(words, b["title"], b["about"], " ".join(b["tags"]))
        if score:
            hits.append((score, {"kind": "book", "title": b["title"], "path": b["path"], "text": b["about"], "icon": b["icon"]}))
    hits.sort(key=lambda h: -h[0])
    return {"q": q, "hits": [h for _, h in hits[:12]] + _inside_books(q, 10)}


def notes_list():
    out = []
    for name in sorted(os.listdir(NOTES)) if os.path.isdir(NOTES) else []:
        path = os.path.join(NOTES, name)
        if NOTE_NAME.fullmatch(name) and os.path.isfile(path):
            out.append({"name": name, "bytes": os.path.getsize(path), "changed": int(os.path.getmtime(path))})
    return sorted(out, key=lambda n: -n["changed"])


def scripture():
    out = []
    base = os.path.join(VAULT, "scripture")
    if os.path.isdir(base):
        for tid in os.listdir(base):
            if tid.startswith(".") or not os.path.isdir(os.path.join(base, tid)):
                continue
            info = read_json(os.path.join(base, tid, "genesis.json"))
            if info and os.path.exists(os.path.join(base, tid, "index.htm")):
                out.append({"id": tid, "title": info.get("name") or info.get("title"), "label": info.get("title"),
                            "language": info.get("language"), "native": info.get("native"), "lang": info.get("lang"),
                            "direction": info.get("direction"), "license": info.get("license"),
                            "ot": info.get("ot"), "nt": info.get("nt"), "dc": info.get("dc"),
                            "href": "/scripture/%s/index.htm" % tid})

    def order(t):
        lang = t.get("lang") or ""
        return (ANCIENT.index(lang) if lang in ANCIENT else len(ANCIENT), t.get("language") or "", t.get("label") or "")
    return sorted(out, key=order)


_archives, _archives_lock = {}, threading.Lock()


def _route_maps():
    """The maps on the drive, opened for reading their roads, kept open while they do not change."""
    out = []
    for m in maps.list_maps(VAULT):
        path = os.path.join(VAULT, "maps", m["file"])
        try:
            key = (path, os.path.getmtime(path), m["bytes"])
            with _archives_lock:
                if key not in _archives:
                    _archives[key] = pmtiles.Archive(path)
                out.append((m, _archives[key]))
        except (OSError, ValueError):
            continue
    return out


def find_route(a, b, mode):
    """A way from a to b, both (lon, lat), on the most detailed map on the drive that holds both."""
    holds = []
    for m, arc in _route_maps():
        w, s, e, n = arc.bounds
        if all(w <= p[0] <= e and s <= p[1] <= n for p in (a, b)) and arc.maxzoom >= 13:
            holds.append((-arc.maxzoom, m["bytes"], arc))
    if not holds:
        return {"found": False, "why": "No map on the drive has street detail for both places. Cut one for your area "
                                       "with: genesis maps region --region <your region>"}
    return route.route(sorted(holds, key=lambda h: h[:2])[0][2], a, b, mode)


def _portal():
    """The hotspot this box runs, when it sends phones that join to Genesis, else None."""
    if not BARE:
        return None
    spot = cached("hotspot", 3, hotspot.active)
    return spot if spot and spot.get("portal") else None


def _strange_host(host):
    """True for a name that is not this box: on the hotspot every name leads here, and the phone checking
    for a sign in page is sent to Genesis."""
    host = host.rsplit(":", 1)[0] if host.count(":") == 1 else host
    host = host.strip("[]").lower().rstrip(".")
    if not host:
        return False
    try:
        ipaddress.ip_address(host)
        return False
    except ValueError:
        pass
    me = socket.gethostname().lower()
    return host not in ("localhost", me, me + ".local")


def _here(handler):
    """True when the request comes from this machine itself, not from a phone or another computer."""
    return handler.client_address[0] in ("127.0.0.1", "::1", "::ffff:127.0.0.1")


def downloads_allowed(handler):
    if not BARE:
        return False, "Downloads start from the box itself here: genesis fetch, in a terminal."
    if not os.access(VAULT, os.W_OK):
        return False, "This user may not write to the drive. In a terminal, once: sudo chown -R $USER \"%s\"" % os.path.dirname(VAULT)
    if not _here(handler):
        return False, "Start downloads at the box itself. This page shows them as they come down."
    return True, ""


def updates_allowed(handler):
    """Only someone at the box itself brings a new Genesis, and only where Genesis runs from its own folder."""
    if not BARE:
        return False, "Here Genesis runs in Docker: update it at the box itself with genesis update."
    if not os.access(ROOT, os.W_OK):
        return False, "This user may not write to the Genesis folder, %s" % ROOT
    if not _here(handler):
        return False, "Update Genesis at the box itself. This page shows the update as it comes down."
    return True, ""


def restart_soon(server):
    """Stop answering in a moment, so this server starts again with the program now on the drive."""
    if not RESTART.is_set():
        RESTART.set()
        threading.Thread(target=lambda: (time.sleep(0.5), server.shutdown()), daemon=True).start()


def update_view(handler):
    """What the update card shows: this Genesis, the newest one, and an update under way."""
    ok, why = updates_allowed(handler)
    job = selfupdate.status(ROOT)
    now = selfupdate.running(ROOT)
    out = dict(cached("update", 3600, lambda: selfupdate.check(ROOT)), can=ok, why=why, job=job,
               running_commit=RUNNING.get("commit"), on_disk=now.get("commit"))
    # Brought up to date while this server ran: once nothing is coming down any more, start again with it.
    if BARE and not job.get("running") and now.get("commit") != RUNNING.get("commit") \
            and (job.get("result") or now["kind"] == "files"):
        restart_soon(handler.server)
        out["restarting"] = True
    return out


def map_list():
    found = maps.list_maps(VAULT)
    assets = os.path.isdir(os.path.join(VAULT, "maps", "assets", "fonts"))
    return {"maps": found, "assets": assets}


class Handler(BaseHTTPRequestHandler):
    server_version = "Genesis/" + __version__
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        if os.environ.get("GENESIS_LOG"):
            super().log_message(fmt, *args)

    def _json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _file(self, base, rel):
        path = os.path.normpath(os.path.join(base, rel))
        if not (path + os.sep).startswith(os.path.abspath(base) + os.sep) or not os.path.isfile(path):
            return self._json({"error": "not found"}, 404)
        size = os.path.getsize(path)
        start, end, status = 0, size - 1, HTTPStatus.OK
        rng = self.headers.get("Range", "")
        if rng.startswith("bytes="):
            a, _, b = rng[6:].split(",")[0].partition("-")
            try:
                if a == "":
                    start = max(0, size - int(b))
                else:
                    start = int(a)
                    end = min(int(b), size - 1) if b else size - 1
            except ValueError:
                start, end = 0, size - 1
            if start > end or start >= size:
                self.send_response(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
                self.send_header("Content-Range", "bytes */%d" % size)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return None
            status = HTTPStatus.PARTIAL_CONTENT
        ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/json", "text/javascript"):
            ctype += "; charset=utf-8"
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Accept-Ranges", "bytes")
        if status == HTTPStatus.PARTIAL_CONTENT:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
        self.send_header("Cache-Control", "no-cache" if base == STATIC else "public, max-age=3600")
        self.end_headers()
        if self.command == "HEAD":
            return None
        with open(path, "rb") as f:
            f.seek(start)
            left = end - start + 1
            while left > 0:
                chunk = f.read(min(1024 * 256, left))
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError):
                    break
                left -= len(chunk)
        return None

    def _api(self, name, q):
        def num(key, default=None):
            try:
                return float(q[key][0])
            except (KeyError, ValueError, IndexError):
                return default
        if name == "services":
            return self._json(cached("services", 8, services))
        if name == "phone":
            # Inside a container its own addresses are not ones a phone can reach: only a bare box says.
            spot = hotspot.active() if BARE else None
            links = phone.links(PORT, first=spot and spot.get("address")) if BARE else []
            out = {"links": links, "qr": phone.qr_svg(links[0]) if links else None}
            if spot:
                out["wifi"] = {"name": spot["name"], "password": spot["password"],
                               "qr": phone.qr_svg(hotspot.join_code(spot["name"], spot["password"]),
                                                  label="QR code that joins the %s WiFi" % spot["name"])}
            return self._json(out)
        if name == "get":
            ok, why = downloads_allowed(self)
            return self._json({"can": ok, "why": why, "status": picker.status(VAULT),
                               "options": cached("get:%s" % VAULT, 20, lambda: picker.options(VAULT))})
        if name == "update":
            return self._json(update_view(self))
        if name == "get/cost":
            try:
                choices = json.loads((q.get("choices") or ["[]"])[0])
                assert isinstance(choices, list) and all(isinstance(c, dict) for c in choices)
                return self._json(picker.cost(VAULT, choices))
            except (ValueError, AssertionError) as e:
                return self._json({"error": "choices is a list of ticks: %s" % e}, 400)
        if name == "route":
            try:
                a = [float(v) for v in (q.get("from") or [""])[0].split(",")]
                b = [float(v) for v in (q.get("to") or [""])[0].split(",")]
                assert len(a) == 2 and len(b) == 2
            except (ValueError, AssertionError):
                return self._json({"error": "from and to are lat,lon"}, 400)
            mode = (q.get("mode") or ["walk"])[0]
            if mode not in route.MODES:
                return self._json({"error": "mode is walk or drive"}, 400)
            return self._json(find_route((a[1], a[0]), (b[1], b[0]), mode))
        if name == "system":
            return self._json(cached("system", 4, system))
        if name == "vault":
            return self._json(cached("vault", 15, vault))
        if name == "scripture":
            return self._json(cached("scripture", 30, scripture))
        if name == "maps":
            return self._json(cached("maps", 15, map_list))
        if name == "shelves":
            return self._json(cached("shelves", 30, shelves))
        if name == "books":
            return self._json(books())
        if name == "software":
            return self._json(cached("software", 30, software))
        if name == "find":
            return self._json(find((q.get("q") or [""])[0].strip()[:200]))
        if name == "notes":
            return self._json(notes_list())
        if name == "safe":
            return self._json(cached("safe", 5, lambda: safe.status(VAULT)))
        if name.startswith("notes/"):
            note = name[6:]
            path = os.path.join(NOTES, note)
            if not NOTE_NAME.fullmatch(note) or not os.path.isfile(path):
                return self._json({"error": "no such note"}, 404)
            with open(path, encoding="utf-8", errors="replace") as f:
                return self._json({"name": note, "text": f.read()})
        if name == "ai/models":
            where = _first_open(OLLAMA)
            if not where:
                return self._json({"running": False, "models": []})
            try:
                status, body = _get(where, "/api/tags")
                found = json.loads(body).get("models", []) if status == 200 else []
            except (OSError, ValueError, http.client.HTTPException):
                found = []
            models = []
            for m in found:
                use = next((use for word, use in MODELS if word in m["name"]), "everyday questions")
                if use:  # models that only read pictures or turn text into numbers cannot hold a conversation
                    models.append({"name": m["name"], "bytes": m.get("size"), "use": use})
            # The one a person starts on is the smallest that answers everyday questions: it is the quickest.
            models.sort(key=lambda m: (m["use"] != "everyday questions", m["bytes"] or 0))
            return self._json({"running": True, "models": models})
        if name == "poi/categories":
            return self._json(poi.categories())
        if name.startswith("poi/"):
            db = poi.connect(poi.default_db(VAULT))
            if db is None:
                return self._json({"error": "no survival layers installed", "places": []}, 200)
            try:
                cat = (q.get("cat") or [None])[0] or None
                if name == "poi/stats":
                    # Good until the file changes: counting the world database takes seconds.
                    seen = os.stat(poi.default_db(VAULT))
                    return self._json(cached("poistats:%d:%d" % (seen.st_mtime_ns, seen.st_size), 86400,
                                             lambda: poi.stats(db)))
                if name == "poi/nearest":
                    lat, lon = num("lat"), num("lon")
                    if lat is None or lon is None:
                        return self._json({"error": "lat and lon are required"}, 400)
                    n = int(min(50, num("n", 5)))
                    if (q.get("each") or [""])[0]:  # the n nearest of every category, for the bearing table
                        out = {c: poi.nearest(db, lat, lon, c, n) for c in poi.categories()}
                        return self._json({"by_category": out})
                    return self._json({"places": poi.nearest(db, lat, lon, cat, n)})
                if name == "poi/bbox":
                    box = [num(k) for k in ("west", "south", "east", "north")]
                    if None in box:
                        return self._json({"error": "west, south, east and north are required"}, 400)
                    return self._json({"places": poi.in_bbox(db, *box, cat=cat, limit=int(min(5000, num("limit", 1500))))})
            finally:
                db.close()
        return self._json({"error": "unknown endpoint"}, 404)

    def do_GET(self):
        url = urlsplit(self.path)
        path = unquote(url.path)
        try:
            spot = _portal()
            if spot and _strange_host(self.headers.get("Host") or ""):
                self.send_response(302)
                self.send_header("Location", "http://%s:%d/" % (spot["address"], PORT))
                self.send_header("Content-Length", "0")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                return None
            if path.startswith("/api/"):
                return self._api(path[5:].strip("/"), parse_qs(url.query))
            first, _, rest = path.lstrip("/").partition("/")
            if first in MOUNTS:
                return self._file(os.path.join(VAULT, MOUNTS[first]), rest)
            rel = path.lstrip("/") or "index.html"
            data = appicons.png(rel)  # the home screen icon a phone keeps, drawn once and held in memory
            if data:
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "public, max-age=86400")
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(data)
                return None
            return self._file(STATIC, rel)
        except (BrokenPipeError, ConnectionResetError):
            return None
        except Exception as e:  # never take the server down for one bad request
            return self._json({"error": "%s: %s" % (type(e).__name__, e)}, 500)

    do_HEAD = do_GET

    def _body(self, limit=4 * 1024 * 1024):
        """The JSON a page sent. Only JSON is taken, so no other site can post here through a browser."""
        if "application/json" not in self.headers.get("Content-Type", ""):
            return None
        try:
            size = int(self.headers.get("Content-Length", "0"))
            return json.loads(self.rfile.read(size)) if 0 < size <= limit else None
        except ValueError:
            return None

    def _chat(self, ask):
        """Pass a conversation to the local model and hand its words back as they come."""
        where = _first_open(OLLAMA)
        if not where:
            return self._json({"error": "The assistant is not running. Start Genesis from the Start Genesis icon, "
                                        "or run: genesis start"}, 503)
        messages = [m for m in ask.get("messages", []) if m.get("role") in ("user", "assistant") and m.get("content")][-12:]
        system = ASSISTANT
        if ask.get("excerpts"):
            system += "\n\nExcerpts from the library on this box:\n" + "\n".join(
                "[%s] %s" % (str(e.get("book") or e.get("title"))[:120], str(e.get("text"))[:600]) for e in ask["excerpts"][:6])
        model = str(ask.get("model") or "")
        body = {"model": model, "stream": True, "messages": [{"role": "system", "content": system}] + messages}
        thinks = any(word in model for word, use in MODELS if use and use.startswith("hard"))
        # Reasoning out loud before answering costs minutes on a small computer: only the model kept for hard problems does it.
        if not thinks:
            body["think"] = False
        body["options"] = {"num_predict": REASONING_TOKENS if thinks else ANSWER_TOKENS}
        payload = json.dumps(body).encode("utf-8")
        conn = http.client.HTTPConnection(where[0], where[1], timeout=600)
        try:
            conn.request("POST", "/api/chat", payload, {"Content-Type": "application/json"})
            r = conn.getresponse()
            if r.status != 200:
                return self._json({"error": "The model server said: %s" % r.read(300).decode("utf-8", "replace")}, 502)
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            said = ""
            for line in r:
                try:
                    part = json.loads(line)
                except ValueError:
                    part = None
                part = part if isinstance(part, dict) else {}
                if part.get("done") and part.get("done_reason") == "length":
                    self._part({"message": {"role": "assistant", "content": CUT_SHORT}})
                self.wfile.write(b"%x\r\n%s\r\n" % (len(line), line))
                self.wfile.flush()
                said += (part.get("message") or {}).get("content") or ""
                if repeating(said):
                    # Hanging up stops the model. The page and the console say why the answer ends there.
                    self._part({"message": {"role": "assistant", "content": REPEATING}, "done": True, "done_reason": "repeating"})
                    break
            self.wfile.write(b"0\r\n\r\n")
        except (BrokenPipeError, ConnectionResetError):
            pass  # the person closed the page or pressed stop
        finally:
            conn.close()
        return None

    def _part(self, part):
        """One more line of a streamed answer, written the way the model server writes its own."""
        line = json.dumps(part).encode("utf-8") + b"\n"
        self.wfile.write(b"%x\r\n%s\r\n" % (len(line), line))
        self.wfile.flush()

    def do_POST(self):
        path = unquote(urlsplit(self.path).path)
        try:
            data = self._body()
            if data is None:
                return self._json({"error": "send JSON"}, 400)
            if path == "/api/ai/chat":
                return self._chat(data)
            if path == "/api/update/start":
                ok, why = updates_allowed(self)
                if not ok:
                    return self._json({"error": why}, 403)
                try:
                    done = selfupdate.start(ROOT)
                except ValueError as e:
                    return self._json({"error": str(e)}, 409)
                with _cache_lock:
                    _cache.pop("update", None)
                return self._json(done)
            if path in ("/api/get/start", "/api/get/stop"):
                ok, why = downloads_allowed(self)
                if not ok:
                    return self._json({"error": why}, 403)
                try:
                    if path.endswith("stop"):
                        return self._json(picker.stop(VAULT))
                    choices = data.get("choices")
                    if not isinstance(choices, list) or not choices or not all(isinstance(c, dict) for c in choices):
                        return self._json({"error": "tick at least one shelf"}, 400)
                    done = picker.start(VAULT, choices)
                    with _cache_lock:
                        _cache.pop("get:%s" % VAULT, None)
                    return self._json(done)
                except ValueError as e:
                    return self._json({"error": str(e)}, 409)
            if path.startswith("/api/notes/"):
                note = path[len("/api/notes/"):]
                if not NOTE_NAME.fullmatch(note) or not isinstance(data.get("text"), str):
                    return self._json({"error": "a note needs a plain name ending in .md or .txt, and its text"}, 400)
                try:
                    os.makedirs(NOTES, exist_ok=True)
                    with open(os.path.join(NOTES, note + ".tmp"), "w", encoding="utf-8", newline="\n") as f:
                        f.write(data["text"])
                    os.replace(os.path.join(NOTES, note + ".tmp"), os.path.join(NOTES, note))
                except PermissionError:
                    return self._json({"error": "this user may not write to the drive. In a terminal, once: "
                                                "sudo chown -R $USER \"%s\"" % os.path.dirname(VAULT)}, 403)
                return self._json({"saved": note})
            return self._json({"error": "unknown endpoint"}, 404)
        except (BrokenPipeError, ConnectionResetError):
            return None
        except Exception as e:  # never take the server down for one bad request
            return self._json({"error": "%s: %s" % (type(e).__name__, e)}, 500)


def main():
    global PORT
    port = PORT = int(os.environ.get("GENESIS_PORT_INTERNAL", os.environ.get("PORT", "8080")))
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    server.daemon_threads = True
    try:  # Genesis's own guides go on the shelves, brought up to date with the code; a read only drive keeps what it has
        guides.place(VAULT)
    except OSError:
        pass
    appicons.warm()
    print("Genesis dashboard on port %d, vault %s" % (port, VAULT), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    if RESTART.is_set():
        server.server_close()
        again()


def again():
    """Start this server again, with the program as it is on the drive now."""
    argv = [sys.executable] + sys.argv
    print("Genesis was brought up to date: the dashboard starts again with the new version", flush=True)
    if os.name != "nt":
        os.execv(sys.executable, argv)  # the same process: what started it, and Stop Genesis, still find it
    import subprocess
    proc = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=sys.stdout, stderr=sys.stderr,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    try:  # Windows starts a new process: Stop Genesis has to know it
        from genesis.box import _run_dir
        path = os.path.join(_run_dir(), "box.json")
        state = read_json(path, {})
        if state.get("dashboard"):
            state["dashboard"] = proc.pid
            write_json(path, state)
    except OSError:
        pass


if __name__ == "__main__":
    main()
