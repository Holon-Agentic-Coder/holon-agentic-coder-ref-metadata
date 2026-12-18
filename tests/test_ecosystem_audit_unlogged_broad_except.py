from __future__ import annotations

import ast
from pathlib import Path

import ast_metrics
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
