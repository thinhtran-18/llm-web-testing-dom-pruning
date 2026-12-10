"""Sinh tệp Word (.docx) chuẩn học thuật từ báo cáo GĐ3-4 của Nguyễn Quang Huy.

Nguồn chuẩn là báo cáo Markdown trong docs. Hàm build_docx chuyển các khối
văn bản, bảng và mã sang đối tượng Word mà không chỉnh sửa tệp nguồn.
"""

from pathlib import Path
import re

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from docx.shared import Inches, Pt, RGBColor

DOCS_DIR = Path(__file__).resolve().parent
SOURCE_MD = DOCS_DIR / "bao-cao-giai-doan-3-4-huy.md"
OUTPUT_DOCX = DOCS_DIR / "Bao_Cao_Giai_Doan_3_va_4_Nguyen_Quang_Huy.docx"


def set_cell_background(cell, fill_hex: str) -> None:
    """Đặt màu nền ô bằng thuộc tính shading trong cấu trúc Word."""
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_pr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>'))


def set_cell_margins(cell, top=80, bottom=80, left=110, right=110) -> None:
    """Đặt khoảng đệm bốn phía của ô theo đơn vị twip."""
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_pr.append(
        parse_xml(
            f'<w:tcMar {nsdecls("w")}>'
            f'<w:top w:w="{top}" w:type="dxa"/>'
            f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
            f'<w:left w:w="{left}" w:type="dxa"/>'
            f'<w:right w:w="{right}" w:type="dxa"/>'
            f"</w:tcMar>"
        )
    )


def set_table_borders(table, color="CBD5E1", sz="4") -> None:
    """Đặt đường viền ngoài và đường phân cách ô cho bảng Word."""
    tbl_pr = table._tbl.tblPr
    tbl_pr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'<w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'<w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'<w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'<w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'<w:insideV w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f"</w:tblBorders>"
        )
    )


def _latex_to_unicode(expr: str) -> str:
    """Chuyển biểu thức LaTeX inline sang ký hiệu toán học Unicode gọn đẹp cho Word."""
    expr = re.sub(r"\\text\{([^}]*)\}", r"\1", expr)
    replacements = [
        (r"\{", "{"),
        (r"\}", "}"),
        (r"\dots", "…"),
        (r"\le", "≤"),
        (r"\ge", "≥"),
        (r"\cup", "∪"),
        (r"\log", "log"),
        ("v_1", "v₁"),
        ("v_n", "vₙ"),
        ("P_1'", "P₁'"),
        ("P_1", "P₁"),
        ("P_2", "P₂"),
        ("P_3", "P₃"),
        ("P_4", "P₄"),
    ]
    for src, dst in replacements:
        expr = expr.replace(src, dst)
    return expr


def strip_markdown_links(text: str) -> str:
    """Giữ nhãn hiển thị của liên kết khi đưa văn bản Markdown vào Word."""
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = text.replace("<br>", "\n")
    text = re.sub(r"\$([^$]+)\$", lambda m: _latex_to_unicode(m.group(1)), text)
    return text


def _emit_code_and_plain(paragraph, text: str, font_size: float, base_color, *, bold: bool = False, italic: bool = False) -> None:
    """Xử lý inline `code` (kể cả lồng bên trong **bold** hoặc *italic*)."""
    code_re = re.compile(r"`([^`]+)`")
    pos = 0
    for match in code_re.finditer(text):
        if match.start() > pos:
            run = paragraph.add_run(text[pos : match.start()])
            run.font.name = "Times New Roman"
            run.font.size = Pt(font_size)
            run.font.bold = bold
            run.font.italic = italic
            if base_color:
                run.font.color.rgb = base_color
        run = paragraph.add_run(match.group(1))
        run.font.name = "Consolas"
        run.font.size = Pt(max(font_size - 0.8, 8.5))
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = base_color if base_color == RGBColor(255, 255, 255) else RGBColor(31, 78, 121)
        pos = match.end()
    if pos < len(text):
        run = paragraph.add_run(text[pos:])
        run.font.name = "Times New Roman"
        run.font.size = Pt(font_size)
        run.font.bold = bold
        run.font.italic = italic
        if base_color:
            run.font.color.rgb = base_color


def add_inline_formatted_runs(paragraph, text: str, font_size: float = 11.0, base_color=None, *, default_bold: bool = False) -> None:
    """Chuyển định dạng inline Markdown (**bold**, *italic*, `code`, kể cả lồng nhau) thành runs Times New Roman."""
    clean = strip_markdown_links(text)
    pattern = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*)")
    pos = 0
    for match in pattern.finditer(clean):
        if match.start() > pos:
            _emit_code_and_plain(paragraph, clean[pos : match.start()], font_size, base_color, bold=default_bold)
        token = match.group(0)
        if token.startswith("**") and token.endswith("**"):
            _emit_code_and_plain(paragraph, token[2:-2], font_size, base_color, bold=True)
        elif token.startswith("*") and token.endswith("*"):
            _emit_code_and_plain(paragraph, token[1:-1], font_size, base_color, bold=default_bold, italic=True)
        pos = match.end()
    if pos < len(clean):
        _emit_code_and_plain(paragraph, clean[pos:], font_size, base_color, bold=default_bold)


def add_code_block(doc: Document, lines: list[str]) -> None:
    """Đặt khối mã trong ô Word riêng để giữ xuống dòng và font đơn cách."""
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    cell.width = Inches(6.5)
    set_cell_background(cell, "F1F5F9")
    set_cell_margins(cell, top=110, bottom=110, left=160, right=160)
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_pr.append(
        parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            f'<w:left w:val="single" w:sz="20" w:space="0" w:color="1F4E79"/>'
            f'<w:top w:val="none"/><w:right w:val="none"/><w:bottom w:val="none"/>'
            f"</w:tcBorders>"
        )
    )
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.1
    run = p.add_run("\n".join(lines))
    run.font.name = "Consolas"
    run.font.size = Pt(9.0)
    run.font.color.rgb = RGBColor(30, 41, 59)
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(4)


def add_markdown_table(doc: Document, table_lines: list[str]) -> None:
    """Chuyển các hàng Markdown thành bảng Word và bỏ hàng dấu phân cách."""
    rows_raw = []
    for idx, line in enumerate(table_lines):
        stripped = line.strip().strip("|")
        cells = [c.strip() for c in stripped.split("|")]
        if idx == 1 and all(re.fullmatch(r":?-{2,}:?", c.replace(" ", "")) for c in cells):
            continue
        rows_raw.append(cells)
    if not rows_raw:
        return
    ncols = len(rows_raw[0])
    table = doc.add_table(rows=len(rows_raw), cols=ncols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table)
    font_sz = 9.0 if ncols >= 7 else 9.5
    for r_idx, row_vals in enumerate(rows_raw):
        # Đọc danh sách ô một lần mỗi hàng vì python-docx dựng lại danh sách khi truy cập.
        for c_idx, cell in enumerate(table.rows[r_idx].cells):
            val = row_vals[c_idx] if c_idx < len(row_vals) else ""
            set_cell_margins(cell, top=65, bottom=65, left=85, right=85)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.12
            if r_idx == 0:
                set_cell_background(cell, "1F4E79")
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                add_inline_formatted_runs(p, val.replace("**", ""), font_size=font_sz, base_color=RGBColor(255, 255, 255), default_bold=True)
            else:
                if r_idx % 2 == 0:
                    set_cell_background(cell, "F8FAFC")
                add_inline_formatted_runs(p, val, font_size=font_sz, base_color=RGBColor(30, 41, 59))
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(4)


def build_docx(source_md: Path = SOURCE_MD, output_docx: Path = OUTPUT_DOCX) -> Path:
    """Đọc báo cáo Markdown, dựng các đoạn và bảng Word, rồi ghi tệp đích."""
    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.85)
        section.right_margin = Inches(0.85)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor(30, 30, 30)

    lines = source_md.read_text(encoding="utf-8").splitlines()
    i = 0
    first_h1 = True
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped or stripped == "---":
            i += 1
            continue

        if stripped.startswith("```"):
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            add_code_block(doc, code_lines)
            i += 1
            continue

        if stripped.startswith("|") and stripped.endswith("|"):
            tbl_lines = []
            while i < len(lines) and lines[i].strip().startswith("|") and lines[i].strip().endswith("|"):
                tbl_lines.append(lines[i])
                i += 1
            add_markdown_table(doc, tbl_lines)
            continue

        if stripped.startswith("# "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(6 if first_h1 else 14)
            p.paragraph_format.space_after = Pt(6)
            if first_h1:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                first_h1 = False
            add_inline_formatted_runs(p, stripped[2:].strip(), font_size=15.0, base_color=RGBColor(31, 78, 121), default_bold=True)
            i += 1
            continue

        if stripped.startswith("## "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(11)
            p.paragraph_format.space_after = Pt(4)
            add_inline_formatted_runs(p, stripped[3:].strip(), font_size=13.0, base_color=RGBColor(31, 78, 121), default_bold=True)
            i += 1
            continue

        if stripped.startswith("### "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(3)
            add_inline_formatted_runs(p, stripped[4:].strip(), font_size=11.5, base_color=RGBColor(45, 55, 72), default_bold=True)
            i += 1
            continue

        if re.match(r"^(\-|\*)\s+", stripped):
            p = doc.add_paragraph(style="List Bullet")
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.15
            add_inline_formatted_runs(p, re.sub(r"^(\-|\*)\s+", "", stripped), font_size=11.0)
            i += 1
            continue

        if re.match(r"^\d+\.\s+", stripped):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.25)
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.15
            add_inline_formatted_runs(p, stripped, font_size=11.0)
            i += 1
            continue

        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15
        add_inline_formatted_runs(p, stripped, font_size=11.0)
        i += 1

    output_docx.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_docx))
    return output_docx


if __name__ == "__main__":
    out = build_docx()
    print(f"DOCX_GENERATED={out}")
