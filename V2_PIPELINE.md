# v2 full-history pipeline (how to run the real training on the 3070)

The midterm models were trained on the **package** windows: ~60 k train windows
per appliance, 1 January – 1 November 2014, z-scored on the whole series. The v2
preprocessing scripts (`preprocessing/UKDALE/preprocess_ukdale_v2.py`) build the
**full-history** version: 875 k – 947 k train windows per appliance, z-score
fitted on the training split only, chronological 70/15/15 split.

That is 15× more data, and it is the only remaining lever with a realistic
chance of closing the ≥10 % MAE gap (checkpoint selection, SWA and routing have
all been tried and quantified — see `REPRODUCIBILITY_FINDING.md` §5–§9).

Because the data volume is large, run it on the 3070 machine. Everything below
is already wired and smoke-tested on this machine.

## 1. Import the v2 `.npz` into the project's window format

```powershell
cd NILM\ml
.venv\Scripts\python.exe -m preprocess.import_v2
```

* reads `preprocessing/UKDALE/ukdale_processed_data/ukdale_building1_<appliance>.npz`
  (+ `<appliance>_stats.json`),
* writes `NILM/data/processed/ukdale_house1_v2_<appliance>_<split>.h5`
  (`x` = the already z-scored aggregate, stored as float16 like the package files;
  `y` = the appliance target normalised with **training-split** mean/std),
* writes `NILM/data/processed/dataset_manifest_ukdale_house1_v2.json`.

It never overwrites the package `dataset_manifest.json`. Measured on this
machine: **2.69 GB** of HDF5 across the 15 files, 4 630 798 windows in total
(875 k – 947 k train windows per appliance, 5.0 k – 5.6 k val/test), and about
**9 minutes** for the whole import (each `.npz` holds a 2.2 GB `X_train` that has
to be decompressed once).

Smoke-check (already verified here):

```powershell
.venv\Scripts\python.exe -m preprocess.import_v2 --limit 20000 --appliances fridge
.venv\Scripts\python.exe -m train.train_seeds --seeds 7 --appliances fridge `
    --models baseline attention --epochs 1 --select-on mae `
    --data-manifest ..\data\processed\dataset_manifest_ukdale_house1_v2.json `
    --out ..\.tmp\v2_smoke
```

The smoke run produced a valid checkpoint whose `stats` are the v2 ones
(`agg_mean 380.848`, `agg_std 461.985`, `y_mean 36.46`, `y_std 51.008` for the
fridge), which is what the serving engine needs to normalise raw watts the same
way.

## 2. Train

```powershell
cd NILM\ml
.venv\Scripts\python.exe -m train.train_seeds `
    --seeds 7 --models baseline attention --epochs 4 `
    --select-on mae --swa-k 3 `
    --data-manifest ..\data\processed\dataset_manifest_ukdale_house1_v2.json `
    --out ..\ml\checkpoints\seeds_v2
```

Then aggregate exactly as before:

```powershell
.venv\Scripts\python.exe -m eval.seed_summary `
    --runs ..\ml\checkpoints\seeds_v2\seed_runs.json `
    --out ..\ml\checkpoints\seed_summary_v2.json
```

**Cost estimate.** Measured throughput on this machine, including validation and
test evaluation, is **≈12 200 windows/s** (the 5-seed package run did 50 runs ×
8 epochs × 60 797 windows in 33.3 min). At 900 k windows that is ≈75 s/epoch
here; a 3070 at roughly 2.5× slower gives **≈190 s/epoch**:

| scope | runs | GPU time on a 3070 |
|---|---|---|
| 1 seed × 2 models × 5 appliances × 4 epochs | 10 | ~2 h |
| 1 seed × 2 models × 5 appliances × 8 epochs | 10 | ~4 h |
| 3 seeds × 2 models × 5 appliances × 4 epochs | 30 | ~6 h |
| 3 seeds × 2 models × 5 appliances × 8 epochs | 30 | ~12 h |

Recommendation: start with **1 seed, 4 epochs, 5 appliances** (~2 h, can run in
one evening), compare against the package-data numbers in
`seed_summary_swa5.json`, and only then spend the 12 h on the full 3-seed run.
Per-epoch cost also dominates the import cost, so re-importing after a
preprocessing change is cheap by comparison.

## 3. Rules for reporting the v2 results

1. **Never mix v2 numbers with the midterm numbers.** The split, the statistics
   and the window counts all differ, so the two are not comparable; report v2 as
   a separate W5+ table with its own baseline.
2. **Quote the same protocol** as the package result: `--select-on mae`,
   `--swa-k 3`, 1 (or 3) seeds, mean ± SD over seeds, and the per-appliance
   table — not a single best run.
3. **Re-derive the routing** from whichever seed batch you end up with
   (`ml/export/build_manifest.py --source <seed dir> --runs <seed dir>/seed_runs.json`)
   instead of reusing the package-manifest choice: §9 shows the picks are only
   3/5–5/5 stable.
4. The v2 validation/test splits are small (≈5.4 k windows for the fridge), so
   Event F1 is noisy there; prefer MAE for the headline and treat Event F1 as a
   secondary, per-appliance signal.

## 4. If v2 still does not reach ≥10 %

Then the honest conclusion for the thesis is the one in
`REPRODUCIBILITY_FINDING.md` §9: a conditional, appliance-specific advantage of
about 5 % MAE (≈6.6 % with routing) plus a real Event-F1 gain on
microwave / washing machine. That is a defensible contribution; a 16.1 % claim
that does not survive a seed change is not.
