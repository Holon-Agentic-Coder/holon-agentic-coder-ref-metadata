from __future__ import annotations

from typing import Any


class CallStub:
    def __init__(self, return_value: Any = None, side_effect: Any = None) -> None:
        self.return_value = return_value
        self.side_effect = side_effect
        self.calls: list[tuple[tuple[Any, ...], dict[str, Any]]] = []

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        self.calls.append((args, kwargs))
        if callable(self.side_effect):
            return self.side_effect(*args, **kwargs)
        return self.return_value

    @property
    def call_args(self) -> tuple[tuple[Any, ...], dict[str, Any]]:
        return self.calls[-1]


def stub_attribute(monkeypatch: Any, owner: Any, name: str, return_value: Any = None) -> CallStub:
    stub = CallStub(return_value=return_value)
    monkeypatch.setattr(owner, name, stub)
    return stub
