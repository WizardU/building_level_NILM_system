# NILM 项目后续工作计划（中期之后）

> 编制日期：2026-11-25；
> 依据：`FYP042Proposal.docx`（O1–O7）、`FYP-042Progress Report (USP-8epoch).docx`（W5–W8 承诺）、
> `NILM_Review_Response_11.25_v7_final.pptx`（评审意见）、`MODEL_EVIDENCE.md`、`HANDOFF/` 系列文档，
> 以及 2026-11-25 对 `NILM/` 与 `NILM_course/` 代码、数据、产物的逐项核对。

## 0. 一页摘要

**已完成（可演示、可复现）**：UK-DALE House 1（2014-01-01 → 2014-07-01，2,606,400 个 6 s 样本，5 电器）上的
baseline / dilated / attention 三个 Seq2Point 模型，统一 MSE、8 epoch、seed 42；10 个 ONNX 模型经数值一致性校验；
FastAPI 后端 38 条路径、21/21 冒烟检查、40–75 ms 推理；Vue 3 Web 与 Uni-app H5 双端跑真实数据；WHITED RF 基线
（严格设备留出）top-1 44.1%；PLAID 2017 数据已下载并完成组留出预处理（719 条 / 11 类 / 80 个型号组，
train/val/test = 487/96/136，组间零重叠）。

> 本计划不新增目标：所有工作都映射到 proposal 的 O1–O7（逐项对应见 §2.1）；W5–W8 只是执行顺序，不改变验收口径。

**当前最关键的三个事实**：

1. attention 相对 baseline：MAE **10.45 vs 12.45 W（−16.1%，已达 proposal ≥10% 目标）**，Event F1 **0.797 vs 0.789（+0.008）**，
   State F1 反而低（0.762 vs 0.790）；house1→house2 zero-shot 时 baseline 的 Event F1 更高（0.814 vs 0.775）。
   → 目前只能主张"条件性优势"，不能主张"全面更优"。
2. 微波炉（test 正例率 0.39%）是最差项：25× 正样本加权 MSE 把 Event F1 从 0.407 提到 0.494、recall 从 0.43 提到 0.68，
   但 precision 仍约 0.39。→ 症结是召回与运营点，需要事件后处理/两阶段，而不是继续扫阈值。
3. 系统链路真实可用，但"可复现交付"仍缺：无 pytest/CI、无 Alembic 迁移、无 Redis/PostgreSQL 实测、Modbus/MQTT 仅为桩、
   移动端只有 H5、Docker 后端仍挂载 `ml/` 目录、无逐电器模型选型与注册表。

**后续三条主线（按优先级）**：

- **A. 证据可信化（W5，12/1–12/7）**：3 seeds（7/17/42）+ paired block bootstrap CI；事件后处理（hysteresis + dwell + gap fill）
  与 PR 运营点；按电器选型。把"点估计"变成"可辩护的均值±标准差"。
- **B. 泛化扩展（W6–W7，12/8–12/21）**：REDD 跨数据集（`redd.h5` 已于 11/25 下载到本地）；house1→house2 轻量适配；
  WHITED 原始波形 1D-CNN（必须重建设备留出划分，见 §1.2 的泄漏警告）；PLAID 识别分支（O1，数据与 loader 已就绪，
  见 `ml/preprocess/plaid.py`，下一步训练 11 类分类器）。
- **C. 工程加固（W7–W8，12/15–1/4）**：pytest + GitHub Actions、Alembic + Postgres/Redis profile、MQTT 模拟实测、
  Android APK、Docker 自包含、SSE、评审要求的 replay-only "Show truth" 开关。

**红线（明确不做）**：

- 不再新增 UI 功能（评审要求的 "Show truth" 开关除外）；不追 Seq2Seq；PLAID 已按 O1 纳入（不再标为 stretch），
  但只做"识别分支"，不强行塞进 599 点 Seq2Point 训练。
- 不用单 seed 数字声称"更优"；不把 WHITED 随机划分结果当泛化证据（现有 `whited_dataset.npz` 划分有设备泄漏，见 §1.2）。
- 不在 midterm 报告上继续改数字；后续所有新数字进入最终论文与新的证据文件。

## 1. 现状核对

### 1.1 已验证可用（证据）

| 模块 | 现状 | 证据 |
|---|---|---|
| 低频数据 | UK-DALE H1，2,606,400 样本 @6 s；60,797 train / 13,013 val / 13,013 test 窗口每电器（stride 30，中心对齐 index 300） | `data/processed/dataset_manifest.json`、`ml/preprocess/ukdale.py` |
| REDD | `redd.h5` MD5 已核对（`c29567f642a514cec76eba9bc302dfc5`）；`ml/preprocess/redd.py` 从 HDF5 metadata 生成正确 channel map、两个 mains 相加、1 Hz→6 s；窗口 train/val/test = 78,679/21,019/11,218（dishwasher/washing_machine；fridge 55,669；microwave 无 test） | `data/processed/redd_dataset_manifest.json`、`ml/preprocess/redd.py` |
| 模型 | baseline（30.7 M 参数）/ dilated / attention（9.8 M）；MSE，8 epoch，seed 42；阈值只在 val 校准 | `ml/models/seq2point.py`、`ml/train/train_one.py`、`ml/checkpoints/*.json` |
| 指标 | attention 10.45 W / 0.797 Event / 0.762 State；baseline 12.45 / 0.789 / 0.790；dilated 12.99 / 0.786 / 0.733 | `ml/checkpoints/ablation_metrics.json`、`MODEL_EVIDENCE.md` |
| 损失消融 | 2×2（baseline/attention × MSE/weighted Huber）：MSE 更强（attention 0.797 vs 0.779） | `ml/checkpoints/loss_ablation.json` |
| 跨房屋 | house1→house2 zero-shot：attention 0.775 Event / 13.97 MAE；baseline 0.814 / 15.06 | `ml/checkpoints/cross_house_house2.json` |
| 微波炉专项 | 25× 正样本加权 MSE：Event 0.407→0.494，recall 0.43→0.68，precision ~0.39，MAE 5.91→6.97（离线） | `ml/checkpoints/microwave_wmse25.json` |
| 高频识别 | WHITED 994 条暂态 / 100 设备 / 40 类；严格设备留出（18/40 类可评测）；RF(400) top-1 44.1%、macro-F1 27.0%、top-3 71.8% | `ml/checkpoints/whited_metrics.json` |
| PLAID 识别 | 已解压 1793 条 CSV（2.62 GB）；2017 子集 719 条 / 11 类 / 80 个 (type, brand, model) 组；`ml/preprocess/plaid.py` 以 smoothed \|dI/dt\| 为中心取 8192 点（0.27 s @30 kHz），按型号组留出：train/val/test = 487/96/136，11 类均可评测，组间零重叠 | `data/raw/plaid/`、`ml/preprocess/plaid.py`、`data/processed/plaid/manifest_plaid.json` |
| ONNX | 10 个模型（5 attention + 5 baseline），导出时做 PyTorch/ONNX 数值一致性校验；ONNX 合计约 0.81 GB（attention ≈39 MB ×5、baseline ≈123 MB ×5；checkpoints 目录约 1.58 GB 含 .pt 权重） | `ml/checkpoints/*.onnx`、`ml/export/export_onnx.py` |
| 后端 | FastAPI 9 路由 / 38 路径；JWT；SQLite；ONNX Runtime；分解缓存键 `meter\|start\|end\|model_version`；21/21 冒烟检查；40–75 ms | `backend/`、`openapi/NILM.json`、`scripts/smoke_api.py` |
| 客户端 | Vue 3（Dashboard / Evaluation / Analytics / Team + Docker/Nginx）；Uni-app H5（Monitor / Devices / Analytics / Profile，全英文） | `web/`、`mobile/`、`report_build/shots/` |
| 适配器 | Replay 真实（14,400 条 UK-DALE 预载）；Modbus/MQTT 仅桩代码 | `adapters/replay/`、`adapters/modbus_mqtt/sources.py` |
| 文档 | 8-epoch 证据修正、评审响应 deck、交接包（HANDOFF） | `HANDOFF/`、`NILM_Review_Response_11.25_v7_final.pptx` |

### 1.2 代码级缺口（已逐项核对，非推测）

| # | 缺口 | 核对证据 | 影响 |
|---|---|---|---|
| G1 | 只有单 seed：`train_all.py` 仅接受一个 `--seed`，无多 seed 聚合与跨 seed 配对 CI | `ml/train/train_all.py:45`；`ml/eval/bootstrap_ci.py` 只对单次运行做块自助 | 无法回答"优势是否稳定"，评审明确要求 3-seed + paired CI |
| G2 | 无事件后处理：全仓库搜索不到 hysteresis / dwell / gap-fill | `grep`（`NILM/ml`）无匹配 | 微波炉召回受限；Event/State 运营点只能靠单阈值 |
| G3 | 无逐电器选型：后端固定优先 attention | `ml/inference/engine.py`、`backend/app/services/inference.py` | baseline 在 fridge/microwave 更好，却仍被 attention 覆盖 |
| G4 | REDD loader 已实现，但固定 holdout（b1–4/5/6）对部分电器不可用：b6 dishwasher 正例 0%、washing 0.015%，b5 dishwasher 0.085%、washing 0%；b6 无 microwave 通道。课程脚本还硬编码 meter5、只读 meter1、依赖 PyTables、`stride=1`、无切分 | `data/processed/redd_dataset_manifest.json`、课程 `preprocessing/REDD/preprocess_redd.py` | 不能直接用 b6 报 dishwasher/washing；下一步按电器做 event-aware LOO/自适应折 |
| G5 | PLAID 课程脚本不能直接用于论文数字：`preprocessing/PLAID/preprocess_plaid.py` 只读 `meta_2017.json`（用 719 / 1793 条，2014 的 1074 条被忽略）；只裁前 3000 点，而实测开关事件位置中位数在记录的 17%（p90 ≈ 37%），仅 2.9–6.3% 的记录事件落在前 3000 点内；随机按记录分层切分，80 个型号组会跨 train/test 泄漏 | 课程仓库 `preprocessing/PLAID/preprocess_plaid.py`；`data/processed/plaid/manifest_plaid.json` 的 `event_statistics` | 需要按事件中心取窗 + 按型号组留出 + 合并 2014/2017 元数据；本仓库已用 `ml/preprocess/plaid.py` 重做 |
| G6 | WHITED 原始波形数据不可直接用：`report_build/his_whited/whited_dataset.npz`（363.8 MB）为随机划分、100 个"品牌_型号"标签，150/150 测试样本的设备在训练集出现过 | `report_build/his_preprocess_audit.md` | 直接训练会得到"设备记忆"假提升；必须按设备重建 holdout + 40 类 |
| G7 | 无单测/CI：除 `scripts/smoke_api.py` 外无 pytest 用例；无 `.github/workflows` | 全仓库搜索（排除 `.venv`） | 回归靠人肉；评审/答辩风险 |
| G8 | 无迁移、无 Redis/PostgreSQL：后端纯 SQLite；schema 变更靠删库 | `backend/app/db.py`、`ENGINEERING_MOBILE.md` §4 | 与 proposal O6 的 Redis/PostgreSQL 承诺有差距 |
| G9 | MQTT/Modbus 未实测：`sources.py` 只是需要 `paho-mqtt` 的桩 | `adapters/modbus_mqtt/sources.py` | O7 的"实时接入"未验证 |
| G10 | 原生移动端未构建：只有 H5 | `mobile/`、`ENGINEERING_MOBILE.md` §1.2 | O7 部分未完成 |
| G11 | Docker 非自包含：后端镜像仍挂载 `./ml` | `docker-compose.yml`、`SYSTEM_REVIEW.md` §11 | 一键部署不成立 |
| G12 | 仓库卫生：NILM 工作区有未提交文件（`DATASET_TRAINING_PLAN.md`、`report_build/*`、`DEMO_RUNBOOK.md`）；课程仓库 `main` 上 `b4f101c` 是 revert 了 backend-mobile 合并 | `git status`、`NILM_course` 日志 | **2026-11-25 已处理**：NILM 冻结 tag；课程仓库集成分支 + bundle；远端推送待凭据 |

### 1.3 对 proposal O1–O7 的状态与后续动作

| 目标 | 当前状态 | 后续关键动作 |
|---|---|---|
| O1 四数据集预处理 | UK-DALE/WHITED/PLAID 已接入；REDD loader 已实现并生成窗口，但固定 b6 test 对 dishwasher/washing 无正例，需自适应折 | REDD 按电器选 event-aware LOO/自适应折；PLAID 训练 11 类识别器；PLAID-2014 作为可选 secondary 语料 |
| O2 baseline 复现 | 完成（0.789 Event / 12.45 W） | 3-seed 复核 |
| O3 dilated + attention | 完成（attention 0.797 / 10.45 W；dilated 0.786） | 3-seed + CI + 后处理，判断优势是否稳健 |
| O4 Huber 消融 | 完成（负结果：MSE 更强） | 保持负结果表述，不再追 Huber |
| O5 指标与 ≥10% MAE | MAE 达标（−16.1%），但单 seed、State F1 劣势、微波炉弱 | 3-seed mean±SD + CI；微波炉后处理；逐电器选型 |
| O6 ONNX + FastAPI + 存储 | ONNX/FastAPI/JWT 完成；SQLite；Redis/PostgreSQL 未实现 | Alembic + full profile（Postgres/Redis）实测一次 |
| O7 客户端 + 协议 + Docker | Web/H5 完成；Modbus/MQTT 桩；原生未构建；Docker 挂载 | MQTT 模拟实测、Android APK、自包含镜像、Show truth 开关 |

## 2. 目标与验收标准（Definition of Done）

| 工作流 | 产出 | 验收标准（可检查） | 对应 |
|---|---|---|---|
| 统计显著性 | `seed_summary.json`、论文表 | 5 电器 × {baseline, attention} × seeds {7,17,42}；报告 mean±SD；ΔMAE/ΔEvent F1 的 95% paired CI；CI 不跨 0 才可写"显著更优" | O3/O5 |
| 运营点 | PR 曲线 + 后处理表 | 双阈值（on/off）+ min-on/min-off + gap fill；优于单阈值；微波炉 Event F1 ≥ 0.45（目标 ≥0.50），并给出 precision/recall | 评审意见 |
| 逐电器选型 | `model_manifest.json` | 每个电器给出模型、seed、阈值、后处理参数、ONNX 文件 SHA-256；后端按 manifest 服务；`/readyz` 可查 | O6 |
| REDD | `redd_dataset_manifest.json`、跨数据集表 | 按电器选 event-aware folds（保证 val/test 都有正例）；4 个共同电器中 microwave 仅在含该通道的房屋评测；1 Hz→6 s；时间序切分；UK-DALE↔REDD 双向 transfer 表；抽样校验 Σappliance ≤ aggregate | O1/O5 |
| house2 适配 | 适配前后对比表 | 冻结主干、微调 FC/最后一层；阈值仅在 house2 val 校准；test 不参与调参；zero-shot vs adapted | 评审意见 |
| WHITED CNN | `whited_metrics_cnn.json` | 按设备 holdout（禁止随机划分）；40 类映射；top-1 > 60%（RF 44.1%），macro-F1 同口径报告 | O5 |
| PLAID 识别 | `plaid_2017_grouped.npz` + 分类器 | 719 条 / 11 类；按 (type, brand, model) 组留出；train/val/test = 487/96/136；组间泄漏 = 0；报告 top-1/top-3/macro-F1 | O1/O5 |
| 工程 | CI 绿灯、迁移、MQTT、APK、镜像 | pytest 全绿 + 21 项 API 契约；`alembic upgrade head`；Mosquitto 模拟尖峰触发 Web/Mobile 告警；Android APK 可在模拟器运行；`docker compose up` 一条命令跑通 | O6/O7 |
| 论文 | 定稿 + 图表 + 答辩 deck | 所有数字可追溯到 tag；失败案例与局限成章；答辩排练 | 最终交付 |

### 2.1 与 proposal O1–O7 的对应（目标不改，只排执行顺序）

| proposal 目标 | 本计划中的任务（phase/编号） | 验收口径（与 proposal 一致） |
|---|---|---|
| O1 四数据集可复现预处理 | P0-4、P2-1（REDD loader）、P2-4（WHITED 设备级数据）、P2-5（PLAID 识别）；UK-DALE/WHITED/PLAID 已就绪 | 四数据集都有 manifest + 可重跑脚本；PLAID 采用 2017 型号组留出，2014 仅 secondary |
| O2 baseline Seq2Point 复现 | P1-1/P1-2（baseline 3-seed） | 5 电器 MAE / Event F1 的 mean±SD |
| O3 dilated + attention | P1-1/P1-2/P1-3 | attention vs baseline 的配对 CI；State F1 与 Event F1 分开报 |
| O4 Huber 消融 | 已完成（负结果）；P1-6 更新表述 | 2×2 表保留；不把 weighted Huber 当改进 |
| O5 指标与 ≥10% MAE | P1-2/P1-3/P1-4、P2-2/P2-3/P2-4/P2-5 | MAE/RMSE/SAE + State/Event F1；WHITED/PLAID 用 top-1/top-3/macro-F1 |
| O6 ONNX + FastAPI + 存储 | P3-1/P3-2/P3-5 | ONNX 服务 + 21 项 API + Alembic/Postgres/Redis 实测 |
| O7 客户端 + 协议 + Docker | P3-3/P3-4/P3-6/P3-7/P3-8 | Web/H5/APK + MQTT 告警 + compose 一键 |

## 3. 分阶段计划

### 3.1 Phase 0 — 冻结、对齐、可复现（11/25–11/30）

| 编号 | 任务 | 产出 / 验收 | 负责人 |
|---|---|---|---|
| P0-1 | 提交并打标签：`DATASET_TRAINING_PLAN.md`（更新 REDD/PLAID 状态）、`report_build/` 新脚本、`DEMO_RUNBOOK.md`、PLAID loader、便携包构建脚本 | **已完成（2026-11-25）**：tag `post-midterm-freeze-2026-11-25`；工作区干净 | 余升斌 |
| P0-2 | 课程仓库一致性：确认 `main` 上 `b4f101c`（revert merge）的处置；把 `feat/data-preprocessing`、`feat/web-frontend`、`feat/ml-midterm`、`feat/backend-mobile` 合并策略定下来 | **已完成（2026-11-25）**：`integration/2026-11-25` 合并四分支，本地 `main` fast-forward，bundle 已生成；远端推送待 GitHub 凭据 | 金欣怡 + 余升斌 |
| P0-3 | 证据清单：10 个 ONNX 的 SHA-256、训练配置（seed/epochs/loss/GPU）、评估脚本版本写入证据文件 | `HANDOFF/EVIDENCE.md` 增补"artifact hashes" | 杨一飞 |
| P0-4 | 数据核对：`redd.h5` MD5 校验（目标 `c29567f642a514cec76eba9bc302dfc5`）；WHITED 994 文件与 manifest 一致；记录 PLAID 状态 | 校验记录入 `data/raw/` 与证据文件 | 金欣怡 |
| P0-5 | 本计划过会：三人确认 §9 的待定决策 | 决策记录（commit message 或 issue） | 全员 |

### 3.2 Phase 1（W5，12/1–12/7）— 证据可信化

| 编号 | 任务 | 产出 / 验收 | 负责人 |
|---|---|---|---|
| P1-1 | 多 seed 训练编排：`--seeds 7 17 42 --models attention baseline --epochs 8`，输出到 `checkpoints/seeds/s{seed}/`，绝不覆盖现有 demo 权重 | 30 组运行；每电器 6 个 checkpoint（2 模型 × 3 seed） | 杨一飞 |
| P1-2 | 聚合与配对 CI：mean±SD + 30 窗口块自助的 ΔMAE/ΔEvent F1 置信区间；输出论文表 | `seed_summary.json`；CI 不跨 0 才写"显著" | 杨一飞 |
| P1-3 | 事件后处理：hysteresis（双阈值）、dwell（min-on/min-off）、gap fill；val 选参、test 报告；输出 PR 曲线数据 | `postprocess_summary.json`；Event/State 权衡表 | 杨一飞 |
| P1-4 | 微波炉专项：25× 权重 + 后处理；若仍 <0.45，试 event-centred 采样或 two-stage（ON/OFF 头）；负结果也记录 | 微波炉 PR 曲线 + 最终运营点；≥0.45 或明确说明 | 杨一飞 |
| P1-5 | 逐电器选型：val 上选模型/阈值/后处理参数；写 `model_manifest.json`（含 ONNX SHA-256） | manifest 覆盖 5 电器；与后端联调通过 | 杨一飞 + 余升斌 |
| P1-6 | 文档：更新 `MODEL_EVIDENCE.md` 与评审 deck；准备"显著更优/持平/劣势"三套表述模板 | 文档与 deck 数字一致 | 杨一飞 + 全员 |

### 3.3 Phase 2（W6–W7，12/8–12/21）— 数据集与泛化

| 编号 | 任务 | 产出 / 验收 | 负责人 |
|---|---|---|---|
| P2-1 | **已完成（2026-11-25）**：`ml/preprocess/redd.py` 从 HDF5 metadata 生成 channel map、合并两个 mains、1 Hz→6 s、写窗口与 manifest；验证 b1–4/5/6 的正例率 | `redd_dataset_manifest.json`；发现 b5/b6 的 dishwasher/washer 正例近 0，固定 b6 test 不可用 | 金欣怡（数据）/ 杨一飞（训练适配） |
| P2-2 | REDD 跨数据集：先按电器选 **event-aware folds**（如 dishwasher test=b1/val=b2，microwave test=b1/val=b2，washing test=b1/val=b4，fridge 可保留 b1–4/5/6）；UK-DALE→REDD 与 REDD→UK-DALE；报告 transfer drop | 每个电器 val/test 至少含正例；不把 b6 的 dishwasher/washer 当测试集 | 杨一飞 |
| P2-3 | house2 适配：冻结主干、微调 FC/最后一层；阈值在 house2 val 重校准；test 保持不动 | zero-shot vs adapted 表；提升幅度与代价 | 杨一飞 |
| P2-4 | WHITED CNN：按文件名解析设备，重建设备留出数据集（40 类）；`whited_cnn.py` + 训练脚本；禁止使用现有泄漏 npz 的划分 | top-1 > 60%（RF 44.1%）；confusion matrix；18/40 类口径说明 | 杨一飞 + 金欣怡 |
| P2-5 | PLAID 识别分支（O1）：基于 `plaid_2017_grouped.npz`（487/96/136，11 类，型号组零重叠）训练 1D-CNN / RF，报告 top-1、top-3、macro-F1；`--include-2014` 可构建 2014 语料作 secondary；不并入 599 点 Seq2Point | 11 类分类指标表；与 WHITED 同口径；课程脚本只作对照不引用 | 杨一飞 + 金欣怡 |

### 3.4 Phase 3（W7–W8，12/15–1/4）— 工程加固

| 编号 | 任务 | 产出 / 验收 | 负责人 |
|---|---|---|---|
| P3-1 | pytest + GitHub Actions：指标/滑窗/后处理/能量积分/缓存键/API 契约；ONNX 大文件不进 CI（CI 用 heuristic + TestClient 契约测试） | CI 绿灯；本地 `smoke_api.py` 仍 21/21 | 余升斌 |
| P3-2 | Alembic + Postgres/Redis profile：初始迁移；`docker compose --profile full`；Redis 缓存 TTL；`DATABASE_URL` 切换 | 迁移可升级；profile 实测一次并记录 | 余升斌 |
| P3-3 | MQTT/Modbus 实测：Mosquitto 发布模拟尖峰 → 入库 → 告警 → Web/Mobile 可见；Modbus TCP 用 pymodbus server 模拟寄存器 | 端到端证据（日志/截图） | 余升斌 |
| P3-4 | 原生构建：Android APK（HBuilderX 云打包或本地 gradle），模拟器验证；iOS 标注限制 | APK 可安装运行；文档说明 | 余升斌 |
| P3-5 | 模型注册落库：后端读 `model_manifest.json`；`/readyz`、`/disaggregation/models` 暴露每电器模型/seed/阈值；冒烟检查加选型断言 | 后端不再固定 attention | 余升斌 + 杨一飞 |
| P3-6 | Web "Show truth"（仅 replay）：Dashboard 增加开关，真值叠加只在 replay 模式出现 | live 模式不暴露真值；replay 可对照 | 金欣怡 |
| P3-7 | Docker 自包含：release 镜像烘焙 attention ONNX（约 195 MB）或明确挂载说明；一键 compose | `docker compose up` 后 `/readyz` 为 onnx | 金欣怡 + 余升斌 |
| P3-8 | 实时性与安全：SSE 替换 30 s 轮询；缓存/任务 TTL；JWT secret 走环境变量；登录限流；上传 upsert 去重 | 回归通过；评审问题清单对应项关闭 | 余升斌 |

### 3.5 Phase 4（2027-02–04）— 论文与答辩

| 编号 | 任务 | 产出 / 验收 | 负责人 |
|---|---|---|---|
| P4-1 | 实验冻结：所有最终数字来自冻结 tag；重跑 `export_thesis_tables` | 数字-脚本-commit 可追溯 | 杨一飞 |
| P4-2 | 论文写作：方法/系统/结果/讨论分章；2 月中初稿，3 月修订，4 月初定稿 | 导师审阅版 | 全员 |
| P4-3 | 失败分析章：微波炉、SMPS 混淆（Laptop→GameConsole 等）、跨房屋 ranking 变化 | 独立成节，含 PR 曲线 | 杨一飞 |
| P4-4 | 答辩：四场景 demo、预演、Q&A（按评审问题清单准备） | 两次完整排练 | 全员 |
| P4-5 | 交付物：代码 tag、README、复现指南、数据说明、ONNX 校验和 | 评审可独立复现 | 余升斌 |

## 4. 按成员的任务清单

### 4.1 杨一飞（AI & Algorithm Lead）

- [ ] P1-1 多 seed 训练（W5，两晚跑完 30 组）
- [ ] P1-2 `seed_summary.py`（mean±SD + paired CI）
- [ ] P1-3 `postprocess.py`（hysteresis/dwell/gap-fill + PR）
- [ ] P1-4 微波炉专项（后处理/两阶段；负结果如实记录）
- [ ] P1-5 逐电器选型 + `model_manifest.json`
- [ ] P2-2 REDD 跨数据集实验
- [ ] P2-3 house2 适配实验
- [ ] P2-4 WHITED CNN（与 Jin 分工：她做数据，你训模型）
- [ ] P4-1/P4-3 实验冻结与失败分析

### 4.2 金欣怡（Data Pipeline & Web Lead）

- [ ] P0-2 课程仓库合并策略（与 USP）
- [ ] P0-4 REDD/WHITED 数据校验记录
- [x] P2-1 REDD loader + `redd_dataset_manifest.json`（已完成 2026-11-25；b5/b6 稀疏问题见 §1.2 G4）
- [ ] P2-4 WHITED 设备级数据集重建脚本
- [ ] P2-5 PLAID 识别器（数据已就绪：487/96/136，11 类；训 1D-CNN）
- [ ] P3-6 Web "Show truth" 开关（仅 replay）
- [ ] P3-7 Docker/Nginx 自包含打包
- [ ] P4-2 论文图表（与 Yang 的数字对齐）

### 4.3 余升斌（Backend & Mobile Lead）

- [ ] P0-1 冻结提交 + tag
- [ ] P0-2 课程仓库 PR/合并（与 Jin）
- [ ] P3-1 pytest + CI（先搭框架，W7 补齐）
- [ ] P3-2 Alembic + Postgres/Redis profile
- [ ] P3-3 MQTT/Modbus 模拟实测
- [ ] P3-4 Android APK
- [ ] P3-5 模型注册与后端选型（与 Yang）
- [ ] P3-8 SSE + TTL + 安全项
- [ ] P4-4 演示脚本与排练

### 4.4 全员

- [ ] W5 开始每周 LogBook 记录（任务、证据、阻塞）
- [ ] 每周一次 30 分钟同步（周一晚），过 §6 时间表
- [ ] 所有新数字先入证据文件，再入论文/deck

## 5. 代码改动地图

| 文件 | 动作 | 说明 |
|---|---|---|
| `ml/train/train_seeds.py` | 新增 | 多 seed 编排；输出 `checkpoints/seeds/s{seed}/` |
| `ml/train/train_one.py` | 小改 | `run_name` 支持 seed 后缀；其余复用 |
| `ml/eval/seed_summary.py` | 新增 | mean±SD + 配对块自助 CI |
| `ml/eval/postprocess.py` | 新增 | 双阈值/dwell/gap-fill；评估与 serving 共用 |
| `ml/eval/model_selection.py` | 新增 | 按 val 选每电器模型/阈值/后处理参数 |
| `ml/export/model_manifest.py` | 新增 | 写 `model_manifest.json`（含 SHA-256） |
| `ml/eval/cross_house.py` | 扩展 | 保留 zero-shot；增加适配入口 |
| `ml/train/finetune_house2.py` | 新增 | house2 轻量适配 |
| `ml/preprocess/redd.py` | 已新增 | REDD h5py 直读 + metadata channel map + 双 mains 合并 + 6 s 窗口 + manifest |
| `ml/preprocess/plaid.py` | 已新增 | PLAID 2014/2017 元数据合并；事件中心取窗 + 型号组留出；产出 `plaid_2017_grouped.npz` |
| `ml/preprocess/whited_cnn_dataset.py` | 新增 | 按设备重建 holdout（40 类） |
| `ml/models/whited_cnn.py` | 新增 | 原始波形 1D-CNN（V-I 轨迹可作对比） |
| `ml/train/train_whited_cnn.py` | 新增 | WHITED CNN 训练/评估 |
| `backend/app/services/model_registry.py` | 新增 | 读 manifest、按电器加载 ONNX |
| `backend/app/services/inference.py` | 修改 | 用 registry；缓存 TTL |
| `backend/app/routers/disaggregation.py` | 修改 | `/models` 返回逐电器选型 |
| `backend/migrations/` | 新增 | Alembic 初始迁移 |
| `tests/` | 新增 | 单元 + API 契约 |
| `.github/workflows/ci.yml` | 新增 | CI（unit + contract） |
| `adapters/modbus_mqtt/` | 修改 | 实测；配 `scripts/mqtt_sim.py` |
| `web/src/views/Dashboard.vue` | 修改 | replay-only "Show truth" |
| `docker-compose.yml` | 修改 | `full` profile + Postgres/Redis/Mosquitto |
| `mobile/` | 修改 | `API_BASE` 配置化；Android 打包 |
| `MODEL_EVIDENCE.md` / `HANDOFF/EVIDENCE.md` | 修改 | 新证据与哈希 |

## 6. 时间表（按周）

| 周 | 日期 | 算法（杨一飞） | 数据（金欣怡） | 工程（余升斌） | 文档/论文 |
|---|---|---|---|---|---|
| W5 | 12/1–12/7 | 3-seed 训练（两晚）；seed_summary；postprocess；微波炉 | redd.h5 校验；REDD loader 起步 | pytest 框架；CI 雏形 | 证据文件更新 |
| W6 | 12/8–12/14 | REDD 跨数据集；house2 适配 | REDD loader 完成 + manifest；WHITED 设备划分；PLAID 已就绪 | Alembic；Postgres/Redis profile | 方法章草稿 |
| W7 | 12/15–12/21 | WHITED CNN；PLAID 11 类识别器 | 数据审计；识别结果复核 | MQTT 实测；APK；选型落库 | 结果表 |
| W8 | 12/22–12/28 | 最终选型；冻结实验 | 复现文档 | Docker 自包含；SSE；CI 收尾 | 演示脚本 |
| 缓冲 | 12/29–1/11 | 考试周；补漏 | 补漏 | 补漏 | — |
| 2 月 | 2027-02 | 数字复核 | 图表 | 演示环境 | 初稿 |
| 3 月 | 2027-03 | Q&A 支撑 | 图表定稿 | 环境演练 | 修订/定稿 |
| 4 月 | 2027-04 | — | — | — | 答辩 |

> 说明：报告中已提示 W6–W7 存在年底考试压缩风险，故把 CI 框架、Alembic 等可并行工程项前移到 W5 尾巴与 W6 开头；考试周只保留低强度任务。

## 7. 风险与备选方案

| # | 风险 | 概率 | 影响 | 缓解 / 触发后行动 |
|---|---|---|---|---|
| R1 | 3-seed 训练时间不够（GPU 争用/考试周） | 中 | 高 | 先跑 attention+baseline 两晚；不够则退 2 seeds，但 CI 与"seed 数"如实标注；禁止用单 seed 下结论 |
| R2 | REDD HDF5 结构与通道标签不一致 | 中 | 中 | 先用 pilot 文件审计（2 天限）；不行则只做 house1→2 + 论文写"REDD 未完成"；不得硬编码错误通道 |
| R3 | WHITED 18/40 类可评测，CNN 提升有限 | 中 | 中 | 与 RF 同口径对比；报告 top-3 与 macro-F1；不把随机划分的 100 类结果当证据 |
| R4 | 年底考试压缩 W6–W7 | 高 | 中 | 工程任务前移；UI 冻结；每周只设 1 个必须完成项 |
| R5 | 微波炉后处理仍 <0.45 | 中 | 中 | 接受负结果：给 PR 曲线 + fallback（baseline/ensemble）；论文写"难例"分析，不夸大 |
| R6 | 课程仓库 main 与分支不一致 | 中 | 高 | P0-2 本周解决；最终以"main 可跑 + tag"为准；README 给一键复现 |
| R7 | 演示环境无 GPU/无大模型 | 低 | 中 | 提供 CPU 推理 + 仅 attention ONNX（~195 MB）+ Docker；演示脚本预跑缓存 |
| R8 | 范围蔓延（新 UI/新模型） | 中 | 中 | 红线清单；新需求先入 backlog，W8 后不接 |
| R9 | PLAID 课程脚本不可直接引用（只读 2017 元数据、裁前 3000 点错过事件、随机划分泄漏型号组） | 已发生 | 中 | 已用 `ml/preprocess/plaid.py` 重做（事件中心 + 型号组留出）；课程脚本仅作对照，论文不引用其数字 |
| R10 | REDD 固定 b6 test 稀疏：dishwasher 正例 0%、washing 0.015%，b5 的 dishwasher/washing 也近 0 | 已发生 | 高 | 改为按电器 event-aware folds/LOO；b6 只用于 fridge；微波炉只在有通道的房屋评测 |

## 8. 本周立即行动（Top 5）

1. **冻结与推送**：提交工作区、打 `post-midterm-freeze-2026-11-25`、按 §P0-2 处理课程仓库（Jin + USP）。
2. **启动 3-seed**：先 attention + baseline × 5 电器 × seeds 7/17/42，夜间跑；输出到 `checkpoints/seeds/`（Yang）。
3. **后处理原型**：用现有 seed-42 权重当天实现 `postprocess.py` 与 PR 曲线，先看微波炉能否过 0.45（Yang）。
4. **REDD + PLAID 数据**：REDD loader 已跑通并核对 MD5；固定 b6 test 对 dishwasher/washer 无正例，下一步按电器选 adaptive folds；PLAID 数据集已生成（487/96/136，11 类，组零重叠），下一步训 1D-CNN（Jin + Yang）。
5. **WHITED 重建**：按设备重建设备留出数据集（40 类），替换泄漏 npz；先跑一个小 CNN 冒烟（Jin + Yang）。

> PLAID 课程脚本的可用性结论见 §1.2 G5：能跑、可作骨架，但只覆盖 719/1793 条、裁前 3000 点错过 96% 以上的开关事件、随机划分泄漏型号组；本仓库的 `ml/preprocess/plaid.py` 已替代它，并产出可直接训练的 `plaid_2017_grouped.npz`。

## 9. 待确认的决策

| # | 决策 | 建议 | 备注 |
|---|---|---|---|
| D1 | 3 seeds 固定 7/17/42？ | 是 | 与现有 seed 42 对齐；报告 mean±SD |
| D2 | REDD 用固定 holdout 还是按电器自适应折？ | 按电器 event-aware folds：fridge 可保留 b1–4/5/6；dishwasher test=b1/val=b2；microwave test=b1/val=b2；washing test=b1/val=b4 | b6 无 microwave，且 dishwasher/washing 在 b5/b6 近零正例，固定 holdout 不可用 |
| D3 | PLAID 评估口径 | 主结果用 2017 型号组留出（719 条，11 类）；2014 语料仅作 secondary（随机划分，需标注） | 2014 缺少 brand/model，无法组留出；课程脚本不可直接引用 |
| D4 | Postgres/Redis 是"实测通过"还是"profile + 文档"？ | 实测一次（W6），论文不作为主贡献 | 满足 O6 表述且不过度承诺 |
| D5 | 原生构建只做 Android APK？ | 是；iOS 写限制 | 无 Mac/开发者账号 |
| D6 | 最终服务模型：全 attention 还是逐电器选型？ | 逐电器选型（manifest） | baseline 在 fridge/microwave 更好；可解释 |
