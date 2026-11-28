# 清单合集（CHECKLISTS）

> 合并自 `SUBMISSION_CHECKLIST_1130.md` + `CHECKLIST_3070_MIDTERM.md`（2026-11-29 精简）。
> 一：11/30 提交清单；二：3070 执行清单。

## 一、11/30 提交清单

﻿# 期中报告提交清单（2026-11-30）

> 报告文件：`docs/FYP-042Progress Report(3).docx`（36 页，4 个 `[3070-RESULT]` 占位待填）
> 提交渠道：**WEMUST 问卷**（11/30 当天）；仓库 `draft/` 提 PR（11/29 前）

## 1. 提交前必须完成（按顺序）

| # | 事项 | 在哪做 | 验收 |
|---|---|---|---|
| 1 | 填 4 个占位：Change 4 Approval（导师确认日期/周次）、Table 5.1 3-seed 脚注、§5.3 选点数字、Appendix A tag | 3070 + 导师 | 全文搜索 `[3070-RESULT` 为 0 |
| 2 | 更新目录域（Word：Ctrl+A → F9 → 只更新页码；或引用→更新目录） | 有 Word 的机器 | 目录页码与实际一致 |
| 3 | 封面确认：Group FYP-042 / Version v1.0 / Date 2026-11-30 | 同上 | 三项齐全 |
| 4 | 导出最终 PDF | 同上 | 文件名 `FYP-042Progress Report(3).pdf` |
| 5 | 检查表号/图号/引用交叉一致（Table 1.1–5.4、Table 6.1–6.2、Table G.1、Figure 5.2/5.3/6.1） | 同上 | 全文无 "Table 1 " 这类旧编号 |
| 6 | 全文搜索 `[TBD]`、`TODO`、`XXX` | 同上 | 0 命中 |
| 7 | 仓库 `draft/` 放入 docx+pdf，开中期 PR | 本机 | PR 链接 |
| 8 | WEMUST 问卷提交 | 11/30 | 提交回执 |

## 2. 占位内容来源

| 占位 | 数据来源 |
|---|---|
| Table 5.1 3-seed 脚注 | 3070：`train_seeds --seeds 7 17 42 --models baseline attention --epochs 8 --select-on f1` → `seed_summary` |
| §5.3 选点数字 | 3070：同 seed 三次复训 fridge baseline（`train_one --appliance fridge --model baseline --epochs 8 --seed 42`，重复 3 次） |
| Appendix A tag | 3070：`git tag midterm-2026-11-30-evidence && git push --tags` |
| Change 4 Approval | 导师确认（日期 + LogBook 周次） |

## 3. 提交后（12/07 口头答辩前）

- 10 分钟 deck（`docs/NILM_Selection_Sensitivity_Defence.pptx` 可作骨架）
- 演示：`/readyz` backend=onnx + smoke 21/21（当前已通过；演示前若数据过期需重新 seed）
- 准备回答：选点敏感性、8 epoch 选择理由、REDD 划分退化、覆盖率 31.3 %

---

## 二、3070 执行清单（期中收尾）

> 目标：让期中报告里**每一个数字**都能在 3070 上重新生成、且与冻结证据（`b75abb4`）自洽。
> 原则：只补证据、不重造结论；不覆盖 `b75abb4` 的冻结产物；单 seed 结果不得作为结论。
> 预计：核心（§0–§3、§5–§6）约 **5.5 小时**；含平台级（§4）约 **8 小时**。

---

## §0 准备（约 30 min）

| # | 任务 | 命令 / 操作 | 验收 |
|---|---|---|---|
| 0.1 | 取代码 | 用 `NILM_course_ml-evidence_2026-11-27.bundle`（4.25 MB）克隆分支 `integration/ml-evidence-2026-11-27`；或 `git fetch` 后切分支 | `git log -1` 显示 `65d81c1` 或更新 |
| 0.2 | 记录环境 | 新建 `ENVIRONMENT_3070.md`：python / torch / cuda / numpy / pandas / h5py / onnxruntime 版本 | 文件入库 |
| 0.3 | 盘点资产 | 确认存在：`data/processed/`（3.0 GB，含 5 电器 h5 + manifest）、`ml/checkpoints/*.pt`（若有）、10 个 ONNX、`ablation_metrics.json`、`cross_house_house2.json`、`whited_features.npz`、`training_runs*.json` | 清单写入 `ENVIRONMENT_3070.md` |
| 0.4 | 数据同源校验 | 对比 `dataset_manifest.json` 的 `stats`（agg_mean 应 381.1917、fridge y_mean 39.082…） | 与冻结 metadata 逐位一致 |

---

## §1 环境校准（约 30 min，必须）

| # | 任务 | 命令 | 期望值 |
|---|---|---|---|
| 1.1 | baseline 复现 | `cd NILM\ml` → `.venv\Scripts\python.exe -m train.train_one --appliance fridge --model baseline --epochs 8 --seed 42` | fridge test MAE **22.610 W**（±0.1） |
| 1.2 | attention 复现 | `... -m train.train_one --appliance fridge --model attention --epochs 8 --seed 42` | fridge test MAE **22.697 W**（±0.15） |

**判定**：偏差 ≤ 0.5% → 环境可用，继续；> 0.5% → 先查 torch/cuDNN 版本并与本机记录比对，**不要继续后面的步骤**。

---

## §2 报告数字再生（约 2 h，必须）

| # | 任务 | 命令 | 期望值 |
|---|---|---|---|
| 2.1 | 6 配置消融（MSE） | `python -m train.train_seeds --seeds 42 --models baseline dilated attention --loss mse --epochs 8 --select-on f1 --out ..\ml\checkpoints\regen_mse` | 15 runs |
| 2.2 | 6 配置消融（Huber） | 同上，`--loss weighted_huber --out ..\ml\checkpoints\regen_huber` | 15 runs |
| 2.3 | 汇总 | `python -m eval.seed_summary --runs ..\ml\checkpoints\regen_mse\seed_runs.json --out ..\ml\checkpoints\regen_mse_summary.json` | 生成 mean±SD |
| 2.4 | 与冻结值对比 | 用 `ablation_metrics.json` 逐行对比 | 见下表 |
| 2.5 | House 2 跨户 | `python -m eval.cross_house --house 2` | baseline 15.06 / attention 13.97 W |
| 2.6 | WHITED RF | `python -m preprocess.whited`（若特征已在则跳过） | top-1 44.1% / top-3 71.8% / macro-F1 27.0% |

### 期望值对照（冻结证据，供 diff）

| 配置 | 宏 MAE | 宏 Event F1 | 宏 State F1 |
|---|---:|---:|---:|
| attention / MSE | **10.45** | **0.7965** | 0.7616 |
| baseline / MSE | **12.45** | 0.7889 | 0.7903 |
| dilated / MSE | 12.99 | 0.7857 | 0.7327 |
| attention / Huber | 11.42 | 0.7791 | 0.7614 |
| baseline / Huber | 13.60 | 0.7511 | 0.7429 |
| dilated / Huber | 13.93 | 0.7468 | 0.7148 |

> 注：`--select-on f1` 复现旧口径；`--select-on mae` 是 v1.1 新协议，**不要**用它来对账旧表。

---

## §3 修证据链（约 1.5 h，必须）

| # | 任务 | 操作 | 验收 |
|---|---|---|---|
| 3.1 | 重导出 ONNX（10 个：5 baseline + 5 attention） | `python -m export.export_onnx --all` | 每个 `.onnx` 有同名 `.json`（stats/threshold/params） |
| 3.2 | **ONNX 与 ablation 对账**（关键） | 见下方脚本：用导出的 ONNX 在 test 上算 MAE，与 `ablation_metrics.json` 对应行比较 | 每个电器差值 < 0.2 W；否则记录差异表 |
| 3.3 | 修 manifest 的 `positive_ratios` | 见下方脚本（在原始 W 上比阈值） | kettle ≈0.006、microwave ≈0.004、dishwasher ≈0.023 |
| 3.4 | 打 tag | `git tag midterm-2026-11-30-evidence && git push --tags` | 远端可见 |

**3.2 对账脚本（保存为 `scripts/check_onnx_vs_ablation.py`）**

```python
import json, numpy as np, h5py, onnxruntime as ort
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
CK, PROC = ROOT/"ml"/"checkpoints", ROOT/"data"/"processed"
man = json.loads((PROC/"dataset_manifest.json").read_text(encoding="utf-8"))
abl = {(r["appliance"], r["model"], r["loss"]): r for r in json.loads((CK/"ablation_metrics.json").read_text(encoding="utf-8"))}
for a in ["fridge","kettle","microwave","dishwasher","washing_machine"]:
    for m in ["attention","baseline"]:
        p = CK/f"{a}_{m}.onnx"
        if not p.exists(): continue
        st = man["stats"][a]
        with h5py.File(ROOT/man["files"][a]["test"],"r") as h:
            x = h["x"][:].astype(np.float32); y = h["y"][:].astype(np.float32)
        s = ort.InferenceSession(str(p), providers=["CPUExecutionProvider"])
        pred = np.concatenate([s.run(None,{"aggregate":x[i:i+512]})[0].reshape(-1) for i in range(0,len(x),512)])
        mae = float(np.mean(np.abs(y*st["y_std"]+st["y_mean"] - (pred*st["y_std"]+st["y_mean"]))))
        ref = abl.get((a,m,"mse"),{}).get("mae")
        print(f"{a:16}{m:10} onnx={mae:7.2f}  ablation={ref}  diff={mae-ref:+.2f}")
```

**3.3 修复脚本（保存为 `scripts/fix_positive_ratios.py`）**

```python
import json, numpy as np, h5py
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT/"data"/"processed"
man = json.loads((PROC/"dataset_manifest.json").read_text(encoding="utf-8"))
TH = {"fridge":50,"kettle":500,"microwave":200,"dishwasher":100,"washing_machine":100}
for a in man["appliances"]:
    st = man["stats"][a]
    for split in man["files"][a]:
        with h5py.File(ROOT/man["files"][a][split],"r") as h:
            y = h["y"][:]
        w = y.astype(np.float64)*st["y_std"]+st["y_mean"]
        man["positive_ratios"][a][split] = float(np.mean(w >= TH[a]))
(PROC/"dataset_manifest.json").write_text(json.dumps(man, indent=2), encoding="utf-8")
print("positive_ratios fixed")
```

---

## §4 平台级证据（约 2 h，加分项；时间允许再做）

| # | 任务 | 产出 | 验收 |
|---|---|---|---|
| 4.1 | 覆盖率/残差 | `scripts/coverage_residual.py` → 每表一个数字 | UK-DALE H1：五类 = 101.8 W / 325.0 W = **31.3%**，残差 68.7% |
| 4.2 | REDD 六建筑电器使用率 | `redd_building_usage.csv`（b1–b6 × 4 电器） | 证明 b6 洗碗机 0.00%、洗衣机 0.02% |
| 4.3 | 多表演示 | seed 3 层 × 3 表 | 楼栋总功率 = Σ表 |

---

## §5 回传（约 30 min）

必须回传的文件：

| 文件 | 内容 |
|---|---|
| `ablation_metrics_regen.json` | §2 的 15+15 行结果 |
| `regen_mse_summary.json` / `regen_huber_summary.json` | mean±SD |
| `cross_house_regen.json` | House 2 结果 |
| `onnx_vs_ablation.json` | §3.2 对账结果 |
| `dataset_manifest.json` | 修正后的 manifest |
| `ENVIRONMENT_3070.md` | 环境版本 |
| `report_numbers_3070.json` | 报告每个数字 → 值 / 脚本 / commit |
| `redd_building_usage.csv` | §4.2（若做） |

打包：`git bundle` + 上述 JSON（**不含 h5**）。

---

## §6 对账与改报告（约 1 h）

| # | 任务 | 说明 |
|---|---|---|
| 6.1 | 用 `report_numbers_3070.json` 核对 Table 5.1 / 5.2 / 5.3 / 附录 | 只改**不一致**的数字 |
| 6.2 | 记录差异表 | 旧值 / 新值 / 原因（环境 vs 抽签 vs 口径） |
| 6.3 | 更新 §2 Change 4（楼栋级口径）与 §6.1 W5–W8 | 平台级任务排期 |

---

## §7 已知待解的不一致（3070 上要确认）

| # | 现象 | 本机证据 | 3070 上要做什么 |
|---|---|---|---|
| 1 | 封装 ONNX 宏平均 **11.52 W** ≠ ablation **10.45 W** | 本机重评 5 个 attention ONNX | 重导出后按 §3.2 对账 |
| 2 | baseline 宏平均 12.45 vs 本机 11.23 | 本机 3 seeds 10.58–11.38 | 确认 3070 的 baseline 是否差抽 |
| 3 | manifest `positive_ratios` 错误 | kettle 0.991 vs 真实 0.006 | 按 §3.3 修复 |
| 4 | `6acdea7` 在仓库不存在 | 本机 git 查无此 commit | 打新 tag 替代 |
| 5 | 3-epoch 与 8-epoch 历史混用 | README 曾写"官方 3-epoch" | 已更正为 8-epoch，确认无残留 |

---

## §8 不要做的事

- ❌ 不要用 `--select-on mae` 的结果去对账旧表（口径不同）
- ❌ 不要覆盖 `b75abb4` 的 `ablation_metrics.json` 与冻结 ONNX
- ❌ 不要用单 seed 数字写结论
- ❌ 不要把 v2 / REDD-LOBO / WHITED-v2 的数字与包内数字并列
- ❌ 不要在未复现 §1 的情况下继续后续步骤

---

## §9 2026-11-29 更新（本机已完成的加固）

在 3070 执行前，先拉最新分支并完成下面 4 步（约 10 分钟）：

| # | 动作 | 命令/验收 |
|---|---|---|
| 9.1 | 安装固定版本 | `pip install -r ml/requirements.lock.txt`、`pip install -r backend/requirements.lock.txt` |
| 9.2 | 记录 3070 环境 | `ml\.venv\Scripts\python.exe ..\scripts\record_env.py --label 3070` → 提交 `docs/evidence/environment_3070.json` |
| 9.3 | 校验冻结证据 | `ml\.venv\Scripts\python.exe ..\scripts\manage_frozen.py --verify` → `all 8 frozen files intact` |
| 9.4 | 跑新增测试 | `pytest tests/test_calibration_guard.py tests/test_frozen_manifest.py`（ML env）、`pytest tests/test_inference_fail_closed.py`（backend env） |

### 对原清单的变化

| 原项 | 变化 |
|---|---|
| §3.1 ONNX 重导出 | **权重保留，只需重导出**：`python -m export.export_onnx --all` → 然后 `check_onnx_vs_ablation.py` 对账（期望每个电器差 <0.2 W） |
| §3.3 修 positive_ratios | 仍需要（`fix_positive_ratios.py --write`），注意这会让 `dataset_manifest.json` 改变 → 与冻结清单冲突时，先在 3070 重新生成冻结清单并说明原因 |
| §6.1(C5) 容差确认 | **已由本机用 `b75abb4` 代码解决**：评估容差 ±10 采样点、阈值校准 ±50 采样点、τi 50/500/200/100/100 W（已写入报告 Appendix C），**跳过此项** |
| 报告占位 | 从 6 减到 **4**：Change 4 Approval、Table 5.1 3-seed 脚注、§5.3 选点数字、Appendix A tag |
| 新增 | 阈值/评估门已在代码中（A4）；若 3070 重跑 REDD，校准阈值不会再塌到 4 W |
