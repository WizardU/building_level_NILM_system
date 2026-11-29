# PROJECT CONTEXT — FYP-042 Building-Level NILM System

> **这是整个项目的唯一事实源（single source of truth），供 AI 工具和新人快速建立完整认知。**
> 最后更新：2026-11-29。若与其他文档冲突，**以本文件为准**；其他文档是细节参考。
> 机器可读版本：`docs/project_state.json`。

---

## 0. TL;DR（30 秒版）

- **项目**：澳门科技大学 FYP-042「Building-Level NILM System」，导师 Prof. Ricardo Brito，中期报告 2026-11-30 提交、12-07 口头答辩。
- **"建筑级"的定义**：平台级（buildings → floors → zones → meters 层级 + 每表 5 类电器分解 + 显式覆盖率/残差）；**不做**单表整栋分解（HVAC/照明/电梯）。
- **当前状态**：端到端流水线（L1）和可测量基线（L2）完成；平台级建筑模型是可用骨架（L3）；覆盖率感知与跨建筑鲁棒（L4–L5）是后续工作。
- **关键数字**：UK-DALE H1 attention **10.45 W MAE / Event F1 0.797**（3070，8-epoch，单 seed）；建模覆盖率 **31.3 %**；测试 **133 个**（94 ML + 48 后端，去重）；smoke 21/21。
- **待办**：期中报告还有 **4 个 `[3070-RESULT]` 占位**（都在 3070 上填）；W5–W8 改进计划见 `docs/PLAN_AND_RISKS.md`。

---

## 1. 项目身份与范围

| 项 | 内容 |
|---|---|
| 项目 | Building-Level NILM System（建筑级非侵入式负荷监测） |
| 编号 | FYP-042 |
| 导师 | Prof. Ricardo Brito（澳门科技大学） |
| 团队 | Jin Xinyi、Yang Yifei、U SENGPAN、余升斌 |
| 当前阶段 | 期中（11/30 报告，12/07 口头答辩） |
| 最终目标 | 平台级建筑 NILM 系统：多楼栋/多楼层/多电表，逐表分解 5 类电器，跨建筑泛化，覆盖率/残差可解释 |

### 1.1 范围内（in scope）

- UK-DALE House 1 五类电器分解：fridge / kettle / microwave / dishwasher / washing_machine；
- 跨户（H1→H2）与跨建筑（REDD）评估；
- 负荷识别（分类）：WHITED（40 类）与 PLAID（11 类）；
- 平台级聚合：building total = Σ meters，floor total = Σ meters(floor)；
- 覆盖率与未建模残差报告（每表）；
- ONNX 服务（FastAPI + Vue3 Web + Uni-app H5）。

### 1.2 范围外（out of scope，已写进报告 §2 Change 4）

- **单表整栋分解**（HVAC、照明回路、电梯）：没有公开数据同时提供"整栋总表 + 类别标签"；唯一楼栋级数据 BLOND（9 栋办公楼）超出本周期数据预算；
- 5 类住宅电器本身只覆盖一栋房子平均功率的 31.3 %，放到楼栋尺度覆盖率更低——因此不承诺。

---

## 2. 当前状态（2026-11-29）

### 2.1 能力成熟度

| 级别 | 含义 | 状态 |
|---|---|---|
| L1 | 端到端流水线（原始数据 → ONNX → API → 前端） | ✅ 完成 |
| L2 | 可测量基线（协议、多种子、负面结果） | ✅ 完成 |
| L3 | 平台级建筑模型（多建筑/多表 + 逐表分解 + 跨建筑评估） | 🟡 骨架完成，跨建筑证据不足 |
| L4 | 覆盖率感知（coverage/residual + sum-to-mains） | ❌ 未开始（仅离线算过 31.3 %） |
| L5 | 跨建筑鲁棒（REDD LOBO + H1–H5 + 3 seeds） | ❌ 未开始 |

### 2.2 期中报告

| 项 | 状态 |
|---|---|
| 文件 | `docs/FYP-042Progress Report(3).docx`（36 页 / 250 段 / 12 表 / 4 个 `[3070-RESULT]` 占位） |
| 待填占位 | ① Table 5.1 3-seed 脚注；② §5.3 选点复训数字；③ Appendix A tag；④ Change 4 导师确认 |
| 提交清单 | `docs/CHECKLISTS.md` §一 |
| 3070 执行清单 | `docs/CHECKLISTS.md` §二 |
| 答辩 deck | `docs/FYP-042_Midterm_Defence.pptx`（8 页） |

### 2.3 关键指标（权威数字）

| 实验 | 结果 | 来源 |
|---|---|---|
| UK-DALE H1 attention（8 ep，seed 42） | MAE **10.45 W**，Event F1 **0.797**，State F1 0.762 | `ml/checkpoints/ablation_metrics.json`（3070，commit b75abb4） |
| UK-DALE H1 baseline | MAE 12.45 W，Event F1 0.789，State F1 0.790 | 同上 |
| dilated | MAE 12.99 W | 同上 |
| weighted Huber（attention/baseline） | 11.42 / 13.60 W | 同上 |
| House 2 跨户 | attention 13.97 W / 0.775；baseline 15.06 / 0.814 | `cross_house_house2.json` |
| WHITED（40 类，20 台未见设备） | top-1 44.1 %，top-3 71.8 %，macro-F1 27.0 % | `whited_metrics.json` |
| PLAID（11 类，分组留出） | top-1 61.0 %，top-3 85.3 %，macro-F1 65.0 % | `plaid_metrics.json` |
| 建模覆盖率（UK-DALE H1） | 五类 = 101.8 W / 325.0 W = **31.3 %**，残差 68.7 % | `data/processed/ukdale_house1_channel_usage.json` |
| 3-seed 复核（5070 验证） | attention 宏 MAE 10.47 W（vs 10.45）；同协议 | `ml/checkpoints/seeds_f1/` |
| 5-seed + SWA + 路由（5070） | attention 9.83 W；路由后 9.56 W | `seed_summary_swa5.json` |

> **证据边界**：报告正文只引用 **3070（commit `b75abb4`）** 的数字；5070 的复跑仅作验证，不进报告正文。

### 2.4 系统与质量

| 项 | 状态 |
|---|---|
| API | 38 路径 / 50 操作 / 9 路由模块 |
| 自动化检查 | 21/21（重 seed 后第二次跑；冷启动第一次会缺缓存） |
| 延迟 | 分解概览 ≈ 56 ms（CPU ONNX） |
| 模型服务 | 5 个 ONNX（每电器一个），`model_manifest.json` 逐电器路由，`/readyz` 报告 |
| 测试 | **133 个**（ML 94 + 后端 48，去重） |
| CI | 3 job（ML units / API contract / live smoke），`.github/workflows/ci.yml` |
| 加固（2026-11-29） | 冻结证据 SHA 清单、fail-closed 推理、阈值校准门、版本锁定（lock 文件）、环境记录 |

---

## 3. 时间线（关键决策与转折）

| 日期 | 事件 | 影响 |
|---|---|---|
| 11-19 | 中期计划冻结（`MIDTERM_PLAN_2026-11-19.xlsx`） | 确定 8 章报告结构 |
| 11-25 | 3070 完成 8-epoch 证据（commit `b75abb4`）并交接 | **报告全部数字的来源** |
| 11-26 | 本机（5070）独立环境重建、v2 预处理验证、四库数据就绪 | 开始独立验证 |
| 11-27 | 复现发现：同 seed 三次 MAE 差 15%、ONNX 与 ablation 不同源、baseline 抽签偏差 | 撤回"−16.1 % 可推广"表述；确立协议 v1.1 |
| 11-28 | 确认"建筑级 = 平台级"口径；REDD 测试建筑退化（b6 洗碗机 0%）；覆盖率 31.3 % | 写入报告 §2 Change 4、§5.3、Appendix G |
| 11-29 | 四项加固（C4/C5/A4/C2）+ 四库流水线验证 + 报告 v3 + 工作区清理 + Markdown 精简 | 进入"可提交"状态 |

### 3.1 已撤回/不可引用的结论

| 结论 | 为什么撤回 |
|---|---|
| "attention 比 baseline 提升 16.1 %" | 单 seed + 旧选点规则；3 seeds 同规则只有 +3.3 %（逐电器）/ +2.1 %（总量） |
| "3-seed 10.1 %" | 采样运气；重训后 7.4 % |
| v2 全历史（90 万窗口）结论 | 3/15 次塌缩、同 seed 差 42 个百分点；修复前不可引用 |
| "封装 ONNX 的 10.45 W" | 封装 ONNX 重评 11.52 W，与 ablation 不同源；报告 10.45 来自 ablation 评估集 |

---

## 4. 两台机器的角色（最重要的工作约束）

| 机器 | 角色 | 规则 |
|---|---|---|
| **RTX 3070** | 期中报告数字的唯一来源（commit `b75abb4`） | 报告正文只引用它的结果；剩余 4 个占位在它上面填 |
| **RTX 5070（本机）** | 独立验证 + 平台级改造 + 加固 + 后续实验 | 结果只能作为 verification/附录，不得替换报告数字 |
| **GitHub 团队仓库** | 团队共享交付（main + feat 分支） | 不放进本机验证产物 |
| **GitHub 私人仓库** | 全部工作与证据（`integration/ml-evidence-2026-11-27`） | 镜像工作区 |

---

## 5. 文档地图（AI 阅读顺序）

**先读这 4 个**（按顺序）：

1. `PROJECT_CONTEXT.md`（本文）— 全局认知与当前事实；
2. `AGENTS.md` — 工作规则、命令、不可违反的约束；
3. `PROJECT_PROMPT.md` — 规范化总简报（需求 O1–O7、计划、目标效果、改进、风险、术语）；
4. `docs/PIPELINE_END_TO_END.md` — 系统怎么跑、怎么评、效果如何。

**按需查阅**：

| 想做什么 | 读哪个 |
|---|---|
| 期中报告提交/3070 执行 | `docs/CHECKLISTS.md` |
| 已知问题、改进目标、W5–W8 任务 | `docs/PLAN_AND_RISKS.md` |
| 组员换机器接入 | `docs/TEAM_ONBOARDING.md` |
| 评测协议（选点、指标、双轨） | `NILM/ALGORITHM_PROTOCOL.md` |
| 复现与证据审计 | `NILM/REPRODUCIBILITY_FINDING.md` |
| 跨机器可比性 | `NILM/COMPARABILITY.md` |
| 环境/依赖/测试 | `NILM/ENVIRONMENT.md` |
| 数据规模实验（v2） | `NILM/V2_PIPELINE.md` |
| 需求/计划/目标/改进总览 | `PROJECT_PROMPT.md` |
| 工作历史台账 | `docs/WORK_LEDGER_2026-11-27.md` |
| 本次整理记录 | `docs/CLEANUP_2026-11-29.md` |
| 报告/答辩产物 | `docs/FYP-042Progress Report(3).docx`、`docs/FYP-042_Midterm_Defence.pptx` |
| 归档（不要读，除非查历史） | `archive/`（旧草稿、旧 bundle、临时脚本、DB 备份） |

**规则**：`archive/` 下的文件已废弃，**AI 工具不应读取或引用**；其余文档若与本文冲突，以本文为准。

---

## 6. 数据地图

| 数据 | 路径 | 大小 |
|---|---|---|
| UK-DALE 原始 HDF5 | `NILM/data/raw/ukdale.h5` | 5.9 GB |
| UK-DALE 主实验窗口 | `NILM/data/processed/ukdale_house1_*.h5` + `dataset_manifest.json` | ~0.9 GB |
| UK-DALE v2 全历史 | `NILM/data/processed/ukdale_house1_v2_*.h5` | 0.53 GB |
| REDD 原始 + 跨建筑窗口 | `NILM/data/raw/redd.h5`、`redd_cross_building_*.h5` | 0.4 GB |
| PLAID 分组数据（含 8192 点波形） | `NILM/data/processed/plaid/plaid_2017_grouped.npz` | 26 MB |
| WHITED 原始 FLAC（1339） | `preprocessing/WHITED/DATEN` | 0.3 GB |
| WHITED v2 波形 | `preprocessing/WHITED/whited_processed_data/whited_dataset_v2.npz` | 15 MB |

**数据不入 git**；训练权重 `.pt` 已于 2026-11-29 清理（可重训）。证据 JSON 全部在 `NILM/ml/checkpoints/`。

---

## 7. 冻结与不可动

| 对象 | 校验 |
|---|---|
| `NILM/ml/checkpoints/frozen_manifest.json` 列的 8 个 JSON | `python NILM/scripts/manage_frozen.py --verify` |
| 5 个 shipped ONNX（`NILM/ml/checkpoints/*_attention.onnx`） | 在 `MANIFEST.sha256` 中 |
| 5 个服务 ONNX（`checkpoints/serving/*.onnx`） | `model_manifest.json` 引用 |
| `MANIFEST.sha256`、`VERSION.txt` | 便携包自检 `setup/portable_check.py` |

**规则**：重跑不得覆盖冻结文件；新结果写 `*_retrained_<date>.json`。

---

## 8. 当前待办（按优先级）

| # | 任务 | 在哪 |
|---|---|---|
| 1 | 填报告 4 个占位（3-seed 脚注、选点复训数字、tag、导师确认） | 3070 + 导师 |
| 2 | Word 更新目录页码 → 导出最终 PDF | 有 Word 的机器 |
| 3 | 11/30 WEMUST 提交 + 仓库 PR | 用户 |
| 4 | W5–W8 改进：扩类（覆盖率 ≥60 %）、两段式残差、REDD LOBO、WHITED/PLAID CNN、多表演示 | 组员机器 |
| 5 | 期末：3070 复现新实验、BLOND 调研（future work） | 期末 |

---

## 9. 已知陷阱（AI 与人都要注意）

1. **单 seed 不作结论**：同 seed 重训 MAE 可差 15 %；
2. **固定 8 epoch 是"对比口径"不是"收敛点"**：baseline 12 epoch 还能降 6.4 %；
3. **稀疏电器只看 MAE 会被"预测零"骗**：必须同时看 Event F1 与 ON 比例；
4. **REDD 现有 test=b6 划分退化**：洗碗机/洗衣机在 b6 几乎不用电，跨建筑数字无意义；
5. **封装 ONNX ≠ ablation 证据**：ONNX 重评 11.52 W vs 10.45 W；
6. **heuristic 回退会编造分项**：现已 fail-closed（默认 503），不得用于演示/截图；
7. **冻结文件不可覆盖**，数字必须由脚本生成，禁止手抄。
