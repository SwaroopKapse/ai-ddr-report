
"""
report_generator.py
───────────────────
Builds the final DDR Word document (.docx) from structured AI output.
Handles text formatting, tables, color coding, and image placement.
"""

import io
from docx import Document
from docx.shared import Inches, Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


# ── Color palette ──────────────────────────────────────────────────────────────
COLOR = {
    "brand_dark":   "1F4E79",   # Dark navy blue   — headings
    "brand_mid":    "2E75B6",   # Medium blue       — sub-headings
    "brand_light":  "BDD7EE",   # Light blue        — table headers
    "brand_xlight": "DEEAF1",   # Very light blue   — table label cells
    "high":         "FFD9D9",   # Soft red          — high severity
    "medium":       "FFECC0",   # Soft amber        — medium severity
    "low":          "D9F2D9",   # Soft green        — low severity
    "action_imm":   "FFD9D9",   # Immediate action
    "action_short": "FFECC0",   # Short-term action
    "action_long":  "D9F2D9",   # Long-term action
    "white":        "FFFFFF",
    "header_text":  "FFFFFF",
}

SEVERITY_COLORS = {
    "high":   COLOR["high"],
    "medium": COLOR["medium"],
    "low":    COLOR["low"],
}

PRIORITY_COLORS = {
    "immediate":   COLOR["action_imm"],
    "short-term":  COLOR["action_short"],
    "long-term":   COLOR["action_long"],
}


# ── Helpers ────────────────────────────────────────────────────────────────────

def _set_cell_bg(cell, hex_color: str):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"),   "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"),  hex_color)
    tcPr.append(shd)


def _cell_para(cell, text: str, bold: bool = False, size_pt: int = 10,
               color_hex: str = None, align=WD_ALIGN_PARAGRAPH.LEFT):
    para = cell.paragraphs[0] if cell.paragraphs else cell.add_paragraph()
    para.clear()
    para.alignment = align
    run = para.add_run(str(text) if text else "Not Available")
    run.bold = bold
    run.font.size = Pt(size_pt)
    if color_hex:
        r, g, b = int(color_hex[0:2], 16), int(color_hex[2:4], 16), int(color_hex[4:6], 16)
        run.font.color.rgb = RGBColor(r, g, b)


def _add_border_line(doc: Document, color_hex: str = "2E75B6"):
    """Add a thin colored paragraph border as a visual divider."""
    para = doc.add_paragraph()
    para.paragraph_format.space_before = Pt(0)
    para.paragraph_format.space_after  = Pt(6)
    pPr = para._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"),   "single")
    bottom.set(qn("w:sz"),    "6")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), color_hex)
    pBdr.append(bottom)
    pPr.append(pBdr)


def _add_heading(doc: Document, text: str, level: int = 1):
    para = doc.add_paragraph()
    para.paragraph_format.space_before = Pt(12 if level == 1 else 8)
    para.paragraph_format.space_after  = Pt(4)
    run = para.add_run(text)
    run.bold = True
    if level == 1:
        run.font.size = Pt(14)
        r, g, b = int(COLOR["brand_dark"][0:2], 16), int(COLOR["brand_dark"][2:4], 16), int(COLOR["brand_dark"][4:6], 16)
    else:
        run.font.size = Pt(12)
        r, g, b = int(COLOR["brand_mid"][0:2], 16), int(COLOR["brand_mid"][2:4], 16), int(COLOR["brand_mid"][4:6], 16)
    run.font.color.rgb = RGBColor(r, g, b)
    _add_border_line(doc, COLOR["brand_dark"] if level == 1 else COLOR["brand_mid"])
    return para


def _add_image(doc: Document, img_data: bytes, caption: str, width_in: float = 4.0):
    try:
        doc.add_picture(io.BytesIO(img_data), width=Inches(width_in))
        cap = doc.add_paragraph(caption)
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in cap.runs:
            run.italic = True
            run.font.size = Pt(9)
            run.font.color.rgb = RGBColor(0x70, 0x70, 0x70)
    except Exception as e:
        doc.add_paragraph(f"[Image not available — {caption}]")


# ── Main builder ───────────────────────────────────────────────────────────────

def build_report(ddr: dict,
                 inspection_images: list,
                 thermal_images: list,
                 output_path: str = "DDR_Report.docx"):
    """
    Build the Word DDR document from structured data + extracted images.

    Args:
        ddr:                Structured dict returned by ai_engine.generate_ddr()
        inspection_images:  List of image dicts from pdf_parser (inspection PDF)
        thermal_images:     List of image dicts from pdf_parser (thermal PDF)
        output_path:        Where to save the .docx file
    """
    doc = Document()

    # Page margins — 1 inch all sides
    for section in doc.sections:
        section.top_margin    = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin   = Inches(1.2)
        section.right_margin  = Inches(1.2)

    # ── Cover Title ────────────────────────────────────────────────────────────
    title_para = doc.add_paragraph()
    title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    t_run = title_para.add_run("DETAILED DIAGNOSTIC REPORT")
    t_run.bold = True
    t_run.font.size = Pt(22)
    t_run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)

    sub_para = doc.add_paragraph()
    sub_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    s_run = sub_para.add_run("UrbanRoof Private Limited  |  Property Health Assessment")
    s_run.font.size = Pt(11)
    s_run.font.color.rgb = RGBColor(0x40, 0x40, 0x40)

    doc.add_paragraph()

    # ── Section 1: Property Information ───────────────────────────────────────
    _add_heading(doc, "1.  Property Information")
    info = ddr.get("property_info", {})

    rows = [
        ("Property Address",  info.get("address",          "Not Available")),
        ("Inspection Date",   info.get("inspection_date",  "Not Available")),
        ("Inspected By",      info.get("inspector_name",   "Not Available")),
        ("Property Type",     info.get("property_type",    "Not Available")),
        ("Floor / Unit",      info.get("floor",            "Not Available")),
        ("Building Age",      info.get("building_age",     "Not Available")),
        ("Report Reference",  info.get("report_reference", "Not Available")),
    ]

    tbl = doc.add_table(rows=len(rows), cols=2)
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.LEFT

    for i, (label, value) in enumerate(rows):
        row = tbl.rows[i]
        _set_cell_bg(row.cells[0], COLOR["brand_xlight"])
        _set_cell_bg(row.cells[1], COLOR["white"])
        _cell_para(row.cells[0], label, bold=True, size_pt=10)
        _cell_para(row.cells[1], value, bold=False, size_pt=10)

    doc.add_paragraph()

    # ── Section 2: Property Issue Summary ─────────────────────────────────────
    _add_heading(doc, "2.  Property Issue Summary")
    summary = doc.add_paragraph(ddr.get("property_issue_summary", "Not Available"))
    summary.paragraph_format.space_after = Pt(8)

    # ── Section 3: Area-wise Observations ─────────────────────────────────────
    _add_heading(doc, "3.  Area-wise Observations")
    areas = ddr.get("area_wise_observations", [])

    insp_imgs = list(inspection_images)   # copy so we can pop

    for idx, area in enumerate(areas):
        area_name = area.get("area_name", f"Area {idx + 1}")
        _add_heading(doc, f"  3.{idx + 1}  {area_name}", level=2)

        rows_data = [
            ("Issue Observed (What was found)",    area.get("negative_side",   "Not Available")),
            ("Source of Issue (Where from)",        area.get("positive_side",   "Not Available")),
            ("Thermal Finding",                     area.get("thermal_finding", "Not Available")),
            ("Severity",                            area.get("severity",        "Not Available")),
            ("Referenced Images in Report",         area.get("image_refs",      "Not Available")),
        ]

        tbl = doc.add_table(rows=len(rows_data), cols=2)
        tbl.style = "Table Grid"

        for i, (label, value) in enumerate(rows_data):
            row = tbl.rows[i]
            _set_cell_bg(row.cells[0], COLOR["brand_xlight"])
            _cell_para(row.cells[0], label, bold=True, size_pt=10)

            # Color severity cell
            sev_key = str(value).lower()
            if label == "Severity" and sev_key in SEVERITY_COLORS:
                _set_cell_bg(row.cells[1], SEVERITY_COLORS[sev_key])
                _cell_para(row.cells[1], value, bold=True, size_pt=10)
            else:
                _set_cell_bg(row.cells[1], COLOR["white"])
                _cell_para(row.cells[1], value, bold=False, size_pt=10)

        doc.add_paragraph()

        # Attach one inspection image per area if available
        if insp_imgs:
            img = insp_imgs.pop(0)
            _add_image(
                doc,
                img["data"],
                f"Fig {idx + 1}: Visual observation — {area_name}  (Source: Inspection Report, {img['label']})",
                width_in=4.0
            )
            doc.add_paragraph()

    # ── Section 4: Probable Root Cause ────────────────────────────────────────
    _add_heading(doc, "4.  Probable Root Cause")
    doc.add_paragraph(ddr.get("probable_root_cause", "Not Available"))
    doc.add_paragraph()

    # ── Section 5: Severity Assessment ────────────────────────────────────────
    _add_heading(doc, "5.  Severity Assessment")

    sev_data = ddr.get("severity_assessment", {})
    overall  = sev_data.get("overall",    "Not Available")
    reasoning = sev_data.get("reasoning", "Not Available")

    overall_para = doc.add_paragraph()
    run1 = overall_para.add_run("Overall Severity:  ")
    run1.bold = True
    run1.font.size = Pt(11)
    run2 = overall_para.add_run(overall.upper())
    run2.bold = True
    run2.font.size = Pt(11)
    sev_key = overall.lower()
    colors = {"high": RGBColor(0xC0, 0x00, 0x00), "medium": RGBColor(0xFF, 0x8C, 0x00), "low": RGBColor(0x37, 0x86, 0x10)}
    run2.font.color.rgb = colors.get(sev_key, RGBColor(0x00, 0x00, 0x00))

    doc.add_paragraph(reasoning)

    breakdown = sev_data.get("breakdown", [])
    if breakdown:
        tbl = doc.add_table(rows=1 + len(breakdown), cols=3)
        tbl.style = "Table Grid"

        # Header row
        headers = ["Area", "Severity Level", "Reason"]
        for i, h in enumerate(headers):
            _set_cell_bg(tbl.rows[0].cells[i], COLOR["brand_dark"])
            _cell_para(tbl.rows[0].cells[i], h, bold=True, size_pt=10, color_hex=COLOR["header_text"])

        for j, item in enumerate(breakdown, start=1):
            row  = tbl.rows[j]
            sev  = item.get("level", "").lower()
            bg   = SEVERITY_COLORS.get(sev, COLOR["white"])
            for k in range(3):
                _set_cell_bg(row.cells[k], bg)
            _cell_para(row.cells[0], item.get("area",   ""), size_pt=10)
            _cell_para(row.cells[1], item.get("level",  ""), bold=True, size_pt=10)
            _cell_para(row.cells[2], item.get("reason", ""), size_pt=10)

    doc.add_paragraph()

    # ── Section 6: Recommended Actions ────────────────────────────────────────
    _add_heading(doc, "6.  Recommended Actions")

    actions = ddr.get("recommended_actions", [])
    if actions:
        for i, action in enumerate(actions, start=1):
            title_para = doc.add_paragraph()
            title_para.paragraph_format.space_before = Pt(6)

            num_run = title_para.add_run(f"{i}.  ")
            num_run.bold = True
            num_run.font.size = Pt(11)

            act_run = title_para.add_run(action.get("action", "Action"))
            act_run.bold = True
            act_run.font.size = Pt(11)

            # Priority badge
            priority = action.get("priority", "Short-term")
            badge_run = title_para.add_run(f"   [{priority}]")
            badge_run.bold = True
            badge_run.font.size = Pt(10)
            pri_colors = {
                "immediate":  RGBColor(0xC0, 0x00, 0x00),
                "short-term": RGBColor(0xFF, 0x8C, 0x00),
                "long-term":  RGBColor(0x37, 0x86, 0x10),
            }
            badge_run.font.color.rgb = pri_colors.get(priority.lower(), RGBColor(0x00, 0x00, 0x00))

            # Area tag
            area_tag = doc.add_paragraph(f"Area: {action.get('area', 'General')}")
            area_tag.paragraph_format.left_indent = Inches(0.3)
            for run in area_tag.runs:
                run.italic = True
                run.font.size = Pt(9)
                run.font.color.rgb = RGBColor(0x50, 0x50, 0x50)

            detail_para = doc.add_paragraph(action.get("details", "Not Available"))
            detail_para.paragraph_format.left_indent = Inches(0.3)
            detail_para.paragraph_format.space_after  = Pt(6)
            for run in detail_para.runs:
                run.font.size = Pt(10)
    else:
        doc.add_paragraph("Not Available")

    doc.add_paragraph()

    # ── Section 7: Additional Notes ───────────────────────────────────────────
    _add_heading(doc, "7.  Additional Notes")
    doc.add_paragraph(ddr.get("additional_notes", "Not Available"))
    doc.add_paragraph()

    # ── Section 8: Missing / Unclear Information ───────────────────────────────
    _add_heading(doc, "8.  Missing or Unclear Information")
    missing_para = doc.add_paragraph(ddr.get("missing_or_unclear_info", "Not Available"))
    for run in missing_para.runs:
        run.font.color.rgb = RGBColor(0x70, 0x30, 0x30)
    doc.add_paragraph()

    # ── Appendix: Thermal Images ───────────────────────────────────────────────
    if thermal_images:
        _add_heading(doc, "Appendix A:  Thermal Reference Images")
        note = doc.add_paragraph(
            "Thermal images extracted from the Thermal Report. "
            "Cool/blue areas typically indicate moisture or water presence. "
            "Warm/red-yellow areas indicate dry surfaces."
        )
        for run in note.runs:
            run.italic = True
            run.font.size = Pt(10)
        doc.add_paragraph()

        for i, img in enumerate(thermal_images[:10], start=1):
            _add_image(
                doc,
                img["data"],
                f"Thermal Image {i}  —  {img['label']}",
                width_in=4.5
            )
            doc.add_paragraph()

    # Remaining inspection images
    if insp_imgs:
        _add_heading(doc, "Appendix B:  Additional Site Images")
        for i, img in enumerate(insp_imgs[:10], start=1):
            _add_image(
                doc,
                img["data"],
                f"Site Image {i}  —  {img['label']}",
                width_in=4.0
            )
            doc.add_paragraph()

    # ── Disclaimer footer ──────────────────────────────────────────────────────
    doc.add_paragraph()
    disc = doc.add_paragraph(
        "DISCLAIMER: This report is AI-generated based on the provided inspection and thermal data. "
        "It is for informational purposes only and does not constitute a structural or code compliance certificate. "
        "Consult a licensed structural engineer for structural concerns."
    )
    disc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in disc.runs:
        run.italic = True
        run.font.size = Pt(8)
        run.font.color.rgb = RGBColor(0x80, 0x80, 0x80)

    doc.save(output_path)
    return output_path