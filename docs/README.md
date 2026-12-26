# 文档与课程交付地图

从[仓库根目录的 README](../README.md#快速启动)建库、导入样本并打开网站。以下各项按大作业二任务书的要求组织，可以从说明查到对应实现或验证记录。

| 课程要求 | 仓库入口 |
| --- | --- |
| §7.1 代码与数据 · 本地可运行 | [快速启动](../README.md#快速启动)、[分步建库和导入](../README.md#分步运行)、[运行依赖](../requirements.txt)、[配置示例](../.env.example)、[本地启动脚本](../scripts/local.ps1) |
| §7.1 代码与数据 · 后端、网页与核心 API | [FastAPI 入口](../app/main.py)、[网页入口](../app/web/index.html)、[API 与请求示例](api.md) |
| §7.1 代码与数据 · 采集、清洗与入库 | [数据目录](../data/README.md)、[来源与处理说明](source.md)、[采集](../scripts/collect.py)、[清洗](../scripts/clean.py)、[导入](../scripts/import_data.py)、[清洗后的电影 JSON](../data/clean/movies.json) |
| §7.1 建表脚本和 §7.2 数据库设计文档 | [数据库设计与字段字典](database-design.md)、[ER 图](diagrams/er.svg)、[schema.sql](../db/schema.sql)、[权限和升级入口](../db/README.md)、[数据库验证](database-verification.md) |
| §6 和 §7.3 测试用例及结果 | [按课程七类要求查用例](testing/README.md#按课程要求查用例)、[场景与步骤](testing/test-cases.md)、[逐条断言与预期、实际结果](testing/assertions.md)、[人工验收与复核](testing/manual-results.md)、[运行证据](testing/evidence/README.md) |
| §5 AI 使用日志与说明 | [AI 材料目录](ai/README.md)、[逐任务日志](ai/usage-log.md)、[Prompt 索引](ai/prompts.md)、[提交版日志](ai/submission-log.md) |
| §7.4 项目完成报告 | 在水杉单独提交，并在报告开头写明仓库地址。 |

## 运行与复验

- **运行来源。** 根目录的[启动脚本](../scripts/local.ps1)调用建库、导入和演示脚本。内置数据和 [DDL](../db/schema.sql)足够启动。复核来源网页字节和重新清洗时，需要配对的本地 HTML 原件，流程见[原件重放](source.md#原件重放命令)。
- **测试与历史记录。** [本次合并结果](testing/results.md)汇总 59 个自动条目和 15 个人工条目。按[测试运行说明](testing/README.md#运行完整测试)运行自动回归和人工复核。[证据索引](testing/evidence/README.md)可以定位完整自动回归、独立查询性能实测、人工批次和历史合并展示。发布生成的 `docs/testing/generated/` 与 [Allure 面板](testing/allure.html)随发布内容更新，核对轮次以该次的摘要和运行来源为准。独立性能结果见[专项实测](testing/performance.md)。
- **核对运行来源。** [自动回归的运行来源](testing/evidence/provenance.json)记录每轮的基线提交、本地变更及源码摘要。引用历史运行结果时沿用对应时间和被测源码。链接和启动步骤应在选定交付提交的干净副本复核。

## 核对交付提交

在仓库根目录的 PowerShell 执行。默认检查 `HEAD`，也可以传入准备交付的提交号或标签。脚本会检查课程要求涉及的主要入口，并从该提交内的电影 JSON 生成 40 份来源元数据路径。

```powershell
& .\\scripts\\check_delivery.ps1
& .\\scripts\\check_delivery.ps1 -ReleaseRef '提交号或标签'
```

报缺件时，用 `git status --short -- <缺件路径>` 核对文件是否仍在工作区或暂存区。上传前以实际选择的提交再查一次。网页原件另行留存，配对检查见[来源说明](source.md#原件重放命令)。工作区中的生成产物也由各自的复验流程管理。
