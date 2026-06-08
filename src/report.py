"""
MediVision — PDF Report Generator
Generates professional medical analysis report using ReportLab.
"""

import os
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer,
    Table, TableStyle, Image as RLImage, HRFlowable
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT


# Brand colors
DARK_BLUE  = colors.HexColor("#1a2f5a")
MED_BLUE   = colors.HexColor("#2980b9")
LIGHT_GRAY = colors.HexColor("#f4f6f9")
RED        = colors.HexColor("#e74c3c")
GREEN      = colors.HexColor("#27ae60")
ORANGE     = colors.HexColor("#f39c12")


def _severity_color(severity: str):
    return {"High": RED, "Medium": ORANGE, "None": GREEN}.get(severity, colors.gray)


def generate_report(result: dict, image_path: str, output_path: str = "uploads/report.pdf") -> str:
    """
    Generate professional PDF medical report.

    Args:
        result: Prediction result dict from predict.py
        image_path: Original uploaded MRI image path
        output_path: Where to save PDF

    Returns:
        Path to generated PDF
    """
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        rightMargin=2*cm, leftMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm
    )

    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        "Title", parent=styles["Title"],
        fontSize=22, textColor=DARK_BLUE,
        spaceAfter=6, alignment=TA_CENTER, fontName="Helvetica-Bold"
    )
    subtitle_style = ParagraphStyle(
        "Subtitle", parent=styles["Normal"],
        fontSize=11, textColor=MED_BLUE,
        spaceAfter=4, alignment=TA_CENTER
    )
    section_style = ParagraphStyle(
        "Section", parent=styles["Heading2"],
        fontSize=13, textColor=DARK_BLUE,
        spaceBefore=14, spaceAfter=6, fontName="Helvetica-Bold"
    )
    body_style = ParagraphStyle(
        "Body", parent=styles["Normal"],
        fontSize=10, leading=16, textColor=colors.HexColor("#333333")
    )
    disclaimer_style = ParagraphStyle(
        "Disclaimer", parent=styles["Normal"],
        fontSize=8, textColor=colors.gray,
        alignment=TA_CENTER, leading=12
    )

    story = []

    # ── Header ──────────────────────────────────────────────────────────────
    story.append(Paragraph("MediVision AI", title_style))
    story.append(Paragraph("Medical Image Analysis Report", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=2, color=DARK_BLUE))
    story.append(Spacer(1, 0.4*cm))

    # ── Report Meta ──────────────────────────────────────────────────────────
    now = datetime.now().strftime("%B %d, %Y — %H:%M")
    meta_data = [
        ["Report Date:", now],
        ["Analysis Type:", "Brain Tumor MRI Classification"],
        ["AI Model:", "ResNet50 (Transfer Learning)"],
        ["Report ID:", f"MV-{datetime.now().strftime('%Y%m%d%H%M%S')}"],
    ]
    meta_table = Table(meta_data, colWidths=[5*cm, 11*cm])
    meta_table.setStyle(TableStyle([
        ("FONTNAME",    (0,0), (0,-1), "Helvetica-Bold"),
        ("FONTSIZE",    (0,0), (-1,-1), 9),
        ("TEXTCOLOR",   (0,0), (0,-1), DARK_BLUE),
        ("TEXTCOLOR",   (1,0), (1,-1), colors.HexColor("#444444")),
        ("ROWBACKGROUNDS", (0,0), (-1,-1), [LIGHT_GRAY, colors.white]),
        ("PADDING",     (0,0), (-1,-1), 5),
        ("GRID",        (0,0), (-1,-1), 0.3, colors.HexColor("#dddddd")),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 0.5*cm))

    # ── Diagnosis Result ─────────────────────────────────────────────────────
    story.append(Paragraph("Diagnosis Result", section_style))

    sev_color = _severity_color(result.get("severity", "Unknown"))
    diagnosis_data = [
        ["Finding:",    result.get("full_name", "N/A")],
        ["Confidence:", f"{result.get('confidence', 0):.1f}%"],
        ["Severity:",   result.get("severity", "N/A")],
    ]
    diag_table = Table(diagnosis_data, colWidths=[5*cm, 11*cm])
    diag_table.setStyle(TableStyle([
        ("FONTNAME",    (0,0), (0,-1), "Helvetica-Bold"),
        ("FONTNAME",    (1,1), (1,1), "Helvetica-Bold"),
        ("FONTSIZE",    (0,0), (-1,-1), 11),
        ("TEXTCOLOR",   (0,0), (0,-1), DARK_BLUE),
        ("TEXTCOLOR",   (1,0), (1,0), colors.HexColor("#222222")),
        ("TEXTCOLOR",   (1,1), (1,1), MED_BLUE),
        ("TEXTCOLOR",   (1,2), (1,2), sev_color),
        ("ROWBACKGROUNDS", (0,0), (-1,-1), [LIGHT_GRAY, colors.white, LIGHT_GRAY]),
        ("PADDING",     (0,0), (-1,-1), 8),
        ("GRID",        (0,0), (-1,-1), 0.5, colors.HexColor("#cccccc")),
    ]))
    story.append(diag_table)
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph(result.get("description", ""), body_style))
    story.append(Spacer(1, 0.4*cm))

    # ── Images side by side ──────────────────────────────────────────────────
    story.append(Paragraph("MRI Scan Analysis", section_style))

    img_cells = []
    if os.path.exists(image_path):
        img_cells.append([
            Paragraph("Original MRI", ParagraphStyle("c", alignment=TA_CENTER, fontSize=9, textColor=DARK_BLUE)),
            RLImage(image_path, width=7*cm, height=7*cm, kind="proportional")
        ])

    gradcam_path = result.get("gradcam_path", "")
    if os.path.exists(gradcam_path):
        img_cells.append([
            Paragraph("Grad-CAM Heatmap", ParagraphStyle("c", alignment=TA_CENTER, fontSize=9, textColor=DARK_BLUE)),
            RLImage(gradcam_path, width=7*cm, height=7*cm, kind="proportional")
        ])

    if img_cells:
        img_table = Table([[cell[1] for cell in img_cells]], colWidths=[8*cm, 8*cm])
        img_table.setStyle(TableStyle([
            ("ALIGN",   (0,0), (-1,-1), "CENTER"),
            ("VALIGN",  (0,0), (-1,-1), "MIDDLE"),
            ("PADDING", (0,0), (-1,-1), 8),
        ]))
        story.append(img_table)

    story.append(Spacer(1, 0.4*cm))

    # ── All Class Probabilities ──────────────────────────────────────────────
    story.append(Paragraph("Classification Probabilities", section_style))

    all_probs = result.get("all_probs", {})
    if all_probs:
        prob_data = [["Tumor Type", "Probability", "Confidence Bar"]]
        for cls, prob in sorted(all_probs.items(), key=lambda x: x[1], reverse=True):
            bar = "█" * int(prob / 5) + "░" * (20 - int(prob / 5))
            prob_data.append([cls.capitalize(), f"{prob:.1f}%", bar])

        prob_table = Table(prob_data, colWidths=[5*cm, 3*cm, 8*cm])
        prob_table.setStyle(TableStyle([
            ("BACKGROUND",  (0,0), (-1,0), DARK_BLUE),
            ("TEXTCOLOR",   (0,0), (-1,0), colors.white),
            ("FONTNAME",    (0,0), (-1,0), "Helvetica-Bold"),
            ("FONTSIZE",    (0,0), (-1,-1), 9),
            ("ROWBACKGROUNDS", (0,1), (-1,-1), [LIGHT_GRAY, colors.white]),
            ("ALIGN",       (1,0), (1,-1), "CENTER"),
            ("PADDING",     (0,0), (-1,-1), 6),
            ("GRID",        (0,0), (-1,-1), 0.3, colors.HexColor("#dddddd")),
            ("FONTNAME",    (2,1), (2,-1), "Courier"),
            ("TEXTCOLOR",   (2,1), (2,-1), MED_BLUE),
        ]))
        story.append(prob_table)

    story.append(Spacer(1, 0.8*cm))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cccccc")))
    story.append(Spacer(1, 0.3*cm))

    # ── Disclaimer ───────────────────────────────────────────────────────────
    story.append(Paragraph(
        "⚠ DISCLAIMER: This report is generated by an AI system for educational and research purposes only. "
        "It is NOT a substitute for professional medical diagnosis. Always consult a qualified radiologist "
        "or physician for medical decisions.",
        disclaimer_style
    ))
    story.append(Paragraph(
        f"Generated by MediVision AI · {now}",
        disclaimer_style
    ))

    doc.build(story)
    return output_path
