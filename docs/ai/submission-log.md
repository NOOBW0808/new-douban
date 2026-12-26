# 新豆瓣提交版 AI 使用日志

[AI 材料目录](README.md) · [提示词来源与三条修正链](prompts.md#review-refresh-inputs) · [逐任务历史](usage-log.md) · [整理与复核范围](README.md#documentation-check)

本页对应任务书第五节，选取 2026 年 12 月 17–18 日开发和 12 月 23 日交付核对中的代表任务。AI 编号沿用历史过程日志。验证栏链接当时留存的输出或后续归档，并注明适用范围。现行实现以 [P17 升级说明](../upgrade-p17.md)和[数据库设计](../database-design.md)为准。

| 任务 | 工具 | Prompt | AI 产出 | 是否修改 | 修改内容与执行者 | 留存验证 |
| --- | --- | --- | --- | --- | --- | --- |
| [AI-002–AI-005 保存、解析和清洗电影网页](usage-log.md#ai-002) | Codex、PowerShell、Python、Beautiful Soup、unittest | [008 修正缺页与解析](prompts.md#prompt-008)、[009 清洗 40 部电影](prompts.md#prompt-009) | 离线解析器、清洗脚本和电影 JSON。 | 是 | 本人用浏览器保存原件并补齐《杀死比尔》。AI 修正介绍换行导致评分下限漏读的问题，编写清洗脚本和测试。 | [离线解析输出](../testing/evidence/source_check.txt)、[40 份原件重放结果](../testing/source-replay.json) |
| [AI-010–AI-019 确定模型、核对需求并建表](usage-log.md#ai-010) | Codex、T3 会话记录、PostgreSQL、psql | [019 汇总三组设计回答](prompts.md#prompt-019)、[022 检查设计与原需求冲突](prompts.md#prompt-022)、[023 建表](prompts.md#prompt-023) | 逻辑模型、数据字典和 PostgreSQL DDL。 | 是 | 本人决定分别保存评分和短评，确认评分联合主键和统计视图。AI 按决定整理模型、将 `ended_at` 改为带时区时间戳，并编写 DDL。 | [数据库专项复核](../database-verification.md)、[SQL 断言运行输出](../testing/evidence/sql.run.txt) |
| [AI-025 把清洗后的数据导入 PostgreSQL](usage-log.md#ai-025) | Codex、Python、psycopg、PostgreSQL、Uvicorn | [032 导入并启动后端](prompts.md#prompt-032)、[033 用异常数据查回滚](prompts.md#prompt-033) | 事务导入器、快照复用和回读校验，FastAPI 连接数据库。 | 是 | 本人确认导入范围，并要求核对重复导入及异常回滚。AI 写入导入脚本、授权和启动检查。 | [导入检查输出](../testing/evidence/import_check.txt)、[当前来源与导入说明](../source.md) |
| [AI-026–AI-033 实现 API 并联调页面](usage-log.md#ai-026) | Codex、FastAPI、TestClient、PostgreSQL、Playwright、Chromium | [034 游客搜索与详情](prompts.md#prompt-034)、[039 接入账号与目录](prompts.md#prompt-039)、[054–055 双账号刷新与复测](prompts.md#review-refresh-inputs) | 游客检索、账号和业务路由，浏览器联调记录。 | 是 | AI 将账号和目录接入统一服务，按本人要求复查并修正[刷新后的作者识别](#review-refresh)。 | [模块联调输出](../testing/evidence/m2_check.txt)、[后续浏览器回归输出](../testing/evidence/journey.txt) |
| [AI-012、AI-016、AI-029 统计、榜单和独立复算](usage-log.md#ai-029) | Codex、Python、PostgreSQL、FastAPI | [020 同分的两人各算一票](prompts.md#prompt-020)、[042 统计与榜单](prompts.md#prompt-042)、[043 从明细复算](prompts.md#prompt-043) | 详情和统计接口复用评分视图，榜单使用精确均分，另有按评分明细复算的脚本。 | 是 | 本人确认普通视图、各星级人数和一位小数的展示规则，给出增改删的手算例。AI 分轮实现统计、榜单和独立复算，后续由 AI-045 补入票数比较。 | [评分复算输出](../testing/evidence/ratings.reconcile.txt)、[榜单运行输出](../testing/evidence/ratings.ranking.txt) |
| [AI-034、AI-044 七类验收与换库复验](usage-log.md#ai-034) | Codex、PowerShell、Python、PostgreSQL、Uvicorn | [056–058 七类验收与统计误报](prompts.md#rating-comparison-inputs)、[070–072 换库复验](prompts.md#package-recheck-inputs) | 七类验收用例、结果记录、交付包与原件重放两种验证方式。 | 是 | AI 按本人追问修正 [T6-07 的均分比较](#rating-comparison)，按本人对原件留存的决定[增加包内复验模式](#package-recheck)。 | [历史换库记录](usage-log.md#ai-044)、[现行验收输出](../testing/evidence/acceptance.txt)、[逐条断言](../testing/assertions.md) |
| [AI-045 规则迭代和隔离库升级](usage-log.md#ai-045) | Codex、PowerShell、Python、PostgreSQL、Node | [073 筛选与动态](prompts.md#prompt-073)、[074 排名与用户名](prompts.md#prompt-074)、[078–082 小数、自赞与升级](prompts.md#prompt-078) | P16 规则调整、升级脚本和隔离库升级结果。P17 后续移除了评分与短评历史表。 | 是 | 本人确认标签全匹配、按当前关注显示动态、榜单同均分按票数等规则。AI 改查询、接口和测试，增加整数星值校验、防自赞和升级事务。 | [P16 历史任务](usage-log.md#prompt-082)、[留存升级输出](../testing/evidence/upgrade.txt)、[现行 P17 升级](../upgrade-p17.md) |
| [AI-046 核对回归和提交清单](usage-log.md#ai-046) | T3 Code 中的 Codex、PowerShell、Markdown 文件检查 | [083 核对回归与清单](prompts.md#prompt-083)、[084 补整尚缺材料](prompts.md#prompt-084) | 提交材料清单、自动结果和人工资料的来源说明。 | 是 | 本人提出核对和补整要求。AI 整理清单与当时的文档草稿，标出最终提交号、远端同步和课程平台状态待确认。该轮结论引用既有运行记录。 | [12 月 23 日自动回归来源](../testing/evidence/provenance.json)、[人工逐项复核](../testing/manual-results.md)、[历史合并面板摘要](../testing/evidence/manual-summary.json) |

早期交接单有缺失，部分设计问答后来补录。每个 Prompt 的来源见[索引](prompts.md#review-refresh-inputs)。表中的本人贡献依据日志记载的实际决策、操作、追问和反馈。

## 三次修正如何复核

<a id="review-refresh"></a>

### AI-033 短评刷新后丢失编辑入口

第一轮 Playwright 脚本从甲的个人记录找电影 X，但甲只记录过 Y，AI 改从电影库进入 X。本人接着要求一个账号写短评、另一个账号点赞，双方刷新后分别检查赞数和能看到的按钮。第二轮里乙仍看到自己的短评有 1 个赞，但编辑入口消失，甲的刷新检查停在待复测状态。[第一轮记录](usage-log.md#prompt-053) · [双账号检查与发现](usage-log.md#prompt-054) · [输入来源](prompts.md#review-refresh-inputs)

页面原先在身份更新前就渲染短评，第一次渲染时无法识别乙是作者。本人要求修好后用原来两个账号从头复跑。AI 将当前这次页面加载取得的账号传给短评渲染，按账号编号与短评作者编号是否相同决定显示编辑或点赞控件，并补上两账号刷新后的检查。[修改记录](usage-log.md#prompt-055) · [短评渲染实现](../../app/web/assets/site.js)

P12 历史日志记载第三轮跑完 A–H 八组，21 次页面操作结果用独立 SQL 核对。乙刷新后仍可编辑，甲可点赞，乙删除短评后甲刷新看不到该条，关联点赞归零。12 月 23 日的浏览器输出另有发评、编辑、重复点赞和游客没有编辑入口的记录，可与 P12 的双账号刷新复测相互参照。八组和 21 次的计数取自 P12 历史日志。[P12 复测记录](usage-log.md#prompt-055) · [后续浏览器回归](../testing/evidence/journey.txt)

<a id="rating-comparison"></a>

### AI-034 T6-07 报错来自均分比较

首轮七类验收通过 93/94。唯一失败是 T6-07：乙删掉对电影 X 的评分后只余甲的 1 星。数据库返回的原始均分与预期数值均为 1，检查器按字符串比较，尾零位数不同即判失败。本人追问两个值为何不等，并要求修正后重跑，页面的展示分仍须为 `1.0`。[首轮结果](usage-log.md#prompt-056) · [误报判断](usage-log.md#prompt-057) · [输入来源](prompts.md#rating-comparison-inputs)

AI 改的是验收脚本 `tests/acceptance/stats.py`。它将原始 `avg_stars` 转为 `Decimal` 后按值比较，`display_stars` 仍按文本精确匹配，人数和各星档断言继续执行。这样可接受数值 1 的不同序列化形式，同时仍能查出展示值丢掉一位小数的问题。[改动记录](usage-log.md#prompt-058) · [比较实现](../../tests/acceptance/stats.py)

历史日志记载复跑为 94/94，另列 1 项并发通过。12 月 23 日留存的 T6-07 公开断言及其 JSONL 给出后续轮次的数据：X 剩 1 人、原始均分为 1、展示分为 `1.0`、一星档 1 人，独立计算与详情、统计接口、榜单的数值一致。首轮失败与修复后的早期计数见过程日志，公开断言对应后续归档轮次。[早期复跑](usage-log.md#prompt-058) · [现行 T6-07 与原始响应](../testing/assertions.md#t6-07)

<a id="package-recheck"></a>

### AI-044 只拿提交包时能复核什么

本人要求按交付清单另建临时目录和空库，只使用清单内文件验证安装、导入、启动和搜索。AI 在同一台机器的临时副本中启动服务并用“比尔”找到《杀死比尔》。首次清单缺少原始 HTML，T1 的 4 项未执行，其余 90 项及单列并发通过。[首次复验记录](usage-log.md#prompt-070) · [输入来源](prompts.md#package-recheck-inputs)

本人决定将原始网页保留在本地，要求分别运行包内核对和原件重放。AI 加入 `--package`，以 T1-01M 检查 40 部电影的来源元数据。严格模式运行 T1-01，需要本地 HTML 才能逐份重放并核对清洗结果。历史日志记载两个模式各通过 94 项，另列并发各通过 1 项。本人追问两轮是否还有差异，AI 复核了再次出现的 T6-07 尾零差异，采用与 AI-034 同一比较口径。公开的包内输出、原件重放文件及同机复验日志分别记录各自的输入和轮次。[两模式结果](usage-log.md#prompt-071) · [差异复查](usage-log.md#prompt-072) · [复核方法](../source.md#如何复核) · [公开包内输出](../testing/evidence/acceptance.txt) · [原件重放结果](../testing/source-replay.json)
