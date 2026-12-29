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
def no_real_stoppage_listing(monkeypatch: pytest.MonkeyPatch) -> None:
    # why: the launch gate reads the real board, processes and flow logs; its own test puts the listing in place
    import launch_readiness_gates
    import stoppages

    monkeypatch.setattr(launch_readiness_gates, "stoppage_listing", lambda root: stoppages.Listing())


@pytest.fixture(autouse=True)
def intents_without_the_test_constraint_are_launchable(
    monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest
) -> None:
    # why: the constraint gate has its own tests; every other test launches a minimal intent to reach a later step
    if request.node.path.name == "test_flow_targeted_tests_forwarding.py":
        return
    import flow_targeted_tests
    import run_holon_flow

    for module in (flow_targeted_tests, run_holon_flow):
        monkeypatch.setattr(module, "full_suite_constraint_refusal", lambda intent: None)


@pytest.fixture(autouse=True)
def real_workspace_guard(monkeypatch: pytest.MonkeyPatch) -> Iterator[RealWorkspaceGuard]:
    guard = RealWorkspaceGuard().install(monkeypatch)
    yield guard
    if guard.violations:
        pytest.fail(f"test mutated the real harness workspace: {guard.violations}")
