# NILM 便携工作包（2026-11-25）

这是把当前 NILM 项目从一台 Windows 电脑迁移到另一台电脑继续开发/演示的完整工作包。
包内已经包含**代码、文档、处理后数据、可服务的 attention ONNX 模型、课程仓库快照**；
不包含体积很大的原始数据集、虚拟环境、`node_modules` 和全部训练权重（见 §3）。

> 版本：`post-midterm-freeze-2026-11-25`（NILM 提交见 `VERSION.txt`）；
> 课程仓库：`integration-2026-11-25`（提交 `7c77354`），bundle 已附。
> 解压后请先读 `VERSION.txt`，再按 §2 校验、按 §4 启动。

## 1. 快速开始（最短路径）

1. 把 zip 解压到一个**路径不含中文和空格**的目录，例如 `D:\NILM_Portable_2026-11-25`。
2. 打开 PowerShell，进入目录，运行检查：
   ```powershell
   python setup\portable_check.py
   ```
   期望看到所有 `[PASS]`，并打印注意力模型、处理后数据和 PLAID 数据的数量。
3. 安装后端并启动（第一次需要联网）：
   ```powershell
   powershell -ExecutionPolicy Bypass -File setup\portable_setup.ps1 -Backend
   cd NILM\backend
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```
4. 另开一个 PowerShell 验证：
   ```powershell
   cd NILM
   .\backend\.venv\Scripts\python.exe scripts\smoke_api.py
   ```
   期望 `all checks passed`（21 项）。
5. Web（需要 Node 18+）：
   ```powershell
   cd NILM\web
   npm install
   npm run dev -- --host 127.0.0.1 --port 3000
   ```
   浏览器打开 http://localhost:3000，账号 `admin / admin123`。
6. 移动端 H5（需要 Node ≥ 22.12）：
   ```powershell
   cd NILM\mobile
   npm install
   npm run dev:h5
   ```
   打开终端提示的 H5 地址。

## 2. 包结构与校验

| 路径 | 内容 |
|---|---|
| `NILM/` | 完整工作区源码：`backend/`、`ml/`、`web/`、`mobile/`、`adapters/`、`scripts/`、`openapi/`、`HANDOFF/`、`report_build/`（脚本与图）|
| `NILM/data/processed/` | UK-DALE House 1 的 15 个窗口 HDF5（train/val/test × 5 电器）+ replay npz + PLAID 2017 组留出 npz |
| `NILM/ml/checkpoints/` | 5 个 attention ONNX（可服务）、全部小型 JSON 指标/元数据、WHITED RF 分类器 |
| `NILM/backend/nilm.db` | 已 seed 的 SQLite 演示库（登录、建筑、电表、5 电器、预载测量）|
| `NILM_course/` | 课程仓库快照（含 `.git`；`main` 已集成 M1–M5）|
| `NILM_course_integration_2026-11-25.bundle` | 课程仓库完整历史 bundle，可在没有网络/凭据时恢复 |
| `docs/` | 提案、进度报告（docx/pdf）、评审响应 deck、FYP Guideline、后续计划 |
| `setup/` | 环境安装脚本与自检脚本 |
| `MANIFEST.sha256` | 包内全部文件的 SHA-256（相对路径）|

**校验**（可选，约 10 秒/GB）：
```powershell
# 任选其一
python -c "import hashlib,pathlib,sys; root=pathlib.Path('.'); bad=0
for line in open('MANIFEST.sha256',encoding='utf-8'):
    h,p=line.strip().split('  ',1); q=root/p
    if not q.exists() or hashlib.sha256(q.read_bytes()).hexdigest()!=h: print('FAIL',p); bad+=1
print('manifest OK' if not bad else f'{bad} mismatches')"
```
或用 Git Bash：`sha256sum -c MANIFEST.sha256`。

## 3. 没有包含什么（以及如何补）

| 未包含 | 原因 | 恢复方式 |
|---|---|---|
| `data/raw/ukdale.h5`（6.33 GB）与 `ukdale.h5.zip`（5.47 GB） | 体积大；可重新下载 | `python scripts/download_datasets.py --dataset ukdale`，再 `python scripts/extract_ukdale.py`；也可直接用包内 `data/processed` 的窗口做训练/评估 |
| `data/raw/redd.h5`（401 MB） | 体积大；包内已有 REDD 处理后的窗口 | 从当前电脑复制到 `NILM/data/raw/redd.h5`；或按 `docs/DATASET_TRAINING_PLAN.md` 的 Zenodo 链接下载并校验 MD5；已包含的 REDD 窗口可直接训练/评测 |
| `data/raw/whited/`（994 FLAC） | 体积大；已有派生特征/分类器 | 从当前电脑复制；或按 README 的 HuggingFace 链接下载 |
| `data/raw/plaid/2017/2017/*.csv`（2.62 GB） | 体积大；包内已有 PLAID 处理结果 | 从当前电脑复制 `PLAID.zip` 并解压；或直接用包内 `data/processed/plaid/plaid_2017_grouped.npz` 训练分类器 |
| `ml/checkpoints/*.pt` 与 baseline/dilated ONNX（约 1.5 GB） | 体积大；attention 已足够服务与演示 | 用包内处理后数据重训：`python -m train.train_all --models attention baseline --epochs 8 --device cuda`，再 `python -m export.export_onnx --all`；或从原电脑复制 |
| `.venv`、`node_modules`、`.tools/` | 与机器/Node 版本相关 | 用 `setup\portable_setup.ps1` 重建；Node ≥ 22.12（mobile）|
| `NILM/.git` | 历史含 263 MB 松散对象；保留会显著增大包 | 需要历史时从个人远端 `https://github.com/WizardU/building_level_NILM_system.git` clone，或使用原电脑的仓库；包内 `VERSION.txt` 已记录 tag/commit |

## 4. 按需安装

### 4.1 后端（必需）

```powershell
powershell -ExecutionPolicy Bypass -File setup\portable_setup.ps1 -Backend
```

等价手写：

```powershell
cd NILM\backend
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

### 4.2 ML（训练/导出时必需）

CPU-only（笔记本无 GPU 时）：

```powershell
powershell -ExecutionPolicy Bypass -File setup\portable_setup.ps1 -ML -TorchCpu
```

CUDA（RTX 3070 等）：去掉 `-TorchCpu`，按 PyTorch 官网选择 CUDA 版本：

```powershell
cd NILM\ml
python -m venv .venv
.\.venv\Scripts\pip install torch --index-url https://download.pytorch.org/whl/cu126
.\.venv\Scripts\pip install -r requirements.txt
```

> `ml/requirements.txt` 含 `torch`；先装 CUDA 版可避免 pip 拉到 CPU 版。`hdf5plugin` 用于读 UK-DALE HDF5 的 Blosc 压缩。

### 4.3 Web / Mobile

```powershell
powershell -ExecutionPolicy Bypass -File setup\portable_setup.ps1 -Web
powershell -ExecutionPolicy Bypass -File setup\portable_setup.ps1 -Mobile
```

`mobile` 的 `postinstall` 会做少量文件处理；Node 版本不够时 uni-app 会报错，建议 Node 22.14（原项目使用 `.tools/node-v22.14.0`）。

## 5. 数据与模型说明

### 5.1 已包含的产物

- `NILM/data/processed/dataset_manifest.json`：2,606,400 个 6 s 样本，2014-01-01 → 2014-07-01，窗口 599，stride 30。
- 15 个 `ukdale_house1_<appliance>_{train,val,test}.h5`：60,797 / 13,013 / 13,013 窗口每电器。
- `NILM/data/processed/redd_dataset_manifest.json` 与 `redd_cross_building_*.h5`：REDD b1–4/5/6 固定折（78,679/21,019/11,218 窗口；fridge 55,669；b6 无 microwave）；稀疏性说明见 manifest 与 `docs/DATASET_TRAINING_PLAN.md`。
- `NILM/data/processed/plaid/plaid_2017_grouped.npz`：487/96/136，11 类，型号组零重叠；`manifest_plaid.json` 有事件位置统计。
- `NILM/ml/checkpoints/*_attention.onnx`：5 个电器，ONNX Runtime 可直接服务；`/readyz` 应显示 `backend=onnx`。
- `NILM/ml/checkpoints/*.json`：每电器的 stats/window/threshold/dataset 元数据，以及 `ablation_metrics.json`、`loss_ablation.json`、`cross_house_house2.json`、`metrics_ci.json`、`whited_metrics.json` 等。
- `NILM/backend/nilm.db`：已 seed 的演示数据库，首次启动无需重建。

### 5.2 恢复原始数据

```powershell
cd NILM
python scripts\download_datasets.py --dataset ukdale   # 5.47 GB，可续传
python scripts\extract_ukdale.py                        # 生成 data/raw/ukdale.h5
```

REDD/WHITED/PLAID 建议直接从原电脑复制目录；PLAID 若只有 `PLAID.zip`，解压后应得到：

```
NILM/data/raw/plaid/
  meta_2014.json
  meta_2017.json
  2017/2017/*.csv        (1793 个)
```

再运行：

```powershell
cd NILM\ml
.\.venv\Scripts\python.exe -m preprocess.plaid --window 8192
```

### 5.3 重训与导出

```powershell
cd NILM\ml
.\.venv\Scripts\python.exe -m preprocess.ukdale --h5 ..\data\raw\ukdale.h5 --house 1
.\.venv\Scripts\python.exe -m train.train_all --models attention baseline --epochs 8 --device cuda
.\.venv\Scripts\python.exe -m export.export_onnx --all
.\.venv\Scripts\python.exe -m eval.export_thesis_tables
```

没有 GPU 时把 `--device cuda` 换成 `--device cpu`（8 epoch × 5 电器会明显更慢）。

## 6. 验证清单

| 检查 | 命令 | 期望 |
|---|---|---|
| 包完整性 | `python setup\portable_check.py` | 全 PASS |
| 后端健康 | `curl http://127.0.0.1:8000/readyz` | `backend=onnx`、5 电器 |
| API 冒烟 | `cd NILM; .\backend\.venv\Scripts\python.exe scripts\smoke_api.py` | 21/21 |
| Web | http://localhost:3000 | 登录后 Dashboard 有曲线 |
| Mobile H5 | `cd mobile; npm run dev:h5` | 4 个 Tab 可见 |
| PLAID 数据 | 打开 `data/processed/plaid/manifest_plaid.json` | `counts` 487/96/136，`leakage_check` 全 0 |
| 课程仓库 | `cd NILM_course; git log --oneline -1` | 集成提交；`git status` 干净 |

## 7. 继续开发

- 先读 `docs/NEXT_STEPS_PLAN.md`（或 `NILM/docs/NEXT_STEPS_PLAN.md`）：3 seeds + CI、REDD、house2 适配、PLAID/WHITED 识别、工程加固。
- 所有新数字进入 `docs/MODEL_EVIDENCE.md` / 证据文件，再进论文；不要用单 seed 声称"更优"。
- 课程仓库推送：本机没有 GitHub 凭据，需在有凭据的电脑执行：
  ```powershell
  cd NILM_course
  git push origin main
  # 或只推集成分支后开 PR：
  git push origin integration/2026-11-25
  ```
  如果无法联网，把 `NILM_course_integration_2026-11-25.bundle` 交给有权限的同学：
  ```powershell
  git clone NILM_course_integration_2026-11-25.bundle fyp-2026-042
  ```
- 原始 NILM 历史（263 MB `.git`）未包含；需要时 clone 个人远端，或在原电脑上打包。

## 8. 常见问题

1. **`pip install` 卡在 torch**：先单独安装 CPU 版（`-TorchCpu`）或对应 CUDA 版，再装 `requirements.txt`。
2. **`node` 版本过低**：uni-app 需要 Node ≥ 22.12；Web 只要 ≥ 16。
3. **`pandas.read_hdf`/PyTables 报错**：本项目 UK-DALE 读取用 `h5py + hdf5plugin`，不需要 PyTables；不要改成 `read_hdf`。
4. **后端显示 `heuristic`**：`ml/checkpoints/*.onnx` 未被找到；确认 5 个 attention ONNX 在位，且启动目录是 `NILM/backend`。
5. **移动端请求失败**：`mobile/src/utils/config.js` 的 `API_BASE` 默认 `127.0.0.1:8000`；真机改成电脑 LAN IP。
6. **路径含中文/空格**：Python/Node 多数情况下可用，但 `hdf5plugin`/Node 原生模块偶发问题；建议短英文路径。
7. **SQLite 库是旧的**：删除 `NILM/backend/nilm.db` 会重新 seed，但会丢演示数据；也可先备份。
8. **端口被占用**：后端 `--port 8000`、Web `3000`、Mobile H5 默认 `5173/3100`，按终端提示改。

## 9. 版本与出处

- NILM 工作区：`post-midterm-freeze-2026-11-25`，提交见 `VERSION.txt`（2026-11-25）。
- 课程仓库：`integration-2026-11-25`，提交 `7c77354`；`main` 已 fast-forward 到该提交；bundle 含全部 branches/tags。
- 本包由 `NILM/report_build/build_portable_package.py` 生成（脚本随包保留），可重复构建。

