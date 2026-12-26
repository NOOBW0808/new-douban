# 测试证据索引

从[测试总览](../README.md)按课程要求查用例，从[合并结果](../results.md)按模块查判定。本页按运行轮次定位原始记录。下文时间均为北京时间。

| 轮次 | 判定和证据范围 | 查阅入口 |
| --- | --- | --- |
| **当前合并，12 月 24 日 20:05:57** | `report_d75931bb` 使用 `routes_final_20261223` 和补验后的 15 项人工记录。面板 74 项通过，附件 144 个。59 份自动结果及 65 个自动附件与原报告一致。在线与离线查看 M09、M10、M15，图文页加载全部 50 张人工截图。 | [Allure](../allure.html) · [合并摘要](combined_20261224_d75931bb/summary.json) · [原件与结果摘要](combined_20261224_d75931bb/combined-summary.json) · [展示复验](combined_20261224_d75931bb/manual-import-verification.json) · [在线截图](combined_20261224_d75931bb/manual-allure-http.png) · [离线截图](combined_20261224_d75931bb/manual-allure-offline.png) |
| 完整自动回归 `routes_final_20261223`，12 月 23 日 22:32 至 22:41 | 24 个模块通过。综合验收是其中一个模块，含 36 个场景、96 条底层断言。每条断言归属一个场景。面板用 36 个场景展开综合验收，加上其余 23 个模块，共 59 个自动条目。 | [汇总](summary.json) · [运行来源](provenance.json) |
| 独立性能专项，12 月 23 日 22:35 | 10 组对照先核对结果，再取五轮 SQL 计时和共享块数的中位数。另逐项核对 10,040 部电影的名次。专项页的数值取自这次运行。完整回归也执行了 `catalog_plans`，有自己的计时。 | [独立专项控制台摘录](../performance.md#本轮控制台摘录) · [完整回归的同名模块日志](catalog_plans.txt) |
| 人工首测，12 月 20 日操作、12 月 21 日归档 | M01–M14，共 35 张截图。首轮复核通过 10 项，M09、M10 待补验，M13、M14 保留测试者判定。只读观察显示原片单仍在且为空，关注表为空。首轮合并面板为 59 个自动条目加 14 个人工条目，共 73 项。 | [导出原件](manual_20261221_2270d29d/source.json) · [首轮摘要](manual_20261221_2270d29d/summary.json) · [截图清单](manual_20261221_2270d29d/image-manifest.json) · [只读观察](manual_20261221_2270d29d/database-observation.json) |
| 人工补验，12 月 23 日 | 补验 M09、M10，新测 M15。合计 15 项，13 项复核通过，M13、M14 保留测试者判定。本次原件有 40 张截图，其中 25 张与首轮相同，另保留首轮独有 10 张，合计 50 张。 | [导出原件](manual_20261223_caa1dc11/source.json) · [逐项复核](../manual-results.md) · [合并截图清单](manual_20261223_caa1dc11/image-manifest.json) · [补验后只读观察](manual_20261223_caa1dc11/database-observation.json) |
| 历史合并面板，12 月 23 日人工导入 | 以 `qa_20261220_e` 的 59 个自动条目为底稿，加入 15 个人工条目，共 74 项，面板均显示 `passed`。它按测试者判定和复核意见映射状态，所以 M13、M14 的独立复核结论仍为保留测试者判定。展示复验核对了两份原件、50 张人工截图、142 个 Allure 附件及 M09、M10、M15 的在线与离线详情。 | [合并摘要](manual-summary.json) · [展示复验](manual-import-verification.json) · [历史离线截图](manual-allure-offline.png) · [历史在线截图](manual-allure-http.png) |

本目录根层的 `summary.json` 只统计完整自动回归。`manual-summary.json` 和 `manual_20261223_caa1dc11/summary.json` 保留 12 月 23 日的历史导入结果。核对当前交付请使用上表首行的合并摘要，按自动轮次和报告目录辨别两版 74 项面板。

## 从判定追到原件

| 要核对的内容 | 可核对的记录 |
| --- | --- |
| 自动模块、场景和断言 | [模块 JSONL](modules.jsonl)逐行记录模块起止和判定。[第 18 行](modules.jsonl#L18)是综合验收模块，[场景映射](scenarios.json)给出其 B 编号对应的断言和人工用例，[断言索引](../assertions.md)定位到 [96 行原始 JSONL](cases.jsonl)。逐条实际输入和输出在 `steps`、`actual` 中，控制台的 `PASS` 给出该条判定。 |
| 数据导入、回滚与约束 | [导入日志](import.txt)可查重复导入，[追加日志](batches.txt)可查无效批次和重启，[SQL 日志](sql.run.txt)可查拒绝原因，[数据库反例 JSON](db-experiments.json)可查错误联表和正确聚合的结果。另有 [40 份来源 HTML 的独立清洗复验](../source-replay.json)。 |
| 自动浏览器操作和恢复 | [操作日志](journey.txt)、[评分截图](rating.png)、[关注与粉丝截图](people.png)、[用户主页截图](profile.png)、[动态截图](feed.png)和[恢复摘要](restore.json)可核对两人操作、重启及恢复后的 16 张表与序列。 |
| 人工记录与只读查询 | M09、M10、M13、M14 见[首测与补验判定](#人工首测与补验怎样判定)。M15 可查[有效编号主页](manual_20261223_caa1dc11/M15-02.png)、[未分配编号截图](manual_20261223_caa1dc11/M15-05.png)及[用户查询和 HTTP 记录](manual_20261223_caa1dc11/database-observation.json#L127-L172)。 |
| 发布前的局部复验 | [记录页兼容性](people_20261223/migration.json)核验旧导出的 14 项结果和 35 张图，新增 M15 初始待测。[早期展示检查](presentation-check.json)对应人工记录页仍为 14 项时的在线、离线检查。 |

## 人工首测与补验怎样判定

| 用例与通过条件 | 首轮观察 | 补验或独立证据 | 复核结论 |
| --- | --- | --- | --- |
| [M09 删除原片单](../manual-results.md#m09)。原片单与明细应消失，电影仍可访问。 | 截图记录过创建和移除电影。首轮查库仍有片单 1，项目数为 0，删除整单待补验。[首轮查询](manual_20261221_2270d29d/database-observation.json#L29-L47) | 人工截图显示片单列表为空。按主键重查，原片单 1 无行、明细数 0，旧接口 `404`、电影接口 `200`，同名新片单的主键是 3。另有独立 Chromium 打开旧链接的画面。[人工截图](manual_20261223_caa1dc11/M09-01.png) · [只读查询与 HTTP](manual_20261223_caa1dc11/database-observation.json#L5-L47) · [接口结果](manual_20261223_caa1dc11/database-observation.json#L139-L162) · [旧链接自动截图](manual_20261223_caa1dc11/original-playlist.png) | 补验复核通过。原片单按主键核对，独立 Chromium 的画面单独归档。 |
| [M10 取关与恢复](../manual-results.md#m10)。取关后两条动态应隐藏，重新关注后应恢复。 | 首轮截图记录关注与取消，查库时关注表为空，恢复关系与动态待补验。[首轮查询](manual_20261221_2270d29d/database-observation.json#L48-L55) | 人工截图中的动态数为 2→0→2，最终只读查询有 `7→3`，评分和短评发布序号分别为 163、164。查询只保留事后状态。[有动态](manual_20261223_caa1dc11/M10-04.png) · [取关后为空](manual_20261223_caa1dc11/M10-05.png) · [再次关注后恢复](manual_20261223_caa1dc11/M10-07.png) · [关系与动态查询](manual_20261223_caa1dc11/database-observation.json#L69-L125) | 补验复核通过。动态中间状态由截图核对。 |
| [M13 记录页保存与导出](../manual-results.md#m13)。刷新、再导入和离线打开后应仍可读取记录与截图。 | 截图和归档原件可确认 JSON 导出。人工刷新恢复、再导入与离线打开缺少逐步记录。[导出截图](manual_20261223_caa1dc11/M13-01.png) | 记录页使用固定基线响应做隔离浏览器回归，覆盖图片持久化和导出等行为。[自动模块日志](manual_page_check.txt) | 保留测试者判定。 |
| [M14 重启后持久化](../manual-results.md#m14)。同一库重启前后应保留账号和个人数据。 | 个人页和首轮只读记录可确认账号数据可读。人工记录缺少停止、启动及前后的进程证据。[个人页](manual_20261223_caa1dc11/M14-01.png) | 隔离库另有数据库和应用重启、备份恢复记录，可以核对恢复前后 16 张表和序列。[自动操作日志](journey.txt) · [数据摘要](restore.json) | 保留测试者判定。 |

## 生成方式与保留位置

| 位置 | 写入方式与用途 |
| --- | --- |
| `tests/` 与本目录 | [完整套件入口](../../../tests/p16/__main__.py)写模块记录和日志，[综合验收记录器](../../../tests/acceptance/audit.py)写逐条断言。运行 `python -B -X utf8 -m tests.report` 时，[报告脚本](../../../tests/report.py)调用完整套件、复制 JSONL、脱敏运行日志并生成 Allure。[人工导入脚本](../../../tests/manual_import.py)从导出原件与复核记录生成截图清单、图文稿和合并面板，校验所选自动结果的字节摘要。本目录留档供复核的日志、JSON 记录、截图和摘要。 |
| `docs/testing/generated/` 与 `docs/testing/allure.html` | `--publish` 用本次通过的自动回归或选定的人工合并成果替换 `generated/`，并同步更新单文件面板。要查新发布的轮次和项数，可读 `generated/evidence/summary.json`。发布命令及防覆盖检查见[重新发布后看哪里](../README.md#重新发布后看哪里)。 |
| 仓库同级的 `NewDouban-materials/` | 本地留存的 `test-runs/routes_final_20261223/report_9ab57e27/` 是本轮自动报告，`test-runs/qa_20261220_e/report_e8e59f23/` 是历史合并的自动底稿，`manual-reviews/manual_20261223_caa1dc11/report_b92a67ac/` 是历史合并产物。同目录下的 `report_d75931bb/` 是本次合并产物。早期失败轮次保留在 `test-runs/`，旧的本地结果保留在 `previous-local-results/`。从仓库单独检出时，可用上表的随附证据核对结果。 |

独立性能专项使用 [`tests.catalog_plans`](../../../tests/catalog_plans.py)，从仓库根目录运行 `python -B -X utf8 -m tests.catalog_plans`。人工操作和复现命令见[人工测试指南](../manual-test.md)与[导入人工结果并重建面板](../README.md#导入人工结果并重建面板)。
