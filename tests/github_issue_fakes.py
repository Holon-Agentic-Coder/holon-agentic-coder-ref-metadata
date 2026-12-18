from __future__ import annotations

from collections.abc import Mapping

import issue_ref
import pytest


def fake_issue_bodies(monkeypatch: pytest.MonkeyPatch, bodies: Mapping[str, str]) -> None:
    monkeypatch.setattr(issue_ref, "gh_issue_body", lambda ref: bodies.get(ref))
    monkeypatch.setattr(issue_ref, "gh_issue_comments", lambda ref: [])


def fake_issue_states(monkeypatch: pytest.MonkeyPatch, states: Mapping[str, str]) -> None:
    monkeypatch.setattr(issue_ref, "gh_issue_state", lambda ref: states.get(ref))
