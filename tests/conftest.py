import pytest
from workspace_guard import RealWorkspaceGuard


@pytest.fixture(autouse=True)
def real_workspace_guard(monkeypatch):
    guard = RealWorkspaceGuard().install(monkeypatch)
    yield guard
    if guard.violations:
        pytest.fail(f"test mutated the real harness workspace: {guard.violations}")
