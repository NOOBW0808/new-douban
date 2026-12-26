# 数据库错误写法对照

2026-12-23T22:32:18+08:00

错误查询是专门构造的教学反例，预期错误结果在运行前写入脚本。反例复现成功不表示产品存在同类缺陷。正确查询与生产统计视图同时核验。所有 SQL 和输入均保存在本轮证据中。

## D01 多表联接放大票数

测试目的　证明只检查均分无法发现重复计票

前置条件及输入　X 有两票 4 星、两个标签、三条短评；Y 无票。每次实验共用这份已提交初态。

1. 建立并提交固定样本
2. 执行所列 SQL
3. 与预先声明的结果逐字段比较

```sql
SELECT count(r.stars), sum(r.stars), avg(r.stars)::text
FROM works w JOIN source_snapshots s USING(work_id)
JOIN work_tags t USING(snapshot_id)
JOIN reviews v ON v.work_id=w.work_id
JOIN ratings r ON r.work_id=w.work_id WHERE w.work_id=1
```

|核验字段|预期|实际|一致|

|---|---|---|---|

|错误查询票数|12|12|是|

|错误查询总星数|48|48|是|

|错误查询均分|4.0000000000000000|4.0000000000000000|是|

计算与判定说明　两票 × 两标签 × 三短评产生 12 行，总分 8 × 6 = 48，均分仍为 4。该查询是故意写错的对照。

判定　PASS

## D02 按星级去重导致漏票

测试目的　证明 DISTINCT stars 不能修复联表重复

前置条件及输入　X 有两票 4 星、两个标签、三条短评；Y 无票。每次实验共用这份已提交初态。

1. 建立并提交固定样本
2. 执行所列 SQL
3. 与预先声明的结果逐字段比较

```sql
SELECT count(DISTINCT r.stars), sum(DISTINCT r.stars)
FROM ratings r WHERE r.work_id=1
```

|核验字段|预期|实际|一致|

|---|---|---|---|

|错误去重票数|1|1|是|

|错误去重总星数|4|4|是|

计算与判定说明　两个用户恰好都给 4 星，按星级去重会合并成一票。评分应按用户和电影的唯一记录计数。

判定　PASS

## D03 先聚合评分再关联

测试目的　验证正确统计及零票保留

前置条件及输入　X 有两票 4 星、两个标签、三条短评；Y 无票。每次实验共用这份已提交初态。

1. 建立并提交固定样本
2. 执行所列 SQL
3. 与预先声明的结果逐字段比较

```sql
WITH votes AS (
  SELECT work_id,count(*) AS n,sum(stars) AS total,avg(stars) AS mean
  FROM ratings GROUP BY work_id
)
SELECT w.work_id,coalesce(v.n,0),coalesce(v.total,0),v.mean::text
FROM works w LEFT JOIN votes v USING(work_id) ORDER BY w.work_id
```

|核验字段|预期|实际|一致|

|---|---|---|---|

|X 票数|2|2|是|

|X 总星数|8|8|是|

|X 均分|4.0000000000000000|4.0000000000000000|是|

|Y 票数|0|0|是|

|Y 总星数|0|0|是|

|Y 均分|None|None|是|

计算与判定说明　仅在评分表逐票聚合，再 LEFT JOIN 电影。X 为 (4+4)/2=4，Y 无票，均分为空。

判定　PASS

## D04 内联接遗漏零票电影

测试目的　验证公开目录不能用有评分记录代替全部电影

前置条件及输入　X 有两票 4 星、两个标签、三条短评；Y 无票。每次实验共用这份已提交初态。

1. 建立并提交固定样本
2. 执行所列 SQL
3. 与预先声明的结果逐字段比较

```sql
SELECT w.work_id,count(r.stars) FROM works w
JOIN ratings r USING(work_id) GROUP BY w.work_id ORDER BY w.work_id
```

|核验字段|预期|实际|一致|

|---|---|---|---|

|错误查询电影数|1|1|是|

|错误查询保留电影|1|1|是|

计算与判定说明　INNER JOIN 仅保留 X，零票 Y 被遗漏。目录应保留 Y，榜单是否含零票需按业务规则单独处理。

判定　PASS

## D05 生产统计视图对照

测试目的　将生产视图与固定手算结果比较

前置条件及输入　X 有两票 4 星、两个标签、三条短评；Y 无票。每次实验共用这份已提交初态。

1. 建立并提交固定样本
2. 执行所列 SQL
3. 与预先声明的结果逐字段比较

```sql
SELECT work_id,rating_count,star_sum,avg_stars::text
FROM work_rating_stats ORDER BY work_id
```

|核验字段|预期|实际|一致|

|---|---|---|---|

|X 票数|2|2|是|

|X 总星数|8|8|是|

|X 均分|4.0000000000000000|4.0000000000000000|是|

|Y 票数|0|0|是|

|Y 均分|None|None|是|

计算与判定说明　生产视图必须与手算结果一致。相同星级两票、标签和短评均参与反例覆盖。

判定　PASS

[机器可读原始结果](evidence/db-experiments.json)
