# GitHub preprocessing audit — UK-DALE and WHITED

Source branch: `MUST-BIT-BEIE-FYP-2026/fyp-2026-042`, `feat/data-preprocessing`
Scripts: `preprocessing/UKDALE/preprocess_ukdale.py`, `preprocessing/WHITED/preprocess_whited.py`

## WHITED — actual run

Ran the GitHub script unchanged except for local input/output paths:

```text
INPUT  NILM/data/raw/whited        (994 FLAC files)
OUTPUT NILM/report_build/his_whited
```

Output:

```text
whited_dataset.npz                 363.8 MB
X_train (695, 2, 44100) float64
X_val   (149, 2, 44100) float64
X_test  (150, 2, 44100) float64
label_mapping.json                 100 classes
```

### Problems found

1. **100 labels, not 40 appliance classes**
   - The script uses `parts[0] + "_" + parts[1]`, e.g. `AC_Electrolux`, `CFL_IKEA15W`.
   - This is a brand/model label, not an appliance-type label.
   - Local pipeline uses 40 appliance classes.

2. **Random split leaks devices**
   - `train_test_split(..., random_state=42, stratify=y_encoded)` splits individual transient samples.
   - 994 files come from 100 devices; each device contributes multiple transients.
   - In the generated split, **150/150 test samples (100%) have a device that also appears in train**.
   - Any accuracy from this split measures device memorisation, not generalisation.

3. **No device group saved**
   - The NPZ stores only `X/y`; no filename or device id.
   - The split cannot be audited or reproduced as a device-holdout split from the NPZ alone.

4. **No model / no comparison**
   - The script stops at preprocessing. There is no classifier, no top-1/top-3, no comparison with the local RF baseline.
   - Therefore it does not demonstrate an accuracy improvement.

## UK-DALE — cannot run as written

1. **Missing PyTables**
   - The script uses `pandas.read_hdf`.
   - The project venv has no `tables`/PyTables; the README dependency list also omits it.
   - Local reader uses `h5py` directly and does not need PyTables.

2. **Wrong channel mapping**
   - Script:
     ```python
     fridge_s = load_ukdale_series(..., meter='meter6')
     ```
   - UK-DALE house 1:
     ```text
     meter6  -> dishwasher
     meter12 -> fridge
     ```
   - Training on meter6 and calling it fridge is invalid.

3. **No split, no normalisation, no manifest**
   - The script writes raw `X`/`Y` with `stride=1`.
   - No train/val/test split, no z-score, no per-appliance stats, no window counts, no replay.
   - Not compatible with the local training pipeline without a rewrite.

4. **Memory risk**
   - `stride=1` on a multi-month UK-DALE series produces millions of 599-point windows.
   - A full run is not practical on a laptop.

## Conclusion

- **WHITED**: the script runs, but its labels and random split make its result non-comparable and leaky. No evidence of improvement.
- **UK-DALE**: the script does not run out-of-box and uses the wrong appliance channel; its output is invalid for fridge training.
- **Do not replace** `ml/preprocess/ukdale.py` or `ml/preprocess/whited.py` with these scripts.
- Possible useful idea: the raw 1-second WHITED waveform could be tested with a CNN under a **device-holdout** split, but that is a new experiment, not this preprocessing pipeline.
