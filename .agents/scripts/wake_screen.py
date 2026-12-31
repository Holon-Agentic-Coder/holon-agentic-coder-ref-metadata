from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

LIMIT_MENU = "the usage-limit menu is open"
BUSY = "the conversation is working"
DIALOG = "a dialog or another screen is open"
OTHER_VIEW = "another agent's view is open"
PROMPT = "❯"
AGY_PROMPT = ">"
RULE = "─" * 10
ESCAPES = re.compile(r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b\[([0-9;:]*)([A-Za-z])|\x1b[()][A-Z0-9]")
FAINT_ON, FAINT_OFF = "2", ("", "0", "22")
COLOUR_ARGUMENTS = re.compile(r"[34]8[;:](?:5[;:]\d+|2[;:]\d+[;:]\d+[;:]\d+)")
WORKING = re.compile(r"^[✢✳✶✻✽·∗*] .+… \(")
BRAILLE_SPINNER = re.compile(r"^[⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏]")
AGY_BUSY_PHRASES = ("Running command...", "Thinking...")
PI_BUSY_FOOTER = ("esc to abort", "esc to cancel", "esc to interrupt")
OPTION = re.compile(r"^\s*(❯)?\s*\d+\.\s+(.*)")
WAIT_FOR_RESET = "Stop and wait for limit to reset"
MAIN_NOT_SHOWN = re.compile(r"^\s*◯ main\b")
LINES_ABOVE = 20


@dataclass(frozen=True)
class Screen:
    problem: str = ""
    text: str = ""


def plain(line: str, keep_faint: bool = True) -> str:
    shown, faint, position = [], False, 0
    for escape in ESCAPES.finditer(line):
        if keep_faint or not faint:
            shown.append(line[position : escape.start()])
        position = escape.end()
        if escape[2] == "m":
            for code in COLOUR_ARGUMENTS.sub("39", escape[1]).split(";"):
                faint = code == FAINT_ON or (faint and code not in FAINT_OFF)
    if keep_faint or not faint:
        shown.append(line[position:])
    return "".join(shown).replace("\xa0", " ")


def is_same_text(shown: str, wanted: str) -> bool:
    return "".join(shown.split()) == "".join(wanted.split())


def _input_box(lines: Sequence[str], prompt: str = PROMPT) -> tuple[int, int] | None:
    for top in range(len(lines) - 1, 0, -1):
        if lines[top].startswith(prompt) and lines[top - 1].startswith(RULE):
            bottom = next((row for row in range(top + 1, len(lines)) if lines[row].startswith(RULE)), None)
            return (top, bottom) if bottom else None
    return None


def _pi_input_box(lines: Sequence[str]) -> tuple[int, int] | None:
    rules = [row for row, line in enumerate(lines) if line.startswith(RULE)]
    for index in range(len(rules) - 1, 0, -1):
        bottom = rules[index]
        if any(line.strip() for line in lines[bottom + 1 :]):
            return rules[index - 1] + 1, bottom
    return None


def _is_limit_menu(lines: Sequence[str]) -> bool:
    options = [(row, found) for row, line in enumerate(lines) if (found := OPTION.match(line))]
    chosen = [index for index, (_, found) in enumerate(options) if found[1]]
    if not chosen:
        return False
    first = last = chosen[-1]
    while first > 0 and options[first - 1][0] == options[first][0] - 1:
        first -= 1
    while last + 1 < len(options) and options[last + 1][0] == options[last][0] + 1:
        last += 1
    return any(found[2].startswith(WAIT_FOR_RESET) for _, found in options[first : last + 1])


def _read_claude_screen(captured: Sequence[str], lines: Sequence[str]) -> Screen:
    box = _input_box(lines)
    if box is None:
        return Screen(LIMIT_MENU if _is_limit_menu(lines) else DIALOG)
    top, bottom = box
    below, above = lines[bottom + 1 :], lines[max(0, top - LINES_ABOVE) : top - 1]
    if any("esc to interrupt" in line for line in below) or any(WORKING.match(line) for line in above):
        return Screen(BUSY)
    if any(MAIN_NOT_SHOWN.match(line) for line in below):
        return Screen(OTHER_VIEW)
    if any(OPTION.match(line) for line in below):
        return Screen(DIALOG)
    typed = [plain(line, keep_faint=False) for line in captured[top:bottom]]
    return Screen(text="\n".join([typed[0].removeprefix(PROMPT), *typed[1:]]).strip())


def _read_agy_screen(captured: Sequence[str], lines: Sequence[str]) -> Screen:
    box = _input_box(lines, prompt=AGY_PROMPT)
    if box is None:
        return Screen(DIALOG)
    top, bottom = box
    below, above = lines[bottom + 1 :], lines[max(0, top - LINES_ABOVE) : top - 1]
    if any("esc to cancel" in line.lower() for line in below) or any(
        BRAILLE_SPINNER.match(line) or any(phrase in line for phrase in AGY_BUSY_PHRASES) for line in above
    ):
        return Screen(BUSY)
    if any(OPTION.match(line) for line in below):
        return Screen(DIALOG)
    typed = [plain(line, keep_faint=False) for line in captured[top:bottom]]
    return Screen(text="\n".join([typed[0].removeprefix(AGY_PROMPT), *typed[1:]]).strip())


def _read_pi_screen(captured: Sequence[str], lines: Sequence[str]) -> Screen:
    box = _pi_input_box(lines)
    if box is None:
        return Screen(DIALOG)
    top, bottom = box
    below, above = lines[bottom + 1 :], lines[max(0, top - LINES_ABOVE) : top - 1]
    if any(phrase in line.lower() for line in below for phrase in PI_BUSY_FOOTER) or any(
        BRAILLE_SPINNER.match(line) for line in above
    ):
        return Screen(BUSY)
    if any(OPTION.match(line) for line in below):
        return Screen(DIALOG)
    typed = [plain(line, keep_faint=False) for line in captured[top:bottom]]
    return Screen(text="\n".join(typed).strip())


def read_screen(captured: Sequence[str], kind: str = "claude") -> Screen:
    lines = [plain(line) for line in captured]
    if kind == "claude":
        return _read_claude_screen(captured, lines)
    if kind == "antigravity":
        return _read_agy_screen(captured, lines)
    if kind == "pi":
        return _read_pi_screen(captured, lines)
    return Screen(DIALOG)
