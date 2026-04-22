from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from io import BytesIO
from datetime import datetime
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

SEVERITY_RANK = {"COMPLIANT": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}


SEVERITY_COLORS = {
    "CRITICAL": colors.HexColor("#DC2626"),
    "HIGH":     colors.HexColor("#EA580C"),
    "MEDIUM":   colors.HexColor("#D97706"),
    "LOW":      colors.HexColor("#16A34A"),
}

STATUS_COLORS = {
    "NON_COMPLIANT": colors.HexColor("#DC2626"),
    "PARTIAL":       colors.HexColor("#D97706"),
    "COMPLIANT":     colors.HexColor("#16A34A"),
}


def _styles():
    base = getSampleStyleSheet()
    return {
        "title":    ParagraphStyle("title",    fontSize=22, fontName="Helvetica-Bold", textColor=colors.HexColor("#1E3A5F"), alignment=TA_CENTER, spaceAfter=4),
        "subtitle": ParagraphStyle("subtitle", fontSize=11, fontName="Helvetica",      textColor=colors.HexColor("#64748B"), alignment=TA_CENTER, spaceAfter=2),
        "h2":       ParagraphStyle("h2",       fontSize=13, fontName="Helvetica-Bold", textColor=colors.HexColor("#1E3A5F"), spaceBefore=12, spaceAfter=6),
        "h3":       ParagraphStyle("h3",       fontSize=10, fontName="Helvetica-Bold", textColor=colors.HexColor("#334155"), spaceBefore=8, spaceAfter=3),
        "body":     ParagraphStyle("body",     fontSize=9,  fontName="Helvetica",      textColor=colors.HexColor("#334155"), spaceAfter=3, leading=14),
        "small":    ParagraphStyle("small",    fontSize=8,  fontName="Helvetica",      textColor=colors.HexColor("#64748B"), spaceAfter=2),
        "bold":     ParagraphStyle("bold",     fontSize=9,  fontName="Helvetica-Bold", textColor=colors.HexColor("#1E3A5F"), spaceAfter=2),
    }


def _summary_table(summary: dict, s: dict):
    data = [
        ["Total Controls", "Compliant", "Partial", "Non-Compliant", "Overall Score", "Compliance %"],
        [
            str(summary["total_controls"]),
            str(summary["compliant"]),
            str(summary["partial"]),
            str(summary["non_compliant"]),
            f"{summary['overall_score']:.1%}",
            f"{summary['compliance_percentage']}%",
        ]
    ]
    t = Table(data, colWidths=[28*mm, 28*mm, 28*mm, 35*mm, 30*mm, 30*mm])
    t.setStyle(TableStyle([
        ("BACKGROUND",   (0, 0), (-1, 0), colors.HexColor("#1E3A5F")),
        ("TEXTCOLOR",    (0, 0), (-1, 0), colors.white),
        ("FONTNAME",     (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",     (0, 0), (-1, -1), 9),
        ("ALIGN",        (0, 0), (-1, -1), "CENTER"),
        ("VALIGN",       (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F8FAFC"), colors.white]),
        ("GRID",         (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("TOPPADDING",   (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 6),
        ("BACKGROUND",   (3, 1), (3, 1), colors.HexColor("#FEE2E2")),
        ("BACKGROUND",   (1, 1), (1, 1), colors.HexColor("#DCFCE7")),
    ]))
    return t


def _penalty_table(summary: dict):
    penalty_cr = summary["max_penalty_exposure_inr"] / 1e7
    data = [
        ["Maximum Penalty Exposure", f"INR {summary['max_penalty_exposure_inr']:,}  ({penalty_cr:.0f} Crore)"],
        ["Critical Gaps",            ", ".join(summary["critical_gaps"]) if summary["critical_gaps"] else "None"],
    ]
    t = Table(data, colWidths=[60*mm, 110*mm])
    t.setStyle(TableStyle([
        ("FONTNAME",     (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE",     (0, 0), (-1, -1), 9),
        ("VALIGN",       (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.HexColor("#FEF2F2"), colors.HexColor("#FFF7ED")]),
        ("GRID",         (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("TOPPADDING",   (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 6),
        ("TEXTCOLOR",    (1, 0), (1, 0), colors.HexColor("#DC2626")),
    ]))
    return t


def _counterfactual_table(counterfactuals: list, s: dict):
    """Render DiCE-style counterfactual scenarios as a PDF table."""
    header = ["Scenario", "Evidence Files", "Policy Score", "Days Since Audit", "NLP Confidence", "→ Outcome"]
    rows   = [header]
    bg_map = {
        "COMPLIANT": colors.HexColor("#DCFCE7"),
        "LOW":       colors.HexColor("#D1FAE5"),
        "MEDIUM":    colors.HexColor("#FEF9C3"),
        "HIGH":      colors.HexColor("#FEE2E2"),
        "CRITICAL":  colors.HexColor("#FEE2E2"),
    }
    row_styles = []
    for i, cf in enumerate(counterfactuals, start=1):
        outcome = cf.get("resulting_class", "")
        rows.append([
            f"Scenario {i}",
            str(cf.get("evidence_count", "")),
            f"{cf.get('answer_score', 0):.0%}",
            str(cf.get("days_since_last_audit", "")),
            f"{cf.get('nlp_confidence', 0):.0%}",
            outcome,
        ])
        bg = bg_map.get(outcome, colors.white)
        row_styles.append(("BACKGROUND", (0, i), (-1, i), bg))

    t = Table(rows, colWidths=[22*mm, 22*mm, 22*mm, 28*mm, 28*mm, 28*mm])
    style = [
        ("BACKGROUND",    (0, 0), (-1, 0), colors.HexColor("#334155")),
        ("TEXTCOLOR",     (0, 0), (-1, 0), colors.white),
        ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, -1), 8),
        ("ALIGN",         (0, 0), (-1, -1), "CENTER"),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("GRID",          (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("TOPPADDING",    (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ] + row_styles
    t.setStyle(TableStyle(style))
    return t


def _finding_table(finding: dict, s: dict):
    status_color = STATUS_COLORS.get(finding["status"], colors.gray)
    sev_color    = SEVERITY_COLORS.get(finding["severity_band"], colors.gray)

    header_data = [[
        Paragraph(f"<b>{finding['control_id']}</b> — {finding['title']}", s["bold"]),
        Paragraph(finding["section"], s["small"]),
        Paragraph(f"<b>{finding['severity_band']}</b>", s["bold"]),
        Paragraph(f"<b>{finding['status']}</b>", s["bold"]),
        Paragraph(f"Score: {finding['score']:.0%}", s["small"]),
    ]]
    t = Table(header_data, colWidths=[60*mm, 35*mm, 22*mm, 30*mm, 22*mm])
    t.setStyle(TableStyle([
        ("BACKGROUND",   (0, 0), (-1, -1), colors.HexColor("#F1F5F9")),
        ("LEFTPADDING",  (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING",   (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 5),
        ("LINEAFTER",    (2, 0), (2, 0), 2, sev_color),
        ("LINEAFTER",    (3, 0), (3, 0), 2, status_color),
        ("BOX",          (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
    ]))
    return t


def generate_pdf(organisation: str, framework: str, summary: dict, findings: list) -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=15*mm, rightMargin=15*mm,
        topMargin=15*mm, bottomMargin=15*mm
    )
    s = _styles()
    story = []

    # Header
    story.append(Paragraph("ACGA v4.0", s["title"]))
    story.append(Paragraph("Automated Compliance Governance &amp; Audit", s["subtitle"]))
    story.append(Paragraph(f"Compliance Report — {framework} Framework", s["subtitle"]))
    story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#1E3A5F"), spaceAfter=8))

    # Meta
    meta = [
        ["Organisation", organisation, "Report Date", datetime.now().strftime("%d %B %Y")],
        ["Framework",    framework,    "Generated By", "ACGA Rule Engine v4.0"],
    ]
    mt = Table(meta, colWidths=[35*mm, 65*mm, 35*mm, 45*mm])
    mt.setStyle(TableStyle([
        ("FONTNAME",     (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME",     (2, 0), (2, -1), "Helvetica-Bold"),
        ("FONTSIZE",     (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.HexColor("#F8FAFC"), colors.white]),
        ("GRID",         (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("TOPPADDING",   (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 5),
    ]))
    story.append(mt)
    story.append(Spacer(1, 8*mm))

    # Summary
    story.append(Paragraph("Executive Summary", s["h2"]))
    story.append(_summary_table(summary, s))
    story.append(Spacer(1, 4*mm))
    story.append(_penalty_table(summary))
    story.append(Spacer(1, 8*mm))

    # Findings
    story.append(Paragraph("Detailed Findings", s["h2"]))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#CBD5E1"), spaceAfter=6))

    for finding in findings:
        story.append(_finding_table(finding, s))

        if finding["matched_keywords"]:
            story.append(Paragraph(f"✓ Matched: {', '.join(finding['matched_keywords'])}", s["small"]))
        if finding["missing_keywords"]:
            story.append(Paragraph(f"✗ Missing: {', '.join(finding['missing_keywords'])}", s["small"]))

        if finding["status"] != "COMPLIANT":
            story.append(Paragraph("Remediation Steps:", s["h3"]))
            for step in finding["remediation"]:
                story.append(Paragraph(f"• {step}", s["body"]))

            story.append(Paragraph(f"Required Evidence: {', '.join(finding['evidence_types'])}", s["small"]))

            if finding["penalty_max_inr"]:
                story.append(Paragraph(
                    f"Max Penalty: INR {finding['penalty_max_inr']:,} -- {finding['legal_consequence']}",
                    ParagraphStyle("warn", fontSize=8, fontName="Helvetica", textColor=colors.HexColor("#DC2626"), spaceAfter=2)
                ))

            # DiCE counterfactuals
            cfs = finding.get("counterfactuals") or []
            if cfs:
                story.append(Paragraph("What-If Scenarios (DiCE Counterfactuals):", s["h3"]))
                story.append(Paragraph(
                    "The table below shows the minimum changes needed to improve this control's severity rating.",
                    s["small"]
                ))
                story.append(_counterfactual_table(cfs, s))

        story.append(Spacer(1, 4*mm))

    # Footer
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#CBD5E1"), spaceBefore=8))
    story.append(Paragraph(
        f"ACGA v4.0 — Confidential Compliance Report — Generated {datetime.now().strftime('%d %B %Y %H:%M')} — Not Legal Advice",
        s["small"]
    ))

    doc.build(story)
    return buffer.getvalue()


def generate_docx(organisation: str, framework: str, summary: dict, findings: list) -> bytes:
    """Generate a DOCX compliance report using python-docx."""
    doc = Document()

    # Title
    title = doc.add_heading("ACGA v4.0 — Compliance Report", 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    sub = doc.add_paragraph(f"{framework} Framework  |  {organisation}  |  {datetime.now().strftime('%d %B %Y')}")
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_heading("Executive Summary", 1)

    # Summary table
    table = doc.add_table(rows=2, cols=6)
    table.style = "Table Grid"
    headers = ["Total Controls", "Compliant", "Partial", "Non-Compliant", "Overall Score", "Compliance %"]
    values  = [
        str(summary["total_controls"]),
        str(summary["compliant"]),
        str(summary["partial"]),
        str(summary["non_compliant"]),
        f"{summary['overall_score']:.1%}",
        f"{summary['compliance_percentage']}%",
    ]
    for i, (h, v) in enumerate(zip(headers, values)):
        table.cell(0, i).text = h
        table.cell(1, i).text = v
        table.cell(0, i).paragraphs[0].runs[0].bold = True

    doc.add_paragraph()
    doc.add_paragraph(f"Max Penalty Exposure: INR {summary['max_penalty_exposure_inr']:,}")
    doc.add_paragraph(f"Critical Gaps: {', '.join(summary['critical_gaps']) if summary['critical_gaps'] else 'None'}")

    doc.add_heading("Detailed Findings", 1)

    for f in findings:
        doc.add_heading(f"{f['control_id']} — {f.get('title', '')}", 2)
        p = doc.add_paragraph()
        p.add_run("Status: ").bold = True
        p.add_run(f["status"])
        p.add_run("  |  Severity: ").bold = True
        p.add_run(f.get("severity_band", ""))
        p.add_run("  |  Score: ").bold = True
        p.add_run(f"{f.get('score', f.get('similarity_score', 0)):.0%}")

        if f.get("status") != "COMPLIANT":
            doc.add_paragraph("Remediation Steps:", style="List Bullet")
            for step in f.get("remediation", []):
                doc.add_paragraph(step, style="List Bullet 2")
            if f.get("penalty_max_inr"):
                p2 = doc.add_paragraph()
                run = p2.add_run(f"Max Penalty: INR {f['penalty_max_inr']:,}")
                run.font.color.rgb = RGBColor(0xDC, 0x26, 0x26)

    # Footer
    doc.add_paragraph()
    footer_p = doc.add_paragraph(
        f"ACGA v4.0 — Confidential — Generated {datetime.now().strftime('%d %B %Y %H:%M')} — Not Legal Advice"
    )
    footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    buffer = BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def generate_soa(organisation: str, framework: str, controls: list, findings: list) -> bytes:
    """
    Generate a Statement of Applicability (SOA) DOCX document.
    Lists all controls with inclusion/exclusion status, justification, and implementation status.
    """
    doc = Document()

    # Title
    title = doc.add_heading("Statement of Applicability (SOA)", 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    sub = doc.add_paragraph(
        f"Organisation: {organisation}  |  Framework: {framework}  |  Date: {datetime.now().strftime('%d %B %Y')}"
    )
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_paragraph(
        "This Statement of Applicability identifies all controls within the framework, "
        "their applicability to the organisation, and current implementation status."
    )

    doc.add_heading("Control Applicability Matrix", 1)

    # Build findings lookup
    findings_map = {f.get("control_id", ""): f for f in findings}

    # SOA table
    table = doc.add_table(rows=1, cols=6)
    table.style = "Table Grid"
    headers = ["Control ID", "Title", "Category", "Applicable", "Implementation Status", "Justification"]
    for i, h in enumerate(headers):
        cell = table.cell(0, i)
        cell.text = h
        cell.paragraphs[0].runs[0].bold = True

    for control in controls:
        cid     = control.get("control_id", "")
        finding = findings_map.get(cid)
        status  = finding.get("status", "NOT_ASSESSED") if finding else "NOT_ASSESSED"

        impl_status = {
            "COMPLIANT":     "Implemented",
            "PARTIAL":       "Partially Implemented",
            "NON_COMPLIANT": "Not Implemented",
            "NOT_ASSESSED":  "Not Assessed",
        }.get(status, "Not Assessed")

        justification = (
            "Control is applicable and required under " + framework
            if status != "NOT_ASSESSED"
            else "Pending assessment"
        )

        row = table.add_row()
        row.cells[0].text = cid
        row.cells[1].text = control.get("title", "")
        row.cells[2].text = control.get("category", "")
        row.cells[3].text = "Yes"
        row.cells[4].text = impl_status
        row.cells[5].text = justification

        # Color code implementation status
        status_colors = {
            "Implemented":             RGBColor(0x16, 0xA3, 0x4A),
            "Partially Implemented":   RGBColor(0xD9, 0x77, 0x06),
            "Not Implemented":         RGBColor(0xDC, 0x26, 0x26),
        }
        if impl_status in status_colors:
            for run in row.cells[4].paragraphs[0].runs:
                run.font.color.rgb = status_colors[impl_status]

    # Summary stats
    doc.add_paragraph()
    doc.add_heading("Summary Statistics", 1)
    total      = len(controls)
    implemented = sum(1 for f in findings if f.get("status") == "COMPLIANT")
    partial     = sum(1 for f in findings if f.get("status") == "PARTIAL")
    not_impl    = sum(1 for f in findings if f.get("status") == "NON_COMPLIANT")

    stats_table = doc.add_table(rows=2, cols=4)
    stats_table.style = "Table Grid"
    for i, (h, v) in enumerate([
        ("Total Controls", str(total)),
        ("Implemented", str(implemented)),
        ("Partially Implemented", str(partial)),
        ("Not Implemented", str(not_impl)),
    ]):
        stats_table.cell(0, i).text = h
        stats_table.cell(1, i).text = v
        stats_table.cell(0, i).paragraphs[0].runs[0].bold = True

    doc.add_paragraph()
    footer_p = doc.add_paragraph(
        f"ACGA v4.0 SOA — {organisation} — {framework} — {datetime.now().strftime('%d %B %Y')} — Confidential"
    )
    footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    buffer = BytesIO()
    doc.save(buffer)
    return buffer.getvalue()
