import sys
from collections.abc import Iterator
from pathlib import Path

import pytest
from workspace_guard import RealWorkspaceGuard


@pytest.fixture(autouse=True)
def no_real_runner_image_check(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # why: run_flow inspects the real runner image, host processes, quota probes and GH batch state; isolate tests
    monkeypatch.delenv("HOLON_FLOW_CAP", raising=False)
    monkeypatch.setenv("HOLON_QUOTA_MARKER_DIR", str(tmp_path / "quota-markers"))
    monkeypatch.setenv("HOLON_FLOW_STATE_DIR", str(tmp_path / ".subagent"))
    wrapper = sys.modules.get("run_holon_flow")
    if wrapper is not None:
        monkeypatch.setattr(wrapper, "stale_runner_image_refusal", lambda *a, **k: None)
        monkeypatch.setattr(wrapper, "launch_admission_refusal", lambda *a, **k: None)
        monkeypatch.setattr(wrapper, "quota_probe_refusal", lambda *a, **k: None)
        monkeypatch.setattr(wrapper, "non_default_runner_refusal", lambda *a, **k: None)
        monkeypatch.setattr(
            wrapper, "record_batch_readiness", lambda *a, **k: {"status": "skipped", "verdict_line": None}
        )


@pytest.fixture(autouse=True)
def real_workspace_guard(monkeypatch: pytest.MonkeyPatch) -> Iterator[RealWorkspaceGuard]:
    guard = RealWorkspaceGuard().install(monkeypatch)
    yield guard
    if guard.violations:
        pytest.fail(f"test mutated the real harness workspace: {guard.violations}")
