"""Create the USP 8-epoch revision of the midterm progress report.

Text edits are located by paragraph prefix, not by index, because earlier edits
shift paragraph indices. The source file is never modified.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Inches, Pt

ROOT = Path(r"NILM\report_build\progress_report")
SRC = ROOT / "FYP-042Progress Report (1).docx"
OUT = ROOT / "FYP-042Progress Report (USP-8epoch).docx"
FIG = Path(r"NILM\report_build\figs\fig_training_all.png")


def set_para(par, text: str) -> None:
    runs = par.runs
    if runs:
        runs[0].text = text
        for run in runs[1:]:
            run.text = ""
    else:
        par.add_run(text)


def strip_math(par) -> None:
    for tag in ("m:oMathPara", "m:oMath"):
        for node in par._p.findall(".//" + qn(tag)):
            node.getparent().remove(node)


def replace_para(doc: Document, prefix: str, text: str) -> None:
    for par in doc.paragraphs:
        if par.text.strip().startswith(prefix):
            set_para(par, text)
            strip_math(par)
            return
    raise SystemExit(f"paragraph not found: {prefix!r}")


def set_cell(cell, text: str) -> None:
    lines = text.split("\n")
    paras = cell.paragraphs
    for idx, line in enumerate(lines):
        if idx < len(paras):
            set_para(paras[idx], line)
        else:
            new_par = cell.add_paragraph()
            new_par.style = paras[0].style if paras else None
            set_para(new_par, line)
    for par in paras[len(lines):]:
        par._element.getparent().remove(par._element)


def build() -> None:
    shutil.copyfile(SRC, OUT)
    doc = Document(OUT)

    # Abstract and status text
    replace_para(
        doc,
        "This midterm progress report evaluates",
        "This midterm progress report evaluates the implementation and preliminary verification of the "
        "Building-Level Non-Intrusive Load Monitoring (NILM) System against the seven objectives (O1–O7) "
        "defined in the November 1 proposal. As of November 30, 2026, 4 objectives are completed (O2–O5), "
        "3 are partially completed (O1, O6, O7), and 0 have missed their target. The 2×2 loss ablation "
        "completed (O4) is a negative result for weighted Huber; Redis/PostgreSQL (O6), 3-seed and "
        "cross-dataset experiments remain future work.",
    )
    replace_para(
        doc,
        "On the system engineering side",
        "On the system engineering side, the platform has transitioned from a synthetic prototype to an "
        "end-to-end pipeline operating on real datasets. Automated preprocessing pipelines were built for "
        "UK-DALE (2.6 million 6 s measurements; 60,797 training and 13,013 test windows per appliance) and "
        "WHITED (994 high-frequency 44.1 kHz transient recordings from 100 devices). Ten ONNX Seq2Point "
        "models (baseline and proposed variants across five appliances) were deployed behind a FastAPI "
        "backend—passing 21 automated API checks with a measured 40–75 ms inference range—and integrated with "
        "a Vue 3 web console and a Uni-app H5 mobile client.",
    )
    replace_para(
        doc,
        "Preliminary evaluation verifies",
        "Evaluation verifies full-stack operation while reporting the model trade-offs. On UK-DALE House 1 "
        "(8 epochs), the temporal-attention model achieves an average MAE of 10.45 W and improves Dishwasher "
        "event F1 from 0.872 to 0.895; its overall average event F1 is 0.797 (state F1: 0.762), slightly above "
        "the baseline 1D-CNN (0.789 Event F1; 0.790 State F1). Microwave remains the weak class (event F1: "
        "0.407 vs. 0.439), because it is ON only 0.39% of the time; a 25× positive-weighted MSE raises its "
        "event F1 to 0.494 in an offline experiment. On WHITED, a strict 20-unseen-device hold-out test "
        "establishes a baseline Top-1 accuracy of 44.1% (Top-3: 71.8%; Macro F1: 27.0%), with errors "
        "concentrated among physically similar heating and power-supply devices.",
    )
    replace_para(
        doc,
        "In the next phase",
        "In the next phase (W5–W8), work will focus on 3-seed mean±SD evaluation, cross-house/cross-dataset "
        "(REDD/PLAID) validation, microwave event post-processing, a raw-waveform CNN for WHITED, and "
        "completing unit tests, CI pipelines and Modbus/MQTT interfaces.",
    )
    replace_para(
        doc,
        "Self-Evaluation of Midterm Completion",
        "Self-Evaluation of Midterm Completion: Among the 7 commitments defined in the November 1 proposal, "
        "4 are completed (O2–O5), 3 are partially completed (O1, O6, O7), and 0 have missed their target. "
        "The 2×2 loss ablation completed (O4) is a negative result for weighted Huber: MSE is stronger at 8 "
        "epochs. Redis/PostgreSQL (O6), 3-seed mean±SD, REDD/PLAID benchmarking, and the WHITED raw-waveform "
        "CNN remain future work; they are reported as unfinished rather than offset by other completed work.",
    )

    replace_para(
        doc,
        "Reason: Eliminating",
        "Reason: Eliminating stack fragmentation and runtime telemetry defects across clients, and mitigating "
        "voltage-channel corruption/alignment errors in WHITED. The initial 3-epoch run was superseded by the "
        "8-epoch run; dilated convolution (O3) and the 2×2 loss ablation (O4) are now completed. W5 focuses on "
        "3-seed evaluation and cross-dataset generalization rather than re-running the midterm training set.",
    )

    # M2 / M3 module descriptions (must stay separate)
    replace_para(
        doc,
        "M2 — Seq2Point Modeling",
        "M2 — Seq2Point Modeling & ONNX Export (Owner: U SENGPAN; Status: Completed v0.1 — 10 ONNX models; "
        "8 epochs): Trains five appliance-specific N-to-1 models across baseline and temporal-attention "
        "variants on UK-DALE House 1 and exports 10 ONNX artifacts. The 8-epoch test results are MAE 10.45 W / "
        "Event F1 0.797 for attention and 12.45 W / 0.789 for baseline. W5+ improvements are owned by Yang Yifei.",
    )
    replace_para(
        doc,
        "M3 — FastAPI Backend",
        "M3 — FastAPI Backend, Replay Adapter & ONNX Serving API (Owner: U SENGPAN; Status: Completed for "
        "SQLite demo — 21 API checks passing): Implements contract-first RESTful endpoints defined in "
        "openapi/NILM.json across 9 routers (Auth, Buildings, Meters, Measurements, Events, Disaggregation, "
        "Appliances, Analytics, Datasets), manages the UK-DALE replay adapter (14,400 preloaded samples), "
        "persists logs in SQLite, and serves M2 ONNX models via ONNX Runtime at 40–75 ms measured latency. "
        "Interface out: Authenticated JSON responses (live/disaggregated power in Watts, ON/OFF events, "
        "MAE/F1 metrics, energy bills, and alerts) to M4 and M5.",
    )
    replace_para(
        doc,
        "Consistency Statement:",
        "Consistency Statement: All UK-DALE load disaggregation metrics (MAE, Event F1, State F1), ONNX "
        "Runtime latency measurements (40–75 ms), automated API check results (21/21 passing), and WHITED "
        "device-hold-out baseline scores reported in §5 were generated directly by the evaluation scripts and "
        "serialized models at the commits/tags listed in Table 4.1. This report does not cite any experimental "
        "values that cannot be traced to the repository commits above.",
    )

    # Section 5
    replace_para(
        doc,
        "Using 2.6 million",
        "Using 2.6 million 6 s mains and sub-metered readings across five target appliances (Fridge, Kettle, "
        "Microwave, Dishwasher, Washing Machine), the time series is partitioned chronologically (70/15/15 "
        "train/validation/test) prior to window slicing (W = 599), yielding 60,797 training windows and "
        "13,013 held-out test windows per appliance. Z-score normalization statistics (mean, std) are fitted "
        "strictly on the training split to prevent temporal leakage. Models are trained on an NVIDIA RTX 3070 "
        "GPU for 8 epochs (seed = 42; 3-seed mean ± SD scheduled for W5).",
    )
    replace_para(
        doc,
        "Disaggregation performance is measured",
        "Disaggregation performance is measured by Mean Absolute Error (MAE, in Watts), State F1, and Event F1 "
        "(on/off transition detection), while WHITED classification reports Top-1 Accuracy, Top-3 Accuracy, and "
        "Macro F1 (formal definitions are given in Appendix C). System responsiveness is measured by ONNX "
        "Runtime inference latency (ms) and automated OpenAPI contract checks. All measurements are generated "
        "by the feat/ml-midterm evaluation scripts (b75abb4) on the deployed ONNX artifacts.",
    )
    replace_para(
        doc,
        "In accordance with midterm verification",
        "In accordance with midterm verification standards, the unfavorable or incomplete findings are analyzed "
        "below rather than masked:",
    )
    replace_para(
        doc,
        "Temporal Attention Trails",
        "Temporal Attention Leads on Event F1 and MAE, but Baseline Still Wins State F1 and Microwave Remains "
        "Weak (0.407 vs. 0.439): Temporal Attention improves Dishwasher Event F1 from 0.872 to 0.895 and reaches "
        "0.797 average Event F1 / 10.45 W MAE vs. baseline 0.789 / 12.45 W. However, baseline keeps the higher "
        "State F1 (0.790 vs. 0.762), and attention still trails on Microwave.",
    )
    replace_para(
        doc,
        "Root Cause: First, training was capped",
        "Root Cause: First, the earlier 3-epoch run was under-converged; the final 8-epoch run removes that "
        "limitation, but baseline still wins State F1 because attention's operating point trades precision for "
        "recall. Second, microwave cycles last only tens of seconds, creating extreme positive-class sparsity "
        "inside a 599-sample (1 h) window; dilated convolution and the loss ablation are now applied, and a 25× "
        "positive-weighted MSE raises Microwave recall to 0.68 (Event F1 0.494 offline) without improving precision.",
    )
    replace_para(
        doc,
        "Next-Period Action: Integrate",
        "Next-Period Action: Use the 25× positive-weighted MSE and event-level post-processing to improve "
        "microwave recall, then run 3-seed evaluation and cross-dataset (REDD/PLAID) tests in W5–W6 (§6).",
    )
    replace_para(
        doc,
        "Unvalidated Items",
        "Unvalidated Items & Early Prototype Records: REDD/PLAID model benchmarking, 3-seed mean±SD, and the "
        "raw-waveform WHITED CNN have not been executed and are not claimed as passing. Cross-house UK-DALE "
        "evaluation and the 2×2 Huber ablation are completed; earlier 3-appliance prototype and synthetic-data "
        "metrics are archived in Appendix D as non-comparable exploratory baselines.",
    )
    replace_para(
        doc,
        "Figure 5.2:",
        "Figure 5.2: Eight-epoch training and validation loss curves for the five UK-DALE appliances; validation "
        "loss plateaus on several appliances while automatic early stopping is not implemented (60,797 training "
        "windows/appliance; RTX 3070; Event F1 defined in Appendix C; generated by the midterm ML branch).",
    )
    replace_para(
        doc,
        "Midterm verification confirms",
        "Midterm verification confirms that the engineering pipeline works end-to-end on real data: 2.6 million "
        "UK-DALE samples and 994 WHITED recordings are processed, 10 ONNX models serve behind FastAPI (21/21 "
        "API checks passing), and both Vue 3 Web and Uni-app H5 clients display live disaggregated streams. The "
        "8-epoch attention model reaches 0.797 Event F1 / 10.45 W MAE, slightly above the baseline 0.789 / "
        "12.45 W, while baseline retains the higher State F1 (0.790 vs. 0.762); WHITED remains at 44.1%. "
        "W5–W6 will prioritize 3-seed evaluation, cross-house/cross-dataset validation, and microwave event "
        "recall rather than adding new UI features.",
    )

    # Appendix / commit paragraphs
    replace_para(doc, "[TBD: YYF commits]", "feat/ml-midterm (b75abb4; v0.1-ml-midterm) — Seq2Point baseline/attention training, ONNX export, and evaluation scripts (U SENGPAN; midterm M2; W5+ improvements by Yang Yifei).")
    replace_para(doc, "[TBD: YSB commits]", "feat/backend-mobile (a5479d1; v0.1-backend-mobile) — FastAPI RESTful service, replay adapter, 21 API checks, and Uni-app H5 mobile client (U SENGPAN).")
    replace_para(doc, "Backend & Modeling ([TBD", "Backend & Modeling (feat/ml-midterm b75abb4; feat/backend-mobile a5479d1): Manually resolved cache, timezone, and duplicate-row defects and validated all 21 API endpoints and ONNX Runtime outputs.")
    replace_para(
        doc,
        "3-Epoch Temporal Attention Run",
        "8-Epoch Temporal Attention Run (UK-DALE House 1): The final run uses 8 epochs with per-epoch "
        "train/validation histories, yielding test Event F1 = 0.797 vs. baseline 0.789 and Microwave Event F1 = "
        "0.407. The 10 ONNX models are retained for end-to-end verification; 3-seed and cross-dataset evaluation "
        "remain scheduled for W5–W6.",
    )
    replace_para(
        doc,
        "Training Hardware",
        "Training Hardware: NVIDIA GeForce RTX 3070 GPU (UK-DALE 8-epoch training across 60,797 "
        "windows/appliance).   Software Stack: Python 3.12, PyTorch, ONNX / ONNX Runtime, NumPy / SciPy / "
        "pandas, FastAPI, SQLite, Vue 3, Vite, Pinia, Element Plus, ECharts, Uni-app, Docker / Nginx.   "
        "Reproduction Parameters: UK-DALE window length W = 599, WHITED sampling rate 44.1 kHz (994 recordings, "
        "20 held-out devices), replay buffer = 14,400 samples, random seed = 42.",
    )

    # Figure 5.2: replace the old 3-epoch picture (previous paragraph of the caption)
    caption_index = None
    for idx, par in enumerate(doc.paragraphs):
        if par.text.strip().startswith("Figure 5.2:"):
            caption_index = idx
            break
    if caption_index is None:
        raise SystemExit("Figure 5.2 caption not found")
    fig_par = doc.paragraphs[caption_index - 1]
    for run in list(fig_par.runs):
        run._r.getparent().remove(run._r)
    fig_run = fig_par.add_run()
    fig_run.add_picture(str(FIG), width=Inches(6.2))
    fig_par.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Design-decision table: remove unreproduced 18.64 ms / Redis claims
    t2 = doc.tables[2]
    set_cell(t2.rows[1].cells[2], "Requires a single forward pass per sample with compact parameter size suitable for 40–75 ms API serving while capturing ≈ 1 h appliance cycles (fridge/dishwasher).")
    set_cell(t2.rows[2].cells[2], "Decouples backend deployment from the PyTorch training stack and meets interactive dashboard latency targets (40–75 ms across 10 models; 18.64 ms not reproduced).")
    set_cell(t2.rows[4].cells[1], "FastAPI + OpenAPI (openapi/NILM.json) + SQLite (PostgreSQL/Redis deferred)")
    set_cell(t2.rows[4].cells[2], "Provides native Python integration with ONNX Runtime, automatic schema validation for parallel Web/Mobile development, and SQLite persistence for the midterm; Redis/PostgreSQL remain W7.")

    # Contributions table
    t = doc.tables[0]
    set_cell(t.rows[1].cells[2], "• Preprocessing + waveform visualization for UK-DALE/REDD/PLAID/WHITED; README.\n• Vue 3 + Pinia + Element Plus + ECharts console; Docker/Nginx.")
    set_cell(t.rows[2].cells[1], "AI & Algorithm Modeling Lead (W5+ improvements)")
    set_cell(t.rows[2].cells[2], "• W5+ improvements: 3-seed, cross-house/cross-dataset, event post-processing, WHITED CNN.\n• Final model selection and thesis claims.")
    set_cell(t.rows[2].cells[3], "[TBD: W5+ commits]")
    set_cell(t.rows[3].cells[1], "Backend & Mobile Lead + Midterm M2 Training")
    set_cell(t.rows[3].cells[2], "• FastAPI backend (9 routers, 38 paths), SQLite, replay, ONNX; 21 API checks.\n• Uni-app H5; midterm M2: 5 appliances, 8 epochs, 10 ONNX; UK-DALE/WHITED.")
    set_cell(t.rows[3].cells[3], "a5479d1 (v0.1-backend-mobile)\nb75abb4 (v0.1-ml-midterm)")

    # Objective table
    t = doc.tables[1]
    set_cell(t.rows[2].cells[2], "Completed: Baseline 1D-CNN models trained and evaluated for 5 appliances (Fridge, Kettle, Microwave, Dishwasher, Washing Machine) on UK-DALE House 1, achieving an average test-set Event F1 of 0.789 and MAE of 12.45 W.")
    set_cell(t.rows[2].cells[3], "Core baseline delivered on UK-DALE House 1; cross-house generalization is now measured on House 2 (Event F1 0.814 / MAE 15.06 W); REDD/PLAID remains W5–W6.")
    set_cell(t.rows[2].cells[4], "feat/ml-midterm (b75abb4; v0.1-ml-midterm); §5")
    set_cell(t.rows[3].cells[2], "Completed: Temporal attention trained for 8 epochs on RTX 3070, yielding avg Event F1 = 0.797, State F1 = 0.762, and MAE = 10.45 W (Dishwasher Event F1 improved 0.872 → 0.895); dilated variant also trained (Event F1 = 0.786).")
    set_cell(t.rows[3].cells[3], "Attention improves MAE by 16.1% and Event F1 by 0.008 vs. baseline, but baseline retains State F1 0.790 vs. 0.762; dilated-only does not beat baseline. Single seed 42; 3-seed remains W5.")
    set_cell(t.rows[3].cells[4], "feat/ml-midterm (b75abb4; v0.1-ml-midterm); §5")
    set_cell(t.rows[4].cells[2], "Completed: 2×2 ablation (baseline/attention × MSE/weighted Huber) executed. Attention MSE: 10.45 W / 0.797 Event F1; attention weighted Huber: 11.42 W / 0.779. Baseline MSE: 12.45 W / 0.789; baseline weighted Huber: 13.60 W / 0.751.")
    set_cell(t.rows[4].cells[3], "Negative result for weighted Huber: MSE is stronger at 8 epochs. The proposal's expected Huber improvement is not supported by this run; the negative result is retained rather than hidden.")
    set_cell(t.rows[4].cells[4], "feat/ml-midterm (b75abb4; v0.1-ml-midterm); §5")
    set_cell(t.rows[5].cells[2], "Target met on MAE: attention 10.45 W vs. baseline 12.45 W = 16.1% reduction; RMSE 62.25 vs. 62.92; SAE 0.109 vs. 0.204; Event F1 0.797 vs. 0.789; State F1 0.762 vs. 0.790. WHITED baseline: 44.1% Top-1 / 27.0% Macro F1 / 71.8% Top-3.")
    set_cell(t.rows[5].cells[3], "Microwave remains weak (Event F1 0.407 vs. baseline 0.439); a 25× positive-weighted MSE reaches 0.494 offline. Single seed 42; 3-seed mean±SD is still W5.")
    set_cell(t.rows[5].cells[4], "feat/ml-midterm (b75abb4; v0.1-ml-midterm); §5, Appendix D")
    set_cell(t.rows[6].cells[2], "Partially completed: 10 ONNX models (5 appliances × 2 variants) deployed on ONNX Runtime; FastAPI backend passes 21 automated API checks; 9 routers / 38 OpenAPI paths. SQLite is used in the midterm; Redis/PostgreSQL are not implemented. Measured inference is 40–75 ms locally; the earlier 18.64 ms value is not reproduced.")
    set_cell(t.rows[6].cells[3], "SQLite demo and ONNX serving work; Redis/PostgreSQL, database migration scripts and CI automation remain W7. The 40–75 ms range replaces the unreproduced 18.64 ms claim.")
    set_cell(t.rows[6].cells[4], "feat/backend-mobile (a5479d1; v0.1-backend-mobile); 21 API check log")
    set_cell(t.rows[7].cells[4], "Web: b7bb4ed, 3524e08, 8535257, fa79c29, 57b9f94 (v0.1-web);\nMobile: feat/backend-mobile (a5479d1; v0.1-backend-mobile)")

    # Module table
    t = doc.tables[3]
    set_cell(t.rows[3].cells[3], "feat/ml-midterm (b75abb4; v0.1-ml-midterm)")
    set_cell(t.rows[3].cells[4], "U SENGPAN")
    set_cell(t.rows[3].cells[5], "Trains 5 appliance-specific N-to-1 models across 2 variants on UK-DALE House 1 (8 epochs) and exports 10 .onnx artifacts.")
    set_cell(t.rows[4].cells[3], "feat/ml-midterm (b75abb4; v0.1-ml-midterm)")
    set_cell(t.rows[4].cells[4], "U SENGPAN")
    set_cell(t.rows[4].cells[5], "Computes MAE, RMSE, SAE, Event F1 and State F1 on UK-DALE (13,013 test windows/appliance) and 20-device hold-out metrics on WHITED.")
    set_cell(t.rows[5].cells[2], "Completed (SQLite)")
    set_cell(t.rows[5].cells[3], "feat/backend-mobile (a5479d1; v0.1-backend-mobile)")
    set_cell(t.rows[5].cells[5], "Implements 9 routers / 38 OpenAPI paths, SQLite, replay adapter (14,400 samples), ONNX Runtime serving, and 21 automated API checks; no Redis/PostgreSQL in the midterm.")
    set_cell(t.rows[11].cells[3], "feat/backend-mobile (a5479d1; v0.1-backend-mobile)")
    set_cell(t.rows[11].cells[4], "U SENGPAN")
    new_row = t.add_row()
    for idx, value in enumerate(["M2", "W5+ model improvements (3-seed, cross-house, REDD/PLAID, WHITED CNN)", "Planned", "[TBD: W5+ commits]", "Yang Yifei", "Runs 3-seed mean±SD, cross-house/cross-dataset evaluation, event post-processing and the raw-waveform WHITED CNN."]):
        set_cell(new_row.cells[idx], value)

    # Unfinished work table
    t = doc.tables[4]
    for row in list(t.rows):
        if row.cells[0].text.strip().startswith(("Dilated Convolutions", "Class-Balanced Huber")):
            t._tbl.remove(row._tr)
    for row in t.rows:
        if row.cells[0].text.strip().startswith("Cross-House"):
            set_cell(row.cells[0], "REDD/PLAID Cross-Dataset Modeling (O1, O5)")
            set_cell(row.cells[1], "UK-DALE House 1 → House 2 cross-house evaluation is complete; REDD/PLAID model training and cross-dataset tables have not been executed.")
            set_cell(row.cells[2], "W5–W6")
    new_row = t.add_row()
    for idx, value in enumerate(["3-Seed Mean±SD (O5)", "Only seed 42 is completed; seeds 7 and 17 have not been run, so mean±SD and seed variance are not yet available.", "W5"]):
        set_cell(new_row.cells[idx], value)

    # Metrics table
    t = doc.tables[5]
    set_cell(t.rows[1].cells[1], "≥10% average MAE reduction vs. Baseline CNN (O5)")
    set_cell(t.rows[1].cells[2], "Attention: 10.45 W (Baseline CNN: 12.45 W; single seed 42)")
    set_cell(t.rows[1].cells[3], "Target met: 16.1% reduction (≥10%)")
    set_cell(t.rows[2].cells[2], "Attention: 0.797 vs. Baseline CNN: 0.789")
    set_cell(t.rows[2].cells[3], "Target met (+0.008)")
    set_cell(t.rows[3].cells[2], "Attention: 0.762; Baseline: 0.790")
    set_cell(t.rows[3].cells[3], "Measured; baseline still wins State F1")
    set_cell(t.rows[4].cells[2], "Attention: RMSE 62.25 W, SAE 0.109; Baseline: 62.92 W, 0.204")
    set_cell(t.rows[4].cells[3], "Completed")
    set_cell(t.rows[5].cells[1], "Signature & robustness reference (O1, O5)")
    set_cell(t.rows[6].cells[2], "40–75 ms per disaggregation request in two local smoke runs; the earlier 18.64 ms value was not reproduced.")
    set_cell(t.rows[6].cells[3], "Measured; range reported")
    set_cell(t.rows[7].cells[0], "RESTful API Contract Verification (9 routers / 38 paths)")
    set_cell(t.rows[7].cells[1], "Explicit OpenAPI compliance (9 routers / 38 paths)")
    set_cell(t.rows[7].cells[2], "21 / 21 automated API checks passing")
    set_cell(t.rows[8].cells[0], "Cross-House Generalization & Huber Loss Ablation (O4, O5)")
    set_cell(t.rows[8].cells[2], "House 2: attention 0.775 vs. baseline 0.814 Event F1; 2×2 loss completed; MSE > weighted Huber.")
    set_cell(t.rows[8].cells[3], "Cross-house measured; Huber validated (negative)")

    # Keep metric-table rows from splitting across pages.
    for row in doc.tables[5].rows:
        tr_pr = row._tr.get_or_add_trPr()
        tr_pr.append(OxmlElement("w:cantSplit"))

    # Per-appliance table
    t = doc.tables[6]
    rows = [("Fridge", "0.901", "0.878", "-0.023", "Comparable"), ("Kettle", "0.852", "0.860", "+0.008", "Comparable"), ("Microwave", "0.439", "0.407", "-0.032", "Weak / target below baseline"), ("Dishwasher", "0.872", "0.895", "+0.023", "Improved"), ("Washing Machine", "0.881", "0.943", "+0.062", "Improved"), ("Macro Average", "0.789", "0.797", "+0.008", "Target met")]
    for row, values in zip(t.rows[1:], rows):
        for idx, value in enumerate(values):
            set_cell(row.cells[idx], value)

    # W5 plan table
    t = doc.tables[7]
    set_cell(t.rows[1].cells[1], "Complete 3-seed evaluation (seeds 7/17/42), event-level post-processing and cross-house/cross-dataset validation; validate the microwave precision–recall trade-off. Dilated convolution and the 2×2 loss ablation are already completed.")
    set_cell(t.rows[1].cells[2], "• 3-seed mean±SD tables across all 5 UK-DALE appliances.\n• Microwave Event F1 ≥ 0.45 (25× weighted MSE reached 0.494 offline); average MAE ≥10% below baseline (already 16.1%).\n• Event-level post-processing and validation PR trade-off.")
    set_cell(t.rows[2].cells[1], "Extend UK-DALE cross-house evaluation (House 2 is already measured) and integrate preprocessed REDD & PLAID datasets (fb3b028) into model benchmarking (O1, O5). Train and evaluate end-to-end Raw-Waveform 1D-CNN on WHITED 44.1 kHz transients (O5).")
    set_cell(t.rows[4].cells[2], "• Live end-to-end demo runs continuously without cache/timezone errors, maintaining ONNX inference latency ≤ 75 ms (currently 40–75 ms) and synchronized multi-client updates.")

    # Risk table
    t = doc.tables[8]
    set_cell(t.rows[2].cells[0], "2. Persistent Sparsity on Brief Loads (Microwave Event F1 0.407 despite 25× weighting)")
    set_cell(t.rows[2].cells[2], "Add event-level post-processing and focal/oversampling; tune the precision–recall trade-off on the validation split before claiming a microwave improvement.")
    set_cell(t.rows[4].cells[2], "Freeze Web UI feature additions at v0.1-web (57b9f94), prioritize 3-seed and cross-dataset validation, and track weekly deliverables in the Feishu LogBook.")

    # Remove the one-sentence table intro so contributions fit one page.
    for par in list(doc.paragraphs):
        if par.text.strip().startswith("Table below summarizes"):
            par._element.getparent().remove(par._element)
            break

    # Remove orphan OMML equations from edited training/analysis text and metrics cell.
    for par in doc.paragraphs:
        if "scheduled for W5" in par.text or "8-Epoch Temporal Attention" in par.text:
            strip_math(par)
    for cell in doc.tables[5].rows[1].cells:
        for par in cell.paragraphs:
            strip_math(par)

    # Compact contributions table so it fits on one page.
    for row in doc.tables[0].rows:
        for cell in row.cells:
            for par in cell.paragraphs:
                par.paragraph_format.space_before = Pt(0)
                par.paragraph_format.space_after = Pt(0)
                par.paragraph_format.line_spacing = 0.9
                for run in par.runs:
                    run.font.size = Pt(7.0)

    doc.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    build()
