# Four-dataset system training (pipeline validation)

**Generated:** 2026-11-29T06:24:17+08:00  
**Machine:** Wizard (Windows AMD64)  
**Commit:** `963c068`  
**Protocol:** 8 epochs, 1 seed (42), f1 selection, MSE  
**Scope:** pipeline validation over four datasets; not a results table

| Dataset | Task | Protocol | Key metrics |
|---|---|---|---|
| UKDALE | disaggregation | UK-DALE House 1, chronological 70/15/15, 13,013 test windows | baseline: MAE 11.47 W / Event F1 0.784; attention: MAE 9.71 W / Event F1 0.786 (collapsed 0/10) |
| REDD | disaggregation | REDD cross-building split (train 1-4 / val 5 / test 6), 3 appliances | baseline: MAE 19.39 W / Event F1 0.282; attention: MAE 15.44 W / Event F1 0.251 (collapsed 0/6) |
| PLAID | classification (load identification) | PLAID 2017 grouped split, zero model-leakage | top-1 0.6103 / top-3 0.8529 / macro-F1 0.6499 |
| WHITED | classification (appliance identification) | WHITED v1.1, 20 held-out physical devices, 19 handcrafted features; retrained from the cached feature matrix, top-3 identical to the frozen run and top-1 differs by 2 of 195 predictions | top-1 0.4513 / top-3 0.7179 / macro-F1 0.265 |

> Single seed, one epoch budget, no averaging: this proves the four-dataset pipeline runs end-to-end. It is **not** an evidence table and must not be quoted as a result; see ALGORITHM_PROTOCOL.md for the registered protocol.

Raw files: `ml/checkpoints/system/{ukdale,redd}/seed_runs.json`, `ml/checkpoints/plaid_metrics_retrained_2026-11-29.json`, `ml/checkpoints/whited_metrics_retrained_2026-11-29.json` (the frozen `plaid_metrics.json` / `whited_metrics.json` are kept unchanged as the midterm evidence).
