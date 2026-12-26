# 自动回归与人工验收结果

**2026 年 12 月 24 日合并发布**　[Allure](allure.html)显示 74 项通过，含 59 项自动结果和 15 项人工记录。本次沿用已完成的回归和人工记录，只重新合并与复验展示。

|核对内容|结果|证据|
|---|---|---|
|自动结果与附件|来自 `routes_final_20261223/report_9ab57e27`。59 个结果文件及 65 个自动附件与原件一致。|[合并明细](evidence/combined_20261224_d75931bb/combined-summary.json)|
|人工验收|测试者判定 15 项通过。M09、M10 补验及 M15 新增测试均复核通过。共 13 项复核通过，M13 缺少刷新、再导入和离线打开的逐步记录，M14 缺少人工重启前后记录，两项保留测试者判定。|[逐项复核](manual-results.md) · [只读观察与截图](evidence/README.md#人工首测与补验怎样判定)|
|合并展示|共 144 个附件。两轮人工截图去重后为 50 张，图文页全部加载。在线及离线打开 M09、M10、M15 并展开 M09 的截图，未发现页面脚本错误。|[合并摘要](evidence/combined_20261224_d75931bb/summary.json) · [复验记录](evidence/combined_20261224_d75931bb/manual-import-verification.json)|

## 完整自动回归

`routes_final_20261223` 于 2026-12-23T22:32:18+08:00 开始，2026-12-23T22:41:37+08:00 结束，总耗时 558.514 秒。环境为 P17、`douban_p13a`、PostgreSQL 14.24、Windows、Python 3.14.7、psycopg 3.3.4、uvicorn 0.48.0，数据库连接超时为 15 秒。

模块通过 24/24，其中综合验收的 [36 个业务场景](test-cases.md)和 [96 条底层断言](assertions.md)全部通过。Allure 的自动部分展开综合验收模块后共展示 59 项，即 36 个场景和其余 23 个模块。[模块时间与判定](evidence/modules.jsonl)、[汇总数据](evidence/summary.json)和[运行来源](evidence/provenance.json)可用于复核。

本轮以 Git 提交 `7e5b4e1` 及运行时工作区为被测版本。复核时一起查看 `git_status` 和 `source_sha256`，其中包括当时未提交的测试源码。运行开始与报告生成时纳入对照的源码摘要相同。[完整命令与版本记录](evidence/provenance.json)

[按课程七类查用例](README.md#按课程要求查用例) · [测试证据索引](evidence/README.md) · [随附的本轮 Allure 面板](allure.html) · [数据库专项](database-tests.md) · [独立人工验收](manual-results.md)

## 模块结果

|模块|输入|预期及操作|实际结果节选|判定与日志|
|---|---|---|---|---|
|upgrade · 迁移及兼容性|P15 旧库与冲突样本|检查迁移、旧数据与新接口|PASS seed {'users': 2, 'ratings': 80, 'reviews': 80} repeat {'users': 0, 'ratings': 0, 'reviews': 0} 40 details and ranking, 40 source score|[PASS](evidence/upgrade.txt)|
|import · 初始化|40 部离线电影|连续导入两次，复用快照|COMMIT 40 new 0|[PASS](evidence/import.txt)|
|batches · 追加与重启|损坏 JSON、99001 的两个版本|检查整批回滚、重放和重启后最新版本|PASS invalid JSON, atomic rollback, append, replay, reboot and seed|[PASS](evidence/batches.txt)|
|source_check · 离线来源解析|临时 HTML、缺字段和重复短评号|有效样本通过，异常样本被拒|PASS offline source checks; temporary archives removed|[PASS](evidence/source_check.txt)|
|import_check · 导入一致性|合成电影及异常批次|核对版本与失败回滚|PASS real unchanged (40, 40, 75, 50, 18, 104, 200)|[PASS](evidence/import_check.txt)|
|common_check · 数据库连接|不同配置和角色|核验权限与隔离级别|PASS nd_real_loader no user or review inserts|[PASS](evidence/common_check.txt)|
|startup_check · 服务启动|40 部电影、GET /health|逐片读回，健康检查 200|PASS HTTP server stopped|[PASS](evidence/startup_check.txt)|
|test_seed_demo · 演示数据|内置快照和两个演示账号|核对重复初始化与冲突|PASS 40 movies, 2 demo users, 80 ratings, 80 reviews, login denied, like, replay, rollback|[PASS](evidence/test_seed_demo.txt)|
|auth · 账号回归|校验用户名、会话及并发注册|重复注册仅一个成功，过期会话失效|PASS P08 T2-01..07 including T5 username checks|[PASS](evidence/auth.txt)|
|catalog · 目录回归|片名、标签及分页参数|检查组合条件与分页边界|PASS P07 T3-A through T3-G, guest only. Restored douban_p07.|[PASS](evidence/catalog.txt)|
|community · 社区回归|两人操作短评、点赞及片单|核对所有权、重复写和删除联动|PASS P10 T7a T7b T5|[PASS](evidence/community.txt)|
|social · 关注回归|关注关系及动态游标|检查可见性与分页|PASS P11 social requests 105 {200: 48, 201: 7, 401: 10, 403: 2, 404: 2, 409: 1, 422: 35}|[PASS](evidence/social.txt)|
|ratings.write · 评分写入|同人同片并发提交|只保留一票|PASS P09 T4/T5 ratings|[PASS](evidence/ratings.write.txt)|
|ratings.ranking · 排名回归|并列及跨页样本|准确排序及并列名次|PASS P09 R5 rankings and stats|[PASS](evidence/ratings.ranking.txt)|
|ratings.reconcile · 统计对账|并发增改删|按评分明细重算，分布和均分一致|PASS P09 T6 all steps|[PASS](evidence/ratings.reconcile.txt)|
|m2_check · 跨模块集成|多用户与电影样本|执行 M2 集成脚本并核对断言|PASS M2|[PASS](evidence/m2_check.txt)|
|m3_check · 全链路回归|HTTP 会话、多用户读写|执行 M3 集成脚本并核对断言|PASS M3|[PASS](evidence/m3_check.txt)|
|acceptance · 综合验收|独立样本与双事务|完成逐条核验|PASS P13A|[PASS](evidence/acceptance.txt)|
|sql.run · SQL 专项|临时库执行 checks.sql|约束、排名和统计结果符合脚本预期|PASS temporary cluster stopped and removed|[PASS](evidence/sql.run.txt)|
|report_check · 报告生成器自检|场景映射、数值序列化、预期与实际差异、HTML 转义和缺失项|9 项自检全部通过，96 条断言恰好覆盖一次|OK|[PASS](evidence/report_check.txt)|
|manual_page_check · 人工记录页回归|隔离浏览器上下文，当前目录的页面及固定只读基线响应|15 项默认待测，旧版 14 项导入保留记录，M15 初始未测试，支持图片保存、刷新及 JSON/HTML 导出|PASS 15 manual cases, numbered steps, baseline display, file and clipboard paste screenshot persistence, JSON/HTML export, legacy 14 results|[PASS](evidence/manual_page_check.txt)|
|db_experiments · 数据库错误写法对照|两票同为 4 星、两标签、三短评、零票电影|错误联表计为 12 票，DISTINCT 星级漏为 1 票，正确查询为 2 票且保留零票电影|PASS 5 database comparison experiments, temporary cluster removed|[PASS](evidence/db_experiments.txt)|
|catalog_plans · 查询性能|40 部电影追加 10,000 部，五轮交替执行|查询结果相等，10,040 个名次逐项一致|10 组对照结果一致，全部名次核对通过。计时见[22:35 专项实测](performance.md)|[PASS · 回归日志](evidence/catalog_plans.txt)|
|journey · 09 浏览器与恢复|两个 Chromium 会话、霸王别姬、2→5 星、短评、点赞、关注、片单|3 人 4.0→5.0，重复赞仍 1，编号查询直达主页，关注与粉丝名单同步，动态 2→0→2→0→2，重启及恢复后 16 表与序列一致|PASS 备份恢复至新库，16 表行数、内容摘要与序列一致，原库不变|[PASS](evidence/journey.txt)|

<a id="同日专项与人工面板"></a>

## 查询专项与历史人工面板

- `catalog_plans` 的模块日志属于完整回归。项目文档中的耗时与共享块访问数引用 2026 年 12 月 23 日 22:35 的[独立专项控制台摘录](performance.md#本轮控制台摘录)。
- 历史人工合并展示使用 `qa_20261220_e` 的 59 个自动条目。合并展示的 74 项见[当时的人工导入摘要](evidence/manual-summary.json)，人工结论见[逐项复核](manual-results.md)。

## 报告发布失败怎么复验

完整回归的 [report_check 日志](evidence/report_check.txt)列出当时通过的 9 项检查。2026 年 12 月 24 日合并复验时，单独运行 `python -B -X utf8 -m tests.manual_import_check`，10 项通过。另运行 `python -B -X utf8 -m tests.report_check`，13 项通过，其中 4 项发布检查使用临时目录中的合成报告。

| 固定输入与故障 | 通过条件 | 自检结果 |
| --- | --- | --- |
| 先发布 `first`，准备 `second`。一轮模拟替换面板被拒，另一轮删去 `second` 的性能页。 | 分别抛出 `PermissionError` 和 `FileNotFoundError`，`generated/results.md` 与面板仍能读取 `first`，临时发布目录已清理。 | 两类失败均符合断言。[失败回退用例](../../tests/report_check.py#L87-L97) |
| 先以 `first` 发布合并面板，再尝试把同一人工结果配到 `second`，最后只发布 `second` 的自动结果。 | 错配被拒并保留合并面板。自动发布成功后只剩 `second` 的 59 项，旧人工图文稿、摘要及归档目录已清除。 | 两段行为均符合断言。[轮次切换用例](../../tests/report_check.py#L47-L73) |

这两项使用脚本构造的标记文件和受控故障，核验发布文件与面板的替换、回退及轮次归属。业务用例结论仍查上表所列运行日志。
