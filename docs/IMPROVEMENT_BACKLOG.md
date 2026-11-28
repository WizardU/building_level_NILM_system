# 改进目标清单（RESIDUAL & CROSS-DATASET BACKLOG）

> 来源：2026-11-29 对四个数据集的实际测量（UK-DALE H1 逐通道重算、REDD 逐建筑重算、
> WHITED/PLAID 逐类指标复核）。每条都给出**数据依据、动作、预期收益、验收标准、周次**。
> 与报告 §6.1 Table 6.1 的 W5–W8 一致。

---

## 一、四库共同的头号问题：建模覆盖率（coverage）

**定义**：`coverage = Σ(已建模电器功率估计) / 主表功率`，`residual = 1 − coverage`。
**当前实测**：

| 数据集 / 建筑 | 主表均值 | 已计量分路合计 | 目标类覆盖 | 结论 |
|---|---:|---:|---:|---|
| UK-DALE H1 | 352.6 W | 597.1 W*（含重复主表通道） | **31.5 %** | 54 % 的残差是"已计量但没建类" |
| REDD b1 | 383 W | 271 W（70.9 %） | **34.2 %** | 子计量最丰富，最值得扩类 |
| REDD b2 | 230 W | 60 W（26.1 %） | 18.4 % | 中等 |
| REDD b3 | 445 W | 158 W（35.5 %） | 12.7 % | 中等 |
| REDD b4 | 351 W | 134 W（38.1 %） | 2.1 % | 无冰箱 |
| REDD b5 | 641 W | **37 W（5.7 %）** | 1.2 % | **子计量几乎缺失，扩类无意义** |
| REDD b6 | 476 W | 247 W（51.9 %） | 10.2 % | 有 AC/照明，无洗碗机/洗衣机 |

\* UK-DALE H1 的 54 路里 meter54 是整户参考表，重复计入主表，需排除后才是真实分路和。

### 改进动作（按性价比排序）

| # | 动作 | 具体做法 | 预期收益 | 验收 | 周次 |
|---|---|---|---|---|---|
| R1 | **扩类** | 新增 照明（回路级）、计算/网络、影音 三类；UK-DALE 后两类可合并为"electronics" | UK-DALE H1 覆盖 31.5 % → **≥60 %**；REDD b1 34.2 % → **≈75 %** | 每类 MAE/Event F1 + coverage 表 | W5 |
| R2 | **两段式残差** | 第一段 always-on 基线（夜间下包络/分位数回归）；第二段对残差再训一个模型 | 覆盖率再 +5–10 %，残差可分类 | 残差模块与主模型组合后 coverage 提升 ≥5 个百分点 | W6 |
| R3 | **sum-to-mains 约束** | 输出分项占比再乘主表，或损失加 `Σŷ ≤ mains` 惩罚 | 消除"分项和 > 总表"；残差天然可解释 | 全测试集 Σŷ/mains ≤ 1.0，且 MAE 退化 < 2 % | W6 |
| R4 | **平台级多表** | 每层/每户一块表；楼栋 = Σ表；残差按表报告 | 单表残差成为局部问题 | 演示 3 层 × ≥3 表，楼栋总 = Σ表（误差 <1 %） | W6 |
| R5 | **报告口径** | coverage/residual 进 API 与前端；给"已建模 vs 未建模"图 | 评审无法质疑残差去向 | `/meters/{id}/coverage` 返回数字；看板显示 | W5 |

### 不要做的事

- ❌ 强行拟合残差到 0（把噪声当负荷，MAE 变好但 Event F1 崩）；
- ❌ 用 heuristic 编造分项（后端 `inference.py` 的 `residual = agg − fridge − kettle×0.5` 必须禁用或标注 `heuristic`）；
- ❌ 对 REDD b5 这类"子计量 5.7 %"的建筑承诺覆盖率——数据里就没有。

---

## 二、各库的具体问题与改进

### UK-DALE（主分解库）

| 问题 | 数据依据 | 改进动作 | 预期 | 周次 |
|---|---|---|---|---|
| 残差 68.5 % | 照明 13.8 %、计算/网络 18.3 %、影音 6.8 % 未建类 | R1 扩类 | 覆盖 ≥60 % | W5 |
| 跨户退化 | House 2：attention 13.97 W / EvF1 0.775 **劣于** baseline 15.06 / 0.814 | 跨户微调 / 域适应 / 多户联合训练 | House 2 EvF1 不低于同户 baseline | W6 |
| 选点敏感 | 同 seed 三次 18.9 / 22.2 / 22.3 W | 已定确定性选点（val MAE + F1 floor）+ 3 seeds | 报告 mean±SD | W5 |
| v2 全历史塌缩 | 3/15 run 预测为常数 | 加权损失 + 塌缩门 + 学习率调整 | 塌缩 0/15 | W6 |

### REDD（跨建筑库）

| 问题 | 数据依据 | 改进动作 | 预期 | 周次 |
|---|---|---|---|---|
| 测试划分退化 | b6 洗碗机 ON 0.00 %、洗衣机 0.02 % | 按电器 LOBO（选有真实用电的楼） | 每电器可评 | W5 |
| 子计量密度差异大 | b1 70.9 % vs b5 5.7 % | coverage 按建筑分别报告；b5 只做精度不做覆盖承诺 | 报告诚实 | W5 |
| 类目是"回路"不是"电器" | lighting / kitchen_outlets / outlets_unknown / subpanel | 按回路级类别建模（与 UK-DALE 照明同类） | b1 覆盖 ≈75 % | W6 |
| 事件极稀疏 | microwave ON 仅 0.19–1.13 % | 最小持续时间约束 + 事件匹配容差按电器调整 | Event F1 可评 | W6 |

### WHITED（电器识别库）

| 问题 | 数据依据 | 改进动作 | 预期 | 周次 |
|---|---|---|---|---|
| 18 个测试类里 **9 类 F1 = 0** | CFL、Charger、CoffeeMachine、DrillingMachine、FlatIron、Iron、Laptop、Microwave 等 | ① 原始波形 1D-CNN（44.1 kHz V-I 窗）② 类平衡/最小支持过滤 ③ 相似类合并（Iron/FlatIron、Kettle/CoffeeMachine） | top-1 44.1 % → ≥60 %；top-3 ≥85 % | W6 |
| 手工特征瓶颈 | 19 维汇总特征丢失瞬态谐波 | 端到端波形模型（原始 FLAC 在 preprocessing/WHITED/DATEN，1339 个，可直接用） | 同上 | W6 |
| 类别不均衡 | Charger 70 条 vs 多数类 10 条 | class_weight + 分层采样 | macro-F1 27 % → ≥45 % | W6 |

### PLAID（负荷识别库）

| 问题 | 数据依据 | 改进动作 | 预期 | 周次 |
|---|---|---|---|---|
| 弱类集中 | Heater 0.21 / Hairdryer 0.43 / Air Conditioner 0.45 / Fan 0.52 / Fridge 0.52 | 原始波形 CNN（替代 527 维均值特征）+ 分组增强 | macro-F1 0.65 → ≥0.75 | W6 |
| 类别少 | 11 类 | 扩展 PLAID 全部分组（12 类型），保持零泄漏 | 类别更多、可比 | W7 |
| 与 WHITED 协议不同 | 分组 vs 设备留出 | 统一"物理设备/组零泄漏"协议 | 两库可比 | W6 |

---

## 三、与报告和协议的对齐

| 文档 | 需要同步的内容 |
|---|---|
| 报告 (3).docx **Table 6.1 W5/W6** | 加入 R1–R5 的覆盖率目标；W6 加入两段式残差与 WHITED CNN |
| 报告 **§2 Change 4 Follow-up** | 明确"扩类使覆盖率 31.5 % → ≥60 %"作为 W5 交付 |
| 报告 **Appendix G** | 补充 REDD 子计量密度差异（b1 70.9 % vs b5 5.7 %）作为"按建筑报告 coverage"的依据 |
| `ALGORITHM_PROTOCOL.md` | 增加 coverage/residual 的定义与验收门 |
| `BUILDING_LEVEL_NILM_PLAYBOOK.md` | 阶段 3 的 T3.3 增加扩类与两段式残差任务 |

---

## 四、验收标准（可测）

| 指标 | 当前 | W5 目标 | W8 目标 |
|---|---:|---:|---:|
| UK-DALE H1 coverage | 31.5 % | ≥60 % | ≥70 % |
| REDD b1 coverage | 34.2 % | ≥60 % | ≥75 % |
| 分项和 ≤ 主表（sum-to-mains） | 未约束 | 全测试集成立 | 全测试集成立 |
| WHITED top-1 / top-3 | 44.1 % / 71.8 % | — | ≥60 % / ≥85 % |
| PLAID macro-F1 | 0.65 | — | ≥0.75 |
| 报告里的 residual | 未单列 | API + 看板可见 | 论文级残差分解图 |

---

## 五、数据文件（本文数字的来源）

| 文件 | 内容 |
|---|---|
| `data/processed/ukdale_house1_channel_usage.json` | H1 54 路通道在 6 s 网格上的均值/占比/累计 |
| `data/processed/redd_building_usage.json` | REDD 六栋建筑的主表/分路/目标覆盖/电器清单 |
| `ml/checkpoints/whited_metrics.json` | WHITED 每类 F1、混淆对 |
| `ml/checkpoints/plaid_metrics.json` | PLAID 每类 F1（val/test） |

复算命令：

```powershell
cd NILM\ml
.venv\Scripts\python.exe ..\scripts\ukdale_channel_usage.py
.venv\Scripts\python.exe ..\scripts\redd_channel_usage.py
```

---

## 六、状态更新（2026-11-29）

R1–R5 尚未开始，但**测量与证据基础设施已加固**，后续实验可直接受益：

- A4 校准门/可评估门已实现（REDD 类退化不会再产生"4 W 阈值"的假指标）；
- C4 冻结清单 + C5 fail-closed 已实现；
- C2 版本固定（lock 文件）与 `record_env.py` 已就绪；
- 新测试：ML 83 passed / Backend 48 passed。

