from __future__ import annotations

import re
import unicodedata

VAGUE = re.compile(r"\.\.\.|\u2026|\betc\b", re.IGNORECASE)
SEPARATORS = re.compile(r"[\s;|()<>\"'\u2013\u2014\u2192]+|,(?![^{]*\})|=>")
ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(?P<body>.*)$")
HEADING = re.compile(r"^\s{0,3}(?P<level>#+)\s*(?P<text>.*?)\s*#*\s*$")
TOUCH_SET = re.compile(r"^\W*touch\s+set\b", re.IGNORECASE)
RULE = re.compile(r"^\s*(?:-{3,}|\*{3,}|_{3,})\s*$")
SYMBOLS = re.compile(r"\(?\bsymbols\s*:.*$", re.IGNORECASE)
LOOKS_LIKE_PATH = re.compile(r"/|\w\.\w|^\.\w")
PATH_CHARACTERS = re.compile(r"[\w./@~\-*?\[\]{},!]+")
GLOB_CHARACTERS = frozenset("*?[{")
GLOB_PIECE = re.compile(r"\*\*/|\*+|\?|\[[^\]]*\]|\{[^}]*\}|[^*?\[{]+|.")
KNOWN_WORDS = re.compile(
    r"add(ed|s)?|and|creat(e|ed)|delet(e|ed)|edit(ed)?|extend(ed)?|files?|modif(y|ied)|new|remov(e|ed)|tests?|updat(e|ed)",
    re.IGNORECASE,
)


class NotUnderstood(ValueError):
    pass


def normalised(path: str) -> str:
    return re.sub(r"/{2,}", "/", unicodedata.normalize("NFC", path.strip())).removeprefix("./").lstrip("/")


def _pieces(text: str) -> list[str]:
    pieces = []
    for raw in filter(None, SEPARATORS.split(text)):
        bold = raw[2:-2] if raw.startswith("**") and raw.endswith("**") and len(raw) > 4 else raw
        pieces.append(bold.rstrip(".,:!"))
    return [piece for piece in pieces if piece]


def _paths_of_piece(piece: str) -> set[str]:
    parts = [part for part in re.split(r"[:#]+", piece) if part]
    paths = {part for part in parts if LOOKS_LIKE_PATH.search(part)}
    for path in paths:
        if not PATH_CHARACTERS.fullmatch(path) or path.count("{") != path.count("}"):
            raise NotUnderstood(piece)
    return {normalised(path) for path in paths}


def loosely_named(text: str) -> set[str]:
    spans = re.findall(r"`([^`]+)`", text)
    found = {normalised(span) for span in spans}
    for piece in _pieces(text.replace("`", " ").replace("\\_", "_")):
        try:
            found |= _paths_of_piece(piece)
        except NotUnderstood:
            continue
    return found


def named_paths(text: str) -> set[str]:
    described = SYMBOLS.sub("", text.replace("\\_", "_")).strip()
    if VAGUE.search(described) or described.count("`") % 2:
        raise NotUnderstood(text)
    spans = re.findall(r"`([^`]+)`", described)
    paths: set[str] = set()
    other: list[str] = []
    for piece in _pieces(described.replace("`", " ")):
        named = _paths_of_piece(piece)
        paths |= named
        if not named and (word := piece.strip("*:-")) and not KNOWN_WORDS.fullmatch(word):
            other.append(piece)
    if not paths and len(other) == 1:
        return {normalised(other[0])}
    if other or not paths:
        raise NotUnderstood(text)
    return paths | {normalised(span) for span in spans if LOOKS_LIKE_PATH.search(span)}


def touch_set_lines(markdown: str) -> list[str] | None:
    lines: list[str] = []
    level = 0
    found = False
    for line in markdown.splitlines():
        heading = HEADING.match(line)
        if heading and TOUCH_SET.match(heading.group("text")):
            level, found = len(heading.group("level")), True
            continue
        if heading and level and len(heading.group("level")) <= level:
            level = 0
        if level and line.strip() and not RULE.match(line):
            lines.append(line)
    return lines if found else None


def touch_set_paths(markdown: str) -> set[str]:
    lines = touch_set_lines(markdown)
    if not lines:
        raise NotUnderstood("no Touch Set section with entries")
    paths: set[str] = set()
    for line in lines:
        heading = HEADING.match(line)
        if heading and not LOOKS_LIKE_PATH.search(heading.group("text")):
            continue
        item = ITEM.match(line)
        if item is None:
            raise NotUnderstood(line.strip())
        try:
            paths |= named_paths(item.group("body"))
        except NotUnderstood as error:
            raise NotUnderstood(line.strip()) from error
    if not paths:
        raise NotUnderstood("no Touch Set section with entries")
    return paths


def _glob_pattern(glob: str) -> str:
    wide = {"**/": "(?:.*/)?", "?": "."}
    # why: a class, a brace list or a star is read as "anything", so a doubtful pattern holds too much, never too little
    return "".join(
        wide.get(piece) or (".*" if piece[0] in GLOB_CHARACTERS else re.escape(piece))
        for piece in GLOB_PIECE.findall(glob)
    )


def holds(planned: str, path: str) -> bool:
    entry, changed = planned.rstrip("/"), normalised(path)
    if not entry:
        return True
    if changed == entry or changed.startswith(f"{entry}/"):
        return True
    if not GLOB_CHARACTERS & set(entry):
        return False
    return re.match(rf"{_glob_pattern(entry)}(?:/|\Z)", changed, re.DOTALL) is not None
