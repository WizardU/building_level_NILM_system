# AGENTS.md — 工作规则与入口（给 AI 工具/协作者）

> 这是本仓库的**操作手册**。开始任何任务前按顺序读取：
> 1. `PROJECT_CONTEXT.md`（全局事实源：目标、状态、数字、时间线）
> 2. 本文件（规则、命令、禁止事项）
> 3. `PROJECT_PROMPT.md`（需求/计划/目标效果/改进/风险总简报）
> 4. `docs/PIPELINE_END_TO_END.md`（系统流程与效果）
> 若文档冲突，以 `PROJECT_CONTEXT.md` 为准。

---

## 1. 不可违反的约束（HARD RULES）

1. **证据边界**：期中报告数字只能来自 **RTX 3070 / commit `b75abb4`**；本机（5070）结果只能标注为 verification。
2. **冻结文件只读**：`NILM/ml/checkpoints/frozen_manifest.json` 列出的 8 个 JSON 不得覆盖；重跑写 `*_retrained_<date>.json`。
3. **单 seed 不作结论**：任何结论至少 3 seeds，或明确标注 "single seed, not evidence"。
4. **数字必须脚本生成**：禁止手抄/估算进报告；每个数字要能追到脚本+产物+commit。
5. **禁止 heuristic 分项**：推理服务已 fail-closed（无模型返回 503）；不得用 `_heuristic` 的编造序列做演示或截图。
6. **口径不混**：v2 / REDD-LOBO / WHITED-v2 / PLAID 的结果不得与包内 UK-DALE 数字并列。
7. **团队仓库不放本机验证产物**；全部证据进私人库分支 `integration/ml-evidence-2026-11-27`。

---

## 2. 仓库结构与阅读顺序

```
PROJECT_CONTEXT.md      ← 唯一事实源（先读）
AGENTS.md               ← 本文件（规则）
README.md               ← 工作区地图（数据在哪、文档在哪）
NILM/                   ← 工作包：代码 + 数据 + 环境 + 证据
NILM_course/            ← git 仓库镜像（提交在这里）
docs/                   ← 当前交付文档（报告、deck、清单、计划、台账）
archive/                ← 已归档，不要读（旧草稿/旧 bundle/临时脚本）
preprocessing/          ← 组员的 v2 预处理脚本与原始数据
```

**不要读取/索引**：`archive/`、`NILM/data/raw/`（大二进制）、`NILM/.venv/`、`**/node_modules/`、`*.pt`、`*.onnx`。
需要摘要时读 `docs/project_state.json`（机器可读状态）。

---

## 3. 常用命令

```powershell
# 环境自检（数据/包/git/GPU）
NILM\ml\.venv\Scripts\python.exe NILM\scripts\bootstrap_check.py

# 冻结证据校验（改任何东西后都跑）
NILM\ml\.venv\Scripts\python.exe NILM\scripts\manage_frozen.py --verify

# 便携包完整性
python setup\portable_check.py

# 测试（两个环境）
cd NILM
ml\.venv\Scripts\python.exe -m pytest tests -q -p no:cacheprovider `
    --ignore=tests/test_backend_units.py --ignore=tests/test_api_contract.py `
    --ignore=tests/test_openapi_sync.py --ignore=tests/test_inference_fail_closed.py
backend\.venv\Scripts\python.exe -m pytest tests/test_backend_units.py tests/test_api_contract.py `
    tests/test_openapi_sync.py tests/test_inference_fail_closed.py -q -p no:cacheprovider

# 起服务 + 冒烟（冷启动第一次会缺缓存，跑第二次才是 21/21）
cd NILM\backend
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
..\.venv\Scripts\python.exe ..\scripts\smoke_api.py --base http://127.0.0.1:8000

# 单电器训练（8 epoch，协议口径）
cd NILM\ml
.venv\Scripts\python.exe -m train.train_one --appliance fridge --model attention --epochs 8 --seed 42

# 多 seed（正式实验，确定性选点）
.venv\Scripts\python.exe -m train.train_seeds --seeds 7 17 42 --models baseline attention `
    --epochs 8 --select-on mae --out ..\ml\checkpoints\<batch>
.venv\Scripts\python.exe -m eval.seed_summary --runs ..\ml\checkpoints\<batch>\seed_runs.json
```

环境版本：见 `NILM/requirements.lock.txt`、`backend/requirements.lock.txt`、`NILM/docs/evidence/environment_5070.json`。

---

## 4. 结果记录规范

- 结果文件：`<topic>_<date>.json`；预测 `npz` 与指标在同一 run 目录；
- 每个结果带四元标签：`protocol`（8ep-f1 / 16ep-mae / 3seed-swa）、`data`（package / v2 / redd-lobo / whited-v2 / plaid-grouped）、`commit`、`machine`；
- 新机器先跑 `scripts/record_env.py --label <机器名>` 并把 JSON 提交；
- 提交信息首行：`feat|fix|docs|chore(<scope>): ...`，正文写命令、结果路径、机器。

---

## 5. 当前状态与待办（摘要；详见 PROJECT_CONTEXT.md §8）

| 项 | 状态 |
|---|---|
| 期中报告 | `docs/FYP-042Progress Report(3).docx` 剩 **4 个** `[3070-RESULT]` 占位 |
| 固定证据 | 8 个 JSON 已冻结并校验 |
| 测试 | 133 个（94 ML + 48 后端，去重）通过 |
| 下一步 | 3070 填占位 → Word 更新目录 → 11/30 提交 → W5–W8（`docs/PLAN_AND_RISKS.md`） |

---

## 6. 改代码前必读的协议

- 评测与选点：`NILM/ALGORITHM_PROTOCOL.md`（v1.1 双轨：8 epoch 可比 / 16 epoch 收敛；val MAE + F1 floor 选点）；
- 可比性：`NILM/COMPARABILITY.md`（什么能比、什么不能比）；
- 复现与审计：`NILM/REPRODUCIBILITY_FINDING.md`（含 §0 口径纠正）。

---

## 7. 常见任务入口

| 任务 | 从这里开始 |
|---|---|
| 填报告占位 | `docs/CHECKLISTS.md` §二 |
| 提交报告 | `docs/CHECKLISTS.md` §一 |
| 加新电器类别 / 提高覆盖率 | `docs/PLAN_AND_RISKS.md` §B（R1–R5） |
| REDD 跨建筑 | `docs/PLAN_AND_RISKS.md` §B（W-C）+ `NILM/data/processed/redd_dataset_manifest.json` |
| WHITED/PLAID 波形 CNN | `docs/PLAN_AND_RISKS.md` §B；数据在 `preprocessing/WHITED/DATEN`、`data/processed/plaid/` |
| 组员换机器 | `docs/TEAM_ONBOARDING.md` |
| 系统部署/演示 | `docs/PIPELINE_END_TO_END.md` §4–§5 |
