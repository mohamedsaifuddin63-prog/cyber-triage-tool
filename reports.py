"""Report payload, preview HTML, and PDF/CSV/JSON writers (synthetic data only)."""
from __future__ import annotations

import csv
import json
from datetime import datetime
from html import escape
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, letter
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
except ImportError:  # The app remains usable if the PDF dependency is absent.
    SimpleDocTemplate = None

NOTICE = "SYNTHETIC DEMO DATA — NOT A FORENSIC REPORT"
SECTIONS = {"findings": "Findings", "evidence": "Evidence metadata", "notes": "Case notes", "activity": "Activity"}
CSV_FIELDS = ["case_id", "finding_id", "timestamp", "severity", "category", "title", "source", "notice"]


def build_payload(store: Any, case_id: str, include: set[str]) -> dict[str, Any]:
    case = store.case(case_id)
    if case is None:
        raise PermissionError("That case is not visible to this account.")
    payload: dict[str, Any] = {
        "notice": NOTICE, "generated_at": datetime.now().isoformat(timespec="seconds"),
        "generated_by": store.actor, "case": dict(case),
        "analysis_status": {"sha256": "not calculated", "dissect": "not run", "yara": "not run"},
    }
    if "findings" in include:
        payload["findings"] = store.findings(case_id)
    if "evidence" in include:
        payload["evidence_metadata"] = store.evidence(case_id)
    if "notes" in include:
        payload["notes"] = store.state["notes"].get(case_id, [])
    if "activity" in include:
        payload["activity"] = store.activity(case_id)
    return payload


def _sections(payload: dict[str, Any]) -> list[tuple[str, list[str]]]:
    case = payload["case"]
    sections = [("Case", [f"{key.replace('_', ' ').title()}: {case[key]}" for key in
                          ("case_id", "title", "status", "priority", "investigator", "host", "created", "summary")])]
    formats = {
        "findings": lambda f: f"[{f['severity']}] {f['timestamp']}  {f['title']} ({f['source']})",
        "evidence_metadata": lambda e: f"{e['filename']}  {e['file_type']}  {e['size_bytes']} B  {e['integrity']}",
        "notes": lambda n: f"{n['time']}  {n['author']}: {n['text']}",
        "activity": lambda a: f"{a['time']}  {a['actor']}: {a['action']}",
    }
    titles = {"findings": "Findings", "evidence_metadata": "Evidence metadata", "notes": "Case notes", "activity": "Activity"}
    for key, render in formats.items():
        if key in payload:
            sections.append((titles[key], [render(row) for row in payload[key]] or ["None recorded."]))
    return sections


def preview(payload: dict[str, Any], format_name: str) -> tuple[str, bool]:
    """Return (content, is_html) showing what the chosen export will contain."""
    if format_name == "JSON":
        return json.dumps(payload, indent=2, ensure_ascii=False), False
    if format_name == "CSV":
        import io
        buffer = io.StringIO()
        _write_csv_rows(buffer, payload)
        return buffer.getvalue(), False
    parts = [f"<h2>Forensara triage brief</h2><p><b>{escape(NOTICE)}</b></p>"]
    for title, lines in _sections(payload):
        parts.append(f"<h3>{escape(title)}</h3>" + "".join(f"<p>{escape(str(line))}</p>" for line in lines))
    parts.append("<p><i>No evidence was parsed, hashed, or scanned by this prototype.</i></p>")
    return "".join(parts), True


def _safe_cell(value: str) -> str:
    """Stop user-entered text being treated as a spreadsheet formula."""
    return "'" + value if value.startswith(("=", "+", "-", "@", "\t", "\r")) else value


def _write_csv_rows(handle: Any, payload: dict[str, Any]) -> None:
    case_id = payload["case"]["case_id"]
    writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS, extrasaction="ignore")
    writer.writeheader()
    findings = payload.get("findings", [])
    for item in findings:
        row = {**item, "case_id": case_id, "notice": "SYNTHETIC DEMO DATA"}
        writer.writerow({key: _safe_cell(str(value)) for key, value in row.items()})
    if not findings:
        writer.writerow({"case_id": case_id, "notice": "SYNTHETIC DEMO DATA — no sample findings"})


def write(path: str, format_name: str, payload: dict[str, Any], paper: str = "A4") -> None:
    if format_name == "JSON":
        Path(path).write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    elif format_name == "CSV":
        with open(path, "w", newline="", encoding="utf-8-sig") as handle:
            _write_csv_rows(handle, payload)
    else:
        if SimpleDocTemplate is None:
            raise RuntimeError("Install ReportLab with: python -m pip install reportlab")
        styles = getSampleStyleSheet()

        def para(text: str, style: str) -> Any:
            safe = str(text).encode("latin-1", "replace").decode("latin-1")
            return Paragraph(xml_escape(safe), styles[style])

        story = [para("FORENSARA / TRIAGE BRIEF", "Title"), para("SYNTHETIC SAMPLE - NOT A FORENSIC REPORT", "Heading3")]
        for title, lines in _sections(payload):
            story.append(para(title, "Heading2"))
            story.extend(para(line, "BodyText") for line in lines)
        story += [Spacer(1, 18), para("No evidence was parsed, hashed, or scanned by this prototype.", "Italic")]
        SimpleDocTemplate(path, pagesize=A4 if paper == "A4" else letter).build(story)
