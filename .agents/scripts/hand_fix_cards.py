#!/usr/bin/env python3
from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from typing import Protocol

HAND_FIX_SECTION = re.compile(r"^## Hand edit\b", re.MULTILINE)
TARGET_PREFIX = "holon-agentic-coder#"
ON_TOP_OF_LIMIT = 3


class Card(Protocol):
    @property
    def ref(self) -> str:
        raise NotImplementedError

    @property
    def body(self) -> str:
        raise NotImplementedError


def is_hand_fix(body: str) -> bool:
    return HAND_FIX_SECTION.search(body) is not None


def on_top_of_limit(hand_fix_refs: Iterable[str]) -> frozenset[str]:
    return frozenset(sorted(ref for ref in hand_fix_refs if ref.startswith(TARGET_PREFIX))[:ON_TOP_OF_LIMIT])


def counted[C: Card](in_progress: Sequence[C]) -> list[C]:
    extra = on_top_of_limit(card.ref for card in in_progress if is_hand_fix(card.body))
    return [card for card in in_progress if card.ref not in extra]
