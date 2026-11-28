# NILM 工作总账（2026-11-27）

> 目的：把四个来源的事实对齐，给出"每个东西在哪、哪个是权威、哪些是旧的、还有哪些矛盾没解决"。
> 后续所有讨论以此为准；与我此前口头结论冲突的地方，以本文档的"证据"列为主。

---

## 0. 先给结论：你现在有 5 个版本，只有 1 个是权威工作副本

| # | 来源 | 时间 | 内容 | 角色 |
|---|---|---|---|---|
| S1 | `D:\desktop\CS\毕业设计\building_level_NILM_system` | 2026-10-29 | 早期代码副本，`ml/checkpoints` 只有 JSON，无 tests/CI | **最旧**，只作历史 |
| S2 | `https://github.com/WizardU/building_level_NILM_system` | 2026-11-25 03:59 | 完整工程 + HANDOFF 文档，`handoff/usp-engineering-midterm` 已合并 | **旧的权威快照**（中期交接） |
| S3 | `D:\desktop\CS\NILM_Portable_2026-11-25\NILM` | 打包 11-25 14:45，本机改到 11-27 | S2 的快照（NILM 提交 `6acdea7`）+ 本机全部新增工作 | **当前唯一权威工作副本** |
| S4 | `fyp-2026-042` 远端 `origin/main` | 2026-11-27（`46c5ac5`） | 只剩 `web/ preprocessing/ proposal/ draft/ final/` | **不完整**：`backend/ ml/ mobile/` 被 revert 掉了 |
| S5 | `fyp-2026-042` 本地 `NILM_course/main` | 11-27 本地 17 个提交 | 全部代码 + 本机新增 + tests/CI | **完整但未推送**，且与远端分叉 |

**版本锚点**来自 `VERSION.txt`（包根，此前未被引用）：

```
package name : NILM_Portable_2026-11-25      built at : 2026-11-25 14:45:11
NILM tag     : post-midterm-freeze-2026-11-25   NILM commit : 6acdea7
course tag   : integration-2026-11-25        course commit: 7c77354
included : NILM/ 源码 + data/processed + ml/checkpoints（5 个 attention ONNX + JSON + WHITED RF）
           + nilm.db + NILM_course(.git) + docs/ + setup/
excluded : data/raw、NILM/.git、.venv、node_modules、.tools、*.pt 权重、
           **baseline/dilated ONNX**、report_build 视频与派生 npz
```

这一行 `excluded: *.pt 权重、baseline/dilated ONNX` **就是"10 个 ONNX 只剩 5 个"的最终答案**——打包时被有意排除，不是丢失。

---

## 1. 各来源里有什么 / 没有什么

| 内容 | S1 毕业设计 | S2 WizardU | S3 便携包 NILM | S4 origin/main | S5 本地 repo |
|---|---|---|---|---|---|
| backend/ | ✅ | ✅ | ✅ | ❌ | ✅ |
| ml/（训练/评测/导出/推理） | ✅ | ✅ | ✅ + 新增 | ❌ | ✅ + 新增 |
| mobile/ | ✅ | ✅ | ✅ | ❌ | ✅ |
| web/ | ✅ | ✅ | ✅ | ✅ | ✅ |
| adapters/（replay、modbus_mqtt） | ✅ | ✅ | ✅ | ❌ | ✅ |
| preprocessing/（v2 脚本） | ❌ | ❌ | 在工作区根目录 | ✅ | ❌ |
| tests/ + pytest.ini | ❌ | ❌ | ✅（本次新增） | ❌ | ✅（本次提交） |
| .github/workflows/ci.yml | ❌ | ❌ | ✅ | 空目录 | ✅ |
| HANDOFF 文档 | ❌ | ✅（8 份） | ✅（10 份，含本次 2 份） | ❌ | ✅（旧版 8 份） |
| ml/checkpoints ONNX | ❌ | ❌（gitignore） | 5 个 attention | ❌ | ❌ |
| ml/checkpoints .pt | ❌ | ❌ | ❌ | ❌ | ❌ |
| data/processed（UK-DALE 包内） | ❌ | ❌ | ✅ | ❌ | ❌ |
| data/processed（REDD 跨楼） | ❌ | ❌ | ✅ 11 个 h5 + `redd_dataset_manifest.json` | ❌ | ❌ |
| data/raw（原始数据集） | ❌ | ❌ | ✅ 本机下载后已有 ukdale.h5 5.9 GB、redd.h5 0.37 GB、plaid/ | ❌ | ❌ |
| 报告 docx/pdf | ❌ | ❌ | 在工作区 docs/ | ❌ | ❌ |

> 注：S3 的 `preprocessing/`、`docs/` 位于**工作区根目录**（`NILM_Portable_2026-11-25\preprocessing`、`...\docs`），不在 `NILM/` 子目录里——这是打包时的布局，容易被误认为缺失。

---

## 2. 产物的权威来源清单

| 产物 | 权威位置 | 其它副本 | 说明 |
|---|---|---|---|
| 服务中的模型 | `NILM/ml/checkpoints/serving/*.onnx` + `model_manifest.json` | 无 | 5 个，逐电器路由 |
| 冻结的原始 ONNX | `NILM/ml/checkpoints/*_attention.onnx`（5 个） | 无 | baseline ONNX 未随包 |
| 模型元数据 | `NILM/ml/checkpoints/*.json`（36 个） | WizardU 23 个 | 包内含本次新增（seed_runs、manifest 等） |
| 训练/评测代码 | `NILM/ml/` | S2 旧版、S5 同步版 | 以 S3/S5 为准 |
| 后端代码 | `NILM/backend/` | S2 旧版、S5 同步版 | 以 S3/S5 为准 |
| 预处理 v2 脚本 | 工作区 `preprocessing/` | **S4 `origin/main:preprocessing/`（另一修订）** | 两份不同，见 §4 |
| 数据集 | `NILM/data/processed`（UK-DALE 包内 + **REDD 跨楼 11 个 h5** + PLAID grouped npz + replay）、`NILM/data/raw`（本机下载：ukdale.h5/redd.h5/plaid） | 无 | 工作区根的 `plaid_processed_data/` 是**空目录**，忽略 |
| 期中报告 | 工作区 `docs/FYP-042Progress Report(2).docx`（11-26 19:59） | `(1).docx`、`(USP-8epoch).docx` | **(2) 为最新** |
| 答辩/对外材料 | 工作区 `docs/`（deck、brief、review response） | 无 | 不在任何仓库里 |
| 项目管理文档 | `NILM/*.md`（20 份）+ `NILM/HANDOFF/`（10 份） | S2 的 7 份 | S3 更全 |

---

## 3. 仓库状态与推送方案（已按"成果进分支"执行）

### R1 — 远端 main 没有 backend / ml / mobile，这是**有意的分支策略**，不是事故

`origin/main` 顶层只有 `.github .gitignore README.md draft final preprocessing proposal web`。
`b4f101c Revert "Merge pull request #1 … feat/backend-mobile"` 是**主动 revert**：backend/mobile 的成果保留在 `feat/backend-mobile` 分支，不直接进 main。因此这不是"丢失"，而是"main 只保留课程交付面"。

> 影响仍然存在：从 GitHub 拉 main 的人拿不到可运行的后端与模型；需要同时说明"完整工程在分支"。

### R2 — 本地与远端已分叉（本地 9 / 远端 6，分叉点 `b4f101c`）

- 本地独有：`b75abb4`（USP 中期 ML/8-epoch 证据）、`e3e963b`（重新应用 backend-mobile 合并）、三次合并（web-frontend / data-preprocessing / ml-midterm）、`7c77354`、`cf553ac`、`48e96c2`、`e3fecbf`
- 远端独有：v2 预处理脚本 2 次、README 2 次、PR #3/#4 各 1 次
- **已处理**：本地新建分支 `integration/ml-evidence-2026-11-27` 并 `merge origin/main`（干净合并，v2 脚本以 `_v2` 重命名进入 `preprocessing/`）。

### R3 — 成果已全部进入分支，等待推送

分支 `integration/ml-evidence-2026-11-27` 当前内容：

| 提交 | 内容 |
|---|---|
| `64d2bd1` | Merge `origin/main`（带入 v2 预处理脚本、web、README） |
| `e3fecbf` | 3-epoch 更正 + `COMPARABILITY.md` |
| `48e96c2` | 证据边界（3070 = 报告来源 / 5070 = 验证） |
| `cf553ac` | 本机 ML 能力（选点/SWA/种子矩阵/manifest 路由/v2 导入） |
| `d971400` | **证据包**：68 个文件（5-seed 与 sweep 的 `seed_runs`/`seed_summary`、`model_manifest.json`、`v2_vs_package.md`、`postprocess_serving/*`、`plaid_metrics.json`、本总账、报告 (2).docx/pdf 入 `draft/`） |

配套保护：仓库 `.gitignore` 已追加 `ml/checkpoints/**/*.onnx|*.pt|*.joblib|*.npz`、`data/`、`*.h5`，防止二进制入库。

### 推送受阻的原因（2026-11-27 20:50 实测）

- `git fetch` 在 20:35 仍成功；
- 20:45 之后 `push --dry-run` 报 `Recv failure: Connection was reset`；
- 20:50 `ls-remote` 也报 `Failed to connect to github.com port 443`。
→ **当前是网络层不通，不是凭据问题**。恢复网络后执行：

```powershell
cd D:\desktop\CS\NILM_Portable_2026-11-25\NILM_course
git push -u origin integration/ml-evidence-2026-11-27
```

若目标机器无网络或需转交，用已生成的离线包：

```
D:\desktop\CS\NILM_Portable_2026-11-25\NILM_course_ml-evidence_2026-11-27.bundle   (4.25 MB)
# 在另一台机器：
git clone NILM_course_ml-evidence_2026-11-27.bundle NILM_course
cd NILM_course && git remote set-url origin https://github.com/MUST-BIT-BEIE-FYP-2026/fyp-2026-042.git
git push origin integration/ml-evidence-2026-11-27
```

---

## 4. 我此前结论中的矛盾：逐条给证据与定论

| # | 我此前的说法 | 证据 | 定论 |
|---|---|---|---|
| C1 | "只有 5 个 ONNX，报告的 10 个是错的" | `VERSION.txt` 明确 `excluded: baseline/dilated ONNX`；`ml/checkpoints/README.md` 写 attention 5 个部署 + baseline 5 个仅对照 | **报告没错**：训练/导出过 10 个；包里按设计只带 5 个。报告需改的只是 "serve" 措辞 |
| C2 | "16.1% 必须撤回" | 3070 单 seed 实测 10.45 vs 12.45 W；本机同协议 3 seeds 为 +3.3% | **数字成立**（3070 实测），**不可一般化**；已改为"验证说明" |
| C3 | "官方是 3-epoch"（引用 `ml/checkpoints/README.md`） | 该行已过期；报告 `(2).docx` 写 8-epoch；`HANDOFF/REPORT_CORRECTION.md` 早已要求替换 | **官方是 8-epoch**；该行已修正 |
| C4 | "两台机器不能比较" | baseline 22.610 → 22.684（+0.07 W） | **可以比较**；不可比的是选点/seed/数据/宽度不同的实验（见 `COMPARABILITY.md`） |
| C5 | "10.1% 是 3-seed 结论" | 同 3 seed 重训只有 7.4% | 10.1% 是抽样结果，**不可引用** |
| C6 | "v2 结果可用" | 3/15 次塌缩为常数；同 seed 复跑差 42 个百分点 | **不可引用**，待加权损失重跑 |
| C7 | "NILM_course 领先 14 个提交" | fetch 后为 9 本地 / 6 远端 | 之前的"领先数"是相对**过期**的 origin 引用，实际已分叉 |
| C8 | "远端仓库是权威" | origin/main 缺 backend/ml/mobile | **远端目前不完整**；本地 S5 更完整，但它也未推送 |
| C9 | "v2 脚本只在本地" | `origin/main:preprocessing/` 已有 4 个 v2 脚本 | 远端有，但**与本地版本不同**（远端无 UTF-8 guard；本地多该修复） |
| C10 | "REDD 未做预处理" | `data/processed/redd_cross_building_*.h5` 共 11 个（dishwasher/fridge/washing 各 3 split，microwave 缺 test）+ `redd_dataset_manifest.json`（跨楼分割） | **REDD 已预处理，只是未训练/未评测**；报告 §4.3 的表述是准确的 |
| C11 | "包内没有原始数据" | `VERSION.txt` 写 excluded，但本机已下载：`ukdale.h5` 5.9 GB、`redd.h5` 0.37 GB、`plaid/` | 原始数据**现在有**（本机下载），但不在包的设计范围内，也不在任何仓库 |

---

## 5. 未解决、需要人确认的 7 件事

| # | 事项 | 为什么要确认 | 建议找谁 |
|---|---|---|---|
| Q1 | `origin/main` 的 revert 是否有意？ | 若无意，需恢复 backend/ml/mobile | 提交 revert 的人（U SENGPAN？） |
| Q2 | 远端 v2 脚本与本地 v2 脚本以哪份为准？ | 两份修订不同（UTF-8 guard、int64 修法） | Jin Xinyi |
| Q3 | v2 预处理是否要进 `NILM/` 主树？ | 目前它只在工作区根目录与远端 preprocessing/ | 全组 |
| Q4 | 期中报告是否只加验证脚注（不改 3070 数字）？ | 决定是否出 `(3).docx` | 导师 + 全组 |
| Q5 | "楼栋级"= 平台级聚合 还是 单表整栋？ | 决定是否引入 BLOND、是否改论文范围 | 导师 |
| Q6 | O5 的 ≥10% 如何处理？ | 改口径 / 加权损失重跑 / 改效率主张 | 导师 + Yang |
| Q7 | PLAID/WHITED 是否需要服务化？ | 决定前后端是否新增识别端点与页面 | 全组 |

---

## 6. 本机这台电脑上新增的全部工作（归属 S3/S5）

> 只列"这台电脑做的"，3070 的期中产物不在此列。

### 6.1 代码（新增/修改）

| 文件 | 作用 | 目标 |
|---|---|---|
| `ml/train/train_one.py` | 确定性选点 `select_on`、Event-F1 下限、`swa_k`、`width` | O3/O5 |
| `ml/train/train_seeds.py` | 种子矩阵、`--data-manifest`、塌缩检测 | O5 |
| `ml/eval/seed_summary.py` | mean±SD + 配对 bootstrap，自动剔除塌缩 | O5 |
| `ml/eval/compare_batches.py` | 两组实验对照 + 8%/6% 决策规则 | O5 |
| `ml/eval/postprocess.py`、`postprocess_report.py` | 事件后处理库 + PR 曲线 + 召回下限 | O5/O6 |
| `ml/eval/evaluate.py` | `predict_split(manifest_path=…)` 修复"用错数据集评估" | O5 |
| `ml/export/build_manifest.py` | 逐电器导出 ONNX + SHA-256 + 阈值 → `model_manifest.json` | O6 |
| `ml/export/attach_postprocess.py` | 把后处理证据挂到 manifest（apply=false） | O6 |
| `ml/inference/engine.py` | manifest 驱动加载、缺失回退 | O6 |
| `backend/app/services/inference.py` | `/readyz` 上报逐电器模型/seed/阈值 | O6 |
| `ml/preprocess/import_v2.py` | v2 npz → 项目 HDF5 + manifest | O1 |
| `ml/train/train_plaid.py` | PLAID 分类器（61.0% top-1） | O5 |
| `models/seq2point.py` | attention `width` 倍率（默认 1，不改变已发布模型） | O3 |
| `tests/`（8 模块）+ `pytest.ini` + `.github/workflows/ci.yml` | 回归保障（后端 88 / ML 79） | 支撑 O6/O7 |

### 6.2 数据与产物

| 产物 | 位置 | 说明 |
|---|---|---|
| v2 全历史 UK-DALE（5 电器） | `NILM/data/processed/ukdale_house1_v2_*.h5` | 463 万窗口，2.69 GB |
| v2 manifest | `NILM/data/processed/dataset_manifest_ukdale_house1_v2.json` | train-only 统计 |
| 5-seed 结果 | `ml/checkpoints/seeds_swa5/` + `seed_summary_swa5.json` | 包内数据，8 epoch |
| 容器对照（width 2/3） | `seeds_v2_w2/`、`seeds_v2_w3/` | 塌缩 + 不可复现，**不可引用** |
| 服务清单 | `ml/checkpoints/model_manifest.json` | fridge→baseline，其余→attention |
| 后处理复评 | `postprocess_serving/` | macro Event F1 0.828→0.847（未启用） |

### 6.3 文档与材料

`REPRODUCIBILITY_FINDING.md`（§1–§11）、`CORRECTION_16P1.md`（验证说明）、`COMPARABILITY.md`（可比性）、`V2_PIPELINE.md`（跑动手册）、`TESTING.md`、`ENVIRONMENT.md`、`HANDOFF/2026-11-27_WRAPUP.md`、`docs/TEAM_BRIEF_2026-11-27.docx`、`docs/NILM_Selection_Sensitivity_Defence.pptx`（3 页）。

---

## 7. 建议的对齐顺序（先修仓库，再谈实验）

1. **确认 revert（Q1）**：若无意，先把 `backend/ ml/ mobile/` 恢复到 main；
2. **合并本地与远端**：在 `NILM_course` 上 `git merge origin/main`（预计冲突集中在 README 与 preprocessing），解决后本地测试再推；
3. **推送**：`git push origin main`（需凭据）；
4. **锁定 v2 脚本版本（Q2）**：把远端与本地差异合并成一份，放进 `NILM/preprocessing/` 或保留在根目录但只留一处；
5. **归档"只有本地有"的东西**：`docs/`（报告、deck、brief）、`data/processed`、`NILM_course` 的 .git —— 这些目前都不在任何远端；
6. **再按 §5 的 Q4–Q7 做决定**，然后才是加权损失与跨户实验。

---

## 8. 一句话总结

- **代码最全的是本机 `NILM/`（S3）与本机 repo 分支（S5）**；GitHub 的 `main`（S4）目前不完整。
- **WizardU（S2）是中期交接的旧快照**，`毕业设计`（S1）更旧，两者都不应再作为工作副本。
- **包里只有 5 个 ONNX 是打包策略**（VERSION.txt 明写排除 baseline/dilated 与 .pt），不是丢失。
- **本机所有实验数字都属于"验证"层**，3070 的 8-epoch 数字仍是报告口径；两者可比，但必须同协议。

---

## 9. 报告 vs 仓库一致性审计（2026-11-27 21:20）

逐条核对 (2).docx 的事实性陈述与仓库/产物实际状态。

### 一致（12 条）

| 报告陈述 | 实测 | 证据 |
|---|---|---|
| 9 routers / 38 paths / 50 operations | 9 个 router 文件；openapi 38 paths、50 operations | openapi/NILM.json, ackend/app/routers/ |
| 2.6 M UK-DALE 6 s 读数 | manifest 	ime_range.samples = 2,606,400（2014-01-01→06-30） | data/processed/dataset_manifest.json |
| 13,013 测试窗口 | 每电器 train 60,797 / val 13,013 / test 13,013 | 同上 |
| WHITED 994 条 / 40 类 / 100 设备 | 994 files used、40 classes、100 devices、44.1 kHz | ml/checkpoints/whited_index.json |
| 消融 MAE 10.45 / 12.45 W | 10.45 / 12.45（宏平均） | blation_metrics.json |
| Event F1 0.797 / 0.789 | 0.7965 / 0.7889 | 同上 |
| State F1 0.762 / 0.790 | 0.7616 / 0.7903 | 同上 |
| House 2 MAE 13.97 / 15.06；Event 0.775 / 0.814 | 13.97 / 15.06；0.7746 / 0.8140 | cross_house_house2.json（44,141 窗口/电器） |
| commit a5479d1 / b75abb4 / fb3b028 存在 | 均在历史中，日期与描述相符 | git cat-file |
| 延迟 40–75 ms | disaggregation overview 实测 ≈56 ms；buildings 4 ms、appliances 14 ms、meters 2 ms；login 217 ms（bcrypt） | smoke + 直测 |
| 5 电器、ONNX 服务 | /readyz status=ok、backend=onnx、manifest=true | /readyz |
| 21 项 API 检查 | 20/21（仅 esult series 失败，原因是演示库数据已过期，重新 seed 即过） | scripts/smoke_api.py |

### 不一致 / 已过期（5 条）

| # | 报告陈述 | 仓库实际 | 判定 | 建议 |
|---|---|---|---|---|
| D1 | "10 ONNX models serve behind FastAPI" | 包内只有 5 个 attention ONNX（VERSION.txt 明确排除 baseline/dilated ONNX 与 .pt）；实际服务 5 个 | **表述错误** | 改为 "10 artefacts (5 attention + 5 baseline) exist; 5 served" |
| D2 | §4.2 表把 "Unit Tests, CI Pipeline" 列为 W7 未完成 | 仓库已有 	ests/（后端 88 / ML 79 通过）+ .github/workflows/ci.yml（3 job） | **已过期** | 更新为已完成，或在报告注明"本机验证新增" |
| D3 | 报告只描述"attention 是部署变体" | 仓库已改为 model_manifest.json 逐电器路由（fridge→baseline，其余→attention） | **未反映** | §3 增补 manifest 路由说明 |
| D4 | 报告未提 ON 比例；但仓库 manifest 记录错误 | positive_ratios 与真实值不符：kettle 0.991 vs 0.006、microwave 0.998 vs 0.004、dishwasher 0.831 vs 0.023（fridge/washing 基本正确） | **仓库缺陷** | 修 preprocess 里的比例计算（应在原始 W 上比阈值），重建 manifest |
| D5 | VERSION.txt 声明 NILM commit 6acdea7 | 课程仓库历史中**不存在**该 commit（NILM 无 .git） | **溯源断点** | 在报告中只引用存在的 commit，或把 NILM 纳入版本管理 |

### 结论

- 报告的**量化结论与冻结证据全部一致**（消融、House 2、WHITED、数据规模、API 结构、延迟）；
- 不一致集中在**工程描述层**：ONNX 数量表述、测试/CI 状态、manifest 路由未写入；
- 另有 2 个仓库侧问题需修：manifest 的 ON 比例计算、6acdea7 溯源断点。

---

## 10. 2026-11-29 收尾记录（本机）

| 事项 | 结果 | 证据 |
|---|---|---|
| 四项加固：C4 冻结清单 / C5 fail-closed / A4 校准门 / C2 版本锁定 | 完成，测试通过（ML 94 / 后端 48，唯一 133） | 提交 `d2e290d`、`03673a3` |
| 报告 v3 预提交版 | 250 段 / 12 表 / 36 页，剩 4 个 `[3070-RESULT]` 占位 | `docs/FYP-042Progress Report(3).docx`，提交 `570982a` |
| 报告内容补强 | BLOND 引用[19]、Table 4.2 测试/CI 状态、Appendix E 复现+独立验证段、覆盖率脚本溯源、ONNX 措辞统一 | 同上 |
| 演示验证 | `/readyz` backend=onnx；smoke 21/21（重 seed 后第二次） | `scripts/smoke_api.py` |
| 附录 A 核对 | 10 个 commit 全部存在；3 个 tag 远端可查 | 团队仓库 `git cat-file` / `ls-remote` |
| 答辩 deck | 8 页：系统定义 / pipeline / 精度 / 覆盖率 / 选点敏感性 / REDD 退化 / Q&A 边界 | `docs/FYP-042_Midterm_Defence.pptx` |
| 组员接入包 | `docs/TEAM_ONBOARDING.md` + `scripts/bootstrap_check.py` | 提交 `03f1223` |
| 提交清单 | 占位来源、目录刷新、PDF 导出、PR、WEMUST | `docs/SUBMISSION_CHECKLIST_1130.md` |

**仍在 3070 完成**：4 个占位（3-seed 脚注、选点复训数字、tag、导师确认），
之后在有 Word 的机器上更新目录并导出最终 PDF。
