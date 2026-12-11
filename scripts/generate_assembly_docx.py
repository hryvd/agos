"""Generate polished Word (.docx) Batangan Grid v3.0 3D Parts & Sensor Setup Guide.

Builds `Batangan_Grid_v3_3D_Parts_and_Sensor_Setup_Guide.docx` in A4 Portrait for
phases 1-6 plus an A4 Landscape Appendix containing full-width printable green
perfboard wiring blueprints for Node A (Bundok) and Node B (Kapatagan).

Reads the verified 3D print inventory directly from `3D_PRINT_READY/PRINT_CHECKLIST.md`
so STL filenames, bounding boxes, materials, slicer profiles, and notes stay exact.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT_DOCX = ROOT / "Batangan_Grid_v3_3D_Parts_and_Sensor_Setup_Guide.docx"
CHECKLIST_MD = ROOT / "3D_PRINT_READY" / "PRINT_CHECKLIST.md"

# Palette
C_NAVY = RGBColor(0x0F, 0x17, 0x2A)      # #0F172A
C_TEAL = RGBColor(0x0D, 0x94, 0x88)      # #0D9488
C_OCEAN = RGBColor(0x0F, 0x4C, 0x5C)     # #0F4C5C
C_TEXT = RGBColor(0x1E, 0x29, 0x3B)      # #1E293B
C_MUTED = RGBColor(0x47, 0x55, 0x69)     # #475569
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_WARN_FG = RGBColor(0x92, 0x40, 0x0E)
C_DANGER_FG = RGBColor(0x99, 0x1B, 0x1B)
C_INFO_FG = RGBColor(0x11, 0x5E, 0x59)

HEX_NAVY = "0F172A"
HEX_TEAL = "0D9488"
HEX_BORDER = "CBD5E1"
HEX_ZEBRA = "F8FAFC"
HEX_SUBHDR = "E2E8F0"


# ---------------------------------------------------------------------------
# Low-level XML styling helpers
# ---------------------------------------------------------------------------
def set_cell_shading(cell, hex_color: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for child in list(tcPr):
        if child.tag.endswith("shd"):
            tcPr.remove(child)
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'))


def set_cell_margins(cell, top: int = 65, bottom: int = 65, left: int = 95, right: int = 95) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for child in list(tcPr):
        if child.tag.endswith("tcMar"):
            tcPr.remove(child)
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(table, color: str = HEX_BORDER, sz: str = "4") -> None:
    tblPr = table._tbl.tblPr
    for child in list(tblPr):
        if child.tag.endswith("tblBorders"):
            tblPr.remove(child)
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def set_callout_borders(cell, accent_hex: str, subtle_hex: str = "E2E8F0") -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for child in list(tcPr):
        if child.tag.endswith("tcBorders"):
            tcPr.remove(child)
    tcPr.append(
        parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{subtle_hex}"/>'
            f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="{subtle_hex}"/>'
            f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{subtle_hex}"/>'
            f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{accent_hex}"/>'
            f"</w:tcBorders>"
        )
    )


def set_paragraph_bottom_border(p, hex_color: str = HEX_TEAL, sz: str = "12") -> None:
    pPr = p._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="4" w:color="{hex_color}"/>'
        f"</w:pBdr>"
    )
    pPr.append(pBdr)


def prevent_row_split(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


def set_repeat_header(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))


def append_field(p, field_name: str, font_size_pt: float = 8.0, color: RGBColor = C_MUTED) -> None:
    """Append a dynamic Word XML field such as PAGE or NUMPAGES."""
    for kind, text in (("begin", None), ("instr", f" {field_name} "), ("separate", None), ("end", None)):
        run = p.add_run()
        run.font.name = "Segoe UI"
        run.font.size = Pt(font_size_pt)
        run.font.color.rgb = color
        if kind == "instr":
            instr = OxmlElement("w:instrText")
            instr.set(qn("xml:space"), "preserve")
            instr.text = text
            run._r.append(instr)
        else:
            fld = OxmlElement("w:fldChar")
            fld.set(qn("w:fldCharType"), kind)
            run._r.append(fld)


_RICH_RE = re.compile(r"\*\*(.+?)\*\*|\*([^*\n]+?)\*|`([^`\n]+?)`")
_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")


def add_rich_runs(
    p,
    text: str,
    base_size: float = 9.2,
    base_color: RGBColor = C_TEXT,
    base_bold: bool = False,
    base_italic: bool = False,
    code_color: RGBColor = C_OCEAN,
) -> None:
    """Parse markdown links, **bold**, *italic*, and `code` spans cleanly (with nesting)."""
    clean = _LINK_RE.sub(r"\1", text)
    pos = 0
    for m in _RICH_RE.finditer(clean):
        if m.start() > pos:
            r = p.add_run(clean[pos : m.start()])
            r.bold = base_bold
            r.italic = base_italic
            r.font.name = "Segoe UI"
            r.font.size = Pt(base_size)
            r.font.color.rgb = base_color
        if m.group(1) is not None:
            add_rich_runs(
                p,
                m.group(1),
                base_size=base_size,
                base_color=base_color,
                base_bold=True,
                base_italic=base_italic,
                code_color=code_color,
            )
        elif m.group(2) is not None:
            add_rich_runs(
                p,
                m.group(2),
                base_size=base_size,
                base_color=base_color,
                base_bold=base_bold,
                base_italic=True,
                code_color=code_color,
            )
        elif m.group(3) is not None:
            r = p.add_run(m.group(3))
            r.bold = base_bold
            r.italic = base_italic
            r.font.name = "Consolas"
            r.font.size = Pt(max(base_size - 0.6, 7.3))
            r.font.color.rgb = code_color
        pos = m.end()
    if pos < len(clean):
        r = p.add_run(clean[pos:])
        r.bold = base_bold
        r.italic = base_italic
        r.font.name = "Segoe UI"
        r.font.size = Pt(base_size)
        r.font.color.rgb = base_color


def add_body_p(doc: Document, text: str, space_after: float = 3.5, space_before: float = 0.0, size: float = 9.2) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    add_rich_runs(p, text, base_size=size)


def add_step_item(doc: Document, label: str, text: str, indent_in: float = 0.18, space_after: float = 3.0) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(indent_in)
    p.paragraph_format.first_line_indent = Inches(-0.18)
    p.paragraph_format.space_before = Pt(0.5)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.14
    r_lbl = p.add_run(f"{label} ")
    r_lbl.bold = True
    r_lbl.font.name = "Segoe UI"
    r_lbl.font.size = Pt(9.1)
    r_lbl.font.color.rgb = C_OCEAN
    add_rich_runs(p, text, base_size=9.1)


def add_section_heading(doc: Document, phase_kicker: str, title: str, page_break: bool = True) -> None:
    if page_break:
        doc.add_page_break()
    p_kick = doc.add_paragraph()
    p_kick.paragraph_format.space_before = Pt(0)
    p_kick.paragraph_format.space_after = Pt(1)
    p_kick.paragraph_format.keep_with_next = True
    rk = p_kick.add_run(phase_kicker.upper())
    rk.bold = True
    rk.font.name = "Segoe UI"
    rk.font.size = Pt(8.5)
    rk.font.color.rgb = C_TEAL

    p_h1 = doc.add_paragraph()
    p_h1.paragraph_format.space_before = Pt(0)
    p_h1.paragraph_format.space_after = Pt(6)
    p_h1.paragraph_format.keep_with_next = True
    rh = p_h1.add_run(title)
    rh.bold = True
    rh.font.name = "Segoe UI"
    rh.font.size = Pt(14.5)
    rh.font.color.rgb = C_NAVY
    set_paragraph_bottom_border(p_h1, HEX_TEAL, sz="12")


def add_h2(doc: Document, title: str, space_before: float = 7.0) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(2.5)
    p.paragraph_format.keep_with_next = True
    add_rich_runs(p, title, base_size=10.8, base_color=C_OCEAN, base_bold=True, code_color=C_NAVY)


def add_callout(doc: Document, title: str, body_lines: list[str], kind: str = "info", width_in: float = 6.87) -> None:
    styles = {
        "info": ("F0FDFA", "0D9488", C_INFO_FG),
        "warn": ("FFFBEB", "D97706", C_WARN_FG),
        "danger": ("FEF2F2", "DC2626", C_DANGER_FG),
    }
    bg, accent, title_col = styles[kind]
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    cell = tbl.cell(0, 0)
    cell.width = Inches(width_in)
    prevent_row_split(tbl.rows[0])
    set_cell_shading(cell, bg)
    set_callout_borders(cell, accent)
    set_cell_margins(cell, top=85, bottom=85, left=130, right=115)

    p0 = cell.paragraphs[0]
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(2.5)
    p0.paragraph_format.keep_with_next = True
    rt = p0.add_run(title)
    rt.bold = True
    rt.font.name = "Segoe UI"
    rt.font.size = Pt(9.3)
    rt.font.color.rgb = title_col

    for idx, line in enumerate(body_lines):
        p = cell.add_paragraph()
        p.paragraph_format.space_before = Pt(0.5)
        p.paragraph_format.space_after = Pt(0 if idx == len(body_lines) - 1 else 2)
        p.paragraph_format.line_spacing = 1.13
        add_rich_runs(p, line, base_size=8.8)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(3.5)


def add_figure(
    doc: Document,
    rel_path: str,
    caption: str,
    max_w_in: float = 6.55,
    max_h_in: float = 3.9,
) -> None:
    img_path = ROOT / rel_path
    if not img_path.is_file():
        raise FileNotFoundError(f"Missing image asset: {img_path}")
    with Image.open(img_path) as im:
        w_px, h_px = im.size
    ratio = w_px / h_px
    target_w = max_w_in
    target_h = target_w / ratio
    if target_h > max_h_in:
        target_h = max_h_in
        target_w = target_h * ratio

    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(3)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Inches(target_w))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(5)
    rc = p_cap.add_run(caption)
    rc.italic = True
    rc.font.name = "Segoe UI"
    rc.font.size = Pt(8.2)
    rc.font.color.rgb = C_MUTED


def add_styled_table(
    doc: Document,
    headers: list[str],
    rows: list[list[str]],
    col_widths_in: list[float],
    font_size: float = 8.2,
    center_cols: set[int] | None = None,
) -> None:
    center_cols = center_cols or set()
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl, HEX_BORDER, sz="4")

    hdr_row = tbl.rows[0]
    set_repeat_header(hdr_row)
    prevent_row_split(hdr_row)
    for c_idx, title in enumerate(headers):
        cell = hdr_row.cells[c_idx]
        cell.width = Inches(col_widths_in[c_idx])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(cell, HEX_NAVY)
        set_cell_margins(cell, top=65, bottom=65, left=80, right=80)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        if c_idx in center_cols:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_rich_runs(
            p,
            title,
            base_size=font_size,
            base_color=C_WHITE,
            base_bold=True,
            code_color=RGBColor(0xA7, 0xF3, 0xD0),
        )

    for r_idx, row_vals in enumerate(rows):
        row = tbl.rows[r_idx + 1]
        prevent_row_split(row)
        bg = HEX_ZEBRA if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_vals):
            cell = row.cells[c_idx]
            cell.width = Inches(col_widths_in[c_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_shading(cell, bg)
            set_cell_margins(cell, top=52, bottom=52, left=75, right=75)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.08
            if c_idx in center_cols:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_rich_runs(p, val, base_size=font_size)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def configure_header_footer(section, usable_width_in: float, first_page_diff: bool = False) -> None:
    section.different_first_page_header_footer = first_page_diff

    hdr = section.header
    hdr.is_linked_to_previous = False
    ph = hdr.paragraphs[0]
    ph.paragraph_format.space_before = Pt(0)
    ph.paragraph_format.space_after = Pt(3)
    ph.paragraph_format.tab_stops.add_tab_stop(Inches(usable_width_in), WD_TAB_ALIGNMENT.RIGHT)
    rh1 = ph.add_run("BATANGAN GRID v3.0  ·  3D PARTS ASSEMBLY & SENSOR SETUP MANUAL")
    rh1.bold = True
    rh1.font.name = "Segoe UI"
    rh1.font.size = Pt(7.8)
    rh1.font.color.rgb = C_TEAL
    rh2 = ph.add_run("\tBundok + Kapatagan Hardware Manual")
    rh2.font.name = "Segoe UI"
    rh2.font.size = Pt(7.8)
    rh2.font.color.rgb = C_MUTED
    set_paragraph_bottom_border(ph, "CBD5E1", sz="4")

    ftr = section.footer
    ftr.is_linked_to_previous = False
    pf = ftr.paragraphs[0]
    pf.paragraph_format.space_before = Pt(3)
    pf.paragraph_format.space_after = Pt(0)
    pf.paragraph_format.tab_stops.add_tab_stop(Inches(usable_width_in), WD_TAB_ALIGNMENT.RIGHT)
    rf1 = pf.add_run("Node A (Bundok) & Node B (Kapatagan)  ·  38-Pin ESP32 (Option A) & Standalone ESP32-CAM (Option B)\tPage ")
    rf1.font.name = "Segoe UI"
    rf1.font.size = Pt(7.8)
    rf1.font.color.rgb = C_MUTED
    append_field(pf, "PAGE", 7.8, C_MUTED)
    rf2 = pf.add_run(" of ")
    rf2.font.name = "Segoe UI"
    rf2.font.size = Pt(7.8)
    rf2.font.color.rgb = C_MUTED
    append_field(pf, "NUMPAGES", 7.8, C_MUTED)


# ---------------------------------------------------------------------------
# Parse verified print inventory directly from PRINT_CHECKLIST.md
# ---------------------------------------------------------------------------
def parse_print_checklist() -> dict[str, list[list[str]]]:
    """Return folder_num ('01'..'05') -> rows [box, file, node, dims, settings, notes]."""
    text = CHECKLIST_MD.read_text(encoding="utf-8")
    sections: dict[str, list[list[str]]] = {}
    current_key = ""
    for line in text.splitlines():
        m_sec = re.match(r"^##\s+Folder\s+(0[1-5])\b", line)
        if m_sec:
            current_key = m_sec.group(1)
            sections[current_key] = []
            continue
        if current_key and line.startswith("| [ ] |"):
            parts = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(parts) >= 7:
                # Extract clean filename from [`name.stl`](...)
                m_file = re.search(r"\[`([^`]+)`\]", parts[1])
                fname = m_file.group(1) if m_file else parts[1]
                node = parts[2]
                dims = parts[3].replace("`", "")
                settings = parts[5].replace(" · ", "\n").replace("Sup: ", "Sup:")
                notes = parts[6]
                sections[current_key].append(["☐", f"`{fname}`", node, f"`{dims}`", settings, notes])
    return sections


# ---------------------------------------------------------------------------
# Document Assembly
# ---------------------------------------------------------------------------
def build_document() -> Path:
    doc = Document()

    # Configure base style
    normal = doc.styles["Normal"]
    normal.font.name = "Segoe UI"
    normal.font.size = Pt(9.2)
    normal.font.color.rgb = C_TEXT

    # Section 1: A4 Portrait
    sec1 = doc.sections[0]
    sec1.orientation = WD_ORIENT.PORTRAIT
    sec1.page_width = Inches(8.27)
    sec1.page_height = Inches(11.69)
    sec1.top_margin = Inches(0.65)
    sec1.bottom_margin = Inches(0.65)
    sec1.left_margin = Inches(0.70)
    sec1.right_margin = Inches(0.70)
    PORTRAIT_W = 8.27 - 1.40  # 6.87 in
    configure_header_footer(sec1, PORTRAIT_W, first_page_diff=True)

    # =========================================================================
    # COVER PAGE
    # =========================================================================
    banner = doc.add_table(rows=1, cols=1)
    banner.alignment = WD_TABLE_ALIGNMENT.CENTER
    banner.autofit = False
    bcell = banner.cell(0, 0)
    bcell.width = Inches(PORTRAIT_W)
    set_cell_shading(bcell, HEX_NAVY)
    set_callout_borders(bcell, HEX_TEAL, subtle_hex=HEX_NAVY)
    set_cell_margins(bcell, top=140, bottom=140, left=160, right=160)

    bp0 = bcell.paragraphs[0]
    bp0.paragraph_format.space_before = Pt(0)
    bp0.paragraph_format.space_after = Pt(4)
    r0 = bp0.add_run("BATANGAN GRID · VERSION 3.0 · HARDWARE WORKBENCH MANUAL")
    r0.bold = True
    r0.font.name = "Segoe UI"
    r0.font.size = Pt(9.0)
    r0.font.color.rgb = RGBColor(0x5E, 0xEA, 0xD4)  # mint teal

    bp1 = bcell.add_paragraph()
    bp1.paragraph_format.space_before = Pt(0)
    bp1.paragraph_format.space_after = Pt(5)
    r1 = bp1.add_run("Step-by-Step 3D Parts Assembly & Sensor Setup Guide")
    r1.bold = True
    r1.font.name = "Segoe UI"
    r1.font.size = Pt(20.0)
    r1.font.color.rgb = C_WHITE

    bp2 = bcell.add_paragraph()
    bp2.paragraph_format.space_before = Pt(0)
    bp2.paragraph_format.space_after = Pt(0)
    r2 = bp2.add_run(
        "Node A (Bundok) & Node B (Kapatagan)  ·  33 Watertight 3D STLs + 4 Optical Templates  ·  "
        "Dual 158 × 90 × 60 mm IP65 Enclosures  ·  38-Pin ESP32 Green Perfboards (Option A) & Standalone ESP32-CAM (Option B)"
    )
    r2.font.name = "Segoe UI"
    r2.font.size = Pt(9.2)
    r2.font.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)

    add_figure(
        doc,
        "docs/images/batangan_grid_duo_hero.png",
        "Figure 0.1 — Batangan Grid v3.0 Dual-Node System: Bundok (upland weather & AC bench monitor) and Kapatagan (rain, river column & camera monitor).",
        max_w_in=6.45,
        max_h_in=3.85,
    )

    add_styled_table(
        doc,
        ["Specification", "Batangan Grid v3.0 Build Target"],
        [
            ["**3D Print Pack (`3D_PRINT_READY/`)**", "**33 watertight STLs** (incl. duplicates: `2×` trays, `2×` screw plug plates, `2×` TPU gaskets, `3×` cups) + **4 optical 1:1 templates** (`~1,611.6 cm³` total)"],
            ["**Mechanical Bearing Standard**", "**`4×` `3 × 8 × 4 mm` (`693ZZ` / `MR83ZZ`) miniature bearings** on `M3` stainless shafts (`Ø8.04 mm` CAD pockets — **NOT `608ZZ`**!)"],
            ["**Unified Sensor Architecture**", "`7× TCRT5000 / HW-201` IR proximity modules (100% magnet/reed-free) + **Dual Bosch `BMP280`** (`0x76`, Chip ID `0x58`) + `AJ-SR04M / JSN-SR04T`"],
            ["**Electronics Support**", "**Option A:** `2× 38-Pin ESP32` on green `7 × 9 cm` perfboards + 2-wire switched `ESP32-CAM`  |  **Option B:** Single standalone `ESP32-CAM` + `AJ-SR04M`"],
            ["**Companion Project Docs**", "`PRINT_CHECKLIST.md` · `PERFBOARD_WIRING_GUIDE.md` · `final_all_2_green_pcbs.png` · `firmware/README.md` · `BATANGAN_GRID_MASTER_REFERENCE.md`"],
        ],
        [2.10, 4.77],
        font_size=8.3,
    )

    add_callout(
        doc,
        "CRITICAL HARDWARE CHECK BEFORE BUYING PARTS — USE 3 × 8 × 4 mm BEARINGS (NOT 608ZZ!)",
        [
            "Direct CAD measurements in `scripts/generate_3d_models.py` show **`Ø8.04 mm` bearing bores** paired with **`M3` stainless steel axles** inside `bundok_wind_bar_bottom.stl` and `bundok_wind_bar_top.stl`.",
            "Purchase **`4×` `3 × 8 × 4 mm` (`693ZZ` / `MR83ZZ`) miniature ball bearings**. Standard `608ZZ` (`8 × 22 × 7 mm`) skate bearings will **not** fit.",
        ],
        kind="warn",
        width_in=PORTRAIT_W,
    )

    # =========================================================================
    # PHASE 1 — PRE-BUILD HARDWARE, FASTENERS & SENSORS CHECKLIST
    # =========================================================================
    add_section_heading(doc, "Phase 1 · Procurement & Parts Verification", "Pre-Build Hardware, Fasteners & Sensors Checklist", page_break=True)

    add_body_p(
        doc,
        "Gather all non-printable electronics, fasteners, seals, and tubes before slicing or assembling parts so heat-set inserts, miniature bearings, and optical modules can be test-fitted immediately after printing.",
    )

    add_figure(
        doc,
        "docs/images/perfboard/perfboard_parts_visual_guide.png",
        "Figure 1.1 — Complete non-printable electronics, resistors, capacitors, high-side load switch, and JST-XH perfboard components.",
        max_w_in=6.55,
        max_h_in=3.45,
    )

    add_styled_table(
        doc,
        ["Done", "Subsystem / Item", "Exact Specification", "Qty", "Where Used"],
        [
            ["☐", "**Enclosures**", "`158 × 90 × 60 mm` (`R = 6 mm`) IP65 ABS junction boxes *(owned)*", "**2**", "Base housings (`146 × 78 mm` lid screws)"],
            ["☐", "**Wind Bearings**", "**`3 × 8 × 4 mm` (`693ZZ` / `MR83ZZ`)** + `M3` stainless shafts + locknuts", "**4 brg / 2 ax**", "Bundok wind vane & anemometer pods"],
            ["☐", "**Bucket Axle**", "`M3` stainless steel axle screw/pin + locknut", "**1**", "Pivot across `kapatagan_orig_tipping_bucket_legs`"],
            ["☐", "**M3 Hardware**", "`M3` brass heat-set inserts + `M3 × 5 mm` spacers + `M3 × 8/10 mm` screws", "**1 pack**", "Trays (`88×58 mm`), Bundok mast (`Ø32`), Kapatagan shelf"],
            ["☐", "**Window & Glue**", "`78 × 46 × 2 mm` clear acrylic sheet + neutral-cure silicone/epoxy", "**1 + tube**", "Kapatagan front window & dry cable seals"],
            ["☐", "**River Column**", "`Ø75 mm` OD × `~450 mm` clear tube + `cm` scale strip + optional drain tap", "**1 set**", "Seats into `Ø75.6 mm` socket of `kapatagan_river_eye_dock`"],
            ["☐", "**IR Baffle Paint**", "Matte-black acrylic paint *(or matte-black vinyl tape)*", "**1**", "Darkens inside of white Bundok wind pods"],
            ["☐", "**`12 V AC` Panel**", "Sealed `12 V AC` adapter + `Ø12.2` jack + `Ø7.2` `10 kΩ` pot + `Ø6.2` toggle", "**1 set**", "Bundok `bundok_kuryente_side_panel.stl` (`Y = -20, 0, +20`)"],
            ["☐", "**IR Prox Sensor**", "`TCRT5000 / HW-201 / FC-51` (`32 × 14 × 8 mm`) optical reflective boards", "**7**", "`5×` Bundok wind (`4` vane + `1` speed) + `2×` Kapatagan bucket"],
            ["☐", "**Barometers**", "Bosch **`BMP280`** breakouts (`I²C 0x76`, Chip ID **`0x58`** — not BMP180)", "**2** *(1 Opt B)*", "Bundok tower (`J5`) + Kapatagan louver bay (`J5`)"],
            ["☐", "**Bundok Sensors**", "`BH1750` (`0x23`) + `DHT22` (`AM2302`) + `MQ135` + `ZMPT101B`", "**1 each**", "Climate pods & tray right-front bay"],
            ["☐", "**River & Cam**", "`AJ-SR04M` or `JSN-SR04T` (`Ø22 mm` transducer) + `AI-Thinker ESP32-CAM`", "**1 each**", "Ilog top cap (`Ø22.4 mm`) + Eye cam pod (`OV2640`)"],
            ["☐", "**Perfboard Kit**", "`2× 38-Pin ESP32` *(1 MCU Opt B)* + `2× 7×9 cm` perfboards + UPS/18650/R/C", "**2 sets**", "See `PERFBOARD_WIRING_GUIDE.md` & Appendix A1/A2"],
        ],
        [0.42, 1.15, 2.75, 0.72, 1.83],
        font_size=7.9,
        center_cols={0, 3},
    )

    add_callout(
        doc,
        "BENCH SAFETY RULE — KURYENTE USES ISOLATED 12 V AC ONLY (NEVER MAINS!)",
        [
            "Never connect `120 V` or `230 V` household AC mains to the 3D-printed side panel or box. Use **only a sealed plug-in `12 V AC` wall transformer** (verify AC output with a multimeter, not DC) wired to `bundok_kuryente_side_panel.stl`.",
        ],
        kind="danger",
        width_in=PORTRAIT_W,
    )

    # =========================================================================
    # PHASE 2 — STEP-BY-STEP 3D PRINTING & POST-PROCESSING
    # =========================================================================
    add_section_heading(doc, "Phase 2 · 3D Printing & Bench Prep", "Step-by-Step 3D Printing (33 STLs + 4 Optical Templates)", page_break=True)

    add_body_p(
        doc,
        "Every STL inside `3D_PRINT_READY/` is watertight-verified and pre-duplicated (no manual slicer cloning required). Always slice at **100% scale** (`0` XY scaling) and batch parts strictly by their 5 material folders below.",
    )

    add_figure(
        doc,
        "docs/images/whole_setup_gallery.png",
        "Figure 2.1 — Multi-angle studio gallery of all 33 printed components mated onto both 158 × 90 × 60 mm IP65 junction boxes.",
        max_w_in=6.45,
        max_h_in=3.15,
    )

    parsed = parse_print_checklist()

    add_h2(doc, "Step 2.1 — Folder 01: Structural White PETG / ASA (23 STLs)")
    add_body_p(
        doc,
        "Slice in UV-stabilized White PETG (`240 °C` / `80 °C` bed) or ASA. Use **Buildplate-Only** supports where flagged — **zero internal supports** inside `kapatagan_orig_funnel.stl`, louver cavities, or tiny wire tunnels. Print `kapatagan_tipping_bucket_prox_MATTE_WHITE.stl` in **Matte White** for reliable `940 nm` IR reflection, and keep all `3×` anemometer cups identically oriented for balance.",
        space_after=2.5,
    )
    add_styled_table(
        doc,
        ["Done", "STL Filename", "Node", "Size (L×W×H mm)", "Profile", "Key Print & Fit Notes"],
        parsed["01"],
        [0.46, 2.16, 0.84, 0.96, 1.12, 1.33],
        font_size=6.6,
        center_cols={0, 3},
    )

    add_h2(doc, "Step 2.2 – 2.5 — Specialty Filaments & Optical Discs (10 STLs + 4 Templates)")
    specialty_rows = parsed["02"] + parsed["03"] + parsed["04"] + parsed["05"]
    add_styled_table(
        doc,
        ["Done", "STL Filename", "Node / Folder", "Size (L×W×H mm)", "Profile", "Critical Print Instructions"],
        specialty_rows,
        [0.46, 2.16, 0.84, 0.96, 1.12, 1.33],
        font_size=6.6,
        center_cols={0, 3},
    )

    add_callout(
        doc,
        "Step 2.5 Optical Disc Choice — Method A (M600 Print) vs Method B (1:1 Matte Sticker)",
        [
            "**Gray-Code Vane Disc (`Ø70.0 mm`):** Either print `bundok_gray_code_disc_2color_SWAP_AT_0p8mm.stl` (`0.16 mm` layers, `100%` infill, `M600` filament swap at **`Z = 0.80 mm`**: Matte Black base → Matte White sectors), OR print `gray_code_disc_1to1.svg/.png` at **100% scale (no Fit-to-Page)** on matte vinyl/cardstock and bond flat onto `bundok_vane_gray_disc_hub.stl`.",
            "**Anemometer Speed Disc (`Ø46.0 mm`):** Print `anemo_8stripe_disc_1to1.svg/.png` at **100% scale**, verify `Ø46.0 mm` with calipers, cut neatly, and bond flat onto `bundok_anemo_speed_disc_hub.stl`.",
        ],
        kind="info",
        width_in=PORTRAIT_W,
    )

    add_h2(doc, "Step 2.6 — Post-Print Bench Prep (Finish Before Any Mechanical Fit)")
    add_step_item(doc, "1.", "**Remove supports cleanly:** Strip buildplate supports under Kapatagan's drain apron, window arch, dock bridge, and Bundok's louver overhangs. Clear the `Ø6.4 mm` rear dry conduit bore on Kapatagan and `Ø14 mm` mast bore on Bundok with a twist drill bit by hand if needed.")
    add_step_item(doc, "2.", "**Install `M3` heat-set inserts & test perfboards:** Melt `M3` brass heat-set inserts flush into the 4 PCB standoffs (`88 × 58 mm`) of both `internal_electronics_tray` prints. Test-fit your `7 × 9 cm` perfboards — if the `71.0 mm` tray inner rim is snug, bevel/sand **`~1 mm`** off the 4 corners of the perfboard until it drops flat.")
    add_step_item(doc, "3.", "**Paint Bundok wind pod interiors matte black:** Coat the inner cup wells of `bundok_wind_bar_bottom.stl` and ceiling underside of `bundok_wind_bar_top.stl` with **matte-black acrylic paint** (keep `Ø8.04 mm` bearing pockets completely free of paint!) to eliminate stray `940 nm` IR reflections.")
    add_step_item(doc, "4.", "**Glaze Kapatagan's front viewing window:** Run a continuous thin bead of neutral-cure waterproof silicone around the interior rebate of `kapatagan_enclosure_sleeve_window.stl` (`76 × 44 mm` opening) and press the **`78 × 46 × 2 mm` clear acrylic pane** flat from the inside. Cure fully before mounting.")

    # =========================================================================
    # PHASE 3 — SHARED ENCLOSURE PREP & MANDATORY SAFETY CHECK
    # =========================================================================
    add_section_heading(doc, "Phase 3 · Enclosures & Perfboards", "Shared 158 × 90 × 60 mm Enclosure & Pre-Power Safety Gate", page_break=True)

    add_figure(
        doc,
        "docs/images/junction_box_integration.png",
        "Figure 3.1 — Exploded collar integration: 10 mm overlap skirt, 2.0 mm exposed black TPU lid seal, drop-in tray, and flush corner plugs.",
        max_w_in=6.50,
        max_h_in=2.75,
    )

    add_figure(
        doc,
        "docs/images/perfboard/perfboard_enclosure_fit.png",
        "Figure 3.2 — Physical tray stacking inside the 158 × 90 × 60 mm enclosure (~26 mm spare vertical clearance below lid & TPU seal).",
        max_w_in=6.50,
        max_h_in=3.05,
    )

    add_h2(doc, "Step 3.1 — Solder Perfboards & Pass Pre-Power Safety Gate (BEFORE Inserting ESP32!)")
    add_body_p(
        doc,
        "Build both green `7 × 9 cm` perfboards using `PERFBOARD_WIRING_GUIDE.md` and the full-width **Appendix A1 / A2** blueprints at the end of this document. Then run all 4 multimeter checks **before** plugging either `38-pin ESP32` into its female sockets:",
        space_after=2.5,
    )

    add_figure(
        doc,
        "docs/images/perfboard/perfboard_subcircuits_closeup.png",
        "Figure 3.3 — Critical divider, VBAT, high-side load switch (GPIO25), and 470 µF ESP32-CAM anti-brownout capacitor subcircuits.",
        max_w_in=6.45,
        max_h_in=2.85,
    )

    add_styled_table(
        doc,
        ["Pass", "Multimeter Check", "Target Reading / Polarity", "What It Protects"],
        [
            ["☐", "**Rail Resistance (`Ω`)**", "`> 1 kΩ` across `+5V↔GND`, `+3.3V↔GND`, and `+5V↔+3.3V`", "Prevents immediate dead shorts"],
            ["☐", "**UPS & `470 µF` Cap (`DC V`)**", "`4.9 – 5.1 V` on `+5V Bus`; **`470 µF` white `–` stripe → `GND`**", "Prevents Kapatagan brown-outs & cap venting"],
            ["☐", "**Dividers (`+5V` jumped to sensor input)**", "Bundok **`Pin 4 (VN)` & `Pin 5 (IO34)` = `3.00 V`**; Kapatagan **`Pin 30 (ECHO)` = `3.21 V`**; both **`Pin 3 (VP)` = `2.10 V`** @ `4.2 V`", "Strictly `≤ 3.25 V` — protects non-5V-tolerant `ESP32` pins"],
            ["☐", "**High-Side Switch (`Pin 9 / GPIO25`)**", "`Pin 9` open (`100 kΩ` PD) → **`0.0 V`** out; touch `+3.3V` to `Pin 9` → **`~5.0 V`**", "Guarantees `0 mA` sleep on `MQ135` / `ESP32-CAM`"],
        ],
        [0.42, 1.85, 2.75, 1.85],
        font_size=7.9,
        center_cols={0},
    )

    add_h2(doc, "Step 3.2 — Mount Electronics Trays, Cut Lid Entry & Seat TPU Gaskets")
    add_step_item(doc, "1.", "**Seat ESP32 & fasten perfboard (`USB LEFT / Antenna RIGHT`):** Firmly plug each `38-pin ESP32` into its `2× 19-pin` female headers (`USB` toward left box wall, `WROOM` antenna pointing right into free air). Bolt perfboard onto the `M3 × 5 mm` spacers on `internal_electronics_tray`.")
    add_step_item(doc, "2.", "**Mount battery & right-bay modules:** Snap the protected `18650` holder into the right-rear cradle (`X = +36..+66, Y = +6..+30`). Place the `5 V UPS` and `ZMPT101B` (Bundok) or `AJ-SR04M` driver PCB (Kapatagan) in the right-front bay (`Y = -30..+4`). Route harnesses cleanly through the 3 floor zip-tie slots.")
    add_step_item(doc, "3.", "**Drill safe lid wire pass-throughs:** Cut sensor wire pass-throughs strictly inside the central **`128 × 62 mm`** inner cavity beneath each collar footprint (staying clear of the `4` corner lid screw columns at `±73, ±39 mm`).")
    add_step_item(doc, "4.", "**Fit black TPU gaskets (save corner plugs for last):** Lay `junction_box_lid_gasket_tpu_*.stl` (`2.0 mm` black seam) flat around each lid edge (`Z = 60..62 mm`). Keep `corner_screw_plugs_x4` off until Phase 6 waterproofing passes.")

    # =========================================================================
    # PHASE 4 — NODE A (BUNDOK): 3D ASSEMBLY & SENSOR SETUP
    # =========================================================================
    add_section_heading(doc, "Phase 4 · Node A (Bundok)", "Bundok 3D Assembly & Sensor Setup", page_break=True)

    add_figure(
        doc,
        "docs/images/bundok_3d_assembly.png",
        "Figure 4.1 — Bundok complete architecture: climate collar (BMP280/DHT22 tower, BH1750 shoulder, isolated MQ135 wing), Kuryente 12 V AC side panel, and 5-sensor optical wind crossbar.",
        max_w_in=6.45,
        max_h_in=3.45,
    )

    add_h2(doc, "Step 4.1 — Climate Collar Sensors (`bundok_junction_climate_collar.stl`)")
    add_step_item(doc, "1.", "**Central Louvered Tower (`BMP280` + `DHT22`):** Suspend `BMP280` (`I²C 0x76`) and `DHT22` inside the shaded central `45°` louvered tower without pressing sensor chips directly against plastic. Wire `BMP280` to **`J5 I²C (4P)`** (`Pin 33 / IO21 SDA`, `Pin 36 / IO22 SCL` via `W6/W7`) and `DHT22 DATA` to **`J7`** (`Pin 27 / IO16` via `W8` w/ `10 kΩ` pull-up).")
    add_step_item(doc, "2.", "**Right Shoulder Pod (`BH1750` `0x23`):** Mount `BH1750` face-up under the `Ø16 mm` top window at `X = +48 mm` (seal top opening with clear acrylic/tape), wire in parallel with `BMP280` into **`J5 I²C`** via the internal right channel.")
    add_step_item(doc, "3.", "**Thermally Isolated Left Pod (`MQ135`):** Fit `MQ135` inside the left wing pod (`X = -62 mm`) isolated by the double air-gap bridge so its `~0.8 W` heater never skews `BMP280/DHT22`. Route into **`J8 MQ135 (3P)`** (`VCC → SW_5V / W2`, `GND → GND`, `AO → 10k/15k divider → W4 → Pin 5 / IO34`).")

    add_h2(doc, "Step 4.2 — Kuryente `12 V AC` Bench Panel (`bundok_kuryente_side_panel.stl`)")
    add_step_item(doc, "1.", "**Install panel controls (`12 V AC` ONLY):** Fit the barrel jack (`Ø12.2 mm @ Y = -20 mm`), `10 kΩ` sag/swell pot (`Ø7.2 mm @ Y = 0 mm`), and outage toggle switch (`Ø6.2 mm @ Y = +20 mm`). Wire through `bundok` box right wall (`X = +79 mm`, hidden inside panel seal) to `ZMPT101B` AC screw terminals, then connect `ZMPT101B` output to **`J9`** (`10k/15k` divider → `W5` → `Pin 4 / VN / IO39`).")
    add_step_item(doc, "2.", "**Trim `ZMPT101B` blue pot:** With **`12 V AC` applied ONLY**, adjust the `ZMPT101B` blue trimmer pot while reading Serial/ADC samples until the `60 Hz` sine wave is symmetrical and unclipped (`0–3.00 V` post-divider).")

    add_h2(doc, "Step 4.3 — Optical Wind Crossbar (`7×` Mechanical Parts + `5× TCRT5000`)")
    add_figure(
        doc,
        "docs/images/proximity_sensing_detail.png",
        "Figure 4.2 — Optical sensing geometry: 90°-staggered 4-track Gray-code wind vane (r=13..31 mm), 8-stripe anemometer (r=16 mm), and dry rear dual-proximity rain cartridge.",
        max_w_in=6.55,
        max_h_in=2.35,
    )

    add_step_item(doc, "1.", "**Press `4×` `3 × 8 × 4 mm` bearings:** Seat `2` lower bearings into `bundok_wind_bar_bottom.stl` (`Ø8.04 mm` bores) and `2` upper bearings into `bundok_wind_bar_top.stl`.")
    add_step_item(doc, "2.", "**Insert `5× TCRT5000 / HW-201` modules vertically (IR optics pointing UP):** Tie all `5` `VCC` pins to **`+3.3 V`** *(never `5 V`!)* and all `5` `GND` pins together, bringing `7` wires (`+3.3V`, `GND`, `SPD`, `D0..D3`) through the crossbar conduit and down the collar's `Ø14 mm` mast bore to **`J4 WIND (8P)`**:")

    add_styled_table(
        doc,
        ["Pod & Track", "Slot Radius & Angle", "Jumper / Conditioning", "38-Pin ESP32 Target (`J4`)"],
        [
            ["**Vane (`Ø82 mm`) — `D3` (MSB)**", "`r = 13.0 mm @ 0°` (`+Y`, North notch)", "`W13` (`C25,R18 <-> C10,R8`) w/ `1 kΩ + 10 nF`", "**`Pin 15 (IO13)`**"],
            ["**Vane (`Ø82 mm`) — `D2`**", "`r = 19.0 mm @ 90°` (`+X`)", "`W12` (`C25,R16 <-> C13,R8`) w/ `1 kΩ + 10 nF`", "**`Pin 12 (IO14)`**"],
            ["**Vane (`Ø82 mm`) — `D1`**", "`r = 25.0 mm @ 180°` (`-Y`)", "`W11` (`C25,R14 <-> C14,R8`) w/ `1 kΩ + 10 nF`", "**`Pin 11 (IO27)`**"],
            ["**Vane (`Ø82 mm`) — `D0` (LSB)**", "`r = 31.0 mm @ 270°` (`-X`)", "`W10` (`C25,R12 <-> C15,R8`) w/ `1 kΩ + 10 nF`", "**`Pin 10 (IO26)`**"],
            ["**Anemo (`Ø56 mm`) — `SPD`**", "`r = 16.0 mm @ 0°` (`+Y`, 8 stripes)", "`W9` (`C25,R10 <-> C19,R8`) w/ `1 kΩ + 10 nF`", "**`Pin 6 (IO35)`**"],
        ],
        [1.75, 1.95, 2.02, 1.15],
        font_size=7.8,
        center_cols={3},
    )

    add_step_item(doc, "3.", "**Stack discs, top shroud, couplers & rotors:** Mount the `Ø70 mm` Gray-code disc onto `bundok_vane_gray_disc_hub.stl` (**pattern facing DOWN**) and the `Ø46 mm` 8-stripe sticker onto `bundok_anemo_speed_disc_hub.stl` (**pattern facing DOWN**). Slide both onto the `M3` axles below `Z = 19.5 mm` (**`3.0 mm` optical air gap** above sensors). Fit `bundok_wind_bar_top.stl` cleanly onto the upper `3×8×4` bearings, separate & attach `bundok_rotor_axle_couplers.stl` above the upper bearings, seat `bundok_orig_Vane.stl` (fit `100%` infill `bundok_orig_VaneTip_100pct_INFILL.stl` on its nose and verify level spin) + `bundok_orig_AnemoFlyersMount.stl` (`3×` cups facing the same direction), then bolt the mast stem onto `bundok_junction_climate_collar.stl` using **`4× M3` screws** (`Ø32 mm` circle).")

    add_h2(doc, "Step 4.4 — Tune Wind Trimpots & Close Service Caps")
    add_step_item(doc, "1.", "**Keep `bundok_pod_service_caps.stl` OFF** until tuning finishes so all `5` blue `TCRT5000` pots remain accessible from underneath. Adjust each pot over Black (LED **OFF**) vs White (LED **ON**).")
    add_step_item(doc, "2.", "**Verify Gray code & North alignment:** Rotate slowly through all `16` compass sectors (`0000..1000`); confirm single-bit transitions (`HD = 1`) at every boundary and align the Vane pointer to the `+Y` North notch on `bundok_wind_bar_top.stl` at Sector `0` (`0000`), or zero in software via **`Set north`**. Verify `8 pulses/rev` under bright lamp/daylight, then snap `bundok_pod_service_caps.stl` closed and bond `bundok_nameplate.stl`.")

    # =========================================================================
    # PHASE 5 — NODE B (KAPATAGAN): 3D ASSEMBLY & SENSOR SETUP
    # =========================================================================
    add_section_heading(doc, "Phase 5 · Node B (Kapatagan)", "Kapatagan 3D Assembly & Sensor Setup", page_break=True)

    add_figure(
        doc,
        "docs/images/kapatagan_3d_assembly.png",
        "Figure 5.1 — Kapatagan assembly: louvered BMP280 collar + twin scupper spouts, dry rear dual-proximity tipping bucket, Ø75 mm river tube + AJ-SR04M cap, and hooded ESP32-CAM.",
        max_w_in=6.45,
        max_h_in=3.45,
    )

    add_h2(doc, "Step 5.1 — Drain Collar & Local `BMP280` (`kapatagan_junction_drain_collar.stl`)")
    add_step_item(doc, "1.", "*(Option A `38-pin ESP32` Build — skip on Option B):* Seat the second **`Bosch BMP280` (`0x76`)** inside the left louvered bay (`X = -86 mm`) and route its 4 wires through the internal wall port into **`J5 BMP280`** (`Pin 33 / IO21 SDA`, `Pin 36 / IO22 SCL`). Confirm front (`+Y`) and rear (`-Y`) drain spouts are completely clear of stringing.")

    add_h2(doc, "Step 5.2 — Dry Rear Dual-Proximity Tipping Bucket Assembly")
    add_step_item(doc, "1.", "**Load `2×` `TCRT5000` into black `kapatagan_prox_sensor_cartridge.stl`:** Insert **`PROX_RAIN_L`** (`X = -8.0 mm`) and **`PROX_RAIN_R`** (`X = +8.0 mm`) with IR emitters pointing forward (`+Y`) out the two rectangular apertures beneath the splash hood. Feed wires down the enclosed left conduit leg (`X = -28, Y = -24`) into the junction box and bolt the cartridge foot flat onto the dry rear collar shelf using **`2× M3` screws** at `X = ±26.0 mm`.")
    add_step_item(doc, "2.", "**Mount yoke legs & Matte-White bucket:** Seat `kapatagan_orig_tipping_bucket_legs.stl` into the center `100.4 × 33.4 mm` `legs_cradle` pocket. Place **`kapatagan_tipping_bucket_prox_MATTE_WHITE.stl`** with its `11 × 18 mm` matte-white blade facing **rear (`-Y`)** toward the cartridge (`~3.3 mm` gap) and pass the **`M3` stainless pivot axle** through. Confirm free, frictionless rocking across `±6.0°`.")
    add_step_item(doc, "3.", "**Tune trimpots BEFORE putting the sleeve on:** Power `+3.3 V` and tune both pots while rocking the bucket by hand until: **Left Rest (`-6°`)** reads `L = ON (1), R = OFF (0)`; **Level (`0°`)** reads `L = OFF (0), R = OFF (0)`; **Right Rest (`+6°`)** reads `L = OFF (0), R = ON (1)`. Never leave `(1, 1)`. Dab silicone inside the `X = -28, Y = -24` dry wire bore.")

    add_h2(doc, "Step 5.3 — Glazed Viewing Sleeve, `82.17 cm²` Funnel & Debris Screen")
    add_step_item(doc, "1.", "Press the silicone-glazed `kapatagan_enclosure_sleeve_window.stl` firmly into the collar's **`140.6 × 73.4 mm`** groove (`+Y` window facing front). Seat `kapatagan_orig_funnel.stl` (`140 × 72.8 mm`, exact `82.17 cm²` catch area = `0.20 mm / 1.64 mL` per tip) flush onto the top rim, drop `kapatagan_funnel_debris_screen.stl` into the throat, and bond `kapatagan_nameplate.stl`.")

    add_h2(doc, "Step 5.4 — Ilog River Column (`AJ-SR04M / JSN-SR04T`) & Eye `ESP32-CAM`")
    add_step_item(doc, "1.", "**Assemble `Ø75 mm` River Column:** Clip/bolt `kapatagan_river_eye_dock.stl` onto the right bottom wall (`X = +79 mm`) of Kapatagan's junction box. Apply a printed `cm` scale strip down the `Ø75 × 450 mm` clear tube facing forward (`-Y`) toward the camera pedestal, drill an **`18 cm` height overflow safety hole** (enforcing the `20–25 cm` top blind zone), align any drain tap with the dock notch, and seat the tube into the `Ø75.6 mm` socket.")
    add_step_item(doc, "2.", "**Fit ultrasonic transducer (`kapatagan_ilog_ultrasonic_cap.stl`):** Press the `Ø22 mm` waterproof `AJ-SR04M / JSN-SR04T` head into the `Ø22.4 mm` bore pointing straight down, pass the cable through the `6 mm` side slot to its driver PCB inside the tray right-front bay (**verify `R19` pad is empty / open** for standard Mode 0), and cap the `Ø75 mm` tube.")
    add_step_item(doc, "3.", "**Seat flashed `AI-Thinker ESP32-CAM` (`kapatagan_eye_cam_pod.stl`):** Flash firmware FIRST (`ESP32-CAM-MB` or FTDI), slide board into `kapatagan_eye_cam_pod.stl` (`OV2640` lens centered in `Ø9.6 mm` cutout, Flash LED completely enclosed & disabled), press the bottom pin into the pedestal (`Y = -150 mm`), and aim strictly at the river `cm` scale strip.")

    add_h2(doc, "Step 5.5 — Choose Electronic Architecture: Option A (`38-Pin ESP32`) vs Option B (`Single ESP32-CAM`)")

    add_figure(
        doc,
        "docs/images/perfboard/rain_cam_option_a_38pin.png",
        "Figure 5.2 — Option A (Recommended): Full 38-Pin ESP32 perfboard controlling dual rain prox, BMP280, AJ-SR04M/JSN-SR04T, VBAT, and 0 mA switched ESP32-CAM over just 2 power wires (J7).",
        max_w_in=6.50,
        max_h_in=3.55,
    )

    add_styled_table(
        doc,
        ["Feature", "Option A (Recommended Full Node)", "Option B (Standalone ESP32-CAM Fallback)"],
        [
            ["**Controller Board(s)**", "`38-Pin ESP32-WROOM-32` + switched `AI-Thinker ESP32-CAM`", "Single `AI-Thinker ESP32-CAM` (`microSD` slot **MUST stay EMPTY**)"],
            ["**Sensors Supported**", "`2×` Rain Prox (`IO32/33`) + **`BMP280`** (`IO21/22`) + **`AJ-SR04M / JSN-SR04T`** (`IO17/18`) + `VBAT` (`IO36`) + Camera", "`2×` Rain Prox (`IO13/14`) + **`AJ-SR04M`** (`IO15 TRIG`, **`IO12 ECHO`** w/ divider) + Camera *(No BMP280/VBAT)*"],
            ["**Camera Idle Draw**", "**`0 mA`** (switched via `Pin 9 / GPIO25` + `470 µF` cap across `J7`)", "Always powered (`~80–160 mA` idle + `470 µF + 100 nF` across `5V/GND`)"],
            ["**Arduino Sketches**", "`kapatagan_main_38pin.ino` + `kapatagan_eye_cam.ino`", "`standalone_cam_rain_demo.ino`"],
        ],
        [1.45, 2.71, 2.71],
        font_size=7.9,
    )

    add_callout(
        doc,
        "MANDATORY OPTION B SAFETY RULES (SINGLE ESP32-CAM + AJ-SR04M)",
        [
            "1. **Leave the microSD slot EMPTY** (`GPIO12, 13, 14, 15` share SD traces). Power both `TCRT5000` modules from **`3.3 V`** (`VCC` out).",
            "2. **MANDATORY `10 kΩ / 18 kΩ` divider on `AJ-SR04M ECHO → GPIO12`:** Drops `5 V` echo to **`3.21 V`** AND pulls **`GPIO12 LOW (0.00 V)` at boot** so flash voltage selection never fails!",
            "3. **NEVER wire sensors to `GPIO0`, `GPIO2`, `GPIO4` (Flash LED), or `GPIO16` (PSRAM).**",
        ],
        kind="warn",
        width_in=PORTRAIT_W,
    )

    add_figure(
        doc,
        "docs/images/perfboard/rain_cam_option_b_standalone.png",
        "Figure 5.3 — Option B (Bench Fallback): Standalone AI-Thinker ESP32-CAM wired directly to 2× TCRT5000 + AJ-SR04M ultrasonic (microSD empty, GPIO12 protected by 10 kΩ / 18 kΩ divider).",
        max_w_in=6.50,
        max_h_in=3.55,
    )

    add_styled_table(
        doc,
        ["Option B Connection", "ESP32-CAM Pin", "Required Conditioning / Safety Rule"],
        [
            ["**Regulated Input Supply**", "**`5V` & `GND`**", "`5 V 2 A` + **`470 µF 10 V`** (`–` white stripe → `GND`) + `100 nF` ceramic across rails"],
            ["**`2× TCRT5000` Power**", "**`3.3V` (`VCC` out) & `GND`**", "Power both optical modules at `3.3 V` (never `5 V`)"],
            ["**Left Bucket `DO`**", "**`GPIO13`**", "Via `1 kΩ` series resistor + `10 nF` cap to `GND` (microSD slot empty)"],
            ["**Right Bucket `DO`**", "**`GPIO14`**", "Via `1 kΩ` series resistor + `10 nF` cap to `GND` (microSD slot empty)"],
            ["**`AJ-SR04M TRIG`**", "**`GPIO15`** *(direct)*", "`3.3 V` push-pull pulse triggers `AJ-SR04M` (Mode 0, `R19` pad empty)"],
            ["**`AJ-SR04M ECHO`**", "**`GPIO12`** *(via divider)*", "**`ECHO → 10 kΩ → GPIO12 → 18 kΩ → GND`** (`≤ 3.21 V`, holds `GPIO12 LOW` at boot!)"],
            ["**Forbidden Option B Pins**", "`GPIO0, 2, 4, 16` + SD", "**Leave microSD empty**; never attach sensors to flash straps (`IO0/IO2`), Flash LED (`IO4`), or PSRAM (`IO16`)"],
        ],
        [1.70, 1.45, 3.72],
        font_size=7.9,
    )

    # =========================================================================
    # PHASE 6 — FLASHING, CALIBRATION & FINAL BENCH VERIFICATION
    # =========================================================================
    add_section_heading(doc, "Phase 6 · Firmware, Calibration & Sign-Off", "Flashing, Calibration & Final Bench Verification Checklist", page_break=True)

    add_h2(doc, "Step 6.1 — Flash Firmware via Arduino IDE 2.x (Zero External Libraries Required)")
    add_styled_table(
        doc,
        ["Sketch File (`firmware/`)", "Target Board Setting", "Required Options / Upload Notes"],
        [
            ["`kapatagan_main_38pin.ino` *(Opt A)*", "`ESP32 Dev Module`", "Upload Speed `921600` (or `115200`); Serial Monitor `115200 baud`"],
            ["`kapatagan_eye_cam.ino` *(Opt A)*", "`AI Thinker ESP32-CAM`", "`PSRAM: Enabled` · Partition: **`Huge APP (3MB No OTA/1MB SPIFFS)`**"],
            ["`standalone_cam_rain_demo.ino` *(Opt B)*", "`AI Thinker ESP32-CAM`", "`PSRAM: Enabled` · Partition: **`Huge APP (3MB No OTA/1MB SPIFFS)`**"],
        ],
        [2.25, 1.55, 3.07],
        font_size=8.1,
    )
    add_body_p(
        doc,
        "**Live Dashboard Access:** Connect your phone/laptop to Wi-Fi **`BatanganGrid-Demo`** (password **`batangan2026`**) and browse to **`http://192.168.4.1`** (FTDI uploaders: temporarily jumper `IO0 ↔ GND` during upload, remove jumper, then press `RST`).",
        space_after=4.0,
    )

    add_h2(doc, "Step 6.2 — Mandatory Bench Calibration & Sign-Off Matrix")
    add_styled_table(
        doc,
        ["Pass", "Verification Test", "Bench Stimulus / Procedure", "Required Acceptance Target"],
        [
            ["☐", "**Rain Polarity & Bounce**", "Serial `115200`: check `-6° / 0° / +6°` (`L=1 R=0` / `0|0` / `L=0 R=1`); do `100` alternating hand tips *(if inverted, set `PROX_ACTIVE_LOW = false;`)*", "Exactly **`100` counted tips**, `0` bounces, `0` missed tips"],
            ["☐", "**`50 mL` Rain Pour (`82.17 cm²`)**", "Drip `50 mL` steadily into `kapatagan_orig_funnel.stl`", "**`~30 tips` (`~6.08 mm`)**; triggers Yellow+ & auto-snaps Eye JPEG"],
            ["☐", "**`Ilog` River & Flood Watch**", "Verify `≤ 1 cm` jitter across `3` depths (`≥ 20 cm` below head), click **`Zero River`**, pour `250 mL` into `Ø75 mm` tube (`~5.7 cm` rise)", "Valid read in `≥ 20 cm` zone; triggers **`FLOOD WATCH`** + SVGA JPEG **`< 10 s`** (`0` brown-outs)"],
            ["☐", "**Dual `BMP280` & `DHT22` Sync**", "Confirm Chip ID **`0x58`** on both nodes side by side; compare `BMP280` vs `DHT22`", "`|ΔP| ≤ 1.0 hPa` between nodes; `|T_BMP280 - T_DHT22| ≤ 1.5 °C`"],
            ["☐", "**Bundok Gray Vane & Speed**", "Sweep all `16` sectors (`±7°` & `360°`), click **`Set north`**; run fan at `4` speeds + direct lamp check", "All `16` sectors exact (`HD = 1`); `8 pulses/rev` (`R² ≥ 0.99`); sunlight-immune"],
            ["☐", "**`BH1750`, `MQ135` & `12 V AC`**", "Cover `BH1750`; preheat `MQ135 ≥ 10 min` + alcohol swab `10 cm` from left pod; sweep `12 V AC` pot & outage toggle", "Lux drops; `MQ135` spikes `< 30 s` without heating `DHT22`; `60 ± 0.5 Hz` & `< 2 s` outage"],
            ["☐", "**`10-Minute` Splash & Seal**", "Bolt `4` corner lid screws, snap in **`8× corner_screw_plugs_x4`**, spray both nodes for `10 min`", "**Zero moisture** inside either `158×90×60` box or Kapatagan rear cartridge"],
        ],
        [0.42, 1.50, 2.65, 2.30],
        font_size=7.7,
        center_cols={0},
    )

    add_h2(doc, "Step 6.3 — Dual-Node Green Perfboard Jumper Wire Quick Index (Full Maps in Appendix)")
    add_styled_table(
        doc,
        ["Tag", "Bundok (`Node A`) Route & Pin", "Tag", "Kapatagan (`Node B Opt A`) Route & Pin"],
        [
            ["`W1`", "`C16,R8 <-> C5,R18` · `SW5V P9 (IO25)`", "`W1`", "`C16,R8 <-> C5,R18` · `CAM SW P9 (IO25)`"],
            ["`W2`", "`C3,R13 <-> C30,R20` · `SW +5V -> MQ135`", "`W2`", "`C3,R13 <-> C25,R20` · `SW +5V -> J7/470µ`"],
            ["`W3`", "`C4,R20 <-> C22,R8` · `VBAT 2.10V (VP)`", "`W3`", "`C4,R20 <-> C22,R8` · `VBAT 2.10V (VP)`"],
            ["`W4`", "`C15,R20 <-> C20,R8` · `MQ 3.00V (IO34)`", "`W4`", "`C25,R5 <-> C19,R18` · `BMP280 SDA (21)`"],
            ["`W5`", "`C20,R20 <-> C21,R8` · `ZMPT 3.00V (VN)`", "`W5`", "`C25,R6 <-> C22,R18` · `BMP280 SCL (22)`"],
            ["`W6`", "`C25,R5 <-> C19,R18` · `I²C SDA (IO21)`", "`W6`", "`C25,R9 <-> C17,R8` · `Rain Right (IO33)`"],
            ["`W7`", "`C25,R6 <-> C22,R18` · `I²C SCL (IO22)`", "`W7`", "`C25,R11 <-> C18,R8` · `Rain Left (IO32)`"],
            ["`W8`", "`C25,R8 <-> C13,R18` · `DHT22 (IO16)`", "`W8`", "`C25,R17 <-> C14,R18` · `US TRIG (P28 IO17)`"],
            ["`W9`", "`C25,R10 <-> C19,R8` · `Anemo SPD (35)`", "`W9`", "`C25,R14 <-> C16,R18` · `ECHO 3.21V P30!`"],
            ["`W10–13`", "`C25,R12/14/16/18 <-> C15/14/13/10,R8` · `D0..D3 (26,27,14,13)`", "—", "*Pin 30 = ECHO (`IO18`); skip Pin 29 (`IO5`)*"],
        ],
        [0.52, 2.91, 0.52, 2.92],
        font_size=7.4,
        center_cols={0, 2},
    )

    # =========================================================================
    # APPENDIX — A4 LANDSCAPE PRINTABLE GREEN PERFBOARD BLUEPRINTS
    # =========================================================================
    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    sec2.orientation = WD_ORIENT.LANDSCAPE
    sec2.page_width = Inches(11.69)
    sec2.page_height = Inches(8.27)
    sec2.top_margin = Inches(0.50)
    sec2.bottom_margin = Inches(0.50)
    sec2.left_margin = Inches(0.55)
    sec2.right_margin = Inches(0.55)
    LAND_W = 11.69 - 1.10  # 10.59 in
    configure_header_footer(sec2, LAND_W, first_page_diff=False)

    add_section_heading(
        doc,
        "Appendix A1 · Full-Width Green Perfboard Blueprint",
        "Green PCB #1 — Node A (Bundok) 7 × 9 cm Perfboard Wiring Map (W1..W13)",
        page_break=False,
    )
    add_figure(
        doc,
        "docs/images/perfboard/perfboard_bundok_layout.png",
        "Appendix A1 — Print or zoom cleanly on A4 Landscape when soldering Node A (Bundok) on 7 × 9 cm perfboard (C1..C32 × R1..R24).",
        max_w_in=10.35,
        max_h_in=5.85,
    )

    add_section_heading(
        doc,
        "Appendix A2 · Full-Width Green Perfboard Blueprint",
        "Green PCB #2 — Node B (Kapatagan) 7 × 9 cm Perfboard Wiring Map (W1..W9)",
        page_break=True,
    )
    add_figure(
        doc,
        "docs/images/perfboard/perfboard_kapatagan_layout.png",
        "Appendix A2 — Print or zoom cleanly on A4 Landscape when soldering Node B (Kapatagan) on 7 × 9 cm perfboard (C1..C32 × R1..R24).",
        max_w_in=10.35,
        max_h_in=5.85,
    )

    doc.save(str(OUT_DOCX))
    print(f"Generated DOCX: {OUT_DOCX} ({OUT_DOCX.stat().st_size} bytes)")
    return OUT_DOCX


if __name__ == "__main__":
    build_document()
    sys.exit(0)
