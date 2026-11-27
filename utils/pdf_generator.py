# utils/pdf_generator.py
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as ReportImage, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from datetime import datetime
import base64
import os
import uuid
from utils.image_utils import save_image_temp

CLINICAL_RECOMMENDATIONS = {
    'glioma_tumor': (
        "High-grade glial abnormality detected. Prompt consultation with a neurologist or neuro-oncologist "
        "is recommended for contrast-enhanced MRI follow-up, biopsy evaluation, and specialist treatment planning."
    ),
    'meningioma_tumor': (
        "Meningeal mass pattern detected. Clinical correlation with a neurologist or neurosurgeon is advised "
        "to review growth rate, localization, and monitoring or intervention options."
    ),
    'pituitary_tumor': (
        "Pituitary region abnormality detected. Referral to an endocrinologist and neurosurgeon is recommended "
        "for hormonal panel assessment and dedicated sellar MRI review."
    ),
    'no_tumor': (
        "No tumor pattern detected in the submitted brain MRI scan. Routine clinical follow-up and standard "
        "medical correlation remain advised if neurological symptoms persist."
    ),
}


def _draw_page_chrome(canvas, doc):
    """Draw subtle footer line and page numbering on every page."""
    canvas.saveState()
    page_width, _ = A4
    canvas.setStrokeColor(colors.HexColor('#cbd5e1'))
    canvas.setLineWidth(0.6)
    canvas.line(42, 34, page_width - 42, 34)
    canvas.setFont('Helvetica', 8.5)
    canvas.setFillColor(colors.HexColor('#64748b'))
    canvas.drawString(42, 22, "NeuraScan AI · Clinical MRI Analysis Report · For Research & Decision Support")
    canvas.drawRightString(page_width - 42, 22, f"Page {doc.page}")
    canvas.restoreState()


def generate_pdf_report(result, original_arr, overlay_arr, heatmap_arr, comparison_arr, probability_chart, detailed_metrics, upload_folder, report_folder):
    """Generate a compact, structured 2-page clinical PDF report with all Detection visuals."""
    os.makedirs(upload_folder, exist_ok=True)
    os.makedirs(report_folder, exist_ok=True)
    timestamp = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
    pdf_path = os.path.join(report_folder, f'neuroscan_report_{timestamp}.pdf')

    # Save images temporarily
    orig_img_path = save_image_temp(original_arr, f'original_{timestamp}', upload_folder)
    overlay_img_path = save_image_temp(overlay_arr, f'overlay_{timestamp}', upload_folder)
    heatmap_img_path = save_image_temp(heatmap_arr, f'heatmap_{timestamp}', upload_folder)
    comparison_img_path = save_image_temp(comparison_arr, f'comparison_{timestamp}', upload_folder)

    prob_chart_path = os.path.join(upload_folder, f'prob_chart_{timestamp}.png')
    with open(prob_chart_path, 'wb') as f:
        f.write(base64.b64decode(probability_chart))

    metrics_chart_path = os.path.join(upload_folder, f'metrics_chart_{timestamp}.png')
    with open(metrics_chart_path, 'wb') as f:
        f.write(base64.b64decode(detailed_metrics))

    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=A4,
        rightMargin=42,
        leftMargin=42,
        topMargin=32,
        bottomMargin=44,
    )

    styles = getSampleStyleSheet()
    banner_title_style = ParagraphStyle(
        'BannerTitle',
        parent=styles['Heading1'],
        fontSize=19,
        leading=23,
        textColor=colors.white,
        alignment=TA_LEFT,
        spaceAfter=2,
    )
    banner_sub_style = ParagraphStyle(
        'BannerSub',
        parent=styles['Normal'],
        fontSize=9.5,
        leading=12,
        textColor=colors.HexColor('#e0f7fa'),
        alignment=TA_LEFT,
    )
    heading_style = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading2'],
        fontSize=12.5,
        leading=15,
        textColor=colors.HexColor('#007A99'),
        spaceBefore=8,
        spaceAfter=5,
    )
    body_style = ParagraphStyle(
        'BodyTextCustom',
        parent=styles['Normal'],
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor('#1a202c'),
    )
    caption_style = ParagraphStyle(
        'CaptionStyle',
        parent=styles['Normal'],
        fontSize=8.5,
        leading=11,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#334155'),
    )

    pred_class = result.get('prediction', 'unknown')
    confidence = float(result.get('confidence', 0.0)) * 100
    display_name = pred_class.replace('_', ' ').upper()
    is_tumor = pred_class != 'no_tumor'
    analysis_time = result.get('analysis_time')
    analysis_time_str = f"{float(analysis_time):.2f}s" if analysis_time is not None else "< 3.0s"
    model_info = result.get('model_info') or {}
    arch_str = model_info.get('architecture', 'MobileNetV2 + Grad-CAM')
    val_acc = model_info.get('validation_accuracy', 0.957)
    val_acc_str = f"{float(val_acc) * 100:.1f}%" if float(val_acc) <= 1.0 else f"{float(val_acc):.1f}%"
    generated_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    report_id = f"NS-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:4].upper()}"
    prepared_for = result.get('user_name') or 'Registered Clinician / Researcher'

    story = []

    # ===== PAGE 1 =====
    # 1. Branded Header Banner
    banner_table = Table(
        [[
            Paragraph("NeuraScan AI — Clinical MRI Report", banner_title_style),
            Paragraph(
                f"<b>Report ID:</b> {report_id}<br/><b>Generated:</b> {generated_at}",
                ParagraphStyle('BannerRight', parent=banner_sub_style, alignment=2),
            ),
        ]],
        colWidths=[4.5 * inch, 2.6 * inch],
    )
    banner_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#0095B6')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 14),
        ('RIGHTPADDING', (0, 0), (-1, -1), 14),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
    ]))
    story.append(banner_table)
    story.append(Spacer(1, 8))

    # 2. Diagnosis Summary Box
    diag_bg = colors.HexColor('#FFF5F5') if is_tumor else colors.HexColor('#ECFDF5')
    diag_accent = colors.HexColor('#E11D48') if is_tumor else colors.HexColor('#059669')
    status_line = "Abnormality / Tumor Pattern Detected — Clinical Review Recommended" if is_tumor else "Normal Scan — No Tumor Detected"

    diag_table = Table(
        [[
            Paragraph(
                f"<b>DIAGNOSIS FINDING:</b> <font color='{'#BE123C' if is_tumor else '#047857'}'>{display_name}</font><br/>"
                f"<b>STATUS:</b> {status_line}",
                body_style,
            ),
            Paragraph(
                f"<font size='16'><b>{confidence:.1f}%</b></font><br/><font size='8' color='#64748b'>CONFIDENCE</font>",
                ParagraphStyle('ConfScore', parent=body_style, alignment=TA_CENTER),
            ),
        ]],
        colWidths=[5.4 * inch, 1.7 * inch],
    )
    diag_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), diag_bg),
        ('LINEBEFORE', (0, 0), (0, -1), 4, diag_accent),
        ('BOX', (0, 0), (-1, -1), 0.6, colors.HexColor('#cbd5e1')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 12),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(diag_table)
    story.append(Spacer(1, 8))

    # 3. Analysis Metadata Table
    meta_table = Table(
        [
            [
                Paragraph(f"<b>Prepared For:</b> {prepared_for}", body_style),
                Paragraph(f"<b>Model:</b> {arch_str}", body_style),
            ],
            [
                Paragraph(f"<b>Analysis Time:</b> {analysis_time_str}", body_style),
                Paragraph(f"<b>Model Validation Accuracy:</b> {val_acc_str} · <b>Input:</b> 160x160 RGB", body_style),
            ],
        ],
        colWidths=[3.55 * inch, 3.55 * inch],
    )
    meta_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f8fafc')),
        ('BOX', (0, 0), (-1, -1), 0.6, colors.HexColor('#cbd5e1')),
        ('INNERGRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#e2e8f0')),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(meta_table)

    # 4. Medical Imaging Analysis (Original + Grad-CAM Overlay)
    story.append(Paragraph("Medical Imaging Analysis", heading_style))
    top_img_table = Table(
        [
            [
                ReportImage(orig_img_path, width=2.05 * inch, height=2.05 * inch),
                ReportImage(overlay_img_path, width=2.05 * inch, height=2.05 * inch),
            ],
            [
                Paragraph("<b>Original MRI Scan</b>", caption_style),
                Paragraph("<b>Grad-CAM Tumor Localization Overlay</b>", caption_style),
            ],
        ],
        colWidths=[3.55 * inch, 3.55 * inch],
    )
    top_img_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOX', (0, 0), (-1, -1), 0.6, colors.HexColor('#cbd5e1')),
        ('LINEBEFORE', (1, 0), (1, -1), 0.5, colors.HexColor('#e2e8f0')),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(top_img_table)

    # 5. Pure Heatmap & Comparison View (side-by-side compact panel)
    story.append(Paragraph("Pure Heatmap &amp; Comparison View", heading_style))
    bottom_img_table = Table(
        [
            [
                ReportImage(heatmap_img_path, width=2.15 * inch, height=1.98 * inch),
                ReportImage(comparison_img_path, width=3.95 * inch, height=1.88 * inch),
            ],
            [
                Paragraph("<b>Pure Heatmap (Activation Strength)</b>", caption_style),
                Paragraph("<b>Comparison View (Original vs Grad-CAM)</b>", caption_style),
            ],
        ],
        colWidths=[2.7 * inch, 4.4 * inch],
    )
    bottom_img_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOX', (0, 0), (-1, -1), 0.6, colors.HexColor('#cbd5e1')),
        ('LINEBEFORE', (1, 0), (1, -1), 0.5, colors.HexColor('#e2e8f0')),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(bottom_img_table)

    # 6. Class-wise Probabilities Table
    story.append(Paragraph("Class-wise Probabilities", heading_style))
    prob_data = [['Tumor Class', 'Probability', 'Confidence Tier']]
    all_probs = result.get('all_probabilities') or {}
    for class_name, prob_val in all_probs.items():
        prob = float(prob_val) * 100
        level = 'High' if prob > 70 else 'Medium' if prob > 30 else 'Low'
        prob_data.append([class_name.replace('_', ' ').title(), f'{prob:.1f}%', level])

    prob_table = Table(prob_data, colWidths=[3.1 * inch, 2.0 * inch, 2.0 * inch])
    prob_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0095B6')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#f8fafc'), colors.white]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(prob_table)

    # ===== PAGE 2 =====
    story.append(PageBreak())

    # 7. Probability Distribution
    story.append(Paragraph("Probability Distribution", heading_style))
    story.append(ReportImage(prob_chart_path, width=6.1 * inch, height=3.1 * inch))

    # 8. Detailed Metrics
    story.append(Paragraph("Detailed Metrics", heading_style))
    story.append(ReportImage(metrics_chart_path, width=5.6 * inch, height=4.1 * inch))
    story.append(Spacer(1, 6))

    # 9. Clinical Interpretation & Recommendation
    rec_text = CLINICAL_RECOMMENDATIONS.get(
        pred_class,
        "Please consult a qualified radiologist or neurologist to interpret these findings in clinical context.",
    )
    rec_table = Table(
        [[Paragraph(f"<b>Clinical Interpretation &amp; Recommendation:</b><br/>{rec_text}", body_style)]],
        colWidths=[7.1 * inch],
    )
    rec_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#EFF6FF')),
        ('LINEBEFORE', (0, 0), (0, -1), 4, colors.HexColor('#0095B6')),
        ('BOX', (0, 0), (-1, -1), 0.6, colors.HexColor('#bfdbfe')),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 7),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
    ]))
    story.append(rec_table)
    story.append(Spacer(1, 6))

    # 10. Medical Disclaimer
    disc_table = Table(
        [[Paragraph(
            "<b>Medical Disclaimer:</b> This report is generated by an AI-assisted system (MobileNetV2 &amp; Grad-CAM) "
            "for research and educational decision-support purposes only. It is not a substitute for professional medical "
            "diagnosis, clinical examination, or treatment.",
            ParagraphStyle('DisclaimerText', parent=body_style, fontSize=8.5, leading=11.5, textColor=colors.HexColor('#475569')),
        )]],
        colWidths=[7.1 * inch],
    )
    disc_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f8fafc')),
        ('BOX', (0, 0), (-1, -1), 0.6, colors.HexColor('#cbd5e1')),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(disc_table)

    doc.build(story, onFirstPage=_draw_page_chrome, onLaterPages=_draw_page_chrome)

    for path in [orig_img_path, overlay_img_path, heatmap_img_path, comparison_img_path, prob_chart_path, metrics_chart_path]:
        if os.path.exists(path):
            os.remove(path)

    return pdf_path
