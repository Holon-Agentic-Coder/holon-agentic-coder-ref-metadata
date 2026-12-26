from __future__ import annotations

import os
import re
import subprocess

MAIN_WORKTREE = re.compile(r"(?:^|/)apps/(?:holon-agentic-coder|holon-coherence)/main(?:/|$)")
TARGET_SUBDIR = re.compile(r"(?:^|/)apps/(?:holon-agentic-coder|holon-coherence)(?:/|$)")
HARNESS_COMMIT_BYPASS_ENV = "HOLON_HARNESS_COMMIT"
FLOW_BRANCH = re.compile(r"^(?:[IPE]-|flow-)")
FORCE_PUSH_CLUSTER = re.compile(r"^-[A-Za-z]*f[A-Za-z]*$")
CALIBRATED_LEASE = re.compile(
    r"^--force-with-lease=(?:refs/heads/)?(?:[^/:=\s]+/)*(?:[IPE]-[^/:=\s]+)(?:/[^/:=\s]+)*/calibrated:[0-9a-fA-F]{7,64}$"
)
OPTIONS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"}
MUTATING_SUBCOMMANDS = {
    "add",
    "am",
    "checkout",
    "cherry-pick",
    "clean",
    "commit",
    "merge",
    "mv",
    "pull",
    "rebase",
    "reset",
    "restore",
    "revert",
    "rm",
    "switch",
}
FAST_FORWARD_SUBCOMMANDS = {"merge", "pull"}
STAGE_EVERYTHING = {"-A", "--all", ".", "./"}
UNLINKED_CLONE = re.compile(r"^(?:--no-hardlinks|--shared|--no-local|-[lnqsv]*s[lnqsv]*)$")
REMOTE_CLONE_SOURCE = re.compile(r"^(?:[A-Za-z][A-Za-z0-9+.-]*://|[^/]+:)")
CLONE_OPTIONS_WITH_VALUE = {
    "-b",
    "--branch",
    "-c",
    "--config",
    "-o",
    "--origin",
    "-j",
    "--jobs",
    "-u",
    "--upload-pack",
    "--depth",
    "--filter",
    "--reference",
    "--reference-if-able",
    "--revision",
    "--separate-git-dir",
    "--server-option",
    "--shallow-exclude",
    "--shallow-since",
    "--template",
}
LINKED_CLONE_REFUSAL = (
    "a plain local clone hard-links the shared repository's objects, and containers then fail with "
    "'unable to open loose object ...: Permission denied': add --shared or --no-hardlinks"
)


def is_flow_worktree(directory: str) -> bool:
    if any(part.startswith("flow-") for part in directory.split("/")):
        return True
    if not os.path.isdir(directory):
        return False
    result = subprocess.run(
        ["git", "-C", directory, "symbolic-ref", "--short", "-q", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    return bool(FLOW_BRANCH.match(result.stdout.strip()))


def is_harness_repo(directory: str) -> bool:
    if TARGET_SUBDIR.search(directory + "/"):
        return False
    current = os.path.abspath(directory)
    if not os.path.isdir(current):
        return False
    for _ in range(10):
        if os.path.isfile(os.path.join(current, ".agents", "scripts", "harness_commit.py")):
            return True
        if os.path.exists(os.path.join(current, ".git")):
            return False
        parent = os.path.dirname(current)
        if parent == current:
            return False
        current = parent
    return False


def resolve_directory(base: str, target: str) -> str:
    return os.path.normpath(os.path.join(base, os.path.expanduser(target)))


def check_git_tokens(tokens: list[str], cwd: str) -> str | None:
    directory, index = _skip_git_options(tokens, cwd)
    if index >= len(tokens):
        return None
    subcommand = tokens[index]
    arguments = tokens[index + 1 :]
    refusal = _history_refusal(subcommand, arguments) or _linked_clone_refusal(directory, subcommand, arguments)
    if refusal:
        return refusal
    if _rebases(subcommand, arguments) and is_flow_worktree(directory):
        return "rebasing a flow branch is forbidden: merge origin/main into it instead"
    main_refusal = _main_worktree_refusal(directory, subcommand, arguments)
    if main_refusal:
        return main_refusal
    if subcommand == "commit" and os.environ.get(HARNESS_COMMIT_BYPASS_ENV) != "1" and is_harness_repo(directory):
        return (
            "direct git commit on the harness branch is forbidden: "
            'commit via uv run python .agents/scripts/harness_commit.py "<message>" <paths...>'
        )
    return None


def _linked_clone_refusal(directory: str, subcommand: str, arguments: list[str]) -> str | None:
    if subcommand != "clone" or any(UNLINKED_CLONE.match(argument) for argument in arguments):
        return None
    index = 0
    while index < len(arguments) and arguments[index].startswith("-"):
        index += 2 if arguments[index] in CLONE_OPTIONS_WITH_VALUE else 1
    # why: git copies through its transport for every URL, file:// included, and links nothing
    if index >= len(arguments) or REMOTE_CLONE_SOURCE.match(arguments[index]):
        return None
    source = os.path.realpath(resolve_directory(directory, arguments[index]))
    return LINKED_CLONE_REFUSAL if TARGET_SUBDIR.search(source + "/") else None


def _skip_git_options(tokens: list[str], cwd: str) -> tuple[str, int]:
    directory = cwd
    index = 1
    while index < len(tokens) and tokens[index].startswith("-"):
        option = tokens[index]
        if option == "-C" and index + 1 < len(tokens):
            directory = resolve_directory(directory, tokens[index + 1])
        index += 2 if option in OPTIONS_WITH_VALUE else 1
    return directory, index


def _history_refusal(subcommand: str, arguments: list[str]) -> str | None:
    if subcommand == "stash":
        return "git stash is forbidden: the stash stack is shared by every worktree; use a patch file or a WIP commit"
    if "--no-verify" in arguments or (subcommand == "commit" and "-n" in arguments):
        return "--no-verify is forbidden: fix the hook failure or stop and report"
    if subcommand == "add" and any(argument in STAGE_EVERYTHING for argument in arguments):
        return "git add -A / --all / . is forbidden: stage explicit paths only"
    if subcommand == "push" and _forces_beyond_calibrated_lease(arguments):
        return "force-push is forbidden: never rewrite published history"
    return None


# why: a resumed Stage 5 refreshes its own generated /calibrated ref with an explicit lease, rewriting no history
def _forces_beyond_calibrated_lease(arguments: list[str]) -> bool:
    forcing = [argument for argument in arguments if _is_force_push_argument(argument)]
    if not forcing:
        return False
    if len(forcing) != 1 or not CALIBRATED_LEASE.match(forcing[0]):
        return True
    return any(_names_main(argument) for argument in arguments if not argument.startswith("-"))


def _names_main(argument: str) -> bool:
    return argument.rsplit(":", 1)[-1].removeprefix("refs/heads/") == "main"


def _is_force_push_argument(argument: str) -> bool:
    return bool(
        argument in ("--force", "--force-with-lease")
        or argument.startswith("--force-with-lease=")
        or argument.startswith("+")
        or FORCE_PUSH_CLUSTER.match(argument)
    )


def _rebases(subcommand: str, arguments: list[str]) -> bool:
    return subcommand == "rebase" or (
        subcommand == "pull" and any(argument == "-r" or argument.startswith("--rebase") for argument in arguments)
    )


def _main_worktree_refusal(directory: str, subcommand: str, arguments: list[str]) -> str | None:
    if not MAIN_WORKTREE.search(directory + "/") or subcommand not in MUTATING_SUBCOMMANDS:
        return None
    if subcommand in FAST_FORWARD_SUBCOMMANDS and "--ff-only" in arguments:
        return None
    return "a main worktree is never edited: only git merge --ff-only / git pull --ff-only may change it"
