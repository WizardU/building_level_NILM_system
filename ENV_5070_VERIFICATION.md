# 5070 verification snapshot（本分支说明）

**Branch:** `5070-verification-2026-11-29`
**Produced on:** 工作站 RTX 5070（本机），2026-11-25 → 2026-11-29
**Source commit (private working repo):** `2673b09` @ `integration/ml-evidence-2026-11-27`

> 这个分支是**在 5070 环境上产生/验证**的完整工作快照，与 3070 环境的期中报告口径**分开**。
> 它不替代期中报告的数字；两者的关系见下。

## 1. 证据边界（重要）

| 机器 | 角色 | 可以用于 |
|---|---|---|
| **RTX 3070**（期中，commit `b75abb4`） | 期中报告全部数字的唯一来源 | 报告正文；保持不变 |
| **RTX 5070**（本分支） | 独立验证 + 平台级改造 + 后续计划 | 验证说明、附录、W5 起的新证据；**不替换**报告数字 |

## 2. 本机环境

| 项 | 版本 |
|---|---|
| OS | Windows（PowerShell 7） |
| Python | 3.12.14（`backend/.venv` 与 `ml/.venv` 分离） |
| PyTorch | 2.9.0+cu128（CUDA 12.8） |
| GPU | NVIDIA RTX 5070（本机 12 GB 级） |
| ONNX Runtime | CPUExecutionProvider（服务侧） |
| Node | 22.14.0（web / mobile 构建） |

## 3. 本分支包含什么

| 类别 | 内容 |
|---|---|
| 代码 | `ml/`（训练 / 评测 / 导出 / 推理 / 预处理）、`backend/`、`web/`、`mobile/`、`scripts/`、`preprocessing/`（v2 脚本） |
| 测试与 CI | `tests/`（8 模块，后端 88 / ML 79 通过）、`pytest.ini`、`.github/workflows/ci.yml`（3 job） |
| 证据 | 5-seed 与 sweep 的 `seed_runs.json` / `seed_summary*.json`、`model_manifest.json`、`onnx_vs_ablation.json`、`v2_vs_package.md`、`postprocess_serving/*`、`plaid_metrics.json` |
| 文档 | `ALGORITHM_PROTOCOL.md`（v1.1 双轨）、`COMPARABILITY.md`（含 §8 产物审计）、`REPRODUCIBILITY_FINDING.md`（§1–§11）、`CORRECTION_16P1.md`、`V2_PIPELINE.md`、`TESTING.md`、`ENVIRONMENT.md`、`HANDOFF/2026-11-27_WRAPUP.md` |
| 交付物 | `docs/TEAM_BRIEF_2026-11-27.docx`（团队简报）、`docs/NILM_Selection_Sensitivity_Defence.pptx`（答辩三页）、`docs/WORK_LEDGER_2026-11-27.md`、`docs/BUILDING_LEVEL_NILM_PLAYBOOK.md`、`docs/CHECKLIST_3070_MIDTERM.md`、`draft/FYP-042Progress Report(2).docx` |

## 4. 本分支**不**包含

- `data/raw`、`data/processed`（约 3 GB）、`ml/checkpoints/*.pt`、`*.onnx`、数据集原始文件；
  这些在便携包 `NILM_Portable_2026-11-25` 内，或按 `V2_PIPELINE.md` / `ENVIRONMENT.md` 重新生成。
- 3070 的冻结 ONNX 与 `ablation_metrics.json` 的原始副本（属 3070 证据链）。

## 5. 本机得到的核心结论（供复核）

| 结论 | 数值 | 来源 |
|---|---|---|
| 同协议复现 3070 attention 宏 MAE | 10.47 W vs 10.45 W（+0.2 %） | `ml/checkpoints/seeds_f1/` |
| 5-seed + SWA 的 attention 宏 MAE | 9.83 W（baseline 10.08） | `seed_summary_swa5.json` |
| 逐电器路由后 | 9.56 W（−5.2 % 总量 / +6.6 % 逐电器均值） | 同上 |
| 封装 ONNX 重评宏 MAE | **11.52 W ≠ 10.45 W**（说明导出的权重是另一次训练） | `onnx_vs_ablation.json` |
| 固定 8 epoch 低估 baseline | 12 epoch 时 baseline −6.4 %、attention −1.7 % | `ALGORITHM_PROTOCOL.md` §3.1 |
| UK-DALE H1 五类建模覆盖 | 31.3 %（残差 68.7 %） | 本机计算 |
| REDD 测试建筑 6 退化 | 洗碗机 0.00 % ON、洗衣机 0.02 % ON | 本机统计 |

## 6. 如何复现

```powershell
# 1) 取数据（便携包或重新下载）
#    data/processed/ukdale_house1_*.h5 + dataset_manifest.json

# 2) 环境
python -m venv ml\.venv
ml\.venv\Scripts\python.exe -m pip install -r ml\requirements.txt

# 3) 复现 3070 口径（8 epoch、f1 选点、seed 42）
cd ml
.venv\Scripts\python.exe -m train.train_one --appliance fridge --model baseline --epochs 8 --seed 42
#   期望 22.610 W ±0.1

# 4) 5-seed 验证（确定性选点 + SWA）
.venv\Scripts\python.exe -m train.train_seeds --seeds 7 17 42 123 2024 `
    --models baseline attention --epochs 8 --select-on mae --swa-k 3 --out ..\ml\checkpoints\seeds_swa5
.venv\Scripts\python.exe -m eval.seed_summary --runs ..\ml\checkpoints\seeds_swa5\seed_runs.json

# 5) 产物对账
.venv\Scripts\python.exe ..\scripts\check_onnx_vs_ablation.py
.venv\Scripts\python.exe ..\scripts\fix_positive_ratios.py
```

## 7. 已知问题（未在 3070 上复核）

1. 封装 ONNX 与 `ablation_metrics.json` 不同源（11.52 vs 10.45）；
2. `dataset_manifest.json` 的 `positive_ratios` 对 sparse 电器算错（kettle 0.991 vs 0.006）；
3. `VERSION.txt` 里的 `6acdea7` 在团队仓库不存在；
4. v2 全历史训练不稳定（3/15 塌缩），结论暂不可引用；
5. REDD 现有跨建筑划分只真正考核 fridge。

以上均记录在 `COMPARABILITY.md` §8、`REPRODUCIBILITY_FINDING.md` §11、`docs/WORK_LEDGER_2026-11-27.md` §9。
