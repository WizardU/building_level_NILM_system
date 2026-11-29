> **AI 工具/新人入口**：先读 [`PROJECT_CONTEXT.md`](PROJECT_CONTEXT.md)（唯一事实源）→ [`AGENTS.md`](AGENTS.md)（规则与命令）→ [`PROJECT_PROMPT.md`](PROJECT_PROMPT.md)（总简报）→ [`docs/PIPELINE_END_TO_END.md`](docs/PIPELINE_END_TO_END.md)（系统与效果）。
> 机器可读状态：`docs/project_state.json`。
# NILM 工作区地图（2026-11-29 整理后）

> 目的：一眼看出**该打开什么、什么已冻结、什么在归档里、数据在哪**。整理后工作区从 **51.6 GB → 31.2 GB**。
> 清理记录：`docs/CLEANUP_2026-11-29.md`。

## 1. 顶层结构

| 路径 | 大小 | 作用 |
|---|---|---|
| `NILM/` | 24.9 GB | **工作包**：代码（ml/backend/web/mobile）、数据（data/）、虚拟环境、证据 JSON、可服务 ONNX |
| `preprocessing/` | 7.0 GB | 组员的 v2 预处理脚本与原始/中间产物（UKDALE/REDD/PLAID/WHITED） |
| `NILM_course/` | 24 MB | **Git 仓库镜像**（团队仓库分支 + 私人库分支的本地副本） |
| `docs/` | 16 MB | **交付文档**（报告、答辩、清单、协议、台账）——见 §2 |
| `archive/` | 16 MB | **归档**：旧报告草稿、旧 bundle、临时脚本、DB 备份——不再维护但保留 |
| `HANDOFF_3070_2026-11-29.zip` | 7 MB | 3070 交接包（bundle + 报告 + deck + 清单） |
| `NILM_course_ml-evidence_2026-11-27.bundle` | 5 MB | 最新 git bundle（离线克隆用） |
| `setup/` | — | 便携包自检脚本（`portable_check.py` / `portable_setup.ps1`） |
| `MANIFEST.sha256` / `VERSION.txt` | — | 便携包完整性清单与版本标记（**勿改**） |

## 2. 现在要看的文档（其他都是归档）

| 想做什么 | 打开 |
|---|---|
| **交期中报告** | `docs/FYP-042Progress Report(3).docx` + `docs/CHECKLISTS.md（§一 提交清单）` |
| **答辩** | `docs/FYP-042_Midterm_Defence.pptx`（8 页）+ `docs/NILM_Selection_Sensitivity_Defence.pptx`（细节） |
| **3070 上跑什么** | `docs/CHECKLISTS.md（§二 3070 清单）` §0–§3 |
| **组员接入** | `docs/TEAM_ONBOARDING.md` |
| **做 W5–W8 改进** | `docs/PLAN_AND_RISKS.md（§B 改进目标）` + `NILM/ALGORITHM_PROTOCOL.md` |
| **系统怎么跑/怎么评**（含四库验证） | `docs/PIPELINE_END_TO_END.md` |
| **已知问题与工作定位** | `docs/PLAN_AND_RISKS.md（§A 已知问题）` |
| **工作台账** | `docs/WORK_LEDGER_2026-11-27.md` |
| **团队简报** | `docs/TEAM_BRIEF_2026-11-27.docx` |
| 原始需求 | `docs/FYP Guideline_20220829.pdf`、`docs/FYP042Proposal.docx`、`docs/MIDTERM_PLAN_2026-11-19.xlsx` |

## 3. 数据在哪（18 GB，别乱动）

| 数据 | 路径 | 大小 |
|---|---|---|
| UK-DALE 原始 HDF5 | `NILM/data/raw/ukdale.h5` | 5.9 GB |
| UK-DALE 窗口（主实验） | `NILM/data/processed/ukdale_house1_*.h5` + `dataset_manifest.json` | ~0.9 GB |
| UK-DALE v2 全历史 | `NILM/data/processed/ukdale_house1_v2_*.h5` | 0.53 GB |
| REDD 原始 + 跨建筑窗口 | `NILM/data/raw/redd.h5` + `redd_cross_building_*.h5` | 0.4 GB |
| PLAID 分组数据（含 8192 点波形） | `NILM/data/processed/plaid/plaid_2017_grouped.npz` | 26 MB |
| WHITED 原始 FLAC（1339） | `preprocessing/WHITED/DATEN` | 0.3 GB |
| WHITED v2 波形 | `preprocessing/WHITED/whited_processed_data/whited_dataset_v2.npz` | 15 MB |

## 4. 冻结与可删（重要）

**冻结、不可动**：

| 对象 | 校验方式 |
|---|---|
| `NILM/ml/checkpoints/frozen_manifest.json` 列的 8 个 JSON | `python NILM/scripts/manage_frozen.py --verify` |
| 5 个 shipped ONNX：`NILM/ml/checkpoints/*_attention.onnx` | 在 `MANIFEST.sha256` 中 |
| `MANIFEST.sha256`、`VERSION.txt`、`data/processed/dataset_manifest.json` | `setup/portable_check.py` |

**已删除、可再生成**（2026-11-29，释放 19.7 GB）：

- `NILM/ml/**/*.pt`（268 个训练权重）：报告只用 JSON 指标；重训命令见 `ALGORITHM_PROTOCOL.md`；
- `NILM/.tmp/{repro,grid_smoke,pnpm-store,npm-cache,wizardu_push,repo_audit,snapshot_5070.zip}`；
- `.pytest-tmp`、pytest 缓存、陈旧 `nilm.db.stale-*`。

**保留的服务模型**：`NILM/ml/checkpoints/serving/*.onnx`（5 个，`model_manifest.json` 引用）+ 根目录 5 个 shipped ONNX。

## 5. 启动路径

```powershell
# 后端（含演示数据自动 seed）
cd NILM\backend
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
# 前端（另开终端）
cd NILM\web; npm run dev
# 自检
ml\.venv\Scripts\python.exe ..\scripts\manage_frozen.py --verify
```

## 6. 归档策略

- `archive/` 只增不改：旧报告草稿（(1)/(2)）、旧 bundle、临时脚本、DB 备份；
- 归档内容仍可从 git bundle（含完整历史）恢复；
- 每个月的整理记录写在 `docs/CLEANUP_<date>.md`。
