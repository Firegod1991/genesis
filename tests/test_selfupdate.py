"""Genesis brings itself up to date: only the files that changed come down, each is checked before anything changes,
a copy is never taken back to an older release, nothing outside the program is touched, a git clone is left to git.
Then the dashboard's Update button, and newer versions of what the drive carries. GitHub is stood in for."""

import hashlib
import json
import os
import shutil
import stat
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "dashboard"))

from genesis import catalog, picker, selfupdate  # noqa: E402
from genesis.util import read_json, write_json  # noqa: E402

OLD, NEW = "a" * 40, "b" * 40


def write(root, path, data):
    full = os.path.join(root, *path.split("/"))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "wb") as f:
        f.write(data)


def read(root, path):
    with open(os.path.join(root, *path.split("/")), "rb") as f:
        return f.read()


class Release(BaseHTTPRequestHandler):
    """GitHub as an update sees it: the newest release's list, and each file as git has it at its commit."""
    listing, files, asked = {}, {}, []

    def log_message(self, *args):
        pass

    def do_GET(self):
        Release.asked.append(self.path)
        if self.path == "/list.json":
            body = json.dumps(Release.listing).encode()
        else:
            commit, _, path = self.path.lstrip("/").partition("/")
            body = Release.files.get((commit, urllib.parse.unquote(path)))
        if body is None:
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class SelfUpdate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Release)
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        cls.base = "http://127.0.0.1:%d" % cls.httpd.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def setUp(self):
        here = mock.patch.dict(os.environ, {"no_proxy": "127.0.0.1,localhost", "NO_PROXY": "127.0.0.1,localhost"})
        here.start()
        self.addCleanup(here.stop)
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        old = {"README.md": b"old readme\n", "genesis/x.py": b"same\n", "genesis/gone.py": b"taken away later\n",
               "Start Genesis.cmd": b"@echo old\r\n", "bin/genesis": b"#!/bin/sh\necho old\n"}
        for path, data in old.items():
            write(self.root, path, data)
        write(self.root, "vault/zim/water.zim", b"a book")
        write(self.root, "python/python.exe", b"MZ")
        write(self.root, "my notes.txt", b"mine")
        self.old = selfupdate.manifest(self.root, list(old), executable=("bin/genesis",), commit=OLD, when=100)
        write_json(os.path.join(self.root, selfupdate.MANIFEST), self.old)
        git = {"README.md": b"new readme\n", "genesis/x.py": b"same\n", "genesis/new.py": b"print('new')\n",
               "Start Genesis.cmd": b"@echo new\n", "bin/genesis": b"#!/bin/sh\necho new\n"}
        made = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, made, ignore_errors=True)
        for path, data in git.items():
            write(made, path, data)
        Release.listing = selfupdate.manifest(made, list(git), executable=("bin/genesis",), commit=NEW, when=200)
        Release.files = {(NEW, p): d for p, d in git.items()}
        Release.asked = []
        self.url, self.raw = self.base + "/list.json", self.base + "/{commit}/{path}"

    def apply(self, **kw):
        return selfupdate.apply(self.root, url=self.url, files=self.raw, say=lambda m: None, **kw)

    def test_the_check_says_what_an_update_would_bring_and_changes_nothing(self):
        with mock.patch.object(selfupdate, "system", return_value="linux"):
            c = selfupdate.check(self.root, url=self.url)
        self.assertEqual((c["kind"], c["available"], c["files"], c["removed"]), ("files", True, 3, 1))
        self.assertEqual(c["bytes"], len(b"new readme\n") + len(b"print('new')\n") + len(b"#!/bin/sh\necho new\n"))
        self.assertEqual((c["commit"], c["newest_commit"], c["time"], c["newest_time"]), (OLD, NEW, 100, 200))
        self.assertEqual(read(self.root, "README.md"), b"old readme\n")

    def test_only_what_changed_comes_down_and_everything_else_stays(self):
        with mock.patch.object(selfupdate, "system", return_value="linux"):
            out = self.apply()
        self.assertEqual((out["changed"], out["files"], out["removed"], out["to"]), (True, 3, 1, NEW))
        self.assertEqual(read(self.root, "README.md"), b"new readme\n")
        self.assertEqual(read(self.root, "genesis/new.py"), b"print('new')\n")
        self.assertFalse(os.path.exists(os.path.join(self.root, "genesis", "gone.py")), "a file the release dropped")
        self.assertNotIn("/%s/genesis/x.py" % NEW, Release.asked, "a file that did not change is not brought down")
        for path, data in (("vault/zim/water.zim", b"a book"), ("python/python.exe", b"MZ"), ("my notes.txt", b"mine"),
                           ("Start Genesis.cmd", b"@echo old\r\n")):
            self.assertEqual(read(self.root, path), data, path + " is not the program's, or not this system's")
        self.assertEqual(selfupdate.installed(self.root)["commit"], NEW)
        self.assertFalse(os.path.exists(os.path.join(self.root, selfupdate.STAGE)))
        if os.name != "nt":
            self.assertTrue(os.stat(os.path.join(self.root, "bin", "genesis")).st_mode & stat.S_IXUSR)
        self.assertEqual(self.apply()["changed"], False, "up to date now")

    def test_windows_gets_its_command_files_with_their_own_line_endings(self):
        with mock.patch.object(selfupdate, "system", return_value="windows"):
            out = self.apply()
        self.assertEqual(out["files"], 4, "every download carries bin/genesis; only Windows' carries the command file")
        self.assertEqual(read(self.root, "Start Genesis.cmd"), b"@echo new\r\n")

    def test_a_copy_is_never_taken_back_to_an_older_release(self):
        Release.listing = dict(Release.listing, time=50)
        self.assertFalse(selfupdate.check(self.root, url=self.url)["available"])
        self.assertFalse(self.apply()["changed"])
        self.assertEqual(read(self.root, "README.md"), b"old readme\n")

    def test_a_file_that_does_not_come_down_as_listed_changes_nothing(self):
        Release.files[(NEW, "README.md")] = b"something else\n"
        with mock.patch.object(selfupdate, "system", return_value="linux"), self.assertRaises(OSError):
            self.apply()
        self.assertEqual(read(self.root, "genesis/gone.py"), b"taken away later\n")
        self.assertFalse(os.path.exists(os.path.join(self.root, "genesis", "new.py")), "nothing goes in until all is right")
        self.assertEqual(selfupdate.installed(self.root)["commit"], OLD)
        self.assertFalse(os.path.exists(os.path.join(self.root, selfupdate.STAGE)))

    def test_a_list_never_reaches_outside_the_program(self):
        bad = dict(Release.listing["files"])
        for path in ("../evil.txt", "vault/zim/water.zim", "python/python.exe", "/etc/passwd", ".git/config",
                     "genesis/../../x", "C:/x", "a\\b", selfupdate.MANIFEST):
            bad[path] = {"size": 1, "sha256": "0" * 64}
        bring, _ = selfupdate.plan(self.root, dict(Release.listing, files=bad), self.old, sysname="linux")
        self.assertEqual(sorted(p for p, _ in bring), ["README.md", "bin/genesis", "genesis/new.py"])
        self.assertTrue(selfupdate.safe("dashboard/static/update.js"))

    def test_a_copy_with_no_list_of_its_own_takes_the_release(self):
        os.remove(os.path.join(self.root, selfupdate.MANIFEST))
        with mock.patch.object(selfupdate, "system", return_value="linux"):
            out = self.apply()
        self.assertEqual((out["files"], out["removed"]), (3, 0), "nothing is taken away without a list saying it was ours")
        self.assertTrue(os.path.exists(os.path.join(self.root, "genesis", "gone.py")))

    def test_a_git_clone_is_left_to_git(self):
        write(self.root, ".git/HEAD", b"ref: refs/heads/main\n")
        write(self.root, ".git/packed-refs", ("# pack-refs\n%s refs/heads/main\n" % NEW).encode())
        self.assertEqual(selfupdate.running(self.root), {"kind": "git", "commit": NEW})
        write(self.root, ".git/refs/heads/main", (OLD + "\n").encode())
        c = selfupdate.check(self.root, url=self.url)
        self.assertEqual((c["kind"], c["commit"], c["available"]), ("git", OLD, False))
        self.assertEqual(Release.asked, [], "a git clone does not ask the releases page")
        with mock.patch.object(selfupdate.shutil, "which", return_value=None), self.assertRaises(OSError):
            self.apply()

    def test_the_dashboard_starts_an_update_in_the_background(self):
        started = []

        class Proc:
            pid = os.getpid()

        with mock.patch.object(selfupdate.subprocess, "Popen", side_effect=lambda cmd, **kw: started.append((cmd, kw)) or Proc()), \
                mock.patch.object(selfupdate.tempfile, "gettempdir", return_value=self.root):
            st = selfupdate.start(self.root, python="py")
            self.assertEqual((st["job"], st["running"]), (True, True))
            with self.assertRaises(ValueError):
                selfupdate.start(self.root, python="py")
            self.assertEqual(started[0][0], ["py", "-m", "genesis.selfupdate", "run", self.root])
            with mock.patch.object(selfupdate, "system", return_value="linux"), \
                    mock.patch.object(selfupdate, "LATEST", self.url), mock.patch.object(selfupdate, "RAW", self.raw), \
                    mock.patch("builtins.print"):
                self.assertEqual(selfupdate.run(self.root), 0)
            st = selfupdate.status(self.root)
            self.assertEqual((st["running"], st["result"]["code"], st["result"]["to"]), (False, 0, NEW))


LOCKED = [
    ("survival", "water_book", {"kind": "zim", "dest": "zim", "tier": "seed", "version": "2", "lang": "eng",
                                "title": "Water", "files": [{"filename": "water.zim", "size": 300}]}),
    ("survival", "big_book", {"kind": "zim", "dest": "zim", "tier": "ark", "version": "1", "lang": "eng",
                              "title": "Big", "files": [{"filename": "big.zim", "size": 5000}]}),
]


class NewerVersionsOnTheDrive(unittest.TestCase):
    def setUp(self):
        self.vault = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.vault, ignore_errors=True)
        os.makedirs(os.path.join(self.vault, ".genesis"))
        for p in (mock.patch.object(catalog, "all_locked", side_effect=lambda packs=None: iter(LOCKED)),
                  mock.patch("genesis.util.memory", return_value=(16e9, None)),
                  mock.patch.object(catalog, "load_pack", side_effect=lambda n: {"title": n, "items": []})):
            p.start()
            self.addCleanup(p.stop)

    def test_a_newer_version_of_what_the_drive_carries_is_an_update(self):
        write_json(os.path.join(self.vault, ".genesis", "state.json"), {"water_book": {"version": "1", "files": ["zim/water.zim"]}})
        self.assertEqual(picker.options(self.vault)["updates"], {"bytes": 300, "to_get": 300, "items": 1, "of": 1, "unsized": 0})
        self.assertEqual([i for _, i, _, _ in picker.chosen(self.vault, [{"set": "updates"}])], ["water_book"],
                         "the big book is not on the drive: getting it is Get more's, not an update")
        write_json(os.path.join(self.vault, ".genesis", "state.json"), {"water_book": {"version": "2", "files": ["zim/water.zim"]}})
        self.assertEqual(picker.options(self.vault)["updates"]["items"], 0)


class TheUpdateButton(unittest.TestCase):
    def setUp(self):
        import server
        self.server = server
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.addCleanup(self.httpd.server_close)
        self.addCleanup(self.httpd.shutdown)
        self.base = "http://127.0.0.1:%d" % self.httpd.server_address[1]
        server._cache.clear()
        news = {"kind": "files", "commit": OLD, "time": 100, "available": True, "files": 3, "removed": 1, "bytes": 40,
                "newest_commit": NEW, "newest_time": 200, "writable": True}
        for p in (mock.patch.object(selfupdate, "check", return_value=news),
                  mock.patch.object(selfupdate, "status", return_value={"job": False, "running": False}),
                  mock.patch.object(selfupdate, "running", return_value={"kind": "files", "commit": OLD, "time": 100}),
                  mock.patch.object(server, "RUNNING", {"kind": "files", "commit": OLD, "time": 100}),
                  mock.patch.object(server, "restart_soon")):
            p.start()
            self.addCleanup(p.stop)

    def call(self, path, data=None):
        req = urllib.request.Request(self.base + path, data=None if data is None else json.dumps(data).encode(),
                                     headers={"Content-Type": "application/json"} if data is not None else {})
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_only_the_box_itself_running_from_its_own_folder_may_update(self):
        with mock.patch.object(self.server, "BARE", False):
            status, got = self.call("/api/update")
            self.assertEqual((status, got["available"], got["can"]), (200, True, False))
            self.assertIn("genesis update", got["why"])
            self.assertEqual(self.call("/api/update/start", {})[0], 403)
        with mock.patch.object(self.server, "BARE", True):
            self.assertTrue(self.call("/api/update")[1]["can"])
            with mock.patch.object(self.server, "_here", return_value=False):
                status, got = self.call("/api/update/start", {})
                self.assertEqual(status, 403)
                self.assertIn("at the box itself", got["error"])
            with mock.patch.object(selfupdate, "start", return_value={"job": True, "running": True}) as start:
                self.assertEqual(self.call("/api/update/start", {}), (200, {"job": True, "running": True}))
            self.assertEqual(start.call_args[0][0], self.server.ROOT)
            with mock.patch.object(selfupdate, "start", side_effect=ValueError("an update is already running")):
                self.assertEqual(self.call("/api/update/start", {})[0], 409)

    def test_once_the_new_genesis_is_in_place_the_dashboard_starts_again_with_it(self):
        done = {"job": True, "running": False, "result": {"code": 0, "changed": True, "to": NEW}}
        with mock.patch.object(self.server, "BARE", True), mock.patch.object(selfupdate, "status", return_value=done), \
                mock.patch.object(selfupdate, "running", return_value={"kind": "files", "commit": NEW, "time": 200}):
            status, got = self.call("/api/update")
        self.assertEqual((status, got["restarting"], got["running_commit"]), (200, True, OLD))
        self.assertEqual(self.server.restart_soon.call_count, 1)
        status, got = self.call("/api/update")
        self.assertNotIn("restarting", got, "the same program as it started with: nothing to start again for")


if __name__ == "__main__":
    unittest.main()
