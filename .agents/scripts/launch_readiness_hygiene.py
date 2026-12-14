from __future__ import annotations

import ast
import json
import re
from collections.abc import Iterable, Mapping
from pathlib import Path

import harness_bootstrap
import prototype_patch
from launch_readiness_paths import NEW_FILE_SUFFIX, clean_path

MAX_SLUG_LENGTH = 32
DEFAULT_SOURCE_MIN_HEADROOM = 40
DEFAULT_TEST_MIN_HEADROOM = 120
DEFAULT_TEST_MAX_LINES = 900
MODULE_BUDGETS_REL = Path("holon-config") / "hygiene" / "module_budgets.json"

TEXT_FIELDS = (
    "goal",
    "description",
    "rationale",
    "acceptance_criteria",
    "assumptions",
    "constraints",
    "scope",
    "touch_set",
)
EVIDENCE_FIELDS = ("assumptions", "constraints", "rationale", "ratchet_baseline")

BEAN_ID_REF = re.compile(r"(?<![a-z])bean[ _-]?\d{4}(?!\d)", re.IGNORECASE)
HARNESS_PATHS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (".beans/", re.compile(r"(?<![^\s\"'`(/])\.beans(?=/|[.,;:!?]*(?:[\s\"'`)]|$))")),
    ("todo/", re.compile(r"(?<![^\s\"'`(/])todo/")),
    (".agents/", re.compile(r"(?<!~/)(?<!HOME/)(?<![^\s\"'`(/])\.agents(?=/|[.,;:!?]*(?:[\s\"'`)]|$))")),
    (".claude/", re.compile(r"(?<!~/)(?<!HOME/)(?<![^\s\"'`(/])\.claude/")),
)
RATCHET_THRESHOLD = re.compile(
    r"\b(?:DEFAULT_MAX_\w+|BASELINE_\w+|MAX_\w+_COUNT|ratchet\s+(?:ceiling|cap|threshold|limit|floor|count))"
    r"\s*(?:<|<=|under|below|at\s+most)\s*\d+",
    re.IGNORECASE,
)
BASELINE_VERIFIED = re.compile(
    r"\b(?:origin/main|verified\s+baseline|post-expansion\s+baseline|measured\s+on\s+main)\b",
    re.IGNORECASE,
)


def _iter_strings(value: object) -> Iterable[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, Mapping):
        for item in value.values():
            yield from _iter_strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _iter_strings(item)


def _resolve_repo_root(repo_dir: Path | None) -> Path | None:
    if repo_dir is None:
        return None
    if repo_dir.is_dir():
        return repo_dir
    if repo_dir.name.startswith("flow-") and (repo_dir.parent / "main").is_dir():
        return repo_dir.parent / "main"
    return None


def slug_length_refusal(intent: Mapping[str, object]) -> str | None:
    slug = str(intent.get("slug") or "")
    if len(slug) > MAX_SLUG_LENGTH:
        return (
            f"Refused (slug-length): intent slug '{slug}' is {len(slug)} characters; "
            f"maximum is {MAX_SLUG_LENGTH} characters (CF-0104)."
        )
    return None


def _matching_harness_ref(text: str) -> str | None:
    if match := BEAN_ID_REF.search(text):
        return f"harness bean ID '{match.group(0)}'"
    for label, pattern in HARNESS_PATHS:
        if pattern.search(text):
            return f"harness path '{label}'"
    return None


def harness_reference_refusal(intent: Mapping[str, object]) -> str | None:
    for field in TEXT_FIELDS:
        for text in _iter_strings(intent.get(field)):
            if found := _matching_harness_ref(text):
                return (
                    f"Refused (harness-reference): intent {field} mentions {found}; "
                    "target intents must never reference harness bean IDs or harness paths (.beans/, todo/, .agents/)."
                )
    return None


def _is_test_path(rel_path: str) -> bool:
    return rel_path.startswith("tests/") or "/tests/" in f"/{rel_path}"


def _tests_root(rel_path: str) -> str:
    if rel_path.startswith("tests/"):
        return "tests"
    head, _, _ = rel_path.partition("/tests/")
    return f"{head}/tests"


def _has_new_sibling(rel_path: str, new_py_paths: list[str], is_test: bool) -> bool:
    if is_test:
        root = _tests_root(rel_path)
        return any(_is_test_path(candidate) and _tests_root(candidate) == root for candidate in new_py_paths)
    parent = Path(rel_path).parent
    parent_prefix = f"{parent.as_posix()}/" if parent.as_posix() != "." else ""
    return any(
        Path(candidate).parent == parent or (parent_prefix and candidate.startswith(parent_prefix))
        for candidate in new_py_paths
    )


def _split_scoped_python(scope: object) -> tuple[list[str], list[str]]:
    if not isinstance(scope, list):
        return [], []
    existing: list[str] = []
    new_files: list[str] = []
    for entry in scope:
        if not isinstance(entry, str):
            continue
        cleaned = clean_path(entry)
        if not cleaned.endswith(".py"):
            continue
        if NEW_FILE_SUFFIX.search(entry):
            new_files.append(cleaned)
        else:
            existing.append(cleaned)
    return existing, new_files


def _load_budget_config(base_dir: Path) -> tuple[int, dict[str, int]] | None:
    budget_file = base_dir / MODULE_BUDGETS_REL
    if not budget_file.is_file():
        return None
    data = json.loads(budget_file.read_text(encoding="utf-8"))
    default_max = int(data.get("default_max_lines", 350))
    raw_overrides = data.get("overrides") or {}
    overrides = {str(k): int(v) for k, v in raw_overrides.items()}
    return default_max, overrides


def _load_prototype_changes(
    intent: Mapping[str, object],
    prototype_path: Path | None,
) -> dict[str, prototype_patch.FileChange] | None:
    candidate = prototype_path
    if candidate is None:
        slug = str(intent.get("slug") or "").strip()
        if slug:
            candidate = harness_bootstrap.ROOT / "todo" / f"prototype-{slug}.patch"
    if candidate is None or not candidate.is_file():
        return None
    try:
        text = candidate.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    return prototype_patch.parse_patch(text) or None


def _prototype_net_delta(change: prototype_patch.FileChange | None, line_count: int) -> int:
    if change is None:
        return 0
    if change.deleted:
        return -line_count
    added = sum(1 for hunk in change.hunks for line in hunk.lines if line.startswith("+"))
    removed = sum(1 for hunk in change.hunks for line in hunk.lines if line.startswith("-"))
    return added - removed


def _prototype_permits_low_headroom(
    rel: str,
    line_count: int,
    limit: int,
    is_test: bool,
    has_new_source: bool,
    changes: dict[str, prototype_patch.FileChange] | None,
) -> bool:
    if changes is None:
        return False
    delta = _prototype_net_delta(changes.get(rel), line_count)
    projected = line_count + delta
    if delta <= 0 and (projected <= limit or delta < 0):
        return True
    return not is_test and has_new_source and projected <= limit


def budget_headroom_refusal(
    intent: Mapping[str, object],
    repo_dir: Path | None,
    source_min_headroom: int = DEFAULT_SOURCE_MIN_HEADROOM,
    test_min_headroom: int = DEFAULT_TEST_MIN_HEADROOM,
    prototype_path: Path | None = None,
) -> str | None:
    base_dir = _resolve_repo_root(repo_dir)
    if base_dir is None or str(intent.get("module_budget_change") or "").strip():
        return None
    try:
        loaded = _load_budget_config(base_dir)
    except (OSError, ValueError, TypeError) as error:
        return f"Refused (budget-headroom): could not parse {MODULE_BUDGETS_REL}: {error}"
    if loaded is None:
        return None
    default_max, overrides = loaded
    existing_py, new_py = _split_scoped_python(intent.get("scope"))
    has_new_source = any(not _is_test_path(path) for path in new_py)
    changes = _load_prototype_changes(intent, prototype_path)
    violations: list[str] = []
    for rel in existing_py:
        target = base_dir / rel
        if not target.is_file():
            continue
        line_count = len(target.read_text(encoding="utf-8", errors="replace").splitlines())
        is_test = _is_test_path(rel)
        limit = overrides.get(rel, DEFAULT_TEST_MAX_LINES if is_test else default_max)
        min_headroom = test_min_headroom if is_test else source_min_headroom
        headroom = limit - line_count
        if headroom >= min_headroom or _has_new_sibling(rel, new_py, is_test):
            continue
        if _prototype_permits_low_headroom(rel, line_count, limit, is_test, has_new_source, changes):
            continue
        violations.append(f"{rel} ({line_count}/{limit}L, {headroom}L headroom < {min_headroom}L)")
    if not violations:
        return None
    return (
        "Refused (budget-headroom): scoped module(s) have low line-budget headroom with no '(new)' sibling "
        f"module declared in scope: {'; '.join(violations)}"
    )


def unverified_ratchet_refusal(intent: Mapping[str, object]) -> str | None:
    checked = " ".join(text for field in ("goal", "acceptance_criteria") for text in _iter_strings(intent.get(field)))
    match = RATCHET_THRESHOLD.search(checked)
    if match is None:
        return None
    evidence = " ".join(text for field in EVIDENCE_FIELDS for text in _iter_strings(intent.get(field)))
    if BASELINE_VERIFIED.search(evidence):
        return None
    return (
        f"Refused (unverified-ratchet): intent states numeric ratchet threshold '{match.group(0)}' without "
        "recording a verified origin/main post-expansion baseline in assumptions or constraints (CF-0102)."
    )


def _parse_cycle_edges(test_file: Path) -> dict[tuple[str, str], int]:
    try:
        tree = ast.parse(test_file.read_text(encoding="utf-8"))
    except (OSError, SyntaxError):
        return {}
    for node in tree.body:
        target_name: str | None = None
        value_node: ast.expr | None = None
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            target_name, value_node = node.target.id, node.value
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            target_name, value_node = node.targets[0].id, node.value
        if target_name == "BASELINE_CYCLE_EDGE_COUNTS" and value_node is not None:
            try:
                with_eval = ast.literal_eval(value_node)
            except (ValueError, SyntaxError):
                return {}
            if isinstance(with_eval, dict):
                return {
                    (str(k[0]), str(k[1])): int(v) for k, v in with_eval.items() if isinstance(k, tuple) and len(k) == 2
                }
    return {}


def _module_node_name(rel_path: str) -> str | None:
    if not rel_path.endswith(".py") or _is_test_path(rel_path):
        return None
    parts = Path(rel_path).parts
    if "src" not in parts:
        return None
    idx = parts.index("src")
    if len(parts) <= idx + 2:
        return None
    sub = parts[idx + 2 :]
    if len(sub) == 1:
        return Path(sub[0]).stem if sub[0] != "__init__.py" else None
    return sub[0]


def _ratchet_test_files(base_dir: Path) -> list[Path]:
    found = [base_dir / "tests" / "test_import_cycle_ratchet.py"]
    found.extend(sorted(base_dir.glob("apps/*/tests/test_import_cycle_ratchet.py")))
    return [path for path in found if path.is_file()]


def import_cycle_advisories(intent: Mapping[str, object], repo_dir: Path | None) -> list[str]:
    base_dir = _resolve_repo_root(repo_dir)
    if base_dir is None:
        return []
    existing_py, new_py = _split_scoped_python(intent.get("scope"))
    scoped_nodes = {node for path in existing_py + new_py if (node := _module_node_name(path)) is not None}
    if not scoped_nodes:
        return []
    advisories: list[str] = []
    for test_file in _ratchet_test_files(base_dir):
        edges = _parse_cycle_edges(test_file)
        if not edges:
            continue
        for node in sorted(scoped_nodes):
            callers = sorted({src for src, dst in edges if dst == node and src not in scoped_nodes})
            if callers and new_py:
                advisories.append(
                    f"Advisory (import-cycle-ratchet): scoped node '{node}' has incoming cycle edge(s) in "
                    f"{test_file.relative_to(base_dir)} from {', '.join(callers)} outside intent scope (CF-0103)."
                )
    return advisories
