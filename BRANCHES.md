# 分支说明（合并自 COURSE_BRANCH.md + ML_BRANCH.md，2026-11-29）

| 分支 | 内容 | 负责人 |
|---|---|---|
| main | 团队共享交付（web/h5/preprocessing），不含 backend/ml/mobile | Jin |
| eat/web-frontend | Vue 3 Web 前端 | Jin |
| eat/backend-mobile | FastAPI 后端 + Uni-app H5 | U SENGPAN |
| eat/ml-midterm | Seq2Point 训练/评估/导出（8-epoch 证据，commit b75abb4） | U SENGPAN |
| eat/data-preprocessing | v2 预处理脚本 | Jin |
| integration/ml-evidence-2026-11-27 | 整合分支：全部代码 + 测试 + 证据 + 报告 | 用户本人 |

**规则**：main 只放团队共享交付；backend/ml/mobile 走 feat 分支再合并；
私人库 WizardU/building_level_NILM_system 镜像全部工作，团队仓库不放本机验证产物。
