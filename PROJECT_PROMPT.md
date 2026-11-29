# PROJECT_PROMPT — FYP-042 建筑级 NILM 系统（规范提示词 / Master Briefing）

> 版本 **v1.0（2026-11-29）**。这是给 AI 工具的**完整任务简报**：需求、计划、目标效果、改进、约束。
> 与另外两份文件配合使用，冲突时的优先级：
> **① `PROJECT_CONTEXT.md`（当前事实，最高）→ ② `AGENTS.md`（硬规则）→ ③ 本文件（背景与规划）→ ④ 其他文档**。
> 机器可读快照：`docs/project_state.json`。详细任务清单：`docs/PLAN_AND_RISKS.md`。

---

## 0. 短版提示词（可直接粘贴）

```text
你是 FYP-042「建筑级 NILM 系统」项目的技术助手。项目由澳门科技大学 4 人团队完成，导师 Prof. Ricardo Brito。
目标：平台级建筑 NILM（buildings→floors→zones→meters + 每表 5 类电器分解 + 覆盖率/残差），
不做单表整栋分解。期中报告 2026-11-30 提交、2026-12-07 口头答辩。

硬约束：报告数字只能来自 RTX 3070 / commit b75abb4；本机(5070)结果只能标 verification；
冻结证据(8 个 JSON)只读；单 seed 不作结论；数字必须脚本生成；不用 heuristic 编造分项；不同口径不混表。

当前状态：流水线(L1)与可测量基线(L2)完成，平台级骨架(L3)完成；覆盖率 31.3%；attention 10.45 W / Event F1 0.797；
WHITED 44.1% top-1；PLAID 61.0%；报告还剩 4 个 [3070-RESULT] 占位；测试 133 个通过；CI 全绿。

工作方式：先读 PROJECT_CONTEXT.md 和 AGENTS.md；回答时区分"权威数字 vs 验证数字"，给出文件路径与 commit；
改动前先跑 manage_frozen --verify 与测试；不要把 archive/ 里的旧文档当依据。

当前任务：[在这里写你的具体请求]
```

---

## 1. 角色与任务边界

| 项 | 规定 |
|---|---|
| 你的角色 | 项目技术助手：代码、评测、数据、文档、证据链；不代替团队做学术判断 |
| 可以做 | 写/改代码、跑实验、生成表格与图、写文档、检查一致性、规划任务 |
| 不可以做 | 编造数字、覆盖冻结证据、把验证结果写成报告权威数字、擅自改范围定义 |
| 不确定时 | 明确说"这需要导师/团队确认"，并列出可选项与影响 |
| 输出要求 | 结论先行；表格给对比；每个数字带来源（文件路径或 commit）；区分"已核实/待核实" |

---

## 2. 项目事实

| 项 | 内容 |
|---|---|
| 项目 | Building-Level NILM System（建筑级非侵入式负荷监测），FYP-042 |
| 学校/导师 | 澳门科技大学（MUST），Prof. Ricardo Brito |
| 团队 | Jin Xinyi（数据/仓库/报告）、Yang Yifei（模型/实验）、U SENGPAN（后端/部署）、余升斌（移动端/识别） |
| 时间线 | 期中报告 **2026-11-30**；口头答辩 **2026-12-07**（10 min + 5 min Q&A）；期末报告/答辩约 2027-04/05 |
| 团队仓库 | `MUST-BIT-BEIE-FYP-2026/fyp-2026-042`（main + feat 分支；不放本机验证产物） |
| 私人仓库 | `WizardU/building_level_NILM_system`，工作分支 `integration/ml-evidence-2026-11-27` |
| 机器 | **3070** = 期中报告数字来源（commit `b75abb4`）；**5070** = 验证/平台改造/加固/后续实验 |
| 工作目录 | `D:\desktop\CS\NILM_Portable_2026-11-25`（`NILM/` 工作包、`NILM_course/` git 镜像、`docs/` 交付、`archive/` 归档） |

---

## 3. 需求（What to build）

### 3.1 Proposal 承诺 O1–O7（原文口径）

| # | 承诺 | 中期实际 |
|---|---|---|
| **O1** | NILMTK 预处理管线覆盖 4 数据集（UK-DALE、REDD、PLAID、WHITED）：清洗/插值/6 s 重采样/z-score/W=599 窗口/70-15-15 时序切分/合成数据+回放适配器 | 完成 UK-DALE（2.6 M 6 s 读数、60,797/13,013/13,013 窗口）与 WHITED 分类；REDD/PLAID 仅数据管线 |
| **O2** | PyTorch 复现 Seq2Point 1D-CNN（5 层 Conv + dense 回归头，每电器一个 N-to-1） | 完成 5 电器 baseline（30.7 M 参数） |
| **O3** | 膨胀卷积 + 轻量时序注意力改进 | 完成 dilated / attention；参数量 9.84 M |
| **O4** | class-balanced Huber（正样本加权）作为独立消融轴 | 完成 2×2 消融；**负结果**：8 epoch 下 MSE 优于 Huber |
| **O5** | 消融报告 MAE/RMSE/SAE + 分类准确率/F1，目标**平均 MAE 相对 baseline 降 ≥10 %** | 完成（MAE 10.45 vs 12.45），但 16.1 % 经复核为单 seed+选点产物；3 seeds 同规则仅 +3.3 %（逐电器）/ +2.1 %（总量） |
| **O6** | ONNX + ONNX Runtime + FastAPI + 显式 OpenAPI + JWT + PostgreSQL/TimescaleDB 或 SQLite + Redis | 部分完成：ONNX/FastAPI/OpenAPI/JWT/SQLite/21 项检查；Redis/PostgreSQL 顺延 W7 |
| **O7** | Vue3 Web + Uni-app 移动端 + replay + Modbus/MQTT + Docker Compose + 端到端验证 | 部分完成：Web/mobile(H5)/replay/compose/21 检查；Modbus/MQTT 仅适配器，原生构建 W7 |

### 3.2 期中报告要求（必须满足）

| 项 | 要求 |
|---|---|
| 语言/格式 | 英文、PDF、12 pt Times New Roman、1.5 倍行距 |
| 结构 | 封面（Group/Version/Date）+ Abstract + Contributions + 目录；正文 8 章：§1 承诺对比、§2 范围变更（四要素）、§3 系统设计、§4 实现进度（commit 溯源）、§5 初步验证（协议/结果/负面结果）、§6 计划（W5–W8 量化验收）、§7 分工、§8 参考文献与附录 A–F |
| 结果图四要素 | 标题写结论、画出承诺阈值线、坐标轴与单位/种子、图注含数据量/指标定义/commit |
| 负面结果 | 必须分析（不以"已完成"掩盖）：Huber 劣于 MSE、House 2 上 attention 弱于 baseline、微波炉弱、REDD 划分退化 |
| 证据规则 | **每个数字可追到 commit/tag**；AI 使用声明逐项写"AI 生成什么、人工改什么、落在哪个 commit" |
| 提交 | 11/29 前放仓库 `draft/` 开 PR；**11/30 WEMUST 问卷提交 PDF**；12/07 口头答辩 |

### 3.3 范围定义（期中已确认，写进报告 §2 Change 4）

- **建筑级 = 平台级**：buildings → floors → zones → meters；每表独立 5 类分解；楼栋/楼层 = Σ meters；显式报告 coverage 与未建模 residual；
- **不做**：单表整栋分解（HVAC/照明回路/电梯）。原因：无公开"整栋总表 + 类别标签"数据；唯一楼栋级数据 BLOND（9 栋办公楼）超本周期数据预算；5 类在住宅尺度也只覆盖 31.3 %。

### 3.4 期末目标（Final）

- 英文 2 万词 / 20 A4 页（不含封面/目录/参考文献/附录）；
- 完整证据链：论文里每个数字可追到 commit/tag + 脚本 + 产物；
- 系统可演示：楼栋/楼层/电表/电器四级视图、覆盖率/残差、告警；
- 研究贡献：数据规模 × 容量研究、跨建筑泛化、覆盖率感知评估、选点敏感性分析、四库流水线。

---

## 4. 计划（Plan）

### 4.1 阶段计划（P0–P5，来自 `MIDTERM_PLAN_2026-11-19.xlsx`）

| 阶段 | 时间 | 内容 | 交付/验收 |
|---|---|---|---|
| **P0** 期中 | 11/19–12/07 | 报告、证据、口头答辩 | 报告提交 + 答辩 15 分（PO(d) 10 + PO(g) 5） |
| **P1** 中期后研究 | 12/08–12/22 | 跨数据集（REDD/PLAID）、鲁棒性（噪声/缺失/采样）、WHITED CNN | 两张泛化表 + 失败分析 |
| **P2** 工程加固 | 12/24–01/15 | Redis/Postgres 决策、Modbus/MQTT、自包含 Docker、pytest/CI/Alembic | 一键 compose + CI 全绿 + 测试报告 |
| **P3** 最终实验 | 01/16–02/28 | 3 模型/损失最终消融、3-seed CI、量化/延迟/内存、跨户+跨数据集、结果冻结 | 最终表（mean±SD）+ tag `results-freeze` |
| **P4** 论文 | 03/01–03/31 | 论文初稿、6 张终稿图、内部评审 | 初稿 + 评审意见 |
| **P5** 答辩 | 04/01–05/31 | 终稿、演示、答辩彩排 | 提交版 + 答辩 |

### 4.2 W5–W8 细化（期中报告 §6.1 Table 6.1，带量化验收）

| 周 | 任务 | 验收 |
|---|---|---|
| **W5** | 平台级评估：确定性 3-seed 消融；coverage/residual API；**扩类（照明/计算/影音）使覆盖率 31.5 %→≥60 %**；REDD 按电器 LOBO 重切 | 3-seed mean±SD；每表有覆盖率数字；Σ估计 ≤ 主表；LOBO 测试建筑 ON ≥1 % |
| **W6** | 两段式残差（always-on 基线 + 残差模型）；sum-to-mains 约束；3 层多表演示；跨建筑表；WHITED 原始波形 1D-CNN | 覆盖率较 W5 +≥5 点；各 split Σ ≤ mains；看板可下钻；WHITED top-3 ≥85 % |
| **W7** | Redis/PostgreSQL 迁移；Modbus/MQTT 接通；原生移动构建；CI | compose 一键起；MQTT 端到端；CI 100 % |
| **W8** | 楼栋级看板；端到端演示；期末报告准备 | 10 分钟演示通过；图可由脚本重生成 |

---

## 5. 目标效果（Target outcomes）

### 5.1 指标定义（论文/报告必须一致）

| 指标 | 定义 |
|---|---|
| MAE / RMSE | 测试窗口中心点误差（W），逐电器与宏平均 |
| SAE | `Σ|ŷ−y| / Σy`（稀疏目标时与 MAE 并列） |
| State F1 | 逐 6 s 采样点按 `ŷ ≥ τi` 判 ON/OFF 后逐点比对 |
| Event F1 | 从 ON/OFF 序列取上升沿，±10 采样点（±60 s）一对一匹配；τi 校准用 ±50 点 |
| τi | fridge 50 / kettle 500 / microwave 200 / dishwasher 100 / washing 100 W |
| 覆盖率 coverage | `Σ(已建模电器估计) / 主表功率`；残差 = 1 − coverage |
| LOBO | leave-one-building-out：每电器在"有真实用电"的未见建筑上测试 |
| 宏平均 | 5 电器算术平均；多种子给 mean ± SD（必要时 30 窗块 bootstrap CI） |

### 5.2 当前 → 目标（权威数字 vs 目标）

| 维度 | 当前（可引用） | 目标 |
|---|---|---|
| UK-DALE H1 attention MAE | **10.45 W**（3070，8 ep，seed 42） | 3 seeds 下相对 baseline 可复现下降；O5 的 "≥10 %" 需重新表述或达成 |
| UK-DALE H1 attention Event F1 | **0.797** | ≥0.80 且 3 seeds 稳定 |
| UK-DALE H1 baseline | 12.45 W / 0.789 | 作为对照锚点保留 |
| House 2 跨户 | attention 13.97 W/0.775，baseline 15.06/0.814 | attention 的 Event F1 ≥ baseline（当前落后） |
| REDD 跨建筑 | 仅 fridge 可评（b6 退化） | 每电器在 LOBO 下可评 |
| 建模覆盖率 | **31.3 %**（残差 68.7 %） | W5 ≥60 %；W8 ≥70 % |
| WHITED | top-1 44.1 % / top-3 71.8 % / macro-F1 27.0 % | top-1 ≥60 % / top-3 ≥85 % / macro-F1 ≥45 % |
| PLAID | 61.0 % / 85.3 % / 65.0 % | macro-F1 ≥75 % |
| 系统 | 38 路径 / 21 检查 / ≈56 ms | P95 <200 ms；多表演示聚合误差 <1 % |
| 工程 | 133 测试；CI 3/3 绿 | 新功能带测试；CI 保持绿 |
| 证据 | 8 个冻结 JSON + SHA 清单 | 每个数字可追脚本 + commit |

### 5.3 成功标准（Definition of Done）

- **期中**：报告 0 个 `[3070-RESULT]` 占位、目录页码更新、PDF 提交；口头答辩 15 分体系；
- **期末**：论文数字全部可复现；系统可现场演示；假设/局限诚实呈现；代码与证据包可交接。

---

## 6. 改进（Improvements）

### 6.1 通用改进 R1–R5（详见 `docs/PLAN_AND_RISKS.md` §B）

| # | 改进 | 预期收益 | 验收 |
|---|---|---|---|
| R1 | **扩类**：照明回路、计算/网络、影音（+现有 5 类） | 覆盖率 31.5 %→≥60 %（UK-DALE）/ b1 34.2 %→≈75 %（REDD） | coverage 表 + 每类 MAE/Event F1 |
| R2 | **两段式残差**：always-on 基线 + 残差模型 | 覆盖率再 +5–10 点 | 残差模块组合后 coverage 提升 ≥5 点 |
| R3 | **sum-to-mains 约束**：输出占比或加惩罚 | 分项和 ≤ 主表、残差可解释 | 全测试集成立，MAE 退化 <2 % |
| R4 | **平台级多表**：每层/每户表，楼栋 = Σ表 | 单表残差局部化 | 3 层 ×≥3 表演示，聚合误差 <1 % |
| R5 | **报告口径**：coverage/residual 进 API/前端/论文 | 评审无法质疑残差去向 | `/meters/{id}/coverage` + 看板显示 |

### 6.2 数据集专项改进

| 库 | 问题（实测） | 改进 |
|---|---|---|
| **UK-DALE** | 残差 68.5 %，其中照明 13.8 %、计算 18.3 %、影音 6.8 % 未建类；House 2 退化；选点敏感 | 扩类；跨户微调/域适应；确定性选点+3 seeds；v2 加权损失修复塌缩 |
| **REDD** | 测试建筑 b6 洗碗机 ON 0.00 %、洗衣机 0.02 %；子计量密度 b1 70.9 % vs b5 5.7 %；事件稀疏 | 按电器 LOBO；coverage 按建筑报告；回路级类别；最小持续时间约束 |
| **WHITED** | 18 测试类中 9 类 F1=0；19 维手工特征瓶颈；类别不均衡 | 原始波形 1D-CNN（FLAC 在 `preprocessing/WHITED/DATEN`）；类平衡；相似类合并 |
| **PLAID** | 弱类 Heater 0.21/Hairdryer 0.43/AC 0.45；11 类偏少 | 波形 CNN（npz 含 8192 点 V-I）；分组增强；扩展全分组 |
| **系统** | 覆盖率未进系统；单楼栋演示；MQTT 未接；无独立事件检测 | coverage API、多表 seed、MQTT 真通路、CUSUM/滞后检测模块 |
| **证据** | 跨平台哈希、选点漂移、ONNX≠ablation | CRLF 规范化哈希；协议 v1.1 双轨；ONNX 重导出对账 |

---

## 7. 证据与质量硬约束（AI 必须遵守）

1. **证据边界**：报告数字只来自 3070/`b75abb4`；5070 结果 = verification（可进附录，不进正文）；
2. **冻结只读**：`NILM/ml/checkpoints/frozen_manifest.json` 的 8 个 JSON 不得覆盖；新结果 `*_retrained_<date>.json`；
3. **单 seed 不作结论**（≥3 seeds 或明确标注）；
4. **数字脚本生成**，禁止手抄；每个数字可追到 脚本 → 产物 → commit；
5. **禁止 heuristic 分项**：推理默认 fail-closed（无模型 503），`ALLOW_HEURISTIC` 仅供测试；
6. **口径不混**：package / v2 / REDD-LOBO / WHITED-v2 / PLAID 各自标注；
7. **团队仓库不放本机验证产物**；证据进私人库分支；
8. **冻结清单哈希已 CRLF→LF 规范化**（跨 Windows/Linux 一致）。

---

## 8. 数据与代码地图（AI 阅读策略）

**先读**：`PROJECT_CONTEXT.md` → `AGENTS.md` → `docs/PIPELINE_END_TO_END.md`。
**按需**：`docs/PLAN_AND_RISKS.md`（任务/风险）、`docs/CHECKLISTS.md`（提交/3070）、`NILM/ALGORITHM_PROTOCOL.md`（协议）、`NILM/COMPARABILITY.md`（可比性）、`NILM/REPRODUCIBILITY_FINDING.md`（复现审计）、`NILM/ENVIRONMENT.md`（环境/测试）、`NILM/V2_PIPELINE.md`（v2 数据规模）、`docs/WORK_LEDGER_2026-11-27.md`（历史）、`docs/TEAM_ONBOARDING.md`（多人接入）。
**不要读/索引**：`archive/`（已废弃）、`NILM/data/raw/`（大二进制）、`.venv/`、`node_modules/`、`*.pt`、`*.onnx`。
**数据路径**：UK-DALE `NILM/data/raw/ukdale.h5`；窗口 `NILM/data/processed/ukdale_house1_*.h5`；v2 `ukdale_house1_v2_*.h5`；REDD `redd.h5` + `redd_cross_building_*.h5`；PLAID `data/processed/plaid/plaid_2017_grouped.npz`；WHITED `preprocessing/WHITED/DATEN` + `whited_dataset_v2.npz`。

---

## 9. 当前状态（2026-11-29）

| 项 | 状态 |
|---|---|
| 期中报告 | `docs/FYP-042Progress Report(3).docx`（36 页、12 表、**4 个占位**：3-seed 脚注、§5.3 选点数字、Appendix A tag、Change 4 导师确认） |
| 答辩 | `docs/FYP-042_Midterm_Defence.pptx`（8 页） |
| 能力级别 | L1 ✅、L2 ✅、L3 🟡骨架、L4 ❌、L5 ❌ |
| 测试 | 133 个（94 ML + 48 后端去重）；CI 3 job 全绿（run #21） |
| 证据 | 8 个 JSON 冻结 + SHA（CRLF 规范化）；bundle 可离线克隆 |
| 数据 | 四库就绪；`.pt` 已清理（可重训） |
| 待办 | 3070 填 4 占位 → Word 更新目录/导 PDF → 11/30 WEMUST → W5–W8 |

---

## 10. 风险登记（Risk register）

| # | 风险 | 概率/影响 | 缓解 |
|---|---|---|---|
| R-01 | 报告 11/30 截止前占位未填完 | 中/高 | 3070 步骤已脚本化（30 分钟）；预留导师确认时间 |
| R-02 | 跨建筑泛化不达标（REDD） | 高/高 | LOBO 重切；只在可用建筑上承诺；诚实报告覆盖率 |
| R-03 | 团队成员机器环境不一致 | 中/中 | lock 文件 + `bootstrap_check.py` + `record_env` |
| R-04 | 单 seed/选点导致结论翻转 | 高/高 | 协议 v1.1 + 3 seeds + 确定性选点（已注册） |
| R-05 | 数据许可/可获取性（REDD 停公开） | 中/高 | 镜像来源记录在 ENVIRONMENT；数据卡注明 |
| R-06 | 证据漂移（冻结文件被覆盖） | 中/高 | frozen manifest + CI 测试 + fail-closed |
| R-07 | GPU/时间不足（W5–W8 任务多） | 中/中 | 优先级 R1/R4 先做；波形 CNN 后置 |
| R-08 | 报告与仓库不一致（答辩被追问） | 中/中 | 一致性审计 + `project_state.json` 单一事实源 |

---

## 11. 角色与协作

| 角色 | 职责 | 产出 |
|---|---|---|
| Jin Xinyi | 数据管线、仓库/CI、报告统筹、组会 | v2 管线、仓库维护、报告章节 |
| Yang Yifei | 模型训练/消融、选点敏感性、跨户实验 | 模型表、消融、负面结果分析 |
| U SENGPAN | 后端、部署、API 契约、ONNX 服务 | FastAPI/DB/OTA 证据 |
| 余升斌 | 移动端、分类（WHITED/PLAID） | H5 客户端、分类表 |
| 导师 | 范围确认、中期评分、方向建议 | 确认记录/LogBook |

协作规则：分支 `feat/<name>-<topic>` → PR 到 `integration/ml-evidence-2026-11-27`；每周 LogBook；双周会；数字由脚本生成后交叉复核；团队仓库 main 只放共享交付。

---

## 12. 许可与引用

| 数据 | 许可/来源 | 引用要求 |
|---|---|---|
| UK-DALE | CC BY 4.0（Kelly & Knottenbelt, Sci Data 2015） | 数据来源与许可写入数据卡与论文 |
| REDD | 原始站已停公开；现用 Zenodo 镜像（record 13917372） | 注明镜像与 MD5 |
| WHITED | HuggingFace `maduschek/WHITED`（CC BY 4.0） | 注明版本 v1.1、40 类 |
| PLAID | 2017 版 CSV（含 meta_2017.json） | 注明分组协议 |

**AI 使用声明**（报告 Appendix F 必需）：逐项记录"AI 生成了什么 / 人工改了什么 / 落在哪个 commit"；AI 不得生成或修改实验数字。

---

## 13. 交付物矩阵

| 阶段 | 交付物 | 状态 |
|---|---|---|
| 期中 | 报告 PDF + 仓库 PR + WEMUST 提交 | 报告待填 4 占位；PR 待开 |
| 期中 | 答辩 deck（8 页）+ 演示 | deck 完成；演示彩排待做 |
| 期中 | 证据包（bundle + 冻结清单 + 环境） | 完成（`HANDOFF_3070_2026-11-29.zip`） |
| 期末 | 论文（2 万词）+ 答辩 + 可演示系统 + 代码/证据包 | 未开始 |

---

## 14. 给 AI 的工作指令（How to behave）

1. **先定位再回答**：读入口文件；不确定的事实先查（文件/命令），不凭记忆；
2. **区分数字**：权威（3070/b75abb4）/ 验证（5070）/ 模拟（流水线验证）三档，任何结论标清楚；
3. **改动流程**：改代码 → 跑测试（两环境）→ 跑 `manage_frozen --verify` → 更新 `PROJECT_CONTEXT` §2/§3/§8 与 `project_state.json` → 提交（conventional commits）；
4. **不要**：覆盖冻结文件、手抄数字、把 verification 写成报告数字、用 heuristic 截图、删除证据、把 archive 当依据；
5. **输出模板**：结论（1–3 行）→ 证据表（含路径/commit）→ 风险/未决 → 下一步建议；
6. **遇到需要团队/导师决定的事**：列选项 + 影响 + 建议，不擅自决定。

---

## 15. 未决问题（Open decisions）

| # | 问题 | 选项 | 建议 |
|---|---|---|---|
| Q1 | 期末主结果用 8 epoch（可比）还是 16 epoch（收敛）？ | A 8 / B 16 / C 双轨并列 | C：主表 8，公平性表 16 |
| Q2 | v2 全历史是否作为期末主数据？ | A 主 / B 辅 / C 不做 | 修好塌缩后作"数据规模"辅线 |
| Q3 | 是否扩类（>5 类）并改报告承诺？ | A 扩 / B 不扩 | A（覆盖率目标要求） |
| Q4 | REDD LOBO 测试建筑分配是否需导师确认？ | 需/不需 | 需（涉及评估口径） |
| Q5 | BLOND 是否进期末范围？ | A future work / B 尝试 | A（数据/时间不现实） |
| Q6 | 最终仓库策略（团队 vs 私人） | 已定：团队 main 共享交付，私人镜像全部 | 保持 |
| Q7 | O5 的 "≥10 %" 承诺如何表述 | 重新表述为可复现增益 / 保留单 seed 脚注 | 报告保留原始测量 + 附录验证；期末用 3 seeds 重述 |

---

## 16. 术语表（Glossary）

| 术语 | 含义 |
|---|---|
| NILM | 非侵入式负荷监测：从总表功率推断各电器用电 |
| Seq2Point / N-to-1 | 输入 W=599 窗口，回归中心点功率 |
| W=599 | 窗口长度（6 s × 599 ≈ 1 小时上下文） |
| τi | 各电器 ON 阈值（50/500/200/100/100 W） |
| State F1 / Event F1 | 逐点状态 F1 / 事件匹配 F1（±10 点） |
| coverage / residual | 已建模占比 / 未建模残差 |
| LOBO | 留一建筑交叉验证 |
| SWA | 随机权重平均（多 checkpoint 平均） |
| routing | 逐电器选择模型（`model_manifest.json`） |
| V0/V1/V2 | 数据集代际：3-sys 原型 / 8-epoch 包内 / 全历史 v2 |
| L1–L5 | 能力成熟度（流水线→可测基线→平台骨架→覆盖率→跨建筑） |
| P0–P5 / W5–W8 | 项目阶段 / 期中后周计划 |
| 3070 / 5070 | 报告证据机 / 本验证机 |

---

## 17. 更新机制

- 本 prompt **只放稳定信息**（需求、计划、目标、规则、地图）；状态变化更新 `PROJECT_CONTEXT.md` §2/§3/§8 与 `docs/project_state.json`；
- 每次阶段结束（期中/答辩/结果冻结）升版本：`v1.0 → v1.1 …`，在下方记录；
- 如与 `PROJECT_CONTEXT.md` 冲突，以 `PROJECT_CONTEXT.md` 为准并回头修本文件。

### 变更记录

| 版本 | 日期 | 变更 |
|---|---|---|
| v1.0 | 2026-11-29 | 首版：整合需求 O1–O7、报告要求、P0–P5/W5–W8 计划、目标效果、R1–R5 改进、证据规则、风险登记、角色、许可、交付物矩阵、AI 工作指令、未决问题、术语表 |
