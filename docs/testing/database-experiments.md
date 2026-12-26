# 评分统计实验与错误写法对照

**同一部电影有两张 4 星票。** 直接联接标签和短评会得到 12 票、48 星，均分仍为 4。按星级去重又只剩 1 票、4 星。核对人数、总星数和零票电影，才能发现单看均分会漏掉的错误。

课程要求同一用户对同一作品至多保留一票，新增、修改和删除后的人数、均分及星级分布准确。本项目用 [`ratings` 联合主键和 `work_rating_stats` 视图](../../db/schema.sql)落实这些规则。

## 固定输入与判定

1. [实验脚本](../../tests/db_experiments.py)在独立数据库中建立[合成电影](../../tests/import_check.py) X（作品号 1）和 Y（作品号 2）。X 有两个标签，甲、乙各投 4 星，甲写两条站内短评，乙写一条。Y 没有站内投票。提交后五组查询共用这份初态。
2. 手算可得 X 有 2 票，总星数为 4 + 4 = 8，均分为 8 ÷ 2 = 4。Y 有 0 票，总星数记 0，均分为 `NULL`。两部都应出现在作品统计中。
3. 逐项比较脚本预设值和查询输出。D01、D02、D04 故意使用错误写法，PASS 表示预期的偏差成功复现。D03、D05 按手算结果判定。

| 编号 | 核验内容 | 预期输出 | 实际输出 | 判定 |
|---|---|---|---|---|
| D01 | 联接后直接计票 | X 为 12 票、48 星、均分 4 | X 为 12 票、48 星、均分 4 | PASS |
| D02 | 按星级去重 | X 为 1 票、4 星 | X 为 1 票、4 星 | PASS |
| D03 | 先聚合，再左联 | X 为 2 票、8 星、均分 4。Y 为 0 票、0 星、均分 NULL | X 为 2 票、8 星、均分 4。Y 为 0 票、0 星、均分 NULL | PASS |
| D04 | 作品与评分内联 | 仅 1 部，作品号 1 | 仅 1 部，作品号 1 | PASS |
| D05 | 应用统计视图 | X 为 2 票、8 星、均分 4。Y 为 0 票、均分 NULL | X 为 2 票、8 星、均分 4。Y 为 0 票、均分 NULL | PASS |

[逐字段记录](evidence/db-experiments.json)和[控制台输出](evidence/db_experiments.txt)来自 2026 年 12 月 23 日的[完整回归](results.md)。表中将 `4.0000000000000000` 简写为 4，将 JSON 的 `null` 写作 SQL 的 `NULL`。

[看联接放大](#d01-多表联接放大票数) · [看按星级去重](#d02-按星级去重导致漏票) · [看正确聚合](#d03-先聚合评分再关联) · [看零票被遗漏](#d04-内联接遗漏零票电影) · [看生产视图](#d05-生产统计视图对照)

## D01 多表联接放大票数

```sql
SELECT count(r.stars), sum(r.stars), avg(r.stars)::text
FROM works w JOIN source_snapshots s USING(work_id)
JOIN work_tags t USING(snapshot_id)
JOIN reviews v ON v.work_id=w.work_id
JOIN ratings r ON r.work_id=w.work_id WHERE w.work_id=1
```

每张票分别与 2 个标签、3 条短评组合，出现 6 次。于是 2 × 2 × 3 = 12 行，总星数为 8 × 6 = 48。分子和分母同时放大了 6 倍，均分仍为 4。

## D02 按星级去重导致漏票

```sql
SELECT count(DISTINCT r.stars), sum(DISTINCT r.stars)
FROM ratings r WHERE r.work_id=1
```

这条查询只读评分表，排除了联接的影响。两位用户都打了 4 星，`DISTINCT stars` 只保留一个分值。决定是否为同一票的是 `(user_id, work_id)`。本项只测票数和总星数。

## D03 先聚合评分再关联

```sql
WITH votes AS (
  SELECT work_id,count(*) AS n,sum(stars) AS total,avg(stars) AS mean
  FROM ratings GROUP BY work_id
)
SELECT w.work_id,coalesce(v.n,0),coalesce(v.total,0),v.mean::text
FROM works w LEFT JOIN votes v USING(work_id) ORDER BY w.work_id
```

先按作品汇总评分，再由全部作品出发做 `LEFT JOIN`。Y 没有匹配行，只有票数和总星数用 `coalesce` 补零。均分保留 `NULL`，表示无人评分。

## D04 内联接遗漏零票电影

```sql
SELECT w.work_id,count(r.stars) FROM works w
JOIN ratings r USING(work_id) GROUP BY w.work_id ORDER BY w.work_id
```

内联接要求作品至少有一条评分，Y 在分组前就已消失。目录和作品统计要保留 Y。[高分榜](../../app/ratings/__init__.py)则显式要求 `rating_count > 0`，只给有票作品排名。

## D05 生产统计视图对照

```sql
SELECT work_id,rating_count,star_sum,avg_stars::text
FROM work_rating_stats ORDER BY work_id
```

视图先按作品汇总 `ratings`，再左联 `works`。来源参考分、标签和短评都不参与计票。D05 的 SQL 选出了总星数，但脚本对 Y 只记录并断言票数和均分。Y 的总星数为 0 在 D03 中单独核验。

## 更新与分布

[基础 SQL 用例](../../tests/sql/checks.sql)在另一个测试库中让 X 从零票开始，依次新增 5 星、新增 3 星、把 5 星改成 1 星、删除 3 星、删除 1 星。[执行记录](evidence/sql.run.txt)中人数依次为 0、1、2、2、1、0，均分依次为 NULL、5、4、2、1、NULL。另在两票同为 4 星时，按 1 至 5 星排列的分布为 `(0, 0, 0, 2, 0)`。这组基础测试单独给 Y 投了票，与 D01–D05 的固定输入分开判读。

[T6 逐字段断言](assertions.md#t6)核对接口和数据库中的统计更新。[数据库核验矩阵](database-tests.md#自动核验)提供约束、并发和恢复入口，[性能专项](performance.md)可查等价查询的执行计划与计时。

## 复现方法

按[运行说明](../../README.md)准备 Python 环境和 PostgreSQL 命令行工具，在仓库根目录执行。脚本借用[临时集群测试程序](../../tests/sql/run.py)，先在 `p05a_test` 运行基础 SQL 检查，再在 `p05e_test` 运行 D01–D05。

```powershell
$out = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
python -B -X utf8 -m tests.db_experiments $out
Get-Content -Raw -Encoding UTF8 (Join-Path $out 'db-experiments.json')
```

检查 `expected`、`actual` 和 `result`。临时集群在运行结束后清理，结果文件保留在指定的新目录中。
