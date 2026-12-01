"""Build NEXT_STEPS_PLAN.docx from NEXT_STEPS_PLAN.md (single source of truth)."""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT  # noqa: F401
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs" / "NEXT_STEPS_PLAN.md"
OUT = ROOT / "docs" / "NEXT_STEPS_PLAN.docx"

BODY_EA = "宋体"
HEAD_EA = "黑体"
BODY_LATIN = "Calibri"
ACCENT = RGBColor(0x1F, 0x38, 0x64)
GRAY = RGBColor(0x59, 0x59, 0x59)


def set_run_font(run, size=None, bold=None, italic=None, color=None,
                 latin=BODY_LATIN, eastasia=BODY_EA):
    run.font.name = latin
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), eastasia)


def set_style_font(style, latin, eastasia, size=None, bold=None, color=None):
    style.font.name = latin
    if size is not None:
        style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    if color is not None:
        style.font.color.rgb = color
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), eastasia)


def shade(cell, hex_fill):
    tc_pr = cell._element.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tc_pr.append(shd)


INLINE_RE = re.compile(r"(\*\*.+?\*\*|`[^`]+`)")


def _is_cjk(ch: str) -> bool:
    return bool(ch) and ("\u4e00" <= ch <= "\u9fff" or "\u3000" <= ch <= "\u303f" or "\uff00" <= ch <= "\uffef")


FULLWIDTH_OPEN = set("（【「《“‘")


def join_wrapped(parts):
    """Join markdown soft-wrapped lines, CJK-aware so no space appears before （ etc."""
    out = parts[0]
    for nxt in parts[1:]:
        prev = out[-1] if out else ""
        first = nxt[0] if nxt else ""
        if first in FULLWIDTH_OPEN or (_is_cjk(prev) and _is_cjk(first)):
            out += nxt
        else:
            out += " " + nxt
    return out


def add_inline(paragraph, text, size=10.5, base_bold=False):
    """Add text with **bold** and `code` inline markup."""
    parts = INLINE_RE.split(text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            run = paragraph.add_run(part[2:-2])
            set_run_font(run, size=size, bold=True)
        elif part.startswith("`") and part.endswith("`") and len(part) > 2:
            run = paragraph.add_run(part[1:-1])
            set_run_font(run, size=size - 0.5, latin="Consolas", eastasia="等线")
        else:
            run = paragraph.add_run(part)
            set_run_font(run, size=size, bold=base_bold)


def add_heading(doc, text, level):
    p = doc.add_paragraph(style=f"Heading {level}")
    p.paragraph_format.space_before = Pt({1: 14, 2: 10, 3: 8}[level])
    p.paragraph_format.space_after = Pt({1: 6, 2: 4, 3: 3}[level])
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    size = {1: 16, 2: 13, 3: 11.5}[level]
    set_run_font(run, size=size, bold=True, color=ACCENT, eastasia=HEAD_EA)
    return p


PIPE = "\uE000"  # placeholder for escaped \| inside markdown table cells


def parse_table(lines, start):
    """Return (rows, next_index) for a markdown table starting at `start`."""
    rows = []
    i = start
    while i < len(lines) and lines[i].strip().startswith("|"):
        raw = lines[i].strip().strip("|").replace("\\|", PIPE)
        cells = [c.strip().replace(PIPE, "|") for c in raw.split("|")]
        if not all(re.fullmatch(r":?-{2,}:?", c.replace(" ", "")) for c in cells):
            rows.append(cells)
        i += 1
    return rows, i


def col_widths(rows, total_cm=16.6):
    n = max(len(r) for r in rows)
    weights = []
    for c in range(n):
        vals = sorted(len(r[c]) if c < len(r) else 0 for r in rows)
        w = max(8, min(60, vals[len(vals) // 2] + 6))
        weights.append(w)
    s = sum(weights)
    widths = [total_cm * w / s for w in weights]
    # Enforce a readable minimum width; take the difference from the widest columns.
    min_cm = 1.9
    for _ in range(4):
        deficit = sum(max(0.0, min_cm - x) for x in widths)
        if deficit <= 1e-9:
            break
        widths = [max(min_cm, x) for x in widths]
        surplus = total_cm - sum(widths)
        if surplus <= 0:
            break
        donors = [i for i, x in enumerate(widths) if x > min_cm + 0.5]
        if not donors:
            break
        dsum = sum(widths[i] - min_cm for i in donors)
        for i in donors:
            widths[i] -= surplus * (widths[i] - min_cm) / dsum
    return [Cm(x) for x in widths]


def add_table(doc, rows):
    ncols = max(len(r) for r in rows)
    table = doc.add_table(rows=len(rows), cols=ncols)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    widths = col_widths(rows)
    size = 8.6 if ncols >= 6 else (9.0 if ncols == 5 else 9.6)
    for r_idx, row in enumerate(rows):
        tr = table.rows[r_idx]._tr
        tr_pr = tr.get_or_add_trPr()
        cant = OxmlElement("w:cantSplit")
        tr_pr.append(cant)
        if r_idx == 0:
            hdr = OxmlElement("w:tblHeader")
            hdr.set(qn("w:val"), "true")
            tr_pr.append(hdr)
        for c_idx in range(ncols):
            cell = table.cell(r_idx, c_idx)
            cell.width = widths[c_idx]
            para = cell.paragraphs[0]
            para.paragraph_format.space_before = Pt(1)
            para.paragraph_format.space_after = Pt(1)
            text = row[c_idx] if c_idx < len(row) else ""
            add_inline(para, text, size=size, base_bold=(r_idx == 0))
            if r_idx == 0:
                shade(cell, "D9E2F3")
    # small spacer after table
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return table


def main():
    text = SRC.read_text(encoding="utf-8")
    lines = text.splitlines()

    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.2)
    sec.bottom_margin = Cm(2.2)
    sec.left_margin = Cm(2.2)
    sec.right_margin = Cm(2.2)

    normal = doc.styles["Normal"]
    set_style_font(normal, BODY_LATIN, BODY_EA, size=10.5)
    normal.paragraph_format.line_spacing = 1.3
    normal.paragraph_format.space_after = Pt(4)

    # footer
    footer_p = sec.footer.paragraphs[0]
    footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fr = footer_p.add_run("NILM 后续工作计划 · 2026-11-25")
    set_run_font(fr, size=9, color=GRAY)

    # Title block
    tp = doc.add_paragraph()
    tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp.paragraph_format.space_before = Pt(6)
    tr = tp.add_run("NILM 项目后续工作计划")
    set_run_font(tr, size=22, bold=True, color=ACCENT, eastasia=HEAD_EA)

    sp = doc.add_paragraph()
    sp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sr = sp.add_run("中期之后 · 基于 2026-11-25 代码库现状的 W5–W8 与论文期安排")
    set_run_font(sr, size=11, color=GRAY)

    i = 0
    title_skipped = False
    while i < len(lines):
        raw = lines[i].rstrip()
        s = raw.strip()

        if not s:
            i += 1
            continue
        if s.startswith("```"):
            i += 1
            continue

        if s.startswith("|"):
            rows, i = parse_table(lines, i)
            if rows:
                add_table(doc, rows)
            continue

        if s.startswith("### "):
            add_heading(doc, s[4:].strip(), 3)
            i += 1
            continue
        if s.startswith("## "):
            add_heading(doc, s[3:].strip(), 2)
            i += 1
            continue
        if s.startswith("# "):
            if not title_skipped:
                title_skipped = True  # already rendered as title block
            else:
                add_heading(doc, s[2:].strip(), 1)
            i += 1
            continue

        if s == "---":
            i += 1
            continue

        if s.startswith("> "):
            quote_lines = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            qp = doc.add_paragraph()
            qp.paragraph_format.left_indent = Cm(0.4)
            qp.paragraph_format.space_after = Pt(6)
            for q in quote_lines:
                add_inline(qp, q, size=9.5)
            for run in qp.runs:
                run.italic = True
                if run.font.color.rgb is None:
                    run.font.color.rgb = GRAY
            continue

        m = re.match(r"^(\d+)\.\s+(.*)$", s)
        if m:
            para_lines = [m.group(2)]
            j = i + 1
            while j < len(lines):
                nxt_raw = lines[j]
                nxt = nxt_raw.strip()
                if not nxt or not nxt_raw[:1].isspace():
                    break
                if (
                    nxt.startswith(("#", "|", ">", "- ", "```"))
                    or nxt == "---"
                    or re.match(r"^\d+\.\s", nxt)
                ):
                    break
                para_lines.append(nxt)
                j += 1
            p = doc.add_paragraph(style="List Number")
            p.paragraph_format.space_after = Pt(2)
            add_inline(p, join_wrapped(para_lines), size=10.5)
            i = j
            continue

        if s.startswith("- [ ] "):
            para_lines = [s[6:]]
            j = i + 1
            while j < len(lines):
                nxt_raw = lines[j]
                nxt = nxt_raw.strip()
                if not nxt or not nxt_raw[:1].isspace():
                    break
                if nxt.startswith(("#", "|", ">", "- ", "```")) or nxt == "---":
                    break
                para_lines.append(nxt)
                j += 1
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.55)
            p.paragraph_format.first_line_indent = Cm(-0.35)
            p.paragraph_format.space_after = Pt(1)
            run = p.add_run("☐ ")
            set_run_font(run, size=10.5)
            add_inline(p, join_wrapped(para_lines), size=10.5)
            i = j
            continue
        if s.startswith("- "):
            para_lines = [s[2:]]
            j = i + 1
            while j < len(lines):
                nxt_raw = lines[j]
                nxt = nxt_raw.strip()
                if not nxt or not nxt_raw[:1].isspace():
                    break
                if nxt.startswith(("#", "|", ">", "- ", "```")) or nxt == "---":
                    break
                para_lines.append(nxt)
                j += 1
            p = doc.add_paragraph(style="List Bullet")
            p.paragraph_format.space_after = Pt(1)
            add_inline(p, join_wrapped(para_lines), size=10.5)
            i = j
            continue

        # ordinary paragraph: join consecutive wrapped lines into one paragraph
        para_lines = [s]
        j = i + 1
        while j < len(lines):
            nxt = lines[j].strip()
            if not nxt:
                break
            if (
                nxt.startswith(("#", "|", ">", "- ", "```"))
                or nxt == "---"
                or re.match(r"^\d+\.\s", nxt)
            ):
                break
            para_lines.append(nxt)
            j += 1
        p = doc.add_paragraph()
        add_inline(p, join_wrapped(para_lines), size=10.5)
        i = j

    doc.save(OUT)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
