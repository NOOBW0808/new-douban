# 查询性能专项实测

**2026 年 12 月 23 日 22:35:17 至 22:35:54（北京时间）**，在临时 PostgreSQL 14.24 集群中独立运行一次 [`tests.catalog_plans`](../../tests/catalog_plans.py)。10 组对照结果全部一致，10,040 部电影的排序与并列名次也通过了独立校验。下列数据均取自文末的[本轮控制台摘录](#本轮控制台摘录)。

## 测量方法与结果

先在 40 部来源电影中搜索“海”，再追加 10,000 部合成电影和 50 份改名快照。每组先逐行核对结果，再交替执行五轮 `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)`。耗时取 SQL 执行时间中位数，块数取顶层共享命中块数与读取块数之和的中位数，包含重复访问。检索比较全部结果，榜单计时取首页 20 行，局部统计固定取作品号 1–20。

|查询|基准|对照|
|---|---|---|
|片名与标签|目录通用查询 `PAGE`|先过滤候选作品的 `SEARCH`。无索引组在会回滚的事务内移除 `snapshots_chars`，再对比相同的两种写法。|
|高分榜|相关子查询逐个计算领先作品数|生产榜单查询。1,000 部参评时先比对两种查询的全部结果，再计时首页。|
|固定 20 部评分统计|从统一统计视图筛选|用 `LATERAL` 聚合每部作品的投票。|

| 场景 | 返回行数或命中作品数 | 基准耗时（ms） | 对照耗时（ms） | 基准共享块访问数 | 对照共享块访问数 |
|---|---:|---:|---:|---:|---:|
| 原始 40 部中搜“海” | 1 | 1.594 | 0.267 | 406 | 16 |
| 搜“银河” | 147 | 152.172 | 7.159 | 126,387 | 3,800 |
| 搜“银”且同时含标签 1、2 | 147 | 161.499 | 12.457 | 127,275 | 4,937 |
| 搜“银银” | 97 | 110.786 | 2.611 | 126,387 | 1,600 |
| 搜“普通” | 9,704 | 159.455 | 159.332 | 126,387 | 140,917 |
| 搜字面串“河%_É” | 97 | 119.835 | 4.272 | 126,387 | 1,508 |
| 搜“新版” | 50 | 116.873 | 1.310 | 126,387 | 755 |
| 移除字符索引后搜“银河” | 147 | 118.678 | 21.021 | 126,387 | 3,857 |
| 1,000 部参评，取榜单首页 | 20 | 503.852 | 25.753 | 126,828 | 750 |
| 固定 20 部，统计评分（`stats20`） | 20 | 22.768 | 0.170 | 432 | 65 |

- **检索。** “银河”临时移除字符索引后，改写查询仍快于同条件基准。“普通”命中约 96.65%，两种写法的中位耗时只差 0.123 ms，对照多访问 14,530 个共享块。索引使用情况和耗时要结合命中范围判断。
- **榜单。** `rank1000` 先核对 1,000 部作品的全部结果和名次。扩大到 10,040 部后，以评分明细和 Python `Fraction` 独立核对所有作品号及并列名次。全库首页仅测生产查询，中位耗时为 **50.377 ms**。
- **局部统计。** `stats20` 的统一视图和逐片 `LATERAL` 聚合返回相同的 20 行作品号、票数、总星数和五档人数。逐片聚合使用了 `ratings_work_stars`。这 20 部作品按编号选取，与高分榜首页的选取规则不同。

详见[查询策略与复现方法](../query-plans.md)和[数据库专项复核](../database-verification.md#5-索引与排名的复测)。完整自动回归中同名模块的证据另见[该轮日志](evidence/catalog_plans.txt)，评分统计的正确性反例见 [D01–D05](database-experiments.md#固定输入与判定)。

## 本轮控制台摘录

`equal` 后依次为结果规模、基准和对照的（毫秒，块访问数）。计划行中的 `0` 代表基准，`1` 代表对照。保留全部 10 组中位数、全库名次校验和关键计划。表格中的毫秒统一补足三位小数。脚本未输出每次计时明细。

```text
2026-12-23T22:35:17.4049623+08:00
A92756E22BF5B3575A99EA87DAFE90FC32472F65C375346DAE42A410A70713ED .\tests\catalog_plans.py
p05e_test|14.24|0
schema.sql 99ce566f4289ff5d8230b5301d0fba2bd28109179d0f3b1f0b6ff09281aa980b
('PostgreSQL 14.24, compiled by Visual C++ build 1944, 64-bit', 'C')
real40 equal 1 median ms/blocks [(1.594, 406), (0.267, 16)]
GIN bytes 196608
银河 1 ['Aggregate', 'Bitmap Heap Scan', 'CTE Scan', 'Function Scan', 'Limit', 'Nested Loop', 'Sort', 'snapshots_chars', 'source_comments_snapshot_id_position_key', 'source_snapshots_work_id_version_no_key', 'work_directors_pkey', 'work_releases_snapshot_id_release_date_label_key', 'work_tags_snapshot_id_position_key']
银河 equal 147 median ms/blocks [(152.172, 126387), (7.159, 3800)]
银 equal 147 median ms/blocks [(161.499, 127275), (12.457, 4937)]
银银 equal 97 median ms/blocks [(110.786, 126387), (2.611, 1600)]
普通 1 ['Aggregate', 'Bitmap Heap Scan', 'CTE Scan', 'Function Scan', 'Limit', 'Nested Loop', 'Sort', 'snapshots_chars', 'source_comments_snapshot_id_position_key', 'source_snapshots_work_id_version_no_key', 'work_directors_pkey', 'work_releases_snapshot_id_release_date_label_key', 'work_tags_snapshot_id_position_key']
普通 equal 9704 median ms/blocks [(159.455, 126387), (159.332, 140917)]
河%_É equal 97 median ms/blocks [(119.835, 126387), (4.272, 1508)]
新版 equal 50 median ms/blocks [(116.873, 126387), (1.31, 755)]
no_index 1 ['Aggregate', 'Bitmap Heap Scan', 'CTE Scan', 'Function Scan', 'Limit', 'Nested Loop', 'Seq Scan', 'Sort', 'source_comments_snapshot_id_position_key', 'source_snapshots_work_id_version_no_key', 'work_directors_pkey', 'work_releases_snapshot_id_release_date_label_key', 'work_tags_snapshot_id_position_key']
no_index equal 147 median ms/blocks [(118.678, 126387), (21.021, 3857)]
rank1000 equal 20 median ms/blocks [(503.852, 126828), (25.753, 750)]
PASS exact Fraction ranks from votes 10040
rank10040 first 20 median ms 50.377
stats20 0 ['Aggregate', 'Hash', 'Hash Join', 'Seq Scan', 'Sort', 'Subquery Scan', 'works_pkey']
stats20 1 ['Aggregate', 'Nested Loop', 'ratings_work_stars', 'works_pkey']
stats20 equal 20 median ms/blocks [(22.768, 432), (0.17, 65)]
2026-12-23T22:35:54.6962386+08:00
```
