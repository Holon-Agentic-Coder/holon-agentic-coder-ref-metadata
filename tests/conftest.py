import sys
from collections.abc import Iterator

import pytest
from workspace_guard import RealWorkspaceGuard


@pytest.fixture(autouse=True)
def no_real_runner_image_check(monkeypatch) -> None:
    # why: run_flow inspects the real runner image and may rebuild it; tests that need the check stub it themselves
    wrapper = sys.modules.get("run_holon_flow")
    if wrapper is not None:
        monkeypatch.setattr(wrapper, "stale_runner_image_refusal", lambda *a, **k: None)


@pytest.fixture(autouse=True)
def real_workspace_guard(monkeypatch: pytest.MonkeyPatch) -> Iterator[RealWorkspaceGuard]:
    guard = RealWorkspaceGuard().install(monkeypatch)
    yield guard
    if guard.violations:
        pytest.fail(f"test mutated the real harness workspace: {guard.violations}")
