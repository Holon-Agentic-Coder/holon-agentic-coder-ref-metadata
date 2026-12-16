import json
import re
from collections.abc import Callable
from pathlib import Path

import harness_shell
from project_cards import IssueRef

REPO_MAP: dict[str, str] = {
    "holon-coherence": "Holon-Agentic-Coder/holon-coherence",
    "holon-agentic-coder": "Holon-Agentic-Coder/holon-agentic-coder",
    "holon-agentic-coder-ref-metadata": "Holon-Agentic-Coder/holon-agentic-coder-ref-metadata",
}
DEFAULT_ARCHIVE_RETENTION_DAYS = 30
DEFAULT_TODO_RECENT_HOURS = 24.0
RUN_LOCK_PREFIX = "holon-flow-run-"
PERMANENT_SUBAGENT_FILES = frozenset({".gitkeep", "coordination.json", "events.jsonl"})
# why: local-llm-eval keeps its review artifacts here too; it is a separate project this cleanup leaves alone.
FOREIGN_SUBAGENT_PREFIXES = ("local-llm-eval_",)
FINISHED_PR_STATES = ("MERGED", "CLOSED")
SUBAGENT_PR_FILE = re.compile(r"^([a-zA-Z0-9-]+)_pr(\d+)_")
SUBAGENT_ARCHIVE_DIR = re.compile(r"^[a-zA-Z0-9-]+_pr\d+_archive$")
FLOW_STATE_FILE = re.compile(r"^flow_(.+)_state\.json$")
PR_URL = re.compile(r"github\.com/[^/]+/([^/]+)/pull/(\d+)")
CLOSED_ISSUE_STATE = "CLOSED"
ISSUE_URL = re.compile(r"github\.com/([\w.-]+)/([\w.-]+)/issues/(\d+)")
ATTEMPT_LOG = re.compile(r"\.log\.attempt\d+$")

IssueStateLookup = Callable[[IssueRef], str | None]


def format_rel(path: Path, root: Path | None) -> str:
    if root is not None:
        try:
            return str(path.relative_to(root))
        except ValueError:
            return str(path)
    return str(path)


def _read_checkpoint_json(cp_path: Path) -> dict | None:
    try:
        data = json.loads(cp_path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return None
    return data if isinstance(data, dict) else None


def _read_text_or_empty(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def issue_ref_from_intent(path: Path) -> IssueRef | None:
    data = _read_checkpoint_json(path)
    match = ISSUE_URL.search(str(data.get("issue_url") or "")) if data else None
    return IssueRef(match.group(2), int(match.group(3)), match.group(1)) if match else None


def issue_state_via_gh(ref: IssueRef) -> str | None:
    cmd = ["gh", "issue", "view", str(ref.number), "--repo", ref.full_repo, "--json", "state", "--jq", ".state"]
    code, stdout, _ = harness_shell.run_cmd(cmd)
    return stdout.strip() or None if code == 0 else None
