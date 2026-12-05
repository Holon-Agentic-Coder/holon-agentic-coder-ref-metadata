from __future__ import annotations

import builtins
import io
import os
import shutil
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent.parent / ".agents" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import harness_root_guard  # noqa: E402

WRITE_MODE_CHARACTERS = frozenset("wax+")
WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND


class RealWorkspaceMutation(AssertionError):
    pass


class RealWorkspaceGuard:
    def __init__(self, root=harness_root_guard.HARNESS_ROOT):
        self.root = root
        self.violations = []

    def check(self, operation, *paths):
        for path in paths:
            if isinstance(path, (str, bytes, os.PathLike)) and harness_root_guard.inside_guarded_area(path, self.root):
                self.violations.append(f"{operation} {os.fsdecode(path)}")
                raise RealWorkspaceMutation(
                    f"a test tried to {operation} {os.fsdecode(path)} in the real harness workspace; use tmp_path"
                )

    def wrap_paths(self, operation, original, arity=1):
        def guarded(*args, **kwargs):
            self.check(operation, *args[:arity])
            return original(*args, **kwargs)

        return guarded

    def wrap_open(self, original):
        def guarded(path, mode="r", *args, **kwargs):
            if WRITE_MODE_CHARACTERS & set(str(mode)):
                self.check("open for writing", path)
            return original(path, mode, *args, **kwargs)

        return guarded

    def wrap_os_open(self, original):
        def guarded(path, flags, *args, **kwargs):
            if flags & WRITE_FLAGS:
                self.check("open for writing", path)
            return original(path, flags, *args, **kwargs)

        return guarded

    def install(self, monkeypatch):
        monkeypatch.setenv(harness_root_guard.TEST_MODE_ENV, "1")
        for name in ("unlink", "remove", "rmdir", "mkdir", "makedirs", "truncate"):
            monkeypatch.setattr(os, name, self.wrap_paths(name, getattr(os, name)))
        for name in ("rename", "replace"):
            monkeypatch.setattr(os, name, self.wrap_paths(name, getattr(os, name), arity=2))
        monkeypatch.setattr(os, "open", self.wrap_os_open(os.open))
        monkeypatch.setattr(shutil, "rmtree", self.wrap_paths("rmtree", shutil.rmtree))
        monkeypatch.setattr(shutil, "move", self.wrap_paths("move", shutil.move, arity=2))
        monkeypatch.setattr(io, "open", self.wrap_open(io.open))
        monkeypatch.setattr(builtins, "open", self.wrap_open(builtins.open))
        return self
