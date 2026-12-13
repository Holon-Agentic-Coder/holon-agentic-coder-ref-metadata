from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def script_paths(root: Path = ROOT) -> list[Path]:
    agents_dir = root / ".agents"
    paths = [agents_dir / "scripts"]
    skills_dir = agents_dir / "skills"
    if skills_dir.is_dir():
        paths.extend(sorted(path for path in skills_dir.glob("*/scripts") if path.is_dir()))
    return paths


def bootstrap(root: Path = ROOT) -> None:
    for path in reversed(script_paths(root)):
        text = str(path)
        if text not in sys.path:
            # why: bare python3 runs before uv sync and inside pre-commit's temp copy need sibling skill paths
            sys.path.insert(0, text)


bootstrap()
