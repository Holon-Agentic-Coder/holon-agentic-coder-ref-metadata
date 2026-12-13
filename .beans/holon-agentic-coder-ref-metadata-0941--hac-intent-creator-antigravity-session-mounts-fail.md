---
# holon-agentic-coder-ref-metadata-0941
title: "HAC: intent-creator antigravity session mounts fail on macOS Docker Desktop (tmpfs under ro bind)"
status: todo
type: task
priority: normal
created_at: 2026-12-12T00:48:50Z
updated_at: 2026-12-13T13:41:56Z
---

## Notes

- 2026-12-13T13:41:56Z: Audit 2026-12-13T13:37:52Z (CF-0213): two resumed flows (0931, 0936) failed Stage 1 at
  2026-12-12T12:15:24Z with exit 125 because ~/.holon/sessions/antigravity/{log,cache,brain,conversations} were absent
  after cleanup.

## Acceptance

- A `--agent pi` flow starts Stage 1 on macOS with no Antigravity session anywhere and no `HOLON_AGENT_KEY` workaround:
  the intent-creator container launches without any Antigravity session bind or tmpfs mounts, since the intent-creator
  never invokes the antigravity runner.
- The antigravity runner itself keeps its session mounts exactly as specified on its own `RunnerSpec`; only the
  intent-creator role dispatch stops inheriting the antigravity mount profile.
- Tests cover the intent-creator dispatch producing zero Antigravity session mounts and the antigravity runner still
  producing them; existing antigravity mount and role-dispatch tests stay green and `uv run pytest` is green.

## Detail

On macOS with Docker Desktop, the intent-creator container (image `holon/orchestrator`, hardcoded
`INTENT_CREATOR_AGENT_ID = "antigravity"` in `launcher/role_dispatch.py`) fails with exit 125 whenever a session
directory exists: `antigravity_session_mounts()` binds the session `:ro` and then nests `ANTIGRAVITY_WRITABLE_TMPFS`
under it, and runc cannot create the tmpfs mountpoints inside the read-only bind ("mkdirat ... read-only file system").
Reproduced with plain `docker run -v dir:/mnt:ro --tmpfs /mnt/y`.

When no session directory exists the macOS refusal fires instead, so a `--agent pi` flow cannot start on macOS at all
unless `HOLON_AGENT_KEY` is set and no session path exists, which yields `[]` session mounts (intent-creator never
invokes a runner, so the mounts are unused).

Workaround used 2026-12-12 for bean 0436: stash `~/.gemini/antigravity-cli` and `~/.holon/sessions/antigravity`, launch
with a dummy `HOLON_AGENT_KEY`, restore once the container starts.

Fix candidates: drop the antigravity session mounts for the intent-creator role entirely (it never invokes agy), or
mount the session read-write / order tmpfs before the bind, or skip nesting tmpfs under ro binds on darwin.

## Resolution
