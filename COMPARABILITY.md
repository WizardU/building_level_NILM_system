# Comparability: what may be compared with the 3070 midterm numbers

The midterm report's numbers come from one machine (RTX 3070, commit `b75abb4`).
This note defines when a result produced elsewhere — including the verification
machine (RTX 5070) in this workspace — may be put next to those numbers, and when
it must be reported as a separate experiment.

## 1. The evidence iteration history

Numbers in this repository come from four generations. Always say which one a
figure belongs to.

| gen | what | epochs | status |
|---|---|---|---|
| **V0** | first real-data attention run (`Progress Report` 3-epoch text) | 3 | **superseded** — kept only as history |
| **V1** | midterm official run: baseline / dilated / attention, MSE + weighted Huber | **8** | **official** — this is what the report's 10.45 W / 12.45 W / 0.797 refer to |
| **V2** | verification on the 5070: selection variants, 3/5 seeds, SWA, routing, ensemble | 8 | verification only — may appear in footnotes/appendix, never as the report's result |
| **V3** | full-history (v2 preprocessing) experiments | 4 | **not reportable** — collapsed runs and non-reproducible (see `REPRODUCIBILITY_FINDING.md` §11) |

The 3-epoch → 8-epoch switch happened because the 3-epoch run was only a quick
check; the 8-epoch run was used to verify convergence. Everything downstream
(ONNX exports, `ablation_metrics.json`, the report) is 8-epoch.

## 2. What is comparable (and the proof)

Same frozen windows (`data/processed`, 60 797 train / 13 013 test per appliance),
same code, same metrics, same threshold calibration:

| model | 3070 frozen | 5070 re-run | delta |
|---|---:|---:|---:|
| fridge baseline | 22.610 W | 22.684 W | **+0.074 W (0.3 %)** |

A 0.3 % difference on a full retrain means **hardware and kernel differences are
not a reason to refuse comparison**. The reasons lie elsewhere.

## 3. What makes a comparison invalid

| # | difference | effect |
|---|---|---|
| D1 | **checkpoint-selection rule** (best val Event F1 vs best val MAE) | same 3 seeds: +3.3 % vs +5.4 % — compares the rule, not the model |
| D2 | **seed count** (single seed vs mean over seeds) | 10.45 W (one seed) and 9.83 W (5-seed mean) are different statistical objects |
| D3 | **epoch count** | 3-epoch (V0) and 8-epoch (V1) are different runs; never mix |
| D4 | **dataset** (packaged 2014-01→11 vs full history) | different split, statistics, window counts — never in the same table |
| D5 | **model configuration** (width 1 vs 2/3; eval stride 599 vs 30) | different parameter count and different test set size |

## 4. The noise floor is larger than the hardware difference

Same machine, same seed, same data, same code — three attention retrainings gave
18.898 / 22.166 / 22.277 W test MAE (3.38 W spread, ~15 %). Therefore:

- any single-seed difference below ~1–2 % is indistinguishable from noise;
- "the 5070 gives 18.9 W while the 3070 gave 22.7 W" is **not** a finding about
  hardware or implementation — it is the selection draw;
- comparisons need ≥3 seeds and a reported spread, as in
  `ml/checkpoints/seed_summary_*.json`.

## 5. Recipe for a legitimate comparison with the report

All five conditions must hold:

1. packaged manifest (`dataset_manifest.json`), not the v2 import;
2. 8 epochs (V1), not 3;
3. the report's selection rule (`--select-on f1`) when reproducing;
4. the report's seed (42) when reproducing — then it is a point-for-point check;
5. the same threshold calibration and the same 13 013-window test split.

If any of 1–5 changes, open a **new table**, state its protocol, and do not place
it beside the report's numbers.

## 6. How to phrase each kind of claim

| claim | say | do not say |
|---|---|---|
| pipeline is reproducible | "the baseline reproduces to +0.07 W on a second GPU" | "the second GPU is better/worse" |
| the 16.1 % is unstable | "the same protocol over 3 seeds gives +3.3 %, so 16.1 % is a single-seed measurement" | "the report is wrong" |
| verification level | "5-seed verification gives 9.83 W mean (9.56 W with routing)" | "we reduced MAE to 9.83 W" |

## 7. Provenance of the served models

The served models are **neither V0 nor V1**: they are the best-validation seed of
the V2 5-seed batch, exported by `ml/export/build_manifest.py` and routed per
appliance through `model_manifest.json`. Their test MAE (macro 8.81 W) is
therefore optimistic relative to the V2 mean (9.56 W routed) and must not be
quoted as the system's accuracy; quote the mean and describe the served artifact
as "best-validation seed per appliance".

## 8. Artifact-level audit (2026-11-27): three different numbers for "attention"

Re-running the shipped ONNX on the packaged test split (13 013 windows,
package manifest, same denormalisation) exposed an internal inconsistency in the
frozen artifact set. All rows below are macro averages over the five appliances:

| artifact | macro test MAE | macro Event F1 | how obtained |
|---|---:|---:|---|
| `ablation_metrics.json` (= the report's 10.45 W) | **10.45** | 0.7965 | frozen 8-epoch evaluation set |
| shipped `*_attention.onnx` re-evaluated here | **11.52** | — | ONNX Runtime, package test split |
| `*_attention.json` metadata `metrics.mae` | 11.59 | — | recorded at export time (mixed val/other) |
| our 8-epoch, seed 42, F1 rule (retrain) | **10.47** | 0.7956 | this machine, same protocol as V1 |
| our 3-epoch, seed 42, F1 rule (retrain) | 12.00 | — | control for the V0 hypothesis |

Reading:

1. **Our 8-epoch protocol reproduces the report's attention macro** —
   10.47 vs 10.45 W (+0.2 %), Event F1 0.7956 vs 0.7965. The verification runs
   in this workspace are therefore consistent with the 8-epoch (V1) version.
2. **The shipped ONNX are not those 8-epoch models**: they score 11.52 W, between
   the 3-epoch control (12.00) and the 8-epoch run (10.45), and per appliance
   they match neither exactly (microwave 7.93 vs 9.96 / 5.91). They are a
   separate training draw of the same architecture and data.
3. **The report traces to `ablation_metrics.json`, not to the shipped ONNX.**
   Anyone evaluating the packaged ONNX gets ~1 W worse than the headline; that is
   an artifact statement, not a contradiction of the experiment.
4. **The report's baseline is an unlucky draw**: our three 8-epoch baseline runs
   give 10.58–11.38 W (mean 11.06) versus the frozen 12.45 W, with dishwasher
   alone accounting for 4.2 W of the gap. That is why the reported 16.1 %
   advantage shrinks to ≈+3.3 % when the same rule is averaged over seeds.

Action: the served stack already uses V2 exports (best-validation seed per
appliance), so the demo does not serve the 11.52 W artifacts. If the final report
quotes the 10.45 W model, either re-export ONNX from the 8-epoch checkpoints
(the `.pt` files are not in this package) or state that the shipped artifacts are
a different draw.

### 8.1 Where the 1.07 W difference actually sits

Architecture, data and normalisation are identical between the shipped ONNX and
our retrains (9.84 M parameters, 42 graph nodes, same input/output names; manifest
stats match the frozen metadata to the last printed digit). The difference is in
the **trained weights**, and it shows up as an output-level offset per appliance
rather than a different temporal shape:

| appliance | true mean (W) | our 8-ep mean | ONNX mean | our MAE | ONNX MAE | corr(preds) | closer to |
|---|---:|---:|---:|---:|---:|---:|---|
| fridge | 44.64 | 48.49 | 48.96 | 22.50 | 22.91 | 0.997 | 8-epoch |
| kettle | 11.62 | 10.19 | 10.34 | 6.24 | 7.15 | 0.985 | 3-epoch |
| microwave | 4.56 | 3.03 | **1.67** | 5.46 | 7.93 | 0.987 | 3-epoch |
| dishwasher | 14.88 | 8.76 | **14.78** | 8.25 | **7.41** | 0.973 | 3-epoch |
| washing_machine | 26.06 | 23.62 | **20.08** | 9.90 | 12.17 | 0.998 | 3-epoch |

* Prediction shapes are nearly identical (correlation 0.97–0.998): the same
  architecture has learned the same dynamics.
* The gap is magnitude calibration: the shipped ONNX **under-predicts microwave**
  (mean 1.67 W against a 4.56 W truth) and washing machine (20.08 vs 26.06 W),
  while it predicts dishwasher almost exactly (14.78 vs 14.88 W) where our
  retrain under-predicts by 6 W.
* Per-appliance MAE puts the ONNX closer to the **3-epoch** control on four of
  five appliances, i.e. the shipped weights behave like an earlier / other
  training draw than the converged 8-epoch set.

Decomposition of the macro gap (ONNX 11.52 vs our 8-epoch 10.47): washing
+2.27 W and microwave +2.47 W dominate, kettle +0.91 and fridge +0.41 add, and
dishwasher −0.84 partly offsets → net +1.04 W, matching the observed +1.07 W.


