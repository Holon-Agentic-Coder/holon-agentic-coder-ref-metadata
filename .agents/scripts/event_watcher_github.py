from __future__ import annotations

import json
import subprocess
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from wait_for import redact

GhRunner = Callable[[Sequence[str]], subprocess.CompletedProcess[str]]


def run_gh(args: Sequence[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["gh", *args], capture_output=True, text=True, timeout=120, check=False)


@dataclass
class Response:
    status: int
    etag: str | None
    body: object


class GitHubError(RuntimeError):
    pass


def parse_include_output(text: str) -> tuple[int, dict[str, str], str]:
    normalised = text.replace("\r\n", "\n")
    head, _, body = normalised.partition("\n\n")
    lines = head.split("\n")
    status = 0
    if lines and lines[0].startswith("HTTP/"):
        parts = lines[0].split()
        if len(parts) >= 2 and parts[1].isdigit():
            status = int(parts[1])
    headers: dict[str, str] = {}
    for line in lines[1:]:
        name, sep, value = line.partition(":")
        if sep:
            headers[name.strip().lower()] = value.strip()
    return status, headers, body


class GitHubClient:
    def __init__(self, etags: dict[str, str], runner: GhRunner = run_gh) -> None:
        self.etags = etags
        self.runner = runner

    def get(self, path: str, conditional: bool = True) -> Response:
        args = ["api", "-i", path]
        etag = self.etags.get(path) if conditional else None
        if etag:
            args += ["-H", f"If-None-Match: {etag}"]
        proc = self.runner(args)
        status, headers, body = parse_include_output(proc.stdout or "")
        if status == 304:
            return Response(304, etag, None)
        if not 200 <= status < 300:
            detail = redact((proc.stderr or "").strip() or f"HTTP {status}")
            raise GitHubError(f"GET {path} failed: {detail}")
        new_etag = headers.get("etag")
        if new_etag and conditional:
            self.etags[path] = new_etag
        try:
            parsed = json.loads(body) if body.strip() else None
        except json.JSONDecodeError as exc:
            raise GitHubError(f"GET {path} returned invalid JSON") from exc
        return Response(status, new_etag, parsed)
