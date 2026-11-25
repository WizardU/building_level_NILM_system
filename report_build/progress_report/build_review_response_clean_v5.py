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
OUT = ROOT / "NILM_Review_Response_11.25_v6.pptx"

FONT = "Calibri"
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
    add_text(slide, text, 0.62, 0.55, 12.1, 0.55, 15.2, NAVY, True)


def add_detail(slide, text):
    add_text(slide, text, 0.62, 1.12, 12.1, 0.44, 10.8, BODY)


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
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        p.space_before = Pt(0)
        p.space_after = Pt(0)
        r = p.add_run()
        r.text = line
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
    add_label(s, "04 · Architecture")
    add_text(s, "Baseline CNN vs Proposed Attention", 0.62, 0.54, 12.0, 0.42, 24, NAVY, True)
    add_text(s, "Same input and output; different temporal path. Colored blocks follow the WHITED flow style.", 0.62, 1.00, 12.0, 0.28, 10.8, MUTED)

    pink = RGBColor(0xF4, 0xB8, 0xB8)
    blue = RGBColor(0xBD, 0xD7, 0xEE)
    orange = RGBColor(0xF8, 0xCB, 0xAD)
    green = RGBColor(0xC6, 0xE0, 0xB4)
    grey_line = RGBColor(0x7F, 0x7F, 0x7F)

    # shared input
    add_round_box(s, "1 × 599\nmains window", 0.55, 3.12, 1.90, 0.92, fill=pink, border=RGBColor(0xC9, 0x7B, 0x7B), size=11, bold=True)
    # branch line
    add_rect(s, 2.48, 1.92, 0.035, 2.65, grey_line)
    add_rect(s, 2.50, 1.92, 0.38, 0.035, grey_line)
    add_rect(s, 2.50, 4.54, 0.38, 0.035, grey_line)
    add_down_arrow(s, 2.43, 2.28, 0.16, 0.18)
    add_down_arrow(s, 2.43, 4.02, 0.16, 0.18)

    add_text(s, "Baseline CNN · 30.7M", 3.02, 1.22, 3.6, 0.28, 12, TEAL_DARK, True)
    add_text(s, "Attention · 9.8M", 3.02, 3.95, 3.6, 0.28, 12, TEAL_DARK, True)

    base = [
        (3.02, "5 × Conv1D\nk=5 · 30→50"),
        (4.92, "Flatten\n50 × 599"),
        (6.82, "FC 1024"),
        (8.72, "Output 1"),
    ]
    for i, (x, text) in enumerate(base):
        add_round_box(s, text, x, 1.62, 1.66, 0.86, fill=blue, border=RGBColor(0x8E, 0xB4, 0xD2), size=9.4)
        if i < len(base) - 1:
            add_arrow(s, x + 1.70, 1.95, 0.18, 0.18)
    add_text(s, "flatten all 50×599 features", 8.72, 2.58, 3.7, 0.24, 8.8, MUTED)

    att = [
        (3.02, "Stem\nk=5 · 32"),
        (4.55, "4 × DilatedBlock\nk=5 · d=1/2/4/8"),
        (6.08, "Channel SE\n32→8→32"),
        (7.61, "Temporal attention\nk=1 · softmax"),
        (9.14, "FC 512"),
        (10.67, "Output 1"),
    ]
    for i, (x, text) in enumerate(att):
        add_round_box(s, text, x, 4.38, 1.36, 0.86, fill=orange, border=RGBColor(0xD6, 0x9A, 0x73), size=8.4)
        if i < len(att) - 1:
            add_arrow(s, x + 1.40, 4.71, 0.14, 0.16)
    add_text(s, "long-range context + attention", 6.08, 5.32, 4.6, 0.24, 8.8, MUTED)

    add_round_box(s, "One scalar\nper appliance", 11.40, 3.12, 1.35, 0.92, fill=green, border=RGBColor(0x8F, 0xB8, 0x6E), size=8.8, bold=True)

    add_rect(s, 0.62, 5.93, 12.0, 0.95, PALE, BORDER, radius=0.05, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    add_text(s, "Why this comparison: baseline flattens 50×599 features after five conv layers; attention keeps the sequence, adds four dilation rates for long cycles, then channel/temporal attention before a compact FC. Dilation alone reaches .786 Event (below baseline .789); attention reaches .797 Event / 10.45 W MAE, while baseline keeps State .790 vs .762. This is the implemented version of the whiteboard sketch: input → conv/dilated blocks → attention → scalar.", 0.78, 6.00, 11.7, 0.82, 9.4, BODY)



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


def add_bullets(slide, items, x, y, w, h, size=10.5, color=BODY, bullet_color=TEAL_DARK):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_before = Pt(0)
        p.space_after = Pt(6)
        p.line_spacing = 1.05
        r1 = p.add_run()
        r1.text = "•  "
        r1.font.name = FONT
        r1.font.size = Pt(size)
        r1.font.bold = True
        r1.font.color.rgb = bullet_color
        r2 = p.add_run()
        r2.text = item
        r2.font.name = FONT
        r2.font.size = Pt(size)
        r2.font.color.rgb = color


def build_next_ukdale(prs):
    s = add_white_slide(prs)
    add_label(s, "09 · Next · UK-DALE")
    add_takeaway(s, "Why these steps, and what they fix.")
    add_text(s, "Why now", 0.62, 1.28, 5.8, 0.32, 16, TEAL_DARK, True)
    add_bullets(s, [
        "+0.008 Event is one seed with overlapping windows; no CI, so it is not a proven advantage.",
        "State .762 vs .790 and House-2 Event .775 vs .814: baseline still wins some regimes.",
        "Threshold is tuned for Event only; fridge and microwave are the per-appliance losses.",
    ], 0.68, 1.72, 5.8, 2.55, size=12.6)
    add_text(s, "What improves vs current", 6.78, 1.28, 5.8, 0.32, 16, TEAL_DARK, True)
    add_bullets(s, [
        "3 seeds + paired CI turns a point estimate into a defensible mean±SD.",
        "Dual threshold / PR + event post-processing balances State and Event instead of Event only.",
        "Per-appliance selection uses baseline where it wins; fine-tune/adaptation reduces House-2 shift.",
    ], 6.84, 1.72, 5.8, 2.55, size=12.6)
    add_rect(s, 0.62, 4.65, 12.0, 1.10, PALE, BORDER, radius=0.05, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    add_text(s, "Current: attention wins Event/MAE only slightly; baseline wins State and House-2 Event. Expected after these steps: either a defensible advantage, or a clearly documented trade-off — not a larger number without evidence.", 0.80, 4.75, 11.6, 0.90, 11.8, BODY)
    add_text(s, "No roadmap, no timeline: do the evidence first; only then add model capacity.", 0.62, 5.98, 12.0, 0.32, 11.2, MUTED)


def build_next_microwave(prs):
    s = add_white_slide(prs)
    add_label(s, "10 · Next · Microwave")
    add_takeaway(s, "Why 25× is not enough, and what changes.")
    add_text(s, "Why it is still low", 0.62, 1.28, 5.8, 0.32, 16, TEAL_DARK, True)
    add_bullets(s, [
        "34 positives and 1–3 min bursts: 25× shifts recall .43→.68, but precision stays .39 and MAE 5.91→6.97 W.",
        "Window-level threshold cannot enforce event duration; predictions fragment or vanish at boundaries.",
        "The gain is recall-only, not a better precision–recall operating point.",
    ], 0.68, 1.72, 5.8, 2.55, size=12.6)
    add_text(s, "What improves vs current", 6.78, 1.28, 5.8, 0.32, 16, TEAL_DARK, True)
    add_bullets(s, [
        "Hysteresis + dwell time + gap filling removes fragmented false ONs; PR curve chooses the operating point.",
        "Event-centred sampling/focal loss targets burst boundaries; two-stage ON/OFF separates detection from power.",
        "U-Net/TCN preserves sharp edges; baseline/ensemble (0.439) is the fallback if still below target.",
    ], 6.84, 1.72, 5.8, 2.55, size=12.6)
    add_rect(s, 0.62, 4.65, 12.0, 1.10, PALE_RED, RGBColor(0xE7, 0xB8, 0xB8), radius=0.05, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    add_text(s, "Current: .494 Event / .68 recall / .39 precision. Expected: a better precision–recall balance, not just higher recall; if still low, report the PR curve and use baseline/ensemble instead of overclaiming.", 0.80, 4.75, 11.6, 0.90, 11.8, RED, True)
    add_text(s, "Priority without retraining: hysteresis/dwell/PR. Then event sampling → two-stage → segmentation.", 0.62, 5.98, 12.0, 0.32, 11.2, MUTED)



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

    build_next_ukdale(prs)
    build_next_microwave(prs)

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
        "Next UK-DALE: the current +0.008 Event margin is not yet proven; 3-seed/CI, dual threshold, event post-processing and per-appliance selection turn it into a defensible claim or a documented trade-off.",
        "Next microwave: 25× improved recall but not precision; hysteresis/dwell time, event-centred sampling, two-stage detection and segmentation target the precision–recall balance; baseline/ensemble is the fallback.",
    ]
    for slide, note in zip(prs.slides, notes):
        slide.notes_slide.notes_text_frame.text = note

    prs.save(OUT)
    print("wrote", OUT, "slides", len(prs.slides))


if __name__ == "__main__":
    build()
