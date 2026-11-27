# v2 full history (1 seed) vs package (5 seeds)

Reference seeds: [7, 17, 42, 123, 2024]  |  candidate seeds: [7]

| appliance | package (5 seeds) baseline | package (5 seeds) attention | Δ% | v2 full history (1 seed) baseline | v2 full history (1 seed) attention | Δ% |
|---|---:|---:|---:|---:|---:|---:|
| fridge | 17.85 | 19.19 | -7.5 | 20.09 | 20.91 | -4.1 |
| kettle | 7.57 | 6.29 | +16.9 | 5.04 | 4.79 | +5.0 |
| microwave | 7.05 | 6.54 | +7.3 | 3.77 | 4.37 | -16.1 |
| dishwasher | 7.27 | 6.99 | +3.9 | 15.19 | 15.52 | -2.2 |
| washing_machine | 10.68 | 10.13 | +5.1 | 9.09 | 9.51 | -4.6 |
| **macro (mean of per-appliance)** | 10.08 | 9.83 | **+5.1** | 10.64 | 11.02 | **-4.4** |

Aggregate-mean reduction: package (5 seeds) +2.53 %, v2 full history (1 seed) -3.64 %.

**Decision: do not spend the GPU hours yet.** v2 full history (1 seed) is only -4.4 % (threshold 6 %): the bottleneck is the model/loss, not the data.
