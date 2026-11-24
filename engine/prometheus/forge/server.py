"""`prometheus serve`: the lab dashboard plus Forge, on 127.0.0.1 only.

One worker thread runs queued tasks one at a time (one GPU). Standard library only.
"""
from __future__ import annotations

import json
import mimetypes
import queue
import threading
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable

from ..jsonutil import jsonable
from . import config, service
from .creator import ExperienceLog, ForgeCreator
from .fileblocks import UnsafePath, safe_path
from .llm import LLM, ForgeSetupError
from .store import TaskStore

MAX_BODY = 64 * 1024
MAX_TASK_CHARS = 20_000


class ForgeServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port, home, dist, data, llm_factory, health_check):
        super().__init__(("127.0.0.1", port), _Handler)
        self.home, self.dist, self.data = Path(home), Path(dist), Path(data)
        self.store = TaskStore(self.home)
        self.llm_factory, self.health_check = llm_factory, health_check
        self.jobs: queue.Queue[str] = queue.Queue()
        self.events: dict[str, list[dict]] = {}
        self.running: str | None = None
        self.lock = threading.Lock()
        threading.Thread(target=self._worker, daemon=True).start()

    def _worker(self) -> None:
        while True:
            tid = self.jobs.get()
            self.running = tid
            rec = self.store.get(tid)
            try:
                llm = self.llm_factory()
                service.run_task(rec.text, self.store, llm, service.creator_chooser(self.home, llm), rec=rec,
                                 on_event=lambda e, t=tid: self.events.setdefault(t, []).append(jsonable(e)))
            except Exception as exc:  # recorded on the task; the server keeps going
                rec = self.store.get(tid)
                if rec.status != "failed":
                    rec.status, rec.error = "failed", str(exc)
                    self.store.save(rec)
            finally:
                self.running = None

    def submit(self, text: str) -> tuple[str, int]:
        with self.lock:
            rec = self.store.new(text)
            position = self.jobs.qsize() + (1 if self.running else 0)
            self.events[rec.id] = []
            self.jobs.put(rec.id)
        return rec.id, position


class _Handler(BaseHTTPRequestHandler):
    server: ForgeServer

    def log_message(self, *args) -> None:  # quiet
        pass

    # ----- helpers --------------------------------------------------------
    def _send(self, status: int, body: bytes, ctype: str = "application/json") -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, obj) -> None:
        self._send(status, json.dumps(jsonable(obj), allow_nan=False).encode("utf-8"))

    def _error(self, status: int, msg: str) -> None:
        self._json(status, {"error": msg})

    def _body(self) -> dict | None:
        n = int(self.headers.get("Content-Length") or 0)
        if n > MAX_BODY:
            self._error(413, "request too large")
            return None
        try:
            data = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(data, dict):
                raise ValueError
            return data
        except ValueError:
            self._error(400, "body must be a JSON object")
            return None

    def _file(self, root: Path, rel: str) -> None:
        try:
            p = safe_path(root, rel or "index.html")
        except UnsafePath:
            return self._error(404, "not found")
        if p.is_dir():
            p = p / "index.html"
        if not p.is_file():
            return self._error(404, "not found")
        ctype = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        self._send(200, p.read_bytes(), ctype)

    # ----- routes ---------------------------------------------------------
    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        s = self.server
        if path == "/api/health":
            try:
                s.health_check()
                ollama = "ok"
            except ForgeSetupError as exc:
                ollama = str(exc)
            return self._json(200, {"ok": True, "ollama": ollama, "queue": s.jobs.qsize() + (1 if s.running else 0),
                                    "running": s.running})
        if path == "/api/forge/tasks":
            return self._json(200, [asdict(r) for r in reversed(s.store.all())])
        if path.startswith("/api/forge/tasks/"):
            tid = path.rsplit("/", 1)[1]
            try:
                rec = s.store.get(tid)
            except KeyError:
                return self._error(404, f"no task {tid}")
            return self._json(200, {"record": asdict(rec), "board": s.store.board(tid), "events": s.events.get(tid, [])})
        if path == "/api/forge/creator":
            d = service.creator_dir(s.home)
            creator = ForgeCreator.load(d)
            history = [{"task": r.id, "predicted": (r.prediction or {}).get("pred_mean"), "actual": r.score,
                        "rating": r.rating, "version": r.creator_version}
                       for r in s.store.all() if r.status == "done"]
            return self._json(200, {"version": creator.version, "n_experiences": len(ExperienceLog(d).all()),
                                    "history": history})
        if path == "/api/forge/practice":
            p = s.home / "practice" / "latest.json"
            return self._send(200, p.read_bytes()) if p.exists() else self._error(404, "no practice results yet")
        if path.startswith("/api/"):
            return self._error(404, "not found")
        if path.startswith("/data/"):
            return self._file(s.data, path[len("/data/"):])
        return self._file(s.dist, path.lstrip("/"))

    def do_POST(self) -> None:
        path = self.path.split("?", 1)[0]
        s = self.server
        body = self._body()
        if body is None:
            return
        if path == "/api/forge":
            text = body.get("text")
            if not isinstance(text, str) or not text.strip() or len(text) > MAX_TASK_CHARS:
                return self._error(400, f"text must be 1 to {MAX_TASK_CHARS} characters")
            tid, position = s.submit(text.strip())
            return self._json(201, {"id": tid, "position": position})
        if path.startswith("/api/forge/tasks/") and path.endswith("/rate"):
            tid = path.split("/")[-2]
            rating = body.get("rating")
            if rating not in (1, -1):
                return self._error(400, "rating must be 1 or -1")
            try:
                rec = service.rate_task(s.store, tid, rating)
            except KeyError:
                return self._error(404, f"no task {tid}")
            return self._json(200, asdict(rec))
        return self._error(404, "not found")


def _default_health() -> None:
    service.ollama_client().check([config.models()["small"]])


def make_server(home: Path, dashboard_dist: Path, data_dir: Path, llm_factory: Callable[[], LLM], port: int = 5190,
                health_check: Callable[[], None] = _default_health) -> ForgeServer:
    return ForgeServer(port, home, dashboard_dist, data_dir, llm_factory, health_check)
