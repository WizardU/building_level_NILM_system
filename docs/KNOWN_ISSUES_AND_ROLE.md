# 已知问题清单 & 现有工作定位（KNOWN ISSUES & ROLE）

> 用途：给 W5–W8 改进阶段一份"哪里会踩坑"的登记表，以及"期中这批工作在整个系统里到底是什么"的定义。
> 每条问题都有证据、严重度、触发时机、缓解动作；每项工作都有"保留 / 升级 / 替换 / 退役"的处置。

---

## 第一部分：已知问题登记表

严重度：**B** = 阻塞（不解决后续工作无法进行）｜**H** = 高（会推翻结论或证据）｜**M** = 中（影响效率/可信度）

### A. 测量与协议

| # | 问题 | 证据 | 严重度 | 何时爆发 | 缓解 |
|---|---|---|---|---|---|
| A1 | **选点敏感**：同 seed 重训 MAE 可差 15 % | fridge baseline 18.9 / 22.2 / 22.3 W；本次 18.67 vs 冻结 22.70 | **H** | 任何单次结果被当结论时 | 已注册确定性选点（val MAE + 0.95×F1 下限）+ 3 seeds mean±SD |
| A2 | **固定 8 epoch 低估大模型** | baseline 12 ep 再降 6.4 %，attention 仅 1.7 %；相对优势 +1.3 % → −3.7 % | **H** | 用 8 ep 数字下"谁更好"的结论时 | 双轨（8 可比 / 16 收敛），结论标注轨道 |
| A3 | **单 seed 报告** | 5-seed 均值与单 seed 差 0.5–1.3 W | H | 写报告结论时 | 协议强制 ≥3 seeds |
| A4 | **阈值校准会塌到荒谬值** | REDD washing 校准阈值 4 W（因测试建筑几乎无用电） | **B** | 跨建筑评估、事件 F1 计算 | 校准加下限（≥τi 的 50 %）与"测试集 ON 比例不足则该电器不评"门 |
| A5 | 运行间非确定性（未启用 deterministic） | 同 seed 两个流程差 0.2–4 W | M | 复现核对 | 固定版本 + 3 seeds 平均；需要 bit 级再开 deterministic |

### B. 数据与划分

| # | 问题 | 证据 | 严重度 | 何时爆发 | 缓解 |
|---|---|---|---|---|---|
| B1 | **REDD 测试建筑退化** | b6：洗碗机 ON 0.00 %、洗衣机 0.02 %、无微波炉通道 → EvF1 全 0 | **B** | 任何"跨建筑"结论 | 按电器 LOBO（选有真实用电的楼）；b6 只报 fridge |
| B2 | **REDD 子计量密度差异大** | b1 70.9 % vs b5 5.7 %（主表 641 W 仅 37 W 分路） | H | 覆盖率目标 | 按建筑报 coverage；b5 不做覆盖率承诺 |
| B3 | **WHITED 原始波形路径**（2026-11-29 更正） | `preprocessing/WHITED/DATEN` 有 **1339 个 FLAC（307 MB）**，40 类波形 CNN 可直接做；只是 `data/raw/whited` 这个路径不存在 | 低 | W6 波形 CNN | 用 DATEN 的 FLAC 重算特征/波形；`bootstrap_check.py` 已列为必需路径 |
| B4 | **PLAID 类别少（11 类）** | 报告表格 11 类可评 | M | 分类指标代表性 | 扩展 PLAID 全分组；用原始波形（8192 点，已在 npz 内） |
| B5 | **v2 全历史训练塌缩** | 3/15 run 预测为常数；同 seed 差 42 个百分点 | **B** | 任何用 v2 的结论 | 加权损失 + 塌缩门 + 学习率调整；修复前 v2 结论不可引用 |
| B6 | manifest ON 比例错误 | kettle 0.991 vs 真实 0.006 | M | 任何引用 ON 比例的文档 | 已提供 `fix_positive_ratios.py`；报告数字不受影响 |
| B7 | 原始数据体积/许可 | UK-DALE 5.9 GB、REDD 已停止公开（用镜像）、WHITED 需下载 | M | 复现交接 | 数据卡写明来源/许可/获取方式 |

### C. 产物与证据链

| # | 问题 | 证据 | 严重度 | 何时爆发 | 缓解 |
|---|---|---|---|---|---|
| C1 | **封装 ONNX ≠ ablation 证据** | ONNX 宏 11.52 W vs ablation 10.45 W；4/5 电器差 >0.2 W | **H** | 现场跑模型被对比报告数字 | 3070 上重导出 + `check_onnx_vs_ablation.py` 对账；报告注明"不同抽签" |
| C2 | **环境未固定** | `requirements.txt` 只有下界；3070 的 torch/CUDA 版本未记录 | **H** | 3070 复现 | 固定精确版本 + `ENVIRONMENT_3070.md` |
| C3 | **`6acdea7` 溯源断点** | NILM 快照 commit 在团队仓库不存在 | M | 评审查 commit | 只引用仓库内 commit；或用新 tag |
| C4 | 冻结产物可能被覆盖 | 本次重训曾覆盖 `whited_metrics.json`（已恢复） | **B** | 每次重跑 | 冻结文件只读，重训结果用 `_retrained_日期` 另存（已执行） |
| C5 | heuristic 回退会编造分项 | `inference.py` 用 `agg − fridge − kettle×0.5` 造 dishwasher | **B** | 演示/截图/覆盖率数字 | 禁用或显式标注 `heuristic`，演示只能走 ONNX 路径 |

### D. 系统与部署

| # | 问题 | 证据 | 严重度 | 何时爆发 | 缓解 |
|---|---|---|---|---|---|
| D1 | **覆盖率/残差未进系统** | 只有 `energy.coverage()`（数据完整性），非建模覆盖率 | H | 建筑级主张 | W5 加 `/meters/{id}/coverage` + 前端展示 |
| D2 | **单楼栋单表演示** | `seed.py` 只有 1 building / 1 floor / 1 meter | H | 楼栋级演示/截图 | W6 造 3 层 × ≥3 表演示数据 |
| D3 | 实时接入只有 replay | Modbus/MQTT 适配器未接服务 | M | "实时系统"主张 | W7 接一条真通路 |
| D4 | API 检查依赖数据新鲜度 | 当前 20/21（`result series` 失败，演示库过期） | M | 提交前检查 | 演示前重新 seed；或把检查改为自动 seed |
| D5 | 独立事件检测缺位 | 只有后处理（hysteresis/dwell），无独立检测模块 | M | 五段式方法论完整性 | W6 加 CUSUM/滞后检测模块并在 H2 上评估 |
| D6 | Redis/PostgreSQL 未实现 | 中期仅 SQLite | 低 | 报告已作为 Change 3 | 按计划 W7 |

### E. 交付与计划

| # | 问题 | 证据 | 严重度 | 何时爆发 | 缓解 |
|---|---|---|---|---|---|
| E1 | 报告 6 处 `[3070-RESULT]` 占位 | `(3).docx` 内可搜索 | **B** | 11/30 提交 | 按 `CHECKLIST_3070_MIDTERM.md` 跑 3070 后替换 |
| E2 | 报告仍有 2 处结论需复核 | ONNX 数量表述、baseline 12.45 的抽签效应 | H | 答辩追问 | 3070 复核后更新 |
| E3 | 时间预算紧 | 11/30 交报告，改进工作不能拖 | **B** | 现在到 W5 | 报告优先；改进从 W5 开始 |

---

## 第二部分：现有工作在整个系统中的作用

### 2.1 能力阶梯（系统成熟度）

| 级别 | 含义 | 当前 | 证据 |
|---|---|---|---|
| **L0** | 有模型能跑 | — | — |
| **L1** | 端到端流水线（原始数据 → 窗口 → 训练 → ONNX → API → 前端） | ✅ **已达到** | 四库流水线验证、`/readyz`、21 项检查 |
| **L2** | 可测量的基线（协议、指标、多种子、负面结果分析） | ✅ **已达到** | `ALGORITHM_PROTOCOL`、5-seed、§5.3 负面结果 |
| **L3** | 平台级建筑 NILM（多建筑/楼层/表数据模型 + 逐表分解 + 跨建筑评估） | 🟡 **骨架已达到，证据不足** | 数据模型与 API 有；跨建筑证据只有 fridge |
| **L4** | 覆盖率感知（coverage/residual 一等公民 + sum-to-mains） | ❌ **未达到** | 覆盖率只在离线算过（31.5 %） |
| **L5** | 跨建筑鲁棒（LOBO + 多户 H1–H5 + 3 seeds 稳定） | ❌ **未达到** | REDD 划分退化、House 2 attention 退化 |
| **L6** | 可部署（实时接入、多租户、边缘基准、运维） | 🟡 **部分** | compose/ONNX CPU 有；MQTT/Redis/多表缺 |

> 一句话：**现在是 L2 完成、L3 骨架完成、L4/L5 未开始**。W5–W8 的任务就是 L3 证据 → L4 → L5。

### 2.2 逐项工作的定位与处置

| 现有工作 | 在系统中的作用 | 处置 |
|---|---|---|
| UK-DALE H1 8-epoch 三个模型（10.45 / 12.45 / 12.99 W） | **精度锚点**：后续所有改动的对照基线 | **保留**（作为"V1 基线"），不再改动 |
| 协议 v1.1（确定性选点、双轨、塌缩门、3 seeds） | **测量标准**：让所有新实验可比 | **保留并执行** |
| 5-seed + SWA + 路由（9.83 / 9.56 W） | **优化上界**：说明"同一模型只靠训练技巧能到哪" | 保留为附录证据，不作主结论 |
| House 2 跨户结果（attention 退化） | **负向地图**：指出"更大模型不等于更好泛化" | **保留为负面结果**，W6 做域适应对照 |
| REDD 跨建筑（仅 fridge 可评） | **划分缺陷的证词**：证明现有划分不可用 | **退役该划分**，W5 换 LOBO |
| PLAID / WHITED 分类（61.0 / 44.1 %） | **第二任务头**：证明系统不只做分解 | 保留，W6 用波形 CNN 升级 |
| 物理/架构（ONNX、manifest、FastAPI、Vue、H5、compose） | **系统底座**：后续所有功能挂在这上面 | **保留**，W5–W7 增量扩展（coverage、多表、MQTT） |
| 后处理（hysteresis/dwell/PR 曲线） | **事件层基础**：Event F1 与告警的来源 | 保留，W6 与独立事件检测合并 |
| 测试与 CI（88 + 79 通过，3 job） | **回归保障**：改模型/改接口时不破坏系统 | 保留，新增覆盖率测试 |
| v2 全历史实验（塌缩） | **数据规模实验的负面结果** | 保留为附录；修复后 W6 重跑 |
| 证据链（bundle、tag、ledger、audit、comparability） | **可复现性基础设施** | 保留，每阶段更新 |

### 2.3 该怎么对外定义这批工作（报告/答辩口径）

> **"期中工作完成了三件事：**
> **① 把一条从原始 HDF5 到楼栋看板的端到端流水线跑通（L1）；**
> **② 建立了可复现的测量协议，给出单户分解的基线（L2，MAE 10–12 W / Event F1 0.79）并诚实记录了负面结果；**
> **③ 搭好了平台级建筑 NILM 的数据模型与接口骨架（L3 骨架）。**
> **它还不是一个精度达标的系统：跨建筑证据、覆盖率感知、多表演示是 W5–W8 的任务。"**

**不要声称**：整体准确率、跨建筑可用、单表整栋分解、覆盖率已实现。

### 2.4 下一阶段的进入条件（Exit criteria）

进入 W5 前必须满足：

- [ ] 3070 的 6 个 `[3070-RESULT]` 填完，报告可提交；
- [ ] 冻结产物只读（`whited/plaid_metrics.json` 已恢复，ONNX 待 3070 重导出对账）；
- [ ] 协议 v1.1 写入报告附录，选点规则不再变；
- [ ] REDD LOBO 切分脚本就绪（`redd_lobo` 预处理器）；
- [ ] coverage/residual 定义写进协议并实现 API 雏形；
- [ ] 原始数据可用性确认：PLAID 波形 ✅、WHITED 26 类窗口 ✅、40 类原始 ⚠️ 需下载。

---

## 第三部分：问题与改进任务的映射

| 改进任务 | 依赖解决哪些已知问题 |
|---|---|
| R1 扩类（覆盖率） | A1/A2/A3（协议稳定后才可比）、D1（覆盖率先进系统） |
| R2 两段式残差 | D1、C5（禁止 heuristic 混淆） |
| R3 sum-to-mains | D1、A4（阈值校准门） |
| R4 平台级多表 | D2、D1 |
| REDD LOBO | B1/B2、A4 |
| WHITED 波形 CNN | B3（原始 FLAC 在 preprocessing/WHITED/DATEN）、A3 |
| PLAID 波形 CNN | B4、B3 无关 |
| v2 数据规模实验 | B5、A5 |
| 跨户泛化 | A1/A2、House 2 负结果 |

---

## 第四部分：已解决（2026-11-29 本机加固）

| # | 原问题 | 处理 | 验证 |
|---|---|---|---|
| **C4** | 冻结产物可能被覆盖 | `scripts/manage_frozen.py --write/--verify` + `ml/checkpoints/frozen_manifest.json`（8 个文件 SHA-256）+ CI 测试 | `--verify` → all 8 intact；`tests/test_frozen_manifest.py` 通过 |
| **C5** | heuristic 编造分项 | `ALLOW_HEURISTIC` 默认 false；无模型时 `backend=unavailable`、`/readyz`/disaggregation 返回 503；heuristic 仅在显式 opt-in 时可用 | `tests/test_inference_fail_closed.py`（3 个用例）通过 |
| **A4** | 阈值校准塌陷 | `calibrate_threshold`：阳性率 <1 % 不校准；阈值下限 0.5×默认值；`evaluate_all` 新增 `on_ratio`/`evaluable`，`seed_summary` 剔除不可评行 | `tests/test_calibration_guard.py`（6 个用例）通过 |
| **C2** | 环境未固定 | `ml/requirements.lock.txt` + `backend/requirements.lock.txt` 精确版本；`scripts/record_env.py --label`；`docs/evidence/environment_5070.json` | 已生成；3070 待运行同命令 |

**测试基线更新**：ML 环境 **83 passed**、Backend 环境 **48 passed**（含新增的 12 个用例）。

### 对 C1 的新结论（权重保留）

3070 的 `.pt` 仍在 → C1 从"重训 + 导出"降级为"**仅重导出 + 对账**"：
`python -m export.export_onnx --all` 后跑 `scripts/check_onnx_vs_ablation.py`，
期望每个电器 |onnx − ablation| < 0.2 W；若仍差 2 W 级，说明 3070 的导出权重与
ablation 不是同一批，此时才需要重训。

---

## 第五部分：多人协作（2026-11-29）

后续改进会分散到组员的多台机器执行，接入规范见 **`docs/TEAM_ONBOARDING.md`**，要点：

1. **每台机器三步准备**：clone 分支 → `pip install -r *.lock.txt` → `bootstrap_check.py --record-env --label <机器名>`；
2. **数据只拷不重做**：UK-DALE/REDD 窗口与 WHITED/PLAID 波形合计约 3 GB（原始 h5 另 6.3 GB），按任务取；
3. **每个结果带四元标签**：protocol / data / commit / machine；
4. **冻结文件只读**、单 seed 不作结论、数字必须脚本生成；
5. **任务按工作流拆**：扩类与覆盖（W-A）、残差与约束（W-B）、REDD LOBO（W-C）、v2 规模（W-D）、覆盖率与多表（W-E）、波形 CNN（W-F）、事件检测（W-G）、3070 收尾（W-H）。


