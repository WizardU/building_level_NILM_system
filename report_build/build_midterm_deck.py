"""Build the midterm defence deck (8 slides) for FYP-042.

Content is generated from the same evidence as the report: platform-level scope,
end-to-end pipeline, accuracy snapshot, coverage decomposition, checkpoint-
selection sensitivity, REDD split degeneracy, and the Q&A boundary sheet.

Run from the workspace root:
    python NILM/report_build/build_midterm_deck.py
"""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(r"D:\desktop\CS\NILM_Portable_2026-11-25")
OUT = ROOT / "docs" / "FYP-042_Midterm_Defence.pptx"

NAVY = RGBColor(0x14, 0x2C, 0x4F)
BLUE = RGBColor(0x1F, 0x6F, 0xD0)
GREY = RGBColor(0x45, 0x4F, 0x59)
LIGHT_GREY = RGBColor(0x8A, 0x94, 0xA0)
RED = RGBColor(0xC0, 0x39, 0x2B)
GREEN = RGBColor(0x1E, 0x7A, 0x46)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT = RGBColor(0xF2, 0xF4, 0xF7)
BLUE_LIGHT = RGBColor(0xE8, 0xF0, 0xFB)
RED_LIGHT = RGBColor(0xFD, 0xEC, 0xE9)
GREEN_LIGHT = RGBColor(0xE9, 0xF4, 0xEE)


def title_band(slide, title: str, subtitle: str | None = None) -> None:
    band = slide.shapes.add_shape(1, 0, 0, Inches(13.333), Inches(1.0))
    band.fill.solid()
    band.fill.fore_color.rgb = NAVY
    band.line.fill.background()
    box = slide.shapes.add_textbox(Inches(0.42), Inches(0.10), Inches(12.5), Inches(0.60))
    run = box.text_frame.paragraphs[0].add_run()
    run.text = title
    run.font.size = Pt(24)
    run.font.bold = True
    run.font.color.rgb = WHITE
    if subtitle:
        sub = slide.shapes.add_textbox(Inches(0.44), Inches(0.66), Inches(12.4), Inches(0.30))
        sub_run = sub.text_frame.paragraphs[0].add_run()
        sub_run.text = subtitle
        sub_run.font.size = Pt(12.5)
        sub_run.font.color.rgb = RGBColor(0xC7, 0xD4, 0xE6)


def footer(slide, text: str) -> None:
    box = slide.shapes.add_textbox(Inches(0.42), Inches(7.10), Inches(12.5), Inches(0.28))
    run = box.text_frame.paragraphs[0].add_run()
    run.text = text
    run.font.size = Pt(9)
    run.font.color.rgb = LIGHT_GREY


def bullets(slide, x, y, w, h, items: list[tuple[str, float, bool, RGBColor]]) -> None:
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    first = True
    for text, size, bold, color in items:
        paragraph = frame.paragraphs[0] if first else frame.add_paragraph()
        first = False
        paragraph.space_after = Pt(6)
        run = paragraph.add_run()
        run.text = text
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color


def callout(slide, x, y, w, h, heading: str, body: str, color: RGBColor, fill: RGBColor) -> None:
    box = slide.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
    box.fill.solid()
    box.fill.fore_color.rgb = fill
    box.line.color.rgb = color
    frame = box.text_frame
    frame.word_wrap = True
    frame.vertical_anchor = MSO_ANCHOR.TOP
    frame.margin_top = Inches(0.12)
    frame.margin_left = Inches(0.15)
    frame.margin_right = Inches(0.15)
    paragraph = frame.paragraphs[0]
    paragraph.space_after = Pt(3)
    run = paragraph.add_run()
    run.text = heading
    run.font.size = Pt(12.5)
    run.font.bold = True
    run.font.color.rgb = color
    second = frame.add_paragraph()
    run2 = second.add_run()
    run2.text = body
    run2.font.size = Pt(10.5)
    run2.font.color.rgb = NAVY


def table(slide, rows: list[list[str]], x, y, w, col_widths: list[float], size: float = 10.5,
          highlight_rows: tuple[int, ...] = (), header: bool = True) -> None:
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(0.32 * len(rows)))
    tbl = shape.table
    for index, width in enumerate(col_widths):
        tbl.columns[index].width = Inches(width)
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            cell = tbl.cell(r, c)
            cell.text = ""
            paragraph = cell.text_frame.paragraphs[0]
            paragraph.alignment = PP_ALIGN.CENTER if c else PP_ALIGN.LEFT
            run = paragraph.add_run()
            run.text = value
            run.font.size = Pt(size if r else size + 0.5)
            run.font.bold = (header and r == 0) or r in highlight_rows
            run.font.color.rgb = WHITE if (header and r == 0) else (NAVY if r in highlight_rows else GREY)
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if (header and r == 0) else (LIGHT if r in highlight_rows else WHITE)


def new_slide(deck) -> object:
    return deck.slides.add_slide(deck.slide_layouts[6])


def main() -> None:
    deck = Presentation()
    deck.slide_width = Inches(13.333)
    deck.slide_height = Inches(7.5)

    # ---------------------------------------------------------------- 1 title
    slide = new_slide(deck)
    band = slide.shapes.add_shape(1, 0, 0, Inches(13.333), Inches(3.1))
    band.fill.solid()
    band.fill.fore_color.rgb = NAVY
    band.line.fill.background()
    box = slide.shapes.add_textbox(Inches(0.7), Inches(1.0), Inches(11.9), Inches(1.2))
    run = box.text_frame.paragraphs[0].add_run()
    run.text = "Building-Level NILM System"
    run.font.size = Pt(40)
    run.font.bold = True
    run.font.color.rgb = WHITE
    sub = slide.shapes.add_textbox(Inches(0.72), Inches(2.15), Inches(11.9), Inches(0.8))
    sub_run = sub.text_frame.paragraphs[0].add_run()
    sub_run.text = "Midterm defence — platform-level building NILM, coverage-aware evaluation, honest boundaries"
    sub_run.font.size = Pt(16)
    sub_run.font.color.rgb = RGBColor(0xC7, 0xD4, 0xE6)
    bullets(slide, 0.7, 3.5, 11.9, 3.0, [
        ("Where we are: end-to-end pipeline (L1) and a measured baseline (L2) are done; the platform-level "
         "building model is a working skeleton (L3); coverage-aware evaluation and cross-building robustness "
         "(L4–L5) are the W5–W8 work.", 14, False, GREY),
        ("What this deck answers: what the system is, what it measures, what it does not claim, and how the "
         "next phase closes the gaps.", 14, False, GREY),
        ("FYP-042  |  oral defence 2026-12-07  |  report version v1.0 (2026-11-30)", 12, True, BLUE),
    ])

    # ------------------------------------------------------- 2 what it is
    slide = new_slide(deck)
    title_band(slide, "What \u201cbuilding-level\u201d means here", "Platform-level hierarchy with per-meter disaggregation — not single-meter whole-building decomposition")
    bullets(slide, 0.45, 1.30, 7.4, 5.4, [
        ("Definition", 16, True, NAVY),
        ("Buildings \u2192 floors \u2192 zones \u2192 meters. Every meter runs its own five-appliance disaggregation; "
         "building and floor totals are sums of meters, never cross-meter inference.", 12.5, False, GREY),
        ("Aggregation rule", 16, True, NAVY),
        ("building total = \u03a3 meters; floor total = \u03a3 meters on the floor. Modelled coverage and the "
         "unmodelled residual are reported per meter.", 12.5, False, GREY),
        ("Out of scope (and why)", 16, True, NAVY),
        ("Single-meter whole-building decomposition (HVAC, lighting circuits, lifts) needs a dataset with a "
         "building aggregate plus category labels; none of the reviewed public datasets provides it. The only "
         "building-scale set (BLOND, nine offices) is outside this cycle's data budget, and the five residential "
         "classes already cover only 31.3 % of a house's mean power.", 12.5, False, GREY),
    ])
    rows = [
        ["level", "example"],
        ["Building", "Building A"],
        ["Floor", "Floor 1"],
        ["Zone", "Kitchen"],
        ["Meter", "meter :1 (UK-DALE H1)"],
        ["Appliances", "fridge / kettle / microwave / dishwasher / washing machine"],
    ]
    table(slide, rows, 8.1, 1.45, 4.8, [1.25, 3.55], 10.5, highlight_rows=(4,))
    callout(slide, 8.1, 3.9, 4.8, 2.4, "Why this definition is defensible",
            "It matches what the data can support: per-household/per-circuit meters are everywhere in the "
            "datasets we have, while building aggregate-plus-label data is not public. It also keeps the "
            "claim testable: every building number is a sum of measured meters, and every meter has a "
            "reported coverage and residual.", BLUE, BLUE_LIGHT)
    footer(slide, "Report \u00a72 Change 4, \u00a73.1  |  COMPARABILITY.md  |  PLAN_AND_RISKS.md（§C 任务清单）")

    # ------------------------------------------------------------ 3 pipeline
    slide = new_slide(deck)
    title_band(slide, "The pipeline: raw HDF5 \u2192 meter-level appliance estimates", "One stack, two task heads (disaggregation + load identification)")
    stages = [
        ("0  Data", "UK-DALE 5.9 GB\nREDD 0.4 GB\nWHITED 1339 FLAC\nPLAID 719 records"),
        ("1  Preprocess", "6 s resample, clean\n70/15/15 chronological\nW=599 windows\nstride 30"),
        ("2  Train", "baseline / dilated /\nattention (9.8\u201330.7 M)\nMSE & weighted Huber\nselected on val MAE"),
        ("3  Evaluate", "MAE / RMSE / SAE\nState F1 / Event F1\n3 seeds mean\u00b1SD\nHouse 2 cross-house"),
        ("4  Export & serve", "ONNX + per-appliance\nmanifest (SHA, threshold)\nFastAPI 38 paths\n/readyz reports model"),
        ("5  Present", "per-meter estimates\ndaily kWh, events, alerts\nbuilding = \u03a3 meters\ncoverage + residual"),
    ]
    for index, (name, detail) in enumerate(stages):
        x = 0.35 + index * 2.13
        box = slide.shapes.add_shape(1, Inches(x), Inches(1.45), Inches(1.95), Inches(1.55))
        box.fill.solid()
        box.fill.fore_color.rgb = BLUE_LIGHT if index % 2 == 0 else LIGHT
        box.line.color.rgb = BLUE if index in (1, 2, 3) else LIGHT_GREY
        frame = box.text_frame
        frame.word_wrap = True
        head = frame.paragraphs[0]
        head.alignment = PP_ALIGN.CENTER
        run = head.add_run()
        run.text = name
        run.font.size = Pt(11.5)
        run.font.bold = True
        run.font.color.rgb = NAVY
        body = frame.add_paragraph()
        body.alignment = PP_ALIGN.CENTER
        run2 = body.add_run()
        run2.text = detail
        run2.font.size = Pt(9)
        run2.font.color.rgb = GREY
        if index < len(stages) - 1:
            arrow = slide.shapes.add_textbox(Inches(x + 1.97), Inches(2.0), Inches(0.2), Inches(0.3))
            arrow_run = arrow.text_frame.paragraphs[0].add_run()
            arrow_run.text = "\u2192"
            arrow_run.font.size = Pt(14)
            arrow_run.font.color.rgb = BLUE
    rows = [
        ["quantity", "value"],
        ["UK-DALE training / test windows", "60,797 / 13,013 per appliance"],
        ["input window", "599 samples \u2248 1 hour at 6 s"],
        ["served models", "5 ONNX (one per appliance), CPU inference"],
        ["API surface", "38 paths / 50 operations, 21 automated checks"],
        ["end-to-end latency", "disaggregation overview \u2248 56 ms"],
    ]
    table(slide, rows, 0.4, 3.35, 7.0, [2.7, 4.3], 10.5, highlight_rows=(2,))
    callout(slide, 7.7, 3.35, 5.2, 3.0, "Two task heads, one stack",
            "Disaggregation (UK-DALE, REDD) predicts appliance power from a meter stream; classification "
            "(WHITED, PLAID) identifies an appliance from V-I signatures. Both share the same data, "
            "evaluation and serving infrastructure, which is why one system can be demonstrated end-to-end "
            "on four datasets.", BLUE, BLUE_LIGHT)
    footer(slide, "docs/PIPELINE_END_TO_END.md  |  ml/checkpoints/model_manifest.json  |  scripts/smoke_api.py")

    # ------------------------------------------------------ 4 accuracy snapshot
    slide = new_slide(deck)
    title_band(slide, "Accuracy snapshot (what we can defend)", "All disaggregation numbers: 8 epochs, seed 42, frozen commit b75abb4 — single seed, and we say so")
    rows = [
        ["setting", "MAE (W)", "Event F1", "State F1"],
        ["UK-DALE H1 — attention", "10.45", "0.797", "0.762"],
        ["UK-DALE H1 — baseline", "12.45", "0.789", "0.790"],
        ["House 2 (unseen house) — attention", "13.97", "0.775", "0.667"],
        ["House 2 (unseen house) — baseline", "15.06", "0.814", "0.705"],
        ["WHITED (40 classes, 20 unseen devices)", "top-1 44.1 %", "top-3 71.8 %", "macro-F1 27.0 %"],
        ["PLAID (11 classes, grouped holdout)", "top-1 61.0 %", "top-3 85.3 %", "macro-F1 65.0 %"],
    ]
    table(slide, rows, 0.45, 1.35, 7.5, [3.5, 1.35, 1.35, 1.35], 10.5, highlight_rows=(1, 2))
    bullets(slide, 8.25, 1.40, 4.6, 5.2, [
        ("Reading the table", 16, True, NAVY),
        ("Attention beats baseline on MAE and Event F1 at the same epoch budget; baseline keeps the higher "
         "State F1 and generalises better to House 2 — we report both.", 12, False, GREY),
        ("WHITED/PLAID are classification, not disaggregation; they are shown as a separate task.", 12, False, GREY),
        ("What is NOT in this table", 16, True, RED),
        ("REDD cross-building: the packaged test building has no dishwasher (0.00 % ON) and no washing-machine "
         "(0.02 % ON) activity, so cross-building MAE there measures \u201cpredicting zero\u201d. It is being replaced "
         "by a per-appliance leave-one-building-out design in W5.", 12, False, GREY),
        ("3-seed mean\u00b1SD: scheduled for the same week; the current table is the frozen single-seed measurement.", 12, False, GREY),
    ])
    footer(slide, "Report \u00a75.1–\u00a75.3  |  ml/checkpoints/ablation_metrics.json, cross_house_house2.json, whited_metrics.json, plaid_metrics.json")

    # --------------------------------------------------------- 5 coverage
    slide = new_slide(deck)
    title_band(slide, "The honest number: coverage = 31.3 %", "Five classes explain under a third of a house's mean power; the rest is reported as residual, not hidden")
    big1 = slide.shapes.add_textbox(Inches(0.5), Inches(1.25), Inches(3.6), Inches(1.0))
    r1 = big1.text_frame.paragraphs[0].add_run()
    r1.text = "31.3 %"
    r1.font.size = Pt(44)
    r1.font.bold = True
    r1.font.color.rgb = BLUE
    lab = slide.shapes.add_textbox(Inches(0.55), Inches(2.15), Inches(3.6), Inches(0.4))
    lr = lab.text_frame.paragraphs[0].add_run()
    lr.text = "modelled (101.8 W of 325.0 W)"
    lr.font.size = Pt(12)
    lr.font.color.rgb = GREY
    big2 = slide.shapes.add_textbox(Inches(4.35), Inches(1.25), Inches(3.6), Inches(1.0))
    r2 = big2.text_frame.paragraphs[0].add_run()
    r2.text = "68.7 %"
    r2.font.size = Pt(44)
    r2.font.bold = True
    r2.font.color.rgb = RED
    lab2 = slide.shapes.add_textbox(Inches(4.4), Inches(2.15), Inches(3.6), Inches(0.4))
    lr2 = lab2.text_frame.paragraphs[0].add_run()
    lr2.text = "unmodelled residual"
    lr2.font.size = Pt(12)
    lr2.font.color.rgb = GREY
    rows = [
        ["component (UK-DALE H1, Jan\u2013Jun 2014)", "W", "share"],
        ["five target classes", "111.2", "31.5 %"],
        ["lighting (circuit + lamps)", "\u2248 48.8", "13.8 %"],
        ["computing / network", "\u2248 64.6", "18.3 %"],
        ["AV (TV, amp, sub, hifi)", "\u2248 24.0", "6.8 %"],
        ["other metered circuits", "\u2248 58.0", "16.5 %"],
        ["unmetered gap", "\u2248 50", "14.5 %"],
    ]
    table(slide, rows, 0.5, 2.85, 7.0, [4.2, 1.3, 1.5], 10, highlight_rows=(1,))
    bullets(slide, 7.85, 2.85, 5.0, 3.9, [
        ("Why this matters", 15, True, NAVY),
        ("54 % of the residual is load that is already metered but has no model class — it is a coverage "
         "gap, not a data gap.", 11.5, False, GREY),
        ("W5 goal: add lighting, computing and AV classes \u2192 coverage \u2265 60 %, with sum-to-mains constraint.", 11.5, False, GREY),
        ("REDD confirms the rule: sub-metering density varies from 70.9 % (b1) to 5.7 % (b5), so coverage "
         "must be reported per building.", 11.5, False, GREY),
    ])
    footer(slide, "scripts/ukdale_channel_usage.py, redd_channel_usage.py  |  data/processed/*_channel_usage.json  |  docs/PLAN_AND_RISKS.md（§B 改进目标） R1")

    # ---------------------------------------------- 6 selection sensitivity
    slide = new_slide(deck)
    title_band(slide, "The reported \u221216.1 % is protocol-dependent", "Checkpoint selection on validation Event F1 leaves the test MAE to chance")
    bullets(slide, 0.45, 1.35, 6.4, 5.3, [
        ("Mechanism", 16, True, NAVY),
        ("For every run the midterm kept the epoch with the highest validation Event F1.", 12.5, False, GREY),
        ("Across those epochs Event F1 is flat (0.828\u20130.837) while validation MAE moves between 19.4 and 24.8 W.", 12.5, False, GREY),
        ("Three identical retrainings (same seed/data/code) gave 18.9 / 22.2 / 22.3 W test MAE on the fridge baseline.", 12.5, False, GREY),
        ("What we report instead", 16, True, NAVY),
        ("Deterministic rule: highest validation Event F1 within a 95 % floor, then lowest validation MAE; "
         "3 seeds with mean\u00b1SD; the protocol is registered before the run.", 12.5, False, GREY),
    ])
    rows = [
        ["protocol", "per-appliance", "aggregate"],
        ["best val Event F1 (report)", "+3.3 %", "+2.1 %"],
        ["best val MAE", "+5.4 %", "+3.3 %"],
        ["+ SWA(3), 5 seeds", "+5.1 %", "+2.5 %"],
        ["+ per-appliance routing", "+6.6 %", "+5.2 %"],
    ]
    table(slide, rows, 7.1, 1.45, 5.8, [3.1, 1.5, 1.2], 11, highlight_rows=(1, 4))
    callout(slide, 7.1, 3.55, 5.8, 2.6, "The \u226510 % commitment is not met",
            "On the frozen 60 k-window dataset the real advantage is \u224813\u20136.6 % depending on protocol, not "
            "16.1 %. Closing the gap is W5–W8 work (full-history data, capacity, loss), not a selection-rule "
            "choice. The number we will defend is the one with a registered protocol and seeds.",
            RED, RED_LIGHT)
    footer(slide, "NILM/REPRODUCIBILITY_FINDING.md \u00a71–\u00a72  |  docs/NILM_Selection_Sensitivity_Defence.pptx (details)")

    # ----------------------------------------------- 7 REDD split degeneracy
    slide = new_slide(deck)
    title_band(slide, "REDD: the packaged split cannot test two of three appliances", "Cross-building evidence requires a test building where the appliance actually runs")
    rows = [
        ["building", "metered share", "4-target coverage", "note"],
        ["b1", "70.9 %", "34.2 %", "richest sub-metering"],
        ["b2", "26.1 %", "18.4 %", ""],
        ["b3", "35.5 %", "12.7 %", ""],
        ["b4", "38.1 %", "2.1 %", "no fridge"],
        ["b5", "5.7 %", "1.2 %", "almost no sub-metering"],
        ["b6 (test)", "51.9 %", "10.2 %", "dishwasher 0.00 %, washing 0.02 % ON, no microwave channel"],
    ]
    table(slide, rows, 0.45, 1.35, 7.4, [1.2, 1.6, 1.9, 2.7], 10, highlight_rows=(6,))
    bullets(slide, 8.1, 1.40, 4.8, 5.2, [
        ("What we observed", 16, True, NAVY),
        ("On the packaged test building every model gets Event F1 = 0 for dishwasher and washing machine: "
         "the appliances do not run there, so a near-zero predictor wins on MAE.", 12, False, GREY),
        ("The calibration threshold collapsed to 4 W for the washing machine \u2014 now blocked by a guard "
         "(positive rate < 1 % \u2192 no calibration; threshold \u2265 0.5\u03c4i).", 12, False, GREY),
        ("Plan (W5)", 16, True, GREEN),
        ("Per-appliance leave-one-building-out: each appliance is tested on a building where it has \u22651 % ON "
         "activity; coverage is reported per building.", 12, False, GREY),
    ])
    footer(slide, "data/processed/redd_building_usage.json  |  docs/PLAN_AND_RISKS.md（§B 改进目标） W-C  |  ml/eval/evaluate.py calibration guard")

    # --------------------------------------------------------- 8 Q&A boundary
    slide = new_slide(deck)
    title_band(slide, "Q&A boundary sheet", "Short answers to the five questions we expect, and the claims we will not make")
    rows = [
        ["if they ask", "answer"],
        ["Why not one meter for the whole building?",
         "No public dataset pairs a whole-building aggregate with category labels; BLOND is the only building set and is outside this cycle. At house level the five classes already cover 31.3 %."],
        ["Is 10.45 W honest?",
         "It is the frozen single-seed measurement at commit b75abb4 (attention/baseline on 13,013 test windows). The 3-seed mean\u00b1SD is the W5 deliverable and is reported alongside."],
        ["Why does baseline beat attention on House 2?",
         "Larger models do not transfer automatically; the negative result is reported in \u00a75.3. W6 runs cross-house fine-tuning as the comparison."],
        ["How many ONNX models are served?",
         "Ten exported artefacts (five attention + five baseline), five served \u2014 one per appliance, routed by model_manifest.json and reported by /readyz."],
        ["What is not done yet?",
         "Coverage-aware API, multi-meter demo, REDD LOBO, waveform CNN, real MQTT meter. Each has an owner, acceptance criteria and a week in \u00a76.1."],
    ]
    table(slide, rows, 0.45, 1.30, 12.4, [3.6, 8.8], 10, highlight_rows=())
    callout(slide, 0.45, 5.55, 12.4, 1.20, "Claims we will NOT make",
            "overall system accuracy \u2022 cross-building usable \u2022 single-meter whole-building decomposition \u2022 "
            "coverage already implemented. Each is either measured as insufficient or scheduled work.",
            RED, RED_LIGHT)
    footer(slide, "Report \u00a72 Change 4, \u00a75.3, \u00a76.1  |  docs/PLAN_AND_RISKS.md（§B 改进目标）  |  docs/CHECKLISTS.md（§一 提交清单）")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    deck.save(str(OUT))
    print(f"wrote {OUT} ({len(deck.slides)} slides)")


if __name__ == "__main__":
    main()
