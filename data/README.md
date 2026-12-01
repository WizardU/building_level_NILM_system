# 数据目录说明

`data/` 下均为本地数据，已被 `.gitignore` 忽略（`data/raw/`、`data/processed/`、`*.h5`、`*.csv`），不进入版本库。

## data/raw —— 原始数据

| 文件 / 目录 | 大小 | 说明 |
|---|---:|---|
| `ukdale.h5` | 6,037 MB | UK-DALE house 1，2014-01-01 ~ 2014-07-01，6 s 采样，5 类电器 |
| `redd.h5` | 383 MB | REDD 全屋聚合与电器功率（交叉楼宇实验用） |
| `redd_house1_pilot.h5` | 13 MB | REDD house 1 试点窗口 |
| `redd_house2_pilot.h5` | 9.4 MB | REDD house 2 试点窗口 |
| `redd_house3_pilot.h5` | 13.6 MB | REDD house 3 试点窗口 |
| `plaid/2017/2017/` | 2,498 MB | PLAID 2017 原始 CSV，1,793 个文件 |
| `plaid/meta_2014.json`、`meta_2017.json` | 1.4 MB | PLAID 元数据 |
| `whited/` | 225 MB | WHITED 启动瞬态 FLAC，994 条 / 40 类 |
| `datasets_manifest.json`、`manifest_ukdale.json`、`manifest_whited.json` | <1 MB | 数据集校验与来源清单 |

## data/processed —— 预处理结果

| 内容 | 大小 | 说明 |
|---|---:|---|
| `ukdale_house1_*.h5` | ~230 MB | 5 类电器的 train / val / test 窗口（Seq2Point，W=599） |
| `redd_cross_building_*.h5` | ~110 MB | REDD 跨楼宇固定折窗口 |
| `plaid/` | 26 MB | PLAID 预处理结果 |
| `replay/`、`*.json` | <1 MB | 演示回放数据与数据集清单 |

预处理脚本位于 `ml/preprocess/`（`ukdale.py`、`redd.py`、`plaid.py`、`whited.py`）。

## 已清理的冗余归档

2026-12-02 删除 `data/raw/PLAID.zip`（662.9 MB）。删除前已校验：内层 `2017.zip` 的 1,793 个 CSV 与 `plaid/2017/2017/` 逐文件 CRC 一致，两个 meta JSON 亦一致，故该压缩包与解压数据完全重复。
