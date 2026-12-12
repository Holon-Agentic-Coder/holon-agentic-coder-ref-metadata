from __future__ import annotations

FAILURE_TAIL_LINES = 200
SUMMARY_HEADER = "Holon Flow Summary"
SUMMARY_ERROR_MARKER = "-> Error:"
RESOLVER_TEST_HALT = "resolver pre-push test failed"
CODE_HALT_MESSAGE = (
    "Stage 4 halted because the resolver's pre-push tests failed: this is a code halt, not a quota or session limit. "
    "The flow is not retried on another model; fix the failing tests the resolver introduced (or salvage its "
    "uncommitted edits), then resume from the checkpoint."
)


def is_rule_line(line: str) -> bool:
    stripped = line.strip()
    return bool(stripped) and set(stripped) == {"="}


def summary_block(lines: list[str]) -> list[str] | None:
    headers = [index for index, line in enumerate(lines) if SUMMARY_HEADER in line]
    if not headers:
        return None
    block: list[str] = []
    for line in lines[headers[-1] + 1 :]:
        if is_rule_line(line):
            break
        block.append(line)
    return block


def exit_failure_text(output: str) -> str:
    lines = output.splitlines()
    block = summary_block(lines)
    if block is None:
        return "\n".join(lines[-FAILURE_TAIL_LINES:])
    errors = [index for index, line in enumerate(block) if SUMMARY_ERROR_MARKER in line]
    return "\n".join(block[errors[0] :] if errors else block)


def is_code_halt(output: str) -> bool:
    return RESOLVER_TEST_HALT in exit_failure_text(output).lower()
