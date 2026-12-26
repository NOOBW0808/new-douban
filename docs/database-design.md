# 新豆瓣电影社区 PostgreSQL 数据库设计

新豆瓣使用 PostgreSQL 保存 40 部初始电影的来源资料和站内互动。当前结构有 16 张表、74 个字段、20 条外键和 1 个普通评分统计视图。建库、授权及旧库迁移见 [db 目录操作说明](../db/README.md)。

## 作业第四部分的四个问题

| 问题 | 新豆瓣的做法 | 查阅 |
|---|---|---|
| 为什么这样拆表？ | `works` 保留稳定的作品身份，导入内容变化的来源页时另存一版，站内记录继续指向同一作品。观看状态、评分和短评可以独立提交，同一用户对同一作品可以保留一票并发表多条短评。 | [业务实体](#一业务实体与数据范围)、[拆表实例](#三关系模式与拆表理由) |
| 一对多、多对多如何表达？ | 作品到快照、片单到成员是一对多，由子表外键指向父表。快照与标签、片单与作品通过关联表表达多对多。关注是用户之间有方向的多对多，关系表两端都引用用户。 | [完整 ER 图与标识](#二表间关系与标识)、[逐表字段字典](#四逐表字段字典) |
| 用了哪些约束和索引，各解决什么问题？ | `NOT NULL` 要求必填，外键保证引用存在。表达式唯一索引禁止仅大小写不同的用户名，联合主键阻止重复评分、点赞和关注，`CHECK` 限制星级为 1–5 的整数。片名字符 GIN 索引筛候选，标签与粉丝索引支持反查，作者和时间的联合索引支持按人读取近期内容。 | [写入、约束与删除](#五完整性写入和删除)、[索引清单](#六查询与索引)、[角色权限](#九数据库角色与访问权限) |
| 平均分与评分人数如何保持一致？ | 普通视图 `work_rating_stats` 按作品聚合当前 `ratings`，用总星数除以票数得均分，并计算五档人数。作品表没有预存均分或人数，增改删票后重新读取即可看到当前统计。零票作品仍有统计行，人数为 0、均分为 NULL。 | [统计视图与增改删实例](#七统计与一致性)、[核心 SQL](#八核心-sql-示例) |

[数据库专项复核](database-verification.md)按用例列出预期与证据。[查询执行计划](query-plans.md)说明检索、评分聚合和榜单在不同数据范围下的访问方式。

## 一、业务实体与数据范围

系统只收录电影。以《杀死比尔》为例，豆瓣条目号为 `1291580`。本次采集的页面上有片名、导演、两条发行记录、三个类型、8.4 分的豆瓣评分和五条短评。用户在本站把它加入片单、打 4 星、写短评时，都要能找到同一部电影。以后再次采集，即使页面上的评分和短评有变化，用户原先的片单和评分也应当保留。

同一条目重复导入时，`works.work_id` 保持不变。收到新的页面摘要时，`source_snapshots` 及其关联表追加一版。站内标记、评分、短评和片单成员均引用 `works.work_id`。详情的基本资料取最新完整版本，豆瓣评分和来源短评按版本展示，站内统计读取用户当前的评分记录。

| 读写操作 | 表 | 每次操作的范围 |
|---|---|---|
| 登录与退出 | `users`、`auth_sessions` | 登录从一个用户名找到账号并新增会话。退出按当前会话删除一行 |
| 导入资料与读取详情 | `works`、`source_snapshots`、`work_releases`、`work_directors`、`source_comments` | 导入按来源条目定位作品，整批提交。详情选定一个完整快照，再按序读取这一版的各组资料 |
| 按类型浏览 | `tags`、`work_tags` | 详情按快照号读类型，列表按类型号反查快照，并核对所选类型与当前版本 |
| 保存一项互动或查询个人记录 | `work_statuses`、`ratings`、`reviews` | 写入范围为一项状态、一票或一条短评。个人记录按作者跨作品读取，详情按作品跨作者读取 |
| 读取作品统计与首页榜单 | `ratings`、`work_rating_stats` | 详情只需返回目标作品的统计，榜单先对参评作品排名再分页 |
| 维护片单与推荐语 | `playlists`、`list_items` | 建片单时只写片单，推荐语随一次入选关系写入。读片单时以片单为起点，允许零个成员 |
| 读短评赞数、粉丝与动态 | `review_likes`、`follows`、`ratings`、`reviews` | 赞数按短评汇总，粉丝按被关注者反查，动态沿当前关注方向读取作者内容 |

### 初始数据

[清洗文件](../data/clean/movies.json)来自 2026 年 12 月 17 日在浏览器中保存的 40 份豆瓣电影公开详情页。最初的在线请求收到 HTTP 302 后停止，实际样本由本地 HTML 解析得到。保存时间取文件修改时间的 UTC 值，只能作为估计。采集和清洗过程见[数据来源说明](source.md)。

首次导入得到 40 部作品、40 版来源资料、75 条发行记录、50 条导演署名、18 个类型、104 条类型关联和 200 条来源短评。每版资料包含一个来源评分。下面两部电影说明了发行顺序、导演署名和类型的存储方式。

| 豆瓣条目 | 片名与年份 | 发行记录，按来源顺序 | 导演署名 | 类型 | 来源评分及短评数 |
|---|---|---|---|---|---|
| `1291580` | 杀死比尔 Kill Bill: Vol. 1，2003 | 09-29 好莱坞首映、10-10 美国 | 昆汀·塔伦蒂诺 | 动作、惊悚、犯罪 | 8.4 分，5 条 |
| `25793398` | 海洋奇缘 Moana，2016 | 11-25 中国大陆、11-23 美国 | 罗恩·克莱蒙兹、约翰·马斯克、唐·霍尔、克里斯·威廉姆斯 | 动画、歌舞、奇幻、冒险 | 7.5 分，5 条 |

《海洋奇缘》的美国发行日期早于中国大陆，但排在页面的第二位。按日期排序会改变原来的展示顺序，因此发行日期和页面序位分别保存。四位导演也各占一行，同一版内通过 `position` 确定署名顺序。

## 二、表间关系与标识

[查看完整 ER 矢量图](diagrams/er.svg) · [逐表字段字典](#四逐表字段字典) · [需求和用例对照](#附录需求和用例对照)

![新豆瓣 ER 图。上方是作品来源资料，中间是站内记录，下方是账号和用户关系](diagrams/er.png)

PK、FK、UK 分别表示主键、外键和唯一键。图中列出全部主外键和部分唯一键。每条外键的子表列均为必填，子行只能指向一个父行，父行可被零到多行引用。蓝灰色的 17 条外键采用 `ON DELETE RESTRICT`，紫色的 3 条采用 `ON DELETE CASCADE`。

以 `source_snapshots` 和 `work_tags` 为例，外键保证每条类型关联都能找到所属快照，但允许某个快照暂时没有类型。导入程序在提交前还要检查每版资料至少有一个类型。图中的基数只表示外键允许的范围，完整版本的判定见[第五节](#五完整性写入和删除)。

### 标识的适用范围

| 标识 | 唯一范围 | 使用位置 |
|---|---|---|
| `(site, subject_id)` | 来源站点内的条目 | 导入时定位作品。片名相同而条目号不同的电影各自保留 |
| `work_id` | 站内作品 | 连接所有来源版本和站内互动。更新展示资料不改变作品号 |
| `snapshot_id` / `version_no` | 快照号全表唯一，版号在同一作品内唯一 | 发行、导演、类型和来源短评引用快照号。版号只表示同一作品各次导入的先后顺序 |
| `(work_id, sha256)` | 同一作品的一份来源页面 | 重复导入时查找已保存的版本，随后核对清洗字段和子项 |
| `(user_id, work_id)` | 状态表和评分表各自唯一 | 标记与评分可以独立存在。两表出现相同的用户、作品组合不冲突 |
| `publication_seq` | 评分和短评共用发表序列 | 区分删除前后的两次发表，同一时刻发布的内容按发表号排序 |
| `review_id` / `(snapshot_id, source_id)` | 前者标识站内短评，后者标识某版页面中的来源短评 | 只有 `review_id` 可以作为点赞目标 |

例如，一部电影换了片名，已有的评分仍按 `work_id` 查到，检索则按最新完整版本的标题匹配。反过来，两部电影即使片名、导演和年份都相同，只要来源条目号不同，导入程序就分别建档。当前系统没有跨条目合并作品的功能。

## 三、关系模式与拆表理由

### 观看状态、评分和短评（D01、D02）

用户可以只标记“看过”，也可以先打分，过几天再写短评。假设甲对电影 X 打了 4 星，写了 C1、C2 两条短评，乙只赞了 C1。如果将评分和短评放在同一张表中，以用户号和作品号为联合主键，C2 就无法插入。若改为每条短评占一行并重复保存评分，甲改分时还要找到所有相关行，统计时也不能直接按行数计算人数。

因此，观看状态、评分和短评分开保存。`work_statuses` 和 `ratings` 分别以 `(user_id, work_id)` 为主键。`reviews` 的主键是 `review_id`，允许同一作者对同一作品写第二条短评，点赞也随之定位到具体一条。个人记录从作者出发读取三张表。作品详情从作品出发，独立读取当前票的统计和短评列表，避免一张票因两条短评被重复计数。

评分若采用单独的自增主键，仍须增加 `UNIQUE(user_id, work_id)` 才能限制重复打分。这里直接用这两个字段作主键。另保留发表号，是因为用户删分以后还可以重新打分。例如，甲删除发表号为 12 的评分后重新打分，新评分仍使用同一组用户号和作品号，但发表号已经改变。原页面再提交对 12 号评分的修改时，不会改到新评分。

### 来源版本与站内互动（D03、D06）

一个来源版本可以有多条发行记录、导演署名和短评，三者分别与快照形成一对多关系。当前样本能确定导演姓名和署名位置，缺少可用于确认同名导演身份的统一编号，因此保留每次署名。类型需要跨作品检索，按清洗后的类型名称统一建档。

快照与类型之间是多对多关系。把“动作、惊悚、犯罪”拼成一段文字，检索时要拆分，数据库也难以逐项检查重复或引用。使用 `work_tags` 后，`(snapshot_id, tag_id)` 限制同版同类型只能出现一次，`(snapshot_id, position)` 限制同一位置只能有一个类型。用户同时选“动作”和“犯罪”时，两项必须同时出现在该片最新的完整快照中，不能把两个版本的标签拼在一起。

如果每次采集都覆盖作品表中的旧资料，原页面上的发行顺序、类型和来源短评便无法按次回查。保留快照会重复存储部分文本，详情和检索也要先确定所读版本。站内评分、短评和关注保存当前记录，改分或编辑短评后，作品详情、个人记录和关注动态读取修改后的内容。

### 片单成员和推荐语（D04）

同一部电影可以同时收入“周末重看”和“动作片入门”两张片单。在前一张片单中，用户可以写下重看的原因，在后一张片单中则可以介绍动作设计。推荐语由片单号和作品号共同确定，存入 `list_items.recommendation`。重复加片不会覆盖原推荐语，需要修改时单独更新该行。

片单创建后可以暂时没有成员。移出最后一部电影后，片单的名称、简介和创建时间仍保留。只有删除片单时，才级联删除属于该片单的全部成员记录。

### 统计和动态的生成（D05、D07）

作品详情和榜单都需要平均分、评分人数和五档分布。若在作品表另存这些结果，每次改分都要扣除原星级并计入新星级，删除最后一票还要把均分恢复为空。物化视图需要另外安排刷新。本系统采用普通视图，按当前评分明细计算，代价是读取时需要聚合。短评的赞数同样按 `review_id` 统计，不另存计数列。

关注是用户之间有方向的多对多关系。甲关注乙时写入 `(甲, 乙)`，乙关注甲需另写 `(乙, 甲)`。甲取关乙只删除前一行。动态查询从甲当前关注的人中取出仍然存在的评分和短评，因而甲重新关注乙后，也能看到乙在取关期间发布且尚未删除的内容。这种设计支持查看当前动态，无法还原过去某一时刻的动态列表。

## 四、逐表字段字典

以下按建表顺序列出 74 个字段。每个基表列均为 `NOT NULL`，字段表中的“无”表示没有列默认值。主键与附加唯一性见各表说明。外键立即检查，限制表示存在引用就拒绝删除父行，级联仅向子表传递。

- **空值和空串**。片单简介和推荐语允许空串，不能写 NULL 或仅含空白的非空串。其余文本由 `has_text`、固定值、枚举或格式检查限制。正文保留段落。
- **顺序和编号**。`position` 必须大于 0 且同版不重复，连续性由导入器和完整版本查询检查。自增列为 `GENERATED ALWAYS AS IDENTITY`。共享发表号由触发器生成。两类序号都允许跳号，不能用最大编号推算行数。
- **时间**。`timestamptz` 表示时间点，接口使用 UTC。标为“默认当前时刻”的列使用 `DEFAULT clock_timestamp()`。标为“触发器”的列由数据库写入，来源保存时间由导入器提供。

### 1. `users` 用户账号

主键 `(user_id)`。登录时使用用户名，短评和关注列表展示昵称。两个账号可以使用同一昵称。应用去除用户名首尾空白并转换为 NFC，保留原有大小写。数据库检查首尾字符和 NFC 格式，唯一索引 `lower(username COLLATE "und-x-icu")` 使 `Alice` 和 `alice` 不能分别注册。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `user_id` | bigint | 否 | 自增 | — | 账号编号 |
| `username` | text | 否 | 无 | — | 登录名 |
| `password_hash` | text | 否 | 无 | — | 含算法、盐及参数的口令验证串 |
| `nickname` | text | 否 | 无 | — | 展示昵称 |
| `registered_at` | timestamptz | 否 | 默认当前时刻 | — | 注册时刻 |
| `is_demo` | boolean | 否 | false | — | 演示身份，创建后固定，登录与会话校验均排除 |

### 2. `auth_sessions` 登录会话

主键 `(token_hash)`。同一账号在两台设备上登录会生成两条会话。每次请求按令牌摘要查找会话，再检查是否过期。`expires_at > created_at` 只保证有效期为正，24 小时的期限由登录语句指定。退出时仅删除本次登录对应的记录。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `token_hash` | bytea | 否 | 无 | — | 随机会话令牌的 32 字节摘要 |
| `user_id` | bigint | 否 | 无 | `users.user_id` 级联 | 所属账号 |
| `created_at` | timestamptz | 否 | 默认当前时刻 | — | 登录时刻 |
| `expires_at` | timestamptz | 否 | 无，登录 SQL 计算 | — | 创建会话时取数据库当前时刻加 24 小时 |

### 3. `works` 作品

主键 `(work_id)`，另有唯一约束 `(site, subject_id)`。目前 `site` 固定为 `douban_movie`，`subject_id` 按数字串原样保存。站内各表只需引用 `work_id`，不必重复保存站点和条目号。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `work_id` | bigint | 否 | 自增 | — | 本地作品号 |
| `site` | text | 否 | 无 | — | 来源站点 |
| `subject_id` | text | 否 | 无 | — | 豆瓣条目号，以文本保留原始数字串 |

### 4. `source_snapshots` 来源快照

主键 `(snapshot_id)`。`(work_id, sha256)` 用于查找已导入的页面，`(work_id, version_no)` 用于按作品选版，两组字段分别唯一。版号和文件字节数均为正数，摘要为 64 位小写十六进制串，年份范围为 1 到 9999。本批数据的 `method` 为 `offline`，`time_source` 为 `file_mtime_utc`。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `snapshot_id` | bigint | 否 | 自增 | — | 快照号 |
| `work_id` | bigint | 否 | 无 | `works.work_id` 限制 | 所属影片 |
| `version_no` | integer | 否 | 无 | — | 本片导入版次 |
| `url` | text | 否 | 无 | — | 原页面网址 |
| `retrieved_at` | timestamptz | 否 | 无 | — | 清洗文件记载的时间 |
| `time_source` | text | 否 | 无 | — | 时间依据 |
| `method` | text | 否 | 无 | — | 获取方法 |
| `sha256` | text | 否 | 无 | — | 来源页面摘要 |
| `byte_count` | bigint | 否 | 无 | — | 来源页面字节数 |
| `title` | text | 否 | 无 | — | 完整片名 |
| `year` | smallint | 否 | 无 | — | 标题年份 |
| `summary` | text | 否 | 无 | — | 保留换行的完整简介 |
| `source_rating` | numeric | 否 | 无 | — | 豆瓣原分，2 到 10，独立于站内投票 |
| `source_rating_locator` | text | 否 | 无 | — | 原始评分在来源页面的位置 |

### 5. `work_releases` 发行记录

主键 `(snapshot_id,position)`。同一版资料中，日期与标签相同的发行记录只保存一次，由 `UNIQUE(snapshot_id, release_date, label)` 约束。同一天在不同地区发行可分别记录。`kind` 限于地区、电影节、首映、重映和特别版。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `snapshot_id` | bigint | 否 | 无 | `source_snapshots.snapshot_id` 限制 | 所属快照 |
| `position` | integer | 否 | 无 | — | 发行序位 |
| `release_date` | date | 否 | 无 | — | 发行日期 |
| `label` | text | 否 | 无 | — | 来源原注 |
| `kind` | text | 否 | 无 | — | 清洗分类 |

### 6. `work_directors` 导演署名

主键 `(snapshot_id,position)`。例如《海洋奇缘》的四位导演使用同一个快照号，序位依次为 1 到 4。姓名用于展示，按姓名查询得到的是署名记录，无法据此确定独立导演人数。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `snapshot_id` | bigint | 否 | 无 | `source_snapshots.snapshot_id` 限制 | 所属快照 |
| `position` | integer | 否 | 无 | — | 署名序位 |
| `name` | text | 否 | 无 | — | 该位置的导演署名 |

### 7. `tags` 电影类型

主键 `(tag_id)`，`name` 唯一。导入程序按清洗后的名称查找类型。多部作品都属于“动作”时，共用同一个 `tag_id`。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `tag_id` | bigint | 否 | 自增 | — | 标签号 |
| `name` | text | 否 | 无 | — | 类型名称 |

### 8. `work_tags` 快照与类型的关联

主键 `(snapshot_id,tag_id)`，另有唯一约束 `(snapshot_id, position)`。同一类型在不同电影中可以排在不同位置。查询类型列表时只取各作品最新完整快照涉及的类型，仅在较早的来源快照中出现的类型仍保留在 `tags` 中。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `snapshot_id` | bigint | 否 | 无 | `source_snapshots.snapshot_id` 限制 | 所属快照 |
| `tag_id` | bigint | 否 | 无 | `tags.tag_id` 限制 | 类型 |
| `position` | integer | 否 | 无 | — | 类型序位 |

### 9. `source_comments` 来源短评

主键 `(snapshot_id,source_id)`，同一快照内 `position` 唯一。`source_id` 按数字串保存。同一条短评若在两次采集中都出现，按两个快照分别保留。原始样本未提供站内用户号和发表时间，查询结果仅包含来源短评号和正文。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `snapshot_id` | bigint | 否 | 无 | `source_snapshots.snapshot_id` 限制 | 所属快照 |
| `source_id` | text | 否 | 无 | — | 原站短评编号 |
| `position` | integer | 否 | 无 | — | 展示序位 |
| `body` | text | 否 | 无 | — | 来源正文 |

### 10. `work_statuses` 观看状态

主键 `(user_id,work_id)`。未标记时没有对应记录。从“想看”改为“看过”时，更新原记录的 `status`，由 `refresh_status` 写入更新时间。允许的三个值为“想看”“在看”“看过”。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `user_id` | bigint | 否 | 无 | `users.user_id` 限制 | 标记者 |
| `work_id` | bigint | 否 | 无 | `works.work_id` 限制 | 影片 |
| `status` | text | 否 | 无 | — | 当前标记 |
| `updated_at` | timestamptz | 否 | 默认当前时刻，refresh_status 触发器重设 | — | 插入或更新状态时刷新，接口对相同状态跳过更新 |

### 11. `ratings` 站内评分

主键 `(user_id,work_id)`，`publication_seq` 在表内唯一。`stars` 使用未指定精度和小数位数的 `numeric`，同时检查 `stars BETWEEN 1 AND 5` 和 `stars = trunc(stars)`。修改星级时保留原发表号，`updated_at` 不能早于 `created_at`。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `user_id` | bigint | 否 | 无 | `users.user_id` 限制 | 评分人 |
| `work_id` | bigint | 否 | 无 | `works.work_id` 限制 | 影片 |
| `stars` | numeric | 否 | 无 | — | 当前星级 |
| `publication_seq` | bigint | 否 | stamp_content 触发器取共享序号 | — | 本次发表号，改分时保留 |
| `created_at` | timestamptz | 否 | stamp_content 触发器 | — | 原发表时间 |
| `updated_at` | timestamptz | 否 | stamp_content 触发器 | — | 初值与发表时间相同，改分后刷新 |

### 12. `reviews` 站内短评

主键 `(review_id)`，`publication_seq` 在表内唯一。同一作者对同一电影发表的多条短评各有独立编号。修改正文后，点赞仍指向原短评，`updated_at` 不能早于 `created_at`。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `review_id` | bigint | 否 | 自增 | — | 独立自增短评号 |
| `user_id` | bigint | 否 | 无 | `users.user_id` 限制 | 作者 |
| `work_id` | bigint | 否 | 无 | `works.work_id` 限制 | 影片 |
| `body` | text | 否 | 无 | — | 当前正文 |
| `publication_seq` | bigint | 否 | stamp_content 触发器取共享序号 | — | 本次发表号，编辑时保留 |
| `created_at` | timestamptz | 否 | stamp_content 触发器 | — | 原发表时间 |
| `updated_at` | timestamptz | 否 | stamp_content 触发器 | — | 初值与发表时间相同，修改正文后刷新 |

### 13. `playlists` 片单

主键 `(playlist_id)`。`(owner_id, playlist_key(name))` 上的唯一索引将名称的判重范围限定在同一创建者名下。`playlist_key` 去掉首尾空白，保留大小写差别。两位用户都能建立名为“周末重看”的片单。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `playlist_id` | bigint | 否 | 自增 | — | 片单号 |
| `owner_id` | bigint | 否 | 无 | `users.user_id` 限制 | 主人 |
| `name` | text | 否 | 无 | — | 名称 |
| `description` | text | 否 | 空串 | — | 片单简介，可单独编辑、清空 |
| `created_at` | timestamptz | 否 | 默认当前时刻 | — | 创建时刻 |

### 14. `list_items` 片单成员

主键 `(playlist_id,work_id)`。加入作品时可以暂不填写推荐语，默认保存空串。将同一作品加入另一张片单时，新增一条成员记录，两条推荐语可分别修改。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `playlist_id` | bigint | 否 | 无 | `playlists.playlist_id` 级联 | 片单 |
| `work_id` | bigint | 否 | 无 | `works.work_id` 限制 | 影片 |
| `recommendation` | text | 否 | 空串 | — | 本单对该片的推荐语，可单独编辑、清空 |

### 15. `review_likes` 短评点赞

主键 `(user_id,review_id)`。点赞人保存在本表，作者保存在 `reviews`，判断自赞需要同时读取两表。应用先检查作者，数据库在插入后由 `review_likes_no_self` 触发器再次核对。若点赞人就是作者，插入失败并返回 SQLSTATE `23514`。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `user_id` | bigint | 否 | 无 | `users.user_id` 限制 | 点赞人 |
| `review_id` | bigint | 否 | 无 | `reviews.review_id` 级联 | 目标短评 |

### 16. `follows` 用户关注

主键 `(follower_id,followed_id)`。两个字段都引用 `users.user_id`，分别表示关注者和被关注者。`no_self_follow` 直接检查两列值不相等。重新关注会插入新记录，`created_at` 表示本次关注的开始时间。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `follower_id` | bigint | 否 | 无 | `users.user_id` 限制 | 关注者 |
| `followed_id` | bigint | 否 | 无 | `users.user_id` 限制 | 被关注者 |
| `created_at` | timestamptz | 否 | 默认当前时刻 | — | 本次关注时间 |

## 五、完整性、写入和删除

| 操作后必须成立的条件 | 负责的位置 | 如何观察 |
|---|---|---|
| 同一来源条目只有一个作品号，已有快照内容固定 | 数据库维护作品来源键、快照版号与摘要的唯一性，`fixed_source` 保护已有来源行 | 用导入角色新增一批资料，再尝试更新已有来源行，后者返回 `23514`。[角色与直接写入](database-verification.md#3-直接写入与并发) |
| 每个导入版本与输入逐项相符，整批提交 | 导入器检查子项的值与序位，回读各表并在同一事务内对账 | 原样重放得到 `reuse`，同摘要改内容或同批后段非法时撤销前段的写入。[导入测试](../tests/import_check.py) |
| 详情与筛选读取最新完整版本 | 后端查询在同一版检查四组子项，作品即使有部分写入的快照仍能回退 | 导入改名的完整第 2 版，再插入缺少短评的第 3 版。详情和检索采用第 2 版，第 1 版片名和第 3 版片名均不命中。[目录测试](../tests/catalog/__main__.py) |
| 同一用户对同一作品只有一张当前票，旧页面只能更新原发表记录 | 数据库用主键和星级检查拒绝重复、非法票。后端按会话身份和发表号定位可修改的票 | 两连接写同一票只有一次提交。删分后重评，持原发表号的改分请求失败，新票保持。[并发测试](../tests/acceptance/constraints.py)、[评分重发测试](../tests/ratings/write.py) |

### 来源资料的导入与重复导入

[导入程序](../scripts/import_data.py)在一个事务内处理整批电影。先用 `pg_advisory_xact_lock(60406)` 让使用同一把锁的导入任务依次执行，再按 `(site, subject_id)` 查找或创建作品，用 `FOR UPDATE` 锁住相应的作品行。这样，两次导入不会同时为一部电影分配下一版号。批次锁也覆盖新类型的创建，代价是两批完全不同的作品也要依次导入。

| 输入情况 | 处理与约束 | 事务结果 |
|---|---|---|
| 同片、同摘要、各字段及子项相同 | 按 `(work_id, sha256)` 找回原版，逐项核对正文和子表 | 返回 `reuse`，无重复行 |
| 同片、新摘要 | 以该片最大版号加一，`UNIQUE(work_id, version_no)` 限制同一作品的版号不能重复 | 已有快照保留，站内评分仍归同一作品 |
| 同摘要但清洗内容不同，或批次中某行非法 | 对账或校验失败，整个批次回滚 | 此前同批新增的作品和子项均不提交，序列允许跳号 |

首次导入时，每个条目都生成第 1 版。在空库上[连续导入两次](../tests/acceptance/setup.py)，第二次的 40 条结果均为 `reuse`。相同摘要只用来定位已存版本，程序还会回读主表与子表，逐项比较保存时间、正文、评分、各组子项及其顺序。因此，即使来源文件相同，若修改清洗结果后沿用原摘要，导入也会失败。

| 清洗值 | 写入位置与校验规则 |
|---|---|
| source.site、subject_id | works 保留原字符串 |
| source.bytes、url、retrieved_at、time_source、method、sha256 | source_snapshots 的 byte_count 及其余同名列，离线保存依据 file_mtime_utc |
| title、year、summary | 同版快照三列，保留完整简介与段落 |
| releases[] | work_releases 保留 date → release_date、label、kind，复合地区标签不拆 |
| directors[]、genres[] | 每版逐个保存导演姓名及位置，类型按规范名复用，关联保留原序位 |
| rating | 校验量表为 2–10，将 value 和 source 写入同版 source_rating 和 source_rating_locator。参考分不参与站内统计 |
| comments[] | source_comments 用 source_id、text → body 和原序位。逐项核对 source、source_url 与 works.site、快照 url 一致，不符整批回滚。按版展示，作者信息缺失，不参与点赞和关注动态 |

### 完整版本的判定

`source_rating` 为必填列。发行、署名、类型和来源短评分别存放在四张子表中，每组都应当至少有一行，且序位从 1 开始连续。主键或唯一约束保证组内序位互异，检查约束保证序位为正。因此每组只需比较 `count(*) = max(position)`。例如，序位为 1、3 的一组共两行，最大序位为 3，检查失败。空组的最大序位为 NULL，同样不能通过。

版号表示本地导入顺序。假设一部电影的第 1 版完整，第 2 版缺少导演署名，详情仍读取第 1 版。若第 2 版完整且片名已变化，则检索只匹配第 2 版的片名。这里检查的是子项是否齐全、连续，具体内容与清洗文件是否相符由导入时的回读比较确认。

### 用户操作与删除范围

[后端](../app/db.py)将一次写请求中的身份校验、目标查找、权限检查、写入和结果读取放在同一事务内。操作者取自登录会话。以修改评分为例，更新条件同时包含用户号、作品号和发表号。若原评分已被删除，即使该用户已经重新评分，原条件也匹配不到新记录。

| 操作 | 数据库影响 | 操作后的其他记录 |
|---|---|---|
| 删除评分 | 删除指定用户对该作品的当前评分 | 标记、短评、点赞及其他人的票 |
| 删除短评 C | 删除 C，并级联删除 `review_likes` 中对 C 的赞 | 评分、标记、其他短评及对应赞 |
| 移除片单成员 | 仅删除指定的 `(playlist_id, work_id)` 行及其推荐语 | 片单本身、影片及其他成员 |
| 删除片单 P1 | 删除 P1，级联删除所属的 `list_items` | 其他片单及其推荐语、全部作品，包括只在 P1 出现的作品 |
| 取关 | 删除指定方向的关注记录 | 反向关系保留，动态隐藏该作者的全部内容 |
| 退出登录 | 删除对应 `token_hash` 的会话 | 账号、其他会话及社区内容 |

应用没有注销账号、删除作品或修改既有来源资料的入口。账号到会话的级联只在账号确实被删除时发生。若该账号仍有评分、短评等限制删除的引用，数据库会拒绝删除账号，该账号的会话也会保留。

### 发表顺序与并发写入

新增评分或短评时，`stamp_content` 从共享序列 `activity_seq` 取得发表号，并将发表时间和更新时间设为同一时刻。两张表各自对发表号设唯一约束，跨表的编号由共享序列统一分配。调用方不能自行指定或修改这些编号。编辑仅在内容发生变化时刷新 `updated_at`，动态继续按原发表时间和发表号排序。事务提交前已经取号，回滚可能留下空号，发表号也无法表示事务的提交顺序。

涉及多个账号时，`lock_accounts` 按用户号升序取得 `FOR NO KEY UPDATE` 行锁。写评分或短评时锁定作者，关注和取关时锁定目标账号。点赞与撤赞先锁目标短评，片单成员变更先锁所属片单。不同请求写入相同的业务键时，数据库的唯一约束仍然生效。

[并发测试 C-01](../tests/acceptance/constraints.py)用两个独立连接为同一用户、同一部电影分别插入 2 星和 5 星。预期只有一个事务能提交，另一个因 `ratings_pkey` 冲突返回 `23505`。第三个连接核对最终只有一票，星级和发表号与成功提交的事务一致。[专项复核](database-verification.md#3-直接写入与并发)记录了两种提交顺序。

## 六、查询与索引

16 个主键和 9 个唯一约束分别建立了索引。另有下表所列的 14 个显式索引，其中 2 个为唯一表达式索引，全库共 39 个索引。未注明方向的 B-tree 键列按升序排列。

| 显式索引名 | 表与键列或表达式 | 访问方向与取舍 |
|---|---|---|
| `users_username_ci` | `users(lower(username COLLATE "und-x-icu"))` 唯一 | 注册判重与登录查找共用大小写规则，保留原写法 |
| `sessions_user` | `auth_sessions(user_id)` | 由账号查会话，单次鉴权直接用令牌摘要主键 |
| `snapshots_title` | `source_snapshots(title, work_id)` | 原文等值及按片名排序。不能单靠它完成任意位置子串搜索 |
| `snapshots_chars` | `source_snapshots` 的片名字符数组，GIN | 筛选包含查询字符的候选，仍需验证字面顺序与重复次数 |
| `tag_works` | `work_tags(tag_id, snapshot_id)` | 按类型反查快照。由快照查类型可复用主键 |
| `ratings_work_stars` | `ratings(work_id, stars)` | 按片查票及分档。全库榜单仍可能扫描评分表 |
| `ratings_author_time` | `ratings(user_id, created_at DESC, publication_seq DESC)` | 个人评分按发表先后排序，主键第二列是作品号 |
| `reviews_work_time` | `reviews(work_id, created_at DESC, review_id)` | 作品详情按时间倒序，同刻按评号升序 |
| `reviews_author_time` | `reviews(user_id, created_at DESC, publication_seq DESC)` | 按作者查近期短评，动态合并时仍需跨作者排序 |
| `playlists_owner_time` | `playlists(owner_id, created_at DESC, playlist_id)` | 由用户查其片单，同刻小号在前 |
| `playlists_owner_name_key` | `playlists(owner_id, playlist_key(name))` 唯一 | 同一主人去首尾空白后判重，保留大小写差别 |
| `lists_by_work` | `list_items(work_id, playlist_id)` | 由影片反查所属片单，片单内列作品可复用主键 |
| `likes_by_review` | `review_likes(review_id, user_id)` | 按短评计赞及级联查找。主键从点赞人查起 |
| `current_fans` | `follows(followed_id, follower_id)` | 按被关注者查粉丝，关注列表复用反方向的联合主键 |

### 联合索引的列顺序

查某位用户关注了谁时，已知 `follower_id`，直接使用 `follows` 的主键即可。查同一用户的粉丝时，已知的是第二列 `followed_id`，因此另建以该列开头的 `current_fans`。按类型查作品、按短评统计赞数和按作品查片单也有相同的反向查询需求。

按快照号读取导演署名和发行记录时，主键已经按 `(snapshot_id, position)` 排列。类型和来源短评则有相同列顺序的唯一约束。四组子项都能沿现有索引按原顺序读取，无需再为各表单独建立相同的索引。新增索引还会占用空间，并增加插入、删除和更新索引列的开销。

### 片名检索

[作品列表查询](../app/catalog/queries.py)在关键词为空时使用 `LATEST`，先找出每部作品最新的完整快照。输入关键词后，查询先用 `string_to_array(lower(normalize(title, NFC)), NULL)` 将片名拆为字符数组，利用数组包含运算符 `@>` 筛选候选快照。该表达式有 GIN 索引，单个汉字也能构成检索条件。

数组包含不检查字符顺序和重复次数。搜索“银河”时，“河银”也能通过第一步。搜索“人人”时，只含一个“人”的片名也可能入选。查询用 `strpos` 复核连续子串，并要求候选快照完整，且同一作品不存在版号更高的完整快照。检查更高版本时不能附加片名或类型条件，否则已改名的电影仍可能以原片名出现在结果里。

候选较少时，提前筛选可减少需要检查完整性的快照。常见关键词会留下更多候选，仍须支付选版与字面匹配的成本。12 月 23 日专项对照覆盖了低命中、高命中和临时移除 GIN 的情况。比较见[片名检索执行计划](query-plans.md#片名检索与命中范围)。

## 七、统计与一致性

### 来源评分和站内评分

仅导入 40 部电影时，每部电影都有豆瓣评分和 5 条来源短评，站内评分人数均为 0。默认启动还会运行[演示脚本](../scripts/seed_demo.py)，两个不能登录的演示账号各给每部电影打一次分、写一条短评，共增加 80 条站内评分和 80 条站内短评。

以《杀死比尔》为例，来源评分为 8.4 分，量表范围为 2 到 10。两名演示用户分别打了 4 星和 3 星，因此站内评分人数为 2，总星数为 7，均分为 3.5 星。8.4 分保留在对应的来源快照中，既不折算成星级，也不计入评分人数。

### 评分统计视图

`work_rating_stats` 是普通视图。先按 `ratings.work_id` 分组，计算人数、总星数和各星级人数，再由 `works` 左连接分组结果。这样每部电影都有一行统计。没有评分时，人数、总星数和五档人数都为 0，两个均分字段为 NULL。详情页显示“暂无评分”，榜单通过 `rating_count > 0` 排除该作品。

| 输出列 | 类型与可空性 | 定义 |
|---|---|---|
| work_id | bigint 必有 | 作品号 |
| rating_count | bigint 必有 | 当前评分行数，空集为 0 |
| star_sum | bigint 必有 | 星值总和，空集为 0 |
| avg_stars | numeric 可空 | 总星数除以人数，保留数据库的数值除法结果，零人时为空 |
| display_stars | numeric(2,1) 可空 | 均分四舍五入至一位小数，零人时为空 |
| star_1、star_2、star_3、star_4、star_5 | 各 bigint 必有 | 按对应星级逐档计数，缺档填 0，接口按 1 到 5 排列 |

### 固定作品的统计与全库排名

对于一组已知的作品号，可以按 `ratings_work_stars` 逐部读取评分并聚合。应用详情和单片统计接口当前仍读取普通视图，`stats20` 用固定编号比较了视图与逐片聚合的计划。榜单需要先为所有有票作品确定名次，随后分页，再补齐当页作品的片名和年份。两种访问范围的实测见[榜单和局部统计对照](query-plans.md#榜单首页与固定-20-部电影)。

### 新增、修改与删除评分

下表对应 [T6 的 SQL 测试](../tests/sql/checks.sql)。测试使用独立样本，从没有评分的作品开始。每一步都重新读取视图，并按 1 星至 5 星的顺序核对各档人数。

| 操作 | 当前票 | 总星数 | 人数 | 展示均分 | 五档人数 | 上榜 |
|---|---|---:|---:|---:|---|---|
| 初始 | 无 | 0 | 0 | 暂无评分 | 0,0,0,0,0 | 否 |
| 甲评 5 | 甲 5 | 5 | 1 | 5.0 | 0,0,0,0,1 | 是 |
| 乙评 3 | 甲 5、乙 3 | 8 | 2 | 4.0 | 0,0,1,0,1 | 是 |
| 甲改 1 | 甲 1、乙 3 | 4 | 2 | 2.0 | 1,0,1,0,0 | 是 |
| 乙删分 | 甲 1 | 1 | 1 | 1.0 | 1,0,0,0,0 | 是 |
| 甲删分 | 无 | 0 | 0 | 暂无评分 | 0,0,0,0,0 | 否 |

甲从 5 星改为 1 星时，原评分行的星级发生变化，人数仍为 2，总星数减少 4。最后一条评分删除后，分组结果中已经没有这部作品，左连接仍会保留作品行。整个过程中只增改删 `ratings` 的明细，读取时由视图计算结果，无需另写更新均分和各档人数的语句。

### 多表连接对计数的影响

在[同星评分实验](../tests/db_experiments.py)中，电影 X 有两个类型、三条短评，两位用户各打 4 星。三种查询算出的均分完全相同。

| 计算方式 | 评分人数 | 总星数 | 均分 |
|---|---:|---:|---:|
| 先连接评分、短评和类型，再按作品聚合 | 12 | 48 | 4 |
| 按 `DISTINCT stars` 去重后聚合 | 1 | 4 | 4 |
| 单独按作品汇总评分明细 | 2 | 8 | 4 |

第一种写法中，每张票都与三条短评、两个类型分别组合，出现了六次。第二种写法把不同用户给出的相同星级合并了。若两位用户分别打 1 星和 5 星，第一种写法仍会把两档人数各计为 6，均分却仍为 3。

核对时，从 `ratings` 独立读取用户号和星级，再检查五档人数之和是否等于明细行数，各档人数乘对应星级后相加是否等于明细总星数。只在已连接的结果内部核对人数、分布和总分，三个数可能同时放大而仍然相符。短评赞数按 `review_id` 单独计数，没有赞时返回 0。

### 星级的存储精度

`ratings.stars` 使用未限定小数位数的 `numeric`，让检查约束直接判断写入值的范围和整数性。旧版使用 `smallint` 时，直接写入 5.4 会先转换成 5，范围检查随即通过。现版保留原数值供检查，4.8 会因整数性失败，5.4 则超过上限。[旧版与升级后的对照](testing/evidence/upgrade.txt)

数据库按数值判断整数性，3.00 与 3 相等，均能通过检查。接口还要求输入为 JSON 整数。统计视图只对通过检查的星级执行 `stars::smallint`，求和结果为 `bigint`。

[直接写入测试](database-verification.md)分别尝试插入 0.6、1.5、4.8、5.4 星，并尝试将已有的 4 星改为 5.4 星。五次操作均返回 `23514`，原评分仍为 4 星。

## 八、核心 SQL 示例

以下五组查询使用 psql 变量。编号取自测试数据，实际使用时需与目标库中的记录对应。Q1 至 Q4 假定所有来源版本都已完整导入，省略了[应用查询](../app/catalog/queries.py)中逐版检查四组子项的条件。若库中存在残缺版本，应用按第五节的规则选择完整版本。

在同一次读取中需要比较多条查询结果时，先执行 `BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY`，全部查询完成后执行 `COMMIT`。后端使用参数绑定，个人记录中的用户号取自有效会话。请求参数和返回字段见[接口说明](api.md)。

```text
\set work_id 1
\set user_id 1
\set playlist_id 1
\set q '比尔'
\set tag_ids '{}'
\set before_time ''
\set before_seq ''
\set limit_n 20
\set offset_n 0
```

### Q1 · 作品列表、检索和类型筛选

以“比尔”为例，输入词先去首尾空白并转为 NFC。查询按片名完全相同、前缀命中、其他位置包含的顺序返回结果，同一档内按片名和作品号升序排列。`strpos` 将百分号、下划线和反斜杠当作普通字符。示例返回全部匹配行，应用还会统计总数并分页。

两层 `NOT EXISTS` 用来找出包含全部指定类型的作品。只要有一个所选类型在该快照中找不到，就排除这部作品。类型数组为空时保留全部候选，传入不存在的类型号时结果为空。

```sql
WITH p AS (
  SELECT lower(:'q'::text) AS q, :'tag_ids'::bigint[] AS ids
)
SELECT s.work_id, s.title, s.year
FROM source_snapshots s CROSS JOIN p
WHERE (p.q = '' OR (
    string_to_array(lower(normalize(s.title, NFC)), NULL) @> string_to_array(p.q, NULL)
    AND strpos(lower(normalize(s.title, NFC)), p.q) > 0
  ))
  AND NOT EXISTS (
    SELECT FROM source_snapshots newer
    WHERE newer.work_id = s.work_id AND newer.version_no > s.version_no
  )
  AND NOT EXISTS (
    SELECT FROM unnest(p.ids) wanted(tag_id)
    WHERE NOT EXISTS (
      SELECT FROM work_tags wt
      WHERE wt.snapshot_id = s.snapshot_id AND wt.tag_id = wanted.tag_id
    )
  )
ORDER BY CASE WHEN p.q = '' OR lower(normalize(s.title, NFC)) = p.q THEN 0
              WHEN strpos(lower(normalize(s.title, NFC)), p.q) = 1 THEN 1 ELSE 2 END,
         s.title, s.work_id;
```

### Q2 · 同一作品的基本信息、来源分区、当前统计和站内短评

三条查询共享同一个数据库快照。第一条按作品号取最新资料和站内统计，分别构造导演、类型和发行记录数组。若没有返回行，还需查 `works` 区分作品不存在和资料尚未完整导入。

第二条按版号列出豆瓣评分和来源短评。接口将来源分值和量表上下限 2、10 组成 `reference_rating`，示例另列出用于追溯原分的 `source_rating_locator`。第三条读取站内短评，按短评号分别计赞，同一作者的多条短评和无人点赞的短评均会保留。

```sql
SELECT st.*, s.title, s.year, s.summary, s.version_no,
  ARRAY(SELECT jsonb_build_object('name',wd.name) FROM work_directors wd
        WHERE wd.snapshot_id = s.snapshot_id ORDER BY wd.position) AS directors,
  ARRAY(SELECT jsonb_build_object('tag_id',t.tag_id,'name',t.name) FROM work_tags wt JOIN tags t USING (tag_id)
        WHERE wt.snapshot_id = s.snapshot_id ORDER BY wt.position) AS tags,
  ARRAY(SELECT jsonb_build_object('release_date', r.release_date, 'label', r.label, 'kind', r.kind)
        FROM work_releases r WHERE r.snapshot_id = s.snapshot_id ORDER BY r.position) AS releases
FROM source_snapshots s JOIN work_rating_stats st USING (work_id)
WHERE s.work_id = :'work_id'::bigint ORDER BY s.version_no DESC LIMIT 1;

SELECT w.site, w.subject_id, s.snapshot_id, s.version_no, s.url, s.retrieved_at, s.time_source, s.method,
       s.source_rating, s.source_rating_locator,
       ARRAY(SELECT jsonb_build_object('source_id', c.source_id, 'body', c.body)
             FROM source_comments c WHERE c.snapshot_id = s.snapshot_id
             ORDER BY c.position) AS comments
FROM works w JOIN source_snapshots s USING (work_id)
WHERE w.work_id = :'work_id'::bigint ORDER BY s.version_no;

SELECT r.review_id, r.user_id, r.work_id, r.publication_seq, u.nickname, u.is_demo, r.body, r.created_at, r.updated_at,
       (SELECT count(*) FROM review_likes l WHERE l.review_id = r.review_id) AS like_count
FROM reviews r JOIN users u USING (user_id)
WHERE r.work_id = :'work_id'::bigint ORDER BY r.created_at DESC, r.review_id;
```

### Q3 · 个人记录、公开片单及双向名单

前四条分别查询本人的观看状态、评分、短评和片单。用户只写短评而未打分时，短评查询仍有结果。第五条查询公开片单，使用左连接保留空片单。此时成员列为 NULL，应用返回空成员数组。最后两条分别从关注者和被关注者出发，查询本人关注的用户和本人的粉丝。

```sql
SELECT user_id, work_id, status, updated_at FROM work_statuses
WHERE user_id = :'user_id'::bigint ORDER BY updated_at DESC, work_id;
SELECT user_id, work_id, stars::smallint AS stars, publication_seq, created_at, updated_at FROM ratings
WHERE user_id = :'user_id'::bigint ORDER BY created_at DESC, publication_seq DESC;
SELECT r.review_id, r.user_id, r.work_id, r.body, r.publication_seq, r.created_at,
       r.updated_at, u.nickname, u.is_demo,
       (SELECT count(*) FROM review_likes l WHERE l.review_id=r.review_id) AS like_count
FROM reviews r JOIN users u USING (user_id)
WHERE r.user_id = :'user_id'::bigint ORDER BY r.created_at DESC, r.publication_seq DESC;
SELECT playlist_id, owner_id, name, description, created_at FROM playlists
WHERE owner_id = :'user_id'::bigint ORDER BY created_at DESC, playlist_id;
SELECT p.playlist_id, p.owner_id, p.name, p.description, p.created_at,
       i.work_id, s.title, s.year, i.recommendation
FROM playlists p LEFT JOIN list_items i USING (playlist_id)
LEFT JOIN LATERAL (
  SELECT title, year FROM source_snapshots sv WHERE sv.work_id = i.work_id
  ORDER BY version_no DESC LIMIT 1
) s ON true
WHERE p.playlist_id = :'playlist_id'::bigint ORDER BY i.work_id;
SELECT u.user_id, u.nickname FROM follows f JOIN users u ON u.user_id=f.followed_id
WHERE f.follower_id = :'user_id'::bigint ORDER BY u.user_id;
SELECT u.user_id, u.nickname FROM follows f JOIN users u ON u.user_id=f.follower_id
WHERE f.followed_id = :'user_id'::bigint ORDER BY u.user_id;
```

### Q4 · 评分核对和榜单

前两条用于核对单片评分明细和视图结果。第三条先对所有有评分的电影排名，再取当前页，最后补充该页电影的片名和年份。排序先比较未舍入的均分，再比较评分人数，均按降序排列。两者都相同时并列，作品号只决定并列作品的展示顺序。例如，票数相同的三部电影，均分依次为 4.8、4.8、4.6，名次为 1、1、3。

均分 4.04 和 4.00 都显示为 4.0，前者应排在前面。[榜单查询](../app/ratings/__init__.py)用 `div` 计算总星数乘 10⁴⁰ 后除以人数的整数商。设两部电影的票数为 n 和 m，两个均分若不相等，通分后分子至少相差 1，均分之差至少为 1/(nm)。由于 n 和 m 均为正的 `bigint` 值，差值大于 10⁻³⁸。放大 10⁴⁰ 倍后取整数商仍能区分这两个均分，均分相同的作品则得到同一个排序键。

```sql
SELECT user_id, stars FROM ratings WHERE work_id = :'work_id'::bigint ORDER BY user_id;
SELECT * FROM work_rating_stats WHERE work_id = :'work_id'::bigint;
WITH ranked AS (
  SELECT s.*, rank() OVER (
    ORDER BY div(s.star_sum::numeric * 1e40::numeric, s.rating_count) DESC,
             s.rating_count DESC
  ) AS rank_no
  FROM work_rating_stats s WHERE s.rating_count > 0
), page AS (
  SELECT * FROM ranked ORDER BY rank_no, work_id
  LIMIT :'limit_n'::integer OFFSET :'offset_n'::bigint
)
SELECT page.*, card.title, card.year
FROM page LEFT JOIN LATERAL (
  SELECT title, year FROM source_snapshots sv WHERE sv.work_id=page.work_id
  ORDER BY version_no DESC LIMIT 1
) card ON true
ORDER BY page.rank_no, page.work_id;
```

### Q5 · 关注动态

动态由当前关注关系与尚未删除的评分、短评连接得到。查询没有用关注开始时间过滤内容，因此重新关注后，原先发表和取关期间发表的内容都会重新出现。编辑保留原发表时间和发表号，动态中的位置也随之保留。

内层查询按发表时间和发表号倒序取最近一页，外层再按正序展示。向前翻页时，`before_time` 对应接口参数 `before_at`，与 `before_seq` 共同取本页最早一条记录的时间和发表号。严格小于条件排除这条记录本身。应用额外多取一条判断是否还有上一页，去掉多取的记录后再生成游标。

```sql
WITH bounds AS (
  SELECT NULLIF(:'before_time','')::timestamptz AS t,
         NULLIF(:'before_seq','')::bigint AS seq
), live AS (
  SELECT 'rating'::text AS kind, publication_seq, user_id, work_id, created_at,
         updated_at, stars::smallint AS stars, NULL::bigint AS review_id, NULL::text AS body
  FROM ratings
  UNION ALL
  SELECT 'review', publication_seq, user_id, work_id, created_at,
         updated_at, NULL::smallint, review_id, body
  FROM reviews
), recent AS (
  SELECT l.*
  FROM follows f JOIN live l ON l.user_id = f.followed_id CROSS JOIN bounds b
  WHERE f.follower_id = :'user_id'::bigint
    AND (b.t IS NULL OR (l.created_at, l.publication_seq) < (b.t, b.seq))
  ORDER BY l.created_at DESC, l.publication_seq DESC LIMIT :'limit_n'::integer
)
SELECT * FROM recent ORDER BY created_at, publication_seq;
```

## 九、数据库角色与访问权限

[授权模板](../db/grants.sql)为导入和应用角色设置不同权限，执行步骤见[建库和授权](../db/README.md#本地建库和授权)。导入角色可查询和插入七张来源表。为在 `works` 上执行 `SELECT ... FOR UPDATE`，还授予了 `subject_id` 列的更新权限。七张表均设置了 `fixed_source` 触发器，直接更新或删除已有来源行会被拒绝。

应用角色可以读取全部业务表，写权限按表和列授予。例如，应用向 `ratings` 插入时可提供用户号、作品号和星级，更新时仅能改星级。网站用户共用应用角色，账号身份和作品、短评或片单的归属由后端在请求事务中校验。

| 请求 | 身份从哪里来 | 应用执行的限制 |
|---|---|---|
| 注册、登录、退出 | 注册和登录共用 NFC 规范化的用户名与 ICU 大小写比较。登录成功建立 24 小时会话 | 重复用户名返回 HTTP 409。登录和会话校验均排除演示账号。退出删除当前会话，其他设备的会话继续有效。[认证接口](../app/auth/__init__.py) |
| 读取个人记录或修改自己的内容 | 使用有效会话及账号记录获得用户号 | 个人记录、关注名单、粉丝名单和动态限定当前账号。写评分、短评、片单时核对对应账号归属。[会话校验](../app/auth/guards.py) |
| 读取公共页面 | 游客可访问作品、榜单和公开片单 | 同一只读请求的多条查询共享事务快照。榜单翻页会发起新请求，期间提交的评分可改变后续页名次。[请求事务](../app/db.py) |

[数据库专项复核](database-verification.md)记录了字段与外键比对、角色权限检查、示例查询、并发写入和执行计划实验的结果。

## 附录、需求和用例对照

R1–R8 依次表示数据导入、账号、作品查询、标记与评论、统计与榜单、片单、点赞和关注。D01–D07 对应第三节讨论的设计问题。T1–T7 对应七类测试，其中 T7a、T7b、T7c 分别覆盖片单、点赞和关注。各组测试的程序入口见[专项复核第一节](database-verification.md)。

课程要求同一用户对同一作品只保留一条有效评分。在此基础上，我确定了允许多条短评、单独提交改分、筛选时同时满足全部所选类型、均分相同时按人数排序以及重新关注后显示现存内容等规则。字段命名、快照和署名结构、会话摘要、发表序列、锁和索引的设计由 AI 协助完成。

| 需求 | 动作 | 读写路径和防错条件 | 依据 | 用例 |
|---|---|---|---|---|
| R1.1 | 归档并清洗公开条目 | works 来源键唯一，source_snapshots 按摘要复用 | D03 | T1 |
| R1.2 | 核对七类字段 | source_snapshots、work_releases、work_directors、work_tags、tags、source_comments 各版资料的完整性 | D03 | T1 |
| R1.3 | 全部清洗数据导入 PostgreSQL | works、source_snapshots 与全体来源子项逐版对账 | D03 | T1 |
| R2.1 | 注册 | users 用户名忽略大小写唯一、口令验证串必填 | 账号基本要求 | T2、T5 |
| R2.2 | 登录 | users、auth_sessions 有效期及令牌摘要 | 账号基本要求 | T2 |
| R2.3 | 退出 | auth_sessions 删除当前摘要 | 账号基本要求 | T2 |
| R2.4 | 个人记录 | work_statuses、ratings、reviews、playlists 按本人检索 | D01、D04 | T2 |
| R3.1 | 列表 | works、source_snapshots 按作品取最新完整版本 | D06 | T3 |
| R3.2 | 名称搜索 | source_snapshots 分档、字面匹配 | D06 | T3 |
| R3.3 | 标签筛选 | tags、work_tags、source_snapshots 最新完整快照包含全部所选类型 | D06 | T3 |
| R3.4 | 作品详情 | works、source_snapshots、work_releases、work_directors、work_tags、source_comments、work_rating_stats、reviews、review_likes 分区聚合 | D03、D05 | T3、T6 |
| R4.1 | 新增评分 | ratings 用户作品联合主键 | D02 | T4、T5 |
| R4.2 | 评分写入 | ratings 整数星值范围 | D02 | T4、T5 |
| R4.3 | 状态写入 | work_statuses 组合主键与状态集合 | D01 | T4 |
| R4.4 | 修改评分 | ratings 保留发表号，星值改变才刷新更新时间 | D02、D05、D07 | T4、T6 |
| R4.5 | 删除评分 | ratings 删除当前记录 | D01、D04、D07 | T4、T6 |
| R4.6 | 新增短评 | reviews 独立编号，作者作品可重复 | D01、D03 | T4 |
| R4.7 | 修改短评 | reviews 核对作者，原序号不变 | D01、D07 | T4 |
| R4.8 | 删除短评 | reviews、review_likes 级联清理 | D04、D07 | T4 |
| R5.1 | 高分榜 | work_rating_stats 精确均分、人数依次降序，均分和人数均相同则并列跳号 | D05 | T6 |
| R5.2 | 评分统计 | ratings、work_rating_stats 只计当前明细 | D03、D05 | T6 |
| R5.3 | 分布统计 | work_rating_stats 五档补零 | D05 | T6 |
| R5.4 | 评分写入及统计 | ratings、work_rating_stats 增改删后按当前明细重算 | D03、D05 | T6 |
| R6.1 | 创建片单 | playlists 创建者外键与必填资料 | D04 | T7a |
| R6.2 | 加入作品并填写推荐语 | list_items 的联合主键拒绝重复，两个外键指向 playlists、works | D04 | T7a |
| R6.3 | 移除作品 | list_items、playlists 校验创建者，只删目标成员 | D04 | T7a |
| R6.4 | 删除片单 | playlists、list_items 级联删除成员 | D04 | T7a |
| R6.5 | 查询片单与条目 | playlists、list_items、works、source_snapshots 保留空片单 | D04 | T7a |
| R7.1 | 点赞 | review_likes、reviews 组合唯一且非本人 | D03 | T5、T7b |
| R7.2 | 取消点赞 | review_likes 只删除本人对目标短评的赞 | D04 | T7b |
| R7.3 | 短评计数 | review_likes、reviews 按短评计数补零 | D05 | T7b |
| R8.1 | 关注 | follows 同方向唯一 | D07 | T5、T7c |
| R8.2 | 关注 | follows 两端不同 | D07 | T5、T7c |
| R8.3 | 取关 | follows 删除同向关系 | D07 | T7c |
| R8.4 | 关注和粉丝查询 | follows 双向检索 | D06、D07 | T7c |
| R8.5 | 动态查询 | follows、ratings、reviews 按当前关注查询当前内容并排序 | D06、D07 | T7c |
