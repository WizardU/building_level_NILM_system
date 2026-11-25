# Data Preprocessing & Visualization

本目录包含非侵入式负荷监测（NILM）项目中四个公开数据集（PLAID、REDD、UK-DALE、WHITED）的数据预处理与可视化脚本。

由于原始数据集及预处理生成的中间文件（`.h5` / `.npz` 等）体积较大，**均未上传至 GitHub 仓库**。运行脚本前，请先下载原始数据，并严格按照下方目录结构放入对应数据集的文件夹中。

---

## 1. 数据存放与目录结构

请将下载并解压后的原始数据放入对应子目录的指定位置（标注 `[需手动放入]` 的部分）；运行预处理脚本后，程序会自动在同级生成标注 `[自动生成]` 的输出目录：

```text
preprocessing/
├── PLAID/
│   ├── data/                        # [需手动放入] PLAID 原始数据文件夹 (含 2017/ 与 meta_2017.json)
│   ├── plaid_processed_data/        # [自动生成] PLAID v2 预处理结果 (.npz 与指纹 JSON)
│   ├── preprocess_plaid.py          # 基础版预处理脚本
│   ├── preprocess_plaid_v2.py       # 升级版预处理脚本（含物理量级特征与跨房屋划分）
│   └── plot_plaid_real.py           # 数据可视化脚本
│
├── REDD/
│   ├── redd.h5                      # [需手动放入] REDD 原始 HDF5 文件 (约 401 MB)
│   ├── redd_processed_data/         # [自动生成] REDD v2 预处理结果
│   ├── preprocess_redd.py           # 基础版预处理脚本
│   ├── preprocess_redd_v2.py        # 升级版预处理脚本（支持双主线功率合并与断电隔离）
│   └── visualize_preprocessing.py   # 数据可视化脚本
│
├── UKDALE/
│   ├── ukdale.h5                    # [需手动放入] UK-DALE 原始 HDF5 文件 (约 3.35 GB)
│   ├── ukdale_processed_data/       # [自动生成] UK-DALE v2 预处理结果
│   ├── preprocess_ukdale.py         # 基础版预处理脚本
│   ├── preprocess_ukdale_v2.py      # 升级版预处理脚本（防泄露时序切分与多房屋支持）
│   └── visualize_ukdale.py          # 数据可视化脚本
│
└── WHITED/
    ├── DATEN/                       # [需手动放入] WHITED 原始 .flac 音频文件夹
    ├── whited_processed_data/       # [自动生成] 含 whited_dataset_v2.npz、前端指纹 JSON 及图表
    ├── preprocess_whited.py         # 基础版预处理脚本
    ├── preprocess_whited_v2.py      # 升级版预处理脚本（全序列希尔伯特重构 + 物理特征分支）
    ├── plot_whited.py               # 基础波形可视化脚本
    ├── plot_whited_features.py      # V-I 轨迹与瞬态特征可视化脚本
    ├── plot_whited_v2.py            # 升级版特征对比与同类混淆解析图脚本
    └── plot_whited_steps.py         # Step 1 ~ Step 6 逐步骤拆解配图脚本
```

---

## 2. 原始数据获取

| 数据集 | 需放入的文件 / 文件夹名 | 目标存放路径 | 获取方式 |
| :--- | :--- | :--- | :--- |
| **PLAID** | `data/` | `preprocessing/PLAID/data` | [https://github.com/jingkungao/PLAID](https://figshare.com/articles/dataset/PLAID_2017/11605215?file=21003861) |
| **REDD** | `redd.h5` | `preprocessing/REDD/redd.h5` | https://github.com/inesylla/energy-disaggregation-DL |
| **UK-DALE** | `ukdale.h5` | `preprocessing/UKDALE/ukdale.h5` | https://ukerc.rl.ac.uk/cgi-bin/dataDiscover.pl?Action=detail&dataid=7d78f943-f9fe-413b-af52-1816f9d968b0 |
| **WHITED** | `DATEN/` | `preprocessing/WHITED/DATEN` | https://www.cs.cit.tum.de/dis/resources/whited/ |

---

## 3. 环境依赖

建议使用 Python 3.8+，安装基础数据处理与绘图依赖：

```bash
pip install numpy pandas matplotlib seaborn h5py tables scipy soundfile scikit-learn
```

---

## 4. 运行步骤（macOS / Linux 示例）

请先 `cd` 进入对应数据集的子目录后再运行脚本（确保相对路径正确解析）：

```bash
# 1. PLAID
cd PLAID
python preprocess_plaid_v2.py
python plot_plaid_real.py

# 2. REDD
cd ../REDD
python preprocess_redd_v2.py
python visualize_preprocessing.py

# 3. UK-DALE
cd ../UKDALE
python preprocess_ukdale_v2.py
python visualize_ukdale.py

# 4. WHITED
cd ../WHITED
python preprocess_whited_v2.py
python plot_whited_v2.py
python plot_whited_steps.py
```
