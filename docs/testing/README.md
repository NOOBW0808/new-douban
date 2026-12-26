# 新豆瓣测试

**2026 年 12 月 24 日合并结果**　[Allure 面板](allure.html)共 74 项，59 项来自 12 月 23 日完整自动回归，15 项来自人工验收。面板均显示 `passed`。人工复核通过 13 项，M13、M14 保留测试者判定。[结果总览](results.md) · [合并摘要](evidence/combined_20261224_d75931bb/summary.json) · [证据与复验](evidence/README.md)

## 按课程要求查用例

下表对应任务书第六节。B 编号定位业务场景，T 和 C 编号定位底层自动断言，M 编号定位人工记录。场景页给出输入和通过条件，断言页指向实际请求、SQL 和逐字段结果。人工证据的范围见各用例的复核说明。

|课程要求|业务场景与边界|底层断言|人工与数据库证据|
|---|---|---|---|
|示例数据导入与查询|[B01–B04](test-cases.md#b01) 核对来源元数据、空库建表、首次导入及重复导入|[T1](assertions.md#t1)|[M01](manual-results.md#m01) 浏览来源数据。[导入日志](evidence/import.txt)记录重复执行结果，[追加与回滚日志](evidence/batches.txt)核对失败批次和最新版本。|
|用户注册与登录|[B05–B07](test-cases.md#b05) 核对注册、错密、重名、个人记录归属和退出后的写入限制|[T2](assertions.md#t2)|[M02](manual-results.md#m02)、[M03](manual-results.md#m03)、[M11](manual-results.md#m11)。[用户名唯一约束](assertions.md#t5-10)核对直接写库失败。|
|作品搜索与按标签筛选|[B08–B12](test-cases.md#b08) 核对游客与登录用户、关键词与标签交集、空结果、字面 `%` 和详情字段|[T3](assertions.md#t3)|[M01](manual-results.md#m01)、[目录回归日志](evidence/catalog.txt)、[索引与执行计划对照](performance.md)。|
|评分与短评|[B13–B16](test-cases.md#b13) 核对标记独立、发表、作者修改与删除、越权拒绝及删评后的点赞清理|[T4](assertions.md#t4)|[M04](manual-results.md#m04) 至 [M07](manual-results.md#m07)、[M11](manual-results.md#m11)、[M12](manual-results.md#m12)。[首轮只读查询](database-tests.md#人工库首轮快照)复查删评后数据。|
|数据库约束|[B17–B20](test-cases.md#b17) 核对非法星级、重复打分与点赞、重复关注与自关注等。[B36](test-cases.md#b36) 检查两事务争写同一票|[T5](assertions.md#t5)、[C-01](assertions.md#c-01)|[M08](manual-results.md#m08)、[M10](manual-results.md#m10)记录界面结果。[数据库核验矩阵](database-tests.md#自动核验)列出 SQL 拒绝和并发证据。|
|评分统计|[B21–B25](test-cases.md#b21) 核对增改删后的票数、均分及星级分布，另查失败写入、并列和小数展示|[T6](assertions.md#t6)|[M05](manual-results.md#m05)、[M06](manual-results.md#m06)、[M12](manual-results.md#m12)、[D01–D05](database-experiments.md#固定输入与判定)。|
|社区互动|[B26–B28](test-cases.md#b26) 片单，[B29–B31](test-cases.md#b29) 点赞，[B32–B35](test-cases.md#b32) 关注与动态|[T7a](assertions.md#t7a)、[T7b](assertions.md#t7b)、[T7c](assertions.md#t7c)|[M08](manual-results.md#m08)、[M09](manual-results.md#m09)、[M10](manual-results.md#m10)、[M15](manual-results.md#m15)。[补验后只读查询](database-tests.md#人工库补验后快照)复查原片单、关注关系和未分配用户编号。|

T1-01M 核对 40 份来源元数据和清洗文件。离线解析模块使用合成网页。2026 年 12 月 20 日的[原件清洗复验](source-replay.json)另用本地留存的 40 份 HTML 核对清洗结果，单独记录。

## 从要求核对到实测

| 要核对的要求 | 样本和通过条件 | 实际记录 |
| --- | --- | --- |
| [B04 重复导入](test-cases.md#b04) | 固定的 40 部离线电影导入两次，第二次应复用全部快照。提交后用独立连接核对七张表的行数和内容。 | 40 部均为 `reuse`，前后读回一致。[T1-04](assertions.md#t1-04) · [JSONL 第 4 行](evidence/cases.jsonl#L4) |
| [B22 失败写入后的评分](test-cases.md#b22) | 甲先给 X 投 5 星。甲重复新增 1 星、乙尝试把甲的票改成 4 星后，票数应仍为 1，均分仍为 5.0，五星应仍为 1 票。 | 实测分别为 `409 RATING_EXISTS`、`403 FORBIDDEN`，原始投票、详情、统计与排名均与基线一致。[T6-03](assertions.md#t6-03) · [T6-04](assertions.md#t6-04) · [JSONL 第 65–66 行](evidence/cases.jsonl#L65-L66) |
| [B27 片单权限与重复项](test-cases.md#b27) | 甲向公开片单 2 加入两部电影。乙可以读取，写入、移除和删单应拒绝。甲重复添加作品 1 应保留原推荐语。 | 乙三次写操作均为 `403`，两次读取均为 `200`。甲重复添加为 `409 ITEM_EXISTS`，回读作品 1 的推荐语仍为“推荐1”。[T7a-02](assertions.md#t7a-02) · [T7a-03](assertions.md#t7a-03) · [JSONL 第 76–77 行](evidence/cases.jsonl#L76-L77) |

B27 的生成稿沿用了旧断言标题。越权、重复添加及公开读取的覆盖范围以两条记录的 `steps` 和实际响应为准。评分增改删全过程看[逐票手算与读回](database-tests.md#评分明细与统计对账)。人工补验可查[首轮观察与补验判定](evidence/README.md#人工首测与补验怎样判定)。

## 运行轮次与结果

[测试证据索引](evidence/README.md)按轮次定位原件、日志与截图，也说明随仓库留档、发布产物和本地历史的位置。

|证据|运行范围|查阅位置|
|---|---|---|
|完整自动回归 `routes_final_20261223`|2026 年 12 月 23 日 22:32:18 至 22:41:37（北京时间）。24 个模块、36 个业务场景、96 条底层断言均通过。Allure 将综合验收模块展开为 36 个场景，加上其余 23 个模块，共 59 项。每条断言恰好归属一个场景。|[结果与日志](results.md)、[自动回归摘要](evidence/summary.json)、[运行来源](evidence/provenance.json)|
|人工首测及 12 月 23 日补验|首轮 M01–M14，补验 M09、M10 并新增 M15。合计 15 项，13 项复核通过，M13、M14 保留测试者判定。|[操作指南](manual-test.md)、[逐项复核](manual-results.md)、[图文报告](manual-results.html)|
|本次合并 `report_d75931bb`|将 `routes_final_20261223` 的 59 项和 M01–M15 合并。核对两轮原件、50 张人工截图和 144 个附件，在线与离线均可打开 M09、M10、M15 的详情。|[合并明细](evidence/combined_20261224_d75931bb/combined-summary.json)、[复验记录](evidence/combined_20261224_d75931bb/manual-import-verification.json)、[面板](allure.html)|
|历史人工合并展示|人工导入采用 `qa_20261220_e` 的 59 个自动条目，合并 15 个人工条目后共 74 项，当时面板均显示 `passed`。独立复核结论以逐项复核页为准。导入复验核对原件、50 张人工截图和 142 个 Allure 附件，并在线和离线查看 M09、M10、M15。|[合并摘要](evidence/manual-summary.json)、[导入展示复验](evidence/manual-import-verification.json)、[当时的离线面板截图](evidence/manual-allure-offline.png)|
|独立查询性能专项|2026 年 12 月 23 日 22:35:17 至 22:35:54（北京时间）。10 组先核对查询结果，再计时。全库另核对 10,040 部电影的排序和名次。|[专项实测](performance.md)、[完整回归中同名模块的日志](evidence/catalog_plans.txt)|

项目文档引用的查询耗时与块访问数取自 22:35 专项。完整回归的运行来源记录了命令、Git 提交、当时未提交的修改，以及测试开始和报告生成时的源码摘要。

## 运行完整测试

从仓库根目录运行。按[项目说明](../../README.md)配置 PostgreSQL，并把 pg_dump、pg_restore、createdb、Java 和 Allure 2 CLI 加入 PATH。本机使用 Allure 2.45.0。下列命令中的 python 应指向同一个虚拟环境。

```powershell
python -m pip install -r requirements-test.txt
python -m playwright install chromium
allure --version
python -B -X utf8 -m tests.report
```

每次完整运行都在独立的 PostgreSQL 临时集群中导入 40 部离线电影，结束后释放集群。各轮日志和报告保存在仓库同级的 `NewDouban-materials/test-runs/`，同轮生成页在 `report_*` 下。用 `python -B -X utf8 -m tests.report 轮次名 --existing` 可从已有记录直接重建报告。

### 重新发布后看哪里

只有自动回归完整通过并指定 `--publish`，脚本才会发布报告。自动发布和人工合并发布共用以下规则。

|位置|用途|
|---|---|
|`docs/testing/` 下的整理稿和 `evidence/`|保留本次提交的说明和原始记录。重新发布不会改写[结果总览](results.md)、[性能实测](performance.md)、[数据库反例](database-experiments.md)或它们链接的证据。|
|`docs/testing/generated/`|发布时整体替换。先打开目录内的 `results.md`，其中的 `performance.md` 和 `evidence/catalog_plans.txt` 都来自该次自动回归。|
|[Allure 面板](allure.html)|下载后用浏览器打开。人工服务的在线面板读取同一文件。当前面板含 `routes_final_20261223` 的 59 项自动结果及 15 项人工结果。重新发布后的条目数查 `generated/evidence/summary.json`。|

准备文件失败时保留上一次发布结果。若已有 `generated/` 缺少脚本创建的 `.newdouban-report` 标记，发布会停止，避免覆盖其他材料。运行 `python -B -X utf8 -m tests.report_check` 可在临时目录验证重复发布、轮次隔离和失败恢复。

原有 `./scripts/local.ps1 test` 仍可独立运行基础回归，无需浏览器和 Allure。完整命令另加查询计划实验、浏览器操作、事务回滚及重启恢复。

## 阅读证据

打开 JSONL 后，可按行号或 `case` 字段查找。每行的 `steps` 记录实际请求或 SQL，`expected`、`actual` 和 `result` 分别给出预期、实测和判定。自动验收的甲、乙、丙与 X、Y 使用合成样本，人工记录按该轮的账号和作品核对。[证据索引](evidence/README.md#从判定追到原件)

<a id="四项完善与阅读位置"></a>

## 开始人工验收

在仓库根目录运行 `python -B -X utf8 -m scripts.manual_test`，用浏览器打开 `http://127.0.0.1:8011/testing/`。同一服务的 `/testing/allure.html` 提供在线面板。先按[操作指南](manual-test.md)检查目标片的演示评分基线，再用两个独立浏览器会话完成 M01–M14。两位操作者显示同一昵称时，按用户编号核对身份。M15 可在注册登录后[单独执行](manual-test.md#m15-按编号查找用户与主页)。通过页面填写观察到的实际结果并上传关键截图，可导出带原图的 JSON 和只读 HTML。

[操作指南](manual-test.md)和[页面用例](manual/cases.json)由同一个[用例生成脚本](../../scripts/manual_catalog.py)维护。记录页自动回归使用隔离浏览器和固定只读基线响应。人工结果由填写者另行记录与导出。

|补验用例|操作|实测与复核|
|---|---|---|
|M09 原片单删除|[片单与推荐语](manual-test.md#m09-片单与推荐语)|[删除过程和截图](manual-results.md#m09)、[原主键与电影核对](database-tests.md#人工库补验后快照)|
|M10 主页与关注动态|[关注与动态](manual-test.md#m10-关注与动态)|[取关、恢复关注与动态截图](manual-results.md#m10)、[关系与动态查询](database-tests.md#人工库补验后快照)|
|M15 按编号查找用户|[编号与主页操作](manual-test.md#m15-按编号查找用户与主页)|[有效、非法和未分配编号的结果](manual-results.md#m15)|

## 导入人工结果并重建面板

导入脚本兼容 14 项和 15 项导出。下方命令使用本次补验原件和首轮原件。脚本按用例编号和图片 SHA-256 去重，保留最新导出内的编号，另为首轮独有的截图添加 first- 前缀。复核文件中的两份原件摘要须与实际文件一致。

先逐张复核截图，维护 `manual-review.json` 中的观察和结论，再运行以下命令。自动报告路径应指向已经完整通过的 `report_*` 目录。下例沿用[本次合并](evidence/combined_20261224_d75931bb/combined-summary.json)的输入，执行后会创建新报告。人工时间、测试者判定和复核结论分别记录。

```powershell
python -B -X utf8 -m tests.manual_import docs/testing/evidence/manual_20261223_caa1dc11/source.json --previous docs/testing/evidence/manual_20261221_2270d29d/source.json --automatic-report ../NewDouban-materials/test-runs/routes_final_20261223/report_9ab57e27 --observation docs/testing/evidence/manual_20261223_caa1dc11/database-observation.json --publish
```

导入会在仓库同级 `NewDouban-materials/manual-reviews` 中创建一份新报告。指定 `--publish` 后，脚本将所选自动报告、人工复核稿、截图和合并摘要一起发布。打开 `generated/manual-results.html` 查看图文报告，或查阅 `generated/manual-results.md`。随后若单独发布自动回归，面板和 `generated/` 将只包含该次自动结果。需要合并展示时，重新指定相应的 `--automatic-report` 执行人工导入即可。

运行 `python -B -X utf8 -m tests.manual_import_check` 可检查原件、历史图片合并、缺失用例及状态映射等 10 项性质。[本次展示复验](evidence/combined_20261224_d75931bb/manual-import-verification.json)使用[复验脚本](evidence/manual-import-verification.py)，按这两份原件和 74 项面板核对。以下命令适用于本次发布，重新导入后应换用新报告目录。省略末尾网址时，脚本会临时启动本地静态服务。

```powershell
python -B -X utf8 docs/testing/evidence/manual-import-verification.py ../NewDouban-materials/manual-reviews/manual_20261223_caa1dc11/report_d75931bb docs/testing/evidence/manual_20261223_caa1dc11/source.json http://127.0.0.1:8011/testing/allure.html
```

## 本次测试中修复的问题

首次隔离运行时，Playwright 在临时目录寻找 Chromium，浏览器模块启动失败。现在先保留本机的浏览器安装路径，再切换数据库目录。专项调试中还发现加入片单后会读到电影页的旧内容，改为等待片单标题出现后核对推荐语。初次失败日志留在 qa_20261220_a 目录，正式结果使用完整重跑数据。

本次报告改造的专项自检还修复了测试脚本中的对象共享、Decimal 序列化和新轮次目录冲突。qa_20261220_c 的独立连接超过原 5 秒等待，导入组中断。qa_20261220_d 的 T3 组合筛选曾返回一次 HTTP 500，当时缺少异常类型证据，根因未确认。两轮完整日志及失败报告保留在仓库同级 NewDouban-materials/test-runs 中，未发布为通过结果。

检查 Allure 详情时发现，JSONL 中的 Decimal 字符串与整数预期被报告生成器误标为不一致，均分的尾零位数也可能不同。现已按预期数值类型和“精确均分”字段采用 Decimal 比较，正文、用户名、布尔值及一位小数展示保持原语义。底层业务断言的真实判定未改变，原始证据不改写。展示结果已用该轮完整的 96 条证据复核。

完整套件现在明确使用 `NEWDOUBAN_CONNECT_TIMEOUT=15`，应用默认值仍为 5 秒。综合验收仅在尚未建立连接的 OperationalError 上重试最多 3 次，重试会写入日志。HTTP 500 不自动重试，也不会被改为通过。查询性能由 EXPLAIN ANALYZE 单独测量，连接等待不计入 SQL 计时。原 5 秒条件下的偶发问题仍保留为环境与稳定性限制。
