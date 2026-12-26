# 业务场景验收报告

2026-12-23T22:32:18+08:00 · routes_final_20261223 · P17 / douban_p13a / PostgreSQL 14.24 / Windows / Python 3.14.7 / psycopg 3.3.4 / uvicorn 0.48.0 / DB connect timeout 15s

36 个业务场景覆盖 96 条底层断言，每条恰好归属一次。场景按所含断言共同判定。每个技术组重新初始化，组内连续执行。甲、乙、丙的编号为 1、2、3，X、Y 的编号为 1、2。

预期来自脚本中预先声明的夹具与规则，实际来自本轮请求和独立数据库读取。字段表分别解释两者，保留原始精度。PostgreSQL Decimal 在 JSONL 中保存为字符串，数值字段按数值比较，正文、用户名和布尔值保持原类型比较。口令不保存。人工验收另行填写。

|业务场景|测试目的|底层断言|人工对应|结果|

|---|---|---|---|---|

|[B01 来源元数据可追溯](#b01)|核对交付样本的来源与固定清洗文件|T1-01M|M01|PASS|

|[B02 空库初始化](#b02)|在独立 schema 建立完整的 16 张业务表|T1-02|M01|PASS|

|[B03 首次导入字段覆盖](#b03)|按七张来源表核对行数，由独立连接验证提交及全部字段|T1-03|M01|PASS|

|[B04 重复导入幂等性](#b04)|重复导入复用快照且不增行|T1-04|M01|PASS|

|[B05 双账号注册与登录](#b05)|注册不自动授予登录身份，错误密码不能建立会话|T2-01、T2-02、T2-03、T2-04、T2-05|M02 M03|PASS|

|[B06 个人记录归属](#b06)|两人的标记、评分、短评和片单分别归属本人|T2-06、T2-07|M11|PASS|

|[B07 退出后的访问边界](#b07)|退出撤销写入身份，公开阅读及另一人会话仍有效|T2-08|M03|PASS|

|[B08 公开目录与标签](#b08)|游客和登录用户看到一致的标签及完整目录|T3-01、T3-02、T3-11、T3-12|M01|PASS|

|[B09 片名检索](#b09)|大小写检索命中同一电影|T3-03、T3-13|M01|PASS|

|[B10 标签及组合筛选](#b10)|多标签采用交集，并与片名条件共同生效|T3-04、T3-05、T3-06、T3-14、T3-15、T3-16|M01|PASS|

|[B11 空结果与特殊字符](#b11)|矛盾条件、无匹配词和百分号不会扩大结果集|T3-07、T3-08、T3-09、T3-17、T3-18、T3-19|M01|PASS|

|[B12 电影详情的数据边界](#b12)|分别呈现来源分、来源短评与本站评分、本站短评|T3-10、T3-20|M01|PASS|

|[B13 观影标记独立保存](#b13)|切换三种状态不会生成评分或短评|T4-01、T4-02、T4-03|M04|PASS|

|[B14 内容发表与作者权限](#b14)|乙可读甲内容，越权修改或删除会被拒绝且数据不变|T4-04、T4-05、T4-06、T4-07、T4-08|M07 M11|PASS|

|[B15 作者更新及独立删除](#b15)|改分和改评保留当前值，删分保留标记、短评与赞|T4-09、T4-10|M06 M12|PASS|

|[B16 重新评分与级联清理](#b16)|重新评分使用新发布编号，旧编号失效，删评清赞|T4-11|M12|PASS|

|[B17 评分输入边界](#b17)|八种非法输入均拒绝，合法评分仍可写入|T5-01、T5-02、T5-03、T5-04、T5-05、T5-06、T5-07、T5-08、T5-09|M05|PASS|

|[B18 账号和评分唯一性](#b18)|数据库直接写入也执行用户名和同人同片唯一约束|T5-10、T5-11|自动 SQL|PASS|

|[B19 星级和外键约束](#b19)|绕过接口后，CHECK、非空与作品外键仍有效|T5-12、T5-13、T5-14、T5-15|自动 SQL|PASS|

|[B20 社区关系约束](#b20)|片单项、点赞、关注唯一且禁止自关注|T5-16、T5-17、T5-18、T5-19|自动 SQL|PASS|

|[B21 零票与首次评分](#b21)|零票均分为空，新增一票后各统计出口一致|T6-01、T6-02|M04 M05|PASS|

|[B22 失败写入不污染统计](#b22)|重复和越权请求失败后票数、分布与榜单保持一致|T6-03、T6-04|M11|PASS|

|[B23 评分新增修改删除全周期](#b23)|逐票重算人数、总分和分布，删除至零票|T6-05、T6-06、T6-07、T6-08|M05 M06 M12|PASS|

|[B24 同分排序与多表聚合](#b24)|同均分按人数排序，相同星级分别计票，短评不放大票数|T6-09、T6-10、T6-11|自动 SQL|PASS|

|[B25 循环小数展示](#b25)|11 除以 3 保持计算精度并展示为 3.7|T6-12|自动统计|PASS|

|[B26 片单创建与公开阅读](#b26)|他人可以查看作者新建的空片单|T7a-01|M09|PASS|

|[B27 片单项唯一与权限](#b27)|重复添加不覆盖推荐语，非作者不能修改或删除|T7a-02、T7a-03|M09 M11|PASS|

|[B28 移除与删除片单](#b28)|移除单项保留其余项，删单清项且不影响电影和其他片单|T7a-04、T7a-05|M09|PASS|

|[B29 点赞与重复点赞](#b29)|公开赞数从零到一，重复请求不会增加|T7b-01、T7b-02、T7b-03|M08|PASS|

|[B30 取消与多人点赞](#b30)|分别计数多个点赞者，重复取消保持结果|T7b-04、T7b-05、T7b-06、T7b-07、T7b-08|M08|PASS|

|[B31 删评清除点赞关系](#b31)|短评删除后关联点赞清空，原入口返回不存在|T7b-09|M12|PASS|

|[B32 关注关系与历史动态](#b32)|自关注和重复关注被拒绝，关注后可读历史内容|T7c-01、T7c-02|M10|PASS|

|[B33 互关及动态编辑](#b33)|双方关系独立，内容编辑在原发布次序显示当前值|T7c-03、T7c-04|M10|PASS|

|[B34 取消与重新关注](#b34)|取消隐藏该作者动态，重新关注显示当前值和空档发表内容|T7c-05、T7c-06|M10|PASS|

|[B35 动态删除与重新发布](#b35)|删除移除旧动态，重新评分产生新的发布记录|T7c-07|M12|PASS|

|[B36 同人同片并发提交](#b36)|两个独立事务竞争唯一键，只允许一票提交|C-01|自动并发|PASS|

<a id="b01"></a>

## B01 来源元数据可追溯

测试目的　核对交付样本的来源与固定清洗文件

前置条件　已有 p13a，独立空 schema，仅用 P02 离线文件

1. T1-01M　交付版核对 40 份来源元数据与固定清洗文件，未读取 HTML

测试输入

```text
data/clean/movies.json 与 40 份 source.json
```

### T1-01M 交付版核对 40 份来源元数据与固定清洗文件，未读取 HTML

来源分与本站分开保存。七张来源表的首次行数预先固定为 40、40、75、50、18、104、200。重复导入保持相同行数，由另一个数据库连接验证已提交数据。T1-01M 只证明元数据匹配，未读取原始 HTML。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|来源元数据匹配份数|40|40|是|

请求预期　仅数据库核验，无 HTTP 请求

请求实际　仅数据库核验，无 HTTP 请求

证据见 [底层断言](assertions.md#t1-01m) 与 JSONL 第 1 行。

场景判定　**PASS**。人工用例关联　M01。

<a id="b02"></a>

## B02 空库初始化

测试目的　在独立 schema 建立完整的 16 张业务表

前置条件　已有 p13a，独立空 schema，仅用 P02 离线文件，先完成 T1-01M

1. T1-02　db/schema.sql public → p13a_be077baa14d54b2a9831cb58b3b39622

测试输入

```text
SELECT count(*) FROM pg_tables WHERE schemaname=%s
```

### T1-02 隔离建表，比较前后表数

来源分与本站分开保存。七张来源表的首次行数预先固定为 40、40、75、50、18、104、200。重复导入保持相同行数，由另一个数据库连接验证已提交数据。T1-01M 只证明元数据匹配，未读取原始 HTML。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|建表前表数|0|0|是|
|建表后表数|16|16|是|

请求预期　仅数据库核验，无 HTTP 请求

请求实际　仅数据库核验，无 HTTP 请求

证据见 [底层断言](assertions.md#t1-02) 与 JSONL 第 2 行。

场景判定　**PASS**。人工用例关联　M01。

<a id="b03"></a>

## B03 首次导入字段覆盖

测试目的　按七张来源表核对行数，由独立连接验证提交及全部字段

前置条件　已有 p13a，独立空 schema，仅用 P02 离线文件，先完成 T1-02

1. T1-03　导入后提交
2. T1-03　独立连接读回 7 表并比对字段

测试输入

```text
frozen_movies → load_batch(initial=True)
```

### T1-03 new，提交后另连逐片读回、核 7 表

来源分与本站分开保存。七张来源表的首次行数预先固定为 40、40、75、50、18、104、200。重复导入保持相同行数，由另一个数据库连接验证已提交数据。T1-01M 只证明元数据匹配，未读取原始 HTML。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|导入前行数 / 电影|0|0|是|
|导入前行数 / 来源快照|0|0|是|
|导入前行数 / 上映记录|0|0|是|
|导入前行数 / 导演关系|0|0|是|
|导入前行数 / 标签|0|0|是|
|导入前行数 / 标签关系|0|0|是|
|导入前行数 / 来源短评|0|0|是|
|提交后行数 / 电影|40|40|是|
|提交后行数 / 来源快照|40|40|是|
|提交后行数 / 上映记录|75|75|是|
|提交后行数 / 导演关系|50|50|是|
|提交后行数 / 标签|18|18|是|
|提交后行数 / 标签关系|104|104|是|
|提交后行数 / 来源短评|200|200|是|
|独立连接行数 / 电影|40|40|是|
|独立连接行数 / 来源快照|40|40|是|
|独立连接行数 / 上映记录|75|75|是|
|独立连接行数 / 导演关系|50|50|是|
|独立连接行数 / 标签|18|18|是|
|独立连接行数 / 标签关系|104|104|是|
|独立连接行数 / 来源短评|200|200|是|
|本次导入审计匹配数|40|40|是|
|逐片全部字段相等|是|是|是|

请求预期　仅数据库核验，无 HTTP 请求

请求实际　仅数据库核验，无 HTTP 请求

证据见 [底层断言](assertions.md#t1-03) 与 JSONL 第 3 行。

场景判定　**PASS**。人工用例关联　M01。

<a id="b04"></a>

## B04 重复导入幂等性

测试目的　重复导入复用快照且不增行

前置条件　已有 p13a，独立空 schema，仅用 P02 离线文件，先完成 T1-03

1. T1-04　导入后提交
2. T1-04　独立连接读回 7 表并比对字段

测试输入

```text
frozen_movies → load_batch(initial=True)
```

### T1-04 reuse，提交后另连逐片读回、核 7 表

来源分与本站分开保存。七张来源表的首次行数预先固定为 40、40、75、50、18、104、200。重复导入保持相同行数，由另一个数据库连接验证已提交数据。T1-01M 只证明元数据匹配，未读取原始 HTML。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|导入前行数 / 电影|40|40|是|
|导入前行数 / 来源快照|40|40|是|
|导入前行数 / 上映记录|75|75|是|
|导入前行数 / 导演关系|50|50|是|
|导入前行数 / 标签|18|18|是|
|导入前行数 / 标签关系|104|104|是|
|导入前行数 / 来源短评|200|200|是|
|提交后行数 / 电影|40|40|是|
|提交后行数 / 来源快照|40|40|是|
|提交后行数 / 上映记录|75|75|是|
|提交后行数 / 导演关系|50|50|是|
|提交后行数 / 标签|18|18|是|
|提交后行数 / 标签关系|104|104|是|
|提交后行数 / 来源短评|200|200|是|
|独立连接行数 / 电影|40|40|是|
|独立连接行数 / 来源快照|40|40|是|
|独立连接行数 / 上映记录|75|75|是|
|独立连接行数 / 导演关系|50|50|是|
|独立连接行数 / 标签|18|18|是|
|独立连接行数 / 标签关系|104|104|是|
|独立连接行数 / 来源短评|200|200|是|
|本次导入审计匹配数|40|40|是|
|逐片全部字段相等|是|是|是|

请求预期　仅数据库核验，无 HTTP 请求

请求实际　仅数据库核验，无 HTTP 请求

证据见 [底层断言](assertions.md#t1-04) 与 JSONL 第 4 行。

场景判定　**PASS**。人工用例关联　M01。

<a id="b05"></a>

## B05 双账号注册与登录

测试目的　注册不自动授予登录身份，错误密码不能建立会话

前置条件　恢复 P06 夹具，两名新用户分别注册、登录

1. T2-01　p13ajia POST /api/users
2. T2-01　p13ajia GET /api/me
3. T2-02　p13ajia POST /api/sessions
4. T2-02　p13ajia GET /api/me
5. T2-02　p13ajia POST /api/sessions
6. T2-02　p13ajia GET /api/me
7. T2-03　p13ayi POST /api/users
8. T2-03　p13ayi GET /api/me
9. T2-04　p13ayi POST /api/sessions
10. T2-04　p13ayi GET /api/me
11. T2-04　p13ayi POST /api/sessions
12. T2-04　p13ayi GET /api/me
13. T2-05　p13ajia POST /api/users
14. T2-05　查询核验

测试输入

```text
p13ajia POST /api/users {"username":"p13ajia","nickname":"新4"}
p13ajia GET /api/me
p13ajia POST /api/sessions {"username":"p13ajia"}
p13ajia GET /api/me
p13ajia POST /api/sessions {"username":"p13ajia"}
p13ajia GET /api/me
p13ayi POST /api/users {"username":"p13ayi","nickname":"新5"}
p13ayi GET /api/me
p13ayi POST /api/sessions {"username":"p13ayi"}
p13ayi GET /api/me
p13ayi POST /api/sessions {"username":"p13ayi"}
p13ayi GET /api/me
p13ajia POST /api/users {"username":"p13ayi","nickname":"新5"}
SELECT count(*) FROM users
```

### T2-01 p13ajia 注册，另行登录前无身份

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|用户编号|4|4|是|
|用户名|p13ajia|p13ajia|是|
|昵称|新4|新4|是|
|注册时间存在|是|是|是|

请求预期　HTTP 201 → 401 AUTH_REQUIRED

请求实际　HTTP 201 → 401 AUTH_REQUIRED

证据见 [底层断言](assertions.md#t2-01) 与 JSONL 第 5 行。

### T2-02 p13ajia 错密拒绝，再以正确密码登录

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|登录返回账号 / 用户编号|4|4|是|
|登录返回账号 / 用户名|p13ajia|p13ajia|是|
|登录返回账号 / 昵称|新4|新4|是|
|登录返回账号 / 注册时间|2026-12-23T14:38:00.823302+00:00|2026-12-23T14:38:00.823302+00:00|是|
|当前会话账号 / 用户编号|4|4|是|
|当前会话账号 / 用户名|p13ajia|p13ajia|是|
|当前会话账号 / 昵称|新4|新4|是|
|当前会话账号 / 注册时间|2026-12-23T14:38:00.823302+00:00|2026-12-23T14:38:00.823302+00:00|是|

请求预期　HTTP 401 BAD_CREDENTIALS → 401 AUTH_REQUIRED → 201 → 200

请求实际　HTTP 401 BAD_CREDENTIALS → 401 AUTH_REQUIRED → 201 → 200

证据见 [底层断言](assertions.md#t2-02) 与 JSONL 第 6 行。

### T2-03 p13ayi 注册，另行登录前无身份

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|用户编号|5|5|是|
|用户名|p13ayi|p13ayi|是|
|昵称|新5|新5|是|
|注册时间存在|是|是|是|

请求预期　HTTP 201 → 401 AUTH_REQUIRED

请求实际　HTTP 201 → 401 AUTH_REQUIRED

证据见 [底层断言](assertions.md#t2-03) 与 JSONL 第 7 行。

### T2-04 p13ayi 错密拒绝，再以正确密码登录

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|登录返回账号 / 用户编号|5|5|是|
|登录返回账号 / 用户名|p13ayi|p13ayi|是|
|登录返回账号 / 昵称|新5|新5|是|
|登录返回账号 / 注册时间|2026-12-23T14:38:02.866619+00:00|2026-12-23T14:38:02.866619+00:00|是|
|当前会话账号 / 用户编号|5|5|是|
|当前会话账号 / 用户名|p13ayi|p13ayi|是|
|当前会话账号 / 昵称|新5|新5|是|
|当前会话账号 / 注册时间|2026-12-23T14:38:02.866619+00:00|2026-12-23T14:38:02.866619+00:00|是|

请求预期　HTTP 401 BAD_CREDENTIALS → 401 AUTH_REQUIRED → 201 → 200

请求实际　HTTP 401 BAD_CREDENTIALS → 401 AUTH_REQUIRED → 201 → 200

证据见 [底层断言](assertions.md#t2-04) 与 JSONL 第 8 行。

### T2-05 重复注册乙

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|用户总数|5|5|是|

请求预期　HTTP 409 USERNAME_TAKEN

请求实际　HTTP 409 USERNAME_TAKEN

证据见 [底层断言](assertions.md#t2-05) 与 JSONL 第 9 行。

场景判定　**PASS**。人工用例关联　M02 M03。

<a id="b06"></a>

## B06 个人记录归属

测试目的　两人的标记、评分、短评和片单分别归属本人

前置条件　恢复 P06 夹具，两名新用户分别注册、登录，先完成 T2-05

1. T2-06　p13ajia PUT /api/works/1/status
2. T2-06　p13ajia POST /api/works/1/ratings
3. T2-06　p13ajia POST /api/works/1/reviews
4. T2-06　p13ajia POST /api/playlists
5. T2-06　p13ayi PUT /api/works/1/status
6. T2-06　p13ayi POST /api/works/1/ratings
7. T2-06　p13ayi POST /api/works/1/reviews
8. T2-06　p13ayi POST /api/playlists
9. T2-06　p13ajia GET /api/me/records
10. T2-07　p13ayi GET /api/me/records

测试输入

```text
p13ajia PUT /api/works/1/status {"status":"想看"}
p13ajia POST /api/works/1/ratings {"stars":4}
p13ajia POST /api/works/1/reviews {"body":"p13ajia"}
p13ajia POST /api/playlists {"name":"p13ajia","description":"记录"}
p13ayi PUT /api/works/1/status {"status":"想看"}
p13ayi POST /api/works/1/ratings {"stars":5}
p13ayi POST /api/works/1/reviews {"body":"p13ayi"}
p13ayi POST /api/playlists {"name":"p13ayi","description":"记录"}
p13ajia GET /api/me/records
p13ayi GET /api/me/records
```

### T2-06 p13ajia 四类记录仅本人

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|标记所属用户|4|4|是|
|评分所属用户|4|4|是|
|短评所属用户|4|4|是|
|片单所属用户|4|4|是|

请求预期　HTTP 200 → 201 → 201 → 201 → 200 → 201 → 201 → 201 → 200

请求实际　HTTP 200 → 201 → 201 → 201 → 200 → 201 → 201 → 201 → 200

证据见 [底层断言](assertions.md#t2-06) 与 JSONL 第 10 行。

### T2-07 p13ayi 四类记录仅本人

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|标记所属用户|5|5|是|
|评分所属用户|5|5|是|
|短评所属用户|5|5|是|
|片单所属用户|5|5|是|

请求预期　HTTP 200

请求实际　HTTP 200

证据见 [底层断言](assertions.md#t2-07) 与 JSONL 第 11 行。

场景判定　**PASS**。人工用例关联　M11。

<a id="b07"></a>

## B07 退出后的访问边界

测试目的　退出撤销写入身份，公开阅读及另一人会话仍有效

前置条件　恢复 P06 夹具，两名新用户分别注册、登录，先完成 T2-07

1. T2-08　p13ajia DELETE /api/sessions/current
2. T2-08　p13ajia POST /api/works/2/ratings
3. T2-08　p13ajia GET /api/works/1
4. T2-08　查询核验
5. T2-08　p13ayi GET /api/me

测试输入

```text
p13ajia DELETE /api/sessions/current
p13ajia POST /api/works/2/ratings {"stars":1}
p13ajia GET /api/works/1
SELECT stars FROM ratings WHERE user_id=4 AND work_id=2
p13ayi GET /api/me
```

### T2-08 甲退出后写入失败，公开读、乙身份有效

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|退出后新增的评分|空集合|空集合|是|
|乙会话用户编号|5|5|是|

请求预期　HTTP 204 → 401 AUTH_REQUIRED → 200 → 200

请求实际　HTTP 204 → 401 AUTH_REQUIRED → 200 → 200

证据见 [底层断言](assertions.md#t2-08) 与 JSONL 第 12 行。

场景判定　**PASS**。人工用例关联　M03。

<a id="b08"></a>

## B08 公开目录与标签

测试目的　游客和登录用户看到一致的标签及完整目录

前置条件　恢复 P06 夹具，游客、甲两种身份，X 有标签 1、2，Y 仅 2

1. T3-01　jia POST /api/sessions
2. T3-01　guest GET /api/tags
3. T3-02　guest GET /api/works
4. T3-11　jia GET /api/tags
5. T3-12　jia GET /api/works

测试输入

```text
jia POST /api/sessions {"username":"jia"}
guest GET /api/tags
guest GET /api/works
jia GET /api/tags
jia GET /api/works
```

### T3-01 guest 标签

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|标签 1|甲类|甲类|是|
|标签 2|乙类|乙类|是|

请求预期　HTTP 201 → 200

请求实际　HTTP 201 → 200

证据见 [底层断言](assertions.md#t3-01) 与 JSONL 第 13 行。

### T3-02 guest 列表

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|2|2|是|
|电影编号顺序|1、2|1、2|是|

请求预期　HTTP 200

请求实际　HTTP 200

证据见 [底层断言](assertions.md#t3-02) 与 JSONL 第 14 行。

### T3-11 jia 标签

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|标签 1|甲类|甲类|是|
|标签 2|乙类|乙类|是|

请求预期　HTTP 200

请求实际　HTTP 200

证据见 [底层断言](assertions.md#t3-11) 与 JSONL 第 23 行。

### T3-12 jia 列表

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|2|2|是|
|电影编号顺序|1、2|1、2|是|

请求预期　HTTP 200

请求实际　HTTP 200

证据见 [底层断言](assertions.md#t3-12) 与 JSONL 第 24 行。

场景判定　**PASS**。人工用例关联　M01。

<a id="b09"></a>

## B09 片名检索

测试目的　大小写检索命中同一电影

前置条件　恢复 P06 夹具，游客、甲两种身份，X 有标签 1、2，Y 仅 2，先完成 T3-02

1. T3-03　guest GET /api/works?q=x
2. T3-13　jia GET /api/works?q=x

测试输入

```text
guest GET /api/works?q=x
jia GET /api/works?q=x
```

### T3-03 guest 列表?q=x

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|1|1|是|
|电影编号顺序|1|1|是|

请求预期　HTTP 200

请求实际　HTTP 200

证据见 [底层断言](assertions.md#t3-03) 与 JSONL 第 15 行。

### T3-13 jia 列表?q=x

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|1|1|是|
|电影编号顺序|1|1|是|

请求预期　HTTP 200

请求实际　HTTP 200

证据见 [底层断言](assertions.md#t3-13) 与 JSONL 第 25 行。

场景判定　**PASS**。人工用例关联　M01。

<a id="b10"></a>

## B10 标签及组合筛选

测试目的　多标签采用交集，并与片名条件共同生效

前置条件　恢复 P06 夹具，游客、甲两种身份，X 有标签 1、2，Y 仅 2，先完成 T3-03

1. T3-04　guest GET /api/works?tag_id=1
2. T3-05　guest GET /api/works?tag_id=1&tag_id=2
3. T3-06　guest GET /api/works?q=X&tag_id=2
4. T3-14　jia GET /api/works?tag_id=1
5. T3-15　jia GET /api/works?tag_id=1&tag_id=2
6. T3-16　jia GET /api/works?q=X&tag_id=2

测试输入

```text
guest GET /api/works?tag_id=1
guest GET /api/works?tag_id=1&tag_id=2
guest GET /api/works?q=X&tag_id=2
jia GET /api/works?tag_id=1
jia GET /api/works?tag_id=1&tag_id=2
jia GET /api/works?q=X&tag_id=2
```

### T3-04 guest 列表?tag_id=1

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|1|1|是|
|电影编号顺序|1|1|是|

请求预期　HTTP 200

请求实际　HTTP 200

证据见 [底层断言](assertions.md#t3-04) 与 JSONL 第 16 行。

### T3-05 guest 列表?tag_id=1&tag_id=2

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|1|1|是|
|电影编号顺序|1|1|是|

请求预期　HTTP 200

请求实际　HTTP 200

证据见 [底层断言](assertions.md#t3-05) 与 JSONL 第 17 行。

### T3-06 guest 列表?q=X&tag_id=2

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|1|1|是|
|电影编号顺序|1|1|是|

请求预期　HTTP 200

请求实际　HTTP 200

证据见 [底层断言](assertions.md#t3-06) 与 JSONL 第 18 行。

### T3-14 jia 列表?tag_id=1

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|1|1|是|
|电影编号顺序|1|1|是|

请求预期　HTTP 200

请求实际　HTTP 200

证据见 [底层断言](assertions.md#t3-14) 与 JSONL 第 26 行。

### T3-15 jia 列表?tag_id=1&tag_id=2

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|1|1|是|
|电影编号顺序|1|1|是|

请求预期　HTTP 200

请求实际　HTTP 200

证据见 [底层断言](assertions.md#t3-15) 与 JSONL 第 27 行。

### T3-16 jia 列表?q=X&tag_id=2

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|1|1|是|
|电影编号顺序|1|1|是|

请求预期　HTTP 200

请求实际　HTTP 200

证据见 [底层断言](assertions.md#t3-16) 与 JSONL 第 28 行。

场景判定　**PASS**。人工用例关联　M01。

<a id="b11"></a>

## B11 空结果与特殊字符

测试目的　矛盾条件、无匹配词和百分号不会扩大结果集

前置条件　恢复 P06 夹具，游客、甲两种身份，X 有标签 1、2，Y 仅 2，先完成 T3-06

1. T3-07　guest GET /api/works?q=Y&tag_id=1
2. T3-08　guest GET /api/works?q=none
3. T3-09　guest GET /api/works?q=%25
4. T3-17　jia GET /api/works?q=Y&tag_id=1
5. T3-18　jia GET /api/works?q=none
6. T3-19　jia GET /api/works?q=%25

测试输入

```text
guest GET /api/works?q=Y&tag_id=1
guest GET /api/works?q=none
guest GET /api/works?q=%25
jia GET /api/works?q=Y&tag_id=1
jia GET /api/works?q=none
jia GET /api/works?q=%25
```

### T3-07 guest 列表?q=Y&tag_id=1

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|0|0|是|
|电影编号顺序|空集合|空集合|是|

请求预期　HTTP 200

请求实际　HTTP 200

证据见 [底层断言](assertions.md#t3-07) 与 JSONL 第 19 行。

### T3-08 guest 列表?q=none

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|0|0|是|
|电影编号顺序|空集合|空集合|是|

请求预期　HTTP 200

请求实际　HTTP 200

证据见 [底层断言](assertions.md#t3-08) 与 JSONL 第 20 行。

### T3-09 guest 列表?q=%25

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|0|0|是|
|电影编号顺序|空集合|空集合|是|

请求预期　HTTP 200

请求实际　HTTP 200

证据见 [底层断言](assertions.md#t3-09) 与 JSONL 第 21 行。

### T3-17 jia 列表?q=Y&tag_id=1

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|0|0|是|
|电影编号顺序|空集合|空集合|是|

请求预期　HTTP 200

请求实际　HTTP 200

证据见 [底层断言](assertions.md#t3-17) 与 JSONL 第 29 行。

### T3-18 jia 列表?q=none

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|0|0|是|
|电影编号顺序|空集合|空集合|是|

请求预期　HTTP 200

请求实际　HTTP 200

证据见 [底层断言](assertions.md#t3-18) 与 JSONL 第 30 行。

### T3-19 jia 列表?q=%25

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|0|0|是|
|电影编号顺序|空集合|空集合|是|

请求预期　HTTP 200

请求实际　HTTP 200

证据见 [底层断言](assertions.md#t3-19) 与 JSONL 第 31 行。

场景判定　**PASS**。人工用例关联　M01。

<a id="b12"></a>

## B12 电影详情的数据边界

测试目的　分别呈现来源分、来源短评与本站评分、本站短评

前置条件　恢复 P06 夹具，游客、甲两种身份，X 有标签 1、2，Y 仅 2，先完成 T3-09

1. T3-10　guest GET /api/works/1
2. T3-20　jia GET /api/works/1

测试输入

```text
guest GET /api/works/1
jia GET /api/works/1
```

### T3-10 guest 详情、来源分、来源短评和全部站内短评

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|片名|测试 X|测试 X|是|
|年份|2026|2026|是|
|简介|合成数据|合成数据|是|
|导演|测试导演|测试导演|是|
|标签|甲类、乙类|甲类、乙类|是|
|来源参考分|7.5|7.5|是|
|来源短评数|5|5|是|
|本站评分人数|0|0|是|
|本站均分|空值|空值|是|
|本站短评 / 短评 1 / 作者编号|2|2|是|
|本站短评 / 短评 1 / 正文|乙评 X 一|乙评 X 一|是|
|本站短评 / 短评 2 / 作者编号|2|2|是|
|本站短评 / 短评 2 / 正文|乙评 X 二|乙评 X 二|是|
|本站短评 / 短评 3 / 作者编号|3|3|是|
|本站短评 / 短评 3 / 正文|丙评 X|丙评 X|是|

请求预期　HTTP 200

请求实际　HTTP 200

证据见 [底层断言](assertions.md#t3-10) 与 JSONL 第 22 行。

### T3-20 jia 详情、来源分、来源短评和全部站内短评

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|片名|测试 X|测试 X|是|
|年份|2026|2026|是|
|简介|合成数据|合成数据|是|
|导演|测试导演|测试导演|是|
|标签|甲类、乙类|甲类、乙类|是|
|来源参考分|7.5|7.5|是|
|来源短评数|5|5|是|
|本站评分人数|0|0|是|
|本站均分|空值|空值|是|
|本站短评 / 短评 1 / 作者编号|2|2|是|
|本站短评 / 短评 1 / 正文|乙评 X 一|乙评 X 一|是|
|本站短评 / 短评 2 / 作者编号|2|2|是|
|本站短评 / 短评 2 / 正文|乙评 X 二|乙评 X 二|是|
|本站短评 / 短评 3 / 作者编号|3|3|是|
|本站短评 / 短评 3 / 正文|丙评 X|丙评 X|是|

请求预期　HTTP 200

请求实际　HTTP 200

证据见 [底层断言](assertions.md#t3-20) 与 JSONL 第 32 行。

场景判定　**PASS**。人工用例关联　M01。

<a id="b13"></a>

## B13 观影标记独立保存

测试目的　切换三种状态不会生成评分或短评

前置条件　恢复 P06 夹具，甲、乙，X 初始无评分

1. T4-01　jia POST /api/sessions
2. T4-01　yi POST /api/sessions
3. T4-01　guest PUT /api/works/1/status
4. T4-01　guest POST /api/works/1/reviews
5. T4-01　jia PUT /api/works/1/status
6. T4-01　查询核验
7. T4-02　jia PUT /api/works/1/status
8. T4-02　查询核验
9. T4-03　jia PUT /api/works/1/status
10. T4-03　查询核验

测试输入

```text
jia POST /api/sessions {"username":"jia"}
yi POST /api/sessions {"username":"yi"}
guest PUT /api/works/1/status {"status":"想看"}
guest POST /api/works/1/reviews {"body":"游客"}
jia PUT /api/works/1/status {"status":"想看"}
SELECT status,stars,body FROM work_statuses LEFT JOIN ratings USING(user_id,work_id) LEFT JOIN reviews USING(user_id,work_id) WHERE user_id=1 AND work_id=1
jia PUT /api/works/1/status {"status":"在看"}
SELECT status,stars,body FROM work_statuses LEFT JOIN ratings USING(user_id,work_id) LEFT JOIN reviews USING(user_id,work_id) WHERE user_id=1 AND work_id=1
jia PUT /api/works/1/status {"status":"看过"}
SELECT status,stars,body FROM work_statuses LEFT JOIN ratings USING(user_id,work_id) LEFT JOIN reviews USING(user_id,work_id) WHERE user_id=1 AND work_id=1
```

### T4-01 甲切换想看，无伴生评分、短评

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|记录 1 / 观影状态|想看|想看|是|
|记录 1 / 星级|空值|空值|是|
|记录 1 / 短评正文|空值|空值|是|

请求预期　HTTP 201 → 201 → 401 AUTH_REQUIRED → 401 AUTH_REQUIRED → 200

请求实际　HTTP 201 → 201 → 401 AUTH_REQUIRED → 401 AUTH_REQUIRED → 200

证据见 [底层断言](assertions.md#t4-01) 与 JSONL 第 33 行。

### T4-02 甲切换在看，无伴生评分、短评

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|记录 1 / 观影状态|在看|在看|是|
|记录 1 / 星级|空值|空值|是|
|记录 1 / 短评正文|空值|空值|是|

请求预期　HTTP 200

请求实际　HTTP 200

证据见 [底层断言](assertions.md#t4-02) 与 JSONL 第 34 行。

### T4-03 甲切换看过，无伴生评分、短评

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|记录 1 / 观影状态|看过|看过|是|
|记录 1 / 星级|空值|空值|是|
|记录 1 / 短评正文|空值|空值|是|

请求预期　HTTP 200

请求实际　HTTP 200

证据见 [底层断言](assertions.md#t4-03) 与 JSONL 第 35 行。

场景判定　**PASS**。人工用例关联　M04。

<a id="b14"></a>

## B14 内容发表与作者权限

测试目的　乙可读甲内容，越权修改或删除会被拒绝且数据不变

前置条件　恢复 P06 夹具，甲、乙，X 初始无评分，先完成 T4-03

1. T4-04　jia POST /api/works/1/ratings
2. T4-04　jia POST /api/works/1/reviews
3. T4-04　yi GET /api/works/1
4. T4-05　yi PATCH /api/works/1/ratings/6
5. T4-05　查询核验
6. T4-06　yi DELETE /api/works/1/ratings/6
7. T4-06　查询核验
8. T4-07　yi PATCH /api/reviews/4
9. T4-07　查询核验
10. T4-08　yi DELETE /api/reviews/4
11. T4-08　查询核验

测试输入

```text
jia POST /api/works/1/ratings {"stars":5}
jia POST /api/works/1/reviews {"body":"甲初稿"}
yi GET /api/works/1
yi PATCH /api/works/1/ratings/6 {"stars":2}
SELECT status,stars,body FROM work_statuses LEFT JOIN ratings USING(user_id,work_id) LEFT JOIN reviews USING(user_id,work_id) WHERE user_id=1 AND work_id=1
yi DELETE /api/works/1/ratings/6
SELECT status,stars,body FROM work_statuses LEFT JOIN ratings USING(user_id,work_id) LEFT JOIN reviews USING(user_id,work_id) WHERE user_id=1 AND work_id=1
yi PATCH /api/reviews/4 {"body":"代改"}
SELECT status,stars,body FROM work_statuses LEFT JOIN ratings USING(user_id,work_id) LEFT JOIN reviews USING(user_id,work_id) WHERE user_id=1 AND work_id=1
yi DELETE /api/reviews/4
SELECT status,stars,body FROM work_statuses LEFT JOIN ratings USING(user_id,work_id) LEFT JOIN reviews USING(user_id,work_id) WHERE user_id=1 AND work_id=1
```

### T4-04 甲发表，乙读回

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|总星数|5|5|是|
|甲短评正文|甲初稿|甲初稿|是|

请求预期　HTTP 201 → 201 → 200

请求实际　HTTP 201 → 201 → 200

证据见 [底层断言](assertions.md#t4-04) 与 JSONL 第 36 行。

### T4-05 乙越权 PATCH /works/1/ratings/6

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|记录 1 / 观影状态|看过|看过|是|
|记录 1 / 星级|5|5|是|
|记录 1 / 短评正文|甲初稿|甲初稿|是|

请求预期　HTTP 403 FORBIDDEN

请求实际　HTTP 403 FORBIDDEN

证据见 [底层断言](assertions.md#t4-05) 与 JSONL 第 37 行。

### T4-06 乙越权 DELETE /works/1/ratings/6

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|记录 1 / 观影状态|看过|看过|是|
|记录 1 / 星级|5|5|是|
|记录 1 / 短评正文|甲初稿|甲初稿|是|

请求预期　HTTP 403 FORBIDDEN

请求实际　HTTP 403 FORBIDDEN

证据见 [底层断言](assertions.md#t4-06) 与 JSONL 第 38 行。

### T4-07 乙越权 PATCH /reviews/4

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|记录 1 / 观影状态|看过|看过|是|
|记录 1 / 星级|5|5|是|
|记录 1 / 短评正文|甲初稿|甲初稿|是|

请求预期　HTTP 403 FORBIDDEN

请求实际　HTTP 403 FORBIDDEN

证据见 [底层断言](assertions.md#t4-07) 与 JSONL 第 39 行。

### T4-08 乙越权 DELETE /reviews/4

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|记录 1 / 观影状态|看过|看过|是|
|记录 1 / 星级|5|5|是|
|记录 1 / 短评正文|甲初稿|甲初稿|是|

请求预期　HTTP 403 FORBIDDEN

请求实际　HTTP 403 FORBIDDEN

证据见 [底层断言](assertions.md#t4-08) 与 JSONL 第 40 行。

场景判定　**PASS**。人工用例关联　M07 M11。

<a id="b15"></a>

## B15 作者更新及独立删除

测试目的　改分和改评保留当前值，删分保留标记、短评与赞

前置条件　恢复 P06 夹具，甲、乙，X 初始无评分，先完成 T4-08

1. T4-09　yi POST /api/reviews/4/likes
2. T4-09　jia PATCH /api/works/1/ratings/6
3. T4-09　jia PATCH /api/reviews/4
4. T4-09　查询核验
5. T4-10　jia DELETE /api/works/1/ratings/6
6. T4-10　查询核验
7. T4-10　yi GET /api/reviews/4/likes

测试输入

```text
yi POST /api/reviews/4/likes
jia PATCH /api/works/1/ratings/6 {"stars":1}
jia PATCH /api/reviews/4 {"body":"定稿"}
SELECT status,stars,body FROM work_statuses LEFT JOIN ratings USING(user_id,work_id) LEFT JOIN reviews USING(user_id,work_id) WHERE user_id=1 AND work_id=1
jia DELETE /api/works/1/ratings/6
SELECT status,stars,body FROM work_statuses LEFT JOIN ratings USING(user_id,work_id) LEFT JOIN reviews USING(user_id,work_id) WHERE user_id=1 AND work_id=1
yi GET /api/reviews/4/likes
```

### T4-09 作者各改一次，只保留当前值

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|记录 1 / 观影状态|看过|看过|是|
|记录 1 / 星级|1|1|是|
|记录 1 / 短评正文|定稿|定稿|是|

请求预期　HTTP 201 → 200 → 200

请求实际　HTTP 201 → 200 → 200

证据见 [底层断言](assertions.md#t4-09) 与 JSONL 第 41 行。

### T4-10 删分保留标记、短评和赞

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|甲内容 / 记录 1 / 观影状态|看过|看过|是|
|甲内容 / 记录 1 / 星级|空值|空值|是|
|甲内容 / 记录 1 / 短评正文|定稿|定稿|是|
|保留的点赞数|1|1|是|

请求预期　HTTP 200 → 200

请求实际　HTTP 200 → 200

证据见 [底层断言](assertions.md#t4-10) 与 JSONL 第 42 行。

场景判定　**PASS**。人工用例关联　M06 M12。

<a id="b16"></a>

## B16 重新评分与级联清理

测试目的　重新评分使用新发布编号，旧编号失效，删评清赞

前置条件　恢复 P06 夹具，甲、乙，X 初始无评分，先完成 T4-10

1. T4-11　jia POST /api/works/1/ratings
2. T4-11　jia PATCH /api/works/1/ratings/6
3. T4-11　jia DELETE /api/reviews/4
4. T4-11　查询核验
5. T4-11　查询核验

测试输入

```text
jia POST /api/works/1/ratings {"stars":2}
jia PATCH /api/works/1/ratings/6 {"stars":3}
jia DELETE /api/reviews/4
SELECT status,stars,body FROM work_statuses LEFT JOIN ratings USING(user_id,work_id) LEFT JOIN reviews USING(user_id,work_id) WHERE user_id=1 AND work_id=1
SELECT count(*) FROM review_likes
```

### T4-11 重评换号，旧号无效，删评清赞，保留新分

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|重评编号已改变|是|是|是|
|甲内容 / 记录 1 / 观影状态|看过|看过|是|
|甲内容 / 记录 1 / 星级|2|2|是|
|甲内容 / 记录 1 / 短评正文|空值|空值|是|
|全库剩余点赞数|0|0|是|

请求预期　HTTP 201 → 404 NOT_FOUND → 204

请求实际　HTTP 201 → 404 NOT_FOUND → 204

证据见 [底层断言](assertions.md#t4-11) 与 JSONL 第 43 行。

场景判定　**PASS**。人工用例关联　M12。

<a id="b17"></a>

## B17 评分输入边界

测试目的　八种非法输入均拒绝，合法评分仍可写入

前置条件　恢复 P06 夹具，仅甲登录，X 无票，Y 有甲乙两票

1. T5-01　jia POST /api/sessions
2. T5-01　yi POST /api/sessions
3. T5-01　jia POST /api/works/1/ratings
4. T5-01　查询核验
5. T5-02　jia POST /api/works/1/ratings
6. T5-02　查询核验
7. T5-03　jia POST /api/works/1/ratings
8. T5-03　查询核验
9. T5-04　jia POST /api/works/1/ratings
10. T5-04　查询核验
11. T5-05　jia POST /api/works/1/ratings
12. T5-05　查询核验
13. T5-06　jia POST /api/works/1/ratings
14. T5-06　查询核验
15. T5-07　jia POST /api/works/1/ratings
16. T5-07　查询核验
17. T5-08　jia POST /api/works/1/ratings
18. T5-08　查询核验
19. T5-09　执行写入
20. T5-09　执行写入
21. T5-09　执行写入
22. T5-09　执行写入

测试输入

```text
jia POST /api/sessions {"username":"jia"}
yi POST /api/sessions {"username":"yi"}
jia POST /api/works/1/ratings {"stars":0}
SELECT stars FROM ratings WHERE work_id=1
jia POST /api/works/1/ratings {"stars":6}
SELECT stars FROM ratings WHERE work_id=1
jia POST /api/works/1/ratings {"stars":3.5}
SELECT stars FROM ratings WHERE work_id=1
jia POST /api/works/1/ratings {"stars":4.0}
SELECT stars FROM ratings WHERE work_id=1
jia POST /api/works/1/ratings {"stars":true}
SELECT stars FROM ratings WHERE work_id=1
jia POST /api/works/1/ratings {"stars":"4"}
SELECT stars FROM ratings WHERE work_id=1
jia POST /api/works/1/ratings {"stars":null}
SELECT stars FROM ratings WHERE work_id=1
jia POST /api/works/1/ratings {}
SELECT stars FROM ratings WHERE work_id=1
INSERT INTO ratings(user_id,work_id,stars) VALUES (1,1,5)
INSERT INTO ratings(user_id,work_id,stars) VALUES (2,1,1)
INSERT INTO review_likes(user_id,review_id) VALUES(1,1)
INSERT INTO follows(follower_id,followed_id) VALUES(1,2)
```

### T5-01 API 非法输入 {'stars': 0}

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|接口错误码|INVALID_INPUT|INVALID_INPUT|是|
|已保存评分|空集合|空集合|是|

请求预期　HTTP 201 → 201 → 422 INVALID_INPUT

请求实际　HTTP 201 → 201 → 422 INVALID_INPUT

证据见 [底层断言](assertions.md#t5-01) 与 JSONL 第 44 行。

### T5-02 API 非法输入 {'stars': 6}

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|接口错误码|INVALID_INPUT|INVALID_INPUT|是|
|已保存评分|空集合|空集合|是|

请求预期　HTTP 422 INVALID_INPUT

请求实际　HTTP 422 INVALID_INPUT

证据见 [底层断言](assertions.md#t5-02) 与 JSONL 第 45 行。

### T5-03 API 非法输入 {'stars': 3.5}

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|接口错误码|INVALID_INPUT|INVALID_INPUT|是|
|已保存评分|空集合|空集合|是|

请求预期　HTTP 422 INVALID_INPUT

请求实际　HTTP 422 INVALID_INPUT

证据见 [底层断言](assertions.md#t5-03) 与 JSONL 第 46 行。

### T5-04 API 非法输入 {'stars': 4.0}

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|接口错误码|INVALID_INPUT|INVALID_INPUT|是|
|已保存评分|空集合|空集合|是|

请求预期　HTTP 422 INVALID_INPUT

请求实际　HTTP 422 INVALID_INPUT

证据见 [底层断言](assertions.md#t5-04) 与 JSONL 第 47 行。

### T5-05 API 非法输入 {'stars': True}

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|接口错误码|INVALID_INPUT|INVALID_INPUT|是|
|已保存评分|空集合|空集合|是|

请求预期　HTTP 422 INVALID_INPUT

请求实际　HTTP 422 INVALID_INPUT

证据见 [底层断言](assertions.md#t5-05) 与 JSONL 第 48 行。

### T5-06 API 非法输入 {'stars': '4'}

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|接口错误码|INVALID_INPUT|INVALID_INPUT|是|
|已保存评分|空集合|空集合|是|

请求预期　HTTP 422 INVALID_INPUT

请求实际　HTTP 422 INVALID_INPUT

证据见 [底层断言](assertions.md#t5-06) 与 JSONL 第 49 行。

### T5-07 API 非法输入 {'stars': None}

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|接口错误码|INVALID_INPUT|INVALID_INPUT|是|
|已保存评分|空集合|空集合|是|

请求预期　HTTP 422 INVALID_INPUT

请求实际　HTTP 422 INVALID_INPUT

证据见 [底层断言](assertions.md#t5-07) 与 JSONL 第 50 行。

### T5-08 API 非法输入 {}

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|接口错误码|INVALID_INPUT|INVALID_INPUT|是|
|已保存评分|空集合|空集合|是|

请求预期　HTTP 422 INVALID_INPUT

请求实际　HTTP 422 INVALID_INPUT

证据见 [底层断言](assertions.md#t5-08) 与 JSONL 第 51 行。

### T5-09 合法对照，同人换片、同片换人、赞、关注

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|同人另一电影评分行数|1|1|是|
|同片另一用户评分行数|1|1|是|
|合法点赞行数|1|1|是|
|合法关注行数|1|1|是|

请求预期　仅数据库核验，无 HTTP 请求

请求实际　仅数据库核验，无 HTTP 请求

证据见 [底层断言](assertions.md#t5-09) 与 JSONL 第 52 行。

场景判定　**PASS**。人工用例关联　M05。

<a id="b18"></a>

## B18 账号和评分唯一性

测试目的　数据库直接写入也执行用户名和同人同片唯一约束

前置条件　恢复 P06 夹具，仅甲登录，X 无票，Y 有甲乙两票，先完成 T5-09

1. T5-10　查询核验
2. T5-10　执行写入
3. T5-10　查询核验
4. T5-11　查询核验
5. T5-11　执行写入
6. T5-11　查询核验

测试输入

```text
SELECT user_id,username,nickname FROM users ORDER BY 1,2
INSERT INTO users(username,nickname,password_hash) SELECT username,nickname,password_hash FROM users WHERE user_id=1
SELECT user_id,username,nickname FROM users ORDER BY 1,2
SELECT * FROM ratings ORDER BY 1,2
INSERT INTO ratings(user_id,work_id,stars) VALUES (1,1,2)
SELECT * FROM ratings ORDER BY 1,2
```

### T5-10 SQL 用户名唯一 后复查原表

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|SQLSTATE|23505|23505|是|
|约束或列名|users_username_ci|users_username_ci|是|
|失败前后原表完全相同|是|是|是|

请求预期　仅数据库核验，无 HTTP 请求

请求实际　仅数据库核验，无 HTTP 请求

证据见 [底层断言](assertions.md#t5-10) 与 JSONL 第 53 行。

### T5-11 SQL 同人同片重复 后复查原表

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|SQLSTATE|23505|23505|是|
|约束或列名|ratings_pkey|ratings_pkey|是|
|失败前后原表完全相同|是|是|是|

请求预期　仅数据库核验，无 HTTP 请求

请求实际　仅数据库核验，无 HTTP 请求

证据见 [底层断言](assertions.md#t5-11) 与 JSONL 第 54 行。

场景判定　**PASS**。人工用例关联　自动 SQL。

<a id="b19"></a>

## B19 星级和外键约束

测试目的　绕过接口后，CHECK、非空与作品外键仍有效

前置条件　恢复 P06 夹具，仅甲登录，X 无票，Y 有甲乙两票，先完成 T5-11

1. T5-12　查询核验
2. T5-12　执行写入
3. T5-12　查询核验
4. T5-13　查询核验
5. T5-13　执行写入
6. T5-13　查询核验
7. T5-14　查询核验
8. T5-14　执行写入
9. T5-14　查询核验
10. T5-15　查询核验
11. T5-15　执行写入
12. T5-15　查询核验

测试输入

```text
SELECT * FROM ratings ORDER BY 1,2
INSERT INTO ratings(user_id,work_id,stars) VALUES (3,1,0)
SELECT * FROM ratings ORDER BY 1,2
SELECT * FROM ratings ORDER BY 1,2
INSERT INTO ratings(user_id,work_id,stars) VALUES (3,1,6)
SELECT * FROM ratings ORDER BY 1,2
SELECT * FROM ratings ORDER BY 1,2
INSERT INTO ratings(user_id,work_id,stars) VALUES (3,1,NULL)
SELECT * FROM ratings ORDER BY 1,2
SELECT * FROM ratings ORDER BY 1,2
INSERT INTO ratings(user_id,work_id,stars) VALUES (3,99,3)
SELECT * FROM ratings ORDER BY 1,2
```

### T5-12 SQL 未打分者 0 星 后复查原表

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|SQLSTATE|23514|23514|是|
|约束或列名|ratings_stars_check|ratings_stars_check|是|
|失败前后原表完全相同|是|是|是|

请求预期　仅数据库核验，无 HTTP 请求

请求实际　仅数据库核验，无 HTTP 请求

证据见 [底层断言](assertions.md#t5-12) 与 JSONL 第 55 行。

### T5-13 SQL 未打分者 6 星 后复查原表

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|SQLSTATE|23514|23514|是|
|约束或列名|ratings_stars_check|ratings_stars_check|是|
|失败前后原表完全相同|是|是|是|

请求预期　仅数据库核验，无 HTTP 请求

请求实际　仅数据库核验，无 HTTP 请求

证据见 [底层断言](assertions.md#t5-13) 与 JSONL 第 56 行。

### T5-14 SQL 非空列 后复查原表

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|SQLSTATE|23502|23502|是|
|约束或列名|stars|stars|是|
|失败前后原表完全相同|是|是|是|

请求预期　仅数据库核验，无 HTTP 请求

请求实际　仅数据库核验，无 HTTP 请求

证据见 [底层断言](assertions.md#t5-14) 与 JSONL 第 57 行。

### T5-15 SQL 作品外键 后复查原表

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|SQLSTATE|23503|23503|是|
|约束或列名|ratings_work_id_fkey|ratings_work_id_fkey|是|
|失败前后原表完全相同|是|是|是|

请求预期　仅数据库核验，无 HTTP 请求

请求实际　仅数据库核验，无 HTTP 请求

证据见 [底层断言](assertions.md#t5-15) 与 JSONL 第 58 行。

场景判定　**PASS**。人工用例关联　自动 SQL。

<a id="b20"></a>

## B20 社区关系约束

测试目的　片单项、点赞、关注唯一且禁止自关注

前置条件　恢复 P06 夹具，仅甲登录，X 无票，Y 有甲乙两票，先完成 T5-15

1. T5-16　查询核验
2. T5-16　执行写入
3. T5-16　查询核验
4. T5-17　查询核验
5. T5-17　执行写入
6. T5-17　查询核验
7. T5-18　查询核验
8. T5-18　执行写入
9. T5-18　查询核验
10. T5-19　查询核验
11. T5-19　执行写入
12. T5-19　查询核验

测试输入

```text
SELECT * FROM list_items ORDER BY 1,2
INSERT INTO list_items(playlist_id,work_id,recommendation) VALUES(1,2,'重复')
SELECT * FROM list_items ORDER BY 1,2
SELECT * FROM review_likes ORDER BY 1,2
INSERT INTO review_likes(user_id,review_id) VALUES(1,1)
SELECT * FROM review_likes ORDER BY 1,2
SELECT * FROM follows ORDER BY 1,2
INSERT INTO follows(follower_id,followed_id) VALUES(1,2)
SELECT * FROM follows ORDER BY 1,2
SELECT * FROM follows ORDER BY 1,2
INSERT INTO follows(follower_id,followed_id) VALUES(3,3)
SELECT * FROM follows ORDER BY 1,2
```

### T5-16 SQL 同单同片组合键 后复查原表

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|SQLSTATE|23505|23505|是|
|约束或列名|list_items_pkey|list_items_pkey|是|
|失败前后原表完全相同|是|是|是|

请求预期　仅数据库核验，无 HTTP 请求

请求实际　仅数据库核验，无 HTTP 请求

证据见 [底层断言](assertions.md#t5-16) 与 JSONL 第 59 行。

### T5-17 SQL 同人同评组合键 后复查原表

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|SQLSTATE|23505|23505|是|
|约束或列名|review_likes_pkey|review_likes_pkey|是|
|失败前后原表完全相同|是|是|是|

请求预期　仅数据库核验，无 HTTP 请求

请求实际　仅数据库核验，无 HTTP 请求

证据见 [底层断言](assertions.md#t5-17) 与 JSONL 第 60 行。

### T5-18 SQL 关注关系单向唯一 后复查原表

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|SQLSTATE|23505|23505|是|
|约束或列名|follows_pkey|follows_pkey|是|
|失败前后原表完全相同|是|是|是|

请求预期　仅数据库核验，无 HTTP 请求

请求实际　仅数据库核验，无 HTTP 请求

证据见 [底层断言](assertions.md#t5-18) 与 JSONL 第 61 行。

### T5-19 SQL 自关注 后复查原表

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|SQLSTATE|23514|23514|是|
|约束或列名|no_self_follow|no_self_follow|是|
|失败前后原表完全相同|是|是|是|

请求预期　仅数据库核验，无 HTTP 请求

请求实际　仅数据库核验，无 HTTP 请求

证据见 [底层断言](assertions.md#t5-19) 与 JSONL 第 62 行。

场景判定　**PASS**。人工用例关联　自动 SQL。

<a id="b21"></a>

## B21 零票与首次评分

测试目的　零票均分为空，新增一票后各统计出口一致

前置条件　恢复 P06 夹具，X 从零票起，Y 两票均分 4，另连逐票核算

1. T6-01　jia POST /api/sessions
2. T6-01　yi POST /api/sessions
3. T6-01　guest GET /api/rankings
4. T6-01　查询核验
5. T6-01　guest GET /api/works/1
6. T6-01　guest GET /api/works/1/stats
7. T6-01　查询核验
8. T6-01　guest GET /api/works/2
9. T6-01　guest GET /api/works/2/stats
10. T6-01　jia GET /api/me/records
11. T6-01　yi GET /api/me/records
12. T6-02　jia POST /api/works/1/ratings
13. T6-02　guest GET /api/rankings
14. T6-02　查询核验
15. T6-02　guest GET /api/works/1
16. T6-02　guest GET /api/works/1/stats
17. T6-02　查询核验
18. T6-02　guest GET /api/works/2
19. T6-02　guest GET /api/works/2/stats
20. T6-02　jia GET /api/me/records
21. T6-02　yi GET /api/me/records

测试输入

```text
jia POST /api/sessions {"username":"jia"}
yi POST /api/sessions {"username":"yi"}
guest GET /api/rankings
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [1]
guest GET /api/works/1
guest GET /api/works/1/stats
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [2]
guest GET /api/works/2
guest GET /api/works/2/stats
jia GET /api/me/records
yi GET /api/me/records
jia POST /api/works/1/ratings {"stars":5}
guest GET /api/rankings
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [1]
guest GET /api/works/1
guest GET /api/works/1/stats
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [2]
guest GET /api/works/2
guest GET /api/works/2/stats
jia GET /api/me/records
yi GET /api/me/records
```

### T6-01 0 初始

人数按有效评分行计数，总星数逐票相加，均分为总星数除以人数，零票为空。1 至 5 星人数分别累计，相同星级分别计票。榜单按精确均分降序、人数降序，同键并列，后续名次跳号。表中独立计算、详情接口、统计视图和排行榜接口均逐字段展示。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|逐电影对账 / 电影 1 / 原始投票|空集合|空集合|是|
|逐电影对账 / 电影 1 / 独立计算 / 人数|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 总星数|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 5 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 精确均分|空值|空值|是|
|逐电影对账 / 电影 1 / 独立计算 / 一位小数展示|空值|空值|是|
|逐电影对账 / 电影 1 / 详情接口 / 人数|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 总星数|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 5 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 精确均分|空值|空值|是|
|逐电影对账 / 电影 1 / 详情接口 / 一位小数展示|空值|空值|是|
|逐电影对账 / 电影 1 / 统计视图 / 人数|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 总星数|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 5 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 精确均分|空值|空值|是|
|逐电影对账 / 电影 1 / 统计视图 / 一位小数展示|空值|空值|是|
|逐电影对账 / 电影 1 / 排行榜接口|空值|空值|是|
|逐电影对账 / 电影 2 / 原始投票 / 用户 1|5|5|是|
|逐电影对账 / 电影 2 / 原始投票 / 用户 2|3|3|是|
|逐电影对账 / 电影 2 / 独立计算 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 独立计算 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 独立计算 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 独立计算 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 详情接口 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 详情接口 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 详情接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 详情接口 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 统计视图 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 统计视图 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 统计视图 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 统计视图 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 一位小数展示|4.0|4.0|是|
|榜单名次顺序 / 第 1 项 / 电影编号|2|2|是|
|榜单名次顺序 / 第 1 项 / 名次|1|1|是|
|榜单电影总数|1|1|是|
|X 标签数|2|2|是|
|X 本站短评数|3|3|是|
|X 来源参考分|7.5|7.5|是|
|两人个人评分 / 用户 1|空集合|空集合|是|
|两人个人评分 / 用户 2|空集合|空集合|是|
|写接口返回统计|空值|空值|是|

请求预期　HTTP 201 → 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200

请求实际　HTTP 201 → 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200

证据见 [底层断言](assertions.md#t6-01) 与 JSONL 第 63 行。

### T6-02 1 甲 5

人数按有效评分行计数，总星数逐票相加，均分为总星数除以人数，零票为空。1 至 5 星人数分别累计，相同星级分别计票。榜单按精确均分降序、人数降序，同键并列，后续名次跳号。表中独立计算、详情接口、统计视图和排行榜接口均逐字段展示。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|逐电影对账 / 电影 1 / 原始投票 / 用户 1|5|5|是|
|逐电影对账 / 电影 1 / 独立计算 / 人数|1|1|是|
|逐电影对账 / 电影 1 / 独立计算 / 总星数|5|5|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 1 / 独立计算 / 精确均分|5.0000000000000000|5.0000000000000000|是|
|逐电影对账 / 电影 1 / 独立计算 / 一位小数展示|5.0|5.0|是|
|逐电影对账 / 电影 1 / 详情接口 / 人数|1|1|是|
|逐电影对账 / 电影 1 / 详情接口 / 总星数|5|5|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 1 / 详情接口 / 精确均分|5.0000000000000000|5.0000000000000000|是|
|逐电影对账 / 电影 1 / 详情接口 / 一位小数展示|5.0|5.0|是|
|逐电影对账 / 电影 1 / 统计视图 / 人数|1|1|是|
|逐电影对账 / 电影 1 / 统计视图 / 总星数|5|5|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 1 / 统计视图 / 精确均分|5.0000000000000000|5.0000000000000000|是|
|逐电影对账 / 电影 1 / 统计视图 / 一位小数展示|5.0|5.0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 人数|1|1|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 总星数|5|5|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 精确均分|5.0000000000000000|5.0000000000000000|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 一位小数展示|5.0|5.0|是|
|逐电影对账 / 电影 2 / 原始投票 / 用户 1|5|5|是|
|逐电影对账 / 电影 2 / 原始投票 / 用户 2|3|3|是|
|逐电影对账 / 电影 2 / 独立计算 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 独立计算 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 独立计算 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 独立计算 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 详情接口 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 详情接口 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 详情接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 详情接口 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 统计视图 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 统计视图 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 统计视图 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 统计视图 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 一位小数展示|4.0|4.0|是|
|榜单名次顺序 / 第 1 项 / 电影编号|1|1|是|
|榜单名次顺序 / 第 1 项 / 名次|1|1|是|
|榜单名次顺序 / 第 2 项 / 电影编号|2|2|是|
|榜单名次顺序 / 第 2 项 / 名次|2|2|是|
|榜单电影总数|2|2|是|
|X 标签数|2|2|是|
|X 本站短评数|3|3|是|
|X 来源参考分|7.5|7.5|是|
|两人个人评分 / 用户 1 / 电影 1 的星级|5|5|是|
|两人个人评分 / 用户 2|空集合|空集合|是|
|写接口返回统计 / 人数|1|1|是|
|写接口返回统计 / 总星数|5|5|是|
|写接口返回统计 / 星级人数 / 1 星|0|0|是|
|写接口返回统计 / 星级人数 / 2 星|0|0|是|
|写接口返回统计 / 星级人数 / 3 星|0|0|是|
|写接口返回统计 / 星级人数 / 4 星|0|0|是|
|写接口返回统计 / 星级人数 / 5 星|1|1|是|
|写接口返回统计 / 精确均分|5.0000000000000000|5.0000000000000000|是|
|写接口返回统计 / 一位小数展示|5.0|5.0|是|

请求预期　HTTP 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200

请求实际　HTTP 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200

证据见 [底层断言](assertions.md#t6-02) 与 JSONL 第 64 行。

场景判定　**PASS**。人工用例关联　M04 M05。

<a id="b22"></a>

## B22 失败写入不污染统计

测试目的　重复和越权请求失败后票数、分布与榜单保持一致

前置条件　恢复 P06 夹具，X 从零票起，Y 两票均分 4，另连逐票核算，先完成 T6-02

1. T6-03　jia POST /api/works/1/ratings
2. T6-03　guest GET /api/rankings
3. T6-03　查询核验
4. T6-03　guest GET /api/works/1
5. T6-03　guest GET /api/works/1/stats
6. T6-03　查询核验
7. T6-03　guest GET /api/works/2
8. T6-03　guest GET /api/works/2/stats
9. T6-03　jia GET /api/me/records
10. T6-03　yi GET /api/me/records
11. T6-04　yi PATCH /api/works/1/ratings/6
12. T6-04　guest GET /api/rankings
13. T6-04　查询核验
14. T6-04　guest GET /api/works/1
15. T6-04　guest GET /api/works/1/stats
16. T6-04　查询核验
17. T6-04　guest GET /api/works/2
18. T6-04　guest GET /api/works/2/stats
19. T6-04　jia GET /api/me/records
20. T6-04　yi GET /api/me/records

测试输入

```text
jia POST /api/works/1/ratings {"stars":1}
guest GET /api/rankings
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [1]
guest GET /api/works/1
guest GET /api/works/1/stats
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [2]
guest GET /api/works/2
guest GET /api/works/2/stats
jia GET /api/me/records
yi GET /api/me/records
yi PATCH /api/works/1/ratings/6 {"stars":4}
guest GET /api/rankings
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [1]
guest GET /api/works/1
guest GET /api/works/1/stats
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [2]
guest GET /api/works/2
guest GET /api/works/2/stats
jia GET /api/me/records
yi GET /api/me/records
```

### T6-03 1a 甲重复新增 1 星被拒

人数按有效评分行计数，总星数逐票相加，均分为总星数除以人数，零票为空。1 至 5 星人数分别累计，相同星级分别计票。榜单按精确均分降序、人数降序，同键并列，后续名次跳号。表中独立计算、详情接口、统计视图和排行榜接口均逐字段展示。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|逐电影对账 / 电影 1 / 原始投票 / 用户 1|5|5|是|
|逐电影对账 / 电影 1 / 独立计算 / 人数|1|1|是|
|逐电影对账 / 电影 1 / 独立计算 / 总星数|5|5|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 1 / 独立计算 / 精确均分|5.0000000000000000|5.0000000000000000|是|
|逐电影对账 / 电影 1 / 独立计算 / 一位小数展示|5.0|5.0|是|
|逐电影对账 / 电影 1 / 详情接口 / 人数|1|1|是|
|逐电影对账 / 电影 1 / 详情接口 / 总星数|5|5|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 1 / 详情接口 / 精确均分|5.0000000000000000|5.0000000000000000|是|
|逐电影对账 / 电影 1 / 详情接口 / 一位小数展示|5.0|5.0|是|
|逐电影对账 / 电影 1 / 统计视图 / 人数|1|1|是|
|逐电影对账 / 电影 1 / 统计视图 / 总星数|5|5|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 1 / 统计视图 / 精确均分|5.0000000000000000|5.0000000000000000|是|
|逐电影对账 / 电影 1 / 统计视图 / 一位小数展示|5.0|5.0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 人数|1|1|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 总星数|5|5|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 精确均分|5.0000000000000000|5.0000000000000000|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 一位小数展示|5.0|5.0|是|
|逐电影对账 / 电影 2 / 原始投票 / 用户 1|5|5|是|
|逐电影对账 / 电影 2 / 原始投票 / 用户 2|3|3|是|
|逐电影对账 / 电影 2 / 独立计算 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 独立计算 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 独立计算 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 独立计算 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 详情接口 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 详情接口 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 详情接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 详情接口 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 统计视图 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 统计视图 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 统计视图 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 统计视图 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 一位小数展示|4.0|4.0|是|
|榜单名次顺序 / 第 1 项 / 电影编号|1|1|是|
|榜单名次顺序 / 第 1 项 / 名次|1|1|是|
|榜单名次顺序 / 第 2 项 / 电影编号|2|2|是|
|榜单名次顺序 / 第 2 项 / 名次|2|2|是|
|榜单电影总数|2|2|是|
|X 标签数|2|2|是|
|X 本站短评数|3|3|是|
|X 来源参考分|7.5|7.5|是|
|两人个人评分 / 用户 1 / 电影 1 的星级|5|5|是|
|两人个人评分 / 用户 2|空集合|空集合|是|
|写接口返回统计|空值|空值|是|

请求预期　HTTP 409 RATING_EXISTS → 200 → 200 → 200 → 200 → 200 → 200 → 200

请求实际　HTTP 409 RATING_EXISTS → 200 → 200 → 200 → 200 → 200 → 200 → 200

证据见 [底层断言](assertions.md#t6-03) 与 JSONL 第 65 行。

### T6-04 1b 乙改甲被拒

人数按有效评分行计数，总星数逐票相加，均分为总星数除以人数，零票为空。1 至 5 星人数分别累计，相同星级分别计票。榜单按精确均分降序、人数降序，同键并列，后续名次跳号。表中独立计算、详情接口、统计视图和排行榜接口均逐字段展示。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|逐电影对账 / 电影 1 / 原始投票 / 用户 1|5|5|是|
|逐电影对账 / 电影 1 / 独立计算 / 人数|1|1|是|
|逐电影对账 / 电影 1 / 独立计算 / 总星数|5|5|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 1 / 独立计算 / 精确均分|5.0000000000000000|5.0000000000000000|是|
|逐电影对账 / 电影 1 / 独立计算 / 一位小数展示|5.0|5.0|是|
|逐电影对账 / 电影 1 / 详情接口 / 人数|1|1|是|
|逐电影对账 / 电影 1 / 详情接口 / 总星数|5|5|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 1 / 详情接口 / 精确均分|5.0000000000000000|5.0000000000000000|是|
|逐电影对账 / 电影 1 / 详情接口 / 一位小数展示|5.0|5.0|是|
|逐电影对账 / 电影 1 / 统计视图 / 人数|1|1|是|
|逐电影对账 / 电影 1 / 统计视图 / 总星数|5|5|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 1 / 统计视图 / 精确均分|5.0000000000000000|5.0000000000000000|是|
|逐电影对账 / 电影 1 / 统计视图 / 一位小数展示|5.0|5.0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 人数|1|1|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 总星数|5|5|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 精确均分|5.0000000000000000|5.0000000000000000|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 一位小数展示|5.0|5.0|是|
|逐电影对账 / 电影 2 / 原始投票 / 用户 1|5|5|是|
|逐电影对账 / 电影 2 / 原始投票 / 用户 2|3|3|是|
|逐电影对账 / 电影 2 / 独立计算 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 独立计算 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 独立计算 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 独立计算 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 详情接口 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 详情接口 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 详情接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 详情接口 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 统计视图 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 统计视图 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 统计视图 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 统计视图 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 一位小数展示|4.0|4.0|是|
|榜单名次顺序 / 第 1 项 / 电影编号|1|1|是|
|榜单名次顺序 / 第 1 项 / 名次|1|1|是|
|榜单名次顺序 / 第 2 项 / 电影编号|2|2|是|
|榜单名次顺序 / 第 2 项 / 名次|2|2|是|
|榜单电影总数|2|2|是|
|X 标签数|2|2|是|
|X 本站短评数|3|3|是|
|X 来源参考分|7.5|7.5|是|
|两人个人评分 / 用户 1 / 电影 1 的星级|5|5|是|
|两人个人评分 / 用户 2|空集合|空集合|是|
|写接口返回统计|空值|空值|是|

请求预期　HTTP 403 FORBIDDEN → 200 → 200 → 200 → 200 → 200 → 200 → 200

请求实际　HTTP 403 FORBIDDEN → 200 → 200 → 200 → 200 → 200 → 200 → 200

证据见 [底层断言](assertions.md#t6-04) 与 JSONL 第 66 行。

场景判定　**PASS**。人工用例关联　M11。

<a id="b23"></a>

## B23 评分新增修改删除全周期

测试目的　逐票重算人数、总分和分布，删除至零票

前置条件　恢复 P06 夹具，X 从零票起，Y 两票均分 4，另连逐票核算，先完成 T6-04

1. T6-05　yi POST /api/works/1/ratings
2. T6-05　guest GET /api/rankings
3. T6-05　查询核验
4. T6-05　guest GET /api/works/1
5. T6-05　guest GET /api/works/1/stats
6. T6-05　查询核验
7. T6-05　guest GET /api/works/2
8. T6-05　guest GET /api/works/2/stats
9. T6-05　jia GET /api/me/records
10. T6-05　yi GET /api/me/records
11. T6-06　jia PATCH /api/works/1/ratings/6
12. T6-06　guest GET /api/rankings
13. T6-06　查询核验
14. T6-06　guest GET /api/works/1
15. T6-06　guest GET /api/works/1/stats
16. T6-06　查询核验
17. T6-06　guest GET /api/works/2
18. T6-06　guest GET /api/works/2/stats
19. T6-06　jia GET /api/me/records
20. T6-06　yi GET /api/me/records
21. T6-07　yi DELETE /api/works/1/ratings/8
22. T6-07　guest GET /api/rankings
23. T6-07　查询核验
24. T6-07　guest GET /api/works/1
25. T6-07　guest GET /api/works/1/stats
26. T6-07　查询核验
27. T6-07　guest GET /api/works/2
28. T6-07　guest GET /api/works/2/stats
29. T6-07　jia GET /api/me/records
30. T6-07　yi GET /api/me/records
31. T6-08　jia DELETE /api/works/1/ratings/6
32. T6-08　guest GET /api/rankings
33. T6-08　查询核验
34. T6-08　guest GET /api/works/1
35. T6-08　guest GET /api/works/1/stats
36. T6-08　查询核验
37. T6-08　guest GET /api/works/2
38. T6-08　guest GET /api/works/2/stats
39. T6-08　jia GET /api/me/records
40. T6-08　yi GET /api/me/records

测试输入

```text
yi POST /api/works/1/ratings {"stars":3}
guest GET /api/rankings
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [1]
guest GET /api/works/1
guest GET /api/works/1/stats
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [2]
guest GET /api/works/2
guest GET /api/works/2/stats
jia GET /api/me/records
yi GET /api/me/records
jia PATCH /api/works/1/ratings/6 {"stars":1}
guest GET /api/rankings
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [1]
guest GET /api/works/1
guest GET /api/works/1/stats
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [2]
guest GET /api/works/2
guest GET /api/works/2/stats
jia GET /api/me/records
yi GET /api/me/records
yi DELETE /api/works/1/ratings/8
guest GET /api/rankings
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [1]
guest GET /api/works/1
guest GET /api/works/1/stats
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [2]
guest GET /api/works/2
guest GET /api/works/2/stats
jia GET /api/me/records
yi GET /api/me/records
jia DELETE /api/works/1/ratings/6
guest GET /api/rankings
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [1]
guest GET /api/works/1
guest GET /api/works/1/stats
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [2]
guest GET /api/works/2
guest GET /api/works/2/stats
jia GET /api/me/records
yi GET /api/me/records
```

### T6-05 2 乙 3

人数按有效评分行计数，总星数逐票相加，均分为总星数除以人数，零票为空。1 至 5 星人数分别累计，相同星级分别计票。榜单按精确均分降序、人数降序，同键并列，后续名次跳号。表中独立计算、详情接口、统计视图和排行榜接口均逐字段展示。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|逐电影对账 / 电影 1 / 原始投票 / 用户 1|5|5|是|
|逐电影对账 / 电影 1 / 原始投票 / 用户 2|3|3|是|
|逐电影对账 / 电影 1 / 独立计算 / 人数|2|2|是|
|逐电影对账 / 电影 1 / 独立计算 / 总星数|8|8|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 1 / 独立计算 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 1 / 独立计算 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 1 / 详情接口 / 人数|2|2|是|
|逐电影对账 / 电影 1 / 详情接口 / 总星数|8|8|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 1 / 详情接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 1 / 详情接口 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 1 / 统计视图 / 人数|2|2|是|
|逐电影对账 / 电影 1 / 统计视图 / 总星数|8|8|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 1 / 统计视图 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 1 / 统计视图 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 人数|2|2|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 总星数|8|8|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 原始投票 / 用户 1|5|5|是|
|逐电影对账 / 电影 2 / 原始投票 / 用户 2|3|3|是|
|逐电影对账 / 电影 2 / 独立计算 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 独立计算 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 独立计算 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 独立计算 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 详情接口 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 详情接口 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 详情接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 详情接口 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 统计视图 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 统计视图 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 统计视图 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 统计视图 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 一位小数展示|4.0|4.0|是|
|榜单名次顺序 / 第 1 项 / 电影编号|1|1|是|
|榜单名次顺序 / 第 1 项 / 名次|1|1|是|
|榜单名次顺序 / 第 2 项 / 电影编号|2|2|是|
|榜单名次顺序 / 第 2 项 / 名次|1|1|是|
|榜单电影总数|2|2|是|
|X 标签数|2|2|是|
|X 本站短评数|3|3|是|
|X 来源参考分|7.5|7.5|是|
|两人个人评分 / 用户 1 / 电影 1 的星级|5|5|是|
|两人个人评分 / 用户 2 / 电影 1 的星级|3|3|是|
|写接口返回统计 / 人数|2|2|是|
|写接口返回统计 / 总星数|8|8|是|
|写接口返回统计 / 星级人数 / 1 星|0|0|是|
|写接口返回统计 / 星级人数 / 2 星|0|0|是|
|写接口返回统计 / 星级人数 / 3 星|1|1|是|
|写接口返回统计 / 星级人数 / 4 星|0|0|是|
|写接口返回统计 / 星级人数 / 5 星|1|1|是|
|写接口返回统计 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|写接口返回统计 / 一位小数展示|4.0|4.0|是|

请求预期　HTTP 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200

请求实际　HTTP 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200

证据见 [底层断言](assertions.md#t6-05) 与 JSONL 第 67 行。

### T6-06 3 甲 5 改 1

人数按有效评分行计数，总星数逐票相加，均分为总星数除以人数，零票为空。1 至 5 星人数分别累计，相同星级分别计票。榜单按精确均分降序、人数降序，同键并列，后续名次跳号。表中独立计算、详情接口、统计视图和排行榜接口均逐字段展示。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|逐电影对账 / 电影 1 / 原始投票 / 用户 1|1|1|是|
|逐电影对账 / 电影 1 / 原始投票 / 用户 2|3|3|是|
|逐电影对账 / 电影 1 / 独立计算 / 人数|2|2|是|
|逐电影对账 / 电影 1 / 独立计算 / 总星数|4|4|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 1 星|1|1|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 5 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 精确均分|2.0000000000000000|2.0000000000000000|是|
|逐电影对账 / 电影 1 / 独立计算 / 一位小数展示|2.0|2.0|是|
|逐电影对账 / 电影 1 / 详情接口 / 人数|2|2|是|
|逐电影对账 / 电影 1 / 详情接口 / 总星数|4|4|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 1 星|1|1|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 5 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 精确均分|2.0000000000000000|2.0000000000000000|是|
|逐电影对账 / 电影 1 / 详情接口 / 一位小数展示|2.0|2.0|是|
|逐电影对账 / 电影 1 / 统计视图 / 人数|2|2|是|
|逐电影对账 / 电影 1 / 统计视图 / 总星数|4|4|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 1 星|1|1|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 5 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 精确均分|2.0000000000000000|2.0000000000000000|是|
|逐电影对账 / 电影 1 / 统计视图 / 一位小数展示|2.0|2.0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 人数|2|2|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 总星数|4|4|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 1 星|1|1|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 5 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 精确均分|2.0000000000000000|2.0000000000000000|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 一位小数展示|2.0|2.0|是|
|逐电影对账 / 电影 2 / 原始投票 / 用户 1|5|5|是|
|逐电影对账 / 电影 2 / 原始投票 / 用户 2|3|3|是|
|逐电影对账 / 电影 2 / 独立计算 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 独立计算 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 独立计算 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 独立计算 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 详情接口 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 详情接口 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 详情接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 详情接口 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 统计视图 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 统计视图 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 统计视图 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 统计视图 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 一位小数展示|4.0|4.0|是|
|榜单名次顺序 / 第 1 项 / 电影编号|2|2|是|
|榜单名次顺序 / 第 1 项 / 名次|1|1|是|
|榜单名次顺序 / 第 2 项 / 电影编号|1|1|是|
|榜单名次顺序 / 第 2 项 / 名次|2|2|是|
|榜单电影总数|2|2|是|
|X 标签数|2|2|是|
|X 本站短评数|3|3|是|
|X 来源参考分|7.5|7.5|是|
|两人个人评分 / 用户 1 / 电影 1 的星级|1|1|是|
|两人个人评分 / 用户 2 / 电影 1 的星级|3|3|是|
|写接口返回统计 / 人数|2|2|是|
|写接口返回统计 / 总星数|4|4|是|
|写接口返回统计 / 星级人数 / 1 星|1|1|是|
|写接口返回统计 / 星级人数 / 2 星|0|0|是|
|写接口返回统计 / 星级人数 / 3 星|1|1|是|
|写接口返回统计 / 星级人数 / 4 星|0|0|是|
|写接口返回统计 / 星级人数 / 5 星|0|0|是|
|写接口返回统计 / 精确均分|2.0000000000000000|2.0000000000000000|是|
|写接口返回统计 / 一位小数展示|2.0|2.0|是|

请求预期　HTTP 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200

请求实际　HTTP 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200

证据见 [底层断言](assertions.md#t6-06) 与 JSONL 第 68 行。

### T6-07 4 乙删

人数按有效评分行计数，总星数逐票相加，均分为总星数除以人数，零票为空。1 至 5 星人数分别累计，相同星级分别计票。榜单按精确均分降序、人数降序，同键并列，后续名次跳号。表中独立计算、详情接口、统计视图和排行榜接口均逐字段展示。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|逐电影对账 / 电影 1 / 原始投票 / 用户 1|1|1|是|
|逐电影对账 / 电影 1 / 独立计算 / 人数|1|1|是|
|逐电影对账 / 电影 1 / 独立计算 / 总星数|1|1|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 1 星|1|1|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 5 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 精确均分|1.0000000000000000|1.0000000000000000|是|
|逐电影对账 / 电影 1 / 独立计算 / 一位小数展示|1.0|1.0|是|
|逐电影对账 / 电影 1 / 详情接口 / 人数|1|1|是|
|逐电影对账 / 电影 1 / 详情接口 / 总星数|1|1|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 1 星|1|1|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 5 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 精确均分|1.0000000000000000|1.00000000000000000000|是|
|逐电影对账 / 电影 1 / 详情接口 / 一位小数展示|1.0|1.0|是|
|逐电影对账 / 电影 1 / 统计视图 / 人数|1|1|是|
|逐电影对账 / 电影 1 / 统计视图 / 总星数|1|1|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 1 星|1|1|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 5 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 精确均分|1.0000000000000000|1.00000000000000000000|是|
|逐电影对账 / 电影 1 / 统计视图 / 一位小数展示|1.0|1.0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 人数|1|1|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 总星数|1|1|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 1 星|1|1|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 5 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 精确均分|1.0000000000000000|1.00000000000000000000|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 一位小数展示|1.0|1.0|是|
|逐电影对账 / 电影 2 / 原始投票 / 用户 1|5|5|是|
|逐电影对账 / 电影 2 / 原始投票 / 用户 2|3|3|是|
|逐电影对账 / 电影 2 / 独立计算 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 独立计算 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 独立计算 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 独立计算 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 详情接口 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 详情接口 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 详情接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 详情接口 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 统计视图 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 统计视图 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 统计视图 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 统计视图 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 一位小数展示|4.0|4.0|是|
|榜单名次顺序 / 第 1 项 / 电影编号|2|2|是|
|榜单名次顺序 / 第 1 项 / 名次|1|1|是|
|榜单名次顺序 / 第 2 项 / 电影编号|1|1|是|
|榜单名次顺序 / 第 2 项 / 名次|2|2|是|
|榜单电影总数|2|2|是|
|X 标签数|2|2|是|
|X 本站短评数|3|3|是|
|X 来源参考分|7.5|7.5|是|
|两人个人评分 / 用户 1 / 电影 1 的星级|1|1|是|
|两人个人评分 / 用户 2|空集合|空集合|是|
|写接口返回统计 / 人数|1|1|是|
|写接口返回统计 / 总星数|1|1|是|
|写接口返回统计 / 星级人数 / 1 星|1|1|是|
|写接口返回统计 / 星级人数 / 2 星|0|0|是|
|写接口返回统计 / 星级人数 / 3 星|0|0|是|
|写接口返回统计 / 星级人数 / 4 星|0|0|是|
|写接口返回统计 / 星级人数 / 5 星|0|0|是|
|写接口返回统计 / 精确均分|1.0000000000000000|1.00000000000000000000|是|
|写接口返回统计 / 一位小数展示|1.0|1.0|是|

请求预期　HTTP 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200

请求实际　HTTP 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200

证据见 [底层断言](assertions.md#t6-07) 与 JSONL 第 69 行。

### T6-08 5 甲删至零票

人数按有效评分行计数，总星数逐票相加，均分为总星数除以人数，零票为空。1 至 5 星人数分别累计，相同星级分别计票。榜单按精确均分降序、人数降序，同键并列，后续名次跳号。表中独立计算、详情接口、统计视图和排行榜接口均逐字段展示。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|逐电影对账 / 电影 1 / 原始投票|空集合|空集合|是|
|逐电影对账 / 电影 1 / 独立计算 / 人数|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 总星数|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 5 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 精确均分|空值|空值|是|
|逐电影对账 / 电影 1 / 独立计算 / 一位小数展示|空值|空值|是|
|逐电影对账 / 电影 1 / 详情接口 / 人数|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 总星数|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 5 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 精确均分|空值|空值|是|
|逐电影对账 / 电影 1 / 详情接口 / 一位小数展示|空值|空值|是|
|逐电影对账 / 电影 1 / 统计视图 / 人数|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 总星数|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 5 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 精确均分|空值|空值|是|
|逐电影对账 / 电影 1 / 统计视图 / 一位小数展示|空值|空值|是|
|逐电影对账 / 电影 1 / 排行榜接口|空值|空值|是|
|逐电影对账 / 电影 2 / 原始投票 / 用户 1|5|5|是|
|逐电影对账 / 电影 2 / 原始投票 / 用户 2|3|3|是|
|逐电影对账 / 电影 2 / 独立计算 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 独立计算 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 独立计算 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 独立计算 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 详情接口 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 详情接口 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 详情接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 详情接口 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 统计视图 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 统计视图 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 统计视图 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 统计视图 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 一位小数展示|4.0|4.0|是|
|榜单名次顺序 / 第 1 项 / 电影编号|2|2|是|
|榜单名次顺序 / 第 1 项 / 名次|1|1|是|
|榜单电影总数|1|1|是|
|X 标签数|2|2|是|
|X 本站短评数|3|3|是|
|X 来源参考分|7.5|7.5|是|
|两人个人评分 / 用户 1|空集合|空集合|是|
|两人个人评分 / 用户 2|空集合|空集合|是|
|写接口返回统计 / 人数|0|0|是|
|写接口返回统计 / 总星数|0|0|是|
|写接口返回统计 / 星级人数 / 1 星|0|0|是|
|写接口返回统计 / 星级人数 / 2 星|0|0|是|
|写接口返回统计 / 星级人数 / 3 星|0|0|是|
|写接口返回统计 / 星级人数 / 4 星|0|0|是|
|写接口返回统计 / 星级人数 / 5 星|0|0|是|
|写接口返回统计 / 精确均分|空值|空值|是|
|写接口返回统计 / 一位小数展示|空值|空值|是|

请求预期　HTTP 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200

请求实际　HTTP 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200

证据见 [底层断言](assertions.md#t6-08) 与 JSONL 第 70 行。

场景判定　**PASS**。人工用例关联　M05 M06 M12。

<a id="b24"></a>

## B24 同分排序与多表聚合

测试目的　同均分按人数排序，相同星级分别计票，短评不放大票数

前置条件　恢复 P06 夹具，同星组，另建新片 91313 作为低分对照

1. T6-09　jia POST /api/sessions
2. T6-09　yi POST /api/sessions
3. T6-09　bing POST /api/sessions
4. T6-09　追加对照片
5. T6-09　jia POST /api/works/3/ratings
6. T6-09　yi POST /api/works/3/ratings
7. T6-09　bing POST /api/works/3/ratings
8. T6-09　jia POST /api/works/1/ratings
9. T6-09　guest GET /api/rankings
10. T6-09　查询核验
11. T6-09　guest GET /api/works/1
12. T6-09　guest GET /api/works/1/stats
13. T6-09　查询核验
14. T6-09　guest GET /api/works/2
15. T6-09　guest GET /api/works/2/stats
16. T6-09　查询核验
17. T6-09　guest GET /api/works/3
18. T6-09　guest GET /api/works/3/stats
19. T6-09　jia GET /api/me/records
20. T6-09　yi GET /api/me/records
21. T6-10　yi POST /api/works/1/ratings
22. T6-10　guest GET /api/rankings
23. T6-10　查询核验
24. T6-10　guest GET /api/works/1
25. T6-10　guest GET /api/works/1/stats
26. T6-10　查询核验
27. T6-10　guest GET /api/works/2
28. T6-10　guest GET /api/works/2/stats
29. T6-10　查询核验
30. T6-10　guest GET /api/works/3
31. T6-10　guest GET /api/works/3/stats
32. T6-10　jia GET /api/me/records
33. T6-10　yi GET /api/me/records
34. T6-11　jia POST /api/works/1/reviews
35. T6-11　guest GET /api/rankings
36. T6-11　查询核验
37. T6-11　guest GET /api/works/1
38. T6-11　guest GET /api/works/1/stats
39. T6-11　查询核验
40. T6-11　guest GET /api/works/2
41. T6-11　guest GET /api/works/2/stats
42. T6-11　查询核验
43. T6-11　guest GET /api/works/3
44. T6-11　guest GET /api/works/3/stats
45. T6-11　jia GET /api/me/records
46. T6-11　yi GET /api/me/records

测试输入

```text
jia POST /api/sessions {"username":"jia"}
yi POST /api/sessions {"username":"yi"}
bing POST /api/sessions {"username":"bing"}
91313 暮潮
jia POST /api/works/3/ratings {"stars":2}
yi POST /api/works/3/ratings {"stars":5}
bing POST /api/works/3/ratings {"stars":1}
jia POST /api/works/1/ratings {"stars":4}
guest GET /api/rankings
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [1]
guest GET /api/works/1
guest GET /api/works/1/stats
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [2]
guest GET /api/works/2
guest GET /api/works/2/stats
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [3]
guest GET /api/works/3
guest GET /api/works/3/stats
jia GET /api/me/records
yi GET /api/me/records
yi POST /api/works/1/ratings {"stars":4}
guest GET /api/rankings
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [1]
guest GET /api/works/1
guest GET /api/works/1/stats
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [2]
guest GET /api/works/2
guest GET /api/works/2/stats
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [3]
guest GET /api/works/3
guest GET /api/works/3/stats
jia GET /api/me/records
yi GET /api/me/records
jia POST /api/works/1/reviews {"body":"只增一评"}
guest GET /api/rankings
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [1]
guest GET /api/works/1
guest GET /api/works/1/stats
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [2]
guest GET /api/works/2
guest GET /api/works/2/stats
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [3]
guest GET /api/works/3
guest GET /api/works/3/stats
jia GET /api/me/records
yi GET /api/me/records
```

### T6-09 同均分 4，Y 两票领先 X 一票

人数按有效评分行计数，总星数逐票相加，均分为总星数除以人数，零票为空。1 至 5 星人数分别累计，相同星级分别计票。榜单按精确均分降序、人数降序，同键并列，后续名次跳号。表中独立计算、详情接口、统计视图和排行榜接口均逐字段展示。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|逐电影对账 / 电影 1 / 原始投票 / 用户 1|4|4|是|
|逐电影对账 / 电影 1 / 独立计算 / 人数|1|1|是|
|逐电影对账 / 电影 1 / 独立计算 / 总星数|4|4|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 4 星|1|1|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 5 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 1 / 独立计算 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 1 / 详情接口 / 人数|1|1|是|
|逐电影对账 / 电影 1 / 详情接口 / 总星数|4|4|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 4 星|1|1|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 5 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 1 / 详情接口 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 1 / 统计视图 / 人数|1|1|是|
|逐电影对账 / 电影 1 / 统计视图 / 总星数|4|4|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 4 星|1|1|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 5 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 1 / 统计视图 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 人数|1|1|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 总星数|4|4|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 4 星|1|1|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 5 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 原始投票 / 用户 1|5|5|是|
|逐电影对账 / 电影 2 / 原始投票 / 用户 2|3|3|是|
|逐电影对账 / 电影 2 / 独立计算 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 独立计算 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 独立计算 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 独立计算 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 详情接口 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 详情接口 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 详情接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 详情接口 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 统计视图 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 统计视图 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 统计视图 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 统计视图 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 3 / 原始投票 / 用户 1|2|2|是|
|逐电影对账 / 电影 3 / 原始投票 / 用户 2|5|5|是|
|逐电影对账 / 电影 3 / 原始投票 / 用户 3|1|1|是|
|逐电影对账 / 电影 3 / 独立计算 / 人数|3|3|是|
|逐电影对账 / 电影 3 / 独立计算 / 总星数|8|8|是|
|逐电影对账 / 电影 3 / 独立计算 / 星级人数 / 1 星|1|1|是|
|逐电影对账 / 电影 3 / 独立计算 / 星级人数 / 2 星|1|1|是|
|逐电影对账 / 电影 3 / 独立计算 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 3 / 独立计算 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 3 / 独立计算 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 3 / 独立计算 / 精确均分|2.6666666666666667|2.6666666666666667|是|
|逐电影对账 / 电影 3 / 独立计算 / 一位小数展示|2.7|2.7|是|
|逐电影对账 / 电影 3 / 详情接口 / 人数|3|3|是|
|逐电影对账 / 电影 3 / 详情接口 / 总星数|8|8|是|
|逐电影对账 / 电影 3 / 详情接口 / 星级人数 / 1 星|1|1|是|
|逐电影对账 / 电影 3 / 详情接口 / 星级人数 / 2 星|1|1|是|
|逐电影对账 / 电影 3 / 详情接口 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 3 / 详情接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 3 / 详情接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 3 / 详情接口 / 精确均分|2.6666666666666667|2.6666666666666667|是|
|逐电影对账 / 电影 3 / 详情接口 / 一位小数展示|2.7|2.7|是|
|逐电影对账 / 电影 3 / 统计视图 / 人数|3|3|是|
|逐电影对账 / 电影 3 / 统计视图 / 总星数|8|8|是|
|逐电影对账 / 电影 3 / 统计视图 / 星级人数 / 1 星|1|1|是|
|逐电影对账 / 电影 3 / 统计视图 / 星级人数 / 2 星|1|1|是|
|逐电影对账 / 电影 3 / 统计视图 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 3 / 统计视图 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 3 / 统计视图 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 3 / 统计视图 / 精确均分|2.6666666666666667|2.6666666666666667|是|
|逐电影对账 / 电影 3 / 统计视图 / 一位小数展示|2.7|2.7|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 人数|3|3|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 总星数|8|8|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 星级人数 / 1 星|1|1|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 星级人数 / 2 星|1|1|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 精确均分|2.6666666666666667|2.6666666666666667|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 一位小数展示|2.7|2.7|是|
|榜单名次顺序 / 第 1 项 / 电影编号|2|2|是|
|榜单名次顺序 / 第 1 项 / 名次|1|1|是|
|榜单名次顺序 / 第 2 项 / 电影编号|1|1|是|
|榜单名次顺序 / 第 2 项 / 名次|2|2|是|
|榜单名次顺序 / 第 3 项 / 电影编号|3|3|是|
|榜单名次顺序 / 第 3 项 / 名次|3|3|是|
|榜单电影总数|3|3|是|
|X 标签数|2|2|是|
|X 本站短评数|3|3|是|
|X 来源参考分|7.5|7.5|是|
|两人个人评分 / 用户 1 / 电影 1 的星级|4|4|是|
|两人个人评分 / 用户 2|空集合|空集合|是|
|写接口返回统计 / 人数|1|1|是|
|写接口返回统计 / 总星数|4|4|是|
|写接口返回统计 / 星级人数 / 1 星|0|0|是|
|写接口返回统计 / 星级人数 / 2 星|0|0|是|
|写接口返回统计 / 星级人数 / 3 星|0|0|是|
|写接口返回统计 / 星级人数 / 4 星|1|1|是|
|写接口返回统计 / 星级人数 / 5 星|0|0|是|
|写接口返回统计 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|写接口返回统计 / 一位小数展示|4.0|4.0|是|

请求预期　HTTP 201 → 201 → 201 → 201 → 201 → 201 → 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200

请求实际　HTTP 201 → 201 → 201 → 201 → 201 → 201 → 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200

证据见 [底层断言](assertions.md#t6-09) 与 JSONL 第 71 行。

### T6-10 同星两票，X 两标签三短评，新片 2+5+1，名次 1、1、3

人数按有效评分行计数，总星数逐票相加，均分为总星数除以人数，零票为空。1 至 5 星人数分别累计，相同星级分别计票。榜单按精确均分降序、人数降序，同键并列，后续名次跳号。表中独立计算、详情接口、统计视图和排行榜接口均逐字段展示。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|逐电影对账 / 电影 1 / 原始投票 / 用户 1|4|4|是|
|逐电影对账 / 电影 1 / 原始投票 / 用户 2|4|4|是|
|逐电影对账 / 电影 1 / 独立计算 / 人数|2|2|是|
|逐电影对账 / 电影 1 / 独立计算 / 总星数|8|8|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 4 星|2|2|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 5 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 1 / 独立计算 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 1 / 详情接口 / 人数|2|2|是|
|逐电影对账 / 电影 1 / 详情接口 / 总星数|8|8|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 4 星|2|2|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 5 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 1 / 详情接口 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 1 / 统计视图 / 人数|2|2|是|
|逐电影对账 / 电影 1 / 统计视图 / 总星数|8|8|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 4 星|2|2|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 5 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 1 / 统计视图 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 人数|2|2|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 总星数|8|8|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 4 星|2|2|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 5 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 原始投票 / 用户 1|5|5|是|
|逐电影对账 / 电影 2 / 原始投票 / 用户 2|3|3|是|
|逐电影对账 / 电影 2 / 独立计算 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 独立计算 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 独立计算 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 独立计算 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 详情接口 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 详情接口 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 详情接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 详情接口 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 统计视图 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 统计视图 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 统计视图 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 统计视图 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 3 / 原始投票 / 用户 1|2|2|是|
|逐电影对账 / 电影 3 / 原始投票 / 用户 2|5|5|是|
|逐电影对账 / 电影 3 / 原始投票 / 用户 3|1|1|是|
|逐电影对账 / 电影 3 / 独立计算 / 人数|3|3|是|
|逐电影对账 / 电影 3 / 独立计算 / 总星数|8|8|是|
|逐电影对账 / 电影 3 / 独立计算 / 星级人数 / 1 星|1|1|是|
|逐电影对账 / 电影 3 / 独立计算 / 星级人数 / 2 星|1|1|是|
|逐电影对账 / 电影 3 / 独立计算 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 3 / 独立计算 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 3 / 独立计算 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 3 / 独立计算 / 精确均分|2.6666666666666667|2.6666666666666667|是|
|逐电影对账 / 电影 3 / 独立计算 / 一位小数展示|2.7|2.7|是|
|逐电影对账 / 电影 3 / 详情接口 / 人数|3|3|是|
|逐电影对账 / 电影 3 / 详情接口 / 总星数|8|8|是|
|逐电影对账 / 电影 3 / 详情接口 / 星级人数 / 1 星|1|1|是|
|逐电影对账 / 电影 3 / 详情接口 / 星级人数 / 2 星|1|1|是|
|逐电影对账 / 电影 3 / 详情接口 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 3 / 详情接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 3 / 详情接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 3 / 详情接口 / 精确均分|2.6666666666666667|2.6666666666666667|是|
|逐电影对账 / 电影 3 / 详情接口 / 一位小数展示|2.7|2.7|是|
|逐电影对账 / 电影 3 / 统计视图 / 人数|3|3|是|
|逐电影对账 / 电影 3 / 统计视图 / 总星数|8|8|是|
|逐电影对账 / 电影 3 / 统计视图 / 星级人数 / 1 星|1|1|是|
|逐电影对账 / 电影 3 / 统计视图 / 星级人数 / 2 星|1|1|是|
|逐电影对账 / 电影 3 / 统计视图 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 3 / 统计视图 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 3 / 统计视图 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 3 / 统计视图 / 精确均分|2.6666666666666667|2.6666666666666667|是|
|逐电影对账 / 电影 3 / 统计视图 / 一位小数展示|2.7|2.7|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 人数|3|3|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 总星数|8|8|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 星级人数 / 1 星|1|1|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 星级人数 / 2 星|1|1|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 精确均分|2.6666666666666667|2.6666666666666667|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 一位小数展示|2.7|2.7|是|
|榜单名次顺序 / 第 1 项 / 电影编号|1|1|是|
|榜单名次顺序 / 第 1 项 / 名次|1|1|是|
|榜单名次顺序 / 第 2 项 / 电影编号|2|2|是|
|榜单名次顺序 / 第 2 项 / 名次|1|1|是|
|榜单名次顺序 / 第 3 项 / 电影编号|3|3|是|
|榜单名次顺序 / 第 3 项 / 名次|3|3|是|
|榜单电影总数|3|3|是|
|X 标签数|2|2|是|
|X 本站短评数|3|3|是|
|X 来源参考分|7.5|7.5|是|
|两人个人评分 / 用户 1 / 电影 1 的星级|4|4|是|
|两人个人评分 / 用户 2 / 电影 1 的星级|4|4|是|
|写接口返回统计 / 人数|2|2|是|
|写接口返回统计 / 总星数|8|8|是|
|写接口返回统计 / 星级人数 / 1 星|0|0|是|
|写接口返回统计 / 星级人数 / 2 星|0|0|是|
|写接口返回统计 / 星级人数 / 3 星|0|0|是|
|写接口返回统计 / 星级人数 / 4 星|2|2|是|
|写接口返回统计 / 星级人数 / 5 星|0|0|是|
|写接口返回统计 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|写接口返回统计 / 一位小数展示|4.0|4.0|是|

请求预期　HTTP 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200

请求实际　HTTP 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200

证据见 [底层断言](assertions.md#t6-10) 与 JSONL 第 72 行。

### T6-11 增一评不改票数

人数按有效评分行计数，总星数逐票相加，均分为总星数除以人数，零票为空。1 至 5 星人数分别累计，相同星级分别计票。榜单按精确均分降序、人数降序，同键并列，后续名次跳号。表中独立计算、详情接口、统计视图和排行榜接口均逐字段展示。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|逐电影对账 / 电影 1 / 原始投票 / 用户 1|4|4|是|
|逐电影对账 / 电影 1 / 原始投票 / 用户 2|4|4|是|
|逐电影对账 / 电影 1 / 独立计算 / 人数|2|2|是|
|逐电影对账 / 电影 1 / 独立计算 / 总星数|8|8|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 4 星|2|2|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 5 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 1 / 独立计算 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 1 / 详情接口 / 人数|2|2|是|
|逐电影对账 / 电影 1 / 详情接口 / 总星数|8|8|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 4 星|2|2|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 5 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 1 / 详情接口 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 1 / 统计视图 / 人数|2|2|是|
|逐电影对账 / 电影 1 / 统计视图 / 总星数|8|8|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 4 星|2|2|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 5 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 1 / 统计视图 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 人数|2|2|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 总星数|8|8|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 4 星|2|2|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 5 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 原始投票 / 用户 1|5|5|是|
|逐电影对账 / 电影 2 / 原始投票 / 用户 2|3|3|是|
|逐电影对账 / 电影 2 / 独立计算 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 独立计算 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 独立计算 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 独立计算 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 详情接口 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 详情接口 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 详情接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 详情接口 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 统计视图 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 统计视图 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 统计视图 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 统计视图 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 3 / 原始投票 / 用户 1|2|2|是|
|逐电影对账 / 电影 3 / 原始投票 / 用户 2|5|5|是|
|逐电影对账 / 电影 3 / 原始投票 / 用户 3|1|1|是|
|逐电影对账 / 电影 3 / 独立计算 / 人数|3|3|是|
|逐电影对账 / 电影 3 / 独立计算 / 总星数|8|8|是|
|逐电影对账 / 电影 3 / 独立计算 / 星级人数 / 1 星|1|1|是|
|逐电影对账 / 电影 3 / 独立计算 / 星级人数 / 2 星|1|1|是|
|逐电影对账 / 电影 3 / 独立计算 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 3 / 独立计算 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 3 / 独立计算 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 3 / 独立计算 / 精确均分|2.6666666666666667|2.6666666666666667|是|
|逐电影对账 / 电影 3 / 独立计算 / 一位小数展示|2.7|2.7|是|
|逐电影对账 / 电影 3 / 详情接口 / 人数|3|3|是|
|逐电影对账 / 电影 3 / 详情接口 / 总星数|8|8|是|
|逐电影对账 / 电影 3 / 详情接口 / 星级人数 / 1 星|1|1|是|
|逐电影对账 / 电影 3 / 详情接口 / 星级人数 / 2 星|1|1|是|
|逐电影对账 / 电影 3 / 详情接口 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 3 / 详情接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 3 / 详情接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 3 / 详情接口 / 精确均分|2.6666666666666667|2.6666666666666667|是|
|逐电影对账 / 电影 3 / 详情接口 / 一位小数展示|2.7|2.7|是|
|逐电影对账 / 电影 3 / 统计视图 / 人数|3|3|是|
|逐电影对账 / 电影 3 / 统计视图 / 总星数|8|8|是|
|逐电影对账 / 电影 3 / 统计视图 / 星级人数 / 1 星|1|1|是|
|逐电影对账 / 电影 3 / 统计视图 / 星级人数 / 2 星|1|1|是|
|逐电影对账 / 电影 3 / 统计视图 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 3 / 统计视图 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 3 / 统计视图 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 3 / 统计视图 / 精确均分|2.6666666666666667|2.6666666666666667|是|
|逐电影对账 / 电影 3 / 统计视图 / 一位小数展示|2.7|2.7|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 人数|3|3|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 总星数|8|8|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 星级人数 / 1 星|1|1|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 星级人数 / 2 星|1|1|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 精确均分|2.6666666666666667|2.6666666666666667|是|
|逐电影对账 / 电影 3 / 排行榜接口 / 一位小数展示|2.7|2.7|是|
|榜单名次顺序 / 第 1 项 / 电影编号|1|1|是|
|榜单名次顺序 / 第 1 项 / 名次|1|1|是|
|榜单名次顺序 / 第 2 项 / 电影编号|2|2|是|
|榜单名次顺序 / 第 2 项 / 名次|1|1|是|
|榜单名次顺序 / 第 3 项 / 电影编号|3|3|是|
|榜单名次顺序 / 第 3 项 / 名次|3|3|是|
|榜单电影总数|3|3|是|
|X 标签数|2|2|是|
|X 本站短评数|4|4|是|
|X 来源参考分|7.5|7.5|是|
|两人个人评分 / 用户 1 / 电影 1 的星级|4|4|是|
|两人个人评分 / 用户 2 / 电影 1 的星级|4|4|是|
|写接口返回统计|空值|空值|是|

请求预期　HTTP 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200

请求实际　HTTP 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200

证据见 [底层断言](assertions.md#t6-11) 与 JSONL 第 73 行。

场景判定　**PASS**。人工用例关联　自动 SQL。

<a id="b25"></a>

## B25 循环小数展示

测试目的　11 除以 3 保持计算精度并展示为 3.7

前置条件　恢复 P06 夹具，三票 5、5、1，独立初态

1. T6-12　jia POST /api/sessions
2. T6-12　yi POST /api/sessions
3. T6-12　bing POST /api/sessions
4. T6-12　jia POST /api/works/1/ratings
5. T6-12　yi POST /api/works/1/ratings
6. T6-12　bing POST /api/works/1/ratings
7. T6-12　guest GET /api/rankings
8. T6-12　查询核验
9. T6-12　guest GET /api/works/1
10. T6-12　guest GET /api/works/1/stats
11. T6-12　查询核验
12. T6-12　guest GET /api/works/2
13. T6-12　guest GET /api/works/2/stats
14. T6-12　jia GET /api/me/records
15. T6-12　yi GET /api/me/records

测试输入

```text
jia POST /api/sessions {"username":"jia"}
yi POST /api/sessions {"username":"yi"}
bing POST /api/sessions {"username":"bing"}
jia POST /api/works/1/ratings {"stars":5}
yi POST /api/works/1/ratings {"stars":5}
bing POST /api/works/1/ratings {"stars":1}
guest GET /api/rankings
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [1]
guest GET /api/works/1
guest GET /api/works/1/stats
SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id [2]
guest GET /api/works/2
guest GET /api/works/2/stats
jia GET /api/me/records
yi GET /api/me/records
```

### T6-12 三票总分 11，均分 11/3

人数按有效评分行计数，总星数逐票相加，均分为总星数除以人数，零票为空。1 至 5 星人数分别累计，相同星级分别计票。榜单按精确均分降序、人数降序，同键并列，后续名次跳号。表中独立计算、详情接口、统计视图和排行榜接口均逐字段展示。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|逐电影对账 / 电影 1 / 原始投票 / 用户 1|5|5|是|
|逐电影对账 / 电影 1 / 原始投票 / 用户 2|5|5|是|
|逐电影对账 / 电影 1 / 原始投票 / 用户 3|1|1|是|
|逐电影对账 / 电影 1 / 独立计算 / 人数|3|3|是|
|逐电影对账 / 电影 1 / 独立计算 / 总星数|11|11|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 1 星|1|1|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 独立计算 / 星级人数 / 5 星|2|2|是|
|逐电影对账 / 电影 1 / 独立计算 / 精确均分|3.6666666666666667|3.6666666666666667|是|
|逐电影对账 / 电影 1 / 独立计算 / 一位小数展示|3.7|3.7|是|
|逐电影对账 / 电影 1 / 详情接口 / 人数|3|3|是|
|逐电影对账 / 电影 1 / 详情接口 / 总星数|11|11|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 1 星|1|1|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 详情接口 / 星级人数 / 5 星|2|2|是|
|逐电影对账 / 电影 1 / 详情接口 / 精确均分|3.6666666666666667|3.6666666666666667|是|
|逐电影对账 / 电影 1 / 详情接口 / 一位小数展示|3.7|3.7|是|
|逐电影对账 / 电影 1 / 统计视图 / 人数|3|3|是|
|逐电影对账 / 电影 1 / 统计视图 / 总星数|11|11|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 1 星|1|1|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 统计视图 / 星级人数 / 5 星|2|2|是|
|逐电影对账 / 电影 1 / 统计视图 / 精确均分|3.6666666666666667|3.6666666666666667|是|
|逐电影对账 / 电影 1 / 统计视图 / 一位小数展示|3.7|3.7|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 人数|3|3|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 总星数|11|11|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 1 星|1|1|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 3 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 星级人数 / 5 星|2|2|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 精确均分|3.6666666666666667|3.6666666666666667|是|
|逐电影对账 / 电影 1 / 排行榜接口 / 一位小数展示|3.7|3.7|是|
|逐电影对账 / 电影 2 / 原始投票 / 用户 1|5|5|是|
|逐电影对账 / 电影 2 / 原始投票 / 用户 2|3|3|是|
|逐电影对账 / 电影 2 / 独立计算 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 独立计算 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 独立计算 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 独立计算 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 独立计算 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 详情接口 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 详情接口 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 详情接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 详情接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 详情接口 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 统计视图 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 统计视图 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 统计视图 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 统计视图 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 统计视图 / 一位小数展示|4.0|4.0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 人数|2|2|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 总星数|8|8|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 1 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 2 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 3 星|1|1|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 4 星|0|0|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 星级人数 / 5 星|1|1|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 精确均分|4.0000000000000000|4.0000000000000000|是|
|逐电影对账 / 电影 2 / 排行榜接口 / 一位小数展示|4.0|4.0|是|
|榜单名次顺序 / 第 1 项 / 电影编号|2|2|是|
|榜单名次顺序 / 第 1 项 / 名次|1|1|是|
|榜单名次顺序 / 第 2 项 / 电影编号|1|1|是|
|榜单名次顺序 / 第 2 项 / 名次|2|2|是|
|榜单电影总数|2|2|是|
|X 标签数|2|2|是|
|X 本站短评数|3|3|是|
|X 来源参考分|7.5|7.5|是|
|两人个人评分 / 用户 1 / 电影 1 的星级|5|5|是|
|两人个人评分 / 用户 2 / 电影 1 的星级|5|5|是|
|写接口返回统计 / 人数|3|3|是|
|写接口返回统计 / 总星数|11|11|是|
|写接口返回统计 / 星级人数 / 1 星|1|1|是|
|写接口返回统计 / 星级人数 / 2 星|0|0|是|
|写接口返回统计 / 星级人数 / 3 星|0|0|是|
|写接口返回统计 / 星级人数 / 4 星|0|0|是|
|写接口返回统计 / 星级人数 / 5 星|2|2|是|
|写接口返回统计 / 精确均分|3.6666666666666667|3.6666666666666667|是|
|写接口返回统计 / 一位小数展示|3.7|3.7|是|

请求预期　HTTP 201 → 201 → 201 → 201 → 201 → 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200

请求实际　HTTP 201 → 201 → 201 → 201 → 201 → 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200

证据见 [底层断言](assertions.md#t6-12) 与 JSONL 第 74 行。

场景判定　**PASS**。人工用例关联　自动统计。

<a id="b26"></a>

## B26 片单创建与公开阅读

测试目的　他人可以查看作者新建的空片单

前置条件　恢复 P06 夹具，甲已有片单 1，乙无片单

1. T7a-01　jia POST /api/sessions
2. T7a-01　yi POST /api/sessions
3. T7a-01　jia POST /api/playlists
4. T7a-01　yi GET /api/playlists/2

测试输入

```text
jia POST /api/sessions {"username":"jia"}
yi POST /api/sessions {"username":"yi"}
jia POST /api/playlists {"name":"双片","description":"甲收藏"}
yi GET /api/playlists/2
```

### T7a-01 甲创建，乙查看空单

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|作者编号|1|1|是|
|名称|双片|双片|是|
|描述|甲收藏|甲收藏|是|
|创建时间存在|是|是|是|
|空单内容|空集合|空集合|是|

请求预期　HTTP 201 → 201 → 201 → 200

请求实际　HTTP 201 → 201 → 201 → 200

证据见 [底层断言](assertions.md#t7a-01) 与 JSONL 第 75 行。

场景判定　**PASS**。人工用例关联　M09。

<a id="b27"></a>

## B27 片单项唯一与权限

测试目的　重复添加不覆盖推荐语，非作者不能修改或删除

前置条件　恢复 P06 夹具，甲已有片单 1，乙无片单，先完成 T7a-01

1. T7a-02　yi POST /api/playlists/2/items
2. T7a-02　jia POST /api/playlists/2/items
3. T7a-02　jia POST /api/playlists/2/items
4. T7a-02　jia POST /api/playlists/2/items
5. T7a-02　yi DELETE /api/playlists/2/items/1
6. T7a-02　yi DELETE /api/playlists/2
7. T7a-02　jia GET /api/users/1/playlists
8. T7a-02　jia GET /api/playlists/2
9. T7a-03　yi GET /api/users/1/playlists
10. T7a-03　yi GET /api/playlists/2

测试输入

```text
yi POST /api/playlists/2/items {"work_id":1,"recommendation":"越权"}
jia POST /api/playlists/2/items {"work_id":1,"recommendation":"推荐1"}
jia POST /api/playlists/2/items {"work_id":2,"recommendation":"推荐2"}
jia POST /api/playlists/2/items {"work_id":1,"recommendation":"替换"}
yi DELETE /api/playlists/2/items/1
yi DELETE /api/playlists/2
jia GET /api/users/1/playlists
jia GET /api/playlists/2
yi GET /api/users/1/playlists
yi GET /api/playlists/2
```

### T7a-02 jia 看甲列表、明细，越权和重复未覆盖

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|甲的片单编号|1、2|1、2|是|
|本片单推荐语 / 电影 1|推荐1|推荐1|是|
|本片单推荐语 / 电影 2|推荐2|推荐2|是|

请求预期　HTTP 403 FORBIDDEN → 201 → 201 → 409 ITEM_EXISTS → 403 FORBIDDEN → 403 FORBIDDEN → 200 → 200

请求实际　HTTP 403 FORBIDDEN → 201 → 201 → 409 ITEM_EXISTS → 403 FORBIDDEN → 403 FORBIDDEN → 200 → 200

证据见 [底层断言](assertions.md#t7a-02) 与 JSONL 第 76 行。

### T7a-03 yi 看甲列表、明细，越权和重复未覆盖

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|甲的片单编号|1、2|1、2|是|
|本片单推荐语 / 电影 1|推荐1|推荐1|是|
|本片单推荐语 / 电影 2|推荐2|推荐2|是|

请求预期　HTTP 200 → 200

请求实际　HTTP 200 → 200

证据见 [底层断言](assertions.md#t7a-03) 与 JSONL 第 77 行。

场景判定　**PASS**。人工用例关联　M09 M11。

<a id="b28"></a>

## B28 移除与删除片单

测试目的　移除单项保留其余项，删单清项且不影响电影和其他片单

前置条件　恢复 P06 夹具，甲已有片单 1，乙无片单，先完成 T7a-03

1. T7a-04　jia DELETE /api/playlists/2/items/1
2. T7a-04　jia GET /api/playlists/2
3. T7a-05　jia DELETE /api/playlists/2
4. T7a-05　yi GET /api/playlists/2
5. T7a-05　查询核验

测试输入

```text
jia DELETE /api/playlists/2/items/1
jia GET /api/playlists/2
jia DELETE /api/playlists/2
yi GET /api/playlists/2
SELECT playlist_id,work_id,recommendation,(SELECT count(*) FROM works) FROM list_items
```

### T7a-04 甲移 X 留 Y

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|片单剩余电影编号|2|2|是|

请求预期　HTTP 204 → 200

请求实际　HTTP 204 → 200

证据见 [底层断言](assertions.md#t7a-04) 与 JSONL 第 78 行。

### T7a-05 删单清明细，原单推荐语及两片仍在

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|保留项 1 / 片单编号|1|1|是|
|保留项 1 / 电影编号|2|2|是|
|保留项 1 / 推荐语|甲推荐 Y|甲推荐 Y|是|
|保留项 1 / 全库电影数|2|2|是|

请求预期　HTTP 204 → 404 NOT_FOUND

请求实际　HTTP 204 → 404 NOT_FOUND

证据见 [底层断言](assertions.md#t7a-05) 与 JSONL 第 79 行。

场景判定　**PASS**。人工用例关联　M09。

<a id="b29"></a>

## B29 点赞与重复点赞

测试目的　公开赞数从零到一，重复请求不会增加

前置条件　恢复 P06 夹具，甲乙丙，短评 1 属乙，初始 0 赞

1. T7b-01　jia POST /api/sessions
2. T7b-01　yi POST /api/sessions
3. T7b-01　bing POST /api/sessions
4. T7b-01　yi POST /api/reviews/1/likes
5. T7b-01　guest GET /api/reviews/1/likes
6. T7b-01　guest GET /api/works/1
7. T7b-02　jia POST /api/reviews/1/likes
8. T7b-02　guest GET /api/reviews/1/likes
9. T7b-02　guest GET /api/works/1
10. T7b-03　jia POST /api/reviews/1/likes
11. T7b-03　guest GET /api/reviews/1/likes
12. T7b-03　guest GET /api/works/1

测试输入

```text
jia POST /api/sessions {"username":"jia"}
yi POST /api/sessions {"username":"yi"}
bing POST /api/sessions {"username":"bing"}
yi POST /api/reviews/1/likes
guest GET /api/reviews/1/likes
guest GET /api/works/1
jia POST /api/reviews/1/likes
guest GET /api/reviews/1/likes
guest GET /api/works/1
jia POST /api/reviews/1/likes
guest GET /api/reviews/1/likes
guest GET /api/works/1
```

### T7b-01 guest GET 公开赞数与逐评详情

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|目标短评公开赞数|0|0|是|
|详情逐评赞数 / 短评 1|0|0|是|
|详情逐评赞数 / 短评 2|0|0|是|
|详情逐评赞数 / 短评 3|0|0|是|

请求预期　HTTP 201 → 201 → 201 → 403 FORBIDDEN → 200 → 200

请求实际　HTTP 201 → 201 → 201 → 403 FORBIDDEN → 200 → 200

证据见 [底层断言](assertions.md#t7b-01) 与 JSONL 第 80 行。

### T7b-02 jia POST 公开赞数与逐评详情

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|目标短评公开赞数|1|1|是|
|详情逐评赞数 / 短评 1|1|1|是|
|详情逐评赞数 / 短评 2|0|0|是|
|详情逐评赞数 / 短评 3|0|0|是|

请求预期　HTTP 201 → 200 → 200

请求实际　HTTP 201 → 200 → 200

证据见 [底层断言](assertions.md#t7b-02) 与 JSONL 第 81 行。

### T7b-03 jia 重复 公开赞数与逐评详情

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|目标短评公开赞数|1|1|是|
|详情逐评赞数 / 短评 1|1|1|是|
|详情逐评赞数 / 短评 2|0|0|是|
|详情逐评赞数 / 短评 3|0|0|是|

请求预期　HTTP 409 LIKE_EXISTS → 200 → 200

请求实际　HTTP 409 LIKE_EXISTS → 200 → 200

证据见 [底层断言](assertions.md#t7b-03) 与 JSONL 第 82 行。

场景判定　**PASS**。人工用例关联　M08。

<a id="b30"></a>

## B30 取消与多人点赞

测试目的　分别计数多个点赞者，重复取消保持结果

前置条件　恢复 P06 夹具，甲乙丙，短评 1 属乙，初始 0 赞，先完成 T7b-03

1. T7b-04　jia DELETE /api/reviews/1/likes/me
2. T7b-04　guest GET /api/reviews/1/likes
3. T7b-04　guest GET /api/works/1
4. T7b-05　jia POST /api/reviews/1/likes
5. T7b-05　guest GET /api/reviews/1/likes
6. T7b-05　guest GET /api/works/1
7. T7b-06　bing POST /api/reviews/1/likes
8. T7b-06　guest GET /api/reviews/1/likes
9. T7b-06　guest GET /api/works/1
10. T7b-07　jia DELETE /api/reviews/1/likes/me
11. T7b-07　guest GET /api/reviews/1/likes
12. T7b-07　guest GET /api/works/1
13. T7b-08　jia DELETE /api/reviews/1/likes/me
14. T7b-08　guest GET /api/reviews/1/likes
15. T7b-08　guest GET /api/works/1

测试输入

```text
jia DELETE /api/reviews/1/likes/me
guest GET /api/reviews/1/likes
guest GET /api/works/1
jia POST /api/reviews/1/likes
guest GET /api/reviews/1/likes
guest GET /api/works/1
bing POST /api/reviews/1/likes
guest GET /api/reviews/1/likes
guest GET /api/works/1
jia DELETE /api/reviews/1/likes/me
guest GET /api/reviews/1/likes
guest GET /api/works/1
jia DELETE /api/reviews/1/likes/me
guest GET /api/reviews/1/likes
guest GET /api/works/1
```

### T7b-04 jia DELETE 公开赞数与逐评详情

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|目标短评公开赞数|0|0|是|
|详情逐评赞数 / 短评 1|0|0|是|
|详情逐评赞数 / 短评 2|0|0|是|
|详情逐评赞数 / 短评 3|0|0|是|

请求预期　HTTP 200 → 200 → 200

请求实际　HTTP 200 → 200 → 200

证据见 [底层断言](assertions.md#t7b-04) 与 JSONL 第 83 行。

### T7b-05 jia POST 公开赞数与逐评详情

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|目标短评公开赞数|1|1|是|
|详情逐评赞数 / 短评 1|1|1|是|
|详情逐评赞数 / 短评 2|0|0|是|
|详情逐评赞数 / 短评 3|0|0|是|

请求预期　HTTP 201 → 200 → 200

请求实际　HTTP 201 → 200 → 200

证据见 [底层断言](assertions.md#t7b-05) 与 JSONL 第 84 行。

### T7b-06 bing POST 公开赞数与逐评详情

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|目标短评公开赞数|2|2|是|
|详情逐评赞数 / 短评 1|2|2|是|
|详情逐评赞数 / 短评 2|0|0|是|
|详情逐评赞数 / 短评 3|0|0|是|

请求预期　HTTP 201 → 200 → 200

请求实际　HTTP 201 → 200 → 200

证据见 [底层断言](assertions.md#t7b-06) 与 JSONL 第 85 行。

### T7b-07 jia DELETE 公开赞数与逐评详情

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|目标短评公开赞数|1|1|是|
|详情逐评赞数 / 短评 1|1|1|是|
|详情逐评赞数 / 短评 2|0|0|是|
|详情逐评赞数 / 短评 3|0|0|是|

请求预期　HTTP 200 → 200 → 200

请求实际　HTTP 200 → 200 → 200

证据见 [底层断言](assertions.md#t7b-07) 与 JSONL 第 86 行。

### T7b-08 jia DELETE 公开赞数与逐评详情

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|目标短评公开赞数|1|1|是|
|详情逐评赞数 / 短评 1|1|1|是|
|详情逐评赞数 / 短评 2|0|0|是|
|详情逐评赞数 / 短评 3|0|0|是|

请求预期　HTTP 200 → 200 → 200

请求实际　HTTP 200 → 200 → 200

证据见 [底层断言](assertions.md#t7b-08) 与 JSONL 第 87 行。

场景判定　**PASS**。人工用例关联　M08。

<a id="b31"></a>

## B31 删评清除点赞关系

测试目的　短评删除后关联点赞清空，原入口返回不存在

前置条件　恢复 P06 夹具，甲乙丙，短评 1 属乙，初始 0 赞，先完成 T7b-08

1. T7b-09　yi DELETE /api/reviews/1
2. T7b-09　jia GET /api/reviews/1/likes
3. T7b-09　查询核验

测试输入

```text
yi DELETE /api/reviews/1
jia GET /api/reviews/1/likes
SELECT * FROM review_likes
```

### T7b-09 乙删评后赞清空

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|全库剩余点赞关系|空集合|空集合|是|

请求预期　HTTP 204 → 404 NOT_FOUND

请求实际　HTTP 204 → 404 NOT_FOUND

证据见 [底层断言](assertions.md#t7b-09) 与 JSONL 第 88 行。

场景判定　**PASS**。人工用例关联　M12。

<a id="b32"></a>

## B32 关注关系与历史动态

测试目的　自关注和重复关注被拒绝，关注后可读历史内容

前置条件　恢复 P06 夹具，甲乙无关系，乙已有关注前内容

1. T7c-01　jia POST /api/sessions
2. T7c-01　yi POST /api/sessions
3. T7c-01　jia GET /api/me/feed
4. T7c-02　jia POST /api/me/following/1
5. T7c-02　jia POST /api/me/following/2
6. T7c-02　jia POST /api/me/following/2
7. T7c-02　jia GET /api/me/following
8. T7c-02　jia GET /api/me/followers
9. T7c-02　yi GET /api/me/following
10. T7c-02　yi GET /api/me/followers
11. T7c-02　jia GET /api/me/feed

测试输入

```text
jia POST /api/sessions {"username":"jia"}
yi POST /api/sessions {"username":"yi"}
jia GET /api/me/feed
jia POST /api/me/following/1
jia POST /api/me/following/2
jia POST /api/me/following/2
jia GET /api/me/following
jia GET /api/me/followers
yi GET /api/me/following
yi GET /api/me/followers
jia GET /api/me/feed
```

### T7c-01 甲未关注

关注是单向关系。动态显示当前有效内容及原发布顺序，取消关注隐藏该作者内容，重新关注恢复可见的历史及空档内容。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|动态顺序|空集合|空集合|是|

请求预期　HTTP 201 → 201 → 200

请求实际　HTTP 201 → 201 → 200

证据见 [底层断言](assertions.md#t7c-01) 与 JSONL 第 89 行。

### T7c-02 拒自关、拒重复，关注前评分及短评可见

关注是单向关系。动态显示当前有效内容及原发布顺序，取消关注隐藏该作者内容，重新关注恢复可见的历史及空档内容。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|甲关注的人|2|2|是|
|甲的粉丝|空集合|空集合|是|
|乙关注的人|空集合|空集合|是|
|乙的粉丝|1|1|是|
|动态顺序 / 第 1 条 / 作者编号|2|2|是|
|动态顺序 / 第 1 条 / 类型|评分|评分|是|
|动态顺序 / 第 1 条 / 当前内容|3|3|是|
|动态顺序 / 第 2 条 / 作者编号|2|2|是|
|动态顺序 / 第 2 条 / 类型|短评|短评|是|
|动态顺序 / 第 2 条 / 当前内容|乙评 X 一|乙评 X 一|是|
|动态顺序 / 第 3 条 / 作者编号|2|2|是|
|动态顺序 / 第 3 条 / 类型|短评|短评|是|
|动态顺序 / 第 3 条 / 当前内容|乙评 X 二|乙评 X 二|是|

请求预期　HTTP 422 SELF_FOLLOW → 201 → 409 FOLLOW_EXISTS → 200 → 200 → 200 → 200 → 200

请求实际　HTTP 422 SELF_FOLLOW → 201 → 409 FOLLOW_EXISTS → 200 → 200 → 200 → 200 → 200

证据见 [底层断言](assertions.md#t7c-02) 与 JSONL 第 90 行。

场景判定　**PASS**。人工用例关联　M10。

<a id="b33"></a>

## B33 互关及动态编辑

测试目的　双方关系独立，内容编辑在原发布次序显示当前值

前置条件　恢复 P06 夹具，甲乙无关系，乙已有关注前内容，先完成 T7c-02

1. T7c-03　yi POST /api/me/following/1
2. T7c-03　yi POST /api/works/1/ratings
3. T7c-03　yi POST /api/works/1/reviews
4. T7c-03　jia GET /api/me/following
5. T7c-03　jia GET /api/me/followers
6. T7c-03　yi GET /api/me/following
7. T7c-03　yi GET /api/me/followers
8. T7c-03　jia GET /api/me/feed
9. T7c-04　yi PATCH /api/works/1/ratings/6
10. T7c-04　yi PATCH /api/reviews/4
11. T7c-04　jia GET /api/me/feed

测试输入

```text
yi POST /api/me/following/1
yi POST /api/works/1/ratings {"stars":2}
yi POST /api/works/1/reviews {"body":"首版"}
jia GET /api/me/following
jia GET /api/me/followers
yi GET /api/me/following
yi GET /api/me/followers
jia GET /api/me/feed
yi PATCH /api/works/1/ratings/6 {"stars":5}
yi PATCH /api/reviews/4 {"body":"段内改"}
jia GET /api/me/feed
```

### T7c-03 互关，乙先评分后短评

关注是单向关系。动态显示当前有效内容及原发布顺序，取消关注隐藏该作者内容，重新关注恢复可见的历史及空档内容。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|甲关注的人|2|2|是|
|甲的粉丝|2|2|是|
|乙关注的人|1|1|是|
|乙的粉丝|1|1|是|
|动态顺序 / 第 1 条 / 作者编号|2|2|是|
|动态顺序 / 第 1 条 / 类型|评分|评分|是|
|动态顺序 / 第 1 条 / 当前内容|3|3|是|
|动态顺序 / 第 2 条 / 作者编号|2|2|是|
|动态顺序 / 第 2 条 / 类型|短评|短评|是|
|动态顺序 / 第 2 条 / 当前内容|乙评 X 一|乙评 X 一|是|
|动态顺序 / 第 3 条 / 作者编号|2|2|是|
|动态顺序 / 第 3 条 / 类型|短评|短评|是|
|动态顺序 / 第 3 条 / 当前内容|乙评 X 二|乙评 X 二|是|
|动态顺序 / 第 4 条 / 作者编号|2|2|是|
|动态顺序 / 第 4 条 / 类型|评分|评分|是|
|动态顺序 / 第 4 条 / 当前内容|2|2|是|
|动态顺序 / 第 5 条 / 作者编号|2|2|是|
|动态顺序 / 第 5 条 / 类型|短评|短评|是|
|动态顺序 / 第 5 条 / 当前内容|首版|首版|是|

请求预期　HTTP 201 → 201 → 201 → 200 → 200 → 200 → 200 → 200

请求实际　HTTP 201 → 201 → 201 → 200 → 200 → 200 → 200 → 200

证据见 [底层断言](assertions.md#t7c-03) 与 JSONL 第 91 行。

### T7c-04 段内编辑，原序展示

关注是单向关系。动态显示当前有效内容及原发布顺序，取消关注隐藏该作者内容，重新关注恢复可见的历史及空档内容。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|动态顺序 / 第 1 条 / 作者编号|2|2|是|
|动态顺序 / 第 1 条 / 类型|评分|评分|是|
|动态顺序 / 第 1 条 / 当前内容|3|3|是|
|动态顺序 / 第 2 条 / 作者编号|2|2|是|
|动态顺序 / 第 2 条 / 类型|短评|短评|是|
|动态顺序 / 第 2 条 / 当前内容|乙评 X 一|乙评 X 一|是|
|动态顺序 / 第 3 条 / 作者编号|2|2|是|
|动态顺序 / 第 3 条 / 类型|短评|短评|是|
|动态顺序 / 第 3 条 / 当前内容|乙评 X 二|乙评 X 二|是|
|动态顺序 / 第 4 条 / 作者编号|2|2|是|
|动态顺序 / 第 4 条 / 类型|评分|评分|是|
|动态顺序 / 第 4 条 / 当前内容|5|5|是|
|动态顺序 / 第 5 条 / 作者编号|2|2|是|
|动态顺序 / 第 5 条 / 类型|短评|短评|是|
|动态顺序 / 第 5 条 / 当前内容|段内改|段内改|是|

请求预期　HTTP 200 → 200 → 200

请求实际　HTTP 200 → 200 → 200

证据见 [底层断言](assertions.md#t7c-04) 与 JSONL 第 92 行。

场景判定　**PASS**。人工用例关联　M10。

<a id="b34"></a>

## B34 取消与重新关注

测试目的　取消隐藏该作者动态，重新关注显示当前值和空档发表内容

前置条件　恢复 P06 夹具，甲乙无关系，乙已有关注前内容，先完成 T7c-04

1. T7c-05　jia DELETE /api/me/following/2
2. T7c-05　jia DELETE /api/me/following/2
3. T7c-05　yi PATCH /api/works/1/ratings/6
4. T7c-05　yi PATCH /api/reviews/4
5. T7c-05　yi POST /api/works/1/reviews
6. T7c-05　jia GET /api/me/following
7. T7c-05　jia GET /api/me/followers
8. T7c-05　yi GET /api/me/following
9. T7c-05　yi GET /api/me/followers
10. T7c-05　jia GET /api/me/feed
11. T7c-06　jia POST /api/me/following/2
12. T7c-06　yi POST /api/works/1/reviews
13. T7c-06　jia GET /api/me/feed

测试输入

```text
jia DELETE /api/me/following/2
jia DELETE /api/me/following/2
yi PATCH /api/works/1/ratings/6 {"stars":1}
yi PATCH /api/reviews/4 {"body":"段外改"}
yi POST /api/works/1/reviews {"body":"空档发表"}
jia GET /api/me/following
jia GET /api/me/followers
yi GET /api/me/following
yi GET /api/me/followers
jia GET /api/me/feed
jia POST /api/me/following/2
yi POST /api/works/1/reviews {"body":"重关发表"}
jia GET /api/me/feed
```

### T7c-05 两次取关，反向独立，全部隐藏

关注是单向关系。动态显示当前有效内容及原发布顺序，取消关注隐藏该作者内容，重新关注恢复可见的历史及空档内容。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|甲关注的人|空集合|空集合|是|
|甲的粉丝|2|2|是|
|乙关注的人|1|1|是|
|乙的粉丝|空集合|空集合|是|
|动态顺序|空集合|空集合|是|

请求预期　HTTP 200 → 200 → 200 → 200 → 201 → 200 → 200 → 200 → 200 → 200

请求实际　HTTP 200 → 200 → 200 → 200 → 201 → 200 → 200 → 200 → 200 → 200

证据见 [底层断言](assertions.md#t7c-05) 与 JSONL 第 93 行。

### T7c-06 重关看最新版及空档

关注是单向关系。动态显示当前有效内容及原发布顺序，取消关注隐藏该作者内容，重新关注恢复可见的历史及空档内容。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|动态顺序 / 第 1 条 / 作者编号|2|2|是|
|动态顺序 / 第 1 条 / 类型|评分|评分|是|
|动态顺序 / 第 1 条 / 当前内容|3|3|是|
|动态顺序 / 第 2 条 / 作者编号|2|2|是|
|动态顺序 / 第 2 条 / 类型|短评|短评|是|
|动态顺序 / 第 2 条 / 当前内容|乙评 X 一|乙评 X 一|是|
|动态顺序 / 第 3 条 / 作者编号|2|2|是|
|动态顺序 / 第 3 条 / 类型|短评|短评|是|
|动态顺序 / 第 3 条 / 当前内容|乙评 X 二|乙评 X 二|是|
|动态顺序 / 第 4 条 / 作者编号|2|2|是|
|动态顺序 / 第 4 条 / 类型|评分|评分|是|
|动态顺序 / 第 4 条 / 当前内容|1|1|是|
|动态顺序 / 第 5 条 / 作者编号|2|2|是|
|动态顺序 / 第 5 条 / 类型|短评|短评|是|
|动态顺序 / 第 5 条 / 当前内容|段外改|段外改|是|
|动态顺序 / 第 6 条 / 作者编号|2|2|是|
|动态顺序 / 第 6 条 / 类型|短评|短评|是|
|动态顺序 / 第 6 条 / 当前内容|空档发表|空档发表|是|
|动态顺序 / 第 7 条 / 作者编号|2|2|是|
|动态顺序 / 第 7 条 / 类型|短评|短评|是|
|动态顺序 / 第 7 条 / 当前内容|重关发表|重关发表|是|

请求预期　HTTP 201 → 201 → 200

请求实际　HTTP 201 → 201 → 200

证据见 [底层断言](assertions.md#t7c-06) 与 JSONL 第 94 行。

场景判定　**PASS**。人工用例关联　M10。

<a id="b35"></a>

## B35 动态删除与重新发布

测试目的　删除移除旧动态，重新评分产生新的发布记录

前置条件　恢复 P06 夹具，甲乙无关系，乙已有关注前内容，先完成 T7c-06

1. T7c-07　yi DELETE /api/works/1/ratings/6
2. T7c-07　yi DELETE /api/reviews/4
3. T7c-07　yi POST /api/works/1/ratings
4. T7c-07　jia GET /api/me/feed

测试输入

```text
yi DELETE /api/works/1/ratings/6
yi DELETE /api/reviews/4
yi POST /api/works/1/ratings {"stars":4}
jia GET /api/me/feed
```

### T7c-07 删除移除旧内容，重评另计

关注是单向关系。动态显示当前有效内容及原发布顺序，取消关注隐藏该作者内容，重新关注恢复可见的历史及空档内容。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|动态顺序 / 第 1 条 / 作者编号|2|2|是|
|动态顺序 / 第 1 条 / 类型|评分|评分|是|
|动态顺序 / 第 1 条 / 当前内容|3|3|是|
|动态顺序 / 第 2 条 / 作者编号|2|2|是|
|动态顺序 / 第 2 条 / 类型|短评|短评|是|
|动态顺序 / 第 2 条 / 当前内容|乙评 X 一|乙评 X 一|是|
|动态顺序 / 第 3 条 / 作者编号|2|2|是|
|动态顺序 / 第 3 条 / 类型|短评|短评|是|
|动态顺序 / 第 3 条 / 当前内容|乙评 X 二|乙评 X 二|是|
|动态顺序 / 第 4 条 / 作者编号|2|2|是|
|动态顺序 / 第 4 条 / 类型|短评|短评|是|
|动态顺序 / 第 4 条 / 当前内容|空档发表|空档发表|是|
|动态顺序 / 第 5 条 / 作者编号|2|2|是|
|动态顺序 / 第 5 条 / 类型|短评|短评|是|
|动态顺序 / 第 5 条 / 当前内容|重关发表|重关发表|是|
|动态顺序 / 第 6 条 / 作者编号|2|2|是|
|动态顺序 / 第 6 条 / 类型|评分|评分|是|
|动态顺序 / 第 6 条 / 当前内容|4|4|是|

请求预期　HTTP 200 → 204 → 201 → 200

请求实际　HTTP 200 → 204 → 201 → 200

证据见 [底层断言](assertions.md#t7c-07) 与 JSONL 第 95 行。

场景判定　**PASS**。人工用例关联　M12。

<a id="b36"></a>

## B36 同人同片并发提交

测试目的　两个独立事务竞争唯一键，只允许一票提交

前置条件　恢复 P06 夹具，两个独立事务同写甲 X，初始无票

1. C-01　两个事务同时提交，再由第三连接核对
2. C-01　查询核验

测试输入

```text
甲对 X 同时提交 2 星和 5 星
SELECT stars,publication_seq FROM ratings WHERE user_id=1 AND work_id=1
```

### C-01 双连接并发、第三连接复查

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|独立事务连接数|2|2|是|
|成功提交次数|1|1|是|
|失败事务 / 事务 1 / SQLSTATE|23505|23505|是|
|失败事务 / 事务 1 / 约束|ratings_pkey|ratings_pkey|是|
|第三连接查到评分行数|1|1|是|
|存留星级匹配提交者|是|是|是|

请求预期　仅数据库核验，无 HTTP 请求

请求实际　仅数据库核验，无 HTTP 请求

证据见 [底层断言](assertions.md#c-01) 与 JSONL 第 96 行。

场景判定　**PASS**。人工用例关联　自动并发。
