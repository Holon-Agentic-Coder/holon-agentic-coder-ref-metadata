from __future__ import annotations

import hashlib
import hmac
import json
import re
from collections import deque
from collections.abc import Callable, Collection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

LARGEST_BODY = 25 * 1024 * 1024
COMMIT = re.compile(r"[0-9a-f]{40}")
WORD = re.compile(r"[a-z_]{1,40}")
KEPT_DELIVERIES = 1000

Event = dict[str, Any]
Deliver = Callable[[Event], None]


def is_signed(secret: str, body: bytes, signature: str) -> bool:
    wanted = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(wanted.encode(), signature.encode("utf-8", "replace"))


def _word(value: object) -> str:
    return value if isinstance(value, str) and WORD.fullmatch(value) else ""


def reduced(kind: str, payload: Any, repos: Collection[str]) -> Event | None:
    # why: titles, bodies and branch names are written by strangers, so nothing but these checked fields goes on
    if not isinstance(payload, dict) or (payload.get("repository") or {}).get("full_name") not in repos:
        return None
    subject = payload.get(kind) or {}
    number = subject.get("number") if kind == "pull_request" else None
    commit = subject.get("merge_commit_sha") if kind == "pull_request" else subject.get("head_sha")
    return {
        "repo": payload["repository"]["full_name"],
        "event": _word(kind),
        "action": _word(payload.get("action")),
        "number": number if isinstance(number, int) else None,
        "commit": commit if isinstance(commit, str) and COMMIT.fullmatch(commit) else None,
    }


class Receiver(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, secret: str, repos: Collection[str], deliver: Deliver, report: Callable[[str], None]) -> None:
        super().__init__(("127.0.0.1", 0), _Handler)
        self.secret = secret
        self.repos = repos
        self.deliver = deliver
        self.report = report
        self.deliveries: deque[str] = deque(maxlen=KEPT_DELIVERIES)

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.server_address[1]}/"


class _Handler(BaseHTTPRequestHandler):
    @property
    def _receiver(self) -> Receiver:
        assert isinstance(self.server, Receiver)
        return self.server

    def do_POST(self) -> None:
        length = self.headers.get("Content-Length", "")
        if not length.isdigit() or int(length) > LARGEST_BODY:
            self._answer(413, "a delivery without a usable length was refused")
            return
        body = self.rfile.read(int(length))
        if not is_signed(self._receiver.secret, body, self.headers.get("X-Hub-Signature-256", "")):
            self._answer(401, "a delivery with a wrong signature was refused")
            return
        delivery = self.headers.get("X-GitHub-Delivery", "")
        if delivery and delivery in self._receiver.deliveries:
            self._answer(200, "")
            return
        self._receiver.deliveries.append(delivery)
        kind = self.headers.get("X-GitHub-Event", "")
        try:
            event = reduced(kind, json.loads(body), self._receiver.repos)
        except (ValueError, AttributeError) as failure:
            self._answer(400, f"a delivery could not be read: {type(failure).__name__}")
            return
        if event is not None and event["event"] != "ping":
            self._receiver.deliver(event)
        self._answer(200, "")

    def _answer(self, code: int, problem: str) -> None:
        if problem:
            self._receiver.report(problem)
        self.send_response(code)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, format: str, *args: object) -> None:
        del format, args
