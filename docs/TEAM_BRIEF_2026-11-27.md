# NILM 项目现状与后续安排（2026-11-27）

面向组会沟通用。所有数字都可在仓库中复现，来源见第 8 节；无法复现或已被撤回的数字在本文件中一律标注。


## 0. 证据边界（先看这条）

- **RTX 3070 机器**是期中报告全部数字的唯一来源（冻结于 b75abb4）；报告内容不因本机结果而改写。
- **本机（RTX 5070）**产出的一切只用于两件事：独立验证报告已提交的结论、支撑 W5 起的后续计划。
- **GitHub** 是证据仓库：本机的脚本、结果 JSON、验证文档都在这里可复现，但它们不替代 3070 的结果。

> 因此：报告里的 10.45 W / −16.1% 保留原样（3070 单 seed 实测），本机结论以“验证”身份呈现，不写进报告的结论数字。


## 1. 一页结论

- 系统已完整可用：5 电器实时分解 + 逐电器模型路由 + Web/H5 双端 + 21/21 端到端检查；后端 88 个测试、ML 79 个测试通过。
- 效果的真实水平（本机验证，5 seeds）：逐电器路由后宏 MAE 9.56 W，相对 baseline −5.2%（总量）/ +6.6%（逐电器均值）；宏 Event F1 0.828。
- **口径修正**：报告的 −16.1%（10.45 vs 12.45 W）是 3070 单 seed 实测，数字成立，但不能当作一般性优势引用——本机同规则 3 seeds 为 +3.3%，5 seeds + 路由为 +6.6%。
- 全历史数据（15× 窗口）目前只能算“未完成实验”：3/15 次训练塌缩成常数输出，同 seed 复跑差异达 42 个百分点；待加权损失重跑。
- proposal 的 ≥10% MAE 目标：**目前未被证实**（本机最好 6.6%）；其余 O1–O7 均有证据支撑，缺口是 W7 的工程项（Redis/PG、Modbus/MQTT、原生打包）。

> 组会需要拍板 5 件事（第 6 节）：楼栋级口径、O5 目标处理、PLAID/WHITED 服务化范围、期中报告是否改版、仓库策略。


## 2. 系统现状（可演示、可验证）


| 能力 | 状态 | 证据 |
|---|---|---|
| 5 电器实时分解 | 可用 | smoke_api.py 21/21；/readyz 报 5 个电器 |
| 逐电器模型路由 | 可用 | model_manifest.json；fridge→baseline，其余→attention |
| Web 控制台（Vue3） | 可用 | npm run build 7.7 s；dev 代理 /api |
| 移动端 H5（Uni-app） | 可用 | build:h5 + dev on :3100 |
| 报表 / 能耗 / 告警 | 可用 | smoke 覆盖 reports、energy、alerts |
| 测试与 CI | 可用 | 后端 88 passed / ML 79 passed；CI 3 job |
| 延迟 | 可用但需复测 | overview ≈56 ms；disaggregation 曾测 152.9 ms |

数据口径：UK-DALE House 1，2.6 M 条 6 s 记录，5 电器，测试集 13,013 窗口/电器；WHITED 994 条 44.1 kHz 记录，设备留出（20 台未见设备，40 类）。


## 3. 模型与实验结论


### 3.1 唯一有方差支撑的数字（包内数据，5 seeds）


| 协议 | 逐电器均值 | 总量比 | 结论 |
|---|---|---|---|
| best val Event F1（期中报告用的规则） | +3.3% | +2.1% | 不可用：选点不稳 |
| best val MAE（确定性选点） | +5.4% | +3.3% | 可用 |
| + SWA(3) 权重平均 | +5.1% | +2.5% | 可用 |
| + 逐电器路由 | +6.6% | +5.2% | 当前最优，即服务中方案 |

分电器（5 seeds，路由后）：fridge 17.85 W（用 baseline）、kettle 6.29、microwave 6.54、dishwasher 6.99、washing 10.13 W。Event F1 最高提升在 microwave（+0.090）与 washing（+0.049）。


### 3.2 全历史数据（v2，15× 窗口）实验

已完成 1 seed 全部 5 电器 + width 2/3 的容量对照，但结果不成立：

- 3/15 次训练塌缩为常数输出（预测标准差 0.00 W，Event F1 0.000），另有 1 次接近塌缩；根因是 MSE 在 ON 占比 0.6% 的电器上的“预测均值”平凡最优。
- 同 seed 7 复跑两次，microwave 分别 −27.5% 与 +14.1%，摆动 42 个百分点。
- 已加入塌缩检测（is_collapsed + 5 项测试），汇总脚本自动剔除塌缩运行。
后续必须先跑“加权损失 + ≥3 seeds”，否则 v2 的一切数字都不能引用。


## 4. 已发现的问题（按影响排序）


| 编号 | 问题 | 影响 | 状态 |
|---|---|---|---|
| I1 | 16.1% 被当作一般性优势引用（报告写“目标达成”） | 换 seed 即不成立，答辩风险高 | 已出验证说明；报告数字保留，仅加脚注 |
| I2 | 选点规则不稳（同 seed 三次 18.9/22.2/22.3 W） | 所有单 seed 结论不可信 | 已加确定性选点 |
| I3 | 3-seed 的 10.1% 不可复现（同 3 seed 重训 7.4%） | 曾被当作结论 | 已撤回 |
| I4 | v2 训练塌缩 + 不可复现 | 全历史数据无法定论 | 已加防护，待加权损失重跑 |
| I5 | “楼栋级”未定义（平台级 vs 单表整栋） | 范围争议 | 待组会拍板（D1） |
| I6 | 5 类仅覆盖 31.3% 平均功率，残差未报告 | 系统完整性被质疑 | 待加入覆盖率指标 |
| I7 | 报告写“10 ONNX models serve”，实际服务 5 个 | 事实性错误 | 待改报告 |
| I8 | REDD 自 2023 起停止公开，我们用的是镜像 | 引用合规风险 | 需在论文注明来源 |
| I9 | Modbus/MQTT 只有适配器代码，未接服务验证；Redis/PG 未启用 | O6/O7 缺口 | W7 计划内 |
| I10 | 报告延迟 40–75 ms 与实测 56–153 ms 不一致 | 可被追问 | 提交前复测 |


## 5. 本次已完成的改动


| 模块 | 改动 | 文件 |
|---|---|---|
| 训练 | 确定性选点 select_on / f1_floor / SWA(swa_k) / 宽度 width | ml/train/train_one.py |
| 训练 | 种子矩阵、--data-manifest、塌缩标记 | ml/train/train_seeds.py |
| 评测 | mean±SD + 配对 block bootstrap，自动剔除塌缩 | ml/eval/seed_summary.py |
| 评测 | 两组实验对照 + 决策规则（8%/6%） | ml/eval/compare_batches.py |
| 服务 | manifest 逐电器路由 + /readyz 报模型 | ml/export/build_manifest.py, ml/inference/engine.py, backend/app/services/inference.py |
| 服务 | 后处理证据挂载（apply=false） | ml/export/attach_postprocess.py |
| 数据 | v2 npz → 项目窗口格式导入 | ml/preprocess/import_v2.py |
| 测试 | 新增 5 个测试文件，CI 扩展 | tests/*, .github/workflows/ci.yml |
| 文档 | 复现结论、口径纠正、v2 手册、交接单 | REPRODUCIBILITY_FINDING.md, CORRECTION_16P1.md, V2_PIPELINE.md, HANDOFF/ |
| 对外 | 答辩三页 deck（选点机制 / 5-seed 审计 / 数据规模-容量） | docs/NILM_Selection_Sensitivity_Defence.pptx |


## 6. 待组会决定


| 编号 | 决策 | 选项 | 建议 |
|---|---|---|---|
| D1 | 楼栋级口径 | A 平台级（多楼栋/楼层/表 + 每表 5 类）／B 单表整栋（需 BLOND） | A；B 写入 future work |
| D2 | O5 的 ≥10% 怎么处理 | 改口径／加权损失重跑／改“参数效率”主张 | 先做加权损失 3-seed（约 2 h）再定 |
| D3 | PLAID/WHITED 服务化范围 | 只做 WHITED／都做／都不做 | 只做 WHITED（约 2 天） |
| D4 | 期中报告是否改版 | 只加验证脚注、不改 3070 数字（推荐）／出 (3).docx 改数字／完全不动 | 加脚注 + 改“10 ONNX”表述 |
| D5 | 仓库策略 | NILM_course 并入／NILM 独立仓库 | 并入 NILM_course（已有 remote 与 14 个待推提交） |


## 7. 后续计划（W5–W8）


| 周 | 交付物 | 验收条件 | 负责人 |
|---|---|---|---|
| W5 | 5-seed + 塌缩防护（已完成）；加权损失 3-seed；跨户 H1–H5 评测 | 塌缩运行 = 0；5 户 mean±SD 表 | Yang Yifei |
| W6 | REDD 跨数据集；WHITED 分类器服务化（ONNX + 端点 + 前端页） | 端点 top-3 与离线一致；契约测试通过 | Yang Yifei / U SENGPAN |
| W7 | Redis + PostgreSQL；Modbus/MQTT 接入验证；原生打包；CI 全绿 | CI 100%；MQTT 模拟源端到端 | U SENGPAN / Jin Xinyi |
| W8 | 多表楼栋演示（楼层聚合）；10 分钟端到端演示；最终报告 | 演示脚本跑通；指标与文档一致 | 全员 |

期中报告建议改动缩到 **2 处必改 + 2 处可选（约 1.5 小时）**，且不改任何 3070 数字：必改 ①Table 5.1 增加一条验证脚注 ②“10 ONNX models serve” → “10 artefacts, 5 served”；可选 ③§2 补楼栋级口径 ④§6.1 更新 W5–W8 计划。脚注建议文字：“Independent verification on a second GPU (RTX 5070, GitHub commit X) reproduces the baseline within 0.07 W but shows the MAE advantage is selection-dependent: +3.3 % over 3 seeds with the same rule, +6.6 % with five seeds and per-appliance routing. The 16.1 % is therefore the single-seed measurement of this submission, not a general architectural advantage; the ≥10 % target is not established.”


## 8. 复现命令与文件索引

- 包内 5-seed：python -m train.train_seeds --seeds 7 17 42 123 2024 --models baseline attention --epochs 8 --select-on mae --swa-k 3
- 汇总：python -m eval.seed_summary --runs ml/checkpoints/seeds_swa5/seed_runs.json
- 对照：python -m eval.compare_batches --reference .../seeds_swa5/seed_runs.json --candidate .../seeds_v2/seed_runs.json
- 服务清单：ml/export/build_manifest.py；验证：scripts/smoke_api.py（21/21）

| 主题 | 文件 |
|---|---|
| 全部结论与撤回记录 | REPRODUCIBILITY_FINDING.md（§5–§11） |
| 口径纠正（对外） | CORRECTION_16P1.md |
| v2 全历史流程 | V2_PIPELINE.md |
| 测试与 CI 说明 | TESTING.md |
| 环境与复现 | ENVIRONMENT.md |
| 本次交接单 | HANDOFF/2026-11-27_WRAPUP.md |
| 答辩三页 | docs/NILM_Selection_Sensitivity_Defence.pptx |


## 9. 协作规范（请遵守）

- 任何模型结论必须是 ≥3 seeds 的 mean±SD，并报告塌缩运行数（用 seed_summary 自动剔除）。
- 对外引用 −16.1% 时必须注明“3070 单 seed 实测、选点协议相关”；10.1% 不再使用。
- 本机（5070）的任何数字不得写进期中报告的结论栏，只能出现在验证脚注、附录与 GitHub 证据里。
- 冻结产物（b75abb4 的 ONNX 与 ablation_metrics.json）不得覆盖；新结果放新目录并在文档里注明来源。
- 提交前跑两套测试：backend\.venv\Scripts\python.exe -m pytest tests -q 与 ml 侧 7 个测试文件。
- 改动 backend 契约（路径/字段）必须同步 openapi/NILM.json，否则 CI 的 openapi-sync 会失败。