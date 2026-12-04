---
# holon-agentic-coder-ref-metadata-0698
title: "HAC: flow log redactor masks the word init after key: in intent goal text (false-positive secret redaction)"
status: todo
type: task
priority: normal
created_at: 2026-12-04T03:13:17Z
updated_at: 2026-12-04T03:13:17Z
---

## Notes

## Resolution

## Notes

### Evidence

- Flow `hac-antigravity-token-usage` Stage 1 log (`todo/flow-hac-antigravity-token-usage.log`, the echoed Goal): the
  intent text `an 'event' key: 'init', 'step_update'` printed as `an 'event' key: '*******', 'step_update'`. The
  committed intents ledger row keeps `'init'`, so only the host log display is affected.

### Proposed Change

Narrow the log redaction pattern so a quoted ordinary word after `key:` in prose is not treated as a secret value, with
a hermetic test.

## Acceptance Criteria

- [ ] Intent goal text `'event' key: 'init'` is echoed unredacted while real secret assignments stay masked; tests pass.
