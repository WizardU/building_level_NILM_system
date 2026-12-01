"""Review-response deck: v1 layout for architecture/red circles, details on-slide."""

from __future__ import annotations

from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(r"C:\Users\Wizard\Desktop\ComputerScience\毕业设计")
TEMPLATE = ROOT / "NILM" / "report_build" / "progress_report" / "NILM11.25.pptx"
FIGS = ROOT / "NILM" / "report_build" / "figs"
OUT = ROOT / "NILM_Review_Response_11.25_v4.pptx"

FONT = "Corbel"
TEAL = RGBColor(0x40, 0xBA, 0xD2)
TEAL_DARK = RGBColor(0x1B, 0x7F, 0x8C)
NAVY = RGBColor(0x0F, 0x3B, 0x46)
BODY = RGBColor(0x33, 0x4A, 0x52)
MUTED = RGBColor(0x7A, 0x8E, 0x96)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PALE = RGBColor(0xED, 0xF8, 0xFB)
PALE_RED = RGBColor(0xFD, 0xEC, 0xEC)
BORDER = RGBColor(0xB9, 0xDF, 0xE6)
RED = RGBColor(0x9B, 0x2C, 0x2C)


def add_text(slide, text, x, y, w, h, size, color=BODY, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    p.space_before = Pt(0)
    p.space_after = Pt(0)
    r = p.add_run()
    r.text = text
    r.font.name = FONT
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    return box


def add_rect(slide, x, y, w, h, fill, line=None, radius=0.0, shape=MSO_SHAPE.RECTANGLE):
    sh = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(1)
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        sh.adjustments[0] = radius
    return sh


def add_label(slide, text):
    add_text(slide, text, 0.62, 0.25, 6.0, 0.28, 12, TEAL_DARK, True)


def add_takeaway(slide, text):
    add_text(slide, text, 0.62, 0.55, 12.1, 0.52, 13.4, NAVY, True)


def add_detail(slide, text):
    add_text(slide, text, 0.62, 1.05, 12.1, 0.48, 9.8, BODY)


def add_image_fit(slide, path: Path, x=0.55, y=1.60, w=12.23, h=5.55):
    with Image.open(path) as im:
        iw, ih = im.size
    scale = min(w / iw, h / ih)
    dw, dh = iw * scale, ih * scale
    dx = x + (w - dw) / 2
    dy = y + (h - dh) / 2
    slide.shapes.add_picture(str(path), Inches(dx), Inches(dy), Inches(dw), Inches(dh))


def add_round_box(slide, text, x, y, w, h, fill=PALE, border=BORDER, color=NAVY, size=9.0, bold=False):
    sh = add_rect(slide, x, y, w, h, fill, border, radius=0.12, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    tf = sh.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    r.font.name = FONT
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color


def add_arrow(slide, x, y, w=0.18, h=0.18):
    sh = add_rect(slide, x, y, w, h, TEAL, shape=MSO_SHAPE.RIGHT_ARROW)


def add_down_arrow(slide, x, y, w=0.20, h=0.28):
    sh = add_rect(slide, x, y, w, h, TEAL, shape=MSO_SHAPE.DOWN_ARROW)


def add_sidebar(slide, number: str, title: str, kicker: str):
    add_rect(slide, 0, 0.13, 4.12, 6.75, TEAL)
    add_text(slide, number, 0.55, 1.55, 1.0, 0.28, 14, WHITE, True)
    add_text(slide, title, 0.55, 1.98, 3.1, 1.05, 28, WHITE, True)
    add_text(slide, kicker, 0.55, 5.55, 3.2, 0.28, 10, WHITE, True)


def build_title(prs):
    slide = prs.slides[0]
    for sh in slide.shapes:
        if not sh.has_text_frame:
            continue
        text = sh.text.strip()
        if "Non-Intrusive" in text:
            p = sh.text_frame.paragraphs[0]
            p.runs[0].text = "NILM Review Response"
            for r in p.runs[1:]:
                r.text = ""
            p.runs[0].font.name = FONT
            p.runs[0].font.size = Pt(40)
            p.runs[0].font.color.rgb = WHITE
        elif "JinXinyi" in text:
            p = sh.text_frame.paragraphs[0]
            p.runs[0].text = "U SENGPAN"
            for r in p.runs[1:]:
                r.text = ""
            for extra in list(sh.text_frame.paragraphs[1:]):
                extra._p.getparent().remove(extra._p)
            p.runs[0].font.name = FONT
            p.runs[0].font.size = Pt(21)
            p.runs[0].font.color.rgb = RGBColor(0xD9, 0xF1, 0xF6)


def add_white_slide(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def build_architecture(prs):
    s = add_white_slide(prs)
    add_sidebar(s, "04", "Model", "COMMENT 4")
    add_text(s, "Inside the models", 4.48, 0.55, 8.2, 0.55, 27, NAVY, True)
    add_text(
        s,
        "Input 1×599 · kernel 5 · channels 30–50 · dilation 1/2/4/8 · channel + temporal attention · FC 512",
        4.50,
        1.12,
        8.3,
        0.35,
        9.8,
        MUTED,
    )

    add_text(s, "Baseline CNN · 30.7M", 4.50, 1.67, 3.4, 0.28, 11, NAVY, True)
    base = [
        (4.50, "1 × 599 input"),
        (4.50, "5 × Conv1D k=5 · 30→50"),
        (4.50, "Flatten 50×599 → FC1024"),
        (4.50, "Output 1"),
    ]
    for i, (x, text) in enumerate(base):
        add_round_box(s, text, x, 2.02 + i * 0.56, 3.55, 0.40, size=8.8)
        if i < 3:
            add_down_arrow(s, 6.20, 2.44 + i * 0.56, 0.16, 0.13)

    add_text(s, "Attention · 9.8M", 8.28, 1.67, 3.4, 0.28, 11, TEAL_DARK, True)
    att = [
        (8.28, "1 × 599 input"),
        (8.28, "Stem Conv1D k=5 · 32"),
        (8.28, "4 × DilatedBlock k=5 · d=1/2/4/8"),
        (8.28, "Channel SE · 32→8→32"),
        (8.28, "Temporal attention · k=1 → softmax"),
        (8.28, "FC512 → output 1"),
    ]
    for i, (x, text) in enumerate(att):
        add_round_box(s, text, x, 2.02 + i * 0.52, 4.25, 0.37, size=8.2, fill=PALE)
        if i < 5:
            add_down_arrow(s, 10.32, 2.40 + i * 0.52, 0.16, 0.12)

    add_rect(s, 4.48, 5.65, 8.25, 0.92, PALE, BORDER, radius=0.06, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    add_text(
        s,
        "Yes — the whiteboard sketch matches this pipeline. Baseline: 5 conv layers, flatten, FC1024. "
        "Proposed: stem, four dilated blocks, channel SE, temporal attention, FC512. Both output one scalar; "
        "attention adds long-range context at 1/3 of the parameters. Dilation alone is not enough; attention "
        "wins Event/MAE, baseline wins State.",
        4.62,
        5.72,
        7.95,
        0.78,
        8.4,
        BODY,
    )
    add_text(
        s,
        "Per-appliance model: one N-to-1 Seq2Point model for each of the five loads.",
        4.50,
        6.68,
        8.2,
        0.24,
        8.2,
        MUTED,
    )


def build_red(prs):
    s = add_white_slide(prs)
    add_sidebar(s, "05", "Results", "COMMENT 6")
    add_text(s, "What the red circles actually show", 4.48, 0.48, 8.4, 0.50, 25, NAVY, True)
    add_text(
        s,
        "The old chart omitted the true appliance values. This one overlays the dishwasher truth and all five predictions.",
        4.50,
        1.02,
        8.3,
        0.32,
        9.6,
        MUTED,
    )
    add_image_fit(s, FIGS / "fig_failure_all5.png", x=4.42, y=1.42, w=8.55, h=4.25)
    add_rect(s, 4.48, 5.82, 8.30, 1.05, PALE_RED, RGBColor(0xE7, 0xB8, 0xB8), radius=0.06, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    add_text(
        s,
        "1–20 min: microwave truth 1.62 kW vs prediction 0. 100–115 min: mains 2.4 kW; dishwasher truth "
        "2.18 kW vs prediction 0.07 kW; all five predictions ≤0.07 kW. Event residual ≈2.1 kW; the old "
        "“174 W” was a whole-window average, which hid this local failure.",
        4.64,
        5.90,
        7.98,
        0.88,
        8.4,
        RED,
        True,
    )


def build() -> None:
    prs = Presentation(TEMPLATE)
    sld_ids = prs.slides._sldIdLst
    for sld in list(sld_ids)[1:]:
        prs.part.drop_rel(sld.rId)
        sld_ids.remove(sld)
    build_title(prs)

    s = add_white_slide(prs)
    add_label(s, "01 · Training")
    add_takeaway(s, "8 epochs. Partial overfitting: microwave and dishwasher validation loss diverge from train; no early stopping.")
    add_detail(s, "Microwave: val 0.76 vs train 0.65. Dishwasher: val 0.23 vs train 0.08. Fridge/washing track more closely. Fixed 8-epoch budget; early stopping is not implemented.")
    add_image_fit(s, FIGS / "fig_training_all.png")

    s = add_white_slide(prs)
    add_label(s, "02 · Sample counts")
    add_takeaway(s, "Microwave is ON 0.39% with 34 test positives; fridge is ON 42.5%.")
    add_detail(s, "Train/test positives: fridge 25,204/6,067; kettle 349/61; microwave 253/34; dishwasher 1,380/272; washing 2,594/503.")
    add_image_fit(s, FIGS / "fig_imbalance.png", y=1.62, h=5.40)

    s = add_white_slide(prs)
    add_label(s, "03 · Microwave")
    add_takeaway(s, "Cause: 0.39% ON, 1–3 min bursts; best threshold only .52. Fix: 25× weighted MSE .407→.494, recall .43→.68.")
    add_detail(s, "Still low: 34 positives, 1–3 min bursts, window-level threshold; 25× raises recall .43→.68 but precision stays .39. Next: hysteresis/dwell time, event-centred sampling/focal, two-stage ON/OFF, or baseline for microwave.")
    add_image_fit(s, FIGS / "fig_threshold_wide.png", y=1.62, h=5.40)

    build_architecture(prs)

    s = add_white_slide(prs)
    add_label(s, "05 · Event + State F1")
    add_takeaway(s, "Attention .797 Event / .762 State; baseline .789 / .790; dilated .786 / .733.")
    add_detail(s, "Attention wins Event and MAE; baseline wins State. Three models, five appliances; no Seq2Seq baseline is claimed yet.")
    add_image_fit(s, FIGS / "fig_metrics.png", y=1.62, h=5.40)

    build_red(prs)

    s = add_white_slide(prs)
    add_label(s, "07 · Why no clean win")
    add_takeaway(s, "3-epoch was .71 vs .76; 8-epoch attention wins Event/MAE, baseline State; House 2 baseline Event .814 vs .775.")
    add_detail(s, "Margin +.008 is one seed; test windows overlap. Baseline State .790 vs .762; House 2 baseline Event .814 vs .775. Next: 3-seed + CI, per-house calibration, event post-processing.")
    add_image_fit(s, FIGS / "fig_cross_house.png", y=1.62, h=5.40)

    s = add_white_slide(prs)
    add_label(s, "08 · Demo")
    add_takeaway(s, "Four scenes on one API; 21/21 API checks.")
    add_detail(s, "Select building/meter → replay → evaluation/analytics → mobile H5. ONNX artifacts are external to the course branch; without them the backend reports heuristic fallback.")
    add_image_fit(s, FIGS / "fig_demo_collage.png", y=1.62, h=5.40)

    notes = [
        "Review-response deck only. Same Corbel/teal visual language as the group midterm deck; no date, footer, or page number.",
        "Q1: the gap is not uniform. Microwave and dishwasher validation loss diverge from training (partial overfitting), while fridge and washing track more closely. Fixed 8 epochs; early stopping is not implemented.",
        "Q2: five appliances, ON share and positive windows. Microwave is a rare event; fridge is the opposite.",
        "Q2: microwave failure is recall, not threshold choice. The 25× weighted MSE improves recall and Event F1, with precision flat and MAE slightly worse.",
        "Q3: the whiteboard sketch matches the implemented pipeline; the box diagram is the detailed version of that sketch.",
        "Q3: three models, Event and State. Attention wins Event/MAE; baseline wins State. Seq2Seq remains future work.",
        "Q5: the old red-circle chart omitted truth. This chart overlays truth and all five predictions; it shows a localized recall failure.",
        "Q4: why the advantage is conditional. The earlier 3-epoch result was 0.71 vs 0.76; after 8 epochs Event/MAE reverse, but State and House-2 Event still favor baseline.",
        "Demo: four scenes on one API; ONNX artifacts are not in the course branch.",
    ]
    for slide, note in zip(prs.slides, notes):
        slide.notes_slide.notes_text_frame.text = note

    prs.save(OUT)
    print("wrote", OUT, "slides", len(prs.slides))


if __name__ == "__main__":
    build()
