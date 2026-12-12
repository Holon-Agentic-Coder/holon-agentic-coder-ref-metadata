from __future__ import annotations

import re
from collections import Counter
from collections.abc import Collection
from pathlib import Path

ORG = "Holon-Agentic-Coder"
REPOS = ("holon-agentic-coder", "holon-coherence")
OPEN_STATUSES = ("todo", "draft", "in-progress")
ID_PREFIX = "holon-agentic-coder-ref-metadata-"
ROUTING_TAGS = {"holon-agentic-coder", "holon-coherence", "harness", "dev-env"}
NOT_MIGRATED_TAGS = {"harness", "dev-env"}
PRIORITY = {"critical": "P0", "high": "P1", "normal": "P2", "medium": "P2", "low": "P3"}
TYPES = {"bug", "feature", "task"}
BLOCKED_KEYS = ("blocked_by", "blocked-by")
BLOCKING_KEYS = ("blocking", "blocks")
KNOWN_KEYS = {
    "title",
    "status",
    "type",
    "priority",
    "tags",
    "labels",
    "parent",
    "created_at",
    "updated_at",
    *BLOCKED_KEYS,
    *BLOCKING_KEYS,
}
LABEL_COLORS = {"type": "1d76db", "priority": "d93f0b", "status": "fbca04", "tag": "ededed"}
PATH_RE = re.compile(r"(?<!\w)(?:\.beans|todo|\.agents)(?:/[\w.*{}<>@+~-]*)*/?(?![\w])")
ID_RE = re.compile(r"\b0\d{3}\b")
FULL_ID_RE = re.compile(re.escape(ID_PREFIX) + r"(\d{4})")
BEAN_LIST_RE = re.compile(
    r"\b[Bb]eans?\s+(\d{4}(?:\s*[-–]\s*\d{4})?(?:(?:\s*,\s*|\s*,?\s+and\s+|\s*/\s*|\s*&\s*)\d{4}(?:\s*[-–]\s*\d{4})?)*)"
)
PLACEHOLDER_RE = re.compile(r"\{\{issue:(\d{4})\}\}")


def parse_bean(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        raise ValueError(f"{path.name}: no frontmatter")
    end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    fm: dict = {}
    key = None
    for line in lines[1:end]:
        key = _parse_frontmatter_line(fm, key, line)
    m = re.search(r"-(\d{4})--", path.name)
    bean_id = m.group(1) if m else None
    return {"id": bean_id, "file": path.name, "fm": fm, "body": "\n".join(lines[end + 1 :]).strip("\n")}


def _parse_frontmatter_line(fm: dict, key: str | None, line: str) -> str | None:
    if not line.strip() or line.lstrip().startswith("#"):
        return key
    item = re.match(r"^\s+-\s+(.*)$", line)
    if item and key is not None:
        _append_list_item(fm, key, item.group(1))
        return key
    kv = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
    if kv:
        fm[kv.group(1)] = _field_value(kv.group(2).strip())
        return kv.group(1)
    if line.startswith((" ", "\t")) and key is not None:
        _continue_scalar(fm, key, line)
    return key


def _append_list_item(fm: dict, key: str, raw: str) -> None:
    if not isinstance(fm.get(key), list):
        fm[key] = []
    fm[key].append(_scalar(raw))


def _continue_scalar(fm: dict, key: str, line: str) -> None:
    prev = fm.get(key)
    if isinstance(prev, list) and prev:
        return
    joined = (prev + " " if isinstance(prev, str) and prev else "") + line.strip()
    fm[key] = _scalar(joined) if not joined.startswith(('"', "'")) or joined[-1] == joined[0] else joined


def _field_value(val: str) -> str | list:
    if val.startswith("[") and val.endswith("]"):
        return [_scalar(v) for v in val[1:-1].split(",") if v.strip()]
    if val == "":
        return []
    return _scalar(val)


def _scalar(v: str) -> str:
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    return v


def as_list(v: object) -> list:
    if v is None or v == "":
        return []
    return v if isinstance(v, list) else [v]


def bean_ref(value: str) -> str | None:
    m = re.search(r"(\d{4})\s*$", str(value))
    return m.group(1) if m else None


def load_beans(beans_dir: Path) -> dict[str, dict]:
    beans = {}
    for p in sorted(beans_dir.glob(ID_PREFIX + "*.md")):
        b = parse_bean(p)
        if b["id"]:
            beans[b["id"]] = b
    return beans


def route(bean: dict) -> tuple[str | None, str, str]:
    fm = bean["fm"]
    tags = {t.lower() for t in as_list(fm.get("tags")) + as_list(fm.get("labels"))}
    text = (fm.get("title", "") + "\n" + bean["body"]).replace(ID_PREFIX, "")
    hits = {r: tags & {r} for r in REPOS}
    targets = [r for r in REPOS if hits[r]]
    if len(targets) == 1:
        return targets[0], "tag", ""
    if len(targets) == 2:
        counts = {r: len(re.findall(re.escape(r), text)) for r in REPOS}
        pick = max(REPOS, key=lambda r: (counts[r], r == REPOS[0]))
        return pick, "tag-ambiguous", f"both target tags; picked {pick} by mention count {counts}"
    if tags & NOT_MIGRATED_TAGS:
        why = "dev-env" if "dev-env" in tags else "harness-only"
        return None, "tag", why
    counts = {r: len(re.findall(re.escape(r), text)) for r in REPOS}
    best = max(counts.values())
    winners = [r for r in REPOS if counts[r] == best]
    if best and len(winners) == 1:
        return winners[0], "mention", f"mention counts {counts}"
    return None, "none", "harness-only: no target tag or mention"


def _expand(spec: str) -> list[str]:
    out: list[str] = []
    for part in re.split(r"\s*(?:,|and|/|&)\s*", spec.strip()):
        part = part.strip()
        if not part:
            continue
        rng = re.match(r"^(\d{4})\s*[-–]\s*(\d{4})$", part)
        if rng:
            out.extend(f"{n:04d}" for n in range(int(rng.group(1)), int(rng.group(2)) + 1))
        else:
            out.append(part)
    return out


def _whole_match(pattern: re.Pattern[str], text: str) -> re.Match[str]:
    found = pattern.fullmatch(text)
    if found is None:
        raise ValueError(f"{text!r} does not fully match {pattern.pattern}")
    return found


def strip_text(
    text: str,
    migrated: set[str],
    stats: Counter | None = None,
    known: Collection[str] = frozenset(),
    self_id: str | None = None,
) -> str:
    stats = stats if stats is not None else Counter()

    def ref(bid: str) -> str:
        if bid == self_id:
            stats["bean_ref_self"] += 1
            return "this issue"
        if bid in migrated:
            stats["bean_ref_to_issue"] += 1
            return "{{issue:" + bid + "}}"
        stats["bean_ref_dropped"] += 1
        return "an earlier work item"

    def lst(m: re.Match) -> str:
        return ", ".join(ref(b) for b in _expand(m.group(1)))

    combined = re.compile(
        "|".join(
            f"(?P<{n}>{p.pattern})"
            for n, p in (("full", FULL_ID_RE), ("list", BEAN_LIST_RE), ("path", PATH_RE), ("bare", ID_RE))
        )
    )

    def sub(m: re.Match) -> str:
        if m.group("full"):
            return ref(_whole_match(FULL_ID_RE, m.group("full")).group(1))
        if m.group("list"):
            return lst(_whole_match(BEAN_LIST_RE, m.group("list")))
        if m.group("path"):
            stats["path_removed"] += 1
            return "[harness path]"
        return ref(m.group("bare")) if m.group("bare") in known else m.group("bare")

    text = combined.sub(sub, text)
    return text


def residual_refs(text: str, known_ids: set[str]) -> list[str]:
    return [m for m in ID_RE.findall(PLACEHOLDER_RE.sub("", text)) if m in known_ids]
