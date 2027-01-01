"""In-memory session logic with no Qt dependency, so it can be unit tested."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from triage_data import (
    CASE_STATUSES, PRIORITIES, bulk_records, find_case, findings_for_case, initial_state,
    sample_evidence, visible_cases,
)

STAGES = ["Selected", "Registered", "Processing", "Complete"]


def fmt_bytes(size: int) -> str:
    if size < 1024:
        return f"{size} B"
    if size < 1024 * 1024:
        return f"{size / 1024:.1f} KB"
    return f"{size / (1024 * 1024):.1f} MB"


def relative_time(stamp: str, now: datetime | None = None) -> str:
    try:
        then = datetime.strptime(stamp[:16], "%Y-%m-%d %H:%M")
    except ValueError:
        return ""
    seconds = int(((now or datetime.now()) - then).total_seconds())
    if seconds < 0:
        return "in the future"
    if seconds < 60:
        return "just now"
    for limit, size, unit in ((3600, 60, "minute"), (86400, 3600, "hour"), (604800, 86400, "day"), (2629800, 604800, "week"), (31557600, 2629800, "month")):
        if seconds < limit:
            value = seconds // size
            return f"{value} {unit}{'s' if value != 1 else ''} ago"
    value = seconds // 31557600
    return f"{value} year{'s' if value != 1 else ''} ago"


def validate_case(values: dict[str, str]) -> dict[str, str]:
    """Return {field: message} for every invalid field of the create-case form."""
    errors = {}
    if len(values.get("title", "").strip()) < 4:
        errors["title"] = "Enter a case title of at least 4 characters."
    host = values.get("host", "").strip()
    if not host:
        errors["host"] = "Enter the host or device name."
    elif any(ch.isspace() for ch in host):
        errors["host"] = "Host names cannot contain spaces."
    if values.get("priority") not in PRIORITIES:
        errors["priority"] = "Choose a priority."
    if not values.get("investigator"):
        errors["investigator"] = "Choose an owner."
    return errors


def new_state() -> dict[str, Any]:
    state = initial_state()
    state["evidence"] = sample_evidence()
    state["notes"] = {}
    state["notifications"] = [{
        "time": "2026-12-04 10:20", "kind": "Activity", "case_id": "CT-2026-014",
        "message": "Sample case CT-2026-014 is under review.", "read": False,
    }]
    state["staged"] = {}  # username -> list of selected-but-unregistered files
    state["updated"] = datetime.now()
    return state


class TriageStore:
    """A signed-in user's view of the shared session state."""

    def __init__(self, role: str, actor: str, state: dict[str, Any] | None = None):
        self.role = role if role in ("Admin", "Investigator", "Viewer") else "Viewer"
        self.actor = actor
        self.state = state if state is not None else new_state()

    # ---- permissions
    @property
    def read_only(self) -> bool:
        return self.role == "Viewer"

    def can_edit_case(self, case: dict[str, Any] | None) -> bool:
        if case is None or self.read_only:
            return False
        return self.role == "Admin" or case["investigator"] == self.actor

    # ---- queries
    def cases(self) -> list[dict[str, Any]]:
        if self.role == "Admin":
            return list(self.state["cases"])
        return visible_cases(self.state["cases"], self.role)

    def case(self, case_id: str) -> dict[str, Any] | None:
        return find_case(self.cases(), case_id)

    def _case_ids(self) -> set[str]:
        return {case["case_id"] for case in self.cases()}

    def findings(self, case_id: str | None = None) -> list[dict[str, str]]:
        ids = self._case_ids()
        rows = [item for item in self.state["findings"] if item["case_id"] in ids]
        return findings_for_case(rows, case_id) if case_id else rows

    def finding(self, finding_id: str) -> dict[str, str] | None:
        return next((f for f in self.findings() if f["finding_id"] == finding_id), None)

    def evidence(self, case_id: str | None = None) -> list[dict[str, Any]]:
        ids = self._case_ids()
        return [e for e in self.state["evidence"] if e["case_id"] in ids and (case_id is None or e["case_id"] == case_id)]

    def evidence_item(self, evidence_id: str) -> dict[str, Any] | None:
        return next((e for e in self.evidence() if e["evidence_id"] == evidence_id), None)

    def activity(self, case_id: str) -> list[dict[str, str]]:
        return [a for a in self.state["audit"] if a["target"] == case_id]

    def notifications(self) -> list[dict[str, Any]]:
        ids = self._case_ids()
        return [n for n in self.state["notifications"] if n["case_id"] in ids or (not n["case_id"] and self.role == "Admin")]

    def unread_count(self) -> int:
        return sum(not n["read"] for n in self.notifications())

    def mark_all_read(self) -> None:
        for note in self.notifications():
            note["read"] = True

    def owners(self) -> list[str]:
        return [u["name"] for u in self.state["users"] if u["role"] in ("Investigator", "Admin")]

    # ---- changes
    def log(self, action: str, target: str) -> None:
        self.state["updated"] = datetime.now()
        self.state["audit"].insert(0, {
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "actor": self.actor, "action": action, "target": target,
        })

    def notify(self, kind: str, message: str, case_id: str = "") -> None:
        self.state["notifications"].insert(0, {
            "time": datetime.now().strftime("%Y-%m-%d %H:%M"), "kind": kind, "case_id": case_id, "message": message, "read": False,
        })

    def create_case(self, values: dict[str, str]) -> str:
        if self.read_only:
            raise PermissionError("Viewer accounts cannot create cases.")
        errors = validate_case(values)
        if errors:
            raise ValueError("; ".join(errors.values()))
        owner = self.actor if self.role == "Investigator" else values["investigator"]
        numbers = [int(c["case_id"].rsplit("-", 1)[1]) for c in self.state["cases"]]
        case_id = f"CT-{datetime.now().year}-{max(numbers, default=0) + 1:03d}"
        self.state["cases"].insert(0, {
            "case_id": case_id, "title": values["title"].strip(), "status": "Open", "priority": values["priority"],
            "investigator": owner, "created": datetime.now().strftime("%Y-%m-%d %H:%M"), "host": values["host"].strip(),
            "evidence_count": 0, "summary": values.get("summary", "").strip() or "Created in this app session only.",
        })
        self.log("Created demo case", case_id)
        self.notify("Activity", f"Case {case_id} created.", case_id)
        return case_id

    def _editable(self, case_id: str) -> dict[str, Any]:
        case = self.case(case_id)
        if not self.can_edit_case(case):
            raise PermissionError("You cannot change this case.")
        return case

    def set_status(self, case_id: str, status: str) -> None:
        case = self._editable(case_id)
        if status not in CASE_STATUSES:
            raise ValueError(status)
        if "Archived" in (status, case["status"]) and self.role != "Admin":
            raise PermissionError("Only Admin can archive or restore a case.")
        if status != case["status"]:
            case["status"] = status
            self.log(f"Changed status to {status}", case_id)
            self.notify("Activity", f"{case_id} is now {status}.", case_id)

    def reassign(self, case_id: str, owner: str) -> None:
        if self.role != "Admin":
            raise PermissionError("Only Admin can reassign a case.")
        case = self._editable(case_id)
        if owner not in self.owners():
            raise ValueError(owner)
        if owner != case["investigator"]:
            case["investigator"] = owner
            self.log(f"Reassigned case to {owner}", case_id)
            self.notify("Activity", f"{case_id} was assigned to {owner}.", case_id)

    def add_note(self, case_id: str, text: str) -> None:
        self._editable(case_id)
        if not text.strip():
            raise ValueError("Note is empty.")
        self.state["notes"].setdefault(case_id, []).insert(0, {
            "time": datetime.now().strftime("%Y-%m-%d %H:%M"), "author": self.actor, "text": text.strip(),
        })
        self.log("Added case note", case_id)

    # ---- evidence intake (metadata only)
    def staged(self) -> list[dict[str, Any]]:
        return self.state["staged"].setdefault(self.actor, [])

    def stage(self, path: str, filename: str, size: int) -> bool:
        """Queue one file. Returns False if that exact path is already queued."""
        if any(item["path"] == path for item in self.staged()):
            return False
        suffix = filename.rsplit(".", 1)[1].upper() if "." in filename else "Unknown"
        self.staged().append({"path": path, "filename": filename, "file_type": suffix, "size_bytes": max(0, size)})
        return True

    def unstage(self, path: str) -> None:
        self.staged()[:] = [item for item in self.staged() if item["path"] != path]

    def duplicate_reasons(self, case_id: str) -> dict[str, str]:
        """{path: reason} for queued files that would be skipped at registration."""
        registered = {e["filename"].casefold() for e in self.state["evidence"] if e["case_id"] == case_id}
        seen: set[str] = set()
        reasons = {}
        for item in self.staged():
            name = item["filename"].casefold()
            if name in registered:
                reasons[item["path"]] = f"Already registered on {case_id}"
            elif name in seen:
                reasons[item["path"]] = "Same file name appears earlier in this selection"
            seen.add(name)
        return reasons

    def register(self, case_id: str) -> list[str]:
        self._editable(case_id)
        duplicates = self.duplicate_reasons(case_id)
        added = []
        numbers = [int(e["evidence_id"].rsplit("-", 1)[1]) for e in self.state["evidence"] if e["case_id"] == case_id]
        number = max(numbers, default=0)
        for item in self.staged():
            if item["path"] in duplicates:
                continue
            number += 1
            evidence_id = f"EV-{case_id[-3:]}-{number:02d}"
            self.state["evidence"].append({
                "evidence_id": evidence_id, "case_id": case_id, "filename": item["filename"],
                "file_type": item["file_type"], "size_bytes": item["size_bytes"],
                "registered": datetime.now().strftime("%Y-%m-%d %H:%M"), "registered_by": self.actor,
                "stage": "Registered", "integrity": "Not calculated (demo)", "parsing": "Not run (demo)", "sample": False,
            })
            added.append(evidence_id)
        self.staged().clear()
        if added:
            self.case(case_id)["evidence_count"] += len(added)
            self.log("Registered evidence metadata", case_id)
        return added

    def set_stage(self, evidence_ids: list[str], stage: str) -> None:
        rows = [e for e in self.state["evidence"] if e["evidence_id"] in evidence_ids and e["case_id"] in self._case_ids()]
        # evidence ids repeat across cases only if case numbers collide, which max()+1 prevents
        for row in rows:
            row["stage"] = stage
        if rows and stage == "Complete":
            self.state["updated"] = datetime.now()
            self.notify("Processing", f"Simulated processing finished for {len(rows)} file(s).", rows[0]["case_id"])

    # ---- demo data
    def load_bulk(self) -> None:
        if self.role != "Admin":
            raise PermissionError("Admin only.")
        if any(c["case_id"] == "CT-2026-100" for c in self.state["cases"]):
            return
        cases, findings = bulk_records()
        self.state["cases"].extend(cases)
        self.state["findings"].extend(findings)
        self.log("Loaded larger sample dataset", "Demo workspace")

    def reset(self) -> None:
        if self.role != "Admin":
            raise PermissionError("Admin only.")
        fresh = new_state()
        self.state.clear()  # keep the same dict: the window shell shares it between sign-ins
        self.state.update(fresh)
        self.log("Reset demo state", "In-memory workspace")
