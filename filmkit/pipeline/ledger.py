"""Local human attestations. Evidence, revisions and dependencies are content bound, never inferred."""

import json
from datetime import datetime, timezone
from pathlib import Path

from filmkit.plan import digest, read
from filmkit.records import hashes, local, put

from .policy import resolve_mode
from .stages import graph

AXES = {"technical": "technical", "continuity": "qc", "creative": "director"}
ACCEPTED = {"APPROVED", "WAIVED"}
START = {"IN_PROGRESS", "READY_FOR_REVIEW", "BLOCKED"}
DECISIONS = ACCEPTED | {"NEEDS_REVISION"}
AUTHORITY = "reviews/authority.json"
LEDGER = "reviews/decisions"


def text(value):
    return isinstance(value, str) and bool(value.strip()) and value == value.strip()


def setup(root, **team):
    mode = resolve_mode(root, read(root))
    if mode == "quick":
        raise ValueError("Quick projects do not issue production approvals")
    if (root / LEDGER).exists():
        raise ValueError("An existing decision history must be restored, not reinitialised")
    if mode == "creator":
        if set(team) != {"creator"} or not text(team["creator"]):
            raise ValueError("Name the solo reviewer with --creator")
        return put(root, AUTHORITY, dict(version=1, mode=mode, team=team))
    if set(team) != {"director", "technical", "qc", "producer"} or not all(map(text, team.values())):
        raise ValueError("Name the director, technical director, independent QC and producer")
    if (
        len({team[key].casefold() for key in AXES.values()}) != 3
        or team["qc"].casefold() == team["producer"].casefold()
    ):
        raise ValueError("Assign three distinct reviewers. QC must also be independent of the producer")
    return put(root, AUTHORITY, dict(version=1, team=team))


def _axes(mode):
    return {"creative": "creator"} if mode == "creator" else AXES


def _approved(rows, mode):
    return all(rows.get(axis, {}).get("status") in ACCEPTED for axis in _axes(mode))


def _history(root, cut, mode):
    authority = json.loads(local(root, AUTHORITY).read_text(encoding="utf-8"))
    if authority.get("mode", "studio") != mode or ("creator" in authority["team"]) != (mode == "creator"):
        raise ValueError("Authority and review mode differ. Start a new project for this review mode")
    prior = digest(authority)
    entries = {}
    # The first submission forks a named cut from completed primary decisions.
    # All cuts retain a single consecutive chain and the same assigned reviewers.
    forked = cut is None
    files = sorted((root / LEDGER).glob("*.json"))
    for n, path in enumerate(files, 1):
        name = f"{LEDGER}/{n:08d}.json"
        if path.name != Path(name).name:
            raise ValueError("Nonconsecutive decision history")
        row = json.loads(local(root, name).read_text(encoding="utf-8"))
        identity = row.pop("id")
        if row["previous"] != prior or digest(row) != identity:
            raise ValueError(f"Damaged decision history at {n}")
        prior = identity
        branch = row.get("cut")
        if not forked and branch == cut:
            entries = {k: rows for k, rows in entries.items() if _approved(rows, mode)}
            forked = True
        if branch != (cut if forked else None):
            continue
        scope = row["scope"]
        if row["axis"] == "submission":
            for old in row.get("retired", []):
                entries.pop(old, None)
            entries[scope] = {}
        entries[scope][row["axis"]] = dict(row, id=identity)
    if not forked:
        entries = {k: rows for k, rows in entries.items() if _approved(rows, mode)}
    return authority["team"], entries, prior, len(files)


def _valid(root, row):
    try:
        return hashes(root, row["evidence"].keys()) == row["evidence"]
    except (ValueError, OSError):
        return False


def inspect(root, spec, *, cut=None):
    mode = resolve_mode(root, spec)
    if mode == "quick":
        raise ValueError("Quick projects use filmkit status and do not issue production approvals")
    stages = graph(root, spec)
    if not (root / AUTHORITY).exists() and not (root / LEDGER).exists():
        team, entries, head, count = {}, {}, None, 0
    else:
        team, entries, head, count = _history(root, cut, mode)
    invalid = []
    for scope, task in stages.items():
        parents = [stages[s]["accepted"] for s in task["dependencies"]]
        blocked = task.get("requirements", [])
        basis = [scope, task["inputs"], parents]
        key = digest(basis + [blocked] if blocked else basis)
        rows = entries.get(scope, {})
        state = "NOT_STARTED"
        if rows:
            state = rows["submission"]["status"]
            if not all(row["key"] == key and _valid(root, row) for row in rows.values()):
                state = "INVALIDATED"
                invalid.append(scope)
            elif any(r["status"] == "NEEDS_REVISION" for r in rows.values()):
                state = "NEEDS_REVISION"
            elif _approved(rows, mode):
                state = rows["creative"]["status"]
        if state != "INVALIDATED" and (blocked or not all(parents)):
            state = "BLOCKED"
        axes = {axis: r["status"] for axis, r in rows.items() if axis in AXES}
        accepted = digest([key, sorted(r["id"] for r in rows.values())]) if state in ACCEPTED else None
        if state != "INVALIDATED" and "checks" in rows.get("submission", {}):
            task["checks"] = rows["submission"]["checks"]
        task.update(
            key=key,
            status=state,
            axes=axes,
            accepted=accepted,
            evidence=rows.get("submission", {}).get("evidence", {}),
            blocked_by=[p for p in task["dependencies"] if not stages[p]["accepted"]] + blocked,
        )
    removed = sorted(set(entries) - set(stages))
    status = {k: t["status"] for k, t in stages.items()}
    impact = (
        digest([head, cut, [(name, stages[name]["key"]) for name in invalid], removed])
        if invalid or removed
        else None
    )
    return dict(
        mode=mode,
        team=team,
        head=head,
        count=count,
        details=stages,
        stages=status,
        next=next((s for s, t in stages.items() if not t["accepted"] and not t["blocked_by"]), None),
        impact=impact,
        invalidated=invalid,
        removed=removed,
    )


def progress(info):
    """One small handoff for brief, status and plan. Expose actionable blockers without private evidence."""
    result = {k: info[k] for k in ("mode", "next", "stages", "impact", "count")}
    result["configured"] = bool(info["team"])
    result["human_review"] = [scope for scope, state in info["stages"].items() if state == "READY_FOR_REVIEW"]
    result["requirements"] = {
        name: task["requirements"]
        for name, task in info["details"].items()
        if task.get("requirements") and all(info["details"][p]["accepted"] for p in task["dependencies"])
    }
    return result


def _finding(data, task, spec):
    detail = data.get("review", {})
    if (
        not isinstance(detail, dict)
        or set(detail) != {"frame", "severity", "cause", "impact", "recommendation"}
        or not all(text(detail[k]) for k in ("cause", "impact", "recommendation"))
    ):
        raise ValueError("Review needs a frame, severity, cause, impact and recommendation")
    scope = task["shot"]
    if scope:
        shot = next(s for s in spec["shots"] if s["id"] == scope)
        limits = range(shot["in"], shot["out"])
    else:
        limits = range(sum(s["out"] - s["in"] for s in spec["shots"]))
    if type(detail["frame"]) is not int or detail["frame"] not in limits:
        raise ValueError("Evidence frame outside review scope")
    severity = detail["severity"]
    if severity not in ("OK", "LOW", "MEDIUM", "HIGH", "CRITICAL") or (
        severity in ("CRITICAL", "HIGH") and data["status"] in ACCEPTED
    ):
        raise ValueError("Unknown severity or unresolved critical/high finding")
    if data["status"] == "WAIVED" or "exception" in data:
        fields = {"rationale", "intent", "continuity", "risk"}
        override = data.get("exception", {})
        if (
            data["axis"] != "creative"
            or not isinstance(override, dict)
            or set(override) != fields
            or not all(map(text, override.values()))
        ):
            raise ValueError(
                "Only a director can waive a creative guideline with rationale, intent, continuity and risk"
            )


def record(root, spec, data, *, human=False, cut=None):
    """An agent may submit work. Approval is a separate, explicit human action."""
    if read(root, cut) != spec:
        raise ValueError("Review the current saved edit before recording its decision")
    info = inspect(root, spec, cut=cut)
    if not info["team"]:
        raise ValueError("Register the production authority first")
    required = {"scope", "axis", "status", "by", "reason", "evidence", "key"}
    if (
        not isinstance(data, dict)
        or required - data.keys()
        or data.keys() - required - {"review", "exception", "impact"}
    ):
        raise ValueError("Decision schema mismatch")
    if not text(data["by"]) or not text(data["reason"]):
        raise ValueError("Name the reviewer and reason")
    scope, axis, status = data["scope"], data["axis"], data["status"]
    task = info["details"].get(scope)
    if not task or data["key"] != task["key"] or task["blocked_by"]:
        raise ValueError("Unknown, stale or blocked scope")
    paths = data["evidence"]
    if (
        not isinstance(paths, list)
        or not paths
        or len(paths) != len(set(paths))
        or any(not text(p) or p.startswith((".cache/", "reviews/decisions/")) for p in paths)
    ):
        raise ValueError("Use durable project evidence, not a cache or a decision receipt")
    evidence = hashes(root, paths)
    reviewers = _axes(info["mode"])
    if axis == "submission":
        if status not in START or task["accepted"] or "exception" in data or "review" in data:
            raise ValueError("Submit work with a valid status. Approved work requires impact analysis")
        needs_impact = task["status"] == "INVALIDATED" or (scope == "editorial" and info["removed"])
        if needs_impact and info["impact"] != data.get("impact"):
            raise ValueError("Record the current impact digest before resubmitting")
        if task["status"] == "READY_FOR_REVIEW" and task["axes"]:
            raise ValueError("Collect the outstanding review decisions first")
        if "qc" in info["team"] and data["by"].casefold() == info["team"]["qc"].casefold():
            raise ValueError("Keep QC independent from the author")
        if status == "READY_FOR_REVIEW":
            from .requirements import validate_evidence

            checked = validate_evidence(root, spec, task, evidence, info["details"])
            if scope == "preview":
                data = dict(data, checks=checked)
            elif scope == "delivery" and info["mode"] == "creator" and spec.get("mix"):
                from .creator import programme_check

                data = dict(data, checks=programme_check(root, spec, evidence, info["details"]["preview"]))
    else:
        if not human or axis not in reviewers or data["by"] != info["team"][reviewers[axis]]:
            raise ValueError("Requires an explicit decision by the assigned human reviewer")
        if status not in DECISIONS or task["status"] != "READY_FOR_REVIEW" or axis in task["axes"]:
            raise ValueError("Wait for a fresh submission or an outstanding review axis")
        if not task["evidence"].items() <= evidence.items():
            raise ValueError("Review the submitted evidence")
        if info["mode"] == "creator" and (status == "WAIVED" or "exception" in data):
            raise ValueError(
                "Creator requires a decision on the supplied work. Use Studio for formal waivers"
            )
        _finding(data, task, spec)
        # Submitted job descriptors do not hash the returned pixels. Verify them at handoff too.
        if status in ACCEPTED and (
            task["stage"] == "render" or task["stage"] == "delivery" and info["mode"] == "creator"
        ):
            from .requirements import validate_evidence

            validate_evidence(root, spec, task, task["evidence"], info["details"])
    row = dict(
        data, evidence=evidence, previous=info["head"], version=1, at=datetime.now(timezone.utc).isoformat()
    )
    if cut is not None:
        row["cut"] = cut
    if scope == "editorial" and axis == "submission" and status == "READY_FOR_REVIEW" and info["removed"]:
        row["retired"] = info["removed"]
    row["id"] = digest(row)
    return put(root, f"{LEDGER}/{info['count'] + 1:08d}.json", row)
