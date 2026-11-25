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
SHOTS = ROOT / "NILM" / "report_build" / "shots"
OUT = ROOT / "NILM_Review_Response_11.25_v2.pptx"

FONT = "Corbel"
TEAL = RGBColor(0x40, 0xBA, 0xD2)
TEAL_DARK = RGBColor(0x1B, 0x7F, 0x8C)
NAVY = RGBColor(0x0F, 0x3B, 0x46)
BODY = RGBColor(0x33, 0x4A, 0x52)
MUTED = RGBColor(0x7A, 0x8E, 0x96)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PALE = RGBColor(0xED, 0xF8, 0xFB)
BORDER = RGBColor(0xB9, 0xDF, 0xE6)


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
    add_text(slide, text, 0.62, 0.28, 5.6, 0.30, 12, TEAL_DARK, True)


def add_takeaway(slide, text):
    add_text(slide, text, 0.62, 0.62, 12.1, 0.62, 15.5, NAVY, True)


def add_image_fit(slide, path: Path, x=0.55, y=1.28, w=12.23, h=5.88):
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

    # 02 — Training
    s = add_content_slide(prs)
    add_label(s, "01 · Training")
    add_takeaway(s, "8 epochs, train and validation loss. Early stopping is not implemented.")
    add_image_fit(s, FIGS / "fig_training_all.png")

    # 03 — Sample counts
    s = add_content_slide(prs)
    add_label(s, "02 · Sample counts")
    add_takeaway(s, "Microwave is ON only 0.39% of the time; 34 positive test windows.")
    add_image_fit(s, FIGS / "fig_imbalance.png", y=1.20, h=5.75)

    # 04 — WHITED classes / 44.1%
    s = add_content_slide(prs)
    add_label(s, "03 · WHITED 44.1%")
    add_takeaway(s, "18/40 classes can be tested; 44.1% top-1, 71.8% top-3; 22 train-only.")
    add_image_fit(s, FIGS / "fig_whited_wide.png", x=0.55, y=1.15, w=12.2, h=5.95)

    # 05 — Microwave improvement
    s = add_content_slide(prs)
    add_label(s, "04 · Microwave")
    add_takeaway(s, "25× positive-weighted MSE: Event F1 0.407 → 0.494, recall 0.43 → 0.68.")
    add_image_fit(s, FIGS / "fig_threshold_wide.png", y=1.18, h=5.80)

    # 06 — Architecture, drawn large on one page
    s = add_content_slide(prs)
    add_label(s, "05 · Architecture")
    add_takeaway(s, "1×599 input → k5 stem → four dilated blocks → channel + temporal attention → FC 512.")
    # shared input
    add_round_box(s, "1 × 599\nmains window", 0.45, 3.15, 1.95, 1.05, fill=PALE, size=11, bold=True)
    add_down_arrow(s, 2.58, 2.32, 0.24, 0.55)
    add_down_arrow(s, 2.58, 4.45, 0.24, 0.55)

    # baseline row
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

    # attention row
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

    # 07 — Event + State F1
    s = add_content_slide(prs)
    add_label(s, "06 · Event + State F1")
    add_takeaway(s, "Attention .797 Event / .762 State; baseline .789 / .790; dilated .786 / .733.")
    add_image_fit(s, FIGS / "fig_metrics.png", y=1.18, h=5.80)

    # 08 — Red circles
    s = add_content_slide(prs)
    add_label(s, "07 · Red circles")
    add_takeaway(s, "Truth 1.1 kW, model 0.2 kW; average residual 174 W. This is a recall failure.")
    add_image_fit(s, FIGS / "fig_failure.png", y=1.18, h=5.80)

    # 09 — Cross-house / why no clean win
    s = add_content_slide(prs)
    add_label(s, "08 · Why no clean win")
    add_takeaway(s, "Attention wins MAE; baseline wins Event F1 on House 2. No universal winner.")
    add_image_fit(s, FIGS / "fig_cross_house.png", y=1.22, h=5.70)

    # 10 — Demo
    s = add_content_slide(prs)
    add_label(s, "09 · Demo")
    add_takeaway(s, "One meter, five appliances, four scenes; 21/21 API checks.")
    add_image_fit(s, FIGS / "fig_demo_collage.png", y=1.18, h=5.80)

    # Detailed speaker notes answer each reviewer comment.
    notes = [
        "Review-response deck only. It follows the same Corbel/teal visual language as the group midterm deck and removes dates and page numbers.",
        "Reviewer comment 1: the earlier deck showed 3 epochs and train loss only. This page shows the full 8-epoch histories for all five appliances, with validation loss and a validation Event-F1 curve. Validation plateaus on several loads; automatic early stopping is not implemented, so the report states that limitation instead of hiding it.",
        "Reviewer comment 2: sample counts. Five household appliances are trained; the right panel gives ON share and positive windows. Microwave is ON only 0.39% of the time and has 34 positive test windows, so it is a rare-event problem rather than a general regression failure.",
        "Reviewer comments 2–3: WHITED has 994 start-up recordings, 100 devices and 40 classes. Only 18 of 40 classes have more than one device and can be evaluated; 22 are train-only. The strict 20-device hold-out gives 44.1% top-1 and 71.8% top-3; the errors are physically similar heating loads and switched-mode power supplies. This is a device-hold-out classification number, not a NILM Event F1.",
        "Reviewer comment 3: microwave. The best threshold on validation reaches only about 0.52 Event F1, so threshold tuning cannot create missing detections. A 25× positive-weighted MSE raises Event F1 from 0.407 to 0.494 and recall from 0.43 to 0.68, with precision roughly flat and MAE 5.91→6.97 W. It is an offline experiment, not yet deployed.",
        "Reviewer comment 4: architecture. Input is a 1×599 mains window. Baseline: five Conv1D layers, k=5, 30→50 channels, flatten 50×599, FC1024. Proposed: k=5 stem with 32 channels, four dilated blocks with rates 1/2/4/8, channel squeeze-excite 32→8→32, temporal attention with k=1 softmax, then FC512. Both output one scalar at the centre; 30.7M vs 9.8M parameters.",
        "Reviewer comment 5: three models, two F1 views. Attention reaches 0.797 Event / 0.762 State and 10.45 W MAE; baseline 0.789 / 0.790 and 12.45 W; dilated 0.786 / 0.733. Attention wins Event and MAE, baseline still wins State. Seq2Seq is not yet trained; it is future work.",
        "Reviewer comment 6: red circles. The mains is high but the predicted appliance is near zero. At 90–120 min the dishwasher truth is about 1.1 kW while the model gives about 0.2 kW. The average residual is only 174 W, so the total power is not missing: the model fails to attribute it. This is an event-recall problem, not an unmeasured load.",
        "Reviewer comments 3 and 6: why the claim is conditional. On House 2, attention has lower MAE (13.97 vs 15.06 W) but baseline has higher Event F1 (0.814 vs 0.775); baseline also keeps State F1. WHITED is only 18 evaluable classes out of 40, so 44.1% is a strict device-hold-out number, not a general accuracy claim. The honest conclusion is a trade-off, not a universal win.",
        "Reviewer comment on demo: four scenes on one API — select building/meter, replay, evaluation/analytics, mobile H5. The current branch runs 21/21 API checks; model artifacts are not committed. This is the live-demo storyboard; a recording is the next delivery step.",
    ]
    for slide, note in zip(prs.slides, notes):
        slide.notes_slide.notes_text_frame.text = note

    prs.save(OUT)
    print("wrote", OUT, "slides", len(prs.slides))


if __name__ == "__main__":
    build()
