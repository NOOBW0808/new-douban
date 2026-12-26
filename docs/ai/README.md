# 新豆瓣 AI 使用材料

课程验收从[提交版 AI 使用日志](submission-log.md)开始，对应任务书第五节。

| 材料 | 可查内容 |
| --- | --- |
| [提交版 AI 使用日志](submission-log.md) | 按代表任务记录工具、Prompt、产出、是否修改、怎么改及由谁执行，并链接留存的验证记录。 |
| [历史过程日志](usage-log.md)与[完整 Prompt 索引及来源说明](prompts.md) | 按 46 个任务、84 条提示词回查开发过程、本人设计问答、四条有明确标记的用户原话及三条重点修正链。 |
| [整理与复核范围](#documentation-check) | 记录编号、双向链接、原话一致性、历史稿基线摘要及业务证据抽查来源。 |

目录分工参考 [Ziccc1 一期 AI 目录](https://github.com/Ziccc1/mongodb-survey-system/blob/main/docs/ai/README.md)和 [Ziccc1 二期 3308dc6 的 AI 目录](https://github.com/Ziccc1/mongodb-survey-system-phase2/blob/3308dc6d26d7244a283d9cce5b43ab54e7a2fd65/docs/ai/README.md)。

2026 年 12 月 17–18 日的开发和 12 月 23 日的材料核对主要使用 T3 Code 中的 Codex。本人选择电影作为范围、保存网页、回答数据库设计问题、给出评分算例并确认业务规则。AI 提供设计选项和分阶段提示词，编写和修改采集与导入脚本、SQL、接口、页面、测试和文档。本人把任务要求转给执行会话，并根据结果继续追问或要求修改。

## 按阶段找任务和提示词

| 阶段 | 使用日志 | Prompt |
| --- | --- | --- |
| 作业要求、电影网页和离线清洗 | [AI-001–AI-005](usage-log.md#part-1) | [001–011](prompts.md#part-1) |
| 数据库方案与三组问答 | [AI-006–AI-018](usage-log.md#part-2) | [012–022](prompts.md#part-2) |
| 建表、接口与数据库复验 | [AI-019–AI-024](usage-log.md#part-3) | [023–031](prompts.md#part-3) |
| 数据入库、接口和页面联调 | [AI-025–AI-033](usage-log.md#part-4) | [032–055](prompts.md#part-4) |
| 七类测试和文档复核 | [AI-034–AI-037](usage-log.md#part-5) | [056–062](prompts.md#part-5) |
| 材料审阅与换库复验 | [AI-038–AI-044](usage-log.md#part-6) | [063–072](prompts.md#part-6) |
| 规则调整和隔离库升级 | [AI-045](usage-log.md#ai-045) | [073–082](prompts.md#part-7) |
| 回归结果与提交材料核对 | [AI-046](usage-log.md#ai-046) | [083–084](prompts.md#part-8) |

<a id="decisions"></a>

## 本人确认的设计

| 判断与实施 | 复核材料 |
| --- | --- |
| 标记、评分和短评分开保存。本人确认用用户与作品作评分的联合主键，删分后可重评。一个人可写多条短评，每条按自己的编号接受点赞。AI 建表并实现增改删。[AI-010](usage-log.md#ai-010)、[AI-011](usage-log.md#ai-011) | [DDL](../../db/schema.sql)、[评分与短评断言](../testing/assertions.md#t4)、[数据库核验](../testing/database-tests.md) |
| 本人确认采用 AI 提议的普通视图，先按作品聚合站内评分。两人各给 4 星应算两票。来源参考分及短评按快照保留。AI 用评分明细复算，再与详情、榜单和接口对照。[AI-012](usage-log.md#ai-012)、[AI-016](usage-log.md#ai-016)、[Prompt 020](prompts.md#prompt-020) | [聚合对照实验](../testing/database-experiments.md)、[统计断言](../testing/assertions.md#t6) |
| 本人决定把推荐语放在片单明细。删单只清理该片单的明细，重复收录保留原推荐语。AI 实现约束及接口。[AI-011](usage-log.md#ai-011)、[AI-017](usage-log.md#ai-017) | [社区实现](../../app/community/__init__.py)、[人工复核 M09](../testing/manual-results.md#m09) |
| 本人后来要求按当前关注关系显示现存内容、标签筛选全部命中、同均分先比票数，并按忽略大小写的用户名匹配。AI 修改查询、页面及回归用例。[早期问答](usage-log.md#ai-013)、[Prompt 073](prompts.md#prompt-073)、[Prompt 074](prompts.md#prompt-074) | [目录查询](../../app/catalog/queries.py)、[动态查询](../../app/social/queries.py)、[业务场景](../testing/test-cases.md) |

## 发现的问题与修正

| 发现与处理 | 复核材料 |
| --- | --- |
| 详情页跳转到验证页面后，本人改用浏览器保存并补齐《杀死比尔》。旧解析器遇到简介换行时漏读评分下限，AI 按追问修改解析并复核 40 部电影。[AI-002](usage-log.md#ai-002)、[AI-004](usage-log.md#ai-004)、[Prompt 008](prompts.md#prompt-008) | [解析脚本](../../scripts/collect.py)、[40 份原件重放](../testing/source-replay.json) |
| 页面刷新后作者编辑按钮消失。本人要求用两个账号复查，AI 改用本次页面加载取得的账号判断作者。[发现问题](usage-log.md#prompt-054)、[Prompt 055](prompts.md#prompt-055)、[修复结果](usage-log.md#prompt-055) | [页面代码](../../app/web/assets/site.js)、[后续浏览器回归](../testing/evidence/journey.txt) |
| 原始均分相同但尾零位数不同，旧检查器判失败。本人要求保留展示的一位小数，AI 改为数值比较原始均分、文本比较展示分。[AI-044 的处理](usage-log.md#prompt-072)、[Prompt 072](prompts.md#prompt-072) | [统计测试](../../tests/acceptance/stats.py)、[T6](../testing/assertions.md#t6) |
| 按交付清单换目录复验时缺少原始网页。本人决定保留本地网页，AI 增加 `--package`，随仓库材料可做 T1-01M 元数据核对。完整 HTML 重放还需要本地原件。[AI-044](usage-log.md#ai-044)、[Prompt 070–071](prompts.md#prompt-070) | [验收入口](../../tests/acceptance/__main__.py)、[来源复核](../source.md) |
| 旧评分列会先将小数舍入。本人要求补测小数和自赞，并在隔离库试迁移。AI 加入整数检查和防自赞触发器，验证冲突回滚、旧数据保留和重复升级。[AI-045 的处理](usage-log.md#prompt-078)、[Prompt 078–082](prompts.md#prompt-078) | [P16 升级](../upgrade-p16.md)、[升级回归](../testing/evidence/upgrade.txt) |

## 历史记录与证据范围

- 开发记录取自 V10 日志与提示词，部分早期交接缺失，部分问答后来补录。日志保留底本行号，仓库提供可公开查阅的记录和证据链接。
- [P16 调整](usage-log.md#ai-045)记录当时的测试和迁移范围。交付结构以 [P17 升级说明](../upgrade-p17.md)与[现行数据库设计](../database-design.md)为准。
- [AI-046](usage-log.md#ai-046)核对了 2026 年 12 月 23 日的 `routes_final_20261223` 自动回归。[自动结果](../testing/results.md)和[运行来源](../testing/evidence/provenance.json)对应当时含未提交改动的工作区。[人工逐项复核](../testing/manual-results.md)记录 13 项复核通过，M13、M14 保留测试者判定。[历史合并面板摘要](../testing/evidence/manual-summary.json)使用 `qa_20261220_e` 的自动结果。文档整理沿用这些既有记录。

<a id="documentation-check"></a>
## 文档整理与复核范围

2026 年 12 月 24 日记录的静态核验以 Python 提取标题和显式锚点，核对 AI-001–AI-046 共 46 个历史任务、Prompt 001–084 共 84 条提示词及底本对应锚点，确认编号连续且唯一，并逐项检查 84 对 Prompt 与结果的双向链接。原话 019、022、083、084 与底本摘录逐条比对，四条正文一致，其余 80 条保留转述标记。原话摘录没有盘符路径、用户目录或本机文件链接。简化前扫描 docs/README.md 与 docs/ai/ 共 8 个 Markdown 文件，记录 524 处可定位的本地链接，其中 346 处含片段，并核对提交版与提示词索引的三组双向入口及历史日志沿用的测试结果锚点。这些数字描述简化前的检查范围，不代表简化后的链接总数。

整理前记录的两份历史稿 SHA-256 基线如下。它们用于识别当时底本，Prompt 索引在本次合并后已有变更，因此此处不是当前文件校验和。

| 历史底本 | SHA-256 |
| --- | --- |
| usage-log.md | e488a3b4e560f58e1d696dd5837a2bc1dfe4bf1125a717ff8b51d7dbfc8486d5 |
| 合并前的 prompts.md | c2023f330ed7bc72832cd2f4553a2c8e92b768f8262851f59a26e4c8c64ba37f |

业务证据抽查所用的既有材料和核对范围如下。引用用于回查历史运行记录，不表示本次重新执行了全部业务测试。

| 对应任务 | 留存文件与核对项 |
| --- | --- |
| 来源解析和导入 | [原件重放 JSON](../testing/source-replay.json)记录 40 份输入、40 部电影和字段一致判定。[导入输出](../testing/evidence/import_check.txt)记录复用及异常整批回滚。 |
| PostgreSQL 模型与评分复算 | [SQL 输出](../testing/evidence/sql.run.txt)保留建表断言，[复算输出](../testing/evidence/ratings.reconcile.txt)可核对逐票计算过程与 API 数据。 |
| AI-033 双账号刷新 | [P12 复测](usage-log.md#prompt-055)记录第三轮 A–H 和 21 次 SQL 核对。现行[短评渲染](../../app/web/assets/site.js)使用传入账号编号判断作者，[后续浏览器输出](../testing/evidence/journey.txt)记录编辑、重复点赞和游客入口检查。 |
| AI-034 T6-07 | [历史首轮与复跑](usage-log.md#prompt-056)记录 93/94 与 94/94。静态读取[验收比较函数](../../tests/acceptance/stats.py)并执行其纯比较逻辑，确认 1.0000000000000000 与 1.00000000000000000000 数值相等，展示分 1 与 1.0 文本不同，原始数值不同仍会判失败。[现行 T6-07](../testing/assertions.md#t6-07)保留尾零差异和判定。 |
| AI-044 包内与原件复验 | [P15 历史结果](usage-log.md#prompt-071)记录同机副本的两种模式。[现行验收输出](../testing/evidence/acceptance.txt)有包内 T1-01M 通过记录，[原件重放](../testing/source-replay.json)记录逐份 HTML 检查。 |
| 规则迭代 | [P16 历史任务](usage-log.md#prompt-082)记录隔离库升级范围，[P17 升级说明](../upgrade-p17.md)说明现行规则和结构。 |
| 回归和交付 | [自动汇总](../testing/evidence/summary.json)与[运行来源](../testing/evidence/provenance.json)对应 routes_final_20261223。另查[历史合并摘要](../testing/evidence/manual-summary.json)，其自动底稿为 qa_20261220_e。 |

同学仓库正文复核曾打开 11 个仓库的 15 份非首页正文，核对固定提交、行范围与实际内容。问题条目参考 Ferrari2006 将现象、修正和验证范围写在同一处的做法；来源索引参考 Rbmmmm 将应用缺陷和测试问题分别归因的做法；运行范围参考 xuxAkiss 将实际执行与事后查阅分开写的做法。[Ferrari2006 二期问题](https://github.com/Ferrari2006/mongodb-survey-system/blob/18ab20652fdca02749d6b79c1bae76c842074fc4/ai_logs/2026-10-23-stage2-review.md#L3-L29) · [Rbmmmm 二期验收](https://github.com/Rbmmmm/ecnu-dbms-2026-pj1/blob/79bc4089f8699a7bebb2e3b8203652a05a6f6f38/提交文档/第二阶段/AI使用日志.md#L65-L82) · [xuxAkiss 二期过程](https://github.com/xuxAkiss/database-lab1/blob/00053ea3f61fcf62b3f3c93de317d904d1bc76b1/docs/ai-development-log-stage2.txt#L613-L626)
