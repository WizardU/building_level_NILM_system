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
