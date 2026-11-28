# 算法任务协议（PROTOCOL v1.0 · 2026-11-27）

> 本文件是算法部分（proposal O2–O5）的**预先注册协议**。协议一旦开始跑，参数不得改动；
> 若要改动，升版本号并重跑，不允许"跑完再挑参数"。
> 目的：让期中/期末报告里的每个数字都能沿 `协议 → 命令 → 产物 JSON → 汇总表` 追到底。

## 1. 范围（对应 proposal）

| 目标 | 协议覆盖内容 |
|---|---|
| **O2** | 复现 Seq2Point 1D-CNN baseline（N-to-1，每电器一个模型） |
| **O3** | dilated-only 与「dilated + channel/temporal attention」两种改进 |
| **O4** | MSE vs class-balanced weighted Huber 作为独立消融轴（2×2 交叉） |
| **O5** | 三模型 × 两损失的完整消融；MAE / RMSE / SAE / State F1 / Event F1；多种子 mean±SD |

## 2. 数据协议（唯一口径）

| 项 | 规定 |
|---|---|
| 数据源 | UK-DALE 官方 NILMTK HDF5（`data/raw/ukdale.h5`），Building 1 |
| 处理管线 | **项目管线** `ml/preprocess/ukdale.py`（h5py 直读 → 6 s 重采样 → 窗口） |
| 时间范围 | 2014-01-01 → 2014-06-30（manifest `time_range.samples = 2,606,400`） |
| 切分 | 时序 70/15/15；train 60,797 窗口 / val 13,013 / test 13,013（每电器） |
| 归一化 | 只用 train 统计：aggregate z-score；target 用 train 的 mean/std |
| stride | train 30 / eval 30（与 3070 口径一致） |
| 电器 | fridge / kettle / microwave / dishwasher / washing_machine |
| ON 阈值 τi | 50 / 500 / 200 / 100 / 100 W（`preprocess.config.ON_THRESHOLDS`） |

**为什么不直接改用 `preprocessing/*_v2.py`**：v2 是全历史（3–26 个月）+ stride 16/599，
时间范围、窗口数（90 万 vs 6 万）、测试集大小（5.3 k vs 13 k）都不同，**不能与报告口径混比**。
v2 作为独立的「数据规模」实验保留（见 §9），不进入主消融。

## 3. 模型与超参

| 项 | 规定 |
|---|---|
| 模型 | `baseline`（Seq2Point 1D-CNN）、`dilated`、`attention`（dilated + channel/temporal attention） |
| 损失 | `mse`、`weighted_huber`（pos_weight = 10，Huber δ 默认） |
| 交叉设计 | 3 模型 × 2 损失 = **6 个配置**，每配置 × 5 电器 = 30 次训练/seed |
| epochs | **双轨**：A 轨 8（与 V1/3070 可比）；B 轨 16（收敛口径，见 §3.1） |
| batch / lr | 128 / 1e-4（`train_one` 默认） |
| 窗口 | W = 599（≈ 1 小时上下文），中心点回归 |
| 参数量 | 记录到每个 run（baseline 30.70 M / dilated ? / attention 9.84 M） |
| seeds | **7 / 17 / 42**（三种子；如需更窄 CI 再加 123 / 2024） |

### 3.1 为什么要设双轨（2026-11-27 实测）

8 epoch 是**与 3070 期中口径对齐**的选择，**不是收敛点**：

* 15 个 8-epoch 运行的验证 MAE 最低点分布：ep3 ×1、ep5 ×1、ep6 ×3、ep7 ×2、**ep8 ×8** —— 一半以上在 cap 处仍在改善；
* 8 → 12 epoch（seed 42，包内数据）：

| 模型 | 8 epoch | 12 epoch | 绝对变化 |
|---|---:|---:|---:|
| baseline | 9.86 W | **9.23 W** | −0.63 W（−6.4 %） |
| attention | 9.73 W | 9.57 W | −0.16 W（−1.7 %） |

* 因此相对优势在 8 epoch 是 **+1.3 %**，到 12 epoch 变成 **−3.7 %**：
  **固定 8 epoch 会低估 baseline（它尚未收敛），从而高估 attention 的优势。**

这正是把它做成双轨的理由：A 轨保留与 3070 的可比性；B 轨用更高 cap 让每个模型跑到平台，
由选点规则在每个 run 内挑 epoch，并报告"选中 epoch 的分布"。任何结论必须注明属于哪一轨。

## 4. 选点规则（预先注册，不允许事后改）

对每个 (config, appliance, seed)：

1. 每个 epoch 结束在 **validation** 上算 MAE 与 Event F1；
2. 取 val **Event F1** 的最高值 F1\*；
3. 在 `Event F1 ≥ 0.95 × F1*` 的候选中，选 **val MAE 最小**的 epoch；
4. 用该 epoch 的权重在 **test** 上评估一次（test 全程不参与选点）；
5. 阈值：在该 val 划分上校准（`calibrate_threshold`），只用于 State/Event F1，不影响 MAE。

> 该规则替代历史上的「best val Event F1」：后者在 F1 平台区随机取 MAE，
> 同 seed 三次可差 15%（见 `REPRODUCIBILITY_FINDING.md` §2）。

## 5. 指标定义（写入报告附录 C，与代码一致）

| 指标 | 定义 |
|---|---|
| MAE | 对 test 全部窗口中心点的绝对误差均值（W） |
| RMSE | 均方根误差（W） |
| SAE | `Σ\|ŷ−y\| / Σ y`（稀疏目标时与 MAE 并列报告） |
| State F1 | 逐 6 s 采样点判 ON/OFF（`ŷ ≥ τi`），与真值状态比对 |
| Event F1 | 由 ON/OFF 序列提取上升沿事件，按时间容差 ±10 采样点（±60 s）一对一匹配 |
| 宏平均 | 五个电器指标的算术平均（每电器等权） |
| 不确定性 | 三种子 mean ± SD；需要区间时用 30 窗块 bootstrap（`eval/seed_summary.py`） |

## 6. 产物与命名

```
ml/checkpoints/grid_mse/s{seed}/{appliance}_{model}.pt        # 选点后的权重
ml/checkpoints/grid_mse/s{seed}/preds/{appliance}_{model}.npz # y_true / y_pred / threshold
ml/checkpoints/grid_mse/seed_runs.json                        # 每 run 一行（唯一事实源）
ml/checkpoints/grid_mse_summary.json                          # mean±SD / CI / 宏平均
```

`seed_runs.json` 每行必须含：`seed, appliance, model, loss, epoch, on_threshold,
mae, rmse, sae, state_f1, event_f1, samples, seconds, width, collapsed, pred_std, pred_peak`。

## 7. 数据质量门（每次汇总前自动检查）

| 检查 | 判定 | 处理 |
|---|---|---|
| 塌缩 | `pred_std < 1 W` 或 `pred_peak < 10 % × true_peak` | 标记 `collapsed`，**从均值中剔除**并报告数量 |
| ON 比例 | manifest 记录 vs 由 h5 重算（原始 W ≥ τi） | 偏差 > 0.01 即视为 manifest 缺陷，需重建 |
| 统计一致性 | manifest `stats` vs 冻结模型 metadata | 必须逐位一致，否则不是同一份数据 |
| 样本数 | train/val/test 窗口数 | 必须为 60,797 / 13,013 / 13,013 |

## 8. 证据链规则

1. **报告里的每个数字必须能由一条命令重新生成**，命令写入协议或报告附录；
2. 每次正式运行打 tag（如 `grid-2026-11-27`），并在 `seed_runs.json` 里记录；
3. 表由脚本生成，**禁止手抄**；
4. 任何"单 seed"数字只能出现在验证性说明里，不能作为结论；
5. 冻结产物（`b75abb4` 的 ONNX 与 `ablation_metrics.json`）不得覆盖。

## 9. 与组员工作的接口

| 接口 | 约定 |
|---|---|
| 预处理（Jin） | 主口径用项目管线 h5；v2 npz 通过 `ml/preprocess/import_v2.py` 接入，作为独立实验（数据规模），不与主消融混表 |
| 后端（U SENGPAN） | 重训后由 `ml/export/build_manifest.py` 生成 `model_manifest.json`（逐电器路由 + SHA-256 + 阈值），`/readyz` 必须能报出每电器模型与 seed |
| 前端 | `Evaluation.vue` 读 `ml/checkpoints/*.json`；重跑后保持文件名与字段不变，页面自动更新 |
| 仓库 | 所有产物 JSON 进 `integration/ml-evidence-*` 分支；二进制（`.pt/.onnx`）走 gitignore |

## 10. 本次运行（PROTOCOL v1.0 的落地）

```powershell
cd NILM\ml
.venv\Scripts\python.exe -m train.train_seeds --seeds 7 17 42 `
    --models baseline dilated attention --loss mse --epochs 8 `
    --select-on mae --out ..\ml\checkpoints\grid_mse
.venv\Scripts\python.exe -m train.train_seeds --seeds 7 17 42 `
    --models baseline dilated attention --loss weighted_huber --epochs 8 `
    --select-on mae --out ..\ml\checkpoints\grid_huber
.venv\Scripts\python.exe -m eval.seed_summary --runs ..\ml\checkpoints\grid_mse\seed_runs.json `
    --out ..\ml\checkpoints\grid_mse_summary.json
```

共 90 次训练（6 配置 × 5 电器 × 3 seeds），预计 60–70 分钟（RTX 5070 实测 ~40 s/run）。

## 11. 变更记录

| 版本 | 日期 | 变更 |
|---|---|---|
| v1.0 | 2026-11-27 | 首版：3 模型 × 2 损失 × 3 seeds，选点规则改为「val MAE + 0.95×F1 下限」 |
| v1.1 | 2026-11-27 | 增加 8/16 epoch 双轨：8 保可比、16 保收敛；补充"固定 8 epoch 低估 baseline"的实测证据（§3.1） |

### 7.1 新增质量门（2026-11-29）

| 门 | 判定 | 处理 |
|---|---|---|
| 校准门 | 验证集阳性率 < 1 % 时不做阈值校准；校准结果不得低于 0.5×τi | 直接使用 τi，并在结果中记录 |
| 可评估门 | `on_ratio = mean(y_true ≥ τi) < 1 %` | 该 (电器, split) 标记 `evaluable=false`，汇总时剔除 |
| 冻结门 | 报告引用的 8 个 JSON 的 SHA-256 与 `ml/checkpoints/frozen_manifest.json` 一致 | 不一致则停止引用旧数字 |

对应实现：`ml/eval/evaluate.py::calibrate_threshold`、`ml/train/metrics.py::evaluate_all`、
`ml/eval/seed_summary.py`、`scripts/manage_frozen.py`。
