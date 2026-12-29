# Model Tiers

Skills and delegated tasks name a **tier**, never a model. The model behind a tier changes as each harness ships new
ones, so it is **probed from the harness at the time of use**, never copied into a skill, a table or a settings file. A
frontmatter `model:` or a project-level model override (for example `CLAUDE_CODE_SUBAGENT_MODEL`) is a fixed name that
applies to one harness only and goes stale; do not use either.

| Tier       | Use it for                                                                                    |
| ---------- | --------------------------------------------------------------------------------------------- |
| **lowest** | Mechanical, script-driven or additive work: installs, cleanup, triage, limit maths, conflicts |
| **middle** | Multi-step work with real judgement                                                           |
| **top**    | Reviews, design and anything whose mistake is costly                                          |

## Harness roles

| Role                                                                    | Tier   |
| ----------------------------------------------------------------------- | ------ |
| Slot orchestrators (flow drivers), post-merge, merge watcher, readiness | lowest |
| Intent drafting, re-cuts, harness issue delivery, audits                | middle |
| The same roles after a middle-tier attempt failed or its intent halted  | top    |

The [independent check](coordination.md#slot-orchestrators-and-token-measurement) of a ready PR runs on a stronger tier
than the slot orchestrator.

Every `general-purpose` spawn names its tier's model explicitly; a spawn without one inherits the session model (the top
tier).

## Resolving a tier

Run the probe for the harness you are running on, at the time of use. It asks the harness what it offers now and sorts
every model into a size family by generic markers in its name (`nano`, `tiny`, `lite`, `mini`, then `flash`, `haiku`,
`small`, then `sonnet`, then `fable`, `ultra`, `opus`, `pro`, `large`). Within a family the markers are listed strongest
first, so in the top family `fable` runs before `opus` (maintainer, 2026-12-10). It never relies on a fixed model name,
so a new model is placed as soon as the harness lists it.

| Tier       | Resolves to                                                                                          |
| ---------- | ---------------------------------------------------------------------------------------------------- |
| **lowest** | every model of the lowest family present; strongest marker, newest version, then lowest effort first |
| **middle** | every model of the next family up; strongest marker, newest version, then highest effort first       |
| **top**    | every model of the highest family present; strongest marker, newest version, then highest effort     |

The version is the numbers in the id (`5-5` is newer than `5-2` and `4-6`); a version tie keeps the order the harness
lists its models. With only one family every tier resolves to it; with two, middle and top coincide. `--tier X` prints
the first model of tier X as `model`. `--ladder` also prints the fallback ladder: every top model, then every middle
model, then every lowest model (repeats removed), so a limit on one top model falls to the next top model, not to the
middle tier.

| Harness                         | Probe                                                                                                                                                                                            |
| ------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Antigravity                     | `python3 .agents/scripts/lowest_model.py --probe antigravity --tier <tier>` (reads `agy models`)                                                                                                 |
| `holon` CLI (`--model`)         | `python3 .agents/scripts/lowest_model.py --probe holon --runner <runner> --tier <tier>` (reads `holon models --json --agent <runner>`)                                                           |
| Claude Code and other harnesses | Read the model options your own subagent tool offers (for Claude Code, the `model` values of the `Agent` tool; for pi, the `provider/model` ids in its models config), then `--candidates a,b,c` |

`--tier` defaults to `lowest`. The output is JSON: `model` (the tier's first model, or with `--check-available` its
first that answers), `ladder` (with `--ladder`), `tiers` (every tier's models in order), `lowest`, `ranked` (every model
the probe could place), `unranked` (names with no size marker) and, with `--check-available`, `checked`.

**Availability.** `--check-available` sends each candidate a one-line prompt with the runner's cheapest call
(`claude -p --model <id> "reply ok"` for Claude Code and `claude-agent`, `agy --print --model <id> "reply ok"` for
Antigravity) and returns the first that answers. A candidate that reports a usage or spend limit is `limited` and one
that errors or times out is `failed`; both are skipped. The candidates are the tier's models, and with `--ladder` the
rest of the ladder below them, so `--tier top --ladder --check-available` returns the strongest model that answers now.
Exit 1 when none answers or the runner has no availability check.

**Never guess.** While the harness lists any model the probe cannot rank (codenames with no size marker), no tier is
resolved: the probe exits 1 with the `unranked` list, because an opaque codename could sit anywhere on the ladder.
Neither `agy models` nor `holon models --json` carries size, tier or order metadata for its models (`fallback_tier`
names the runner's priority, not the model's size), so a runner whose models are codenamed, such as `antigravity-agent`,
cannot be resolved by the probe; for that runner follow the "Default Holon coding model" hard rule in
[AGENTS.md](../AGENTS.md). If the harness adds a model the probe should place, extend the markers in `lowest_model.py`
rather than hard-coding a model in a skill.

Confirm the chosen model answers before relying on it (`--check-available`). If the probe fails (exit 1) but the harness
can still spawn a per-child subagent — pi's native `subagent` tool with the `pi-subagents` extension installed, for
example — start the dedicated subagent anyway and omit the `model` so the child inherits the active model, and say so in
the report. A probe that cannot rank is never grounds for running inline. Run inline on the active model only when the
harness genuinely cannot pick a model per subagent (no subagent tool in the session roster), and say so in the report.
Never fail the skill over it. Invoking a skill that names a tier is the operator's authorization to delegate (the
"Skill-named delegation is authorization" hard rule in [AGENTS.md](../AGENTS.md)).

## How a skill uses it

A skill that declares **Model tier: lowest** runs as follows:

1. The parent agent resolves the lowest tier (`--tier lowest`), then starts a **dedicated subagent** on it and passes it
   the skill file plus the target (PR number, path, message). The subagent's output stays out of the parent's context;
   it returns a short report.
2. If the subagent cannot finish (an escalation the skill names, or repeated failure), re-run it one tier up: **lowest**
   $\rightarrow$ **middle** $\rightarrow$ **top**, each resolved with `--tier middle` or `--tier top` at that time. A
   flow launches and steps down per [holon-flow.md](holon-flow.md#-sole-change-path-the-holon-flow)
   (`--tier top --ladder` for rankable runners; the "Default Holon coding model" rule in [AGENTS.md](../AGENTS.md) for
   `antigravity-agent`).

Skills that carry no tier (the PR reviewers and the review loop, `answer`) run on the session's model.
