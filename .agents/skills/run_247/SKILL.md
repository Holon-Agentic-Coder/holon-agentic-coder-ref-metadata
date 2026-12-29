---
name: run-247
description:
  Computes when a coding-agent (Claude, Codex, Antigravity, ...) usage limit resets and when to resume. Use when a run
  dies on a limit message naming a reset time.
---

# run_247

> Clock-read UTC timestamps only: take every time you write from `uv run python .agents/scripts/stamp.py now` (or
> `date -u +%Y-%m-%dT%H:%M:%SZ`), never typed or copied; see [.agents/rules.md](../../rules.md).

> [!NOTE] **Model tier: lowest.** This skill is mechanical, so run it in a dedicated subagent on the lowest-tier model,
> found by probing the harness as described in [`.agents/model-tiers.md`](../../model-tiers.md). Do not hard-code a
> model name here.

```bash
uv run python .agents/skills/run_247/scripts/limit_reset.py --runner <name> "<limit message>"
```

Prints JSON: `reset_at`, `resume_at` (reset + 1 min), `seconds_until_resume`, `kind`, `kind_source`, `label`.

- Exit `0`: wait until `resume_at`, then resume the same model from the checkpoint.
- Exit `1` (no reset named): credit exhaustion. Step down the active runner's model ladder per
  [holon-flow.md](../../holon-flow.md#-sole-change-path-the-holon-flow) (never switch runner without the maintainer's
  go-ahead); do not wait.
- `kind` is the message's own label (`weekly limit`), else the label of the runner's single `resets.json` entry when its
  reset matches this one, else `unknown`. Never guessed. Each labelled message replaces that runner's entry
  (`--no-record` skips).
- Parses `reset(s) <time|date|weekday|in N hours M minutes>`. Other wordings exit `1` until extended.
- `--self-test` checks the parser.

## Background watcher (`watch_limits.py`)

`/run_247` needs a live session, so it cannot help once the session's own tokens are gone. `scripts/watch_limits.py`
runs outside Claude: it tails `.subagent/flow_*.log` and `todo/flow-*.log`, runs the same parser on each limit message,
logs it once (`resume_at`, or credit exhaustion when no reset is named; no ntfy message) and, with `--relaunch`,
relaunches a stopped `claude-agent` flow from its checkpoint after `resume_at` (same agent and model,
`HOLON_TOKEN_REDUCE=0`, `HOLON_TURN_STALL_SECONDS=600`, `--allow-overlap` when the run had it, OAuth token from the
secrets file, never printed). **Credit reset with no reset time named**: the watcher probes the account with one tiny
`claude -p` call every `--probe-interval` seconds (default 600) and relaunches the stopped flow as soon as the probe
answers. Review loops are conversation-driven, so they are logged only, never resumed.

- Try it: `uv run python .agents/skills/run_247/scripts/watch_limits.py --once --dry-run`; `--self-test` checks it.
- Starts itself: `.claude/settings.json` has a `SessionStart` hook that launches `watch_limits.py` detached, without
  `--relaunch` until `holon-agentic-coder-ref-metadata#612` is fixed, so it logs limits and relaunches nothing (async,
  output to `~/.holon/limit-watch/watch.log`). The watcher takes an exclusive lock on `~/.holon/limit-watch/watch.lock`,
  so a second session's launch exits at once and only one watcher ever runs. A detached process survives the session
  losing its tokens. A limit that resets while no session is open is logged at the next session start (state is kept in
  `~/.holon/limit-watch/state.json`; history before the first poll is not logged).
- Without a session (reboot, no terminal open): copy `scripts/com.holon.limit-watch.plist` to `~/Library/LaunchAgents/`
  and `launchctl load` it; the same lock keeps it single. The plist still passes `--relaunch`, so do not load it until
  that issue is fixed.
