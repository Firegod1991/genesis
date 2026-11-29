"""Genesis brings itself up to date: only the files of the program that changed, each checked before it goes in.

A copy of Genesis from the downloads page carries genesis-files.json, the list of every file of the program with
its size and SHA 256. Every release publishes the same list for itself beside the downloads. An update reads the
newest list, brings down only the files whose checksum differs here, from GitHub at exactly the commit that release
was built from, checks each one against the list, and puts them in place only once every one of them is right. The
vault, the Python a Windows download carries, and anything else that is not on the list are never touched. A copy
is never taken back to an older release. A git clone updates with git, as it always has.

    python -m genesis update            the program, then newer versions of what is in the vault
    python -m genesis update --check    what an update would bring, changing nothing
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse

from . import __version__
from .util import FetchError, ROOT, http_open, human, log, read_json, write_json

REPO = "Firegod1991/genesis"
MANIFEST = "genesis-files.json"
LATEST = os.environ.get("GENESIS_UPDATE_LIST") or "https://github.com/%s/releases/latest/download/%s" % (REPO, MANIFEST)
RAW = os.environ.get("GENESIS_UPDATE_FILES") or "https://raw.githubusercontent.com/" + REPO + "/{commit}/{path}"
STAGE = ".genesis-update"  # where the new files wait, checked, until every one of them is here
# The files that belong to one system's download only, as tools/package.py packs them.
ONLY = {"windows": (".cmd",), "mac": (".command",), "linux": (".desktop", "install.sh", "bin/genesis-desktop")}
NEVER = ("vault/", "python/", ".git/", STAGE + "/")  # an update never writes here, whatever a list says


def system():
    if os.name == "nt":
        return "windows"
    return "mac" if sys.platform == "darwin" else "linux"


def only(path):
    """The one system whose download carries this file, or None when every download does."""
    for name, marks in ONLY.items():
        if any(path == m or path.endswith(m) for m in marks):
            return name
    return None


def packaged(path, data):
    """A file's bytes as the downloads carry it: the Windows command processor wants its own line endings."""
    if path.endswith(".cmd"):
        data = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    return data


def manifest(root, paths, executable=(), commit=None, when=None):
    """The list a release publishes: every file of the program with its size and checksum, as packed."""
    files = {}
    for path in sorted(paths):
        with open(os.path.join(root, path), "rb") as f:
            data = packaged(path, f.read())
        entry = {"size": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        if path in executable:
            entry["exec"] = True
        if only(path):
            entry["only"] = only(path)
        files[path] = entry
    return {"genesis": __version__, "commit": commit, "time": when, "files": files}


def safe(path):
    """A path from a list may name a file inside the program only: never above it, never in the vault."""
    if not isinstance(path, str) or not path or "\\" in path or path.startswith("/") or path == MANIFEST:
        return False
    parts = path.split("/")
    return ("" not in parts and "." not in parts and ".." not in parts and ":" not in parts[0]
            and not any(path.startswith(n) for n in NEVER))


def kind(root=ROOT):
    return "git" if os.path.isdir(os.path.join(root, ".git")) else "files"


def git_head(root=ROOT):
    """The commit a git clone stands at, read from .git itself: no git program is needed for that."""
    g = os.path.join(root, ".git")
    try:
        with open(os.path.join(g, "HEAD"), encoding="utf-8") as f:
            head = f.read().strip()
        if not head.startswith("ref: "):
            return head or None
        ref = head[5:]
        loose = os.path.join(g, *ref.split("/"))
        if os.path.isfile(loose):
            with open(loose, encoding="utf-8") as f:
                return f.read().strip() or None
        with open(os.path.join(g, "packed-refs"), encoding="utf-8") as f:
            for line in f:
                if line.rstrip().endswith(" " + ref):
                    return line.split()[0]
    except OSError:
        pass
    return None


def installed(root=ROOT):
    """The list this copy came with, or was last brought up to date to. None for a copy that has none."""
    m = read_json(os.path.join(root, MANIFEST))
    return m if isinstance(m, dict) and isinstance(m.get("files"), dict) else None


def running(root=ROOT):
    """Which Genesis this copy is: its commit, and for a download when that commit was made."""
    if kind(root) == "git":
        return {"kind": "git", "commit": git_head(root)}
    m = installed(root) or {}
    return {"kind": "files", "commit": m.get("commit"), "time": m.get("time")}


def newest(url=None, timeout=10):
    """The newest release's list, from GitHub. Raises OSError when it cannot be had."""
    try:
        with http_open(url or LATEST, retries=2, timeout=timeout) as r:
            data = json.loads(r.read(8 * 1024 * 1024).decode("utf-8"))
    except (FetchError, ValueError) as e:
        raise OSError(str(e))
    if not isinstance(data, dict) or not isinstance(data.get("files"), dict) or not data.get("commit"):
        raise OSError("the release's list of files is not one this Genesis can read")
    return data


def _digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _here(root, path):
    return os.path.join(root, *path.split("/"))


def plan(root, new, old=None, sysname=None):
    """What bringing this copy up to the list `new` takes: the files to bring, and the files to take away.
    Only files an earlier list named are ever taken away: whatever a person put beside the program stays."""
    sysname = sysname or system()
    want = {p: e for p, e in new["files"].items()
            if isinstance(e, dict) and e.get("only") in (None, sysname) and safe(p)}
    bring = []
    for path, e in sorted(want.items()):
        try:
            same = os.path.getsize(_here(root, path)) == e.get("size") and _digest(_here(root, path)) == e.get("sha256")
        except OSError:
            same = False
        if not same:
            bring.append((path, e))
    drop = sorted(p for p, e in ((old or {}).get("files") or {}).items()
                  if p not in want and isinstance(e, dict) and e.get("only") in (None, sysname) and safe(p)
                  and os.path.isfile(_here(root, p)))
    return bring, drop


def _ahead(new, mine):
    """True when the release is newer than this copy. A copy with no list of its own is older than any release."""
    return not mine or (new.get("time") or 0) > (mine.get("time") or 0)


def check(root=ROOT, url=None, timeout=10):
    """Whether a newer Genesis is out, and what bringing it here would take. Never raises."""
    now = running(root)
    out = dict(now, available=False, writable=os.access(root, os.W_OK))
    if now["kind"] == "git":
        out["git"] = bool(shutil.which("git"))
        return out
    try:
        new = newest(url, timeout)
    except OSError as e:
        out["error"] = "Genesis could not look for a newer version of itself just now: %s" % e
        return out
    out.update(newest_commit=new["commit"], newest_time=new.get("time"), newest_genesis=new.get("genesis"))
    mine = installed(root)
    if not _ahead(new, mine):
        return out
    bring, drop = plan(root, new, mine)
    out.update(available=bool(bring or drop), files=len(bring), removed=len(drop),
               bytes=sum(e.get("size") or 0 for _, e in bring))
    return out


def _get(url, timeout):
    with http_open(url, retries=3, timeout=timeout) as r:
        return r.read()


def _put(src, dest):
    """Move a checked file into place. Windows refuses while another program has the old one open: try again."""
    for attempt in range(20):
        try:
            os.replace(src, dest)
            return
        except PermissionError:
            if attempt == 19:
                raise
            time.sleep(0.25)


def apply(root=ROOT, url=None, files=None, timeout=60, say=log):
    """Bring this copy up to the newest release. Returns what changed; raises OSError when it cannot, and then
    the program is as it was."""
    if kind(root) == "git":
        if not shutil.which("git"):
            raise OSError("this copy is a git clone and this machine has no git. Update it where git is: git pull")
        before = git_head(root)
        if subprocess.call(["git", "-C", root, "pull", "--ff-only", "--quiet"]) != 0:
            raise OSError("git pull did not finish: GitHub may be out of reach, or the clone has changes of its own")
        after = git_head(root)
        say("Genesis is up to date" if after == before else "Genesis brought up to date with git")
        return {"kind": "git", "from": before, "to": after, "changed": after != before}
    new = newest(url, timeout=30)
    mine = installed(root)
    if not _ahead(new, mine):
        say("Genesis is up to date")
        return {"kind": "files", "from": (mine or {}).get("commit"), "to": (mine or {}).get("commit"), "changed": False,
                "files": 0, "removed": 0, "bytes": 0}
    bring, drop = plan(root, new, mine)
    stage = os.path.join(root, STAGE)
    shutil.rmtree(stage, ignore_errors=True)
    got = 0
    try:
        for n, (path, e) in enumerate(bring, 1):
            where = (files or RAW).format(commit=new["commit"], path=urllib.parse.quote(path))
            try:
                data = packaged(path, _get(where, timeout))
            except FetchError as err:
                raise OSError("%s could not be brought down: %s" % (path, err))
            if len(data) != e.get("size") or hashlib.sha256(data).hexdigest() != e.get("sha256"):
                raise OSError("%s did not come down as the release lists it" % path)
            dest = _here(stage, path)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, "wb") as f:
                f.write(data)
            got += len(data)
            say("[%d/%d] %s (%s)" % (n, len(bring), path, human(len(data))))
        # Every file is here and right. Only now does anything of the program change.
        for path, e in bring:
            target = _here(root, path)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            _put(_here(stage, path), target)
            if e.get("exec") and os.name != "nt":
                os.chmod(target, 0o755)
        for path in drop:
            try:
                os.remove(_here(root, path))
                say("taken away: %s" % path)
            except OSError:
                pass
        write_json(os.path.join(root, MANIFEST), new)
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    say("Genesis brought up to date: %d files, %s" % (len(bring), human(got)))
    return {"kind": "files", "from": (mine or {}).get("commit"), "to": new["commit"], "changed": True,
            "files": len(bring), "removed": len(drop), "bytes": got}


# ---------------------------------------------------------------- in the background, as the dashboard asks

def _jobs(root=ROOT):
    """Where an update the dashboard started keeps its notes: beside this machine's other passing files."""
    tag = hashlib.sha256(os.path.abspath(root).encode("utf-8")).hexdigest()[:10]
    path = os.path.join(tempfile.gettempdir(), "genesis-update-" + tag)
    os.makedirs(path, exist_ok=True)
    return path


def start(root=ROOT, python=None):
    """Bring the newest Genesis down in the background. Returns status(), or raises ValueError."""
    from .picker import alive
    folder = _jobs(root)
    job = read_json(os.path.join(folder, "job.json"), {})
    if job and alive(job.get("pid")) and not os.path.exists(os.path.join(folder, "done.json")):
        raise ValueError("an update is already running")
    for name in ("done.json", "log.txt"):
        try:
            os.remove(os.path.join(folder, name))
        except OSError:
            pass
    out = open(os.path.join(folder, "log.txt"), "ab")
    kw = ({"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)}
          if os.name == "nt" else {"start_new_session": True})
    proc = subprocess.Popen([python or sys.executable, "-m", "genesis.selfupdate", "run", root], cwd=root,
                            stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
                            env=dict(os.environ, PYTHONUNBUFFERED="1"), **kw)
    out.close()
    write_json(os.path.join(folder, "job.json"), {"pid": proc.pid, "started": time.time()})
    return status(root)


def status(root=ROOT):
    from .picker import _tail, alive
    folder = _jobs(root)
    job = read_json(os.path.join(folder, "job.json"), {})
    if not job:
        return {"job": False, "running": False}
    done = read_json(os.path.join(folder, "done.json"))
    return {"job": True, "running": done is None and alive(job.get("pid")), "started": job.get("started"),
            "result": done, "log": _tail(os.path.join(folder, "log.txt"))}


def run(root):
    """The update itself, as the dashboard starts it."""
    result = {"code": 1}
    try:
        result = dict(apply(root, say=lambda m: print(m, flush=True)), code=0)
    except (OSError, ValueError) as e:
        print("The update did not finish: %s. Genesis is as it was." % e, flush=True)
        result = {"code": 1, "error": str(e)}
    finally:
        write_json(os.path.join(_jobs(root), "done.json"), dict(result, ended=time.time()))
    return result["code"]


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "run":
        sys.exit(run(sys.argv[2]))
    print(json.dumps(check(sys.argv[1] if len(sys.argv) > 1 else ROOT), indent=1))
