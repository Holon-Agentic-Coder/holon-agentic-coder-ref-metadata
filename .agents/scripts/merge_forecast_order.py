from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence


def _largest_conflict_free(
    numbers: frozenset[int], neighbours: Mapping[int, set[int]], flows_hit: Mapping[int, int]
) -> frozenset[int]:
    if not numbers:
        return frozenset()
    busiest = max(sorted(numbers), key=lambda number: len(neighbours[number] & numbers))
    if not neighbours[busiest] & numbers:
        return numbers
    without = _largest_conflict_free(numbers - {busiest}, neighbours, flows_hit)
    kept = _largest_conflict_free(numbers - {busiest} - neighbours[busiest], neighbours, flows_hit) | {busiest}

    def worth(chosen: frozenset[int]) -> tuple[int, int]:
        return len(chosen), -sum(flows_hit.get(number, 0) for number in chosen)

    return max(kept, without, key=worth)


def conflict_free_first(
    numbers: Sequence[int],
    conflicts: Collection[frozenset[int]],
    needs_work: Collection[int],
    flows_hit: Mapping[int, int],
) -> list[int]:
    neighbours = {
        number: {other for pair in conflicts if number in pair for other in pair if other != number}
        for number in numbers
    }
    clean = frozenset(number for number in numbers if number not in needs_work)
    first = _largest_conflict_free(clean, neighbours, flows_hit)

    def place(number: int) -> tuple[bool, bool, int, int]:
        return number in needs_work, number not in first, flows_hit.get(number, 0), number

    return sorted(numbers, key=place)
