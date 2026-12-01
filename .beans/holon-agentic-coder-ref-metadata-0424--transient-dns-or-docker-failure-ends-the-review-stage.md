---
# holon-agentic-coder-ref-metadata-0424
title: "A transient DNS or Docker failure ends the review stage and throws away finished reviewer work"
status: in-progress
type: bug
priority: high
tags:
  - flow
  - review
  - reliability
  - holon-agentic-coder
created_at: 2026-11-24T12:58:00Z
updated_at: 2026-12-01T04:12:24Z
---

## Problem

At 2026-11-24T12:52:22Z the host lost DNS for a short time. Two flows failed in the same second:

- Bean 0405 (PR #275): Stage 4 failed with "Reviewer ensemble container dispatch exited with code 125 without writing
  results" after 12.5 minutes of iteration 1. The three reviewers' work was lost; the resume at 12:53:01Z started
  iteration 2 from nothing.
- Bean 0403 (PR #272): iteration 4 ended `verdict FAILED` after 4.5 minutes, and the ledger push failed with
  `ssh: Could not resolve hostname github.com`.

Both wrappers relaunched within 50 seconds, so the network was back at once. The same signatures appear at
2026-11-23T21:17:09Z (exit 125) and 2026-11-24T06:23:58Z (Stage 3 failed on the same DNS error), and on 2026-11-21
(ledger push).

## Goal

- The engine classifies these as transient infrastructure failures: `docker run` exit 125, DNS resolution failure,
  connection reset or refused to github.com or the model API.
- A transient failure is retried in place with backoff (for example 3 tries over 2 minutes) before the step fails. It
  does not count as a review iteration, and reviewer results already written are kept.
- A reviewer container writes each reviewer's result as soon as that reviewer finishes, so a later failure of the
  ensemble container loses at most the unfinished reviewers.
- The log names the failure as transient infrastructure, with the retry count.

## Expected gain

12.5 minutes of reviewer time and one iteration on PR #275 in this event alone; the previous audit counted 3 iterations
(22 minutes) of infrastructure churn.

## Notes

- Related: Bean 0384 (stall budget), Bean 0417 (wrapper completion gate), Bean 0421 (OOM kill, a different
  infrastructure failure).

## Audit evidence, 2026-11-27T07:49Z (fifth-merge audit)

- **`holon-coherence#66` (`coherence-metrics-unification`, `07:16:26Z`):** after `13.1 min` of Stage 4 review produced
  `3/3 APPROVED (0/0/0)` verdicts, `posting.py` (`gh pr comment` and `gh pr review` via GraphQL) failed with
  `Post "https://api.github.com/graphql": read tcp 127.0.0.1:63992->127.0.0.1:8080: read: connection reset by peer`.
  Stage 4 exited `failed` immediately without retrying the transient `gh` proxy reset, discarding `3/3` approval work
  and precipitating `CF-0044`. Ensure `flow/review/posting.py` uses the in-place retry wrapper.

## Evidence, 2026-12-01T03:45:52Z (bean 0619 flow, PR #462)

- Stage 4 review halted at iteration 2 because the **resolver** container exited `125` (`unexpected EOF`). Docker was
  healthy immediately afterwards, so the failure was transient. The loop did not retry the container start, and the
  resolver's partial edits were left uncommitted in the worktree (saved by hand to
  `/private/tmp/claude-501/-Users-thomashan-git-holon-agentic-coder-ref-metadata/ad94deee-79fe-4dc3-ae1e-0efa4ff315ae/scratchpad/partial-resolver-iter2-1796094551936.patch`).
- Proposed change: retry transient container exits (`125` / `unexpected EOF`) with backoff before halting, for the
  resolver as well as the reviewer ensemble, and preserve partial resolver work (commit or save it as a patch recorded
  in the checkpoint) so a resume does not lose or trip over it.

## Evidence, 2026-12-01T04:01:37Z (fifth-merge audit: Docker engine restarts end every live stage)

- The exit `125` on PR #462 was not a single-container fault. The Docker Desktop engine restarted twice and every stage
  container in flight died with `error waiting for container: unexpected EOF` in the same second:
  - 03:04:26Z, four flows: `stage4-main-baseline-guard` (resolver, iteration 2), `coherence-bookkeeping-gate` (reviewer
    ensemble, iteration 8), `coherence-wire-log-rotation` (planner, 30.4 min into a 35 min budget) and
    `stage5-evaluator-plan-ev-sync` (planner, 15.5 min). `com.docker.virtualization` logs "starting with pid 36240" at
    03:04:29Z; what stopped the engine is not in the logs read.
  - 03:38:29Z, three flows: `coherence-wire-log-rotation` (executor, 4.8 min), `stage5-evaluator-plan-ev-sync`
    (executor, 20.9 min) and `coherence-bookkeeping-gate` (reviewers, iteration 10). `com.docker.backend` logs
    `POST /update/apply` at 03:38:19Z (Docker Desktop 4.100.1 to 4.101.0) and "shutting down engines" at 03:38:23Z.
- Cost: seven stage runs ended; 71.6 min of planner and executor work was discarded (30.4 + 15.5 + 4.8 + 20.9) plus two
  reviewer passes and one resolver pass. The hand resumes were fast (0.4 to 0.8 min after the halt, 4.7 min for #462),
  so the loss is the redone stage, not the idle time.
- For the retry in this bean: an engine restart takes longer than "3 tries over up to 2 minutes" may allow; the retry
  should wait for `docker info` to succeed before it counts a try, and it applies to the planner and executor containers
  as well as the reviewers and the resolver. Auto-resume after the halt is bean `0630`.

## Evidence, 2026-12-01T04:12:24Z (who touched Docker Desktop at the two engine restarts)

- Read: the bean `0588` flow subagent transcript, the Docker Desktop host logs (`com.docker.backend`, `electron`,
  `install.log`, `Docker.log`) and every tool call of the session between 02:50Z and 03:40Z.
- 03:04Z restart: the backend log stops at 03:04:23Z with no shutdown line, Electron logs `before-quit` and
  `app.exit(104)` at 03:04:26Z, a new backend starts at 03:04:27Z and the engine runs again at 03:04:43Z. The `0588`
  subagent only probed afterwards (`docker info` 03:04:31Z, `docker version` 03:04:46Z) and relaunched its flow at
  03:04:49Z. No agent tool call quits or restarts Docker in that window. Cause still unconfirmed.
- 03:38Z restart: the GUI sent `POST /update/apply` at 03:38:19Z, the installer sent `/app/quit` at 03:38:23Z and
  relaunched the app at 03:38:29Z. The `0588` subagent ran `open -a Docker` once at 03:38:47Z, after the relaunch: it
  followed the restart and did not cause it.
- So the subagent restarted Docker zero times and launched it once; neither engine restart is its doing. The launch was
  still outside its brief: `CF-0091` and the new preamble bullet in `.agents/subagents.md` forbid restarting, quitting,
  updating or pruning Docker from any subagent.

## Acceptance Criteria

- `is_transient_infra_failure` classifies `docker run` exit `125`, DNS resolution failures, and connection
  reset/refused/timeout errors to GitHub, the local proxy, or model APIs as transient, while returning `False` for
  permanent HTTP/validation/auth failures.
- `retry_transient_infra` retries transient infrastructure failures in place with configurable backoff (default 3 tries
  over up to 2 minutes, injectable `sleep_fn`), logging each retry as `"transient infrastructure"` with the retry count
  and redacting secrets.
- `flow/review/posting.py` (`post_review_consensus`) retries transient posting failures (both raised exceptions and
  non-posted error result dicts from `post_fn`) in place without consuming a review iteration or discarding consensus
  work, emits a single `ACT-POST` ledger record, and fails immediately with zero retries on permanent errors.
- Unit tests in `apps/sandbox-executor/tests/test_posting_transient_retry.py` pass under `uv run pytest` covering
  transient classification, backoff retry recovery, retry exhaustion fail-closed behavior, and non-retry on permanent
  errors.
- Slice 2 (deferred): reviewer ensemble container dispatch retries exit `125` in place, persists each reviewer's result
  as soon as it finishes, and retries transient ledger push DNS errors.
- Slice 2 also covers the resolver (evidence 2026-12-01): a resolver container exit `125` or `unexpected EOF` is retried
  in place with backoff without consuming a review iteration, and when retries are exhausted the halt preserves the
  resolver's partial edits (committed or saved as a patch named in the checkpoint) instead of leaving them uncommitted.

## Progress

- Started slice 1 (`review-posting-transient-retry`) to classify transient infrastructure errors and retry
  `post_review_consensus` in place with backoff without touching `flow/review/loop.py` or `tests/flow/`.
- parked 2026-11-27: halted Stage 3 after 2 re-plans on omitted `flow/lazy_exports_review.py` and
  `tests/test_review_loop.py` (`CF-0064`); expanded intent scope upfront and queued behind Bean `0607` on
  `lazy_exports_review.py`.
