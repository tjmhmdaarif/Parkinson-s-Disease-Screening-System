"""PDF screening report for the Parkinson's voice analysis app.

Builds a one-page PDF from the latest analysis. This is a screening aid,
not a diagnosis, and the report says so.
"""
from datetime import datetime
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

DISCLAIMER = (
    "This report is an automated voice-analysis screening aid. It is not a medical "
    "diagnosis. Please consult a qualified neurologist for any clinical decision."
)


def build_report_pdf(prediction: int, features: dict, feature_names: list, stage: str | None = None,
                     generated_at: datetime | None = None) -> bytes:
    """Return the PDF bytes for one analysis.

    prediction: 0 = no indication, 1 = indication of Parkinson's (model output).
    features: mapping of feature name to value from the latest analysis.
    feature_names: the ordered feature names the model uses.
    """
    generated_at = generated_at or datetime.now()
    styles = getSampleStyleSheet()
    label = "Indication of Parkinson's detected" if int(prediction) == 1 else "No indication detected"

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=18 * mm, bottomMargin=18 * mm,
                            title="Parkinson's Voice Screening Report")
    story = [
        Paragraph("Parkinson's Voice Screening Report", styles["Title"]),
        Paragraph(f"Generated: {generated_at:%Y-%m-%d %H:%M}", styles["Normal"]),
        Spacer(1, 6 * mm),
        Paragraph(f"<b>Result:</b> {label}", styles["Heading3"]),
    ]
    if stage:
        story.append(Paragraph(f"<b>Stage estimate:</b> {stage}", styles["Normal"]))
    story += [Spacer(1, 6 * mm), Paragraph("Voice features", styles["Heading3"])]

    rows = [["Feature", "Value"]]
    for name in feature_names:
        value = features.get(name)
        rows.append([name, f"{value:.6g}" if isinstance(value, (int, float)) else str(value)])
    table = Table(rows, colWidths=[90 * mm, 60 * mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4f46e5")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f4f6")]),
    ]))
    story += [table, Spacer(1, 8 * mm), Paragraph(DISCLAIMER, styles["Italic"])]
    doc.build(story)
    return buffer.getvalue()
