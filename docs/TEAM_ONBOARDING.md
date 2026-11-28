# 组员接入与技术准备（TEAM ONBOARDING）

> 目的：让任何一位组员在**自己机器**上，用 1 小时内完成环境、数据、仓库、协议四件事，
> 然后按任务清单独立开工，产出**可合并、可对账、可溯源**的证据。
> 配合 `docs/PLAN_AND_RISKS.md（§B 改进目标）`（做什么）与 `ALGORITHM_PROTOCOL.md`（怎么做）。

---

## 1. 仓库与分支规则

| 项 | 规定 |
|---|---|
| 代码读取 | 从私人库公开分支克隆：`git clone -b integration/ml-evidence-2026-11-27 https://github.com/WizardU/building_level_NILM_system.git` |
| 工作分支 | `feat/<你的名字缩写>-<主题>`，如 `feat/yang-coverage-classes` |
| 提交位置 | **代码/测试/文档** → 团队仓库（fyp-2026-042）的 feat 分支，走 PR 到 integration；**本机验证类产物** → 私人库（WizardU）分支 |
| 团队仓库纪律 | 不把任何"其他环境"的验证产物（5070 快照、ONNX、权重）放进团队仓库 main；只在 feat 分支放代码与本机结果 |
| PR 必填 | 改了哪些文件 / 跑了什么命令 / 结果 JSON 路径 / 机器标签 / commit |
| 权重与数据 | `.pt`、`.onnx`、`data/` 一律不入 git（已在 .gitignore）；用共享盘或数据清单交接 |

**遇到不确定的分支归属**：先问 Jin（仓库管理员），不要直接推 main。

---

## 2. 环境安装（约 20 分钟）

### 2.1 通用步骤

```bash
# Python 3.11+（推荐 3.12），两个独立 venv
python -m venv ml/.venv
python -m venv backend/.venv

# 1) 先装与你的 CUDA 匹配的 torch（版本按显卡驱动选 cu118/cu121/cu128）
ml/.venv/bin/pip install torch==2.9.0 --index-url https://download.pytorch.org/whl/cu121   # Windows 用 .venv\Scripts\pip
# 2) 再装其余固定版本
ml/.venv/bin/pip install -r ml/requirements.lock.txt
backend/.venv/bin/pip install -r backend/requirements.lock.txt
```

> **CUDA 版本不同怎么办**：`requirements.lock.txt` 里 torch 写死 `2.9.0`；如果驱动不支持，
> 用对应 cu 版本安装 torch 后，把其余包照装即可——**记录你实际用的 torch+cuda 版本**
> （`record_env.py` 会自动记录），报告里引用数字时必须标注。
> **CPU-only 机器**：可以跑评测/后处理/分类（RF/CNN 小模型），不适合 599 窗训练。

### 2.2 Windows 专项

| 项 | 设置 |
|---|---|
| 编码 | 所有脚本需要 UTF-8 控制台：`$env:PYTHONUTF8='1'`（仓库脚本已带 guard，但 matplotlib 等仍建议设） |
| matplotlib 缓存 | `$env:MPLCONFIGDIR="$PWD\.tmp\mpl"` |
| pytest 缓存 | 加 `-p no:cacheprovider`（沙箱/权限受限机器必需） |
| 路径 | 数据放在 `NILM/data/`，不要放中文/空格路径 |

### 2.3 验证安装

```bash
ml/.venv/bin/python scripts/bootstrap_check.py --record-env --label <你的机器名>
```

全绿才算装好；`environment_<机器名>.json` 会写入 `docs/evidence/`，**提交它**——
报告和后续合并都靠它标注"这个数字来自哪台机器"。

---

## 3. 数据获取（约 18 GB，按任务只取需要的）

| 数据 | 路径 | 大小 | 来源 | 谁需要 |
|---|---|---|---|---|
| UK-DALE 原始 | `data/raw/ukdale.h5` | 5.9 GB | CEDA（需注册）或从组内共享盘拷贝 | 要重跑 UK-DALE 的人 |
| UK-DALE 窗口（已处理） | `data/processed/ukdale_house1_*.h5` + `dataset_manifest.json` | 0.9 GB | **直接从便携包/共享盘拷贝，不要重做** | 所有做 UK-DALE 实验的人 |
| UK-DALE v2 全历史 | `data/processed/ukdale_house1_v2_*.h5` | 0.53 GB | 同上 | 做数据规模实验的人 |
| REDD 原始 | `data/raw/redd.h5` | 0.4 GB | Zenodo 13917372（镜像可用，见 ENVIRONMENT.md §5） | 做跨建筑的人 |
| REDD 窗口 | `data/processed/redd_cross_building_*.h5` | 6 MB | 拷贝 | 做跨建筑的人 |
| WHITED 原始波形 | `preprocessing/WHITED/DATEN`（1339 FLAC） | 0.3 GB | 已在便携包里 | 做 WHITED CNN 的人 |
| WHITED v2 波形窗口 | `preprocessing/WHITED/whited_processed_data/whited_dataset_v2.npz` | 15 MB | 已在便携包 | 同上 |
| PLAID 分组数据 | `data/processed/plaid/plaid_2017_grouped.npz` | 26 MB | 已在便携包（**含 8192 点原始 V-I 波形**） | 做 PLAID CNN 的人 |
| PLAID 原始 CSV | `preprocessing/PLAID/data/2017` | ~1 GB | 找用户要（当前工作区没有） | 只有需要重做 PLAID 预处理的人 |

**原则**：能拷贝就不重跑。重跑预处理（尤其 UK-DALE）要 1–2 小时且会引入口径差异，
除非任务就是"改预处理"。

---

## 4. 一键自检与首次冒烟

```bash
# 1) 自检（环境+数据+git）
ml/.venv/bin/python scripts/bootstrap_check.py

# 2) 冻结证据校验（必须通过，否则你的仓库不是同一份证据）
ml/.venv/bin/python scripts/manage_frozen.py --verify

# 3) 跑测试（基线：ML 83 passed / backend 48 passed）
ml/.venv/bin/python -m pytest tests/test_postprocess.py tests/test_metrics.py \
  tests/test_inference_engine.py tests/test_model_manifest.py tests/test_import_v2.py \
  tests/test_calibration_guard.py tests/test_frozen_manifest.py -q
backend/.venv/bin/python -m pytest tests/test_backend_units.py tests/test_api_contract.py \
  tests/test_openapi_sync.py tests/test_inference_fail_closed.py tests/test_frozen_manifest.py -q

# 4) 冒烟训练（1 电器 1 epoch，约 1 分钟，验证 GPU/数据通路）
cd ml && .venv/bin/python -m train.train_one --appliance fridge --model attention --epochs 1 --seed 42
```

期望：自检全绿、冻结 8 个文件 intact、测试全过、冒烟 run 有 test MAE 输出。

---

## 5. 任务分工（按工作流，人选待组内确认）

| 工作流 | 内容 | 机器要求 | 依赖数据 | 产出 | 建议负责人 |
|---|---|---|---|---|---|
| **W-A 扩类与覆盖率**（R1） | 加照明/计算/影音类别，覆盖率 31.5 %→≥60 % | GPU ≥6 GB | UK-DALE 窗口 | 6+ 类模型 + coverage 表 | Yang Yifei |
| **W-B 两段式残差 + sum-to-mains**（R2/R3） | always-on 基线 + 残差模型 + 约束损失 | GPU ≥6 GB | UK-DALE/REDD 窗口 | 残差模块 + 覆盖/MAE 对比 | Yang Yifei |
| **W-C REDD LOBO**（B1） | 按电器选测试建筑重切 + 训练 | GPU ≥6 GB | REDD 原始 h5 | LOBO 窗口 + 跨建筑表 | Jin Xinyi |
| **W-D v2 数据规模**（B5） | 修复塌缩后跑全历史 3 seeds | GPU ≥8 GB | v2 窗口（0.53 GB） | 全历史结果表 | Jin Xinyi |
| **W-E 覆盖率/多表系统**（D1/D2） | `/meters/{id}/coverage` API + 3 层多表演示 | CPU 即可 | 演示数据 | API + 前端页 + 演示 seed | U SENGPAN |
| **W-F 波形 CNN**（B3/B4） | WHITED 40 类 + PLAID 11 类原始波形模型 | GPU ≥6 GB | WHITED FLAC / PLAID npz | CNN 模型 + top-1/top-3 表 | 余升斌 |
| **W-G 事件检测模块**（D5） | CUSUM/滞后独立检测 + 评估 | CPU 即可 | UK-DALE 窗口 | 模块 + Event F1 对比 | 待定 |
| **W-H 3070 期中收尾** | 3-seed 脚注、ONNX 重导出对账、tag | 3070 | 冻结产物 | 报告可提交版 | 用户本人 |

**并行规则**：每人一个工作流、一个分支、一份结果 JSON；**不要两人改同一文件**。
需要跨流改动时先在群里说，由 Jin 合。

---

## 6. 证据与提交规范（硬性）

### 6.1 每个实验结果必须带四元标签

```json
{
  "protocol": "8ep-f1 | 16ep-mae | 3seed-swa",
  "data": "package | v2 | redd-lobo | whited-v2 | plaid-grouped",
  "commit": "<7 位 hash>",
  "machine": "environment_<label>.json 的 label"
}
```

### 6.2 约定

| 规则 | 说明 |
|---|---|
| 结果文件命名 | `seed_runs_<topic>_<date>.json`、`summary_<topic>_<date>.json`；**不得覆盖**已有文件 |
| 冻结文件 | `ml/checkpoints/frozen_manifest.json` 里的 8 个文件只读；重跑写 `*_retrained_<date>.json` |
| 单 seed 结论 | 禁止写进任何结论/报告；只能作为调试记录 |
| 数字来源 | 报告/文档里的数字必须由脚本生成（`seed_summary.py` 等），**禁止手抄** |
| 口径 | 不把 v2 / LOBO / WHITED-v2 的数字与包内数字并列 |
| 环境 | 每台机器提交 `docs/evidence/environment_<label>.json`（`bootstrap_check.py --record-env` 生成） |
| 提交信息 | 首行 `feat(<topic>): ...`，正文写命令、结果路径、机器标签 |

### 6.3 完成定义（DoD）

一个任务算完成，必须同时满足：

1. 代码在 feat 分支、测试通过（新增功能有测试）；
2. 结果 JSON + 汇总表由脚本生成、带四元标签；
3. 与基线对比表（同协议）至少 3 seeds 或明确标注单 seed 原因；
4. 在 `docs/PLAN_AND_RISKS.md（§B 改进目标）` 对应条目下写一行"状态 + 结果路径 + commit"；
5. 组内 1 人复核（换机器能按命令复现）。

---

## 7. 常见坑（都踩过）

| 坑 | 症状 | 解决 |
|---|---|---|
| Windows 控制台 GBK | `UnicodeEncodeError` 或乱码 | `$env:PYTHONUTF8='1'`；脚本已带 guard |
| pytest 缓存权限 | `PermissionError` 写 `.pytest_cache` | `-p no:cacheprovider` |
| matplotlib 字体缓存 | 首次绘图卡住/报权限 | `$env:MPLCONFIGDIR=".tmp\mpl"` |
| sklearn `n_jobs=-1` | 沙箱下 `PermissionError [WinError 5]` | 设 `n_jobs=1`（现有脚本已默认 1） |
| 数据路径 | 找不到 h5 / manifest | 跑 `bootstrap_check.py` 看缺哪个；路径相对 `NILM/` |
| GPU 显存 <6 GB | batch 128 OOM | 降到 batch 64 或窗口子集；在结果里记录 |
| torch CUDA 版本不匹配 | `torch.cuda.is_available()` False | 按驱动重装对应 cu 版本，并记录到环境 JSON |
| 磁盘 | 18 GB 数据 + 训练产物 | 预留 ≥40 GB；`.pt` 按 epoch 保存会占 100 MB+/个 |
| 网络 | 拉 GitHub/下载数据失败 | 用 bundle 离线克隆；数据走共享盘 |
| 误覆盖证据 | 冻结文件被重跑覆盖 | `manage_frozen.py --verify` 每次提交前跑 |

---

## 8. 沟通与节奏

| 项 | 规定 |
|---|---|
| 日志 | 每周五 LogBook（上周计划/本周完成/证据 commit/阻塞/下周计划） |
| 会议 | 每两周与导师一次；会前把结果表放进 `docs/WORK_LEDGER` |
| 任务板 | `docs/PLAN_AND_RISKS.md（§B 改进目标）` 的状态列 + 组内任务表 |
| 阻塞升级 | 卡住 >半天就在群里说，别自己硬扛 |
| 合并窗口 | 每周一次集中合并到 integration，合并前跑全量测试 |

---

## 9. 禁止事项

- ❌ 把 ONNX/权重/数据提交进 git
- ❌ 覆盖 `frozen_manifest.json` 里的文件
- ❌ 用单 seed 或未标注口径的数字写结论
- ❌ 在团队仓库 main 上直接提交
- ❌ 手抄数字进报告（必须脚本生成）
- ❌ 把 heuristic 后端产出的"分项"当作分解结果
