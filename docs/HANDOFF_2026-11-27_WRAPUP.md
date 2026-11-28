# Session wrap-up — 2026-11-27, 01:30

Everything is stopped: no training job, no backend, port 8000 closed, GPU idle.
This note is the state of play for tomorrow.

## 1. Where the research actually stands

The midterm's **−16.1 % MAE is retracted** as a protocol artefact, not an
architectural result. The evidence chain, all reproducible from this repo:

| protocol (validation-only selection) | per-appliance mean | aggregate mean |
|---|---:|---:|
| best val Event F1, 3 seeds (≈ what the report did) | +3.3 % | +2.1 % |
| best val MAE, 3 seeds | +5.4 % | +3.3 % |
| + SWA(3), 3 seeds | +8.9 % | +6.0 % |
| + SWA(3), 5 seeds | +5.1 % | +2.5 % |
| + per-appliance routing, 5 seeds | **+6.6 %** | **+5.2 %** |

**The proposal's ≥10 % target is not met on the packaged 60 k-window dataset.**
The advantage is real but appliance-specific (kettle +16.9 %, microwave +7.3 %,
washing +5.1 %, dishwasher +3.9 %, fridge ≈0 and routed to the baseline) and
largest at event level (microwave Event F1 0.507, washing 0.883, both above the
old post-processed numbers).

Do not quote −16.1 % — see `CORRECTION_16P1.md`, which now sits at the top of
every document that still contains the old figure.

## 2. What was verified tonight (all green)

| check | result |
|---|---|
| backend suite (`backend\.venv\...\pytest tests -q`) | **84 passed, 4 skipped** |
| ML suite (six files, see `TESTING.md`) | **70 passed** |
| `/readyz` | `status=ok`, `manifest=true`, per-appliance models listed |
| `scripts/smoke_api.py` (live server, real ONNX) | **21/21** |
| package-data regression (default manifest) | 13,013 test windows, 1-epoch MAE 22.35 W |
| v2-data path (after the eval fix) | 5,347 test windows — the correct v2 split |
| manifest ↔ ONNX integrity | all 5 SHA-256 match; `serving/` holds exactly the 5 referenced files |
| defence deck | 2 slides, rebuilt from `report_build/build_defence_deck.py` |

## 3. Fixed during the wrap-up (were real problems)

1. **Seven documents still claimed "−16.1 %, target met"** → each now carries a
   correction banner pointing to `CORRECTION_16P1.md`; their bodies are unchanged
   because they record what was submitted.
2. **`build_manifest.py` read stale post-processing evidence** (pre-SWA
   `postprocess_summary.json`) → now reads `postprocess_serving/`.
3. **Orphan serving artefacts** from the 3-seed batch (168 MB, superseded by the
   5-seed routing) → deleted; `serving/` now matches the manifest exactly.
4. **Partial invalid v2 run** (`seeds_v2`, 351 MB from the run with the wrong
   test split) → deleted.
5. **New tests broke CI collection** (`import h5py` before `importorskip`) → fixed;
   CI's ML job now also runs `test_model_manifest.py` and `test_import_v2.py`.
6. **`TESTING.md` counts were stale** (84/1, 61) → corrected to 84/4 and 70.
7. **Deck scripts lived in gitignored `.tmp`** → moved to `report_build/` so the
   deliverable is reproducible.

## 4. Tomorrow, in priority order

### P0 — re-run the v2 pilot (≈65 min on this machine)

This is the only experiment that answers "does 15× more data help?". It was
stopped tonight after the evaluation bug was found; the fix is in place and
tested, so this run is now meaningful.

```powershell
cd NILM\ml
.venv\Scripts\python.exe -m train.train_seeds --seeds 7 --models baseline attention `
    --epochs 4 --select-on mae --swa-k 3 `
    --data-manifest ..\data\processed\dataset_manifest_ukdale_house1_v2.json `
    --out ..\ml\checkpoints\seeds_v2
.venv\Scripts\python.exe -m eval.seed_summary `
    --runs ..\ml\checkpoints\seeds_v2\seed_runs.json `
    --out ..\ml\checkpoints\seed_summary_v2.json
```

Decision rule before spending 3070 time:

* attention's per-appliance mean advantage on v2 **≥ 8 %** → data volume is the
  bottleneck; run the 3070 grid (`V2_PIPELINE.md`, 2 h first pass).
* **≤ 6 %** → data volume is not the bottleneck; pivot to model/loss work
  (receptive field, loss weighting, per-appliance heads) instead of 12 GPU-hours.

**RESULT (2026-11-27, 43 min): the rule fired on the negative branch.**

| appliance | v2 baseline | v2 attention | Δ% |
|---|---:|---:|---:|
| fridge | 20.09 | 20.91 | −4.1 |
| kettle | 5.04 | 4.79 | +5.0 |
| microwave | 3.77 | 4.37 | −16.1 |
| dishwasher | 15.19 | 15.52 | −2.2 |
| washing_machine | 9.09 | 9.51 | −4.6 |
| **macro** | **10.64** | **11.02** | **−4.4** |

With 15× more data the attention model is **worse** than the baseline on four of
five appliances. All attention runs selected their final epoch, so this is not
under-training: the attention advantage was a small-data effect, and at 900 k
windows the 3× larger baseline wins on capacity. Full write-up in
`REPRODUCIBILITY_FINDING.md` §11; side-by-side table in
`ml/checkpoints/v2_vs_package.md`.

**Follow-up (same day): capacity is the mechanism.** The attention model gained
an optional `--width` multiplier (default 1 = shipped architecture, so nothing
existing changed) and was retrained on v2 at width 2 (19.7 M params):

| appliance | baseline (30.7 M) | w1 (9.8 M) | w2 (19.7 M) | Δ% w1 | Δ% w2 |
|---|---:|---:|---:|---:|---:|
| fridge | 20.09 | 20.91 | 18.32 | −4.1 | **+8.8** |
| kettle | 5.04 | 4.79 | 4.04 | +5.0 | **+19.9** |
| microwave | 3.77 | 4.37 | 4.81 | −16.1 | −27.5 |
| dishwasher | 15.19 | 15.52 | 9.94 | −2.2 | **+34.6** |
| washing_machine | 9.09 | 9.51 | 9.31 | −4.6 | −2.4 |
| **macro** | — | — | — | **−4.4** | **+6.7** |

Macro moves from −4.4 % to +6.7 % at two thirds of the baseline's parameters, so
the v2 reversal was mostly a capacity effect. Two caveats: microwave's worse MAE
is a metric artefact (the v2 test period is 0.26 % ON, so MAE rewards predicting
zero — its **Event F1 actually improves**, 0.667 → 0.727), and +6.7 % is still
below the ≥10 % target. An equal-capacity run (width 3, 29.6 M ≈ baseline 30.7 M)
is in flight; its result decides whether the architecture helps at matched
parameter count.

**Equal-capacity result (width 3, 49.9 min): +5.5 % macro.** So the benefit is
not monotonic in width (w2 +6.7 %, w3 +5.5 %, one seed each and within noise of
each other), and at matched capacity the advantage is ≈5 % — the same order as
the package-data result. Reading: the architecture is a *cheap* way to match a
3× larger baseline (at 9.8 M it matched 30.7 M on package data; at 19.7 M it
beats it by ~7 % on full-history data), but it does not scale into ≥10 %.

**Next prerequisite before quoting any of this: 3 seeds of width 2** (the
cheapest configuration that beats the baseline on full-history data). That run is
in flight (`ml/checkpoints/seeds_v2_w2_s3`, 15 trainings ≈ 2.5 h); widths 2 and 3
differ by ~1 point, which is inside the seed spread measured in §9, so the
single-seed numbers must not be quoted as results.

**3-seed outcome (finished 17:16): the run invalidated the numbers instead of
confirming them.** Three of fifteen trainings *collapsed to a constant output*
(prediction std 0.00 W, Event F1 0.000) and one more was a near-collapse — MSE on
0.6 %-ON appliances has a "predict the mean" optimum that several seeds fall into
over 900 k windows. Worse, seed 7 run twice in identical configuration gave
microwave −27.5 % and +14.1 % (42-point swing from nondeterminism). See
`REPRODUCIBILITY_FINDING.md` §11.2.

Guards added: every run now records `collapsed`/`pred_std`/`pred_peak`,
`seed_summary` and `compare_batches` exclude collapsed runs, and
`tests/test_collapse_guard.py` (5 tests) pins the predicate. Suites: ML 79
passed, backend 88 passed / 5 skipped.

**Tomorrow's first experiment is therefore fixed:** rerun width 2 with the
weighted loss (`--weighted-huber`) and ≥3 seeds on v2, plus the baseline with the
same loss and seeds for a fair pair. Until that lands, the honest statement about
full-history data is "inconclusive at this sample size".

**Where the ≥10 % target stands after today:** not met on either dataset with any
configuration tried. The only numbers with a spread behind them are the package
data ones (5 seeds: +5.1 % per-appliance, +6.6 % with routing); every full-history
number so far is single-seed, collapsed or nondeterministic. Remaining untried
levers: weighted loss (now the priority), longer context for fridge/dishwasher,
and per-appliance tuning.




### P1 — do **not** run the 3070 grid as planned

The question it was meant to answer ("does more data close the ≥10 % gap?") is
answered, and the answer is no. A 3070 run is only worth it after a *model-side*
change that looks promising on the packaged data, or to replicate the negative
result with 3 seeds if the thesis wants the dataset-size study at full strength
(~12 GPU-hours, optional).


### P1b — if P0 does not deliver (mean advantage ≤ 6 %): model/loss queue

In order of cost:

1. **Longer context.** W=599 at 6 s is one hour. Fridge duty cycles are 20–40 min
   and dishwasher/washing runs last 1–3 h, so one hour may be too short for the
   long-cycle appliances. Re-preprocess with W=1799 (3 h) and retrain fridge +
   dishwasher only (~1.5 h on this 5070). Hypothesis: helps exactly the two
   appliances where attention currently loses.
2. **Weighted Huber** (already implemented, `--weighted-huber`). Targets ON
   samples; most relevant for kettle/microwave (ON ratio < 1 %), where the
   absolute MAE is already good but Event F1 is fragile.
3. **Error decomposition.** MAE is dominated by ON-state error. Check the signed
   bias per appliance (over- vs under-prediction) — if attention systematically
   under-predicts high-power appliances, a per-appliance calibration factor is a
   one-line fix that could matter more than architecture.
4. **Architecture.** Capacity is demonstrably not the constraint (attention has
   32 % of the baseline's parameters and still wins on 3/5 appliances), so do not
   add parameters. If anything, try per-appliance output heads.


### P2 — midterm report (due 11/30)

The report is frozen at `FYP-042Progress Report(2).docx` and should stay that
way. Two decisions remain:

* whether to add the one-sentence selection caveat to §5 (it strengthens the
  document, but means producing a `(3).docx`);
* the TOC field update that was already pending.

If the answer is "no changes", the defence slides already carry the honest
version and nothing else is needed.

**Drafted caveat (ready to paste at the end of §5.2, before the §5.3 table):**

> Checkpoints were selected on the validation split by Event F1. Because that
> criterion is nearly flat across epochs (0.828 – 0.837) while validation MAE
> varies by several watts, the reported MAE is sensitive to the selection rule;
> a deterministic MAE-based rule, three seeds and per-appliance routing are
> being evaluated for the final report (§6.1, W5).

That is three sentences, adds no new numbers, and pre-empts the obvious
question without contradicting anything already in the document.


### P3 — optional cleanups

* API docs: document `manifest` and `models{}` on `/readyz` and
  `/disaggregation/models`;
* post-processing: `apply: false` everywhere today; revisit only with a larger
  validation split (v2's val is ~5 k windows, so not yet).

## 5. Open risks / things to remember

* **v2 val/test are small** (5.0–5.6 k windows) → Event F1 is noisy there; lead
  with MAE on v2.
* **Never mix v2 and package numbers** in one table — different split, statistics
  and window counts.
* **Serving thresholds are calibrated per checkpoint** (dishwasher 928.5 W,
  washing machine 600.7 W, kettle 479.9 W, microwave 138.1 W, fridge 25.0 W).
  That is consistent with the reported Event F1 but changes dashboard energy
  accounting versus the 100 W config defaults.
* **`NILM/.npmrc`** pins the npmmirror registry with `strict-ssl=false`. That is
  machine-specific; delete it before pushing this tree to GitHub.
* **`NILM/` is not a git repository, and `NILM_course/` (the actual repo) does not
  contain tonight's work.** Checked at wrap-up: `NILM_course` has a clean tree but
  is **14 commits ahead of `origin/main`**, and it has no
  `ml/train/train_seeds.py`, `ml/eval/seed_summary.py`, `ml/preprocess/import_v2.py`,
  `ml/export/build_manifest.py` or `tests/test_model_manifest.py`. So the whole
  session's code is unversioned. Decide tomorrow:
  (a) `git init` the `NILM/` tree and push it as its own repo, or
  (b) copy the changed subset into `NILM_course` and commit there, or
  (c) at minimum zip it as a dated archive.
  Then push the 14 pending commits.
* Disk: `ml/checkpoints` is 12.6 GB (seed batches are the bulk). Fine now, but
  prune `seeds_f1/`, `seeds_12ep/`, `seeds_swa/` first if space is needed —
  their numbers are already summarised in `seed_summary_*.json`.

## 6. Authoritative files

| question | file |
|---|---|
| why −16.1 % is dead | `REPRODUCIBILITY_FINDING.md` (§1–§9), `CORRECTION_16P1.md` |
| 5-seed numbers | `ml/checkpoints/seed_summary_swa5.json`, `seeds_swa5/seed_runs.json` |
| what is served, per appliance | `ml/checkpoints/model_manifest.json` |
| post-processing evidence on the served models | `ml/checkpoints/postprocess_serving/postprocess_summary.json` |
| how to run v2 | `V2_PIPELINE.md` |
| test expectations | `TESTING.md` |
| environment / how to reproduce the setup | `ENVIRONMENT.md` |
| defence slides | `docs/NILM_Selection_Sensitivity_Defence.pptx` (build: `report_build/build_defence_deck.py`) |
| PLAID classifier result | `ml/checkpoints/plaid_metrics.json` (test top-1 61.0 %, top-3 85.3 %, macro-F1 0.650) |
