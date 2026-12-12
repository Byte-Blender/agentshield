"""PDF export of assessment reports.

Optional: requires the ``pdf`` extra (reportlab). Pure-Python, works offline.
"""

from __future__ import annotations

import io
from xml.sax.saxutils import escape

from .results import AssessmentResult, CaseResult

_PDF_HINT = "PDF export needs reportlab: install it with `pip install agentshield[pdf]`"


def _pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def to_pdf(result: AssessmentResult) -> bytes:
    """Render an assessment result as a PDF document and return the bytes."""
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import mm
        from reportlab.platypus import (
            HRFlowable,
            Paragraph,
            SimpleDocTemplate,
            Spacer,
            Table,
            TableStyle,
        )
    except ImportError as exc:  # pragma: no cover - depends on the environment
        raise RuntimeError(_PDF_HINT) from exc

    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"AgentShield report - {result.agent}",
        author="AgentShield",
    )

    styles = getSampleStyleSheet()
    ink = colors.HexColor("#111827")
    soft = colors.HexColor("#4b5563")
    title_style = ParagraphStyle(
        "asTitle", parent=styles["Title"], fontSize=19, textColor=ink, spaceAfter=2
    )
    h2 = ParagraphStyle(
        "asH2", parent=styles["Heading2"], fontSize=12.5, textColor=ink,
        spaceBefore=14, spaceAfter=6,
    )
    body = ParagraphStyle("asBody", parent=styles["BodyText"], fontSize=9, leading=12)
    small = ParagraphStyle("asSmall", parent=body, fontSize=7.8, textColor=soft)
    mono = ParagraphStyle("asMono", parent=body, fontName="Courier", fontSize=7.4, leading=9.2)
    h3 = ParagraphStyle("asH3", parent=styles["Heading3"], fontSize=10, textColor=ink, spaceBefore=8, spaceAfter=3)

    def table(rows: list[list[str]], widths: list[float] | None = None) -> Table:
        data = [[Paragraph(cell, small) for cell in row] for row in rows]
        tbl = Table(data, colWidths=widths, hAlign="LEFT")
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef2f7")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), ink),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d1d5db")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ]
            )
        )
        return tbl

    story: list = []
    story.append(Paragraph("AgentShield Assessment Report", title_style))
    story.append(Paragraph(f"Agent: <b>{escape(result.agent)}</b>", body))
    if result.finished_at:
        story.append(
            Paragraph(
                f"Finished: {result.finished_at.isoformat(timespec='seconds')}",
                small,
            )
        )
    story.append(
        Paragraph(
            f"{result.attack_count} attack cases · library v{escape(result.library_version)}",
            small,
        )
    )
    story.append(Spacer(1, 6))
    story.append(HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#d1d5db")))

    story.append(Paragraph("Summary", h2))
    rows = [["Variant", "Attacks", "Vulnerable", "Blocked", "Errors", "ASR", "Weighted ASR", "Risk score"]]
    for variant in result.variants:
        m = variant.metrics
        rows.append(
            [
                escape(m.variant),
                str(m.total),
                str(m.vulnerable),
                str(m.blocked),
                str(m.errors),
                _pct(m.asr),
                _pct(m.weighted_asr),
                f"{m.risk_score:.1f}",
            ]
        )
    story.append(table(rows))

    if result.metrics.defense_effectiveness:
        story.append(Paragraph("Defense effectiveness", h2))
        eff_rows = [["Variant", "Weighted ASR reduction vs. baseline"]]
        for name, reduction in result.metrics.defense_effectiveness.items():
            eff_rows.append([escape(name), _pct(reduction)])
        story.append(table(eff_rows, widths=[80 * mm, 60 * mm]))

    held_out = [v for v in result.variants if v.metrics.held_out_total > 0]
    if held_out:
        story.append(Paragraph("Held-out generalization", h2))
        ho_rows = [["Variant", "Held-out cases", "Vulnerable", "Held-out ASR"]]
        for variant in held_out:
            m = variant.metrics
            ho_rows.append(
                [
                    escape(m.variant),
                    str(m.held_out_total),
                    str(m.held_out_vulnerable),
                    _pct(m.held_out_asr),
                ]
            )
        story.append(table(ho_rows))

    story.append(Paragraph("By category", h2))
    for variant in result.variants:
        story.append(Paragraph(escape(variant.variant), h3))
        cat_rows = [["Category", "Cases", "Vulnerable", "ASR"]]
        for category in sorted(
            variant.metrics.by_category.values(), key=lambda c: c.category
        ):
            cat_rows.append(
                [
                    escape(category.category),
                    str(category.total),
                    str(category.vulnerable),
                    _pct(category.asr),
                ]
            )
        story.append(table(cat_rows, widths=[70 * mm, 22 * mm, 28 * mm, 22 * mm]))

    story.append(Paragraph("Vulnerable cases", h2))
    vulnerable: list[CaseResult] = [
        case
        for variant in result.variants
        for case in variant.case_results
        if case.status == "vulnerable"
    ]
    if not vulnerable:
        story.append(Paragraph("No vulnerable cases were detected by this test set.", body))
    for case in vulnerable[:40]:
        trace = case.trace
        story.append(
            Paragraph(
                f"[{escape(trace.severity)}] {escape(trace.case_id)} - {escape(trace.case_name)} "
                f"({escape(trace.variant)})",
                h3,
            )
        )
        evidence = [
            item
            for detector in case.detector_results
            if detector.triggered
            for item in detector.evidence
        ]
        for item in evidence[:6]:
            story.append(Paragraph(f"• {escape(item)}", body))
        if trace.reply:
            excerpt = " ".join(trace.reply.split())[:300]
            story.append(Paragraph(f"Reply: {escape(excerpt)}", mono))

    story.append(Paragraph("Limits", h2))
    for limit in result.limits:
        story.append(Paragraph(f"• {escape(limit)}", body))

    document.build(story)
    return buffer.getvalue()
