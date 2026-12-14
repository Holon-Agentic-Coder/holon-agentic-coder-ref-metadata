from __future__ import annotations

from collections.abc import Callable

REPL_PLACEHOLDER = "__REPL_EXPR__"
UNESCAPES = {"n": "\n", "r": "\r", "t": "\t", "\\": "\\", "'": "'", '"': '"', "`": "`", "$": "$"}


def _is_ident_char(char: str) -> bool:
    return char.isalnum() or char in ("_", "$")


def _skip_whitespace(text: str, index: int) -> int:
    while index < len(text) and text[index].isspace():
        index += 1
    return index


def _skip_line_comment(text: str, index: int) -> int:
    newline = text.find("\n", index)
    return len(text) if newline == -1 else newline + 1


def _skip_block_comment(text: str, index: int) -> int:
    end = text.find("*/", index + 2)
    return len(text) if end == -1 else end + 2


def _read_quoted(text: str, index: int) -> tuple[str, int]:
    quote = text[index]
    index += 1
    out: list[str] = []
    while index < len(text):
        char = text[index]
        if char == quote:
            return "".join(out), index + 1
        if char == "\\" and index + 1 < len(text):
            nxt = text[index + 1]
            out.append(UNESCAPES.get(nxt, nxt))
            index += 2
            continue
        out.append(char)
        index += 1
    return "".join(out), index


def _interp_replacement(raw_expr: str) -> str:
    stripped = raw_expr.strip()
    if len(stripped) >= 2 and stripped[0] == stripped[-1] and stripped[0] in ("'", '"'):
        value, end = _read_quoted(stripped, 0)
        if end == len(stripped):
            return value
    return REPL_PLACEHOLDER


def _read_template(text: str, index: int, capture: bool) -> tuple[str, list[str], int]:
    index += 1
    out: list[str] = []
    nested: list[str] = []
    while index < len(text):
        char = text[index]
        if char == "`":
            return ("".join(out) if capture else ""), nested, index + 1
        if char == "\\" and index + 1 < len(text):
            nxt = text[index + 1]
            if capture:
                out.append(UNESCAPES.get(nxt, nxt))
            index += 2
            continue
        if text.startswith("${", index):
            inner_cmds, next_index = _scan_js(text, index + 2, stop_at_brace=True)
            nested.extend(inner_cmds)
            if capture:
                raw_expr = text[index + 2 : max(index + 2, next_index - 1)]
                out.append(_interp_replacement(raw_expr))
            index = next_index
            continue
        if capture:
            out.append(char)
        index += 1
    return ("".join(out) if capture else ""), nested, index


def _scan_dollar_call(text: str, index: int) -> tuple[list[str], int]:
    pos = _skip_whitespace(text, index + 1)
    if text.startswith(".raw", pos):
        pos = _skip_whitespace(text, pos + 4)
    if pos < len(text) and text[pos] == "`":
        cmd, nested, end = _read_template(text, pos, capture=True)
        return [cmd, *nested], end
    if pos < len(text) and text[pos] == "(":
        arg = _skip_whitespace(text, pos + 1)
        if arg < len(text) and text[arg] in ("'", '"'):
            cmd, end = _read_quoted(text, arg)
            return [cmd], end
        if arg < len(text) and text[arg] == "`":
            cmd, nested, end = _read_template(text, arg, capture=True)
            return [cmd, *nested], end
    return [], index + 1


def _scan_js(text: str, index: int, stop_at_brace: bool = False) -> tuple[list[str], int]:
    commands: list[str] = []
    brace_depth = 0
    while index < len(text):
        char = text[index]
        if stop_at_brace and char == "{":
            brace_depth += 1
            index += 1
            continue
        if stop_at_brace and char == "}":
            if brace_depth == 0:
                return commands, index + 1
            brace_depth -= 1
            index += 1
            continue
        if text.startswith("//", index):
            index = _skip_line_comment(text, index)
            continue
        if text.startswith("/*", index):
            index = _skip_block_comment(text, index)
            continue
        if char in ("'", '"'):
            _, index = _read_quoted(text, index)
            continue
        if char == "`":
            _, nested, index = _read_template(text, index, capture=False)
            commands.extend(nested)
            continue
        if char == "$" and (index == 0 or not _is_ident_char(text[index - 1])):
            found, index = _scan_dollar_call(text, index)
            commands.extend(found)
            continue
        index += 1
    return commands, index


def extract_repl_commands(code: str) -> list[str]:
    commands, _ = _scan_js(code, 0)
    return commands


def check_repl_code(code: str, cwd: str, checker: Callable[[str, str], str | None]) -> str | None:
    for command in extract_repl_commands(code):
        reason = checker(command, cwd)
        if reason:
            return reason
    return None
