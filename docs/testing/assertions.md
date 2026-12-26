# 底层断言逐字段实测

2026-12-23T22:32:18+08:00 · routes_final_20261223

全部 96 条断言均保留。[业务场景](test-cases.md)提供分组阅读入口。[JSONL](evidence/cases.jsonl)保存 SQL、参数、响应及起止时间。每个字段独立解释预期和实际，空集合也参与比较。

<a id="t1"></a>

## 01 导入与查询

<a id="t1-01m"></a>

### T1-01M　交付版核对 40 份来源元数据与固定清洗文件，未读取 HTML

前置条件　已有 p13a，独立空 schema，仅用 P02 离线文件

1. 交付版核对 40 份来源元数据与固定清洗文件，未读取 HTML

测试输入

```text
data/clean/movies.json 与 40 份 source.json
```

预期请求结果　仅数据库核验，无 HTTP 请求

实际请求结果　仅数据库核验，无 HTTP 请求

来源分与本站分开保存。七张来源表的首次行数预先固定为 40、40、75、50、18、104、200。重复导入保持相同行数，由另一个数据库连接验证已提交数据。T1-01M 只证明元数据匹配，未读取原始 HTML。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|来源元数据匹配份数|40|40|是|

**PASS** · 原始证据第 1 行 [JSONL](evidence/cases.jsonl#L1)

<a id="t1-02"></a>

### T1-02　隔离建表，比较前后表数

前置条件　已有 p13a，独立空 schema，仅用 P02 离线文件，接续 T1-01M

1. db/schema.sql public → p13a_be077baa14d54b2a9831cb58b3b39622

测试输入

```text
SELECT count(*) FROM pg_tables WHERE schemaname=%s
```

预期请求结果　仅数据库核验，无 HTTP 请求

实际请求结果　仅数据库核验，无 HTTP 请求

来源分与本站分开保存。七张来源表的首次行数预先固定为 40、40、75、50、18、104、200。重复导入保持相同行数，由另一个数据库连接验证已提交数据。T1-01M 只证明元数据匹配，未读取原始 HTML。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|建表前表数|0|0|是|
|建表后表数|16|16|是|

**PASS** · 原始证据第 2 行 [JSONL](evidence/cases.jsonl#L2)

<a id="t1-03"></a>

### T1-03　new，提交后另连逐片读回、核 7 表

前置条件　已有 p13a，独立空 schema，仅用 P02 离线文件，接续 T1-02

1. 导入后提交
2. 独立连接读回 7 表并比对字段

测试输入

```text
frozen_movies → load_batch(initial=True)
```

预期请求结果　仅数据库核验，无 HTTP 请求

实际请求结果　仅数据库核验，无 HTTP 请求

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

**PASS** · 原始证据第 3 行 [JSONL](evidence/cases.jsonl#L3)

<a id="t1-04"></a>

### T1-04　reuse，提交后另连逐片读回、核 7 表

前置条件　已有 p13a，独立空 schema，仅用 P02 离线文件，接续 T1-03

1. 导入后提交
2. 独立连接读回 7 表并比对字段

测试输入

```text
frozen_movies → load_batch(initial=True)
```

预期请求结果　仅数据库核验，无 HTTP 请求

实际请求结果　仅数据库核验，无 HTTP 请求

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

**PASS** · 原始证据第 4 行 [JSONL](evidence/cases.jsonl#L4)

<a id="t2"></a>

## 02 用户与会话

<a id="t2-01"></a>

### T2-01　p13ajia 注册，另行登录前无身份

前置条件　恢复 P06 夹具，两名新用户分别注册、登录

1. p13ajia POST /api/users
2. p13ajia GET /api/me

测试输入

```text
p13ajia POST /api/users {"username":"p13ajia","nickname":"新4"}
p13ajia GET /api/me
```

预期请求结果　HTTP 201 → 401 AUTH_REQUIRED

实际请求结果　HTTP 201 → 401 AUTH_REQUIRED

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|用户编号|4|4|是|
|用户名|p13ajia|p13ajia|是|
|昵称|新4|新4|是|
|注册时间存在|是|是|是|

**PASS** · 原始证据第 5 行 [JSONL](evidence/cases.jsonl#L5)

<a id="t2-02"></a>

### T2-02　p13ajia 错密拒绝，再以正确密码登录

前置条件　恢复 P06 夹具，两名新用户分别注册、登录，接续 T2-01

1. p13ajia POST /api/sessions
2. p13ajia GET /api/me
3. p13ajia POST /api/sessions
4. p13ajia GET /api/me

测试输入

```text
p13ajia POST /api/sessions {"username":"p13ajia"}
p13ajia GET /api/me
p13ajia POST /api/sessions {"username":"p13ajia"}
p13ajia GET /api/me
```

预期请求结果　HTTP 401 BAD_CREDENTIALS → 401 AUTH_REQUIRED → 201 → 200

实际请求结果　HTTP 401 BAD_CREDENTIALS → 401 AUTH_REQUIRED → 201 → 200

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

**PASS** · 原始证据第 6 行 [JSONL](evidence/cases.jsonl#L6)

<a id="t2-03"></a>

### T2-03　p13ayi 注册，另行登录前无身份

前置条件　恢复 P06 夹具，两名新用户分别注册、登录，接续 T2-02

1. p13ayi POST /api/users
2. p13ayi GET /api/me

测试输入

```text
p13ayi POST /api/users {"username":"p13ayi","nickname":"新5"}
p13ayi GET /api/me
```

预期请求结果　HTTP 201 → 401 AUTH_REQUIRED

实际请求结果　HTTP 201 → 401 AUTH_REQUIRED

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|用户编号|5|5|是|
|用户名|p13ayi|p13ayi|是|
|昵称|新5|新5|是|
|注册时间存在|是|是|是|

**PASS** · 原始证据第 7 行 [JSONL](evidence/cases.jsonl#L7)

<a id="t2-04"></a>

### T2-04　p13ayi 错密拒绝，再以正确密码登录

前置条件　恢复 P06 夹具，两名新用户分别注册、登录，接续 T2-03

1. p13ayi POST /api/sessions
2. p13ayi GET /api/me
3. p13ayi POST /api/sessions
4. p13ayi GET /api/me

测试输入

```text
p13ayi POST /api/sessions {"username":"p13ayi"}
p13ayi GET /api/me
p13ayi POST /api/sessions {"username":"p13ayi"}
p13ayi GET /api/me
```

预期请求结果　HTTP 401 BAD_CREDENTIALS → 401 AUTH_REQUIRED → 201 → 200

实际请求结果　HTTP 401 BAD_CREDENTIALS → 401 AUTH_REQUIRED → 201 → 200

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

**PASS** · 原始证据第 8 行 [JSONL](evidence/cases.jsonl#L8)

<a id="t2-05"></a>

### T2-05　重复注册乙

前置条件　恢复 P06 夹具，两名新用户分别注册、登录，接续 T2-04

1. p13ajia POST /api/users
2. 查询核验

测试输入

```text
p13ajia POST /api/users {"username":"p13ayi","nickname":"新5"}
SELECT count(*) FROM users
```

预期请求结果　HTTP 409 USERNAME_TAKEN

实际请求结果　HTTP 409 USERNAME_TAKEN

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|用户总数|5|5|是|

**PASS** · 原始证据第 9 行 [JSONL](evidence/cases.jsonl#L9)

<a id="t2-06"></a>

### T2-06　p13ajia 四类记录仅本人

前置条件　恢复 P06 夹具，两名新用户分别注册、登录，接续 T2-05

1. p13ajia PUT /api/works/1/status
2. p13ajia POST /api/works/1/ratings
3. p13ajia POST /api/works/1/reviews
4. p13ajia POST /api/playlists
5. p13ayi PUT /api/works/1/status
6. p13ayi POST /api/works/1/ratings
7. p13ayi POST /api/works/1/reviews
8. p13ayi POST /api/playlists
9. p13ajia GET /api/me/records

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
```

预期请求结果　HTTP 200 → 201 → 201 → 201 → 200 → 201 → 201 → 201 → 200

实际请求结果　HTTP 200 → 201 → 201 → 201 → 200 → 201 → 201 → 201 → 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|标记所属用户|4|4|是|
|评分所属用户|4|4|是|
|短评所属用户|4|4|是|
|片单所属用户|4|4|是|

**PASS** · 原始证据第 10 行 [JSONL](evidence/cases.jsonl#L10)

<a id="t2-07"></a>

### T2-07　p13ayi 四类记录仅本人

前置条件　恢复 P06 夹具，两名新用户分别注册、登录，接续 T2-06

1. p13ayi GET /api/me/records

测试输入

```text
p13ayi GET /api/me/records
```

预期请求结果　HTTP 200

实际请求结果　HTTP 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|标记所属用户|5|5|是|
|评分所属用户|5|5|是|
|短评所属用户|5|5|是|
|片单所属用户|5|5|是|

**PASS** · 原始证据第 11 行 [JSONL](evidence/cases.jsonl#L11)

<a id="t2-08"></a>

### T2-08　甲退出后写入失败，公开读、乙身份有效

前置条件　恢复 P06 夹具，两名新用户分别注册、登录，接续 T2-07

1. p13ajia DELETE /api/sessions/current
2. p13ajia POST /api/works/2/ratings
3. p13ajia GET /api/works/1
4. 查询核验
5. p13ayi GET /api/me

测试输入

```text
p13ajia DELETE /api/sessions/current
p13ajia POST /api/works/2/ratings {"stars":1}
p13ajia GET /api/works/1
SELECT stars FROM ratings WHERE user_id=4 AND work_id=2
p13ayi GET /api/me
```

预期请求结果　HTTP 204 → 401 AUTH_REQUIRED → 200 → 200

实际请求结果　HTTP 204 → 401 AUTH_REQUIRED → 200 → 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|退出后新增的评分|空集合|空集合|是|
|乙会话用户编号|5|5|是|

**PASS** · 原始证据第 12 行 [JSONL](evidence/cases.jsonl#L12)

<a id="t3"></a>

## 03 检索与筛选

<a id="t3-01"></a>

### T3-01　guest 标签

前置条件　恢复 P06 夹具，游客、甲两种身份，X 有标签 1、2，Y 仅 2

1. jia POST /api/sessions
2. guest GET /api/tags

测试输入

```text
jia POST /api/sessions {"username":"jia"}
guest GET /api/tags
```

预期请求结果　HTTP 201 → 200

实际请求结果　HTTP 201 → 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|标签 1|甲类|甲类|是|
|标签 2|乙类|乙类|是|

**PASS** · 原始证据第 13 行 [JSONL](evidence/cases.jsonl#L13)

<a id="t3-02"></a>

### T3-02　guest 列表

前置条件　恢复 P06 夹具，游客、甲两种身份，X 有标签 1、2，Y 仅 2，接续 T3-01

1. guest GET /api/works

测试输入

```text
guest GET /api/works
```

预期请求结果　HTTP 200

实际请求结果　HTTP 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|2|2|是|
|电影编号顺序|1、2|1、2|是|

**PASS** · 原始证据第 14 行 [JSONL](evidence/cases.jsonl#L14)

<a id="t3-03"></a>

### T3-03　guest 列表?q=x

前置条件　恢复 P06 夹具，游客、甲两种身份，X 有标签 1、2，Y 仅 2，接续 T3-02

1. guest GET /api/works?q=x

测试输入

```text
guest GET /api/works?q=x
```

预期请求结果　HTTP 200

实际请求结果　HTTP 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|1|1|是|
|电影编号顺序|1|1|是|

**PASS** · 原始证据第 15 行 [JSONL](evidence/cases.jsonl#L15)

<a id="t3-04"></a>

### T3-04　guest 列表?tag_id=1

前置条件　恢复 P06 夹具，游客、甲两种身份，X 有标签 1、2，Y 仅 2，接续 T3-03

1. guest GET /api/works?tag_id=1

测试输入

```text
guest GET /api/works?tag_id=1
```

预期请求结果　HTTP 200

实际请求结果　HTTP 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|1|1|是|
|电影编号顺序|1|1|是|

**PASS** · 原始证据第 16 行 [JSONL](evidence/cases.jsonl#L16)

<a id="t3-05"></a>

### T3-05　guest 列表?tag_id=1&tag_id=2

前置条件　恢复 P06 夹具，游客、甲两种身份，X 有标签 1、2，Y 仅 2，接续 T3-04

1. guest GET /api/works?tag_id=1&tag_id=2

测试输入

```text
guest GET /api/works?tag_id=1&tag_id=2
```

预期请求结果　HTTP 200

实际请求结果　HTTP 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|1|1|是|
|电影编号顺序|1|1|是|

**PASS** · 原始证据第 17 行 [JSONL](evidence/cases.jsonl#L17)

<a id="t3-06"></a>

### T3-06　guest 列表?q=X&tag_id=2

前置条件　恢复 P06 夹具，游客、甲两种身份，X 有标签 1、2，Y 仅 2，接续 T3-05

1. guest GET /api/works?q=X&tag_id=2

测试输入

```text
guest GET /api/works?q=X&tag_id=2
```

预期请求结果　HTTP 200

实际请求结果　HTTP 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|1|1|是|
|电影编号顺序|1|1|是|

**PASS** · 原始证据第 18 行 [JSONL](evidence/cases.jsonl#L18)

<a id="t3-07"></a>

### T3-07　guest 列表?q=Y&tag_id=1

前置条件　恢复 P06 夹具，游客、甲两种身份，X 有标签 1、2，Y 仅 2，接续 T3-06

1. guest GET /api/works?q=Y&tag_id=1

测试输入

```text
guest GET /api/works?q=Y&tag_id=1
```

预期请求结果　HTTP 200

实际请求结果　HTTP 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|0|0|是|
|电影编号顺序|空集合|空集合|是|

**PASS** · 原始证据第 19 行 [JSONL](evidence/cases.jsonl#L19)

<a id="t3-08"></a>

### T3-08　guest 列表?q=none

前置条件　恢复 P06 夹具，游客、甲两种身份，X 有标签 1、2，Y 仅 2，接续 T3-07

1. guest GET /api/works?q=none

测试输入

```text
guest GET /api/works?q=none
```

预期请求结果　HTTP 200

实际请求结果　HTTP 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|0|0|是|
|电影编号顺序|空集合|空集合|是|

**PASS** · 原始证据第 20 行 [JSONL](evidence/cases.jsonl#L20)

<a id="t3-09"></a>

### T3-09　guest 列表?q=%25

前置条件　恢复 P06 夹具，游客、甲两种身份，X 有标签 1、2，Y 仅 2，接续 T3-08

1. guest GET /api/works?q=%25

测试输入

```text
guest GET /api/works?q=%25
```

预期请求结果　HTTP 200

实际请求结果　HTTP 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|0|0|是|
|电影编号顺序|空集合|空集合|是|

**PASS** · 原始证据第 21 行 [JSONL](evidence/cases.jsonl#L21)

<a id="t3-10"></a>

### T3-10　guest 详情、来源分、来源短评和全部站内短评

前置条件　恢复 P06 夹具，游客、甲两种身份，X 有标签 1、2，Y 仅 2，接续 T3-09

1. guest GET /api/works/1

测试输入

```text
guest GET /api/works/1
```

预期请求结果　HTTP 200

实际请求结果　HTTP 200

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

**PASS** · 原始证据第 22 行 [JSONL](evidence/cases.jsonl#L22)

<a id="t3-11"></a>

### T3-11　jia 标签

前置条件　恢复 P06 夹具，游客、甲两种身份，X 有标签 1、2，Y 仅 2，接续 T3-10

1. jia GET /api/tags

测试输入

```text
jia GET /api/tags
```

预期请求结果　HTTP 200

实际请求结果　HTTP 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|标签 1|甲类|甲类|是|
|标签 2|乙类|乙类|是|

**PASS** · 原始证据第 23 行 [JSONL](evidence/cases.jsonl#L23)

<a id="t3-12"></a>

### T3-12　jia 列表

前置条件　恢复 P06 夹具，游客、甲两种身份，X 有标签 1、2，Y 仅 2，接续 T3-11

1. jia GET /api/works

测试输入

```text
jia GET /api/works
```

预期请求结果　HTTP 200

实际请求结果　HTTP 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|2|2|是|
|电影编号顺序|1、2|1、2|是|

**PASS** · 原始证据第 24 行 [JSONL](evidence/cases.jsonl#L24)

<a id="t3-13"></a>

### T3-13　jia 列表?q=x

前置条件　恢复 P06 夹具，游客、甲两种身份，X 有标签 1、2，Y 仅 2，接续 T3-12

1. jia GET /api/works?q=x

测试输入

```text
jia GET /api/works?q=x
```

预期请求结果　HTTP 200

实际请求结果　HTTP 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|1|1|是|
|电影编号顺序|1|1|是|

**PASS** · 原始证据第 25 行 [JSONL](evidence/cases.jsonl#L25)

<a id="t3-14"></a>

### T3-14　jia 列表?tag_id=1

前置条件　恢复 P06 夹具，游客、甲两种身份，X 有标签 1、2，Y 仅 2，接续 T3-13

1. jia GET /api/works?tag_id=1

测试输入

```text
jia GET /api/works?tag_id=1
```

预期请求结果　HTTP 200

实际请求结果　HTTP 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|1|1|是|
|电影编号顺序|1|1|是|

**PASS** · 原始证据第 26 行 [JSONL](evidence/cases.jsonl#L26)

<a id="t3-15"></a>

### T3-15　jia 列表?tag_id=1&tag_id=2

前置条件　恢复 P06 夹具，游客、甲两种身份，X 有标签 1、2，Y 仅 2，接续 T3-14

1. jia GET /api/works?tag_id=1&tag_id=2

测试输入

```text
jia GET /api/works?tag_id=1&tag_id=2
```

预期请求结果　HTTP 200

实际请求结果　HTTP 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|1|1|是|
|电影编号顺序|1|1|是|

**PASS** · 原始证据第 27 行 [JSONL](evidence/cases.jsonl#L27)

<a id="t3-16"></a>

### T3-16　jia 列表?q=X&tag_id=2

前置条件　恢复 P06 夹具，游客、甲两种身份，X 有标签 1、2，Y 仅 2，接续 T3-15

1. jia GET /api/works?q=X&tag_id=2

测试输入

```text
jia GET /api/works?q=X&tag_id=2
```

预期请求结果　HTTP 200

实际请求结果　HTTP 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|1|1|是|
|电影编号顺序|1|1|是|

**PASS** · 原始证据第 28 行 [JSONL](evidence/cases.jsonl#L28)

<a id="t3-17"></a>

### T3-17　jia 列表?q=Y&tag_id=1

前置条件　恢复 P06 夹具，游客、甲两种身份，X 有标签 1、2，Y 仅 2，接续 T3-16

1. jia GET /api/works?q=Y&tag_id=1

测试输入

```text
jia GET /api/works?q=Y&tag_id=1
```

预期请求结果　HTTP 200

实际请求结果　HTTP 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|0|0|是|
|电影编号顺序|空集合|空集合|是|

**PASS** · 原始证据第 29 行 [JSONL](evidence/cases.jsonl#L29)

<a id="t3-18"></a>

### T3-18　jia 列表?q=none

前置条件　恢复 P06 夹具，游客、甲两种身份，X 有标签 1、2，Y 仅 2，接续 T3-17

1. jia GET /api/works?q=none

测试输入

```text
jia GET /api/works?q=none
```

预期请求结果　HTTP 200

实际请求结果　HTTP 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|0|0|是|
|电影编号顺序|空集合|空集合|是|

**PASS** · 原始证据第 30 行 [JSONL](evidence/cases.jsonl#L30)

<a id="t3-19"></a>

### T3-19　jia 列表?q=%25

前置条件　恢复 P06 夹具，游客、甲两种身份，X 有标签 1、2，Y 仅 2，接续 T3-18

1. jia GET /api/works?q=%25

测试输入

```text
jia GET /api/works?q=%25
```

预期请求结果　HTTP 200

实际请求结果　HTTP 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|匹配总数|0|0|是|
|电影编号顺序|空集合|空集合|是|

**PASS** · 原始证据第 31 行 [JSONL](evidence/cases.jsonl#L31)

<a id="t3-20"></a>

### T3-20　jia 详情、来源分、来源短评和全部站内短评

前置条件　恢复 P06 夹具，游客、甲两种身份，X 有标签 1、2，Y 仅 2，接续 T3-19

1. jia GET /api/works/1

测试输入

```text
jia GET /api/works/1
```

预期请求结果　HTTP 200

实际请求结果　HTTP 200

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

**PASS** · 原始证据第 32 行 [JSONL](evidence/cases.jsonl#L32)

<a id="t4"></a>

## 04 评分与短评

<a id="t4-01"></a>

### T4-01　甲切换想看，无伴生评分、短评

前置条件　恢复 P06 夹具，甲、乙，X 初始无评分

1. jia POST /api/sessions
2. yi POST /api/sessions
3. guest PUT /api/works/1/status
4. guest POST /api/works/1/reviews
5. jia PUT /api/works/1/status
6. 查询核验

测试输入

```text
jia POST /api/sessions {"username":"jia"}
yi POST /api/sessions {"username":"yi"}
guest PUT /api/works/1/status {"status":"想看"}
guest POST /api/works/1/reviews {"body":"游客"}
jia PUT /api/works/1/status {"status":"想看"}
SELECT status,stars,body FROM work_statuses LEFT JOIN ratings USING(user_id,work_id) LEFT JOIN reviews USING(user_id,work_id) WHERE user_id=1 AND work_id=1
```

预期请求结果　HTTP 201 → 201 → 401 AUTH_REQUIRED → 401 AUTH_REQUIRED → 200

实际请求结果　HTTP 201 → 201 → 401 AUTH_REQUIRED → 401 AUTH_REQUIRED → 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|记录 1 / 观影状态|想看|想看|是|
|记录 1 / 星级|空值|空值|是|
|记录 1 / 短评正文|空值|空值|是|

**PASS** · 原始证据第 33 行 [JSONL](evidence/cases.jsonl#L33)

<a id="t4-02"></a>

### T4-02　甲切换在看，无伴生评分、短评

前置条件　恢复 P06 夹具，甲、乙，X 初始无评分，接续 T4-01

1. jia PUT /api/works/1/status
2. 查询核验

测试输入

```text
jia PUT /api/works/1/status {"status":"在看"}
SELECT status,stars,body FROM work_statuses LEFT JOIN ratings USING(user_id,work_id) LEFT JOIN reviews USING(user_id,work_id) WHERE user_id=1 AND work_id=1
```

预期请求结果　HTTP 200

实际请求结果　HTTP 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|记录 1 / 观影状态|在看|在看|是|
|记录 1 / 星级|空值|空值|是|
|记录 1 / 短评正文|空值|空值|是|

**PASS** · 原始证据第 34 行 [JSONL](evidence/cases.jsonl#L34)

<a id="t4-03"></a>

### T4-03　甲切换看过，无伴生评分、短评

前置条件　恢复 P06 夹具，甲、乙，X 初始无评分，接续 T4-02

1. jia PUT /api/works/1/status
2. 查询核验

测试输入

```text
jia PUT /api/works/1/status {"status":"看过"}
SELECT status,stars,body FROM work_statuses LEFT JOIN ratings USING(user_id,work_id) LEFT JOIN reviews USING(user_id,work_id) WHERE user_id=1 AND work_id=1
```

预期请求结果　HTTP 200

实际请求结果　HTTP 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|记录 1 / 观影状态|看过|看过|是|
|记录 1 / 星级|空值|空值|是|
|记录 1 / 短评正文|空值|空值|是|

**PASS** · 原始证据第 35 行 [JSONL](evidence/cases.jsonl#L35)

<a id="t4-04"></a>

### T4-04　甲发表，乙读回

前置条件　恢复 P06 夹具，甲、乙，X 初始无评分，接续 T4-03

1. jia POST /api/works/1/ratings
2. jia POST /api/works/1/reviews
3. yi GET /api/works/1

测试输入

```text
jia POST /api/works/1/ratings {"stars":5}
jia POST /api/works/1/reviews {"body":"甲初稿"}
yi GET /api/works/1
```

预期请求结果　HTTP 201 → 201 → 200

实际请求结果　HTTP 201 → 201 → 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|总星数|5|5|是|
|甲短评正文|甲初稿|甲初稿|是|

**PASS** · 原始证据第 36 行 [JSONL](evidence/cases.jsonl#L36)

<a id="t4-05"></a>

### T4-05　乙越权 PATCH /works/1/ratings/6

前置条件　恢复 P06 夹具，甲、乙，X 初始无评分，接续 T4-04

1. yi PATCH /api/works/1/ratings/6
2. 查询核验

测试输入

```text
yi PATCH /api/works/1/ratings/6 {"stars":2}
SELECT status,stars,body FROM work_statuses LEFT JOIN ratings USING(user_id,work_id) LEFT JOIN reviews USING(user_id,work_id) WHERE user_id=1 AND work_id=1
```

预期请求结果　HTTP 403 FORBIDDEN

实际请求结果　HTTP 403 FORBIDDEN

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|记录 1 / 观影状态|看过|看过|是|
|记录 1 / 星级|5|5|是|
|记录 1 / 短评正文|甲初稿|甲初稿|是|

**PASS** · 原始证据第 37 行 [JSONL](evidence/cases.jsonl#L37)

<a id="t4-06"></a>

### T4-06　乙越权 DELETE /works/1/ratings/6

前置条件　恢复 P06 夹具，甲、乙，X 初始无评分，接续 T4-05

1. yi DELETE /api/works/1/ratings/6
2. 查询核验

测试输入

```text
yi DELETE /api/works/1/ratings/6
SELECT status,stars,body FROM work_statuses LEFT JOIN ratings USING(user_id,work_id) LEFT JOIN reviews USING(user_id,work_id) WHERE user_id=1 AND work_id=1
```

预期请求结果　HTTP 403 FORBIDDEN

实际请求结果　HTTP 403 FORBIDDEN

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|记录 1 / 观影状态|看过|看过|是|
|记录 1 / 星级|5|5|是|
|记录 1 / 短评正文|甲初稿|甲初稿|是|

**PASS** · 原始证据第 38 行 [JSONL](evidence/cases.jsonl#L38)

<a id="t4-07"></a>

### T4-07　乙越权 PATCH /reviews/4

前置条件　恢复 P06 夹具，甲、乙，X 初始无评分，接续 T4-06

1. yi PATCH /api/reviews/4
2. 查询核验

测试输入

```text
yi PATCH /api/reviews/4 {"body":"代改"}
SELECT status,stars,body FROM work_statuses LEFT JOIN ratings USING(user_id,work_id) LEFT JOIN reviews USING(user_id,work_id) WHERE user_id=1 AND work_id=1
```

预期请求结果　HTTP 403 FORBIDDEN

实际请求结果　HTTP 403 FORBIDDEN

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|记录 1 / 观影状态|看过|看过|是|
|记录 1 / 星级|5|5|是|
|记录 1 / 短评正文|甲初稿|甲初稿|是|

**PASS** · 原始证据第 39 行 [JSONL](evidence/cases.jsonl#L39)

<a id="t4-08"></a>

### T4-08　乙越权 DELETE /reviews/4

前置条件　恢复 P06 夹具，甲、乙，X 初始无评分，接续 T4-07

1. yi DELETE /api/reviews/4
2. 查询核验

测试输入

```text
yi DELETE /api/reviews/4
SELECT status,stars,body FROM work_statuses LEFT JOIN ratings USING(user_id,work_id) LEFT JOIN reviews USING(user_id,work_id) WHERE user_id=1 AND work_id=1
```

预期请求结果　HTTP 403 FORBIDDEN

实际请求结果　HTTP 403 FORBIDDEN

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|记录 1 / 观影状态|看过|看过|是|
|记录 1 / 星级|5|5|是|
|记录 1 / 短评正文|甲初稿|甲初稿|是|

**PASS** · 原始证据第 40 行 [JSONL](evidence/cases.jsonl#L40)

<a id="t4-09"></a>

### T4-09　作者各改一次，只保留当前值

前置条件　恢复 P06 夹具，甲、乙，X 初始无评分，接续 T4-08

1. yi POST /api/reviews/4/likes
2. jia PATCH /api/works/1/ratings/6
3. jia PATCH /api/reviews/4
4. 查询核验

测试输入

```text
yi POST /api/reviews/4/likes
jia PATCH /api/works/1/ratings/6 {"stars":1}
jia PATCH /api/reviews/4 {"body":"定稿"}
SELECT status,stars,body FROM work_statuses LEFT JOIN ratings USING(user_id,work_id) LEFT JOIN reviews USING(user_id,work_id) WHERE user_id=1 AND work_id=1
```

预期请求结果　HTTP 201 → 200 → 200

实际请求结果　HTTP 201 → 200 → 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|记录 1 / 观影状态|看过|看过|是|
|记录 1 / 星级|1|1|是|
|记录 1 / 短评正文|定稿|定稿|是|

**PASS** · 原始证据第 41 行 [JSONL](evidence/cases.jsonl#L41)

<a id="t4-10"></a>

### T4-10　删分保留标记、短评和赞

前置条件　恢复 P06 夹具，甲、乙，X 初始无评分，接续 T4-09

1. jia DELETE /api/works/1/ratings/6
2. 查询核验
3. yi GET /api/reviews/4/likes

测试输入

```text
jia DELETE /api/works/1/ratings/6
SELECT status,stars,body FROM work_statuses LEFT JOIN ratings USING(user_id,work_id) LEFT JOIN reviews USING(user_id,work_id) WHERE user_id=1 AND work_id=1
yi GET /api/reviews/4/likes
```

预期请求结果　HTTP 200 → 200

实际请求结果　HTTP 200 → 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|甲内容 / 记录 1 / 观影状态|看过|看过|是|
|甲内容 / 记录 1 / 星级|空值|空值|是|
|甲内容 / 记录 1 / 短评正文|定稿|定稿|是|
|保留的点赞数|1|1|是|

**PASS** · 原始证据第 42 行 [JSONL](evidence/cases.jsonl#L42)

<a id="t4-11"></a>

### T4-11　重评换号，旧号无效，删评清赞，保留新分

前置条件　恢复 P06 夹具，甲、乙，X 初始无评分，接续 T4-10

1. jia POST /api/works/1/ratings
2. jia PATCH /api/works/1/ratings/6
3. jia DELETE /api/reviews/4
4. 查询核验
5. 查询核验

测试输入

```text
jia POST /api/works/1/ratings {"stars":2}
jia PATCH /api/works/1/ratings/6 {"stars":3}
jia DELETE /api/reviews/4
SELECT status,stars,body FROM work_statuses LEFT JOIN ratings USING(user_id,work_id) LEFT JOIN reviews USING(user_id,work_id) WHERE user_id=1 AND work_id=1
SELECT count(*) FROM review_likes
```

预期请求结果　HTTP 201 → 404 NOT_FOUND → 204

实际请求结果　HTTP 201 → 404 NOT_FOUND → 204

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|重评编号已改变|是|是|是|
|甲内容 / 记录 1 / 观影状态|看过|看过|是|
|甲内容 / 记录 1 / 星级|2|2|是|
|甲内容 / 记录 1 / 短评正文|空值|空值|是|
|全库剩余点赞数|0|0|是|

**PASS** · 原始证据第 43 行 [JSONL](evidence/cases.jsonl#L43)

<a id="t5"></a>

## 05 数据库约束

<a id="t5-01"></a>

### T5-01　API 非法输入 {'stars': 0}

前置条件　恢复 P06 夹具，仅甲登录，X 无票，Y 有甲乙两票

1. jia POST /api/sessions
2. yi POST /api/sessions
3. jia POST /api/works/1/ratings
4. 查询核验

测试输入

```text
jia POST /api/sessions {"username":"jia"}
yi POST /api/sessions {"username":"yi"}
jia POST /api/works/1/ratings {"stars":0}
SELECT stars FROM ratings WHERE work_id=1
```

预期请求结果　HTTP 201 → 201 → 422 INVALID_INPUT

实际请求结果　HTTP 201 → 201 → 422 INVALID_INPUT

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|接口错误码|INVALID_INPUT|INVALID_INPUT|是|
|已保存评分|空集合|空集合|是|

**PASS** · 原始证据第 44 行 [JSONL](evidence/cases.jsonl#L44)

<a id="t5-02"></a>

### T5-02　API 非法输入 {'stars': 6}

前置条件　恢复 P06 夹具，仅甲登录，X 无票，Y 有甲乙两票，接续 T5-01

1. jia POST /api/works/1/ratings
2. 查询核验

测试输入

```text
jia POST /api/works/1/ratings {"stars":6}
SELECT stars FROM ratings WHERE work_id=1
```

预期请求结果　HTTP 422 INVALID_INPUT

实际请求结果　HTTP 422 INVALID_INPUT

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|接口错误码|INVALID_INPUT|INVALID_INPUT|是|
|已保存评分|空集合|空集合|是|

**PASS** · 原始证据第 45 行 [JSONL](evidence/cases.jsonl#L45)

<a id="t5-03"></a>

### T5-03　API 非法输入 {'stars': 3.5}

前置条件　恢复 P06 夹具，仅甲登录，X 无票，Y 有甲乙两票，接续 T5-02

1. jia POST /api/works/1/ratings
2. 查询核验

测试输入

```text
jia POST /api/works/1/ratings {"stars":3.5}
SELECT stars FROM ratings WHERE work_id=1
```

预期请求结果　HTTP 422 INVALID_INPUT

实际请求结果　HTTP 422 INVALID_INPUT

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|接口错误码|INVALID_INPUT|INVALID_INPUT|是|
|已保存评分|空集合|空集合|是|

**PASS** · 原始证据第 46 行 [JSONL](evidence/cases.jsonl#L46)

<a id="t5-04"></a>

### T5-04　API 非法输入 {'stars': 4.0}

前置条件　恢复 P06 夹具，仅甲登录，X 无票，Y 有甲乙两票，接续 T5-03

1. jia POST /api/works/1/ratings
2. 查询核验

测试输入

```text
jia POST /api/works/1/ratings {"stars":4.0}
SELECT stars FROM ratings WHERE work_id=1
```

预期请求结果　HTTP 422 INVALID_INPUT

实际请求结果　HTTP 422 INVALID_INPUT

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|接口错误码|INVALID_INPUT|INVALID_INPUT|是|
|已保存评分|空集合|空集合|是|

**PASS** · 原始证据第 47 行 [JSONL](evidence/cases.jsonl#L47)

<a id="t5-05"></a>

### T5-05　API 非法输入 {'stars': True}

前置条件　恢复 P06 夹具，仅甲登录，X 无票，Y 有甲乙两票，接续 T5-04

1. jia POST /api/works/1/ratings
2. 查询核验

测试输入

```text
jia POST /api/works/1/ratings {"stars":true}
SELECT stars FROM ratings WHERE work_id=1
```

预期请求结果　HTTP 422 INVALID_INPUT

实际请求结果　HTTP 422 INVALID_INPUT

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|接口错误码|INVALID_INPUT|INVALID_INPUT|是|
|已保存评分|空集合|空集合|是|

**PASS** · 原始证据第 48 行 [JSONL](evidence/cases.jsonl#L48)

<a id="t5-06"></a>

### T5-06　API 非法输入 {'stars': '4'}

前置条件　恢复 P06 夹具，仅甲登录，X 无票，Y 有甲乙两票，接续 T5-05

1. jia POST /api/works/1/ratings
2. 查询核验

测试输入

```text
jia POST /api/works/1/ratings {"stars":"4"}
SELECT stars FROM ratings WHERE work_id=1
```

预期请求结果　HTTP 422 INVALID_INPUT

实际请求结果　HTTP 422 INVALID_INPUT

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|接口错误码|INVALID_INPUT|INVALID_INPUT|是|
|已保存评分|空集合|空集合|是|

**PASS** · 原始证据第 49 行 [JSONL](evidence/cases.jsonl#L49)

<a id="t5-07"></a>

### T5-07　API 非法输入 {'stars': None}

前置条件　恢复 P06 夹具，仅甲登录，X 无票，Y 有甲乙两票，接续 T5-06

1. jia POST /api/works/1/ratings
2. 查询核验

测试输入

```text
jia POST /api/works/1/ratings {"stars":null}
SELECT stars FROM ratings WHERE work_id=1
```

预期请求结果　HTTP 422 INVALID_INPUT

实际请求结果　HTTP 422 INVALID_INPUT

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|接口错误码|INVALID_INPUT|INVALID_INPUT|是|
|已保存评分|空集合|空集合|是|

**PASS** · 原始证据第 50 行 [JSONL](evidence/cases.jsonl#L50)

<a id="t5-08"></a>

### T5-08　API 非法输入 {}

前置条件　恢复 P06 夹具，仅甲登录，X 无票，Y 有甲乙两票，接续 T5-07

1. jia POST /api/works/1/ratings
2. 查询核验

测试输入

```text
jia POST /api/works/1/ratings {}
SELECT stars FROM ratings WHERE work_id=1
```

预期请求结果　HTTP 422 INVALID_INPUT

实际请求结果　HTTP 422 INVALID_INPUT

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|接口错误码|INVALID_INPUT|INVALID_INPUT|是|
|已保存评分|空集合|空集合|是|

**PASS** · 原始证据第 51 行 [JSONL](evidence/cases.jsonl#L51)

<a id="t5-09"></a>

### T5-09　合法对照，同人换片、同片换人、赞、关注

前置条件　恢复 P06 夹具，仅甲登录，X 无票，Y 有甲乙两票，接续 T5-08

1. 执行写入
2. 执行写入
3. 执行写入
4. 执行写入

测试输入

```text
INSERT INTO ratings(user_id,work_id,stars) VALUES (1,1,5)
INSERT INTO ratings(user_id,work_id,stars) VALUES (2,1,1)
INSERT INTO review_likes(user_id,review_id) VALUES(1,1)
INSERT INTO follows(follower_id,followed_id) VALUES(1,2)
```

预期请求结果　仅数据库核验，无 HTTP 请求

实际请求结果　仅数据库核验，无 HTTP 请求

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|同人另一电影评分行数|1|1|是|
|同片另一用户评分行数|1|1|是|
|合法点赞行数|1|1|是|
|合法关注行数|1|1|是|

**PASS** · 原始证据第 52 行 [JSONL](evidence/cases.jsonl#L52)

<a id="t5-10"></a>

### T5-10　SQL 用户名唯一 后复查原表

前置条件　恢复 P06 夹具，仅甲登录，X 无票，Y 有甲乙两票，接续 T5-09

1. 查询核验
2. 执行写入
3. 查询核验

测试输入

```text
SELECT user_id,username,nickname FROM users ORDER BY 1,2
INSERT INTO users(username,nickname,password_hash) SELECT username,nickname,password_hash FROM users WHERE user_id=1
SELECT user_id,username,nickname FROM users ORDER BY 1,2
```

预期请求结果　仅数据库核验，无 HTTP 请求

实际请求结果　仅数据库核验，无 HTTP 请求

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|SQLSTATE|23505|23505|是|
|约束或列名|users_username_ci|users_username_ci|是|
|失败前后原表完全相同|是|是|是|

**PASS** · 原始证据第 53 行 [JSONL](evidence/cases.jsonl#L53)

<a id="t5-11"></a>

### T5-11　SQL 同人同片重复 后复查原表

前置条件　恢复 P06 夹具，仅甲登录，X 无票，Y 有甲乙两票，接续 T5-10

1. 查询核验
2. 执行写入
3. 查询核验

测试输入

```text
SELECT * FROM ratings ORDER BY 1,2
INSERT INTO ratings(user_id,work_id,stars) VALUES (1,1,2)
SELECT * FROM ratings ORDER BY 1,2
```

预期请求结果　仅数据库核验，无 HTTP 请求

实际请求结果　仅数据库核验，无 HTTP 请求

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|SQLSTATE|23505|23505|是|
|约束或列名|ratings_pkey|ratings_pkey|是|
|失败前后原表完全相同|是|是|是|

**PASS** · 原始证据第 54 行 [JSONL](evidence/cases.jsonl#L54)

<a id="t5-12"></a>

### T5-12　SQL 未打分者 0 星 后复查原表

前置条件　恢复 P06 夹具，仅甲登录，X 无票，Y 有甲乙两票，接续 T5-11

1. 查询核验
2. 执行写入
3. 查询核验

测试输入

```text
SELECT * FROM ratings ORDER BY 1,2
INSERT INTO ratings(user_id,work_id,stars) VALUES (3,1,0)
SELECT * FROM ratings ORDER BY 1,2
```

预期请求结果　仅数据库核验，无 HTTP 请求

实际请求结果　仅数据库核验，无 HTTP 请求

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|SQLSTATE|23514|23514|是|
|约束或列名|ratings_stars_check|ratings_stars_check|是|
|失败前后原表完全相同|是|是|是|

**PASS** · 原始证据第 55 行 [JSONL](evidence/cases.jsonl#L55)

<a id="t5-13"></a>

### T5-13　SQL 未打分者 6 星 后复查原表

前置条件　恢复 P06 夹具，仅甲登录，X 无票，Y 有甲乙两票，接续 T5-12

1. 查询核验
2. 执行写入
3. 查询核验

测试输入

```text
SELECT * FROM ratings ORDER BY 1,2
INSERT INTO ratings(user_id,work_id,stars) VALUES (3,1,6)
SELECT * FROM ratings ORDER BY 1,2
```

预期请求结果　仅数据库核验，无 HTTP 请求

实际请求结果　仅数据库核验，无 HTTP 请求

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|SQLSTATE|23514|23514|是|
|约束或列名|ratings_stars_check|ratings_stars_check|是|
|失败前后原表完全相同|是|是|是|

**PASS** · 原始证据第 56 行 [JSONL](evidence/cases.jsonl#L56)

<a id="t5-14"></a>

### T5-14　SQL 非空列 后复查原表

前置条件　恢复 P06 夹具，仅甲登录，X 无票，Y 有甲乙两票，接续 T5-13

1. 查询核验
2. 执行写入
3. 查询核验

测试输入

```text
SELECT * FROM ratings ORDER BY 1,2
INSERT INTO ratings(user_id,work_id,stars) VALUES (3,1,NULL)
SELECT * FROM ratings ORDER BY 1,2
```

预期请求结果　仅数据库核验，无 HTTP 请求

实际请求结果　仅数据库核验，无 HTTP 请求

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|SQLSTATE|23502|23502|是|
|约束或列名|stars|stars|是|
|失败前后原表完全相同|是|是|是|

**PASS** · 原始证据第 57 行 [JSONL](evidence/cases.jsonl#L57)

<a id="t5-15"></a>

### T5-15　SQL 作品外键 后复查原表

前置条件　恢复 P06 夹具，仅甲登录，X 无票，Y 有甲乙两票，接续 T5-14

1. 查询核验
2. 执行写入
3. 查询核验

测试输入

```text
SELECT * FROM ratings ORDER BY 1,2
INSERT INTO ratings(user_id,work_id,stars) VALUES (3,99,3)
SELECT * FROM ratings ORDER BY 1,2
```

预期请求结果　仅数据库核验，无 HTTP 请求

实际请求结果　仅数据库核验，无 HTTP 请求

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|SQLSTATE|23503|23503|是|
|约束或列名|ratings_work_id_fkey|ratings_work_id_fkey|是|
|失败前后原表完全相同|是|是|是|

**PASS** · 原始证据第 58 行 [JSONL](evidence/cases.jsonl#L58)

<a id="t5-16"></a>

### T5-16　SQL 同单同片组合键 后复查原表

前置条件　恢复 P06 夹具，仅甲登录，X 无票，Y 有甲乙两票，接续 T5-15

1. 查询核验
2. 执行写入
3. 查询核验

测试输入

```text
SELECT * FROM list_items ORDER BY 1,2
INSERT INTO list_items(playlist_id,work_id,recommendation) VALUES(1,2,'重复')
SELECT * FROM list_items ORDER BY 1,2
```

预期请求结果　仅数据库核验，无 HTTP 请求

实际请求结果　仅数据库核验，无 HTTP 请求

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|SQLSTATE|23505|23505|是|
|约束或列名|list_items_pkey|list_items_pkey|是|
|失败前后原表完全相同|是|是|是|

**PASS** · 原始证据第 59 行 [JSONL](evidence/cases.jsonl#L59)

<a id="t5-17"></a>

### T5-17　SQL 同人同评组合键 后复查原表

前置条件　恢复 P06 夹具，仅甲登录，X 无票，Y 有甲乙两票，接续 T5-16

1. 查询核验
2. 执行写入
3. 查询核验

测试输入

```text
SELECT * FROM review_likes ORDER BY 1,2
INSERT INTO review_likes(user_id,review_id) VALUES(1,1)
SELECT * FROM review_likes ORDER BY 1,2
```

预期请求结果　仅数据库核验，无 HTTP 请求

实际请求结果　仅数据库核验，无 HTTP 请求

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|SQLSTATE|23505|23505|是|
|约束或列名|review_likes_pkey|review_likes_pkey|是|
|失败前后原表完全相同|是|是|是|

**PASS** · 原始证据第 60 行 [JSONL](evidence/cases.jsonl#L60)

<a id="t5-18"></a>

### T5-18　SQL 关注关系单向唯一 后复查原表

前置条件　恢复 P06 夹具，仅甲登录，X 无票，Y 有甲乙两票，接续 T5-17

1. 查询核验
2. 执行写入
3. 查询核验

测试输入

```text
SELECT * FROM follows ORDER BY 1,2
INSERT INTO follows(follower_id,followed_id) VALUES(1,2)
SELECT * FROM follows ORDER BY 1,2
```

预期请求结果　仅数据库核验，无 HTTP 请求

实际请求结果　仅数据库核验，无 HTTP 请求

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|SQLSTATE|23505|23505|是|
|约束或列名|follows_pkey|follows_pkey|是|
|失败前后原表完全相同|是|是|是|

**PASS** · 原始证据第 61 行 [JSONL](evidence/cases.jsonl#L61)

<a id="t5-19"></a>

### T5-19　SQL 自关注 后复查原表

前置条件　恢复 P06 夹具，仅甲登录，X 无票，Y 有甲乙两票，接续 T5-18

1. 查询核验
2. 执行写入
3. 查询核验

测试输入

```text
SELECT * FROM follows ORDER BY 1,2
INSERT INTO follows(follower_id,followed_id) VALUES(3,3)
SELECT * FROM follows ORDER BY 1,2
```

预期请求结果　仅数据库核验，无 HTTP 请求

实际请求结果　仅数据库核验，无 HTTP 请求

接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|SQLSTATE|23514|23514|是|
|约束或列名|no_self_follow|no_self_follow|是|
|失败前后原表完全相同|是|是|是|

**PASS** · 原始证据第 62 行 [JSONL](evidence/cases.jsonl#L62)

<a id="t6"></a>

## 06 统计与排名

<a id="t6-01"></a>

### T6-01　0 初始

前置条件　恢复 P06 夹具，X 从零票起，Y 两票均分 4，另连逐票核算

1. jia POST /api/sessions
2. yi POST /api/sessions
3. guest GET /api/rankings
4. 查询核验
5. guest GET /api/works/1
6. guest GET /api/works/1/stats
7. 查询核验
8. guest GET /api/works/2
9. guest GET /api/works/2/stats
10. jia GET /api/me/records
11. yi GET /api/me/records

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
```

预期请求结果　HTTP 201 → 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200

实际请求结果　HTTP 201 → 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200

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

**PASS** · 原始证据第 63 行 [JSONL](evidence/cases.jsonl#L63)

<a id="t6-02"></a>

### T6-02　1 甲 5

前置条件　恢复 P06 夹具，X 从零票起，Y 两票均分 4，另连逐票核算，接续 T6-01

1. jia POST /api/works/1/ratings
2. guest GET /api/rankings
3. 查询核验
4. guest GET /api/works/1
5. guest GET /api/works/1/stats
6. 查询核验
7. guest GET /api/works/2
8. guest GET /api/works/2/stats
9. jia GET /api/me/records
10. yi GET /api/me/records

测试输入

```text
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

预期请求结果　HTTP 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200

实际请求结果　HTTP 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200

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

**PASS** · 原始证据第 64 行 [JSONL](evidence/cases.jsonl#L64)

<a id="t6-03"></a>

### T6-03　1a 甲重复新增 1 星被拒

前置条件　恢复 P06 夹具，X 从零票起，Y 两票均分 4，另连逐票核算，接续 T6-02

1. jia POST /api/works/1/ratings
2. guest GET /api/rankings
3. 查询核验
4. guest GET /api/works/1
5. guest GET /api/works/1/stats
6. 查询核验
7. guest GET /api/works/2
8. guest GET /api/works/2/stats
9. jia GET /api/me/records
10. yi GET /api/me/records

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
```

预期请求结果　HTTP 409 RATING_EXISTS → 200 → 200 → 200 → 200 → 200 → 200 → 200

实际请求结果　HTTP 409 RATING_EXISTS → 200 → 200 → 200 → 200 → 200 → 200 → 200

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

**PASS** · 原始证据第 65 行 [JSONL](evidence/cases.jsonl#L65)

<a id="t6-04"></a>

### T6-04　1b 乙改甲被拒

前置条件　恢复 P06 夹具，X 从零票起，Y 两票均分 4，另连逐票核算，接续 T6-03

1. yi PATCH /api/works/1/ratings/6
2. guest GET /api/rankings
3. 查询核验
4. guest GET /api/works/1
5. guest GET /api/works/1/stats
6. 查询核验
7. guest GET /api/works/2
8. guest GET /api/works/2/stats
9. jia GET /api/me/records
10. yi GET /api/me/records

测试输入

```text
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

预期请求结果　HTTP 403 FORBIDDEN → 200 → 200 → 200 → 200 → 200 → 200 → 200

实际请求结果　HTTP 403 FORBIDDEN → 200 → 200 → 200 → 200 → 200 → 200 → 200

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

**PASS** · 原始证据第 66 行 [JSONL](evidence/cases.jsonl#L66)

<a id="t6-05"></a>

### T6-05　2 乙 3

前置条件　恢复 P06 夹具，X 从零票起，Y 两票均分 4，另连逐票核算，接续 T6-04

1. yi POST /api/works/1/ratings
2. guest GET /api/rankings
3. 查询核验
4. guest GET /api/works/1
5. guest GET /api/works/1/stats
6. 查询核验
7. guest GET /api/works/2
8. guest GET /api/works/2/stats
9. jia GET /api/me/records
10. yi GET /api/me/records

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
```

预期请求结果　HTTP 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200

实际请求结果　HTTP 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200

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

**PASS** · 原始证据第 67 行 [JSONL](evidence/cases.jsonl#L67)

<a id="t6-06"></a>

### T6-06　3 甲 5 改 1

前置条件　恢复 P06 夹具，X 从零票起，Y 两票均分 4，另连逐票核算，接续 T6-05

1. jia PATCH /api/works/1/ratings/6
2. guest GET /api/rankings
3. 查询核验
4. guest GET /api/works/1
5. guest GET /api/works/1/stats
6. 查询核验
7. guest GET /api/works/2
8. guest GET /api/works/2/stats
9. jia GET /api/me/records
10. yi GET /api/me/records

测试输入

```text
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
```

预期请求结果　HTTP 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200

实际请求结果　HTTP 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200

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

**PASS** · 原始证据第 68 行 [JSONL](evidence/cases.jsonl#L68)

<a id="t6-07"></a>

### T6-07　4 乙删

前置条件　恢复 P06 夹具，X 从零票起，Y 两票均分 4，另连逐票核算，接续 T6-06

1. yi DELETE /api/works/1/ratings/8
2. guest GET /api/rankings
3. 查询核验
4. guest GET /api/works/1
5. guest GET /api/works/1/stats
6. 查询核验
7. guest GET /api/works/2
8. guest GET /api/works/2/stats
9. jia GET /api/me/records
10. yi GET /api/me/records

测试输入

```text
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
```

预期请求结果　HTTP 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200

实际请求结果　HTTP 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200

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

**PASS** · 原始证据第 69 行 [JSONL](evidence/cases.jsonl#L69)

<a id="t6-08"></a>

### T6-08　5 甲删至零票

前置条件　恢复 P06 夹具，X 从零票起，Y 两票均分 4，另连逐票核算，接续 T6-07

1. jia DELETE /api/works/1/ratings/6
2. guest GET /api/rankings
3. 查询核验
4. guest GET /api/works/1
5. guest GET /api/works/1/stats
6. 查询核验
7. guest GET /api/works/2
8. guest GET /api/works/2/stats
9. jia GET /api/me/records
10. yi GET /api/me/records

测试输入

```text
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

预期请求结果　HTTP 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200

实际请求结果　HTTP 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200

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

**PASS** · 原始证据第 70 行 [JSONL](evidence/cases.jsonl#L70)

<a id="t6-09"></a>

### T6-09　同均分 4，Y 两票领先 X 一票

前置条件　恢复 P06 夹具，同星组，另建新片 91313 作为低分对照

1. jia POST /api/sessions
2. yi POST /api/sessions
3. bing POST /api/sessions
4. 追加对照片
5. jia POST /api/works/3/ratings
6. yi POST /api/works/3/ratings
7. bing POST /api/works/3/ratings
8. jia POST /api/works/1/ratings
9. guest GET /api/rankings
10. 查询核验
11. guest GET /api/works/1
12. guest GET /api/works/1/stats
13. 查询核验
14. guest GET /api/works/2
15. guest GET /api/works/2/stats
16. 查询核验
17. guest GET /api/works/3
18. guest GET /api/works/3/stats
19. jia GET /api/me/records
20. yi GET /api/me/records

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
```

预期请求结果　HTTP 201 → 201 → 201 → 201 → 201 → 201 → 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200

实际请求结果　HTTP 201 → 201 → 201 → 201 → 201 → 201 → 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200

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

**PASS** · 原始证据第 71 行 [JSONL](evidence/cases.jsonl#L71)

<a id="t6-10"></a>

### T6-10　同星两票，X 两标签三短评，新片 2+5+1，名次 1、1、3

前置条件　恢复 P06 夹具，同星组，另建新片 91313 作为低分对照，接续 T6-09

1. yi POST /api/works/1/ratings
2. guest GET /api/rankings
3. 查询核验
4. guest GET /api/works/1
5. guest GET /api/works/1/stats
6. 查询核验
7. guest GET /api/works/2
8. guest GET /api/works/2/stats
9. 查询核验
10. guest GET /api/works/3
11. guest GET /api/works/3/stats
12. jia GET /api/me/records
13. yi GET /api/me/records

测试输入

```text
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
```

预期请求结果　HTTP 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200

实际请求结果　HTTP 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200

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

**PASS** · 原始证据第 72 行 [JSONL](evidence/cases.jsonl#L72)

<a id="t6-11"></a>

### T6-11　增一评不改票数

前置条件　恢复 P06 夹具，同星组，另建新片 91313 作为低分对照，接续 T6-10

1. jia POST /api/works/1/reviews
2. guest GET /api/rankings
3. 查询核验
4. guest GET /api/works/1
5. guest GET /api/works/1/stats
6. 查询核验
7. guest GET /api/works/2
8. guest GET /api/works/2/stats
9. 查询核验
10. guest GET /api/works/3
11. guest GET /api/works/3/stats
12. jia GET /api/me/records
13. yi GET /api/me/records

测试输入

```text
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

预期请求结果　HTTP 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200

实际请求结果　HTTP 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200 → 200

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

**PASS** · 原始证据第 73 行 [JSONL](evidence/cases.jsonl#L73)

<a id="t6-12"></a>

### T6-12　三票总分 11，均分 11/3

前置条件　恢复 P06 夹具，三票 5、5、1，独立初态

1. jia POST /api/sessions
2. yi POST /api/sessions
3. bing POST /api/sessions
4. jia POST /api/works/1/ratings
5. yi POST /api/works/1/ratings
6. bing POST /api/works/1/ratings
7. guest GET /api/rankings
8. 查询核验
9. guest GET /api/works/1
10. guest GET /api/works/1/stats
11. 查询核验
12. guest GET /api/works/2
13. guest GET /api/works/2/stats
14. jia GET /api/me/records
15. yi GET /api/me/records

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

预期请求结果　HTTP 201 → 201 → 201 → 201 → 201 → 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200

实际请求结果　HTTP 201 → 201 → 201 → 201 → 201 → 201 → 200 → 200 → 200 → 200 → 200 → 200 → 200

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

**PASS** · 原始证据第 74 行 [JSONL](evidence/cases.jsonl#L74)

<a id="t7a"></a>

## 07 社区 · 片单

<a id="t7a-01"></a>

### T7a-01　甲创建，乙查看空单

前置条件　恢复 P06 夹具，甲已有片单 1，乙无片单

1. jia POST /api/sessions
2. yi POST /api/sessions
3. jia POST /api/playlists
4. yi GET /api/playlists/2

测试输入

```text
jia POST /api/sessions {"username":"jia"}
yi POST /api/sessions {"username":"yi"}
jia POST /api/playlists {"name":"双片","description":"甲收藏"}
yi GET /api/playlists/2
```

预期请求结果　HTTP 201 → 201 → 201 → 200

实际请求结果　HTTP 201 → 201 → 201 → 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|作者编号|1|1|是|
|名称|双片|双片|是|
|描述|甲收藏|甲收藏|是|
|创建时间存在|是|是|是|
|空单内容|空集合|空集合|是|

**PASS** · 原始证据第 75 行 [JSONL](evidence/cases.jsonl#L75)

<a id="t7a-02"></a>

### T7a-02　jia 看甲列表、明细，越权和重复未覆盖

前置条件　恢复 P06 夹具，甲已有片单 1，乙无片单，接续 T7a-01

1. yi POST /api/playlists/2/items
2. jia POST /api/playlists/2/items
3. jia POST /api/playlists/2/items
4. jia POST /api/playlists/2/items
5. yi DELETE /api/playlists/2/items/1
6. yi DELETE /api/playlists/2
7. jia GET /api/users/1/playlists
8. jia GET /api/playlists/2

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
```

预期请求结果　HTTP 403 FORBIDDEN → 201 → 201 → 409 ITEM_EXISTS → 403 FORBIDDEN → 403 FORBIDDEN → 200 → 200

实际请求结果　HTTP 403 FORBIDDEN → 201 → 201 → 409 ITEM_EXISTS → 403 FORBIDDEN → 403 FORBIDDEN → 200 → 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|甲的片单编号|1、2|1、2|是|
|本片单推荐语 / 电影 1|推荐1|推荐1|是|
|本片单推荐语 / 电影 2|推荐2|推荐2|是|

**PASS** · 原始证据第 76 行 [JSONL](evidence/cases.jsonl#L76)

<a id="t7a-03"></a>

### T7a-03　yi 看甲列表、明细，越权和重复未覆盖

前置条件　恢复 P06 夹具，甲已有片单 1，乙无片单，接续 T7a-02

1. yi GET /api/users/1/playlists
2. yi GET /api/playlists/2

测试输入

```text
yi GET /api/users/1/playlists
yi GET /api/playlists/2
```

预期请求结果　HTTP 200 → 200

实际请求结果　HTTP 200 → 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|甲的片单编号|1、2|1、2|是|
|本片单推荐语 / 电影 1|推荐1|推荐1|是|
|本片单推荐语 / 电影 2|推荐2|推荐2|是|

**PASS** · 原始证据第 77 行 [JSONL](evidence/cases.jsonl#L77)

<a id="t7a-04"></a>

### T7a-04　甲移 X 留 Y

前置条件　恢复 P06 夹具，甲已有片单 1，乙无片单，接续 T7a-03

1. jia DELETE /api/playlists/2/items/1
2. jia GET /api/playlists/2

测试输入

```text
jia DELETE /api/playlists/2/items/1
jia GET /api/playlists/2
```

预期请求结果　HTTP 204 → 200

实际请求结果　HTTP 204 → 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|片单剩余电影编号|2|2|是|

**PASS** · 原始证据第 78 行 [JSONL](evidence/cases.jsonl#L78)

<a id="t7a-05"></a>

### T7a-05　删单清明细，原单推荐语及两片仍在

前置条件　恢复 P06 夹具，甲已有片单 1，乙无片单，接续 T7a-04

1. jia DELETE /api/playlists/2
2. yi GET /api/playlists/2
3. 查询核验

测试输入

```text
jia DELETE /api/playlists/2
yi GET /api/playlists/2
SELECT playlist_id,work_id,recommendation,(SELECT count(*) FROM works) FROM list_items
```

预期请求结果　HTTP 204 → 404 NOT_FOUND

实际请求结果　HTTP 204 → 404 NOT_FOUND

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|保留项 1 / 片单编号|1|1|是|
|保留项 1 / 电影编号|2|2|是|
|保留项 1 / 推荐语|甲推荐 Y|甲推荐 Y|是|
|保留项 1 / 全库电影数|2|2|是|

**PASS** · 原始证据第 79 行 [JSONL](evidence/cases.jsonl#L79)

<a id="t7b"></a>

## 07 社区 · 点赞

<a id="t7b-01"></a>

### T7b-01　guest GET 公开赞数与逐评详情

前置条件　恢复 P06 夹具，甲乙丙，短评 1 属乙，初始 0 赞

1. jia POST /api/sessions
2. yi POST /api/sessions
3. bing POST /api/sessions
4. yi POST /api/reviews/1/likes
5. guest GET /api/reviews/1/likes
6. guest GET /api/works/1

测试输入

```text
jia POST /api/sessions {"username":"jia"}
yi POST /api/sessions {"username":"yi"}
bing POST /api/sessions {"username":"bing"}
yi POST /api/reviews/1/likes
guest GET /api/reviews/1/likes
guest GET /api/works/1
```

预期请求结果　HTTP 201 → 201 → 201 → 403 FORBIDDEN → 200 → 200

实际请求结果　HTTP 201 → 201 → 201 → 403 FORBIDDEN → 200 → 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|目标短评公开赞数|0|0|是|
|详情逐评赞数 / 短评 1|0|0|是|
|详情逐评赞数 / 短评 2|0|0|是|
|详情逐评赞数 / 短评 3|0|0|是|

**PASS** · 原始证据第 80 行 [JSONL](evidence/cases.jsonl#L80)

<a id="t7b-02"></a>

### T7b-02　jia POST 公开赞数与逐评详情

前置条件　恢复 P06 夹具，甲乙丙，短评 1 属乙，初始 0 赞，接续 T7b-01

1. jia POST /api/reviews/1/likes
2. guest GET /api/reviews/1/likes
3. guest GET /api/works/1

测试输入

```text
jia POST /api/reviews/1/likes
guest GET /api/reviews/1/likes
guest GET /api/works/1
```

预期请求结果　HTTP 201 → 200 → 200

实际请求结果　HTTP 201 → 200 → 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|目标短评公开赞数|1|1|是|
|详情逐评赞数 / 短评 1|1|1|是|
|详情逐评赞数 / 短评 2|0|0|是|
|详情逐评赞数 / 短评 3|0|0|是|

**PASS** · 原始证据第 81 行 [JSONL](evidence/cases.jsonl#L81)

<a id="t7b-03"></a>

### T7b-03　jia 重复 公开赞数与逐评详情

前置条件　恢复 P06 夹具，甲乙丙，短评 1 属乙，初始 0 赞，接续 T7b-02

1. jia POST /api/reviews/1/likes
2. guest GET /api/reviews/1/likes
3. guest GET /api/works/1

测试输入

```text
jia POST /api/reviews/1/likes
guest GET /api/reviews/1/likes
guest GET /api/works/1
```

预期请求结果　HTTP 409 LIKE_EXISTS → 200 → 200

实际请求结果　HTTP 409 LIKE_EXISTS → 200 → 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|目标短评公开赞数|1|1|是|
|详情逐评赞数 / 短评 1|1|1|是|
|详情逐评赞数 / 短评 2|0|0|是|
|详情逐评赞数 / 短评 3|0|0|是|

**PASS** · 原始证据第 82 行 [JSONL](evidence/cases.jsonl#L82)

<a id="t7b-04"></a>

### T7b-04　jia DELETE 公开赞数与逐评详情

前置条件　恢复 P06 夹具，甲乙丙，短评 1 属乙，初始 0 赞，接续 T7b-03

1. jia DELETE /api/reviews/1/likes/me
2. guest GET /api/reviews/1/likes
3. guest GET /api/works/1

测试输入

```text
jia DELETE /api/reviews/1/likes/me
guest GET /api/reviews/1/likes
guest GET /api/works/1
```

预期请求结果　HTTP 200 → 200 → 200

实际请求结果　HTTP 200 → 200 → 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|目标短评公开赞数|0|0|是|
|详情逐评赞数 / 短评 1|0|0|是|
|详情逐评赞数 / 短评 2|0|0|是|
|详情逐评赞数 / 短评 3|0|0|是|

**PASS** · 原始证据第 83 行 [JSONL](evidence/cases.jsonl#L83)

<a id="t7b-05"></a>

### T7b-05　jia POST 公开赞数与逐评详情

前置条件　恢复 P06 夹具，甲乙丙，短评 1 属乙，初始 0 赞，接续 T7b-04

1. jia POST /api/reviews/1/likes
2. guest GET /api/reviews/1/likes
3. guest GET /api/works/1

测试输入

```text
jia POST /api/reviews/1/likes
guest GET /api/reviews/1/likes
guest GET /api/works/1
```

预期请求结果　HTTP 201 → 200 → 200

实际请求结果　HTTP 201 → 200 → 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|目标短评公开赞数|1|1|是|
|详情逐评赞数 / 短评 1|1|1|是|
|详情逐评赞数 / 短评 2|0|0|是|
|详情逐评赞数 / 短评 3|0|0|是|

**PASS** · 原始证据第 84 行 [JSONL](evidence/cases.jsonl#L84)

<a id="t7b-06"></a>

### T7b-06　bing POST 公开赞数与逐评详情

前置条件　恢复 P06 夹具，甲乙丙，短评 1 属乙，初始 0 赞，接续 T7b-05

1. bing POST /api/reviews/1/likes
2. guest GET /api/reviews/1/likes
3. guest GET /api/works/1

测试输入

```text
bing POST /api/reviews/1/likes
guest GET /api/reviews/1/likes
guest GET /api/works/1
```

预期请求结果　HTTP 201 → 200 → 200

实际请求结果　HTTP 201 → 200 → 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|目标短评公开赞数|2|2|是|
|详情逐评赞数 / 短评 1|2|2|是|
|详情逐评赞数 / 短评 2|0|0|是|
|详情逐评赞数 / 短评 3|0|0|是|

**PASS** · 原始证据第 85 行 [JSONL](evidence/cases.jsonl#L85)

<a id="t7b-07"></a>

### T7b-07　jia DELETE 公开赞数与逐评详情

前置条件　恢复 P06 夹具，甲乙丙，短评 1 属乙，初始 0 赞，接续 T7b-06

1. jia DELETE /api/reviews/1/likes/me
2. guest GET /api/reviews/1/likes
3. guest GET /api/works/1

测试输入

```text
jia DELETE /api/reviews/1/likes/me
guest GET /api/reviews/1/likes
guest GET /api/works/1
```

预期请求结果　HTTP 200 → 200 → 200

实际请求结果　HTTP 200 → 200 → 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|目标短评公开赞数|1|1|是|
|详情逐评赞数 / 短评 1|1|1|是|
|详情逐评赞数 / 短评 2|0|0|是|
|详情逐评赞数 / 短评 3|0|0|是|

**PASS** · 原始证据第 86 行 [JSONL](evidence/cases.jsonl#L86)

<a id="t7b-08"></a>

### T7b-08　jia DELETE 公开赞数与逐评详情

前置条件　恢复 P06 夹具，甲乙丙，短评 1 属乙，初始 0 赞，接续 T7b-07

1. jia DELETE /api/reviews/1/likes/me
2. guest GET /api/reviews/1/likes
3. guest GET /api/works/1

测试输入

```text
jia DELETE /api/reviews/1/likes/me
guest GET /api/reviews/1/likes
guest GET /api/works/1
```

预期请求结果　HTTP 200 → 200 → 200

实际请求结果　HTTP 200 → 200 → 200

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|目标短评公开赞数|1|1|是|
|详情逐评赞数 / 短评 1|1|1|是|
|详情逐评赞数 / 短评 2|0|0|是|
|详情逐评赞数 / 短评 3|0|0|是|

**PASS** · 原始证据第 87 行 [JSONL](evidence/cases.jsonl#L87)

<a id="t7b-09"></a>

### T7b-09　乙删评后赞清空

前置条件　恢复 P06 夹具，甲乙丙，短评 1 属乙，初始 0 赞，接续 T7b-08

1. yi DELETE /api/reviews/1
2. jia GET /api/reviews/1/likes
3. 查询核验

测试输入

```text
yi DELETE /api/reviews/1
jia GET /api/reviews/1/likes
SELECT * FROM review_likes
```

预期请求结果　HTTP 204 → 404 NOT_FOUND

实际请求结果　HTTP 204 → 404 NOT_FOUND

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|全库剩余点赞关系|空集合|空集合|是|

**PASS** · 原始证据第 88 行 [JSONL](evidence/cases.jsonl#L88)

<a id="t7c"></a>

## 07 社区 · 关注动态

<a id="t7c-01"></a>

### T7c-01　甲未关注

前置条件　恢复 P06 夹具，甲乙无关系，乙已有关注前内容

1. jia POST /api/sessions
2. yi POST /api/sessions
3. jia GET /api/me/feed

测试输入

```text
jia POST /api/sessions {"username":"jia"}
yi POST /api/sessions {"username":"yi"}
jia GET /api/me/feed
```

预期请求结果　HTTP 201 → 201 → 200

实际请求结果　HTTP 201 → 201 → 200

关注是单向关系。动态显示当前有效内容及原发布顺序，取消关注隐藏该作者内容，重新关注恢复可见的历史及空档内容。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|动态顺序|空集合|空集合|是|

**PASS** · 原始证据第 89 行 [JSONL](evidence/cases.jsonl#L89)

<a id="t7c-02"></a>

### T7c-02　拒自关、拒重复，关注前评分及短评可见

前置条件　恢复 P06 夹具，甲乙无关系，乙已有关注前内容，接续 T7c-01

1. jia POST /api/me/following/1
2. jia POST /api/me/following/2
3. jia POST /api/me/following/2
4. jia GET /api/me/following
5. jia GET /api/me/followers
6. yi GET /api/me/following
7. yi GET /api/me/followers
8. jia GET /api/me/feed

测试输入

```text
jia POST /api/me/following/1
jia POST /api/me/following/2
jia POST /api/me/following/2
jia GET /api/me/following
jia GET /api/me/followers
yi GET /api/me/following
yi GET /api/me/followers
jia GET /api/me/feed
```

预期请求结果　HTTP 422 SELF_FOLLOW → 201 → 409 FOLLOW_EXISTS → 200 → 200 → 200 → 200 → 200

实际请求结果　HTTP 422 SELF_FOLLOW → 201 → 409 FOLLOW_EXISTS → 200 → 200 → 200 → 200 → 200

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

**PASS** · 原始证据第 90 行 [JSONL](evidence/cases.jsonl#L90)

<a id="t7c-03"></a>

### T7c-03　互关，乙先评分后短评

前置条件　恢复 P06 夹具，甲乙无关系，乙已有关注前内容，接续 T7c-02

1. yi POST /api/me/following/1
2. yi POST /api/works/1/ratings
3. yi POST /api/works/1/reviews
4. jia GET /api/me/following
5. jia GET /api/me/followers
6. yi GET /api/me/following
7. yi GET /api/me/followers
8. jia GET /api/me/feed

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
```

预期请求结果　HTTP 201 → 201 → 201 → 200 → 200 → 200 → 200 → 200

实际请求结果　HTTP 201 → 201 → 201 → 200 → 200 → 200 → 200 → 200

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

**PASS** · 原始证据第 91 行 [JSONL](evidence/cases.jsonl#L91)

<a id="t7c-04"></a>

### T7c-04　段内编辑，原序展示

前置条件　恢复 P06 夹具，甲乙无关系，乙已有关注前内容，接续 T7c-03

1. yi PATCH /api/works/1/ratings/6
2. yi PATCH /api/reviews/4
3. jia GET /api/me/feed

测试输入

```text
yi PATCH /api/works/1/ratings/6 {"stars":5}
yi PATCH /api/reviews/4 {"body":"段内改"}
jia GET /api/me/feed
```

预期请求结果　HTTP 200 → 200 → 200

实际请求结果　HTTP 200 → 200 → 200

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

**PASS** · 原始证据第 92 行 [JSONL](evidence/cases.jsonl#L92)

<a id="t7c-05"></a>

### T7c-05　两次取关，反向独立，全部隐藏

前置条件　恢复 P06 夹具，甲乙无关系，乙已有关注前内容，接续 T7c-04

1. jia DELETE /api/me/following/2
2. jia DELETE /api/me/following/2
3. yi PATCH /api/works/1/ratings/6
4. yi PATCH /api/reviews/4
5. yi POST /api/works/1/reviews
6. jia GET /api/me/following
7. jia GET /api/me/followers
8. yi GET /api/me/following
9. yi GET /api/me/followers
10. jia GET /api/me/feed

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
```

预期请求结果　HTTP 200 → 200 → 200 → 200 → 201 → 200 → 200 → 200 → 200 → 200

实际请求结果　HTTP 200 → 200 → 200 → 200 → 201 → 200 → 200 → 200 → 200 → 200

关注是单向关系。动态显示当前有效内容及原发布顺序，取消关注隐藏该作者内容，重新关注恢复可见的历史及空档内容。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|甲关注的人|空集合|空集合|是|
|甲的粉丝|2|2|是|
|乙关注的人|1|1|是|
|乙的粉丝|空集合|空集合|是|
|动态顺序|空集合|空集合|是|

**PASS** · 原始证据第 93 行 [JSONL](evidence/cases.jsonl#L93)

<a id="t7c-06"></a>

### T7c-06　重关看最新版及空档

前置条件　恢复 P06 夹具，甲乙无关系，乙已有关注前内容，接续 T7c-05

1. jia POST /api/me/following/2
2. yi POST /api/works/1/reviews
3. jia GET /api/me/feed

测试输入

```text
jia POST /api/me/following/2
yi POST /api/works/1/reviews {"body":"重关发表"}
jia GET /api/me/feed
```

预期请求结果　HTTP 201 → 201 → 200

实际请求结果　HTTP 201 → 201 → 200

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

**PASS** · 原始证据第 94 行 [JSONL](evidence/cases.jsonl#L94)

<a id="t7c-07"></a>

### T7c-07　删除移除旧内容，重评另计

前置条件　恢复 P06 夹具，甲乙无关系，乙已有关注前内容，接续 T7c-06

1. yi DELETE /api/works/1/ratings/6
2. yi DELETE /api/reviews/4
3. yi POST /api/works/1/ratings
4. jia GET /api/me/feed

测试输入

```text
yi DELETE /api/works/1/ratings/6
yi DELETE /api/reviews/4
yi POST /api/works/1/ratings {"stars":4}
jia GET /api/me/feed
```

预期请求结果　HTTP 200 → 204 → 201 → 200

实际请求结果　HTTP 200 → 204 → 201 → 200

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

**PASS** · 原始证据第 95 行 [JSONL](evidence/cases.jsonl#L95)

<a id="c"></a>

## 08 并发事务

<a id="c-01"></a>

### C-01　双连接并发、第三连接复查

前置条件　恢复 P06 夹具，两个独立事务同写甲 X，初始无票

1. 两个事务同时提交，再由第三连接核对
2. 查询核验

测试输入

```text
甲对 X 同时提交 2 星和 5 星
SELECT stars,publication_seq FROM ratings WHERE user_id=1 AND work_id=1
```

预期请求结果　仅数据库核验，无 HTTP 请求

实际请求结果　仅数据库核验，无 HTTP 请求

按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。

|核验字段|预期输出|实际结果|一致|
|---|---|---|---|
|独立事务连接数|2|2|是|
|成功提交次数|1|1|是|
|失败事务 / 事务 1 / SQLSTATE|23505|23505|是|
|失败事务 / 事务 1 / 约束|ratings_pkey|ratings_pkey|是|
|第三连接查到评分行数|1|1|是|
|存留星级匹配提交者|是|是|是|

**PASS** · 原始证据第 96 行 [JSONL](evidence/cases.jsonl#L96)
