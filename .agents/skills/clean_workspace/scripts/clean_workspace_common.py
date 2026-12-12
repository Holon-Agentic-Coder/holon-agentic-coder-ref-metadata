import json
import re
from pathlib import Path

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
CLOSED_BEAN_STATUSES = ("completed", "scrapped")
ATTEMPT_LOG = re.compile(r"\.log\.attempt\d+$")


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
