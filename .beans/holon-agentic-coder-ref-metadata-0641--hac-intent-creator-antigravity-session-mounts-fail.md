---
# holon-agentic-coder-ref-metadata-0641
title: "HAC: intent-creator antigravity session mounts fail on macOS Docker Desktop (tmpfs under ro bind)"
status: todo
type: task
priority: normal
created_at: 2026-12-12T00:48:50Z
updated_at: 2026-12-12T00:48:50Z
---

## Notes

## Resolution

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
