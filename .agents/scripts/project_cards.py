from __future__ import annotations

import json
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

import harness_shell

PROJECT_ID = "PVT_kwDOD5xIM84Bvutc"
DEFAULT_OWNER = "Holon-Agentic-Coder"
DONE_STATUS = "Done"
READY_STATUS = "Ready"
HOST_FIELD = "Host"
LEASE_FIELD = "Lease Until"
STATUS_FIELD = "Status"
PRIORITY_FIELD = "Priority"
ISSUE_REF_RE = re.compile(r"^(?:(?P<owner>[\w.-]+)/)?(?P<repo>[\w.-]+)#(?P<number>\d+)$")
UNTICKED_RE = re.compile(r"^\s*(?:[-*]|\d+[.)])\s+\[\s\]\s+\S")
TICKED_RE = re.compile(r"^\s*(?:[-*]|\d+[.)])\s+\[[xX]\]\s+\S")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")

GhRunner = Callable[[Sequence[str]], str]

FIELDS_QUERY = (
    "query($id: ID!) { node(id: $id) { ... on ProjectV2 { fields(first: 50) { nodes { "
    "... on ProjectV2Field { id name } "
    "... on ProjectV2SingleSelectField { id name options { id name } } } } } } }"
)
ISSUE_QUERY = (
    "query($owner: String!, $name: String!, $number: Int!) { repository(owner: $owner, name: $name) { "
    "issue(number: $number) { id state title body projectItems(first: 20) { nodes { id project { id } } } } } }"
)
SET_SELECT_MUTATION = (
    "mutation($project: ID!, $item: ID!, $field: ID!, $option: String!) { updateProjectV2ItemFieldValue("
    "input: {projectId: $project, itemId: $item, fieldId: $field, value: {singleSelectOptionId: $option}}) "
    "{ projectV2Item { id } } }"
)
SET_TEXT_MUTATION = (
    "mutation($project: ID!, $item: ID!, $field: ID!, $text: String!) { updateProjectV2ItemFieldValue("
    "input: {projectId: $project, itemId: $item, fieldId: $field, value: {text: $text}}) "
    "{ projectV2Item { id } } }"
)
CLEAR_MUTATION = (
    "mutation($project: ID!, $item: ID!, $field: ID!) { clearProjectV2ItemFieldValue("
    "input: {projectId: $project, itemId: $item, fieldId: $field}) { projectV2Item { id } } }"
)
ADD_ITEM_MUTATION = (
    "mutation($project: ID!, $content: ID!) { addProjectV2ItemById(input: {projectId: $project, contentId: $content}) "
    "{ item { id } } }"
)


@dataclass(frozen=True)
class IssueRef:
    repo: str
    number: int
    owner: str = DEFAULT_OWNER

    @property
    def full_repo(self) -> str:
        return f"{self.owner}/{self.repo}"

    def __str__(self) -> str:
        return f"{self.repo}#{self.number}"


@dataclass(frozen=True)
class IssueSnapshot:
    ref: IssueRef
    node_id: str
    state: str
    title: str
    body: str
    items: dict[str, str]


def run_gh(args: Sequence[str]) -> str:
    return harness_shell.gh(*args)


def parse_issue_ref(text: str, default_owner: str = DEFAULT_OWNER) -> IssueRef:
    match = ISSUE_REF_RE.match(text.strip())
    if match is None:
        raise ValueError(f"invalid issue reference {text!r}; expected repo#N")
    return IssueRef(match.group("repo"), int(match.group("number")), match.group("owner") or default_owner)


def graphql(gh: GhRunner, query: str, **variables: str | int) -> dict[str, Any]:
    args = ["api", "graphql", "-f", f"query={query}"]
    for name, value in variables.items():
        args.extend(["-F" if isinstance(value, int) else "-f", f"{name}={value}"])
    payload = json.loads(gh(args))
    if not isinstance(payload, dict) or payload.get("errors"):
        raise RuntimeError(f"gh graphql error: {payload.get('errors') if isinstance(payload, dict) else payload}")
    data = payload.get("data")
    return data if isinstance(data, dict) else {}


def issue_snapshot(gh: GhRunner, ref: IssueRef) -> IssueSnapshot | None:
    data = graphql(gh, ISSUE_QUERY, owner=ref.owner, name=ref.repo, number=ref.number)
    issue = ((data.get("repository") or {}).get("issue")) or None
    if issue is None:
        return None
    nodes = (issue.get("projectItems") or {}).get("nodes") or []
    items = {str(n["project"]["id"]): str(n["id"]) for n in nodes if n.get("project") and n.get("id")}
    return IssueSnapshot(
        ref=ref,
        node_id=str(issue.get("id") or ""),
        state=str(issue.get("state") or ""),
        title=str(issue.get("title") or ""),
        body=str(issue.get("body") or ""),
        items=items,
    )


def acceptance_checkbox_counts(body: str) -> tuple[int, int]:
    unticked = ticked = 0
    section_level: int | None = None
    for line in body.splitlines():
        heading = HEADING_RE.match(line)
        if heading is not None:
            level = len(heading.group(1))
            if section_level is not None and level <= section_level:
                section_level = None
            if section_level is None and level == 2 and heading.group(2).lower().startswith("acceptance"):
                section_level = level
            continue
        if section_level is None:
            continue
        if UNTICKED_RE.match(line):
            unticked += 1
        elif TICKED_RE.match(line):
            ticked += 1
    return unticked, ticked


def close_issue(gh: GhRunner, ref: IssueRef, comment: str) -> None:
    gh(["issue", "close", str(ref.number), "--repo", ref.full_repo, "--comment", comment])


def comment_on_issue(gh: GhRunner, ref: IssueRef, comment: str) -> None:
    gh(["issue", "comment", str(ref.number), "--repo", ref.full_repo, "--body", comment])


def project_fields(gh: GhRunner, project_id: str = PROJECT_ID) -> dict[str, dict[str, Any]]:
    data = graphql(gh, FIELDS_QUERY, id=project_id)
    nodes = ((data.get("node") or {}).get("fields") or {}).get("nodes") or []
    return {str(n["name"]): n for n in nodes if n.get("name") and n.get("id")}


def set_select_field(gh: GhRunner, item_id: str, field: str, option: str, project_id: str = PROJECT_ID) -> None:
    fields = project_fields(gh, project_id)
    definition = fields.get(field)
    if definition is None:
        raise RuntimeError(f"Project field {field!r} not found")
    option_ids = {str(o["name"]): str(o["id"]) for o in definition.get("options") or []}
    if option not in option_ids:
        raise RuntimeError(f"Project field {field!r} has no option {option!r}")
    graphql(
        gh,
        SET_SELECT_MUTATION,
        project=project_id,
        item=item_id,
        field=str(definition["id"]),
        option=option_ids[option],
    )


def set_text_field(gh: GhRunner, item_id: str, field: str, text: str, project_id: str = PROJECT_ID) -> None:
    definition = project_fields(gh, project_id).get(field)
    if definition is None:
        raise RuntimeError(f"Project field {field!r} not found")
    graphql(gh, SET_TEXT_MUTATION, project=project_id, item=item_id, field=str(definition["id"]), text=text)


def clear_fields(gh: GhRunner, item_id: str, names: Sequence[str], project_id: str = PROJECT_ID) -> None:
    fields = project_fields(gh, project_id)
    for name in names:
        if name in fields:
            graphql(gh, CLEAR_MUTATION, project=project_id, item=item_id, field=str(fields[name]["id"]))


def add_issue_to_project(gh: GhRunner, node_id: str, project_id: str = PROJECT_ID) -> str:
    data = graphql(gh, ADD_ITEM_MUTATION, project=project_id, content=node_id)
    return str(((data.get("addProjectV2ItemById") or {}).get("item") or {}).get("id") or "")


def create_ready_card(
    gh: GhRunner, repo: str, title: str, body: str, labels: Sequence[str], priority: str, project_id: str = PROJECT_ID
) -> tuple[IssueRef, str]:
    args = ["issue", "create", "--repo", repo, "--title", title, "--body", body]
    for label in labels:
        args.extend(["--label", label])
    url = gh(args).strip().splitlines()[-1]
    match = re.search(r"/issues/(\d+)$", url)
    if match is None:
        raise RuntimeError(f"gh issue create returned no issue url: {url!r}")
    owner, _, name = repo.rpartition("/")
    ref = IssueRef(name, int(match.group(1)), owner or DEFAULT_OWNER)
    snapshot = issue_snapshot(gh, ref)
    if snapshot is None:
        raise RuntimeError(f"created issue {ref} is not readable")
    item_id = snapshot.items.get(project_id) or add_issue_to_project(gh, snapshot.node_id, project_id)
    set_select_field(gh, item_id, STATUS_FIELD, READY_STATUS, project_id)
    set_select_field(gh, item_id, PRIORITY_FIELD, priority, project_id)
    return ref, url


def release_card(gh: GhRunner, snapshot: IssueSnapshot, project_id: str = PROJECT_ID) -> bool:
    item_id = snapshot.items.get(project_id)
    if not item_id:
        return False
    set_select_field(gh, item_id, STATUS_FIELD, READY_STATUS, project_id)
    clear_fields(gh, item_id, (HOST_FIELD, LEASE_FIELD), project_id)
    return True


def move_card_done(gh: GhRunner, snapshot: IssueSnapshot, project_id: str = PROJECT_ID) -> bool:
    item_id = snapshot.items.get(project_id)
    if not item_id:
        return False
    set_select_field(gh, item_id, STATUS_FIELD, DONE_STATUS, project_id)
    clear_fields(gh, item_id, (HOST_FIELD, LEASE_FIELD), project_id)
    return True
