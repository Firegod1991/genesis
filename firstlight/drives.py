"""Finding the Genesis drive.

Every disk the machine sees is looked at, read only, and left exactly as it was unless it holds Genesis:
a folder named vault with a .genesis folder inside, at the top of the disk or one folder down. The disk
Firstlight itself started from is passed over, and so is anything locked or encrypted. Of several Genesis
drives, the one with the most books wins.
"""

import json
import os

from .util import human, run

FILESYSTEMS = {"ext4", "ext3", "ext2", "exfat", "vfat", "ntfs", "btrfs", "xfs", "f2fs", "hfsplus"}
# Mounting read only can still write to a disk that was not shut down cleanly. These options keep it from that.
GENTLE = {"ext2": "ro,noload", "ext3": "ro,noload", "ext4": "ro,noload", "xfs": "ro,norecovery",
          "btrfs": "ro,rescue=nologreplay"}
# What each kind of disk is mounted as, in order of preference. Linux reads a Mac's disk but never writes it.
DRIVERS = {"ntfs": ("ntfs3", "ntfs-3g", "ntfs")}
READ_ONLY = {"hfsplus"}
SKIP_TYPES = {"rom", "loop", "zram"}
# Folders that are already mounted and may hold a Genesis: the Raspberry Pi's own disk, a home folder.
HOMES = ("/home/*", "/root", "/srv", "/mnt/*", "/media/*", "/media/*/*")


class Disk:
    """One filesystem the machine sees, as lsblk reports it."""

    def __init__(self, name, dev, fstype=None, label=None, size=None, kind=None, disk=None, model=None,
                 transport=None, removable=False, mounts=()):
        self.name, self.dev, self.fstype, self.label, self.size = name, dev, fstype, label, size
        self.kind, self.disk, self.model, self.transport = kind, disk or name, model, transport
        self.removable, self.mounts = removable, [m for m in mounts if m]

    def describe(self):
        """How a person knows this disk: My Passport (sda1, ext4, 1.0 TB)."""
        title = (self.label or (self.model or "").strip() or self.name).strip()
        bits = [self.name] + ([self.fstype] if self.fstype else []) + ([human(self.size)] if self.size else [])
        return "%s (%s)" % (title, ", ".join(bits))

    def as_dict(self):
        return {"name": self.name, "dev": self.dev, "fstype": self.fstype, "label": self.label, "size": self.size,
                "disk": self.disk, "model": (self.model or "").strip() or None, "transport": self.transport,
                "removable": self.removable, "describe": self.describe()}


class Found:
    """A Genesis on a disk or in a folder: where its vault is, its code if it carries its own, what it holds."""

    def __init__(self, root, vault, code=None, books=0, models=0, documents=False, disk=None, probe=None,
                 pocket=False):
        self.root, self.vault, self.code, self.books, self.models = root, vault, code, books, models
        self.documents, self.disk, self.probe, self.pocket = documents, disk, probe, pocket
        self.rw = False

    def score(self):
        return (self.books, self.models, bool(self.documents), (self.disk.size or 0) if self.disk else 0)

    def describe(self):
        held = "%d book%s" % (self.books, "" if self.books == 1 else "s")
        if self.models:
            held += ", %d model%s" % (self.models, "" if self.models == 1 else "s")
        where = self.disk.describe() if self.disk else ("the stick" if self.pocket else self.root)
        return "%s: %s" % (where, held)

    def as_dict(self):
        return {"root": self.root, "vault": self.vault, "code": self.code, "books": self.books, "models": self.models,
                "documents": self.documents, "rw": self.rw, "pocket": self.pocket, "describe": self.describe(),
                "disk": self.disk.as_dict() if self.disk else None}


# ------------------------------------------------------------------ what a Genesis looks like

def is_code(path):
    """True when this folder is the Genesis program: its launcher, its module and its dashboard."""
    return bool(path) and all(os.path.isfile(os.path.join(path, *p)) for p in
                              (("bin", "genesis"), ("genesis", "__main__.py"), ("dashboard", "server.py")))


def _names(folder):
    try:
        return os.listdir(folder)
    except OSError:
        return []


def holdings(vault):
    """(books, models, documents) in a vault, counted quickly."""
    books = sum(1 for n in _names(os.path.join(vault, "zim")) if n.endswith(".zim"))
    manifests = os.path.join(vault, "models", "ollama", "models", "manifests")
    models = 0
    for _, _, files in os.walk(manifests):
        models += len(files)
    return books, models, os.path.isdir(os.path.join(vault, "documents"))


def _found(top, vault):
    code = next((c for c in (os.path.join(top, "genesis"), top, os.path.join(os.path.dirname(vault), "genesis"))
                 if is_code(c)), None)
    books, models, documents = holdings(vault)
    return Found(top, vault, code, books, models, documents)


def probe_tree(root):
    """The Genesis in this folder or one folder down, or None. Only names are read."""
    if not root or not os.path.isdir(root):
        return None
    tops = [root] + sorted(os.path.join(root, n) for n in _names(root)
                           if not n.startswith((".", "$")) and n not in ("proc", "sys", "dev", "run")
                           and os.path.isdir(os.path.join(root, n)))
    for top in tops:
        vault = os.path.join(top, "vault")
        if os.path.isdir(os.path.join(vault, ".genesis")):
            return _found(top, vault)
    # A vault named by hand sits at the top itself: genesis fetch --vault /media/stick
    if os.path.isdir(os.path.join(root, ".genesis")) and any(
            os.path.isdir(os.path.join(root, d)) for d in ("zim", "models", "documents", "maps")):
        return _found(os.path.dirname(root.rstrip("/")) or root, root)
    return None


def vault_at(path):
    """A vault named in the settings: the vault folder itself, or a folder that holds one."""
    if path and os.path.isdir(os.path.join(path, ".genesis")):
        return _found(os.path.dirname(path.rstrip("/")) or path, path)
    return probe_tree(path)


def pocket(path):
    """The Genesis the stick carries, when it carries a vault with something in it."""
    if not is_code(path):
        return None
    vault = os.path.join(path, "vault")
    if not os.path.isdir(os.path.join(vault, ".genesis")):
        return None
    found = _found(path, vault)
    found.code, found.pocket = path, True
    return found if (found.books or found.models or found.documents) else None


# ------------------------------------------------------------------ the disks the machine sees

LSBLK = "NAME,PATH,FSTYPE,LABEL,SIZE,TYPE,PKNAME,RM,TRAN,MODEL,MOUNTPOINTS"


def _lsblk():
    code, out = run(["lsblk", "-J", "-b", "-o", LSBLK], timeout=20)
    if code != 0:  # an older lsblk knows one mount point and no PATH
        code, out = run(["lsblk", "-J", "-b", "-o", LSBLK.replace("PATH,", "").replace("MOUNTPOINTS", "MOUNTPOINT")],
                        timeout=20)
    if code != 0:
        return []
    try:
        return json.loads(out).get("blockdevices") or []
    except ValueError:
        return []


def _flag(value):
    return value in (True, 1, "1", "true")


def disks(tree=None):
    """Every filesystem lsblk reports, flattened, each knowing the whole disk it sits on."""
    out = []

    def walk(node, top, model, transport, removable):
        name = node.get("name") or ""
        mounts = node.get("mountpoints")
        if mounts is None:
            mounts = [node.get("mountpoint")]
        size = node.get("size")
        try:
            size = int(size) if size is not None else None
        except (TypeError, ValueError):
            size = None
        model = node.get("model") or model
        transport = node.get("tran") or transport
        removable = removable or _flag(node.get("rm"))
        out.append(Disk(name, node.get("path") or "/dev/" + name, node.get("fstype"), node.get("label"), size,
                        node.get("type"), top, model, transport, removable, mounts))
        for child in node.get("children") or []:
            walk(child, top, model, transport, removable)

    for node in (_lsblk() if tree is None else tree):
        walk(node, node.get("name"), None, None, False)
    return out


def _mountinfo():
    """(source, mount point, filesystem) of everything mounted."""
    out = []
    try:
        with open("/proc/self/mountinfo", encoding="utf-8") as f:
            for line in f:
                left, _, right = line.partition(" - ")
                fields, more = left.split(), right.split()
                if len(fields) >= 5 and len(more) >= 2:
                    point = fields[4].replace("\\040", " ")
                    out.append((more[1], point, more[0]))
    except OSError:
        pass
    return out


def boot_disks(found_disks, mounts=None):
    """The disks never to look at: the one Firstlight started from, and the one the running system is on
    when that is a real disk. A Genesis on the system's own disk is still found, where it is mounted."""
    by_dev = {d.dev: d for d in found_disks}
    skip = set()
    for source, point, _ in (mounts if mounts is not None else _mountinfo()):
        if point in ("/run/live/medium", "/lib/live/mount/medium", "/boot", "/boot/firmware", "/boot/efi") \
                and source in by_dev:
            skip.add(by_dev[source].disk)
    return skip


def candidates(found_disks=None, mounts=None):
    """The filesystems worth a look, and where each is mounted already, if it is."""
    found_disks = disks() if found_disks is None else found_disks
    skip = boot_disks(found_disks, mounts)
    return [d for d in found_disks if d.kind not in SKIP_TYPES and d.disk not in skip and d.fstype in FILESYSTEMS]


def _mount(disk, where, options):
    os.makedirs(where, exist_ok=True)
    last = ""
    for driver in DRIVERS.get(disk.fstype, (disk.fstype,)):
        code, out = run(["mount", "-t", driver, "-o", options, disk.dev, where], timeout=45)
        if code == 0:
            return True, ""
        last = out
    try:
        os.rmdir(where)
    except OSError:
        pass
    return False, last


def unmount(where, lazy=False):
    run(["sync"], timeout=120)
    code, _ = run(["umount", where], timeout=60)
    if code != 0 and lazy:
        run(["umount", "-l", where], timeout=30)
    try:
        os.rmdir(where)
    except OSError:
        pass


def scan(probe_dir, look_in_homes=True, found_disks=None):
    """Every Genesis on every disk, each disk mounted read only under probe_dir while it is looked at.
    The ones that hold Genesis stay mounted there; the rest are let go at once."""
    found, seen = [], set()
    for disk in candidates(found_disks):
        if disk.mounts:  # the system mounted it already: look where it is
            for point in disk.mounts:
                hit = probe_tree(point)
                if hit and hit.vault not in seen:
                    hit.disk = disk
                    seen.add(hit.vault)
                    found.append(hit)
            continue
        where = os.path.join(probe_dir, disk.name)
        if os.path.ismount(where):
            unmount(where)
        ok, _ = _mount(disk, where, GENTLE.get(disk.fstype, "ro"))
        if not ok:
            continue
        hit = probe_tree(where)
        if hit:
            hit.disk, hit.probe = disk, where
            seen.add(hit.vault)
            found.append(hit)
        else:
            unmount(where)
    if look_in_homes:
        import glob
        for pattern in HOMES:
            for folder in sorted(glob.glob(pattern)):
                if folder.startswith(probe_dir) or not os.path.isdir(folder):
                    continue
                hit = probe_tree(folder)
                if hit and hit.vault not in seen and not os.path.realpath(hit.vault).startswith(probe_dir):
                    seen.add(hit.vault)
                    found.append(hit)
    return found


def best(found):
    return max(found, key=lambda f: f.score()) if found else None


def attach(found, at):
    """Mount the chosen drive where Genesis runs from, to write when it can and only to read when it must.
    A Genesis in a folder the system mounted stays where it is."""
    if not found.probe:
        found.rw = os.access(found.vault, os.W_OK)
        return found
    disk = found.disk
    rel_root, rel_vault = os.path.relpath(found.root, found.probe), os.path.relpath(found.vault, found.probe)
    rel_code = os.path.relpath(found.code, found.probe) if found.code else None
    unmount(found.probe)
    if os.path.ismount(at):
        unmount(at, lazy=True)
    ok = False
    if disk.fstype not in READ_ONLY:
        ok, _ = _mount(disk, at, "rw,noatime")
    found.rw = ok
    if not ok:
        ok, why = _mount(disk, at, GENTLE.get(disk.fstype, "ro"))
        if not ok:
            raise OSError("could not mount %s: %s" % (disk.dev, why))
    join = lambda rel: os.path.normpath(os.path.join(at, rel))  # noqa: E731
    found.root, found.vault, found.probe = join(rel_root), join(rel_vault), None
    found.code = join(rel_code) if rel_code else None
    if found.code and not is_code(found.code):
        found.code = None
    return found


def still_there(found):
    """False once the drive was pulled out."""
    if found.disk and not os.path.exists(found.disk.dev):
        return False
    return os.path.isdir(os.path.join(found.vault, ".genesis"))
