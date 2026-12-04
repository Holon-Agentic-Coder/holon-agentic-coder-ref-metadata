---
# holon-agentic-coder-ref-metadata-0703
title: "HAC: Stage 4 resolver rejects Nits on in-scope files as out of scope (PR #570 stale docstring)"
status: todo
type: task
priority: normal
created_at: 2026-12-04T04:46:44Z
updated_at: 2026-12-04T05:25:16Z
---

## Notes

On PR #570 (bean 0693) review iteration 2, the native resolver rejected 3 Nits as "out of scope" although they asked to
delete a stale module-docstring line in `scripts/ci_bookkeeping_chain.py`, a file in the intent scope. The stale line
contradicted the new behaviour and the PR still reached consensus.

Audit 2026-12-04T05:24:59Z: cost of the #570 miss. The rejected Nit was applied by hand after calibration (commit
`ec7a69e21` 04:47Z), which withdrew consensus and forced review iteration 4 + a second calibration (04:47-04:59Z, ~12m)
and left #570 at **10 pipeline heads / 100 runs / 27 cancelled** (worst of the wave).

## Acceptance

- The resolver may reject a Nit as out of scope only when the named file is outside the intent scope; a Nit on an
  in-scope file is applied or rejected with a substantive reason.
- A Nit asking to remove a docstring or non-`# why:` comment is always applied.
- pytest covers both rules.

## Resolution
