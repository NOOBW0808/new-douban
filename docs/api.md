# 新豆瓣本地接口契约 · M3-v1.0

2026-12-18 · P16 · [现行模型](database-design.md)。演示用户只能通过初始化写入，登录返回 401 BAD_CREDENTIALS，既有会话也无法作为演示身份访问。

[需求与关系](database-design.md)按 R1–R8 编号。服务提供 33 个业务方法与路径组合，另有健康检查、首页与静态资源。[跨模块测试](../tests/m3_check.py)比对这份清单和应用实际挂载的路径。

## 1. 共同约定

- 本地同源，路径均从 `/api` 起，UTF-8 JSON。表中列出的请求体键全部必填，路径和查询参数不放入正文。未列正文的操作不带正文，额外字段或重复的单值参数拒绝。ID、序号为正 bigint 范围的十进制整数，JSON 中为整数，客户端按整数无损读取。来源号始终为字符串。时间输出 UTC ISO 8601，保留原有微秒精度，日期用 YYYY-MM-DD。
- 用户输入的名称、昵称和正文去首尾空白后非空，正文保留段落。片单简介和推荐语在创建时可省略，保存时去首尾空白，留空记作空串，拒绝 null。用户名去首尾空白后做 NFC，保留原始大小写。注册、登录和升级预检统一使用 PostgreSQL 的 `lower(username COLLATE "und-x-icu")`。片单名只去首尾空白并区分大小写，同一创建者不能重名，不同创建者可以重名。密码必须是非空字符串，按原文验证。星值严格校验原始 JSON 整数，拒绝布尔、字符串、浮点、空值和越界。服务端生成主键、时间、各序号和派生统计，客户端只能指定现有目标或提供条件，不能指定操作人。查询参数绑定，文本按普通文本渲染。
- **公开**允许游客。**登录**由 P08 的 `require_user(request)` 从 Cookie `sid` 取随机令牌，按 SHA-256 摘要匹配 `auth_sessions.token_hash`，要求 `expires_at` 晚于数据库当前时刻，关联 `users` 得到本人资料 Account。私有查询和写入均用该 `user_id`，过期、已退出或缺少会话均返回 401。公开读不依赖登录。登录设仅本站的 HttpOnly、SameSite=Strict、Path=/ 会话 Cookie，退出使之过期。浏览器写请求校验同源，跨站拒绝。密码、摘要和令牌不进入业务 JSON 或日志。
- 读请求用一致数据库快照。一个写请求一笔事务，核对身份、归属、目标、写入及读取响应值后提交，提交成功再发成功响应。失败整笔回滚，序列可以留空号。唯一键裁决并发重复，按实际失败的约束映射错误。不得将未知数据库错误都报成重复。并发冲突已确认回滚时可重读再操作，网络超时先确认当前结果，不能自动重放创建短评、片单等允许多次创建的请求。
- 列表与榜单可选 `limit`（默认 20，1–100）、`offset`（默认 0，非负整数，作品列表与榜单上限为 9223372036854775807），返回 `{items,limit,offset,total}`，total 为过滤后分页前总数。空页 `items=[]`，无匹配时 total 为 0。动态改用第 5 节游标。其余集合一次返回完整数组，空数组合法，存在的空对象集合返回 200。没有对应单个资源则 404。204 无正文。
- 下表中花括号表示对象，`[T]` 表示 T 的数组，`Page（T）` 表示上述分页对象。所有错误统一为 `{"error":{"code":"INVALID_INPUT","message":"星级须为 1 至 5 的整数","field":"stars"}}`。code 稳定，message 供展示，无单一字段时 field 为 null。

| HTTP | code | 适用条件 |
|---|---|---|
| 401 | AUTH_REQUIRED / BAD_CREDENTIALS | 受限操作无有效会话 / 登录凭据错误，账号不存在与错密不区分 |
| 403 | FORBIDDEN | 非所有者、给自己点赞、跨站写入 |
| 404 | NOT_FOUND | 作品、用户、片单、站内短评或指定发表不存在，含删后重评时的旧发表号 |
| 409 | USERNAME_TAKEN / RATING_EXISTS / ITEM_EXISTS / LIKE_EXISTS / FOLLOW_EXISTS | 对应重复新增，原行不变 |
| 422 | INVALID_INPUT / SELF_FOLLOW | 解析、类型、范围、必填、额外字段、游标不合法 / 自关注 |
| 500 / 503 | INTERNAL_ERROR / RETRY_LATER | 未预期错误 / 已回滚的暂时性事务冲突，均不回传 SQL、内部堆栈或敏感值 |

### M2 接入细节

- 注册、登录使用 application/json。注册成功不创建会话。会话以数据库时钟计 24 小时，HTTPS 下 Cookie 增加 Secure。退出不带正文，直接按有效摘要删除。令牌失效立即拒绝，当前未定时清理过期行。
- 受限业务在调用方的 transaction 内同步调用 app.auth.require_user(request)，返回四字段 Account，内部使用 request.state.db。受限写同时检查同源。公开写调用 app.auth.require_same_origin(request)。直连时按协议、主机、有效端口校验 Origin 和 Referer，如有 Sec-Fetch-Site 须为 same-origin。无浏览器来源头的本地测试客户端可用，边界见[身份校验](../app/auth/guards.py)。
- 作品须有来源分且日期、导演、类型、示例四组均非空、位置从 1 连续。检索先取各片最大完整版本号，详情来源按完整版本分组。编号不存在返回 404。若作品存在却没有完整版本，列表跳过，详情按数据异常返回 500，排查导入。该异常分支为代码约定，未单独实测。

### M3 接入细节

- 注册、登录及有正文的业务写入均用 application/json。内容改删用本人身份和路径中的目标编号。评分改删须传原 publication_seq。点赞仅接受站内 review_id，来源短评编号与它没有映射。
- 当前关注列表与历史动态分开读取。受限社交成功响应带 Cache-Control no-store。使用响应中的 UTC 游标原值，支持 Z 或 +00:00，保留微秒。查询字符串中的加号应编码为 %2B。
- 片单和榜单共用完整版本的作品卡。已有项异常缺少完整版本时按内部数据错误返回 500，该损坏数据分支未专项测试。

## 2. 脚本与路由索引

表中写明专有错误和验收场景，另统一适用第 1 节。依赖列和返回对象详见第 3 节。P06 提供 PostgreSQL 连接、错误格式和路由挂载，P07–P11 已实现下列业务入口。运行期只访问 PostgreSQL。

### R1 · 数据准备，限本地操作人员

| 子项 | 模块与入口 | 输入与去向 | 输出、失败及验收 |
|---|---|---|---|
| R1.1 | P01 `scripts/collect.py` 的 save、inspect | 已合法保存的 HTML、原网址和带时区保存时间或文件时间依据 → `data/raw/<编号>/page.html` 与 `source.json` | T1 核对原件、来源号、摘要、字节数。此次为离线解析，在线 302 已停止，禁止重试，不称为抓取成功 |
| R1.2 | P01 inspect 与 P02 `scripts/clean.py` | 归档对 → 七类字段，按来源键去重，多导演、日期、类型、来源分与示例短评保留 | T1 对照 `data/clean/movies.json` 和 `exceptions.json`，缺项或摘要不符查异常，不编造评分明细 |
| R1.3 | P06 `scripts/import_data.py` | 清洗全集 → works、source_snapshots 和第 3 节来源子项，一批一事务 | T1 首批预期 40 片、40 快照、75 日期、50 署名关联、104 类型关联、40 原分、200 示例短评。重放不增行，逐条缺失或冲突则整批回滚并报来源键和差异 |

P06 按 `(site,subject_id)` 定位并锁定作品，同摘要复用并核对全部清洗值，新摘要追加版号。按[字段字典](database-design.md)核对 bytes → byte_count、rating.source → locator、评论 text → body、每条评论的站点和网址、位置连续性、必需子项及量表。导演无可靠跨片身份时按新快照的署名位置分配暂定身份。来源数据无 HTTP 改删入口，站内内容始终关联本地 work_id。

### R2–R3 · 账号、个人记录与浏览

| 子项 | 模块与入口 | 权限与输入 | 成功结果和依赖 | 失败或边界用例 |
|---|---|---|---|---|
| R2.1 | P08 auth · `POST /api/users` | 公开，{username,password,nickname} | 201 Account，users 只存带盐慢哈希，注册后另登录 | T2/T5 重名 409，缺项 422 |
| R2.2 | P08 auth · `POST /api/sessions`、`GET /api/me` | 公开登录 {username,password}，查本人需登录 | 登录 201 {account:Account,expires_at} 并设 sid，users 核验后新增 auth_sessions。查本人 200 Account | T2 错密 401，不发新令牌。再次登录独立建会话 |
| R2.3 | P08 auth · `DELETE /api/sessions/current` | 登录 | 204，仅按摘要删除当前 auth_sessions 并清 Cookie | T2 原令牌重试或写入 401，仍可公开读，其他会话有效 |
| R2.4 | P11 social · `GET /api/me/records` | 登录，不接收用户号 | 200 {statuses:[Status],ratings:[Rating],reviews:[Review],playlists:[Playlist]}，分别按 user_id、owner_id 取现存记录 | T2 同片他人的记录不混入，空类为 [] |
| R3.1 | P07 catalog · `GET /api/works` | 公开，可分页 | 200 Page（Card），works 关联每片末版 | T3 登录和游客同集，每片一次 |
| R3.2 | P07 catalog · `GET /api/works?q=比尔` | 公开，可选 q 字符串，可分页 | 200 Page（Card），匹配 source_snapshots.title | T3 无结果空页，% 和 _ 只匹配原字符 |
| R3.3 | P07 catalog · `GET /api/works?tag_id=7&tag_id=8`、`GET /api/tags` | 公开，可重复给 tag_id，作品可带 q 和分页 | 200 Page（Card），最新完整快照必须包含全部所选类型。标签入口返回 200 {items:[Tag]}，当前版本用到的不同标签按 name、tag_id 升序 | T3 同片多标签不重列，不存在的合法编号无命中 |
| R3.4 | P07 catalog · `GET /api/works/{work_id}` | 公开 | 200 Detail，完整快照资料、分版示例、work_rating_stats 与全部站内 Review | T3/T6 无评分仍展示，缺片 404，来源及其他影片短评不混入站内列表 |

### R4–R5 · 标记、评分、短评与榜单

| 子项 | 模块与入口 | 权限与输入 | 成功结果和依赖 | 失败或边界用例 |
|---|---|---|---|---|
| R4.1 | P09 ratings · `POST /api/works/{work_id}/ratings` | 登录，{stars} | 201 {rating:Rating,stats:Stats}，ratings 按用户和作品新增 | T4/T5 重复 409 不改旧值，换人或换片合法 |
| R4.2 | P09 ratings · 同 R4.1 POST 与 R4.4 PATCH | 登录，stars 为 1–5 整数 | 成功随对应入口，写 ratings.stars | T4/T5 拒绝 0、6、3.5、true、"4"、null、缺项，422 且不改行 |
| R4.3 | P09 ratings · `PUT /api/works/{work_id}/status` | 登录，{status} 仅想看、在看、看过 | 200 Status，work_statuses 首次新增、切换更新时间，同值保持 | T4 只标记不评分，游客 401 |
| R4.4 | P09 ratings · `PATCH /api/works/{work_id}/ratings/{publication_seq}` | 本人，{stars} | 200 {old_stars,rating:Rating,stats:Stats}，变值才归档 rating_history | T4/T6 非作者 403，旧发表失效 404 |
| R4.5 | P09 ratings · `DELETE /api/works/{work_id}/ratings/{publication_seq}` | 本人 | 200 {work_id,publication_seq,stats:Stats}，清 ratings 及对应历史 | T4/T6 不删标记、短评、赞，重删 404，越权 403 |
| R4.6 | P09 ratings · `POST /api/works/{work_id}/reviews` | 登录，{body} | 201 Review，新增 reviews | T4 可只写短评，重复发表产生不同 review_id |
| R4.7 | P09 ratings · `PATCH /api/reviews/{review_id}` | 本人，{body} | 200 Review，变值才归档 review_history，保留赞 | T4 越权 403，空正文 422 |
| R4.8 | P09 ratings · `DELETE /api/reviews/{review_id}` | 本人 | 204，清 reviews、对应历史及 review_likes | T4 其他短评与评分不变，越权 403，重删 404 |
| R5.1 | P09 ratings · `GET /api/rankings` | 公开，可分页 | 200 Page（{work:Card,stats:Stats,rank_no}），按 work_rating_stats 排名 | T6 零人不上榜，跨页并列仍同名次 |
| R5.2 | P09 ratings · `GET /api/works/{work_id}/stats` | 公开 | 200 Stats，work_rating_stats 只聚合当前 ratings | T6 两人各 4 星，人数 2，均分 4.0，缺片 404 |
| R5.3 | P09 ratings · 同 R5.2 GET | 公开 | Stats 的 star_1 至 star_5，按档读取同一视图 | T6 无票档补 0，两人同星计两票 |
| R5.4 | P09 ratings · R4.1、R4.4、R4.5 写后复查 R5.2 GET | 写需登录，读公开，无额外刷新入口 | 写响应含同事务 Stats，提交后详情、统计、榜单均按当前票数读取 | T6 六步见第 4 节，回滚不改变统计 |

### R6–R8 · 片单、点赞和关注

| 子项 | 模块与入口 | 权限与输入 | 成功结果和依赖 | 失败或边界用例 |
|---|---|---|---|---|
| R6.1 | P10 community · `POST /api/playlists` | 登录，{name,description?} | 201 Playlist，playlists.owner_id 为本人 | T7a 空单可查，同一主人重名返回 409 PLAYLIST_NAME_TAKEN |
| R6.1 | P16 · `PATCH /api/playlists/{playlist_id}` | 主人，仅 {description} | 200 Playlist，空串清空 | 未登录 401，越权 403，缺字段 422 |
| R6.2 | P16 · `PATCH /api/playlists/{playlist_id}/items/{work_id}` | 主人，仅 {recommendation} | 200 Item，空串清空 | 越权 403，条目不存在 404 |
| R6.2 | P10 community · `POST /api/playlists/{playlist_id}/items` | 主人，{work_id,recommendation?} | 201 Item，list_items 一次加一片，多片分次提交 | T7a/T5 重复 409 提示“已在片单中”，原推荐语不变，跨单不同推荐语，越权 403 |
| R6.3 | P10 community · `DELETE /api/playlists/{playlist_id}/items/{work_id}` | 主人 | 204，按组合键删 list_items 一行 | T7a 重删 404，保留其他项及影片，越权 403 |
| R6.4 | P10 community · `DELETE /api/playlists/{playlist_id}` | 主人 | 204，删 playlists 及本单 list_items | T7a 重删 404，越权 403，保留其他片单和全部作品 |
| R6.5 | P10 community · `GET /api/users/{user_id}/playlists`、`GET /api/playlists/{playlist_id}` | 公开，路径用户仅为检索对象 | 200 {items:[Playlist]} 或 {playlist:Playlist,items:[Item]}，playlists 与 list_items、各片 Card | T7a 有人无单或有单无片返回 []，用户或片单不存在 404 |
| R7.1 | P10 community · `POST /api/reviews/{review_id}/likes` | 登录，目标限他人站内短评 | 201 LikeState，reviews 核作者，review_likes 写本人和目标 | T7b/T5 自赞 403，重复 409，多人可赞，来源示例无此操作 |
| R7.2 | P10 community · `DELETE /api/reviews/{review_id}/likes/me` | 登录 | 200 LikeState，只删本人 review_likes | T7b 目标在而无本人赞时仍 200，目标已删 404，保留他人赞 |
| R7.3 | P10 community · `GET /api/reviews/{review_id}/likes` | 公开 | 200 {review_id,like_count}，按 review_likes.review_id 计数，与 P07 Review 一致 | T7b 初始、赞、重复赞、撤赞依次 0、1、1、0，缺评 404 |
| R8.1 | P11 social · `POST /api/me/following/{user_id}` | 登录，路径为目标 | 201 {followed_id,following:true}，follow_periods 新开一段 | T5/T7c 同向重复 409，互关独立，目标不存在 404 |
| R8.2 | P11 social · 同 R8.1 POST | 登录，目标不得为本人 | 不同人按 R8.1 处理，核 follower_id 与 followed_id | T5/T7c 自关注 422，不留时段 |
| R8.3 | P11 social · `DELETE /api/me/following/{user_id}` | 登录，目标限他人 | 200 {followed_id,following:false}，仅关闭自己发出的开放段 | T7c 无开放段仍 200，无额外变更，反向保留，自指 422，缺人 404 |
| R8.4 | P11 social · `GET /api/me/following`、`GET /api/me/followers` | 登录 | 200 {items:[Person]}，仅取 end_seq 为空的行，分别筛 follower_id、followed_id 后取对端，按对端 user_id 升序 | T7c 甲关注乙则甲关注中有乙、乙粉丝中有甲，反向不自动出现 |
| R8.5 | P11 social · `GET /api/me/feed` | 登录，可选 limit 与成对的 before_at、before_seq | 200 {items:[Event],next_before}，开放关注关系关联全部现存评分和短评，见第 5 节 | T7c 从未关注返回空，取关全部隐藏，重关后含空档内容，删除即移除 |

## 3. 返回字段与数据来源

对象名仅用于描述结构。除列出的派生字段，键均取下列同名列。统计与动态详见第 4、5 节。示例使用的嵌套、分页、提示语和错误均为响应构造，无须增列。

| 对象 | 响应键和读写依据 |
|---|---|
| Account / Person | users 的 user_id、username、nickname、registered_at。公开 Person 只取 user_id、nickname。注册输入 password 生成 users.password_hash。登录 expires_at 读 auth_sessions.expires_at，按 auth_sessions.user_id 关联 users.user_id |
| Card / Tag | Card 为 works.work_id 加当前 source_snapshots.title、year。Tag 为 tags.tag_id、name |
| Detail | Card 全部字段及当前版 summary、version_no、releases、directors、tags，另有 site、subject_id、sources、stats、reviews。site、subject_id 来自 works。stats 为 Stats，reviews 为全部现存站内 Review，按 created_at 降序、review_id 升序 |
| releases / directors / tags | 当前 snapshot_id 内分别依 position 升序，返回 work_releases 的 {release_date,label,kind}、work_directors 经 director_id 关联 directors 的 {director_id,name}、work_tags 经 tag_id 关联 tags 的 Tag，各自成数组 |
| sources | 按本片 version_no 升序，每版取 source_snapshots 的 snapshot_id、version_no、url、retrieved_at、time_source、method，附同 snapshot_id 的 reference_rating 和 comments。reference_rating 取 source_ratings 的 {value,worst,best}。comments 按 source_comments.position 升序取 {source_id,body}，站点和网址由所属作品与版本提供。页面标“豆瓣参考分”“豆瓣示例短评”“作者未提供”，不生成站内 author 或 review_id |
| Status | work_statuses 的 user_id、work_id、status、updated_at，个人页按 updated_at 降序、work_id 升序 |
| Rating | ratings 的 user_id、work_id、stars、publication_seq、created_at、version_seq、updated_at。old_stars 为锁定时的改前值。个人页按 created_at、publication_seq 均降序 |
| Review | reviews 的 review_id、user_id、work_id、body、publication_seq、created_at、version_seq、updated_at，另加 users.nickname、users.is_demo 及 like_count。个人页与 Rating 同排序 |
| Playlist / Item | playlists 的 playlist_id、owner_id、name、description、created_at，按 created_at 降序、playlist_id 升序。Item 含 list_items 的 playlist_id、work_id、recommendation 及 work（Card），按 work_id 升序 |
| LikeState | review_id、like_count、liked。按 review_id 独立统计有效 review_likes，缺赞为 0。liked 由本人和目标的组合是否存在得到 |
| 关注结果 | followed_id 取目标用户号，following 表示当前方向是否存在开放段。响应不含他人的关注段或任意历史入口 |

**检索与分区（D03、D06）**　按 work_id 先取最大已提交完整 version_no 的快照，再做检索、筛选和分页。版号表示本地收录顺序，文件时间只估计保存时间。空词或仅空白不限制。非空词去首尾空白、NFC，英文忽略大小写，按完全相同、前缀、其他位置包含分档，同档按原片名、work_id 升序，空词也按后两项排。百分号、下划线、转义符均按字面。tag_id 去重后为空则不限，非空时最新完整快照必须包含全部所选标签，任一编号未知则返回空集，再与片名条件取交集。先按作品去重再算 total。只按匹配标签筛片，详情保留其全部标签。按版读取全部来源分与示例，不跨版拼接或填补站内统计。

**P05E 的事务约定**　动态查询使用已认证读者，运行服务可读两张历史表，禁止直接写历史。账号锁在同一事务内先于业务写入取得，持有至提交或回滚，详见[数据库设计末节](database-design.md)。仅 `DELETE /api/me/following/{user_id}` 可执行 `UPDATE follow_periods SET end_seq = DEFAULT WHERE follower_id = $1 AND followed_id = $2 AND end_seq IS NULL`。参数分别为当前用户和目标。开放段赋 NULL 也会闭段，禁止其他操作回写该列。零行时沿用原接口约定。

**写入边界（D01、D02、D04、D07）**　评分和短评发表、改删先锁作者账号，关注和取关先锁目标账号，多账号按编号升序锁定。数据库在锁内分配共享 activity_seq 和时间。改删评分同时限定本人 user_id、work_id、publication_seq，末项只防误命中另一轮重评，仍按前两项联合判重。短评限定作者与 review_id。编辑仅改 stars 或 body，实际变值在同一事务归档旧版，原 created_at 与 publication_seq 不变。删内容同时清其历史。片单操作先锁片单并核 owner_id，修改时仍限定主人。点赞只查站内 reviews 并校验作者，源短评的复合标识不能充当站内短评键。当前会话、目标和权限在写事务内核验，禁止以先查后无条件写入代替。

## 4. P07、P09 共用统计（D05）

Stats 直接映射普通视图 `work_rating_stats` 的 work_id、rating_count、star_sum、avg_stars、display_stars、star_1、star_2、star_3、star_4、star_5。整数计数，五档依 1 到 5 的键读取，顺序不依赖 JSON 对象遍历。均分和展示分按十进制字符串传递，前者保留数据库 numeric 值，后者四舍五入固定一位，二者仅在零人时为 null，页面显示“暂无评分”。同一作品只聚合当前 ratings，绝不按星值去重。先分别汇总各关系，避免把两标签、三短评和两票连接成 12 票。

榜单仅纳入 rating_count 大于 0 的作品。按精确均分降序，同均分按票数降序，二者相同才并列跳号，组内按作品号升序。相同均分下，5、3、3、1 票的名次依次为 1、2、2、4。比较使用 numeric 交叉乘积，先排全榜再分页。4.04 和 4.00 同显 4.0，前者仍在前。

**T6 预期**　单独准备 X，带来源分、两标签和三条短评。Y 固定两票，均分 4 星。每步提交后用另一个连接按明细重算，对照统计、详情、榜单和本人记录。五档相加须等于人数，加权和须等于总星数。此表与下方请求示例相互独立。

| 步骤 | 人数 | 总星数 | 展示均分 | 1 至 5 星人数 | X 与 Y |
|---|---:|---:|---|---|---|
| 初始 | 0 | 0 | null | 0,0,0,0,0 | X 不上榜 |
| 甲 5 | 1 | 5 | 5.0 | 0,0,0,0,1 | X 领先 |
| 乙 3 | 2 | 8 | 4.0 | 0,0,1,0,1 | 并列 |
| 甲改 1 | 2 | 4 | 2.0 | 1,0,1,0,0 | X 落后 |
| 乙删分 | 1 | 1 | 1.0 | 1,0,0,0,0 | X 落后 |
| 甲删分 | 0 | 0 | null | 0,0,0,0,0 | X 不上榜，仍有详情 |

## 5. P16 动态与分页（D07）

1. P16 按当前关注关系展示全部未删评分和短评，包含关注前和取关间隔期发表的内容。取关即全部隐藏，重关后恢复最新版。排序键是原始发表时间和发表号，编辑不重排。
2. 用户和作者间只连接 end_seq IS NULL 的开放段，不联查历史版本。来源示例、点赞和关注操作不进入动态。
3. Event 包含 kind、publication_seq、user_id、work_id、created_at、version_seq、updated_at。评分另含 stars，短评另含 review_id、body。
4. 在同一快照按 (created_at, publication_seq) 降序取最近 limit 项，再按同一对键升序显示，无类型优先。多取一项判断是否还有更早页。有则 next_before 返回本批最早项的 {before_at,before_seq}，否则为 null。将这两个值原样编码为下次查询参数，使用严格小于该二元组的条件，较早页插到前面。同刻事件靠发表号分界。游标只传一半、格式不合法或传 offset 返回 422。每次翻页重检身份和可见性，跨页期间发生删除可使下一页缩短，刷新从无游标开始。

## 6. 连贯请求与响应示例

**以下均为假设，未执行。** 两个虚构会话 A、B 对应甲 1 和乙 2。作品 X 编号 101，片单 7 归甲，来源网址和正文仅作格式演示。示例以应用层请求行、必要请求头、JSON 和响应状态表示，均为同源，省略传输层自动填充的头。

### 6.1 游客查看详情

假定甲在序号 10 关注乙，乙同刻先发短评 12、再评 5 星 13，序号 17 修改短评，甲在 20 取关。X 只有这条站内评分。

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
  "directors":[{"director_id":6,"name":"示例导演"}],
  "tags":[{"tag_id":7,"name":"剧情"},{"tag_id":8,"name":"喜剧"}],
  "site":"douban_movie","subject_id":"900101",
  "sources":[{
    "snapshot_id":11,"version_no":1,"url":"https://example.invalid/subject/900101/",
    "retrieved_at":"2026-12-01T00:00:00Z","time_source":"file_mtime_utc","method":"offline",
    "reference_rating":{"value":7.5,"worst":2,"best":10},
    "comments":[{"source_id":"7001","body":"示例来源文字。"}]
  }],
  "stats":{"work_id":101,"rating_count":1,"star_sum":5,"avg_stars":"5.0","display_stars":"5.0","star_1":0,"star_2":0,"star_3":0,"star_4":0,"star_5":1},
  "reviews":[{
    "review_id":91,"user_id":2,"work_id":101,"nickname":"乙","body":"雨声尤其动人。",
    "publication_seq":12,"created_at":"2026-12-12T10:00:00Z","version_seq":17,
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

{"error":{"code":"FORBIDDEN","message":"只能修改自己的评分","field":null}}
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

{"error":{"code":"RATING_EXISTS","message":"已有评分，请修改原评分","field":"work_id"}}
```

两次失败后均用乙的 `GET /api/me/records` 查 X，预期仍仅一条 (2,101,13,5)，版本号 13。另查 `GET /api/works/101/stats` 与 6.1 的 stats 一致。T4/T5 还应直接查当前及历史行，确认未新增版本。

取关空档中，乙先在序号 22 修改短评文字，再提交以下改分。身份来自 B 的有效会话，13 指定本次发表，旧分从锁定行读取。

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
  "rating":{"user_id":2,"work_id":101,"stars":3,"publication_seq":13,"created_at":"2026-12-12T10:00:00Z","version_seq":23,"updated_at":"2026-12-12T10:15:00Z"},
  "stats":{"work_id":101,"rating_count":1,"star_sum":3,"avg_stars":"3.0","display_stars":"3.0","star_1":0,"star_2":0,"star_3":1,"star_4":0,"star_5":0}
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

乙在空档发短评 24。甲在 30 重新关注，乙再发短评 31。甲请求 `GET /api/me/feed?limit=2`，首批按先后返回 24、31。下一批使用服务器返回的 next_before 参数，得到 12、13。短评 12 是版本 22，评分 13 已改为 3 星，原发表时间不变。甲取关后再次请求得到空数组。

**删后重发预期**　乙删分后，甲在关注状态下只看到 12、24、31。重评产生新发表号 32，再次修改或删除旧号 13 返回 404，不影响新票。

## 7. M1 对照项

核对视图列、版本归档、共享序号、关闭开放段的实际写法和删除规则。P06 接入公共配置，M2 已核实 P08 会话与公开浏览，M3 已跨模块实测失效会话、越权、T6 各步和 T7 的跨段动态。各阶段以实际输出另行记录。
