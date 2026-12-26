from __future__ import annotations

import re
import unicodedata
from collections.abc import Container

VAGUE = re.compile(
    r"\.\.\.|\u2026|\betc\b|(?<![\w/.-])(?:n/a|(?:none|tbd|todo|unknown)/[\w/]*)(?![\w/.-])", re.IGNORECASE
)
# why: "tests" joined to a path by a comma or "and" stands for further files that nobody named
FURTHER_FILES = re.compile(
    r"(?<![\w/.-])(?:files?|tests?)\s*(?:[,;&+]|\band\b)|\band\s+(?:new\s+)?(?:files?|tests?)\s*(?:[),;]|$)",
    re.IGNORECASE,
)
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
NOTE = re.compile(r"\(([^()]*)\)")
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


def _without_known_notes(text: str) -> str:
    return NOTE.sub(lambda note: " " if all(map(KNOWN_WORDS.fullmatch, note[1].split())) else note[0], text)


def _is_label(words: list[str], position: int) -> bool:
    before, after = words[:position], words[position + 1 :]
    if words[position].lower() == "and":
        return bool(before and after) and bool(LOOKS_LIKE_PATH.search(before[-1]) and LOOKS_LIKE_PATH.search(after[0]))
    # why: a word such as "tests" after a path names further files, before a path it only describes that path
    return KNOWN_WORDS.fullmatch(words[position]) is not None and not any(map(LOOKS_LIKE_PATH.search, before))


def _unnamed_words(pieces: list[str]) -> list[str]:
    words = [word for piece in pieces if (word := piece.strip("*:-"))]
    return [
        word
        for position, word in enumerate(words)
        if not LOOKS_LIKE_PATH.search(word) and not _is_label(words, position)
    ]


def named_paths(text: str, root_names: Container[str] | None = None) -> set[str]:
    written = SYMBOLS.sub("", text.replace("\\_", "_")).strip()
    if VAGUE.search(written) or FURTHER_FILES.search(written) or written.count("`") % 2:
        raise NotUnderstood(text)
    described = _without_known_notes(written)
    pieces = _pieces(described.replace("`", " "))
    paths = set().union(*map(_paths_of_piece, pieces))
    unnamed = _unnamed_words(pieces)
    if not paths and len(unnamed) == 1 and (root_names is None or normalised(unnamed[0]) in root_names):
        return {normalised(unnamed[0])}
    if unnamed or not paths:
        raise NotUnderstood(text)
    spans = re.findall(r"`([^`]+)`", described)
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


def touch_set_paths(markdown: str, root_names: Container[str] = frozenset()) -> set[str]:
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
            paths |= named_paths(item.group("body"), root_names)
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
