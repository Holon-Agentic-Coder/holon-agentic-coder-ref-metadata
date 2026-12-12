---
# holon-agentic-coder-ref-metadata-0728
title: "stamp.py touch matches beans whose slug contains the id"
status: completed
type: bug
priority: high
tags:
  - harness
  - timestamps
created_at: 2026-12-05T10:17:14Z
updated_at: 2026-12-05T10:17:36Z
---

## Notes

`uv run python .agents/scripts/stamp.py touch 0153` failed with "expected exactly one bean file for 0153, found 3".
There are no duplicate ids: `bean_file` globbed `*-0153-*.md`, which also matches beans 0604
(`...-0604--harness-and-high-value-beans-starve-behind-0153-slices.md`) and 0608
(`...-0608--reason-comments-deleted-by-0153-slices-are-never-r.md`), whose slugs mention 0153. Any bean whose id appears
in another bean's slug was untouchable through `stamp.py`.

## Resolution

`stamp.bean_file` now globs `*-<id>--*.md`: the id is followed by the `--` slug separator that `new_bean.py` always
writes and that a slug can never contain (slugify collapses dashes), the same anchor `intent_coverage.py` already uses.
`bean_file("0153")` now resolves to the 0153 bean only. Tests in `tests/test_stamp.py`
(`test_touch_finds_the_bean_when_other_slugs_mention_its_id`, `test_a_missing_bean_id_still_fails`) failed before the
fix and pass after; the first is added to the `clock-read-utc-timestamps` registry entry.
