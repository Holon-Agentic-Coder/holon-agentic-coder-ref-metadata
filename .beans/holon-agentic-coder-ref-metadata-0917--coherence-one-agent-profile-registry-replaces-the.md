---
# holon-agentic-coder-ref-metadata-0917
title: "Coherence: one agent profile registry replaces the scattered per-agent tables and if-chains in run-agent"
status: completed
type: task
priority: normal
created_at: 2026-12-10T09:31:38Z
updated_at: 2026-12-10T11:53:01Z
---

## Notes

Aspect 6 (Extensibility, Coherence 9.4 in `docs/ecosystem-audit-report-2026-12-10T07-06-42Z.md`; the rubric asks for
shared registries over hardcoded switch/table duplication). On Coherence main `a835388`, `commands/agents.py` spreads
each coding agent over four places: `AGENT_BINARY_MAP`, `_AGENT_KEY_ENV_VARS`, an `if/elif` chain on the agent name in
`_apply_local_llm_env` and another in `_apply_auth_key_env`; `commands/agent_help.py` keeps a fifth copy of the names
(`SUPPORTED_AGENTS`). Adding an agent means editing five places in two files. The `run-agent` parser and each alias
parser repeat the same six option definitions, and both help screens repeat the same options text.

Fix: one `AgentProfile` registry (`commands/agent_profiles.py`) with binaries, auth-key env vars (and whether an
existing key is kept) and a local-LLM env applier per agent; `SUPPORTED_AGENTS` and `AGENT_BINARY_MAP` derive from it;
one shared parser-option helper and one shared help options block. HAC home: Coherence's own command layer (no harness
port).

- 2026-12-10T09:36:24Z: Intent drafted: todo/intent-0917-coh-agent-profile-registry.json (slug
  coh-agent-profile-registry, holon-coherence), coverage todo/intent-coverage-0917-coh-agent-profile-registry.json.
  Prototype on COH main a835388 (patch todo/prototype-coh-agent-profile-registry.patch): 4 files (2 new), +245/-117
  lines, 1 concern (agent seam as one registry). Full uv run task test 2704 passed, 9 deselected, 0 failed; ruff, ruff
  format, mypy, budget check green. launch_readiness --bean 0917 exit 0, No overlap; holon intent-check Missing none.
  Predicted EV 0.45 (COH scale), P(clean) 0.85, 1.25 slot-hours incl. 0.35 queue; F3 0.22, F4 0.17 (lambda scaled to COH
  EV, 0.95). Not launched.
- 2026-12-10T10:44:57Z: PR #172 (https://github.com/Holon-Agentic-Coder/holon-coherence/pull/172), head
  da4596aff431d22d0ce0a4c68e8f17582bc06439, review approved (3/3 reviewers, 0 findings), calibrated
  (plans/I-1796897490-coh-agent-profile-registry/P-1796897517-CLA-CO5.5_calibration.md in PR diff), CI green,
  MERGEABLE/CLEAN, not draft, model claude-opus-5-5
- 2026-12-10T11:53:01Z: Delivered via PR #172 (https://github.com/Holon-Agentic-Coder/holon-coherence/pull/172), merged
  into holon-coherence main as 9819e32. Acceptance checked on origin/main: agent_profiles.py registry, agents.py,
  agent_help.py and agent_flags.py name no agent; run-agent and alias parsers share one option helper; SUPPORTED_AGENTS
  and AGENT_BINARY_MAP derive from AGENT_PROFILES; test_added_profile_needs_no_other_edit present. Main CI on e16dd73
  pending at report time (make macos queued); re-check pending.

## Acceptance

- [ ] Each supported agent's binaries, auth-key env vars and local-LLM env live in one AgentProfile registry entry;
      agents.py, agent_help.py and agent_flags.py name no agent outside the registry.
- [ ] run-agent and every agent alias subcommand share one option definition and both help screens share one options
      block; SUPPORTED_AGENTS and AGENT_BINARY_MAP derive from the registry, and a test adds a profile with no other
      edit.
- [ ] No behaviour change; the full suite, ruff, mypy and the module budget check pass. Code is self-explaining: no
      docstrings and no comments except `# why:`.

## Resolution

Delivered via [PR #172](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/172) and merged into
`holon-coherence` `main` (`9819e32`). Every Acceptance item checked on `origin/main`; main CI on the merged head still
pending at report time.
