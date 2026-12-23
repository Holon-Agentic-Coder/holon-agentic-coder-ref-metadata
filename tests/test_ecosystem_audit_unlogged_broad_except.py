from __future__ import annotations

import ast
from pathlib import Path

import ast_metrics
import ecosystem_audit_scorecard
import ecosystem_audit_thresholds
import pytest
from ast_metrics_except import is_unlogged_broad_handler


def _unlogged(source: str) -> int:
    handlers = [n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.ExceptHandler)]
    return sum(is_unlogged_broad_handler(h) for h in handlers)


@pytest.mark.parametrize(
    "source",
    [
        "try:\n    pass\nexcept Exception:\n    pass\n",
        "try:\n    pass\nexcept Exception:\n    return None\n",
        "try:\n    pass\nexcept (ValueError, Exception):\n    continue\n",
        "try:\n    pass\nexcept builtins.Exception:\n    pass\n",
        "try:\n    pass\nexcept Exception:\n    print('failed')\n",
        "try:\n    pass\nexcept Exception:\n    try:\n        pass\n    except OSError:\n        logger.debug('x')\n",
    ],
)
def test_unlogged_broad_handlers_are_counted(source: str) -> None:
    assert _unlogged(source) == 1


@pytest.mark.parametrize(
    "source",
    [
        "try:\n    pass\nexcept Exception:\n    raise\n",
        "try:\n    pass\nexcept Exception:\n    logger.debug('failed')\n",
        "try:\n    pass\nexcept Exception as exc:\n    logger.warning('%s', type(exc).__name__)\n",
        "try:\n    pass\nexcept Exception as exc:\n    return str(exc)\n",
        "try:\n    pass\nexcept ValueError:\n    pass\n",
        "try:\n    pass\nexcept BaseException:\n    pass\n",
        "try:\n    pass\nexcept:\n    pass\n",
    ],
)
def test_logged_or_narrow_handlers_are_not_counted(source: str) -> None:
    assert _unlogged(source) == 0


def test_file_metrics_report_unlogged_broad_except_beside_broad_except(tmp_path: Path) -> None:
    path = tmp_path / "mod.py"
    path.write_text(
        "def a():\n    try:\n        pass\n    except Exception:\n        return None\n"
        "def b():\n    try:\n        pass\n    except Exception:\n        logger.exception('x')\n",
        encoding="utf-8",
    )
    result = ast_metrics.analyze_python_file(path, "mod.py")
    assert result["broad_except"] == 2
    assert result["unlogged_broad_except"] == 1


def _error_handling_score(**src: int) -> float:
    return ecosystem_audit_thresholds.score_repo_aspects({"codebase": {"src": src}})[7]


def test_broad_except_is_unscored_and_each_unlogged_handler_costs_half_a_point() -> None:
    assert _error_handling_score(broad_except=147, unlogged_broad_except=0) == 10.0
    assert _error_handling_score(broad_except=147, unlogged_broad_except=1) == 9.5
    assert _error_handling_score(bare_except=1, silent_except_pass=1, unlogged_broad_except=1) == 8.5
    assert _error_handling_score(unlogged_broad_except=40) == 0.0


def test_a_snapshot_without_the_unlogged_signal_keeps_the_former_score() -> None:
    assert _error_handling_score(broad_except=147) == 9.5


def test_the_scorecard_notes_the_formula_change_and_stays_parseable() -> None:
    src = {"broad_except": 147, "silent_except_pass": 0, "unlogged_broad_except": 1}
    report = {"repos": [{"name": "holon-agentic-coder", "codebase": {"src": src}}]}
    lines, means = ecosystem_audit_scorecard.render_scorecard_section(report, None, {}, {})
    assert lines[-1].startswith("- Aspect 8 formula changed 2026-12-23")
    assert lines[-1].endswith("(`aspect_8_legacy_broad_except_score`): HAC 9.5.")
    scores, parsed_means = ecosystem_audit_scorecard.parse_previous_scores("\n".join(lines))
    assert scores["hac"][8] == 9.5
    assert parsed_means["hac"] == means["holon-agentic-coder"][0]
