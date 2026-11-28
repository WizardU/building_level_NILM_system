# 期中报告提交清单（2026-11-30）

> 报告文件：`docs/FYP-042Progress Report(3).docx`（36 页，4 个 `[3070-RESULT]` 占位待填）
> 提交渠道：**WEMUST 问卷**（11/30 当天）；仓库 `draft/` 提 PR（11/29 前）

## 1. 提交前必须完成（按顺序）

| # | 事项 | 在哪做 | 验收 |
|---|---|---|---|
| 1 | 填 4 个占位：Change 4 Approval（导师确认日期/周次）、Table 5.1 3-seed 脚注、§5.3 选点数字、Appendix A tag | 3070 + 导师 | 全文搜索 `[3070-RESULT` 为 0 |
| 2 | 更新目录域（Word：Ctrl+A → F9 → 只更新页码；或引用→更新目录） | 有 Word 的机器 | 目录页码与实际一致 |
| 3 | 封面确认：Group FYP-042 / Version v1.0 / Date 2026-11-30 | 同上 | 三项齐全 |
| 4 | 导出最终 PDF | 同上 | 文件名 `FYP-042Progress Report(3).pdf` |
| 5 | 检查表号/图号/引用交叉一致（Table 1.1–5.4、Table 6.1–6.2、Table G.1、Figure 5.2/5.3/6.1） | 同上 | 全文无 "Table 1 " 这类旧编号 |
| 6 | 全文搜索 `[TBD]`、`TODO`、`XXX` | 同上 | 0 命中 |
| 7 | 仓库 `draft/` 放入 docx+pdf，开中期 PR | 本机 | PR 链接 |
| 8 | WEMUST 问卷提交 | 11/30 | 提交回执 |

## 2. 占位内容来源

| 占位 | 数据来源 |
|---|---|
| Table 5.1 3-seed 脚注 | 3070：`train_seeds --seeds 7 17 42 --models baseline attention --epochs 8 --select-on f1` → `seed_summary` |
| §5.3 选点数字 | 3070：同 seed 三次复训 fridge baseline（`train_one --appliance fridge --model baseline --epochs 8 --seed 42`，重复 3 次） |
| Appendix A tag | 3070：`git tag midterm-2026-11-30-evidence && git push --tags` |
| Change 4 Approval | 导师确认（日期 + LogBook 周次） |

## 3. 提交后（12/07 口头答辩前）

- 10 分钟 deck（`docs/NILM_Selection_Sensitivity_Defence.pptx` 可作骨架）
- 演示：`/readyz` backend=onnx + smoke 21/21（当前已通过；演示前若数据过期需重新 seed）
- 准备回答：选点敏感性、8 epoch 选择理由、REDD 划分退化、覆盖率 31.3 %
