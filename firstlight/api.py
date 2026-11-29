"""Talking to Genesis the way its own pages do: through the dashboard's JSON API.

So the console works the same against a drive, against the stick's own Genesis, and against a Genesis
running on another machine across the room (`firstlight console --at http://192.168.1.50:8080`).
"""

import http.client
import json
from urllib.parse import quote, urlencode, urlsplit


class Unreachable(Exception):
    pass


class Genesis:
    def __init__(self, base="http://127.0.0.1:8080", timeout=10):
        parts = urlsplit(base if "://" in base else "http://" + base)
        self.host, self.port = parts.hostname or "127.0.0.1", parts.port or 80
        self.base = "http://%s:%d" % (self.host, self.port)
        self.timeout = timeout

    def _conn(self, timeout=None, port=None):
        return http.client.HTTPConnection(self.host, port or self.port, timeout=timeout or self.timeout)

    def raw(self, path, timeout=None, port=None, limit=8 * 1024 * 1024):
        """(status, body bytes, content type) of a GET."""
        conn = self._conn(timeout, port)
        try:
            conn.request("GET", path, headers={"Accept": "*/*"})
            r = conn.getresponse()
            return r.status, r.read(limit), r.getheader("Content-Type") or ""
        except (OSError, http.client.HTTPException) as e:
            raise Unreachable(str(e))
        finally:
            conn.close()

    def get(self, name, timeout=None, **query):
        path = "/api/" + name + ("?" + urlencode(query) if query else "")
        status, body, _ = self.raw(path, timeout)
        try:
            data = json.loads(body.decode("utf-8", "replace") or "null")
        except ValueError:
            raise Unreachable("the dashboard did not answer with JSON (status %d)" % status)
        return data

    def post(self, name, data=None, timeout=None):
        """A POST to the dashboard's API, as its own buttons send one. Returns the JSON it answers."""
        conn = self._conn(timeout)
        try:
            conn.request("POST", "/api/" + name, json.dumps(data or {}).encode("utf-8"), {"Content-Type": "application/json"})
            r = conn.getresponse()
            body = r.read(1024 * 1024)
        except (OSError, http.client.HTTPException) as e:
            raise Unreachable(str(e))
        finally:
            conn.close()
        try:
            return json.loads(body.decode("utf-8", "replace") or "null") or {}
        except ValueError:
            raise Unreachable("the dashboard did not answer with JSON (status %d)" % r.status)

    def up(self):
        try:
            status, body, _ = self.raw("/", timeout=3, limit=4096)
            return status == 200 and b"<title>genesis</title>" in body.lower()
        except Unreachable:
            return False

    def find(self, q):
        return (self.get("find", timeout=40, q=q) or {}).get("hits", [])

    def models(self):
        try:
            return self.get("ai/models", timeout=8) or {"running": False, "models": []}
        except Unreachable:
            return {"running": False, "models": []}

    def chat(self, model, messages, excerpts):
        """Stream an answer. Yields the parts the model server sends, one dict each. Closing the generator
        hangs up, and the model stops."""
        payload = json.dumps({"model": model, "messages": messages, "excerpts": excerpts}).encode("utf-8")
        conn = self._conn(timeout=900)
        try:
            conn.request("POST", "/api/ai/chat", payload, {"Content-Type": "application/json"})
            r = conn.getresponse()
            if r.status != 200:
                try:
                    why = json.loads(r.read(2000).decode("utf-8", "replace")).get("error")
                except ValueError:
                    why = None
                raise Unreachable(why or "the assistant answered with status %d" % r.status)
            while True:
                line = r.readline()
                if not line:
                    break
                line = line.strip()
                if not line:
                    continue
                try:
                    part = json.loads(line.decode("utf-8", "replace"))
                except ValueError:
                    continue
                yield part
                if part.get("done"):
                    break
        except (OSError, http.client.HTTPException) as e:
            raise Unreachable(str(e))
        finally:
            conn.close()

    def phone(self):
        try:
            return self.get("phone", timeout=6) or {}
        except Unreachable:
            return {}

    def reader_port(self):
        """Where the book reader answers, from the dashboard's list of services."""
        try:
            for s in self.get("services", timeout=6) or []:
                if s.get("id") == "kiwix" and isinstance(s.get("public"), int):
                    return s["public"]
        except Unreachable:
            pass
        return 8081

    def page(self, hit):
        """The text of what a search found: a page inside a book, or a manual, as (title, text, kind)."""
        if hit.get("path"):
            path = hit["path"] if hit["path"].startswith("/") else "/" + hit["path"]
            status, body, kind = self.raw(quote(path, safe="/?=&%:"), timeout=30, port=self.reader_port())
            if status != 200:
                raise Unreachable("the book reader answered with status %d" % status)
            return hit.get("title") or "", body, kind or "text/html"
        if hit.get("href"):
            status, body, kind = self.raw(quote(hit["href"], safe="/?=&%:"), timeout=60, limit=200 * 1024 * 1024)
            if status != 200:
                raise Unreachable("the dashboard answered with status %d" % status)
            return hit.get("title") or "", body, kind
        raise Unreachable("this result has nothing to open")
