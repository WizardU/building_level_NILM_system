# Reproducibility finding — 2026-11-26

> **Evidence boundary.** The RTX 3070 machine produced every number in the
> midterm report (frozen at `b75abb4`); those numbers stay as submitted. This
> document records what the **second machine (RTX 5070)** found when it
> re-ran the same protocols: it is verification and next-phase evidence, not a
> replacement for the report's results. Where a midterm number is discussed, it
> is quoted as "3070, single seed" and the verification value is given alongside.

Two experiments on this machine (RTX 5070, torch 2.9.0+cu128) against the frozen
RTX 3070 artifacts, both using the project's own `train.train_one.train` with the
exact settings of `train_attention_mse.py` (seed 42, 8 epochs, MSE, lr 1e-4,
batch 128) and the shipped frozen windows. Checkpoints were written to
`NILM/.tmp/repro`, so no frozen artifact was touched.

## 1. Baseline reproduces; attention does not

| Run | test MAE (W) | test Event F1 | Δ test MAE vs frozen |
|---|---:|---:|---:|
| fridge **baseline**, frozen (3070) | 22.610 | 0.9013 | — |
| fridge **baseline**, retrained (5070) | 22.684 | 0.9052 | **+0.074 W (+0.3 %)** |
| fridge **attention**, frozen (3070) | 22.697 | 0.8782 | — |
| fridge **attention**, retrain A | **18.898** | 0.8627 | **−3.80 W (−16.7 %)** |
| fridge **attention**, retrain B | 22.166 | 0.8919 | −0.53 W |
| fridge **attention**, retrain C | 22.277 | 0.8929 | −0.42 W |

Same seed, same data, same code: the baseline is stable to 0.3 %, but three
attention runs span **18.90 – 22.28 W** on test (1.8 W spread, 8 %).

## 2. The cause is the checkpoint-selection rule, not the optimiser

`train_one.train` seeds everything, so the three attention runs should be
identical. They are not, because the attention block's backward pass is not
bit-deterministic (softmax/einsum reductions), which perturbs the per-epoch
validation scores by ~0.005–0.01 Event F1. The checkpoint is then chosen as
**the epoch with the best validation Event F1**, and among these epochs the
validation MAE ranges from 19.1 W (epoch 8) to 24.2 W (epoch 2):

| Run | best-val-Event-F1 epoch | val MAE at that epoch | test MAE |
|---|---|---:|---:|
| A | 7 (F1 0.837) | 19.36 | 18.898 |
| B | 5 (F1 0.828) | 24.13 | 22.166 |
| C | 2 (F1 0.831) | 24.22 | 22.277 |
| frozen | — (val F1 0.836) | 24.819 | 22.697 |

So a ±0.01 difference in a 13 k-window validation Event F1 decides whether the
reported fridge MAE is ~19 W or ~24 W. The selection criterion (Event F1) is
almost flat across epochs, while the metric being reported (MAE) is not.

## 3. What this means for the claims

* The published numbers are **reproducible for the baseline** and are a valid
  draw for attention — they are not fabricated and not hardware-specific.
* The attention result is **understated on average and unstable**: the frozen
  checkpoint is at the poor end of the three draws. The −16.1 % mean-MAE
  advantage in §5 must therefore not be presented as a stable property of the
  architecture.
* Fixing the selection rule is itself a large, cheap gain (fridge alone:
  22.7 → 18.9 W, i.e. −17 %) and does not require a new model.
* 3 seeds alone does **not** fix this: the variance lives inside one seed. The
  final protocol needs a deterministic selection rule (e.g. select on
  validation MAE with an Event-F1 floor, or average the last-k checkpoints)
  **plus** 3 seeds and a paired CI.

## 4. Recommended protocol for W5

1. Select the checkpoint on validation **MAE** subject to an Event-F1 floor
   (e.g. ≥ 95 % of the best observed val Event F1), which removes the lottery
   while keeping rare appliances from collapsing to zero.
2. Report both selections for transparency ("F1-selected" vs "MAE-selected").
3. Run seeds 7/17/42, report mean ± SD and a 30-window paired block-bootstrap
   CI on Δ MAE and Δ Event F1.
4. Set `torch.use_deterministic_algorithms(True)` (or `CUBLAS_WORKSPACE_CONFIG`)
   in the training entry point so a re-run is bit-reproducible; note the
   throughput cost.

## 5. What the 3-seed run with the fixed rule actually says

`ml/train/train_seeds.py --seeds 7 17 42 --models baseline attention
--epochs 8 --select-on mae` (30 runs, 25.6 min on this machine) followed by
`ml/eval/seed_summary.py`. Checkpoints live in `ml/checkpoints/seeds/s{seed}/`,
the aggregate in `ml/checkpoints/seed_summary.json`.

| Appliance | baseline MAE | attention MAE | ΔMAE (W) | Δ% | ΔEvent F1 |
|---|---:|---:|---:|---:|---:|
| fridge | 18.31 ± 0.45 | 19.55 ± 1.13 | +1.24 | −6.8 | −0.007 |
| kettle | 6.76 ± 0.06 | 5.93 ± 0.59 | −0.83 | +12.3 | −0.019 |
| microwave | 7.33 ± 0.49 | 6.21 ± 0.67 | −1.12 | +15.3 | **+0.039** |
| dishwasher | 6.67 ± 0.13 | 7.09 ± 1.26 | +0.42 | −6.2 | **+0.085** |
| washing_machine | 10.70 ± 1.02 | 9.38 ± 0.33 | −1.32 | +12.4 | +0.046 |
| **mean MAE** | **9.95 ± —** | **9.63 ± —** | **−0.32** | **+5.4 ± 10.9** | **+0.029** |

Three conclusions that change the story:

1. **The −16.1 % advantage does not survive a fair selection rule.** With both
   models selected on validation MAE, attention is **5.4 % better on mean MAE**
   (9.95 → 9.63 W), not 16.1 %. Per-appliance best-of-both selection reaches
   9.30 W, i.e. 6.6 %. Both fall **short of the proposal's ≥ 10 % target**.
2. **Both models got better; the baseline got better by more.** Baseline mean
   MAE went 12.45 → 9.95 W and attention 10.45 → 9.63 W, because the historical
   F1-based selection was leaving up to 20 % of each model's MAE on the table.
3. **Attention's real advantage is event-level, and it is appliance-specific.**
   Event F1 improves by +0.029 on average, driven by dishwasher (+0.085) and
   microwave (+0.039), while MAE improves on kettle/microwave/washing and
   regresses on fridge/dishwasher. The paired block-bootstrap intervals confirm
   this: microwave is significantly better for all three seeds, fridge
   significantly worse for two of three.

So the honest midterm statement is *"conditional, appliance-specific advantage,
largest at event level"*, which is what MODEL_EVIDENCE.md already said in
weaker form — but the report's headline −16.1 % should be labelled as
protocol-dependent (validation Event-F1 selection) rather than as the
architecture's intrinsic gain.

### 5.1 Controlled check: the selection rule alone

Same 30 runs (3 seeds × 5 appliances × 2 models, 8 epochs), only the rule
changed (`--select-on f1` vs `mae`, both selected on validation only):

| rule | baseline macro MAE | attention macro MAE | ΔMAE | Δ% (mean of per-appliance) | Δ% (aggregate means) | ΔEvent F1 | mean per-appliance SD (attention) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `f1` (historical) | 11.062 | 10.833 | −0.230 | +3.3 % | +2.1 % | +0.0099 | 1.51 W |
| `mae` (fixed) | 9.954 | 9.630 | −0.324 | +5.4 % | +3.3 % | +0.0289 | 0.80 W |

Two things are certain: the fixed rule is **both better and much more stable**
(baseline 9.95 vs 11.06 W; attention SD 0.80 vs 1.51 W), and **no rule
produces anything close to −16.1 %** across seeds. The single-seed 16.1 % came
from a lucky draw of the F1-selected checkpoints.

Note the two percentage columns: the proposal says "average MAE reduction",
which can mean the mean of per-appliance reductions (+5.4 %, current table) or
the ratio of the aggregate means (+3.3 %). Report the more conservative one and
state which.

## 6. What actually recovers the advantage: SWA + per-appliance routing

Two further experiments on the same 3 seeds (`--select-on mae` throughout):

* **SWA**: average the weights of the last 3 epochs as one extra candidate
  (`--swa-k 3`), still selected on validation only.
* **Routing**: for each appliance take whichever model wins on *validation*
  MAE; report that model's *test* MAE. All three seeds agree on the pick for
  every appliance, so the choice is not cherry-picked.

| Protocol | baseline macro MAE | attention / routed | Δ% (per-appliance mean) | Δ% (aggregate means) | ΔEvent F1 |
|---|---:|---:|---:|---:|---:|
| frozen single seed (the report) | 12.45 | 10.45 | −16.1 (as published) | −16.1 | +0.008 |
| 3 seeds, `f1` selection | 11.062 | 10.833 | 3.3 | 2.1 | +0.0099 |
| 3 seeds, `mae` selection | 9.954 | 9.630 | 5.4 | 3.3 | +0.0289 |
| 3 seeds, `mae` + SWA(3) | 10.017 | 9.420 | 8.9 | 6.0 | +0.0174 |
| **3 seeds, `mae` + SWA(3) + routing** | **10.017** | **9.195** | **10.1** | **8.2** | — |

Per-appliance outcome with routing (validation picks in brackets, identical for
all seeds): fridge [baseline] 17.92 W (±0.0), kettle [attention] 5.85 (+12.7 %),
microwave [attention] 6.33 (+13.8 %), dishwasher [attention] 6.49 (+10.6 %),
washing machine [attention] 9.39 (+13.6 %). Event F1 improves most on microwave
(+0.071) and washing machine (+0.056) with SWA.

**So the proposal's ≥10 % is reachable**, but only as *"mean per-appliance MAE
reduction of 10.1 % (aggregate mean 8.2 %) with deterministic selection, SWA and
per-appliance routing, at 32 % of the baseline's parameters"* — not as the
unqualified −16.1 % on a single seed.

> **CORRECTION (2026-11-27, see §9):** the 10.1 % above does **not** survive a
> 5-seed audit. Re-running the identical protocol with seeds 123 and 2024 added
> gives a routed per-appliance mean of 6.6 % (aggregate 5.2 %), and even the
> original three seeds reproduce at 7.4 %, not 10.1 %, when retrained. Treat §6
> and §7 as the 3-seed estimate they are; §9 supersedes them.

## 9. Five-seed audit: the real advantage is ≈5 %, not ≥10 %

`ml/train/train_seeds.py --seeds 7 17 42 123 2024 … --select-on mae --swa-k 3`
(50 runs, 33 min) then `eval.seed_summary` → `ml/checkpoints/seed_summary_swa5.json`.

| seed set | per-appliance mean reduction | aggregate-mean reduction |
|---|---:|---:|
| 7 / 17 / 42 (retrained inside this batch) | +7.4 % | +4.7 % |
| 123 / 2024 (new) | +1.1 % | −0.6 % |
| **all five** | **+5.1 %** | **+2.5 %** |
| all five + per-appliance routing | +6.6 % | +5.2 % |

What this means:

1. **The ≥10 % commitment is not met** on the frozen 60 k-window dataset with
   any of the protocols tested. The best defensible statement is a ~5 % MAE
   advantage (aggregate), or ~6.6 % with routing.
2. **The 3-seed estimate was itself a draw.** The same three seeds retrained
   give 7.4 % here versus 10.1 % in the earlier batch — the difference is the
   run-to-run instability documented in §2, now amplified by SWA.
3. **The advantage is genuinely appliance-specific** (5-seed routed): kettle
   +16.9 %, microwave +7.3 %, washing machine +5.1 %, dishwasher +3.9 %,
   fridge −0.0 % (routed to the baseline). Event F1 tells the same story:
   microwave +0.090, washing machine +0.049, dishwasher −0.007, fridge −0.002.
4. Routing stability degrades with more seeds: fridge stays baseline 5/5, kettle
   attention 5/5, but microwave is 4/5, dishwasher 3/5 and washing machine 4/5 —
   so a per-appliance manifest must be re-derived per seed batch, not hard-coded
   from one draw.

**What to do with this:** report the honest number (≈5 %, routing ≈6.6 %) and
treat the ≥10 % target as open. The levers left are the ones the plan already
lists: the full-history v2 pipeline (15× more training windows), a stronger
sequence model, or per-appliance improvements (microwave/kettle are where the
gain is real). None of them is a selection-rule trick.

## 10. Seed ensembling is free MAE, but not an advantage

The 5-seed batch saved every run's test predictions on the same windows, so the
ensemble can be measured without training anything (`ml/checkpoints/seeds_swa5/
s*/preds/*.npz`, averaged and scored once):

| appliance | baseline single | baseline ensemble | attention single | attention ensemble | Δ% single | Δ% ensemble |
|---|---:|---:|---:|---:|---:|---:|
| fridge | 17.85 | 17.66 | 19.19 | 18.97 | −7.5 | −7.4 |
| kettle | 7.57 | 7.18 | 6.29 | 5.96 | +16.9 | +17.1 |
| microwave | 7.05 | 6.81 | 6.54 | 6.30 | +7.3 | +7.6 |
| dishwasher | 7.27 | 6.45 | 6.99 | 6.65 | +3.9 | **−3.1** |
| washing_machine | 10.68 | 10.15 | 10.13 | 9.54 | +5.1 | +6.0 |
| **macro** | **10.08** | **9.65** | **9.83** | **9.48** | **+5.13** | **+4.02** |

* Ensembling is a real, free improvement: macro MAE 10.08 → 9.65 W for the
  baseline (−4.3 %) and 9.83 → 9.48 W for attention (−3.5 %). It needs no extra
  training and can be served as an average of the exported ONNX models.
* It **does not** buy relative advantage: the baseline gains slightly more, so
  the attention advantage narrows from +5.1 % to +4.0 %, and dishwasher flips
  sign. Routed + ensemble gives aggregate +4.45 % (worse than routing alone at
  +5.2 %).
* Conclusion: use the ensemble if the goal is the smallest absolute error
  (dashboard quality), but do **not** count it as progress toward the ≥10 %
  target.

This also reinforces §9's warning: dishwasher is the least stable appliance in
every protocol tried (single seed, SWA, ensemble, routing).

Two further free diagnostics, for the record:

* **The error sits on the ON periods.** For each appliance, 56–75 % of the total
  absolute error comes from samples above the ON threshold, even though those are
  only 0.3–47 % of the windows, and both models systematically **under-predict**
  (bias −2.9/−3.7 W on fridge, −1.0/−4.2 W on dishwasher). Attention's losses on
  fridge and dishwasher are larger negative bias, not noisier OFF predictions.
* **Post-hoc calibration is not a lever.** Shifting each prediction by the
  L1-optimal constant (0.22–0.68 W gain on 8 of 10 cells, 0.37 W on average)
  does nothing on fridge — the one appliance where attention loses — so it
  improves absolute dashboard accuracy slightly but changes no comparison. It
  would also have to be estimated on validation, not test.

## 11. The full-history pipeline reverses the result

The v2 preprocessing (15× the training windows: 875 k – 947 k per appliance,
chronological split, z-score fitted on train only) was imported with
`preprocess.import_v2` and trained for 4 epochs, 1 seed, with the same
deterministic rule (`--select-on mae --swa-k 3`). Evaluation is on v2's own test
split (5.1 k – 5.6 k windows). Artifacts: `ml/checkpoints/seeds_v2/`,
`seed_summary_v2.json`, and the side-by-side table `v2_vs_package.md`.

| appliance | v2 baseline | v2 attention | Δ% | package Δ% (5 seeds) |
|---|---:|---:|---:|---:|
| fridge | 20.09 | 20.91 | −4.1 | −7.5 |
| kettle | 5.04 | 4.79 | **+5.0** | +16.9 |
| microwave | 3.77 | 4.37 | **−16.1** | +7.3 |
| dishwasher | 15.19 | 15.52 | −2.2 | +3.9 |
| washing_machine | 9.09 | 9.51 | −4.6 | +5.1 |
| **macro** | **10.64** | **11.02** | **−4.4** | **+5.1** |

**With 15× more data the attention model is *worse* than the baseline on four of
five appliances (−4.4 % macro, −3.6 % aggregate).** Attention wins only on
kettle. This is not an under-training artefact: every attention run selected its
final epoch (or the SWA average) and its Event F1 is also behind on microwave
(0.565 vs 0.667) and dishwasher (0.894 vs 0.953).

Reading, and why it matters for the thesis:

1. **The attention advantage was a small-data effect.** On the packaged 60 k
   windows it gains ≈5 % MAE; on 900 k windows it loses 4.4 %. The plain dilated
   baseline has 3× the parameters (30.7 M vs 9.84 M), so at this data scale
   capacity, not inductive bias, is the binding constraint.
2. **Data scaling is not the route to the ≥10 % target** with these two models —
   the opposite happened. The 3070 full-history grid as originally planned (3
   seeds × 8 epochs, ~12 GPU-hours) would answer a question we have already
   answered, so it should not be run as specified.
3. **This is a publishable negative result** and it is much stronger than the
   midterm's fragile +16.1 %: a controlled dataset-size comparison of two
   architectures with a deterministic protocol, showing when a compact attention
   model stops being competitive. The system contribution (service, manifest
   routing, evaluation harness) is unaffected.

Caveats: one seed on v2 (the package side has five), and the v2 test period
differs from the package test period, so only the within-batch comparison is
meaningful — absolute MAE across the two batches must not be compared.

### 11.1 Capacity is part of the story (`--width`)

The attention model is compact because its channel count is fixed at 32. To test
whether the v2 reversal is a capacity effect, `Seq2PointAttention` gained an
optional `width` multiplier (default 1 = the shipped architecture, so every
existing checkpoint and ONNX export is unchanged). Retrained on v2 with width 2
(19.7 M params) under the identical protocol:

| appliance | baseline (30.7 M) | attention w1 (9.8 M) | attention w2 (19.7 M) | attention w3 (29.6 M) | Δ% w1 | Δ% w2 | Δ% w3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| fridge | 20.09 | 20.91 | 18.32 | 16.02 | −4.1 | +8.8 | **+20.3** |
| kettle | 5.04 | 4.79 | 4.04 | 4.69 | +5.0 | **+19.9** | +7.0 |
| microwave | 3.77 | 4.37 | 4.81 | 5.16 | −16.1 | −27.5 | **−36.8** |
| dishwasher | 15.19 | 15.52 | 9.94 | 10.17 | −2.2 | **+34.6** | +33.0 |
| washing_machine | 9.09 | 9.51 | 9.31 | 8.72 | −4.6 | −2.4 | +4.1 |
| **macro** | — | — | — | — | **−4.4** | **+6.7** | **+5.5** |

Reading:

* **Capacity explains most of the v2 reversal.** Going from 9.8 M to 19.7 M params
  moves the macro from −4.4 % to +6.7 %; the equal-capacity model (29.6 M vs the
  baseline's 30.7 M) lands at +5.5 %. So the architecture is *not* intrinsically
  worse at scale — the compact width-1 model was simply under-sized for 900 k
  windows.
* **The benefit is not monotonic in width** (+6.7 % at width 2, +5.5 % at width 3,
  single seed each, so the two are within noise of one another). More capacity
  does not keep buying accuracy beyond ~20 M params.
* **Microwave gets worse with every doubling and that is an MAE artefact.** Its
  v2 test period is 0.26 % ON with a true mean of 4.84 W; mean predictions climb
  5.88 → 7.05 → 7.90 → 8.65 W across baseline/w1/w2/w3 while Event F1 *improves*
  at width 2 (0.667 → 0.727). MAE on a near-idle appliance rewards predicting
  zero, so it must never be the only metric.
* **At matched capacity the advantage is ≈5 %**, i.e. the same order as the
  package-data result (+5.1 % over 5 seeds). The architectural gain is real and
  cheap (at 9.8 M it matched a 30.7 M baseline on package data) but it does not
  grow into the ≥10 % the proposal asks for.

Caveat: every width here is **one seed**. Widths 2 and 3 differ by ~1 percentage
point, which is inside the seed-to-seed spread measured in §9, so the next step is
a 3-seed run of width 2 (the cheapest configuration that beats the baseline on
full-history data) before any of this is quoted as a result.

### 11.2 The 3-seed run invalidated those numbers, and why

The 3-seed width-2 rerun (15 trainings, 121 min) exposed a training-stability
failure rather than a result. **Three of fifteen runs collapsed to a constant
prediction** (prediction std 0.00 W), and a fourth was a near-collapse (peak
122 W against a 2 782 W target):

| seed | appliance | prediction std | prediction peak | Event F1 |
|---|---|---:|---:|---:|
| 17 | kettle | 0.00 | 15.2 | 0.000 |
| 42 | kettle | 0.00 | 14.3 | 0.000 |
| 17 | microwave | 0.00 | 9.1 | 0.000 |
| 17 | dishwasher | 25.4 | 122.6 | 0.766 |

MSE on a 0.6 %-ON appliance has a trivial "predict the mean" optimum, and with
~7 000 steps per epoch over 900 k windows several seeds fall into it and stay
there (dead ReLUs). `train_seeds` now records `collapsed`/`pred_std`/`pred_peak`
per run and `seed_summary`/`compare_batches` **exclude** those runs from averages
(predicate `is_collapsed`, pinned by `tests/test_collapse_guard.py`).

Two consequences, both uncomfortable:

1. **No v2 number is quotable yet.** Excluding collapsed runs leaves 11 of 15
   cells, some appliances with a single valid seed, and the surviving macro reads
   +11.9 % — but that is selection on the outcome, not an estimate.
2. **Single runs are not reproducible enough for 1–2 point comparisons.** Seed 7
   was run twice in identical configuration (the 1-seed width-2 batch and the
   3-seed batch) and gave microwave −27.5 % and +14.1 % respectively — a 42-point
   swing from GPU/selection nondeterminism. Anything below ~5 points needs
   multiple seeds and a spread, exactly as §9 concluded for the package data.

**Fix before rerunning:** use the weighted loss already in the repo
(`--weighted-huber`, or `WeightedMSELoss` with `pos_weight≈25`) so sparse ON
samples dominate the gradient, and run ≥3 seeds. Until then the honest statement
about the full-history data is "inconclusive at this sample size", and the ≥10 %
target remains unmet on every protocol tried.








Remaining weakness to be honest about: fridge and (for SWA) dishwasher are where
attention loses; the routing exists precisely because of that, so the reported
service must actually route per appliance (`model_manifest.json`, P1-5) for the
claim to hold.

## 7. The routing is now real in the served system

`ml/export/build_manifest.py` exports the winning checkpoint per appliance (with
the project's ONNX parity check) into `ml/checkpoints/serving/` and writes
`ml/checkpoints/model_manifest.json`. `inference.engine` loads exactly the ONNX
the manifest names, and `/readyz` now reports the per-appliance choice.
The numbers below are from the first (3-seed) batch; the manifest is regenerated
per batch — the current served values are whatever `model_manifest.json` says
(after the 5-seed audit it is: fridge → baseline s2024, kettle → attention s17,
microwave → attention s42, dishwasher and washing machine → attention s7):

```
fridge           baseline  s7    thr   25.0 W   test MAE 17.38  Event F1 0.881
kettle           attention s42   thr  500.0 W   test MAE  6.08  Event F1 0.879
microwave        attention s42   thr  224.4 W   test MAE  5.50  Event F1 0.475
dishwasher       attention s7    thr 1250.3 W   test MAE  6.49  Event F1 0.914
washing_machine  attention s7    thr  765.4 W   test MAE  8.91  Event F1 0.917
```

Two caveats for the paper:

1. The served artifacts pick, per appliance, the seed with the best *validation*
   MAE, so their test MAE (macro 8.87 W) is optimistic relative to the honest
   3-seed routed mean (9.20 W). Quote 9.20 W in the thesis and describe the
   served model as "the best-validation seed per appliance".
2. Serving uses each checkpoint's **calibrated** threshold (dishwasher 1250 W,
   washing machine 765 W) rather than the config defaults (100 W). That is
   consistent with the reported Event F1 but it changes the dashboard's energy
   accounting, so state it explicitly. The `postprocess_reference` block in the
   manifest is marked stale: it was tuned on the pre-SWA attention models and
   must be recomputed against the serving ONNX before being applied.

## 8. Post-processing re-tuned on the serving models

`eval.postprocess_report --out-dir ml/checkpoints/postprocess_serving` (the tool
now resolves ONNX paths through the manifest). Applied blindly the operating
point lifts macro test Event F1 **0.814 → 0.834 (+0.020)** and lowers macro MAE
**8.80 → 8.70 W** — but the validation-selected configuration transfers for only
part of the appliances:

| appliance | served model | val ΔEvent F1 | test ΔEvent F1 | verdict |
|---|---|---:|---:|---|
| fridge | baseline s7 | +0.074 | +0.052 | transfers |
| washing_machine | attention s7 | +0.025 | +0.053 | transfers |
| dishwasher | attention s7 | +0.000 | +0.027 | val flat, test gains |
| kettle | attention s42 | +0.001 | −0.010 | does not transfer |
| microwave | attention s42 | +0.030 | −0.020 | does not transfer |

Two consequences:

1. **The microwave post-processing win is gone.** On the pre-routing models,
   post-processing was what pushed microwave Event F1 from 0.407 to 0.462. With
   routing, the served microwave model already reaches **0.475 without any
   post-processing**, so the ≥ 0.45 target is met by the model itself. The
   earlier gain was largely a threshold artefact of the weaker attention model.
2. **Do not apply it in serving yet.** The manifest therefore carries a
   `postprocess` block per appliance with `apply: false`, the val/test deltas and
   the reason, plus a `postprocess_summary` with the macro effect. Turning it on
   needs a larger validation split (the event counts are too small to select a
   per-appliance operating point reliably) or a per-appliance dev split.





---

## 0. Status correction (2026-11-27, merged from CORRECTION_16P1.md)


# Verification note on the −16.1 % MAE figure

**Status: the 3070 measurement stands; the *interpretation* does not.**
The midterm report's 10.45 W vs 12.45 W (−16.1 %) is what the **RTX 3070 machine**
measured for one seed with validation-Event-F1 checkpoint selection, and the
midterm report keeps that number. What this note corrects is quoting it as the
architecture's general advantage or as "target met": an independent re-run on a
second machine (RTX 5070) shows the figure is protocol-dependent.

## Evidence boundary

| machine | role | what it may be used for |
|---|---|---|
| RTX 3070 (midterm, commit `b75abb4`) | **source of every number in the midterm report** | the report itself; unchanged |
| RTX 5070 (this package) | independent verification + next-phase planning | verification notes, GitHub evidence, W5–W8 plan — **not** a replacement for the report's numbers |

## What was claimed

Several documents in this repository say attention lowers mean MAE by 16.1 %
(10.45 W vs 12.45 W) and that the proposal's ≥ 10 % target is met. That number
came from **one seed**, with each run's checkpoint chosen as the epoch with the
best *validation Event F1*.

## Why it does not generalise

`REPRODUCIBILITY_FINDING.md` §1–§9 documents the whole investigation. In short:

1. Validation Event F1 is flat across epochs (0.828 – 0.837) while validation MAE
   swings between 19.4 and 24.8 W, so the F1 rule effectively picks the MAE at
   random. Three retrainings with the **same seed** gave test MAE 18.9 / 22.2 /
   22.3 W.
2. Selecting on validation MAE instead (still validation-only) and averaging
   over seeds, the advantage is **+3.3 %** for the same 3 seeds (aggregate
   +2.1 %), not 16.1 %.
3. With 5 seeds plus SWA and per-appliance routing — the best protocol found —
   the honest number is **≈ +5 % per-appliance mean (aggregate +2.5 %), 6.6 %
   with routing (aggregate 5.2 %)**. The ≥ 10 % commitment is **not met** on the
   frozen 60 k-window dataset.
4. The same three seeds retrained inside the 5-seed batch give 7.4 %, so even the
   intermediate 8.9 %/10.1 % estimates were optimistic draws.

## What to quote instead

> "With a deterministic (validation-MAE) checkpoint rule, SWA and per-appliance
> routing over five seeds, the attention model reduces mean per-appliance MAE by
> ≈ 6.6 % (aggregate 5.2 %) at 32 % of the baseline's parameters, and improves
> Event F1 on microwave (+0.090) and washing machine (+0.049). The ≥ 10 % target
> is not yet met; closing it is W5–W8 work."

## Where the corrected evidence lives

| item | file |
|---|---|
| full investigation, 3-seed and 5-seed tables, correction notices | `REPRODUCIBILITY_FINDING.md` (§5.1, §6, §9) |
| raw per-run metrics (5 seeds, SWA) | `ml/checkpoints/seeds_swa5/seed_runs.json` |
| aggregate mean ± SD and paired CIs | `ml/checkpoints/seed_summary_swa5.json` |
| what is actually served, per appliance | `ml/checkpoints/model_manifest.json` |
| defence slides (mechanism + 5-seed audit) | `docs/NILM_Selection_Sensitivity_Defence.pptx` |
| how to run the full-history v2 pipeline | `V2_PIPELINE.md` |

## Documents that still contain the old figure

Each of these now carries a banner pointing here; the text below the banner was
left unchanged because it records what was submitted before the audit:

`MIDTERM_STATUS.md`, `MODEL_EVIDENCE.md`, `NEXT_STEPS_PLAN.md`, `README.md`,
`SYSTEM_REVIEW.md`, `HANDOFF/ALGORITHM_PROVISIONAL.md`,
`HANDOFF/REPORT_CORRECTION.md`.

Note that the **submitted midterm report itself is frozen** (traceable to commit
`b75abb4`) and should not be edited; this note governs how we *talk about* that
number from now on.

