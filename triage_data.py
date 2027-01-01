"""Synthetic sample records for the native CyberSentinels UI prototype."""
from __future__ import annotations

from copy import deepcopy
from typing import Any

DEMO_CASES: list[dict[str, Any]] = [
    {
        "case_id": "CT-2026-014", "title": "Unusual PowerShell Activity", "status": "Under review",
        "priority": "High", "investigator": "Devansh Kamath", "created": "2026-12-04 09:20",
        "host": "WS-FIN-014", "evidence_count": 2,
        "summary": "Fictional workstation triage scenario for demonstrating the case workflow.",
    },
    {
        "case_id": "CT-2026-013", "title": "After-hours Account Activity", "status": "Open",
        "priority": "Medium", "investigator": "Priya Nair", "created": "2026-12-03 14:05",
        "host": "WS-OPS-022", "evidence_count": 1,
        "summary": "Synthetic read-only example for role-scoped case review.",
    },
    {
        "case_id": "CT-2026-012", "title": "Removable Media Review", "status": "Closed",
        "priority": "Low", "investigator": "Arjun Rao", "created": "2026-11-29 11:40",
        "host": "WS-LAB-003", "evidence_count": 3,
        "summary": "Fictional closed case; no real device evidence is included.",
    },
]

DEMO_FINDINGS: list[dict[str, str]] = [
    {
        "finding_id": "DF-014-01", "case_id": "CT-2026-014", "timestamp": "2026-12-04 09:42",
        "severity": "High", "category": "Execution", "title": "Unusual script host activity (sample)",
        "source": "Synthetic event-log row", "description": "Illustrative row only; not derived from an artifact.",
    },
    {
        "finding_id": "DF-014-02", "case_id": "CT-2026-014", "timestamp": "2026-12-04 10:03",
        "severity": "Medium", "category": "Persistence", "title": "Unfamiliar startup entry (sample)",
        "source": "Synthetic registry row", "description": "No registry hive was parsed.",
    },
    {
        "finding_id": "DF-014-03", "case_id": "CT-2026-014", "timestamp": "2026-12-04 10:18",
        "severity": "Low", "category": "Account activity", "title": "Off-hours sign-in for review (sample)",
        "source": "Synthetic event-log row", "description": "Mock timeline item for prioritization UI.",
    },
    {
        "finding_id": "DF-013-01", "case_id": "CT-2026-013", "timestamp": "2026-12-03 20:14",
        "severity": "Medium", "category": "Account activity", "title": "Unusual sign-in time (sample)",
        "source": "Synthetic event-log row", "description": "Fictional example; not a real detection.",
    },
]

DEMO_USERS: list[dict[str, str]] = [
    {"name": "Morgan Lee", "email": "morgan.lee@example.test", "role": "Admin", "status": "Active"},
    {"name": "Devansh Kamath", "email": "devansh.k@example.test", "role": "Investigator", "status": "Active"},
    {"name": "Priya Nair", "email": "priya.nair@example.test", "role": "Viewer", "status": "Active"},
    {"name": "Arjun Rao", "email": "arjun.rao@example.test", "role": "Investigator", "status": "Active"},
]

DEMO_RULES: list[dict[str, str]] = [
    {"name": "Suspicious Script Host (mock)", "category": "Execution", "status": "Inactive demo card"},
    {"name": "Unsigned Startup Sample (mock)", "category": "Persistence", "status": "Inactive demo card"},
    {"name": "Encoded Command Pattern (mock)", "category": "Command line", "status": "Inactive demo card"},
]

DEMO_AUDIT: list[dict[str, str]] = [
    {"time": "2026-12-04 10:20:00", "actor": "Devansh Kamath", "action": "Opened demo case", "target": "CT-2026-014"},
    {"time": "2026-12-04 09:45:00", "actor": "Morgan Lee", "action": "Viewed case queue", "target": "Demo workspace"},
    {"time": "2026-12-03 20:20:00", "actor": "Priya Nair", "action": "Reviewed sample finding", "target": "CT-2026-013"},
]

ROLE_OWNER = {"Admin": None, "Investigator": "Devansh Kamath", "Viewer": "Priya Nair"}


def initial_state() -> dict[str, Any]:
    return {
        "cases": deepcopy(DEMO_CASES),
        "findings": deepcopy(DEMO_FINDINGS),
        "users": deepcopy(DEMO_USERS),
        "rules": deepcopy(DEMO_RULES),
        "audit": deepcopy(DEMO_AUDIT),
        "evidence": [],
        "preview_cases": set(),
    }


def visible_cases(cases: list[dict[str, Any]], role: str) -> list[dict[str, Any]]:
    owner = ROLE_OWNER.get(role)
    return list(cases) if owner is None else [case for case in cases if case.get("investigator") == owner]


def find_case(cases: list[dict[str, Any]], case_id: str) -> dict[str, Any] | None:
    return next((case for case in cases if case.get("case_id") == case_id), None)


def findings_for_case(findings: list[dict[str, str]], case_id: str) -> list[dict[str, str]]:
    return [finding for finding in findings if finding.get("case_id") == case_id]


# ---- Extra synthetic detail used by the detail panels ---------------------------------

CASE_STATUSES = ["Open", "Under review", "Closed", "Archived"]
PRIORITIES = ["High", "Medium", "Low"]

SEVERITY_RATIONALE = {
    "High": "Sample rule of thumb: possible code execution on a finance endpoint. Assigned by hand, not scored.",
    "Medium": "Sample rule of thumb: unusual behaviour that needs a second source. Assigned by hand, not scored.",
    "Low": "Sample rule of thumb: informational context for the timeline. Assigned by hand, not scored.",
}


def sample_evidence() -> list[dict[str, Any]]:
    """Placeholder evidence rows matching each demo case's evidence_count."""
    rows = []
    for case in DEMO_CASES:
        for number in range(1, case["evidence_count"] + 1):
            rows.append({
                "evidence_id": f"EV-{case['case_id'][-3:]}-{number:02d}", "case_id": case["case_id"],
                "filename": f"synthetic_artifact_{number}.evtx", "file_type": "EVTX", "size_bytes": 0,
                "registered": case["created"], "registered_by": case["investigator"], "stage": "Complete",
                "integrity": "Not calculated (demo)", "parsing": "Not run (demo)", "sample": True,
            })
    return rows


def bulk_records(count: int = 60) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """Larger synthetic dataset for trying search, sorting and pagination."""
    owners = ["Devansh Kamath", "Priya Nair", "Arjun Rao"]
    categories = ["Execution", "Persistence", "Account activity", "Command line"]
    cases, findings = [], []
    for i in range(count):
        case_id = f"CT-2026-{100 + i:03d}"
        day = f"2026-11-{1 + i % 28:02d}"
        cases.append({
            "case_id": case_id, "title": f"Synthetic bulk review {i + 1:02d}",
            "status": CASE_STATUSES[i % 3], "priority": PRIORITIES[i % 3], "investigator": owners[i % 3],
            "created": f"{day} 09:00", "host": f"WS-BULK-{i + 1:03d}", "evidence_count": 0,
            "summary": "Generated placeholder case for testing large tables.",
        })
        findings.append({
            "finding_id": f"DF-{100 + i:03d}-01", "case_id": case_id, "timestamp": f"{day} 10:{i % 60:02d}",
            "severity": PRIORITIES[(i + 1) % 3], "category": categories[i % 4],
            "title": f"Generated sample finding {i + 1:02d}", "source": "Synthetic bulk row",
            "description": "Generated placeholder; no artifact was analysed.",
        })
    return cases, findings
