# Delivery recovery plan

Started 2026-12-26T13:59:49Z, ordered by the maintainer. Owner: the
[main orchestrator](../.agents/coordination.md#two-orchestrators).

## What went wrong

In the 24 hours before this plan, 24 pull requests of `holon-agentic-coder` were merged, but of 100 flow runs only 41
reached calibration (30 different flows): 30 stopped in a stage, 18 were refused before one, 11 were ended by a signal.
23 of the 41 ended with exit code 1 although their work was done, so they looked like failures. An earlier count the
same day gave 173 hours of flow time: 32 standing still, 32 on fixes during review, 32 on writing code, the rest on
tests, CI and reviewers.

Building Holon with Holon is the right approach. The shortfall was in the orchestration:

- Small faults were restarted around instead of fixed, so they stopped the next flow too.
- Flows that change the same files ran side by side without a look at what a merge would do to the others.
- Acceptance criteria grew during review (`hac#2128` from 1 to 11).
- Starts were reported as running before they ran, and stops were noticed late.
- Slow CI was treated as a given instead of as work.

## What is done about it

| Problem                                         | What the main orchestrator does                                                                                                                                      | Permanent fix                                                                                                                    | Done when                                                                              |
| :---------------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------- |
| A small fault stops a flow                      | Fixes it by hand at once, in a small tested pull request; every stop gets a diagnosis and a bug card                                                                 | `hac#2209` red main, `hac#2211` and `hac#2208` flaky tests, `hac#2183` git reads (merged)                                        | The same stop does not come back; each bug card has a guard that fails without its fix |
| Finished work is written again                  | Puts the saved fix in before the restart                                                                                                                             | `hac#2212` saved fix is used, `hac#2161` colliding fixes are kept                                                                | No round writes a fix a second time                                                    |
| Flows get in each other's way                   | Compares all branches with each other and with main before a merge is offered and after each one, prepares the solution before the flow stops, names the merge order | `merge_forecast.py` (coming), `hac#2214` a conflict is solved inside the review, `hac#2215` tests that came from main            | No flow stops because of a merge that could be foreseen                                |
| Starts are refused because main moved or is red | The launcher waits, and goes on by itself when main's change does not touch the plan's files                                                                         | `hac#2209`, launcher change in this repository, `meta#635`                                                                       | No refused start for these two reasons                                                 |
| CI answers late                                 | Works on it as improvement with priority, like any other fault                                                                                                       | `hac#2043` split test jobs, `hac#2206` whole-tree checks before the push, `hac#2205` proof over 20 runs                          | Unit and survival jobs answer within 10 minutes; no check fails first in CI            |
| Reviews without an end                          | Criteria are final at launch; over 4 hours a flow is inspected and cut or finished                                                                                   | `hac#2200` every criterion is proven by a run                                                                                    | No criterion is added after the start                                                  |
| Finished flows are logged as failed             | The reasons are grouped per run; a finished flow is checked by hand before it is called failed                                                                       | `hac#2121` and `hac#1932` missing evidence (16 of 22 grouped runs), `hac#2218` draft pull request and an own exit code (3 of 22) | A finished flow never ends with exit code 1                                            |
| Objects are briefly unreadable                  | Cause found on 2026-12-26: plain local clones hard-link the shared objects; scratch clones use --no-hardlinks                                                        | A guard that refuses a linked local clone                                                                                        | No stop with "unable to open loose object"                                             |
| Dead flows and empty slots                      | `slot_guard.py` runs in every session, its alarm is answered at once                                                                                                 | `hac#2029`                                                                                                                       | No stop stays unnoticed for more than 2 minutes                                        |
| Hand edits                                      | Notes each one with why Holon could not do it and what makes it unnecessary                                                                                          | The card named in the note                                                                                                       | No two hand edits for the same reason                                                  |

## State of the causes on 2026-12-27

Done: `hac#2032` with `meta#670` (independent check before a pull request leaves draft, and the launcher reads it),
`hac#2266` (git cannot read a configuration file for a moment), `hac#2264` (findings of a dropped round halt an approved
flow), `hac#2218` (own exit code for a finished flow held in draft), `hac#2222` (ready claimed before the independent
check).

Open:

- `hac#2185` targeted tests are the default in execute and review
- `hac#2161` one colliding resolver patch drops every fix of a round
- `hac#2043` split CI test jobs
- `hac#2212` a resumed review uses the saved fix
- `hac#2214` a merge on main that conflicts with a running review ends the flow
- `hac#2206` whole-tree checks before every push
- `hac#2274` a resumed review forgets an unfixed finding and approves
- `hac#2275` a streamed review round never widens the touch set or halts

## Order of work

1. Hand-written fixes that touch no running flow: `hac#2211`, `hac#2208`, `hac#2209`, the launcher, `meta#635`.
2. The running flows `hac#2161` and `hac#2043`.
3. `hac#2212`, `hac#2214` and `hac#2206`, as soon as the flows that hold their files are merged.
4. Other cards only when they share no file with the work above.

## How it is measured

Counted from `.subagent/flow_runs.jsonl` once a day, and written here:

| Measure                                      | At the start             | 2026-12-27                | Target                                  |
| :------------------------------------------- | :----------------------- | :------------------------ | :-------------------------------------- |
| Runs that reach calibration                  | 41 of 100                | 23 of 79 (29 of 100)      | 70 of 100                               |
| Finished runs that end with exit code 1      | 23 of 41                 | 5 of 23                   | 0                                       |
| Stops with a cause seen before               | not counted yet          | at least 10 causes        | 0                                       |
| Fixes written a second time                  | at least 3 on 2026-12-26 | NOT_MEASURED              | 0                                       |
| Pull request open until merged, middle value | about 4 hours            | 2.7 hours (26 merged)     | under 2 hours                           |
| Hand edits per day                           | at least 5 on 2026-12-26 | at least 16 in the window | falling, none twice for the same reason |

Window of 2026-12-27: 2026-12-26T10:00:00Z to 2026-12-27T10:00:00Z, so it overlaps the start window by 4 hours. Runs are
the rows of `flow_runs.jsonl` that ended in it (79, 15 different flows calibrated); of the 56 that did not calibrate, 21
reached no stage. The time to merge is taken from the merged pull requests of `holon-agentic-coder` (GitHub, opened to
merged; hand fixes included). Hand edits are the `Hand edit` comments on issues and pull requests of
`holon-agentic-coder` and this repository; an edit without such a comment is not counted. Causes seen before are a lower
limit: the bug cards that the `Flow stop` comments of the window name for more than one stop. NOT_MEASURED: no record
says whether a fix was written a second time.

How it is counted: `flow_runs.jsonl` gives the run list from 2026-12-25T14:00Z to 2026-12-26T14:00Z, and a run reached
calibration when its own log block says "calibrate: ok". Two counts of the same 24 hours differ by one run: 41
calibrated and 23 with exit code 1 by log block, 40 and 22 by the agent that grouped the reasons. The daily count uses
the log-block method.

When a target is missed two days in a row, the main orchestrator says so to the maintainer, names the reason and changes
the plan. The plan ends when all targets have held for three days.
