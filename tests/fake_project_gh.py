from __future__ import annotations

import json
from collections.abc import Sequence
from typing import Any

import project_cards

FIELD_OPTIONS = {
    "Status": ["Backlog", "Ready", "In progress", "In review", "Blocked", "Done"],
    "Priority": ["P0", "P1", "P2", "P3"],
}
TEXT_FIELDS = ("Host", "Lease Until")


def _variables(args: Sequence[str]) -> dict[str, str]:
    pairs = [args[i + 1] for i, token in enumerate(args) if token in ("-f", "-F") and i + 1 < len(args)]
    return dict(pair.split("=", 1) for pair in pairs)


class FakeProjectGh:
    def __init__(self, issues: dict[tuple[str, int], dict[str, Any]] | None = None) -> None:
        self.issues = issues or {}
        self.open_lists: dict[str, list[dict[str, Any]]] = {}
        self.calls: list[list[str]] = []
        self.comments: list[tuple[int, str]] = []
        self.closed: list[int] = []
        self.reopened: list[int] = []
        self.created: list[dict[str, Any]] = []
        self.field_values: dict[str, dict[str, str]] = {}
        self.cleared: list[tuple[str, str]] = []
        self.fail_on: str | None = None

    def add_issue(self, repo: str, number: int, *, state: str = "OPEN", body: str = "", with_card: bool = True) -> str:
        item = f"ITEM_{repo}_{number}" if with_card else ""
        self.issues[(repo, number)] = {
            "id": f"NODE_{repo}_{number}",
            "state": state,
            "title": f"issue {number}",
            "body": body,
            "item": item,
        }
        return item

    def __call__(self, args: Sequence[str]) -> str:
        argv = list(args)
        self.calls.append(argv)
        if self.fail_on and self.fail_on in " ".join(argv):
            raise RuntimeError(f"forced failure: {' '.join(argv)}")
        if argv[:2] == ["issue", "list"]:
            return json.dumps(self.open_lists.get(argv[argv.index("--repo") + 1], []))
        if argv[:2] == ["issue", "create"]:
            return self._create(argv)
        if argv[:2] in (["issue", "close"], ["issue", "reopen"], ["issue", "comment"]):
            return self._issue_action(argv)
        if argv[:2] == ["api", "graphql"]:
            return json.dumps({"data": self._graphql(argv)})
        raise AssertionError(f"unexpected gh call: {argv}")

    def _create(self, argv: list[str]) -> str:
        repo = argv[argv.index("--repo") + 1]
        name = repo.rsplit("/", 1)[-1]
        number = 900 + len([k for k in self.issues if k[0] == name])
        labels = [argv[i + 1] for i, token in enumerate(argv) if token == "--label"]
        self.created.append(
            {
                "repo": repo,
                "number": number,
                "title": argv[argv.index("--title") + 1],
                "body": argv[argv.index("--body") + 1],
                "labels": labels,
            }
        )
        self.add_issue(name, number, with_card=False)
        return f"https://github.com/{repo}/issues/{number}\n"

    def _issue_action(self, argv: list[str]) -> str:
        number = int(argv[2])
        if argv[1] == "close":
            self.closed.append(number)
        elif argv[1] == "reopen":
            self.reopened.append(number)
        if "--comment" in argv or "--body" in argv:
            self.comments.append((number, argv[-1]))
        return ""

    def _graphql(self, argv: list[str]) -> dict[str, Any]:
        query = next(token for token in argv if token.startswith("query=")).removeprefix("query=")
        variables = _variables(argv)
        if "projectItems" in query:
            issue = self.issues.get((variables["name"], int(variables["number"])))
            if issue is None:
                return {"repository": {"issue": None}}
            nodes = [{"id": issue["item"], "project": {"id": project_cards.PROJECT_ID}}] if issue["item"] else []
            body = {key: issue[key] for key in ("id", "state", "title", "body")}
            return {"repository": {"issue": {**body, "projectItems": {"nodes": nodes}}}}
        if "fields(first" in query:
            return {"node": {"fields": {"nodes": self._fields()}}}
        if "addProjectV2ItemById" in query:
            for issue in self.issues.values():
                if issue["id"] == variables["content"]:
                    issue["item"] = f"ITEM_{issue['id']}"
                    return {"addProjectV2ItemById": {"item": {"id": issue["item"]}}}
        if "updateProjectV2ItemFieldValue" in query and "$text" in query:
            field = variables["field"].removeprefix("FIELD_")
            self.field_values.setdefault(variables["item"], {})[field] = variables["text"]
            return {"updateProjectV2ItemFieldValue": {}}
        if "updateProjectV2ItemFieldValue" in query:
            field = variables["field"].removeprefix("FIELD_")
            self.field_values.setdefault(variables["item"], {})[field] = variables["option"].removeprefix("OPTION_")
            return {"updateProjectV2ItemFieldValue": {}}
        if "clearProjectV2ItemFieldValue" in query:
            self.cleared.append((variables["item"], variables["field"].removeprefix("FIELD_")))
            return {"clearProjectV2ItemFieldValue": {}}
        raise AssertionError(f"unexpected graphql query: {query}")

    def _fields(self) -> list[dict[str, Any]]:
        selects = [
            {"id": f"FIELD_{name}", "name": name, "options": [{"id": f"OPTION_{o}", "name": o} for o in options]}
            for name, options in FIELD_OPTIONS.items()
        ]
        return [*selects, *({"id": f"FIELD_{name}", "name": name} for name in TEXT_FIELDS)]
