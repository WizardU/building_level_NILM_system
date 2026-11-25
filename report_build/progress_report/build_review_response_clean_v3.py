"""Rebuild the review-response deck in the same visual language as NILM11.25.pptx."""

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
OUT = ROOT / "NILM_Review_Response_11.25_v3.pptx"

FONT = "Corbel"
TEAL = RGBColor(0x40, 0xBA, 0xD2)
TEAL_DARK = RGBColor(0x1B, 0x7F, 0x8C)
NAVY = RGBColor(0x0F, 0x3B, 0x46)
BODY = RGBColor(0x33, 0x4A, 0x52)
MUTED = RGBColor(0x7A, 0x8E, 0x96)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PALE = RGBColor(0xED, 0xF8, 0xFB)
BORDER = RGBColor(0xB9, 0xDF, 0xE6)
RED = RGBColor(0xB0, 0x3A, 0x2E)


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


def add_label(slide, text):
    add_text(slide, text, 0.62, 0.25, 6.0, 0.28, 12, TEAL_DARK, True)


def add_takeaway(slide, text):
    add_text(slide, text, 0.62, 0.58, 12.1, 0.68, 14.2, NAVY, True)


def add_image_fit(slide, path: Path, x=0.55, y=1.30, w=12.23, h=5.85):
    with Image.open(path) as im:
        iw, ih = im.size
    scale = min(w / iw, h / ih)
    dw, dh = iw * scale, ih * scale
    dx = x + (w - dw) / 2
    dy = y + (h - dh) / 2
    slide.shapes.add_picture(str(path), Inches(dx), Inches(dy), Inches(dw), Inches(dh))


def add_round_box(slide, text, x, y, w, h, fill=PALE, border=BORDER, color=NAVY, size=9.5, bold=False):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    sh.line.color.rgb = border
    sh.line.width = Pt(1)
    sh.adjustments[0] = 0.14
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
    return sh


def add_arrow(slide, x, y, w=0.22, h=0.22):
    sh = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = TEAL
    sh.line.fill.background()


def add_down_arrow(slide, x, y, w=0.22, h=0.30):
    sh = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = TEAL
    sh.line.fill.background()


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


def add_content_slide(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def build() -> None:
    prs = Presentation(TEMPLATE)

    # Keep the title slide exactly as the group template, delete the rest.
    sld_ids = prs.slides._sldIdLst
    for sld in list(sld_ids)[1:]:
        prs.part.drop_rel(sld.rId)
        sld_ids.remove(sld)

    build_title(prs)

    # Q1 — training and validation loss
    s = add_content_slide(prs)
    add_label(s, "01 · Training")
    add_takeaway(s, "8 epochs. Partial overfitting: microwave/dishwasher validation loss diverges from train; no early stopping.")
    add_image_fit(s, FIGS / "fig_training_all.png")

    # Q2 — sample counts
    s = add_content_slide(prs)
    add_label(s, "02 · Sample counts")
    add_takeaway(s, "Microwave is ON 0.39% of the time with 34 test positives; fridge is ON 42.5%.")
    add_image_fit(s, FIGS / "fig_imbalance.png", y=1.20, h=5.75)

    # Q2 — microwave attribution and targeted fix
    s = add_content_slide(prs)
    add_label(s, "03 · Microwave")
    add_takeaway(s, "Cause: 0.39% ON, 1–3 min bursts; best threshold only .52. Fix: 25× weighted MSE .407→.494, recall .43→.68.")
    add_image_fit(s, FIGS / "fig_threshold_wide.png", y=1.18, h=5.80)

    # Q3 — architecture
    s = add_content_slide(prs)
    add_label(s, "04 · Architecture")
    add_takeaway(s, "Yes — the whiteboard sketch matches this: 1×599 → k5 stem → four dilated blocks → attention → FC 512.")
    add_round_box(s, "1 × 599\nmains window", 0.45, 3.15, 1.95, 1.05, fill=PALE, size=11, bold=True)
    add_down_arrow(s, 2.58, 2.32, 0.24, 0.55)
    add_down_arrow(s, 2.58, 4.45, 0.24, 0.55)

    add_text(s, "Baseline", 3.05, 1.03, 2.0, 0.30, 12, TEAL_DARK, True)
    baseline = [
        (3.05, "5 × Conv1D\nk=5 · 30→50"),
        (4.95, "Flatten\n50 × 599"),
        (6.85, "FC 1024"),
        (8.75, "Output\n1 scalar"),
    ]
    for i, (x, text) in enumerate(baseline):
        add_round_box(s, text, x, 1.62, 1.62, 0.86, size=9.5)
        if i < len(baseline) - 1:
            add_arrow(s, x + 1.66, 1.92, 0.20, 0.18)
    add_text(s, "30.7M params", 3.05, 2.55, 3.0, 0.22, 8.5, MUTED)
    add_text(s, "one model per appliance", 8.75, 2.55, 3.0, 0.22, 8.5, MUTED)

    add_text(s, "Attention (proposed)", 3.05, 4.22, 3.2, 0.30, 12, TEAL_DARK, True)
    attention = [
        (3.05, "Stem\nk=5 · 32"),
        (4.72, "4 × DilatedBlock\nk=5 · d=1/2/4/8"),
        (6.39, "Channel SE\n32→8→32"),
        (8.06, "Temporal attention\nk=1 · softmax"),
        (9.73, "FC 512"),
        (11.40, "Output\n1 scalar"),
    ]
    for i, (x, text) in enumerate(attention):
        add_round_box(s, text, x, 4.82, 1.50, 0.88, size=8.3, fill=PALE)
        if i < len(attention) - 1:
            add_arrow(s, x + 1.54, 5.15, 0.14, 0.16)
    add_text(s, "9.8M params", 3.05, 5.82, 3.0, 0.22, 8.5, MUTED)
    add_text(s, "same input and scalar output", 8.06, 5.82, 4.5, 0.22, 8.5, MUTED)

    # Q3 — Event + State F1, three models
    s = add_content_slide(prs)
    add_label(s, "05 · Event + State F1")
    add_takeaway(s, "Attention .797 Event / .762 State; baseline .789 / .790. Attention wins Event/MAE; baseline wins State.")
    add_image_fit(s, FIGS / "fig_metrics.png", y=1.18, h=5.80)

    # Q5 — red circles, all five predictions and true values
    s = add_content_slide(prs)
    add_label(s, "06 · Red circles")
    add_takeaway(s, "1–20 min: microwave truth 1.62 vs pred 0. 100–115 min: dishwasher 2.18 vs 0.07 kW; all 5 ≤0.07; event residual 2.1 kW.")
    add_image_fit(s, FIGS / "fig_failure_all5.png", y=1.20, h=5.75)

    # Q4 — why the accuracy advantage is conditional
    s = add_content_slide(prs)
    add_label(s, "07 · Why no clean win")
    add_takeaway(s, "3-epoch was .71 vs .76. 8-epoch: attention wins Event/MAE, baseline State; House 2 baseline Event .814 vs .775.")
    add_image_fit(s, FIGS / "fig_cross_house.png", y=1.22, h=5.70)

    # Demo
    s = add_content_slide(prs)
    add_label(s, "08 · Demo")
    add_takeaway(s, "Four scenes on one API; 21/21 API checks. Model artifacts are external to this branch.")
    add_image_fit(s, FIGS / "fig_demo_collage.png", y=1.18, h=5.80)

    notes = [
        "Review-response deck only. Same Corbel/teal visual language as the group midterm deck; no date, footer, or page number.",
        "Q1: 8-epoch train and validation curves for all five appliances. The gap is not uniform: microwave and dishwasher validation loss stop tracking training (partial overfitting), while fridge/washing track better. The fixed 8-epoch budget has no automatic early stopping; this is stated rather than hidden.",
        "Q2: five appliances, ON share and positive windows. Microwave is ON only 0.39% and has 34 positive test windows, so it is a rare-event problem; fridge is the opposite at 42.5%.",
        "Q2: microwave attribution and targeted improvement. The best validation threshold is only about 0.52 Event F1, so the issue is recall, not threshold choice. A 25× positive-weighted MSE raises Event F1 from 0.407 to 0.494 and recall from 0.43 to 0.68; precision stays roughly flat and MAE rises from 5.91 to 6.97 W. It is an offline experiment.",
        "Q3: the whiteboard sketch corresponds to the implemented pipeline. Input is 1×599; baseline is five Conv1D layers k=5, 30→50 channels, flatten, FC1024. Proposed is k=5 stem with 32 channels, four dilated blocks d=1/2/4/8, channel squeeze-excite 32→8→32, temporal attention k=1 softmax, FC512. Both output one scalar at the centre; 30.7M vs 9.8M parameters.",
        "Q3: three models, two F1 views. Attention 0.797 Event / 0.762 State / 10.45 W; baseline 0.789 / 0.790 / 12.45 W; dilated 0.786 / 0.733. Attention wins Event and MAE, baseline wins State. Seq2Seq is not trained yet.",
        "Q5: why the chart lacked true values. At 100–115 min, mains is about 2.4 kW and true dishwasher is about 2.18 kW; all five predictions are ≤0.07 kW. The event residual is about 2.1 kW. The earlier 174 W was a whole-window average, which hides the local failure; this chart shows the true values and all five predictions.",
        "Q4: why no unconditional accuracy win. The earlier 3-epoch run was 0.71 vs 0.76 Event F1; after 8 epochs the average Event reverses (0.797 vs 0.789) and MAE also improves. But baseline still wins State (0.790 vs 0.762), and on House 2 baseline wins Event (0.814 vs 0.775) while attention wins MAE (13.97 vs 15.06 W). The operating point and house shift explain the reversal; no universal winner.",
        "Demo: four scenes on one API — select building/meter, replay, evaluation/analytics, mobile H5. 21/21 API checks pass; ONNX artifacts are not committed, so this branch falls back to heuristic without them. A screen recording is the next delivery step.",
    ]
    for slide, note in zip(prs.slides, notes):
        slide.notes_slide.notes_text_frame.text = note

    prs.save(OUT)
    print("wrote", OUT, "slides", len(prs.slides))


if __name__ == "__main__":
    build()
