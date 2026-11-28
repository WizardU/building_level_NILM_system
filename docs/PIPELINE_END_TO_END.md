# 建筑级 NILM 系统：端到端流程与系统效果

> 本文回答两个问题：**数据进来以后，系统怎样一步步得到电器级结果**；以及**现在这套系统的整体效果是多少**。
> 所有数字都标注来源（3070 期中 / 5070 验证 / 单 seed 流水线验证），不可混用。

```
┌─────────────┐   ┌──────────────┐   ┌──────────────┐   ┌────────────┐   ┌──────────────┐
│ 0 数据获取   │→ │ 1 预处理      │→ │ 2 训练/分解   │→ │ 3 评测      │→ │ 4 导出与服务  │
│ 原始 HDF5   │   │ 重采样/切分   │   │ Seq2Point    │   │ 阈值+指标    │   │ ONNX+manifest│
└─────────────┘   └──────────────┘   └──────────────┘   └────────────┘   └──────────────┘
                                                                            │
                                                                            ▼
                                              ┌──────────────────────────────────────┐
                                              │ 5 结果呈现：表级功率 → 楼层/楼栋聚合    │
                                              │   日用电量 / 事件 / 告警 / 覆盖率/残差  │
                                              └──────────────────────────────────────┘
```

---

## 阶段 0：数据获取

| 数据集 | 原始文件 | 内容 | 用途 |
|---|---|---|---|
| **UK-DALE** | `data/raw/ukdale.h5`（5.9 GB，NILMTK 格式） | House 1–5，约 1 s/6 s 采样，2012–2017 | 主分解任务（House 1）+ 跨户（House 2） |
| **REDD** | `data/raw/redd.h5`（0.37 GB） | 6 栋建筑，1 s/3 s 采样，两周到两月 | 跨建筑分解 |
| **WHITED** | 原始 .mat 波形（**不在便携包内**） | 100 台设备、994 条 44.1 kHz V-I 记录 | 电器识别（分类） |
| **PLAID** | `data/processed/plaid/plaid_2017_grouped.npz` | 719 条 V-I 记录、11 类 | 负荷识别（分类） |
| 演示回放 | `data/processed/replay/` | 一天 6 s 聚合流 | 实时链路演示 |

---

## 阶段 1：预处理（把原始数据变成训练窗口）

| 数据集 | 脚本 | 关键处理 | 产物 |
|---|---|---|---|
| UK-DALE | `ml/preprocess/ukdale.py` | NILMTK 表 → 6 s 重采样 → 清洗（裁剪负值/尖峰、缺口 ffill≤60 min）→ 时序 70/15/15 → 滑窗 W=599、stride 30 → mains z-score（仅 train 统计）、target 用 train 的 mean/std | `ukdale_house1_{appliance}_{split}.h5`（x,y）+ `dataset_manifest.json`（stats / 窗口数 / 阈值） |
| REDD | `ml/preprocess/redd.py` | 双 mains 相加作总表 → 同上窗口化 → **按建筑切分**（train 1–4 / val 5 / test 6） | `redd_cross_building_*.h5` + `redd_dataset_manifest.json` |
| WHITED | `ml/preprocess/whited.py` | 44.1 kHz 电流通道 → 19 维手工特征（rms/peak/crest/zcr/…/谐波比/浪涌比） | `whited_features.npz`（994×19）+ device-holdout 划分 |
| PLAID | `ml/preprocess/plaid.py` | V-I 波形 → 527 维特征（分块均值、统计量、I–P 轨迹） | `plaid_2017_grouped.npz`（487/96/136，型号组零泄漏） |
| v2（独立轴） | `preprocessing/{UKDALE,REDD,PLAID,WHITED}/*_v2.py` | 全历史、stride 16/599、仅归一化 mains | `data/processed/ukdale_house1_v2_*.h5`（90 万窗口）——**不与主表混用** |

**为什么窗口是 599**：6 s × 599 ≈ 1 小时上下文；Seq2Point 用"一小时聚合波形 → 预测中心点时刻的电器功率"。

---

## 阶段 2：训练与分解

**模型**：Seq2Point N-to-1 一维卷积

| 模型 | 结构 | 参数量 |
|---|---|---|
| baseline | 5 层 Conv1d（宽核）+ 全连接 | 30.70 M |
| dilated | 膨胀卷积堆叠 | 约 31 M |
| attention | 膨胀卷积 + 通道/时序注意力 | 9.84 M |

**训练目标**：MSE 或 class-balanced weighted Huber（pos_weight = 10）。
**选点规则**：val Event F1 ≥ 0.95 × 最优 的候选中取 val MAE 最小（预先注册，见 `ALGORITHM_PROTOCOL.md`）。
**产物**：`{appliance}_{model}.pt` + 每 run 一行 JSON（`mae/rmse/sae/state_f1/event_f1/on_threshold`）+ 预测 `npz`。

一次完整运行的命令：

```powershell
cd NILM\ml
# 5 电器 × baseline/attention × seed 42，8 epoch
.venv\Scripts\python.exe -m train.train_seeds --seeds 42 --models baseline attention `
    --epochs 8 --select-on f1 --out ..\ml\checkpoints\system\ukdale
# 分类分支
.venv\Scripts\python.exe -m train.train_plaid
.venv\Scripts\python.exe ..\scripts\train_whited_features.py
```

---

## 阶段 3：评测（数字是怎么算出来的）

1. **反归一化**：`ŷ_W = ŷ_norm × y_std + y_mean`；
2. **阈值校准**：在 val 上按 Event F1 调 `τi`（fridge 50 / kettle 500 / microwave 200 / dishwasher 100 / washing 100 W）；
3. **指标**：
   - MAE / RMSE / SAE（逐窗口、单位 W）；
   - **State F1**：每个 6 s 点按 `ŷ ≥ τi` 判 ON/OFF 后逐点比对；
   - **Event F1**：从 ON/OFF 序列提取上升沿事件，按 ±10 个采样点（±60 s）一对一匹配；
   - 宏平均 = 5 电器算术平均；多种子给 mean ± SD + 30 窗块 bootstrap CI。
4. **外部验证**：House 2（未见房屋）、REDD building 6（未见建筑）。

---

## 阶段 4：导出与服务

```
checkpoint .pt ──export_onnx──▶ {appliance}_{model}.onnx  (输入 aggregate[N,1,599] → 输出 power[N,1])
                              + {appliance}_{model}.json   (stats / threshold / params / SHA-256)
                                     │
                          build_manifest.py
                                     ▼
                        model_manifest.json  ← 逐电器路由（appliance → onnx + threshold + seed）
                                     │
                     InferenceEngine (ONNX Runtime, CPU)
                                     ▼
        FastAPI: /disaggregation /events /analytics /alerts /buildings /meters …
                                     ▼
        Vue 3 Web（楼栋→楼层→电表→电器）+ Uni-app H5（移动端）
```

- **输入端**：`replay` 适配器把真实聚合流按 6 s 推送（模拟 Modbus/MQTT 智能电表）；
- **推理端**：每 6 s 取最近 599 点聚合功率 → 归一化 → 5 个 ONNX 模型 → 反归一化 → 各电器功率；
- **系统状态**：`/readyz` 报告 `backend=onnx`、`manifest=true`、每电器模型与 seed；
- **契约**：OpenAPI 38 路径 / 50 操作，21 项自动化检查。

---

## 阶段 5：结果呈现（用户最终看到什么）

| 层级 | 输出 | 计算方式 |
|---|---|---|
| 电器级 | 每 6 s 功率曲线、日/月用电量 kWh、ON/OFF 事件、超阈值告警 | ONNX 推理 + 阈值 |
| 电表级 | 该表总功率、分项分解、**未建模残差** | Σ电器估计 + (总表 − Σ) |
| 楼层 / 楼栋级 | 楼层/楼栋总功率与趋势 | Σ meters（不做跨表推断） |
| 系统级 | 覆盖率（解释了多少负荷）、延迟、模型版本 | 汇总计算 |

**覆盖率是关键诚实指标**：UK-DALE House 1 的 5 类电器只占平均功率 **31.3 %**（101.8 W / 325.0 W），其余 68.7 % 记为未建模残差。

---

## 现在这套系统的整体效果

### A. 分解精度（UK-DALE House 1，13,013 测试窗口）

| 模型 | 宏 MAE (W) | 宏 Event F1 | 宏 State F1 | 来源 |
|---|---:|---:|---:|---|
| baseline | **12.45** | 0.789 | 0.790 | 3070 期中（8 epoch，seed 42） |
| attention | **10.45** | **0.797** | 0.762 | 同上 |
| dilated | 12.99 | 0.786 | 0.733 | 同上 |
| attention（5-seed + SWA） | 9.83 ± 0.4 | — | — | 5070 验证 |
| 逐电器路由（fridge→baseline，其余→attention） | **9.56** | — | — | 5070 验证（best-val seed，偏乐观） |

逐电器（attention，3070）：fridge 22.7 / kettle 6.98 / microwave 5.91 / dishwasher 6.96 / washing 9.69 W。

### B. 外部泛化

| 场景 | 结果 | 说明 |
|---|---|---|
| House 2（跨户，44,141 窗口） | attention 13.97 W / EvF1 0.775；baseline 15.06 / 0.814 | attention 在未见房屋上**不如** baseline（负面结果，已写入报告 §5.3） |
| REDD building 6（跨建筑） | 仅 fridge 可评估：baseline 37.77 W / EvF1 0.665；attention 43.38 / 0.695 | 洗碗机/洗衣机在 b6 几乎无用电（ON 0.00 % / 0.02 %）→ 现有划分退化，需 LOBO 重切 |

### C. 分类（负荷识别）

| 数据集 | top-1 | top-3 | macro-F1 | 设置 |
|---|---:|---:|---:|---|
| WHITED（40 类） | 44.1 % | 71.8 % | 27.0 % | 20 台未见设备 |
| PLAID（11 类） | 61.0 % | 85.3 % | 65.0 % | 型号组零泄漏 |

### D. 系统性能

| 指标 | 实测 |
|---|---|
| API 契约 | 38 路径 / 50 操作 / 9 路由模块 |
| 自动化检查 | 21 项（数据新鲜时 21/21） |
| 延迟 | disaggregation overview ≈ 56 ms；buildings 4 ms；appliances 14 ms；meters 2 ms |
| 模型 | 5 个 ONNX（attention），CPU ONNX Runtime |
| 覆盖率 | 31.3 % 建模 / 68.7 % 残差 |

### E. 一句话总结

> 系统已经能**端到端跑通**："原始 HDF5 → 窗口 → 训练 → ONNX → API → 楼栋/表/电器视图"，
> 单户分解达到 MAE ≈ 10–12 W、Event F1 ≈ 0.79；但**跨建筑泛化还很弱**（REDD 只有 fridge 可评，
> House 2 上 attention 退化），**建模覆盖率只有 31 %**，分类精度 44–61 %。
> 也就是说：**平台级建筑 NILM 的骨架已经成立，精度与跨建筑迁移仍是下一阶段的主要任务。**

---

## 四库流水线验证（当前正在跑）

一次性跑通四库的命令与产物：

```powershell
cd NILM\ml
.venv\Scripts\python.exe -m train.train_seeds --seeds 42 --models baseline attention --epochs 8 --select-on f1 --out ..\ml\checkpoints\system\ukdale
.venv\Scripts\python.exe -m train.train_seeds --seeds 42 --appliances dishwasher fridge washing_machine --models baseline attention --epochs 8 --select-on f1 --data-manifest ..\data\processed\redd_dataset_manifest.json --out ..\ml\checkpoints\system\redd
.venv\Scripts\python.exe -m train.train_plaid
.venv\Scripts\python.exe ..\scripts\train_whited_features.py
.venv\Scripts\python.exe ..\scripts\system_report.py --commit <hash>
```

产物：`ml/checkpoints/system/system_metrics.json` + `docs/SYSTEM_TRAINING_<date>.md`。
**注意**：这是单 seed 的"流水线验证"，用于证明四库都能进入同一系统；**不是结果表**，不得引用。


---

## 附：四库流水线验证（2026-11-29，merged from SYSTEM_TRAINING）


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

