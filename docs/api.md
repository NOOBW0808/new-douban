# 新豆瓣 HTTP 接口

服务提供 33 个业务方法与路径组合，默认地址是 `http://127.0.0.1:8000`。先按[运行说明](../README.md#快速启动)启动。[第 2 节](#2-脚本与路由索引)按调用者和资源列出接口，[返回字段](#3-返回字段与数据来源)解释各对象。想从请求开始，可用内置电影[复跑评分、权限与榜单](#65-用内置电影复跑评分与榜单)。已执行的回归请求与响应见[跨模块日志](testing/evidence/m3_check.txt)和[测试总览](testing/README.md)。

`GET /` 返回网页，`GET /assets/{path}` 和 `HEAD /assets/{path}` 提供静态资源。`GET /health` 能查询数据库的 `works` 表时返回 200 和 `{"status":"ok","database":"postgresql"}`。运行时没有 Swagger UI 或 OpenAPI HTTP 路由。测试直接用应用生成的 OpenAPI 路由表核对接口清单。

## 1. 共同约定

<a name="m2-接入细节"></a>

### 登录与身份

- **公开**允许游客。**登录**要求有效的 `sid` Cookie。**本人**指该条评分或短评的作者，**主人**指片单创建者。操作人从会话取得。路径中出现的用户号是被查询或被关注的对象。
- 先注册，再单独登录。登录成功创建一条有效期 24 小时的会话，并设置本站 Cookie，属性为 `HttpOnly`、`SameSite=Strict`、`Path=/`，HTTPS 下还设 `Secure`。API 客户端需在后续请求中携带 Cookie。退出只删除当前会话并清 Cookie。缺少、过期或已退出的会话返回 401。演示账号登录返回 401 `BAD_CREDENTIALS`，其会话不能用于本人查询和受限写操作。
- 浏览器写请求须与服务同源。服务器核对所带 `Origin`、`Referer` 和 `Sec-Fetch-Site`，无浏览器来源头的本地客户端也可发送写请求。见[身份校验](../app/auth/guards.py)。账号与私有社交接口的成功响应使用 `Cache-Control: no-store`。

<a name="m3-接入细节"></a>

### 请求与响应

- 带正文的操作使用 `Content-Type: application/json` 和 UTF-8 JSON 对象。表中带 `?` 的键可省略，其余列出的键必填。额外或重复的键、意外正文、不支持或重复的单值查询参数返回 422。`tag_id` 可以重复给出。路径与查询参数中的 ID 和发表号为正十进制整数，最大值为 `9223372036854775807`。JSON 中站内 ID 为整数，客户端须无损读取，来源号为字符串。时间按 UTC ISO 8601 输出，日期格式为 `YYYY-MM-DD`。
- 用户名、昵称、片单名与短评去首尾空白后须非空，正文保留段落。用户名另做 NFC 归一化，显示保留大小写，登录和重名检查用 PostgreSQL ICU 小写表达式。密码按原文处理，须为非空字符串。同一主人的片单名去首尾空白后唯一，区分大小写。简介和推荐语可以是空串，不能传 `null`。评分只接受 JSON 整数 1–5。
- 作品列表和榜单用 `limit`（默认 20，范围 1–100）和 `offset`（默认 0，最大值为 `9223372036854775807`）。`Page(T)` 表示 `{items:[T],limit,offset,total}`，其中 `total` 是过滤后、分页前的总数。动态使用[游标](#5-动态与分页d07)。其他数组一次返回全部结果。零条记录或已越过末页时返回空数组。204 无正文。
- 多条查询共用一次读事务的快照。写请求在一笔事务内核对身份、归属和目标，提交成功后才返回成功响应。失败时回滚，序列可能留空号。网络超时后可先读取当前结果，再决定是否重试，尤其是可多次发表的短评。

### 错误响应

```json
{"error":{"code":"INVALID_INPUT","message":"星级须为 1 至 5 的整数","field":"stars"}}
```

程序可按 `code` 分支，`message` 用于显示。无单一相关字段时 `field` 为 `null`。各接口也适用下表中与其身份和输入有关的规则。

| HTTP | code | 条件 |
|---|---|---|
| 401 | `AUTH_REQUIRED` / `BAD_CREDENTIALS` | 无有效会话 / 登录凭据错误，包括演示账号 |
| 403 | `FORBIDDEN` | 不具备所有权、给自己的短评点赞、跨站写入 |
| 404 | `NOT_FOUND` | 路径或目标资源不存在，包括删除评分后提交的旧发表号 |
| 405 | `INVALID_INPUT` | 路径存在但方法不支持 |
| 409 | `USERNAME_TAKEN`、`RATING_EXISTS`、`PLAYLIST_NAME_TAKEN`、`ITEM_EXISTS`、`LIKE_EXISTS`、`FOLLOW_EXISTS` | 重复新增，原记录保留 |
| 422 | `INVALID_INPUT` / `SELF_FOLLOW` | 解析、类型、范围、必填、额外字段或游标错误 / 关注或取关自己 |
| 500 | `INTERNAL_ERROR` | 未预期的内部错误，或详情、榜单、片单项需要的作品缺少完整资料 |
| 503 | `RETRY_LATER` | 序列化失败或死锁，事务已回滚 |

## 2. 脚本与路由索引

### R1 · 数据准备，限本地操作人员

电影来源由本地脚本采集或解析、清洗和导入，见[来源与入库](source.md)。站内导入按站点和条目号定位作品，同摘要核对后复用，新摘要追加版本。HTTP 业务接口只读来源资料，站内互动关联本地 `work_id`。

### R2–R3 · 账号、个人记录与浏览

| 接口 | 身份及输入 | 成功结果 | 特有失败或边界 |
|---|---|---|---|
| `POST /api/users` | 公开，`{username,password,nickname}` | 201 Account | 重名 409 `USERNAME_TAKEN` |
| `POST /api/sessions` | 公开，`{username,password}` | 201 `{account:Account,expires_at}`，设置 Cookie | 错密、未知用户或演示账号 401 `BAD_CREDENTIALS` |
| `GET /api/me` | 登录 | 200 Account | |
| `DELETE /api/sessions/current` | 登录 | 204，删除当前会话 | 原会话再次使用返回 401 |
| `GET /api/me/records` | 登录 | 200 `{statuses:[Status],ratings:[Rating],reviews:[Review],playlists:[Playlist]}` | 按本人查询，各类可独立为空 |
| `GET /api/works` | 公开，可选 `q`、多个 `tag_id`、`limit`、`offset` | 200 Page(Card) | 一部电影只返回一次，未知的合法标签号或无匹配词时返回空页 |
| `GET /api/tags` | 公开 | 200 `{items:[Tag]}`，列出各片当前版本使用的不同标签，按 `name,tag_id` 升序 | |
| `GET /api/works/{work_id}` | 公开 | 200 Detail | 缺片 404。作品缺少完整快照时返回 500 |

### R4–R5 · 标记、评分、短评与榜单

| 接口 | 身份及输入 | 成功结果 | 特有失败或边界 |
|---|---|---|---|
| `PUT /api/works/{work_id}/status` | 登录，`{status}` 取“想看”“在看”或“看过” | 200 Status，切换状态更新时间 | 缺片 404，同值保留更新时间 |
| `POST /api/works/{work_id}/ratings` | 登录，`{stars}` | 201 `{rating:Rating,stats:Stats}` | 缺片 404。已有票 409 `RATING_EXISTS`，应使用改分入口 |
| `PATCH /api/works/{work_id}/ratings/{publication_seq}` | 本人，`{stars}` | 200 `{old_stars,rating:Rating,stats:Stats}` | 非作者 403，缺片或该发表号已失效 404 |
| `DELETE /api/works/{work_id}/ratings/{publication_seq}` | 本人 | 200 `{work_id,publication_seq,stats:Stats}` | 非作者 403，缺片或发表不存在 404。标记和短评仍在 |
| `POST /api/works/{work_id}/reviews` | 登录，`{body}` | 201 Review，每次发表生成独立 ID | 缺片 404，可单独写短评 |
| `PATCH /api/reviews/{review_id}` | 本人，`{body}` | 200 Review，保留已有点赞 | 非作者 403，缺评 404 |
| `DELETE /api/reviews/{review_id}` | 本人 | 204，删除该短评及其点赞 | 非作者 403，缺评或重删 404 |
| `GET /api/works/{work_id}/stats` | 公开 | 200 Stats，零票时五档均为 0 | 缺片 404 |
| `GET /api/rankings` | 公开，可选 `limit`、`offset` | 200 Page(`{work:Card,stats:Stats,rank_no}`) | 零票不上榜，并列跨页保留全榜名次 |

### R6–R8 · 片单、点赞和关注

| 接口 | 身份及输入 | 成功结果 | 特有失败或边界 |
|---|---|---|---|
| `POST /api/playlists` | 登录，`{name,description?}` | 201 Playlist | 本人重名 409 `PLAYLIST_NAME_TAKEN` |
| `GET /api/users/{user_id}/playlists` | 公开，路径用户是查询对象 | 200 `{items:[Playlist]}` | 用户不存在 404，有人无单时返回空数组 |
| `GET /api/playlists/{playlist_id}` | 公开 | 200 `{playlist:Playlist,items:[Item]}` | 缺片单 404，空片单可查 |
| `PATCH /api/playlists/{playlist_id}` | 主人，`{description}` | 200 Playlist，空串可清空简介 | 越权 403，缺片单 404 |
| `POST /api/playlists/{playlist_id}/items` | 主人，`{work_id,recommendation?}` | 201 Item，一次加入一部 | 越权 403，缺片或片单 404，重复加入 409 `ITEM_EXISTS`，原推荐语保留 |
| `PATCH /api/playlists/{playlist_id}/items/{work_id}` | 主人，`{recommendation}` | 200 Item，空串可清空推荐语 | 越权 403，缺片单或条目 404 |
| `DELETE /api/playlists/{playlist_id}/items/{work_id}` | 主人 | 204，移除本片单中的该条目 | 越权 403，缺片单或条目 404 |
| `DELETE /api/playlists/{playlist_id}` | 主人 | 204，删除本片单及其条目 | 越权 403，缺片单 404 |
| `GET /api/reviews/{review_id}/likes` | 公开 | 200 `{review_id,like_count}` | 缺评 404 |
| `POST /api/reviews/{review_id}/likes` | 登录，目标为他人站内短评 | 201 LikeState | 自赞 403，缺评 404，重复 409 `LIKE_EXISTS` |
| `DELETE /api/reviews/{review_id}/likes/me` | 登录 | 200 LikeState，只撤销本人点赞，原本未赞也返回 200 | 缺评 404 |
| `POST /api/me/following/{user_id}` | 登录，目标为他人 | 201 `{followed_id,following:true}` | 缺人 404，重复 409 `FOLLOW_EXISTS`，自关注 422 `SELF_FOLLOW` |
| `DELETE /api/me/following/{user_id}` | 登录，目标为他人 | 200 `{followed_id,following:false}`，未关注也返回 200 | 缺人 404，自取关 422 `SELF_FOLLOW`，反向关系保留 |
| `GET /api/me/following` | 登录 | 200 `{items:[Person]}`，按被关注者 ID 升序 | |
| `GET /api/me/followers` | 登录 | 200 `{items:[Person]}`，按粉丝 ID 升序 | |
| `GET /api/me/feed` | 登录，可选 `limit`（默认 20，范围 1–100）和成对的 `before_at`、`before_seq` | 200 `{items:[Event],next_before}` | 游标不全、格式错误或给定 `offset` 返回 422 |

## 3. 返回字段与数据来源

对象名仅用于描述结构。除列出的派生字段，键均取下列同名列。统计与动态详见第 4、5 节。示例使用的嵌套、分页、提示语和错误均为响应构造，无须增列。

| 对象 | 响应键和读写依据 |
|---|---|
| Account / Person | users 的 user_id、username、nickname、registered_at。公开 Person 只取 user_id、nickname。注册输入 password 生成 users.password_hash。登录 expires_at 读 auth_sessions.expires_at，按 auth_sessions.user_id 关联 users.user_id |
| Card / Tag | Card 为 works.work_id 加当前 source_snapshots.title、year。Tag 为 tags.tag_id、name |
| Detail | Card 全部字段及当前版 summary、version_no、releases、directors、tags，另有 site、subject_id、sources、stats、reviews。site、subject_id 来自 works。stats 为 Stats，reviews 为全部现存站内 Review，按 created_at 降序、review_id 升序 |
| releases / directors / tags | 当前 snapshot_id 内分别依 position 升序，返回 work_releases 的 {release_date,label,kind}、work_directors 的 {name}、work_tags 经 tag_id 关联 tags 的 Tag，各自成数组 |
| sources | 按本片 version_no 升序，每版取 source_snapshots 的 snapshot_id、version_no、url、retrieved_at、time_source、method，附同 snapshot_id 的 reference_rating 和 comments。reference_rating 返回 {value,worst,best}，value 取 source_snapshots.source_rating，量表固定为 2–10。comments 按 source_comments.position 升序取 {source_id,body}，站点和网址由所属作品与版本提供。页面标“豆瓣参考分”“豆瓣示例短评”“作者未提供”，不生成站内 author 或 review_id |
| Status | work_statuses 的 user_id、work_id、status、updated_at，个人页按 updated_at 降序、work_id 升序 |
| Rating | ratings 的 user_id、work_id、stars、publication_seq、created_at、updated_at。old_stars 为锁定时的改前值。个人页按 created_at、publication_seq 均降序 |
| Review | reviews 的 review_id、user_id、work_id、body、publication_seq、created_at、updated_at，另加 users.nickname、users.is_demo 及 like_count。个人页与 Rating 同排序 |
| Playlist / Item | playlists 的 playlist_id、owner_id、name、description、created_at，按 created_at 降序、playlist_id 升序。Item 含 list_items 的 playlist_id、work_id、recommendation 及 work（Card），按 work_id 升序 |
| LikeState | review_id、like_count、liked。按 review_id 独立统计有效 review_likes，缺赞为 0。liked 由本人和目标的组合是否存在得到 |
| 关注结果 | followed_id 取目标用户号，following 表示当前方向的关注关系是否存在 |

**检索与分区（D03、D06）**　以每部影片最大已提交完整 version_no 为准。非空词通过字符数组 GIN 筛选候选，按字面子串复核，并排除存在更高完整版的快照。版号表示本地收录顺序，文件时间只估计保存时间。空词或仅空白不限制。非空词去首尾空白、NFC，英文忽略大小写，按完全相同、前缀、其他位置包含分档，同档按原片名、work_id 升序，空词也按后两项排。百分号、下划线、转义符均按字面。tag_id 去重后为空则不限，非空时最新完整快照必须包含全部所选标签，任一编号未知则返回空集，再与片名条件取交集。先按作品去重再算 total。只按匹配标签筛片，详情保留其全部标签。按版读取全部来源分与示例，不跨版拼接或填补站内统计。

**取关事务**　按当前登录用户与目标编号删除 follows 中的对应行。没有匹配行时返回未关注状态。

**写入边界（D01、D02、D04、D07）**　评分和短评发表、改删先锁作者账号，关注和取关先锁目标账号，多账号按编号升序锁定。数据库在锁内分配共享 activity_seq 和时间。改删评分同时限定本人 user_id、work_id、publication_seq，末项只防误命中另一轮重评，仍按前两项联合判重。短评限定作者与 review_id。编辑仅改 stars 或 body，实际变值时更新 updated_at，原 created_at 与 publication_seq 不变。片单操作先锁片单并核 owner_id，修改时仍限定主人。点赞只查站内 reviews 并校验作者，源短评的复合标识不能充当站内短评键。当前会话、目标和权限在写事务内核验，禁止以先查后无条件写入代替。

<a name="4-p07p09-共用统计d05"></a>

## 4. 评分统计与榜单（D05）

Stats 直接映射普通视图 `work_rating_stats` 的 work_id、rating_count、star_sum、avg_stars、display_stars、star_1、star_2、star_3、star_4、star_5。整数计数，五档依 1 到 5 的键读取，顺序不依赖 JSON 对象遍历。均分和展示分按十进制字符串传递，前者保留数据库 numeric 值，后者四舍五入固定一位，二者仅在零人时为 null，页面显示“暂无评分”。同一作品只聚合当前 ratings，绝不按星值去重。先分别汇总各关系，避免把两标签、三短评和两票连接成 12 票。

榜单仅纳入 rating_count 大于 0 的作品。按精确均分降序，同均分按票数降序，二者相同才并列跳号，组内按作品号升序。相同均分下，5、3、3、1 票的名次依次为 1、2、2、4。用精确排序键和 rank() 先排全榜再分页，仅为当前页读取片名和年份。见[排序精度说明](database-design.md#q4--评分核对和榜单)。4.04 和 4.00 同显 4.0，前者仍在前。

**T6 预期**　单独准备 X，带来源分、两标签和三条短评。Y 固定两票，均分 4 星。每步提交后用另一个连接按明细重算，对照统计、详情、榜单和本人记录。五档相加须等于人数，加权和须等于总星数。此表与下方请求示例相互独立。

| 步骤 | 人数 | 总星数 | 展示均分 | 1 至 5 星人数 | X 与 Y |
|---|---:|---:|---|---|---|
| 初始 | 0 | 0 | null | 0,0,0,0,0 | X 不上榜 |
| 甲 5 | 1 | 5 | 5.0 | 0,0,0,0,1 | X 领先 |
| 乙 3 | 2 | 8 | 4.0 | 0,0,1,0,1 | 并列 |
| 甲改 1 | 2 | 4 | 2.0 | 1,0,1,0,0 | X 落后 |
| 乙删分 | 1 | 1 | 1.0 | 1,0,0,0,0 | X 落后 |
| 甲删分 | 0 | 0 | null | 0,0,0,0,0 | X 不上榜，仍有详情 |

<a name="5-p17-动态与分页d07"></a>

## 5. 动态与分页（D07）

1. 按当前关注关系展示全部未删评分和短评，包含关注前和取关间隔期发表的内容。取关即全部隐藏，重关后恢复最新版。排序键是原始发表时间和发表号，编辑不重排。
2. 通过 follows 关联作者与读者。来源示例、点赞和关注操作不进入动态。
3. Event 包含 kind、publication_seq、user_id、work_id、created_at、updated_at。`kind` 为 `rating` 或 `review`。评分另含 stars，短评另含 review_id、body。
4. 在同一快照按 (created_at, publication_seq) 降序取最近 limit 项，再按同一对键升序显示，无类型优先。多取一项判断是否还有更早页。有则 next_before 返回本批最早项的 {before_at,before_seq}，否则为 null。将这两个值原样编码为下次查询参数，时间使用 UTC，接受 Z 或 +00:00。`+` 须编码为 `%2B`，保留微秒。查询使用严格小于该二元组的条件，较早页插到前面。同刻事件靠发表号分界。游标只传一半、格式不合法或传 offset 返回 422。每次翻页重检身份和可见性，跨页期间发生删除可使下一页缩短，刷新从无游标开始。

### 翻页时各字段覆盖的范围

| 请求 | 完整结果和排序 | 当前页 |
| --- | --- | --- |
| `GET /api/works` | `q` 与全部 `tag_id` 求交集。`total` 计算满足筛选的不同作品数。排序按匹配程度、原片名、`work_id` | 应用 `offset` 和 `limit` 后返回作品。只改变分页参数时，同一数据状态下 `total` 相同。更换搜索词或标签时从 `offset=0` 开始 |
| `GET /api/rankings` | `total` 计算有站内票的作品数。用各片所有现存票计算均分与名次，再按名次和 `work_id` 排序。只接受 `limit` 与 `offset` | 页内 `rank_no` 沿用全榜名次。两部作品并列且分在不同页时，名次相同 |
| `GET /api/me/feed` | 按当前会话和关注关系取可见事件，以发表时间和发表号定位，响应无 `total` | `next_before` 指向更早一批。编辑后的内容仍在原发表位置，取关或删除会改变下一次读取可见的事件 |

作品列表和榜单即使整页为空，`total` 仍按各自完整结果计算。每次请求单独读取数据库快照。翻页期间改分或新增作品等操作可能移动页边界，需要重新对照时从首页读取。

## 6. 连贯请求与响应示例

**6.1 至 6.4 使用示例编号。** 两个虚构会话 A、B 对应甲 1 和乙 2。作品 X 编号 101，片单 7 归甲，来源网址和正文仅作格式演示。示例以应用层请求行、必要请求头、JSON 和响应状态表示，均为同源，省略传输层自动填充的头。

### 6.1 游客查看详情

假定甲关注乙，乙同刻先发短评 12、再评 5 星 13，之后修改短评。甲读过动态后取关。X 只有这条站内评分。

```http
GET /api/works/101 HTTP/1.1
Host: localhost
```

```http
HTTP/1.1 200 OK
Content-Type: application/json

{
  "work_id":101,"title":"演示影片 X","year":2020,"summary":"两位朋友在雨天重逢。","version_no":1,
  "releases":[{"release_date":"2020-04-01","label":"中国大陆","kind":"地区"}],
  "directors":[{"name":"示例导演"}],
  "tags":[{"tag_id":7,"name":"剧情"},{"tag_id":8,"name":"喜剧"}],
  "site":"douban_movie","subject_id":"900101",
  "sources":[{
    "snapshot_id":11,"version_no":1,"url":"https://example.invalid/subject/900101/",
    "retrieved_at":"2026-12-01T00:00:00Z","time_source":"file_mtime_utc","method":"offline",
    "reference_rating":{"value":7.5,"worst":2,"best":10},
    "comments":[{"source_id":"7001","body":"示例来源文字。"}]
  }],
  "stats":{"work_id":101,"rating_count":1,"star_sum":5,"avg_stars":"5.0000000000000000","display_stars":"5.0","star_1":0,"star_2":0,"star_3":0,"star_4":0,"star_5":1},
  "reviews":[{
    "review_id":91,"user_id":2,"work_id":101,"nickname":"乙","is_demo":false,"body":"雨声尤其动人。",
    "publication_seq":12,"created_at":"2026-12-12T10:00:00Z",
    "updated_at":"2026-12-12T10:05:00Z","like_count":0
  }]
}
```

### 6.2 越权、重复新增与合法改分

甲试改乙的发表 13。响应仅表明没有权限。

```http
PATCH /api/works/101/ratings/13 HTTP/1.1
Host: localhost
Cookie: sid=A
Content-Type: application/json

{"stars":1}
```

```http
HTTP/1.1 403 Forbidden
Content-Type: application/json

{"error":{"code":"FORBIDDEN","message":"只能操作自己的评分","field":null}}
```

乙尝试再次新增。

```http
POST /api/works/101/ratings HTTP/1.1
Host: localhost
Cookie: sid=B
Content-Type: application/json

{"stars":1}
```

```http
HTTP/1.1 409 Conflict
Content-Type: application/json

{"error":{"code":"RATING_EXISTS","message":"已评，请点击“改分”修改原评分","field":"work_id"}}
```

两次失败后均用乙的 `GET /api/me/records` 查 X，预期仍仅一条 (2,101,13,5)，发表号 13。另查 `GET /api/works/101/stats` 与 6.1 的 stats 一致。[跨模块测试](../tests/m3_check.py)还通过独立连接检查已提交的记录。

取关空档中，乙再次修改短评文字，并提交以下改分。身份来自 B 的有效会话，13 指定本次发表，旧分从锁定行读取。

```http
PATCH /api/works/101/ratings/13 HTTP/1.1
Host: localhost
Cookie: sid=B
Content-Type: application/json

{"stars":3}
```

```http
HTTP/1.1 200 OK
Content-Type: application/json

{
  "old_stars":5,
  "rating":{"user_id":2,"work_id":101,"stars":3,"publication_seq":13,"created_at":"2026-12-12T10:00:00Z","updated_at":"2026-12-12T10:15:00Z"},
  "stats":{"work_id":101,"rating_count":1,"star_sum":3,"avg_stars":"3.0000000000000000","display_stars":"3.0","star_1":0,"star_2":0,"star_3":1,"star_4":0,"star_5":0}
}
```

### 6.3 甲将 X 加入片单

```http
POST /api/playlists/7/items HTTP/1.1
Host: localhost
Cookie: sid=A
Content-Type: application/json

{"work_id":101,"recommendation":"想和老朋友一起看。"}
```

```http
HTTP/1.1 201 Created
Content-Type: application/json

{"playlist_id":7,"work_id":101,"recommendation":"想和老朋友一起看。","work":{"work_id":101,"title":"演示影片 X","year":2020}}
```

改用另一句推荐语再次加入同一单，预期 409 ITEM_EXISTS。读取片单 7 仍返回原句。甲可将 X 加入另一张自己的片单并独立写推荐语。

### 6.4 甲重新关注后看动态

乙在空档发短评 24。甲重新关注，乙再发短评 31。甲请求 `GET /api/me/feed?limit=2`，首批按先后返回 24、31。下一批使用服务器返回的 next_before 参数，得到 12、13。短评 12 显示最新正文，评分 13 已改为 3 星，原发表时间不变。甲取关后再次请求得到空数组。

**删后重发预期**　乙删分后，甲在关注状态下只看到 12、24、31。重评产生新发表号 32，再次修改或删除旧号 13 返回 404，不影响新票。

### 6.5 用内置电影复跑评分与榜单

在独立副本中按[分步运行](../README.md#分步运行)仅导入内置 40 部电影并启动服务，跳过演示数据。先调 `GET /api/rankings` 确认 `total=0`。用 `GET /api/works?q=霸王别姬` 和 `GET /api/works?q=肖申克` 分别取得作品号，以下记为 `X`、`Y`。查询值按 UTF-8 编码。若使用命令行 HTTP 客户端，可用 `curl.exe --get --data-urlencode "q=霸王别姬" http://127.0.0.1:8000/api/works`。

为甲、乙分别用 `POST /api/users` 注册账号，JSON 包含各自的 `username`、`password` 和 `nickname`，再用 `POST /api/sessions` 传入各自的 `username` 和 `password`。保留两套独立 Cookie，每套用 `GET /api/me` 核对身份。下表用 `X`、`Y` 和 `S` 表示服务端返回的整数，实际请求时替换为对应值。

| 谁发请求 | 请求与响应 | 新请求读回的结果 |
| --- | --- | --- |
| 游客 | `POST /api/works/X/ratings`，传 `{"stars":5}`，返回 401 `AUTH_REQUIRED` | `GET /api/works/X/stats` 仍是 `rating_count=0`、`star_sum=0`、`display_stars=null` |
| 乙 | `PUT /api/works/X/status` 传 `{"status":"看过"}`，返回 200。`POST /api/works/X/reviews` 传 `{"body":"评分复核短评"}`，返回 201。`POST /api/works/X/ratings` 传 `{"stars":5}`，返回 201，记下 `rating.publication_seq` 为 `S` | 乙的 `GET /api/me/records` 各有一项 X 的标记、短评和评分；游客读 X 的统计，得到 `rating_count=1`、`star_sum=5`、`star_5=1` |
| 甲，再由乙 | 甲 `PATCH /api/works/X/ratings/S` 传 `{"stars":1}`，返回 403 `FORBIDDEN`。乙 `POST /api/works/X/ratings` 传相同 JSON，返回 409 `RATING_EXISTS` | 每次失败后，用乙的 `GET /api/me/records` 核对 X 仍只有一票，发表号为 `S`、星级为 5；游客读 X 的统计仍是一张 5 星票 |
| 甲 | `POST /api/works/Y/ratings` 传 `{"stars":5}`，返回 201 | 游客用 `GET /api/rankings?limit=1&offset=0` 和 `offset=1` 逐页读取。两个响应的 `total` 均为 2，两个作品按 `work_id` 升序，各自 `rank_no=1`、`rating_count=1`。`offset=2` 返回 `items=[]`、`total=2` |
| 乙 | `PATCH /api/works/X/ratings/S` 传 `{"stars":3}`，返回 200、`old_stars=5` | X 的统计为 `rating_count=1`、`star_sum=3`、`star_3=1`、`star_5=0`，X 降到第 2 名。乙的评分仍使用 `S` |
| 乙 | `DELETE /api/works/X/ratings/S` 返回 200 | 榜单 `total=1`，只剩 Y。X 的统计回到零票。乙的个人记录仍保留 X 的“看过”和短评 |
| 乙 | 给 X 重新 `POST` 1 星，返回 201。再用旧号 `S` 请求改分，返回 404 `NOT_FOUND` | 个人记录只显示带新发表号的 1 星票，X 的统计为 `rating_count=1`、`star_1=1`。详情的 `sources` 仍保留原参考分和来源短评 |

同一批样本也可核对搜索筛选。先从 `GET /api/tags` 找到“动画”和“科幻”的标签号。用 `GET /api/works?q=人&limit=1` 查得 `total=6`，换到 `offset=1` 仍为 6。加上两个 `tag_id` 后，`total=1`，命中《机器人总动员》。保持筛选并改 `offset=1` 时，`items=[]`、`total=1`。这组请求只读取作品列表，之后再读取榜单和各片统计，结果与本次搜索前一致。

<a name="7-m1-对照项"></a>

## 7. 验收记录

[跨模块日志](testing/evidence/m3_check.txt)记录了 33 个业务接口的成功请求，以及越权、重复、删除重发、同值改分和动态翻页等检查。[逐条用例](testing/test-cases.md)可继续定位输入、预期、实际状态和断言。
