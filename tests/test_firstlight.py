"""Firstlight: the Genesis drive found on any disk, the console that answers from the books, the boot service
that ties them together. Everything here runs with no disk, no network and no model: lsblk, the dashboard
and the model server are stood in for."""

import io
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from firstlight import api, config, console, drives, library, net, reading  # noqa: E402
from firstlight import term as T  # noqa: E402
from firstlight import up  # noqa: E402


def touch(path, text=""):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def genesis_program(where):
    for rel in (("bin", "genesis"), ("genesis", "__main__.py"), ("dashboard", "server.py")):
        touch(os.path.join(where, *rel))


class Screen(T.Term):
    """A terminal that writes into a string: no color, eighty columns."""

    def __init__(self, keys=""):
        super().__init__(out=io.StringIO(), inp=io.StringIO(keys), depth=0)
        self.unicode = True

    @property
    def cols(self):
        return 80

    @property
    def rows(self):
        return 24

    def text(self):
        return self.out.getvalue()


# ---------------------------------------------------------------- finding the drive

class FindingTheDrive(unittest.TestCase):
    def setUp(self):
        self.top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.top, ignore_errors=True)

    def test_a_drive_filled_by_genesis_is_found_with_its_program_and_what_it_holds(self):
        vault = os.path.join(self.top, "vault")
        os.makedirs(os.path.join(vault, ".genesis"))
        for name in ("a.zim", "b.zim", "notes.txt"):
            touch(os.path.join(vault, "zim", name))
        touch(os.path.join(vault, "models", "ollama", "models", "manifests", "registry.ollama.ai", "library", "qwen3", "0.6b"))
        os.makedirs(os.path.join(vault, "documents"))
        genesis_program(os.path.join(self.top, "genesis"))
        found = drives.probe_tree(self.top)
        self.assertEqual(found.vault, vault)
        self.assertEqual(found.code, os.path.join(self.top, "genesis"))
        self.assertEqual((found.books, found.models, found.documents), (2, 1, True))
        self.assertIn("2 books, 1 model", found.describe())

    def test_a_vault_one_folder_down_is_found_and_a_folder_without_genesis_is_not(self):
        self.assertIsNone(drives.probe_tree(self.top))
        os.makedirs(os.path.join(self.top, "Backups", "vault", ".genesis"))
        found = drives.probe_tree(self.top)
        self.assertEqual(found.vault, os.path.join(self.top, "Backups", "vault"))
        self.assertIsNone(found.code)

    def test_a_vault_named_at_the_top_of_a_stick_is_found(self):
        os.makedirs(os.path.join(self.top, ".genesis"))
        os.makedirs(os.path.join(self.top, "zim"))
        self.assertEqual(drives.probe_tree(self.top).vault, self.top)

    def test_the_git_layout_with_the_vault_inside_the_program_is_found(self):
        genesis_program(self.top)
        os.makedirs(os.path.join(self.top, "vault", ".genesis"))
        self.assertEqual(drives.probe_tree(self.top).code, self.top)

    def test_the_drive_with_the_most_books_wins(self):
        small = drives.Found("/a", "/a/vault", books=2)
        big = drives.Found("/b", "/b/vault", books=409, models=3)
        self.assertIs(drives.best([small, big]), big)
        self.assertIsNone(drives.best([]))

    def test_the_stick_carries_a_genesis_only_when_its_vault_holds_something(self):
        genesis_program(self.top)
        os.makedirs(os.path.join(self.top, "vault", ".genesis"))
        self.assertIsNone(drives.pocket(self.top))
        touch(os.path.join(self.top, "vault", "zim", "water.zim"))
        carried = drives.pocket(self.top)
        self.assertTrue(carried.pocket)
        self.assertEqual(carried.code, self.top)


LSBLK = [
    {"name": "sda", "path": "/dev/sda", "fstype": None, "size": 1000204886016, "type": "disk", "tran": "usb",
     "rm": False, "model": "My Passport 2626", "mountpoints": [None],
     "children": [{"name": "sda1", "path": "/dev/sda1", "fstype": "ext4", "label": "GENESIS",
                   "size": 1000202788864, "type": "part", "mountpoints": [None]}]},
    {"name": "sdb", "path": "/dev/sdb", "fstype": "iso9660", "label": "FIRSTLIGHT", "size": 16e9, "type": "disk",
     "tran": "usb", "rm": True, "mountpoints": ["/run/live/medium"],
     "children": [{"name": "sdb2", "path": "/dev/sdb2", "fstype": "vfat", "size": 5e6, "type": "part"}]},
    {"name": "nvme0n1", "path": "/dev/nvme0n1", "type": "disk", "size": 512e9, "mountpoints": [None],
     "children": [{"name": "nvme0n1p3", "path": "/dev/nvme0n1p3", "fstype": "BitLocker", "type": "part"},
                  {"name": "nvme0n1p4", "path": "/dev/nvme0n1p4", "fstype": "ntfs", "type": "part", "mountpoint": None}]},
    {"name": "sr0", "path": "/dev/sr0", "fstype": "iso9660", "type": "rom"},
]


class TheDisksTheMachineSees(unittest.TestCase):
    def test_every_filesystem_knows_the_disk_it_sits_on(self):
        found = {d.name: d for d in drives.disks(LSBLK)}
        self.assertEqual(found["sda1"].disk, "sda")
        self.assertEqual(found["sda1"].model, "My Passport 2626")
        self.assertEqual(found["sda1"].describe(), "GENESIS (sda1, ext4, 1.0 TB)")
        self.assertTrue(found["sdb2"].removable)

    def test_the_stick_firstlight_started_from_locked_disks_and_discs_are_passed_over(self):
        mounts = [("/dev/sdb", "/run/live/medium", "iso9660")]
        names = [d.name for d in drives.candidates(drives.disks(LSBLK), mounts)]
        self.assertEqual(names, ["sda1", "nvme0n1p4"])

    def test_a_disk_is_mounted_read_only_and_gently_to_be_looked_at_and_let_go_when_it_holds_no_genesis(self):
        probe = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, probe, ignore_errors=True)
        calls = []

        def run(cmd, timeout=60, env=None, data=None):
            calls.append(cmd)
            if cmd[0] == "mount":
                os.makedirs(os.path.join(cmd[-1], "vault", ".genesis"), exist_ok=cmd[-2] == "/dev/sda1")
                if cmd[-2] != "/dev/sda1":
                    shutil.rmtree(os.path.join(cmd[-1], "vault"))
            return 0, ""
        with mock.patch.object(drives, "run", side_effect=run), mock.patch.object(drives, "_mountinfo", return_value=[]):
            found = drives.scan(probe, look_in_homes=False, found_disks=drives.disks(LSBLK))
        mounts = [c for c in calls if c[0] == "mount"]
        self.assertIn(["mount", "-t", "ext4", "-o", "ro,noload", "/dev/sda1", os.path.join(probe, "sda1")], mounts)
        self.assertEqual([c[2] for c in mounts if c[-2] == "/dev/nvme0n1p4"][:1], ["ntfs3"])
        self.assertEqual([f.disk.name for f in found], ["sda1"])
        self.assertIn(["umount", os.path.join(probe, "nvme0n1p4")], calls)


# ---------------------------------------------------------------- the screen

class TheScreen(unittest.TestCase):
    def test_the_banner_is_three_lines_of_half_blocks(self):
        rows = T.banner_rows("FIRSTLIGHT")
        self.assertEqual(len(rows), 3)
        self.assertTrue(set("".join(rows)) <= set("█▀▄ "))
        self.assertLessEqual(max(len(r) for r in rows), 50)

    def test_a_qr_code_is_drawn_two_rows_to_a_line_inside_a_quiet_border(self):
        rows = T.qr_rows(3, lambda x, y: x == y, border=1)
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0], " ▄   ")
        self.assertEqual(rows[1], "  ▀▄ ")

    def test_streamed_words_wrap_and_markdown_is_drawn_plain(self):
        screen = Screen()
        flow = T.Flow(screen)
        for part in ["### Boil", " it\n\n", "- Bring water to a **rolling", " boil** for one minute. " * 6, "\n1. Let it cool"]:
            flow.feed(part)
        flow.close()
        lines = screen.text().splitlines()
        self.assertEqual(lines[0], "  Boil it")
        self.assertEqual(lines[1], "")
        self.assertTrue(lines[2].startswith("  • Bring water to a rolling boil"))
        self.assertTrue(all(len(line) <= 80 for line in lines))
        self.assertTrue(lines[3].startswith("    "), "a wrapped bullet hangs under its words")
        self.assertNotIn("*", screen.text())
        self.assertEqual(lines[-1], "  1. Let it cool")

    def test_wide_characters_count_twice(self):
        self.assertEqual(T.width("ab"), 2)
        self.assertEqual(T.width("水"), 2)
        self.assertEqual(T.width("\x1b[1mok\x1b[0m"), 2)

    def test_lines_are_read_off_a_pipe_when_there_is_no_terminal(self):
        screen = Screen("first\nsecond\n")
        ed = T.Editor(screen)
        self.assertEqual(ed.read("> "), "first")
        self.assertEqual(ed.read("> "), "second")
        with self.assertRaises(EOFError):
            ed.read("> ")

    def test_a_think_block_never_reaches_the_screen(self):
        self.assertEqual(console.unthink("<think>hmm</think>\n\nBoil it."), "Boil it.")
        self.assertEqual(console.unthink("<think>still going"), "")
        self.assertEqual(console.held_back("Boil it <thi"), 4)
        self.assertEqual(console.held_back("Boil it."), 0)


# ---------------------------------------------------------------- reading closer

GUIDE = """<html><head><title>Water</title></head><body><h1>Water: find it, make it safe, store it</h1>
<p>A person can live about three days without water.</p>
<h2>2. Boil it: the surest way</h2><p>Bring it to a rolling boil for one minute. Let it cool covered.</p>
<h2>3. Or bleach</h2><p>Plain, unscented household bleach, eight drops a gallon, then wait thirty minutes.</p>
<script>var x = 1;</script></body></html>"""


class ReadingCloser(unittest.TestCase):
    def test_a_question_keeps_the_words_that_carry_it(self):
        self.assertEqual(library.keywords("How do I make the water safe to drink?"), ["make", "water", "safe", "drink"])

    def test_pages_become_text_with_their_headings_and_never_their_scripts(self):
        title, text = reading.html_text(GUIDE)
        self.assertEqual(title, "Water")
        self.assertIn("## 2. Boil it: the surest way", text)
        self.assertNotIn("var x", text)

    def test_a_table_is_read_a_row_at_a_time_with_its_column_names(self):
        page = ("<h2>3. Or bleach</h2><table><thead><tr><th>Water</th><th>Bleach of 6%</th><th>Bleach of 8.25%</th></tr></thead>"
                "<tbody><tr><td>1 quart or 1 liter</td><td>2 drops</td><td>2 drops</td></tr>"
                "<tr><td>1 gallon</td><td>8 drops</td><td>6 drops</td></tr></tbody></table><p>Stir and wait 30 minutes before you drink it.</p>")
        _, text = reading.html_text(page)
        self.assertIn("1 gallon: Bleach of 6% 8 drops; Bleach of 8.25% 6 drops", text.splitlines())
        passages = library.chunks(text)
        self.assertIn("3. Or bleach: 1 quart or 1 liter: Bleach of 6% 2 drops; Bleach of 8.25% 2 drops", passages,
                      "a row stays whole, under its heading, never run into the next one")

    def test_under_an_answer_that_gives_an_amount_the_source_lines_are_shown_as_written(self):
        excerpts = [{"title": "Water", "text": "3. Or bleach: 1 quart or 1 liter: Bleach of 6% 2 drops; Bleach of 8.25% 2 drops\n"
                     "3. Or bleach: 1 gallon: Bleach of 6% 8 drops; Bleach of 8.25% 6 drops\nBoil it for one minute."}]
        lines = [line for _, line in console.as_written("Add 2 drops per gallon and wait.", excerpts)]
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[1].endswith("1 gallon: Bleach of 6% 8 drops; Bleach of 8.25% 6 drops"))
        self.assertEqual(console.as_written("Boil it for one minute.", excerpts), [], "no amount, nothing to set beside it")

    def test_every_passage_carries_the_heading_it_sits_under(self):
        passages = library.chunks(reading.html_text(GUIDE)[1])
        self.assertIn("2. Boil it: the surest way: Bring it to a rolling boil for one minute. Let it cool covered.", passages)
        self.assertFalse(any(p.startswith("##") for p in passages))

    def test_the_ranker_finds_the_passage_that_answers(self):
        passages = [(0, "Radio frequencies for calling for help on the marine band."),
                    (0, "Boil water for one minute to make it safe to drink."),
                    (0, "Store water in clean containers away from sunlight.")]
        ranked = sorted(library.Ranker(passages).rank({library.stem(w) for w in ("safe", "drink", "water")}),
                        reverse=True)
        self.assertEqual(ranked[0][1], 1)

    def test_a_short_guide_named_for_the_question_is_handed_over_whole(self):
        class Fake:
            def page(self, hit):
                if hit["href"].endswith("water.html"):
                    return "Water", GUIDE.encode(), "text/html"
                return "Radio", b"<p>Channel 16 is for distress calls at sea.</p>", "text/html"
        hits = [{"kind": "manual", "title": "Radio card", "href": "/documents/radio.html"},
                {"kind": "manual", "title": "Water: find it, make it safe, store it", "href": "/documents/water.html"}]
        with tempfile.TemporaryDirectory() as run, mock.patch.object(config, "RUN", run):
            excerpts, used = library.gather(Fake(), "how do I make water safe to drink", hits)
        joined = " ".join(e["text"] for e in excerpts)
        self.assertIn("rolling boil for one minute", joined)
        self.assertIn("eight drops a gallon", joined)
        self.assertEqual(used[0]["title"], "Water: find it, make it safe, store it")
        self.assertTrue(all(len(e["text"]) <= library.EXCERPT for e in excerpts))


# ---------------------------------------------------------------- the console against a dashboard

class Dashboard(BaseHTTPRequestHandler):
    asked, posted = [], []
    update = [{"kind": "files", "available": False, "can": True, "time": 100}]
    get_more = {"can": True, "options": {"updates": {"items": 0, "to_get": 0}}, "status": {"running": False}}

    def log_message(self, *args):
        pass

    def _send(self, body, kind="application/json", status=200):
        body = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            return self._send(b"<html><title>Genesis</title></html>", "text/html")
        if self.path.startswith("/api/find"):
            return self._send({"hits": [{"kind": "manual", "title": "Water: find it, make it safe, store it",
                                         "href": "/documents/water/water.html", "text": "How to make it safe."}]})
        if self.path == "/api/ai/models":
            return self._send({"running": True, "models": [{"name": "qwen3:0.6b", "bytes": 522e6, "use": "everyday questions"}]})
        if self.path == "/api/phone":
            return self._send({"links": ["http://10.42.0.1:8080/"]})
        if self.path == "/api/services":
            return self._send([{"id": "kiwix", "public": 8081}])
        if self.path == "/documents/water/water.html":
            return self._send(GUIDE.encode(), "text/html")
        if self.path.startswith("/api/update"):
            return self._send(Dashboard.update.pop(0) if len(Dashboard.update) > 1 else Dashboard.update[0])
        if self.path.startswith("/api/get"):
            return self._send(Dashboard.get_more)
        return self._send({"error": "unknown"}, status=404)

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path in ("/api/update/start", "/api/get/start"):
            Dashboard.posted.append((self.path, body))
            return self._send({"job": True, "running": True})
        Dashboard.asked.append(body)
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.end_headers()
        for word in ["<think>", "a moment", "</think>", "Bring it to a ", "**rolling boil**", " for one minute."]:
            self.wfile.write(json.dumps({"message": {"content": word}, "done": False}).encode() + b"\n")
        self.wfile.write(json.dumps({"done": True, "eval_count": 12, "eval_duration": 2e9}).encode() + b"\n")


class TheConsole(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Dashboard)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = "http://127.0.0.1:%d" % cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def setUp(self):
        self.run_dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.run_dir, ignore_errors=True)
        patcher = mock.patch.object(config, "RUN", self.run_dir)
        patcher.start()
        self.addCleanup(patcher.stop)
        Dashboard.asked.clear()
        Dashboard.posted.clear()

    def test_a_question_is_answered_from_the_passages_inside_the_guide_with_its_source(self):
        screen = Screen()
        c = console.Console(at=self.url, term=screen)
        answer = c.ask("how do I make water safe to drink")
        self.assertEqual(answer, "Bring it to a **rolling boil** for one minute.")
        out = screen.text()
        self.assertIn("  Bring it to a rolling boil for one minute.", out)
        self.assertNotIn("a moment", out)
        self.assertIn("From the library", out)
        self.assertIn(" 1  Water: find it, make it safe, store it", out)
        self.assertIn("6.0 tokens a second", out)
        sent = Dashboard.asked[0]
        self.assertEqual(sent["model"], "qwen3:0.6b")
        asked = sent["messages"][-1]["content"]
        self.assertTrue(asked.startswith("Excerpts from the library on this box:\n[Water: find it"))
        self.assertIn("rolling boil for one minute", asked)
        self.assertIn(console.EXACT, asked)
        self.assertTrue(asked.endswith("Question: how do I make water safe to drink"))
        self.assertEqual(c.messages[-2], {"role": "user", "content": "how do I make water safe to drink"})
        self.assertEqual(c.messages[-1]["role"], "assistant")

    def test_commands_find_read_and_help(self):
        screen = Screen(keys="q\n")
        c = console.Console(at=self.url, term=screen)
        c.handle("/find water")
        c.handle("/read 1")
        c.handle("/h")
        c.handle("/nosuch")
        out = screen.text()
        self.assertIn("Water: find it, make it safe, store it", out)
        self.assertIn("2. Boil it: the surest way", out)
        self.assertIn("/phone", out)
        self.assertNotIn("/shell", out, "commands for the box itself are not offered across the network")
        self.assertIn("No command /nosuch", out)

    def test_the_phone_code_is_drawn_when_the_genesis_program_is_at_hand(self):
        maker = mock.Mock()
        maker.QrCode.encode_text.return_value.get_size.return_value = 21
        maker.QrCode.encode_text.return_value.get_module.side_effect = lambda x, y: (x + y) % 2 == 0
        screen = Screen()
        c = console.Console(at=self.url, term=screen)
        with mock.patch.object(console, "_genesis_module", return_value=maker):
            c.handle("/phone")
        self.assertIn("http://10.42.0.1:8080/", screen.text())
        self.assertIn("▀", screen.text())

    def test_update_says_so_when_everything_is_the_newest(self):
        screen = Screen()
        c = console.Console(term=screen)
        c.g = api.Genesis(self.url)
        c.cmd_update("")
        self.assertIn("Genesis is up to date.", screen.text())
        self.assertIn("Everything on the drive is the newest version the catalog knows.", screen.text())
        self.assertEqual(Dashboard.posted, [])

    def test_update_brings_the_new_genesis_then_asks_about_the_drive(self):
        Dashboard.update = [{"kind": "files", "available": True, "can": True, "files": 3, "bytes": 4000, "running_commit": "a"},
                            {"kind": "files", "job": {"job": True, "running": True}, "running_commit": "a"},
                            {"kind": "files", "job": {"job": True, "running": False,
                                                      "result": {"code": 0, "changed": True, "files": 3, "to": "b"}},
                             "running_commit": "b"}]
        Dashboard.get_more = {"can": True, "options": {"updates": {"items": 2, "to_get": 9e9}}, "status": {"running": False}}
        self.addCleanup(setattr, Dashboard, "update", [{"kind": "files", "available": False, "can": True, "time": 100}])
        self.addCleanup(setattr, Dashboard, "get_more", {"can": True, "options": {"updates": {"items": 0, "to_get": 0}},
                                                        "status": {"running": False}})
        screen = Screen(keys="n\n")
        c = console.Console(term=screen)
        c.g = api.Genesis(self.url)
        with mock.patch.object(console.time, "sleep"):
            c.cmd_update("")
        out = screen.text()
        self.assertIn("A newer Genesis is out: 3 files to bring", out)
        self.assertIn("Genesis brought up to date: 3 files came down.", out)
        self.assertIn("Newer versions of 2 things on the drive, 9.0 GB", out)
        self.assertIn("Left as they are.", out)
        self.assertEqual([path for path, _ in Dashboard.posted], ["/api/update/start"], "the drive's things only when asked")

    def test_nothing_answering_is_said_plainly(self):
        screen = Screen()
        c = console.Console(at="http://127.0.0.1:9", term=screen)
        c.ask("water")
        self.assertIn("not running yet", screen.text())


# ---------------------------------------------------------------- the boot service

class TheBootService(unittest.TestCase):
    def setUp(self):
        self.run_dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.run_dir, ignore_errors=True)
        for name, value in (("RUN", self.run_dir), ("MOUNT", os.path.join(self.run_dir, "genesis")),
                            ("POCKET", os.path.join(self.run_dir, "pocket"))):
            p = mock.patch.object(config, name, value)
            p.start()
            self.addCleanup(p.stop)
        quiet = mock.patch.object(up, "log")
        quiet.start()
        self.addCleanup(quiet.stop)
        for target, value in ((up.net, "online"), (up.net, "wifi_devices"), (up.net, "addresses")):
            p = mock.patch.object(target, value, return_value=[] if value != "online" else True)
            p.start()
            self.addCleanup(p.stop)

    def state(self):
        with open(config.state_path()) as f:
            return json.load(f)

    def test_the_drive_found_is_started_and_the_console_is_told(self):
        drive = drives.Found("/media/x", "/media/x/vault", "/media/x/genesis", books=409, models=3,
                             disk=drives.Disk("sda1", "/dev/sda1", "ext4", "GENESIS", 1e12))
        drive.rw = True
        s = up.Supervisor(settings={"hotspot": "off", "wait": "20"})
        with mock.patch.object(up.drives, "is_code", return_value=True), \
                mock.patch.object(up.box, "start", return_value=(0, "started dashboard on port 8080\nnot started: the assistant (no models)")) as start, \
                mock.patch.object(up.box, "running", return_value={"dashboard": True, "library": True, "assistant": False}):
            s.use(drive)
        start.assert_called_once_with("/media/x/genesis", "/media/x/vault")
        st = self.state()
        self.assertEqual((st["phase"], st["mode"]), ("ready", "drive"))
        self.assertIn("not started: the assistant (no models)", st["genesis"]["said"])
        texts = [e["text"] for e in st["events"]]
        self.assertTrue(any(t.startswith("Found GENESIS (sda1, ext4, 1.0 TB): 409 books, 3 models") for t in texts))
        self.assertTrue(any(t.startswith("Genesis is up") for t in texts))

    def test_with_no_drive_the_stick_s_own_genesis_starts_after_the_wait(self):
        carried = drives.Found(config.POCKET, os.path.join(config.POCKET, "vault"), config.POCKET, books=10, pocket=True)
        s = up.Supervisor(settings={"hotspot": "off", "wait": "0"})
        with mock.patch.object(up, "_fingerprint", return_value=()), \
                mock.patch.object(up.drives, "scan", return_value=[]), \
                mock.patch.object(up.drives, "pocket", return_value=carried), \
                mock.patch.object(up.drives, "is_code", return_value=True), \
                mock.patch.object(up.box, "start", return_value=(0, "")), \
                mock.patch.object(up.box, "running", return_value={"dashboard": True}):
            s.step(began=0, wait=0)
        self.assertEqual(self.state()["mode"], "pocket")

    def test_with_nothing_at_all_it_waits_and_says_so(self):
        s = up.Supervisor(settings={"hotspot": "off", "wait": "0"})
        with mock.patch.object(up, "_fingerprint", return_value=()), \
                mock.patch.object(up.drives, "scan", return_value=[]), \
                mock.patch.object(up.drives, "pocket", return_value=None):
            s.step(began=0, wait=0)
            s.step(began=0, wait=0)
        st = self.state()
        self.assertEqual(st["phase"], "waiting")
        self.assertEqual(sum("No Genesis drive yet" in e["text"] for e in st["events"]), 1)

    def test_a_drive_pulled_out_stops_genesis_and_lets_it_go(self):
        drive = drives.Found("/media/x", "/media/x/vault", "/media/x/genesis", books=1)
        s = up.Supervisor(settings={"hotspot": "off"})
        s.current, s.code = drive, "/media/x/genesis"
        with mock.patch.object(up.drives, "still_there", return_value=False), \
                mock.patch.object(up.box, "running", return_value={"dashboard": False}), \
                mock.patch.object(up.box, "stop", return_value=(0, "")) as stop:
            s.step(began=0, wait=20)
        stop.assert_called_once()
        self.assertIsNone(s.current)
        self.assertEqual(self.state()["phase"], "looking")

    def test_no_network_and_a_wifi_card_make_the_box_a_hotspot_once_the_grace_is_over(self):
        s = up.Supervisor(settings={"hotspot": "auto"})
        s.current, s.code = drives.Found("/m", "/m/vault", "/m/genesis"), "/m/genesis"
        s.state.set(phase="ready")
        spot = {"name": "Genesis", "password": "amber-river-42", "address": "10.42.0.1"}
        with mock.patch.object(up.net, "online", return_value=False), \
                mock.patch.object(up.net, "wifi_devices", return_value=["wlan0"]), \
                mock.patch.object(up.box, "hotspot_now", side_effect=[None, None, spot]), \
                mock.patch.object(up.box, "hotspot", return_value=(0, "The hotspot is on.")) as hotspot, \
                mock.patch.object(up.time, "monotonic", side_effect=[100.0, 100.0, 200.0, 200.0, 200.0]):
            s.network()
            hotspot.assert_not_called()
            s.network()
        hotspot.assert_called_once_with("/m/genesis", "/m/vault", "start")
        self.assertTrue(any("amber-river-42" in e["text"] for e in self.state()["events"]))


class SettingsAndNetwork(unittest.TestCase):
    def test_the_kernel_command_line_wins_over_the_settings_file(self):
        with tempfile.TemporaryDirectory() as d:
            conf, cmdline = os.path.join(d, "firstlight.conf"), os.path.join(d, "cmdline")
            touch(conf, "# a comment\nhotspot = on\nwait=5\n")
            touch(cmdline, "boot=live quiet firstlight.hotspot=off firstlight.serial\n")
            with mock.patch.object(config, "CONF", conf), mock.patch.object(config, "CMDLINE", cmdline), \
                    mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("FIRSTLIGHT_HOTSPOT", None)
                got = config.settings()
        self.assertEqual((got["hotspot"], got["wait"], got["serial"]), ("off", "5", "1"))

    def test_nmcli_fields_with_colons_inside_them(self):
        self.assertEqual(net._fields(r"*:Cafe\:5G:72:WPA2"), ["*", "Cafe:5G", "72", "WPA2"])


if __name__ == "__main__":
    unittest.main()
