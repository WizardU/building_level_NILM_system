# FYP-2026-042 — 建筑级 NILM 系统（小组交付仓）

> Building-Level Non-Intrusive Load Monitoring (NILM) System based on Improved Seq2Point 1D-CNN
> Advisor: Ricardo Hernany · Instructor: Prof. ZHAO Rui（趙銳）

## 项目简介

从单点总功率恢复电器级用电的建筑级 NILM 全链路：

- **数据**：UK-DALE / REDD 低频分解（6 s、W=599）；WHITED / PLAID 高频识别（设备/型号组留出）。
- **模型**：Seq2Point 1D-CNN（baseline / dilated / temporal attention），PyTorch 训练、ONNX 导出。
- **服务**：FastAPI + SQLite（demo）/ PostgreSQL、Redis（profile）+ ONNX Runtime。
- **客户端**：Vue 3 + Element Plus + ECharts Web；Uni-app H5 移动端。
- **接入**：UK-DALE replay 适配器；Modbus/MQTT 桩（W7 实测）。

## 当前状态（2026-11-25 中期后冻结）

- UK-DALE House 1：2,606,400 个 6 s 样本；5 电器；60,797 / 13,013 / 13,013 窗口（train/val/test）。
- 8 epoch、seed 42：attention **10.45 W MAE / 0.797 Event F1 / 0.762 State F1**；
  baseline **12.45 / 0.789 / 0.790**；dilated **12.99 / 0.786 / 0.733**。MAE 相对 baseline −16.1%。
- 10 个 ONNX 模型（5 attention + 5 baseline），导出时做 PyTorch/ONNX 数值一致性校验。
- FastAPI **9 路由 / 38 路径**，`scripts/smoke_api.py` **21/21** 通过；ONNX 推理 40–75 ms。
- Web 与 Mobile 均读取真实 UK-DALE 数据；Web 含 Docker/Nginx 配置，Mobile 为 H5 构建。
- WHITED：994 条暂态 / 100 设备 / 40 类，严格设备留出（18/40 类可评测），RF top-1 44.1%。
- PLAID：1793 条 CSV（2014: 1074 + 2017: 719），11 类；loader 见 `ml/preprocess/plaid.py`
  （事件中心 + 型号组留出，train/val/test = 487/96/136）。

详细数字与复现命令：`REPRODUCIBILITY_FINDING.md`、`docs/HANDOFF_2026-11-27_WRAPUP.md`、`BRANCHES.md`。

## 目录结构

| 路径 | 内容 | 归属 |
|---|---|---|
| `proposal/` | 开题提案 PDF | 全组 |
| `preprocessing/` | M1 官方预处理脚本（UKDALE / REDD / PLAID / WHITED + 可视化） | 金欣怡 |
| `ml/` | M2 Seq2Point 训练、评估、ONNX 导出、推理引擎 | 余升斌（midterm）/ 杨一飞（W5+） |
| `backend/` | M3 FastAPI 服务、SQLite、JWT、replay 接入 | 余升斌 |
| `web/` | M4 Vue 3 + Pinia + Element Plus + ECharts 控制台 | 金欣怡 |
| `mobile/` | M5 Uni-app H5 客户端（英文 UI） | 余升斌 |
| `openapi/` | 生成的 OpenAPI 契约 | 余升斌 |
| `scripts/` | 演示、冒烟检查、OpenAPI 导出、数据下载 | 全组 |
| `docs/` | 当前交付文档（报告、清单、协议、台账、组员接入） | 全组 |
| `draft/`、`final/` | 过程稿与终稿 / 答辩材料 | 全组 |

> 数据（`data/`）、模型权重（`ml/checkpoints/*.pt|*.onnx`）、虚拟环境与 `node_modules` 不入库；
> 恢复方式见 `REPRODUCIBILITY_FINDING.md`，或使用组内便携包（含 attention ONNX + 处理后数据）。

## 快速开始

```powershell
# 后端（Python 3.12；依赖见 backend/requirements.txt）
cd backend
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# Web（Node 18+；Vite）
cd web
npm install
npm run dev -- --host 127.0.0.1 --port 3000

# Mobile H5（Node >= 22.12）
cd mobile
npm install
npm run dev:h5

# 验证（后端已启动时）
python scripts/smoke_api.py
```

登录：`admin / admin123`（demo seed）。`GET /readyz` 显示推理后端（`onnx` 或 `heuristic`）。

## 分支与标签

| 引用 | 说明 |
|---|---|
| `main` | 集成后的完整树（integration/2026-11-25 合并） |
| `feat/data-preprocessing` | M1 预处理脚本 |
| `feat/web-frontend` | M4 Web 控制台 |
| `feat/ml-midterm` | M2 训练/ONNX + 证据 |
| `feat/backend-mobile` | M3 后端 + M5 H5 |
| `v0.1-web` / `v0.1-ml-midterm` / `v0.1-backend-mobile` | 各模块里程碑 |
| `integration-2026-11-25` | 四分支合并后的中期冻结点 |

> `origin/main` 在本次集成前仍是 reverted 状态（缺 backend/mobile）。本机无 GitHub 凭据，
> 推送请在有凭据的机器执行：`git push origin main`，或推送 `integration/2026-11-25` 后开 PR。
> 课程仓库的周报、评分与进度仍以飞书为准；本仓只承载代码与交付物。

## 后续计划

中期后的任务（3 seeds + paired CI、事件后处理、REDD/PLAID/WHITED CNN、工程加固）见
`docs/PLAN_AND_RISKS.md`（计划与验收条；`NEXT_STEPS_PLAN` 已归档）。

## 隐私须知

- 本仓与其他小组互相不可见；仓库名只含项目编号，不含姓名。
- 严禁提交手机号、私人邮箱、身份证号等个人资料；评分与评语由导师在飞书维护。
