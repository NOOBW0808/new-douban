# 新豆瓣电影社区 · PostgreSQL 数据库设计

2026-12-18 · P16 · 20 张表、92 个字段、24 条外键、1 个普通视图

一部影片只保留一个站内作品号。它可以有多版来源资料、许多用户短评，以及每位用户各一份当前评分。**评分统计读当前票，动态按当前关系读现存内容，豆瓣原分只供参考。** 这三个读取入口决定了表如何拆分。

## 一、业务实体与需求

课程作业第 2、4 页要求说明 PostgreSQL 的拆表、关系、约束与索引、统计更新，第 5–7 页规定业务动作。本文按单一电影品类设计，全部运行期数据存入本地 PostgreSQL。表中 D 编号指学生在 P04 选择的规则。字段名、快照和历史表结构、会话摘要、序号、锁与索引由 AI 据此设计。P16 按学生最新决定，取关后隐藏该作者全部动态，重关后显示全部现存内容的最新版。课程没有指定这些实现细节。

| 需求 | 动作 | 读写路径和防错条件 | 依据 | 用例 |
|---|---|---|---|---|
| R1.1 | 归档并清洗公开条目 | works 来源键唯一，source_snapshots 按摘要复用 | D03 | T1 |
| R1.2 | 核对七类字段 | source_snapshots、work_releases、work_directors、directors、work_tags、tags、source_ratings、source_comments 成版完整性 | D03 | T1 |
| R1.3 | 全部清洗数据导入 PostgreSQL | works、source_snapshots 与全体来源子项逐版对账 | D03 | T1 |
| R2.1 | 注册 | users 用户名忽略大小写唯一、口令验证串必填 | PDF 账号要求 | T2、T5 |
| R2.2 | 登录 | users、auth_sessions 有效期及令牌摘要 | PDF 账号要求 | T2 |
| R2.3 | 退出 | auth_sessions 删除当前摘要 | PDF 账号要求 | T2 |
| R2.4 | 个人记录 | work_statuses、ratings、reviews、playlists 按本人检索 | D01、D04 | T2 |
| R3.1 | 列表 | works、source_snapshots 按片取末版 | D06 | T3 |
| R3.2 | 名称搜索 | source_snapshots 分档、字面匹配 | D06 | T3 |
| R3.3 | 标签筛选 | tags、work_tags、source_snapshots 最新完整快照包含全部所选类型 | D06 | T3 |
| R3.4 | 作品详情 | works、source_snapshots、work_releases、work_directors、work_tags、source_ratings、source_comments、work_rating_stats、reviews、review_likes 分区聚合 | D03、D05 | T3、T6 |
| R4.1 | 新增评分 | ratings 用户作品联合主键 | D02 | T4、T5 |
| R4.2 | 评分写入 | ratings 整数星值范围 | D02 | T4、T5 |
| R4.3 | 状态写入 | work_statuses 组合主键与状态集合 | D01 | T4 |
| R4.4 | 修改评分 | ratings、rating_history 保留发表号，旧值归档 | D02、D05、D07 | T4、T6 |
| R4.5 | 删除评分 | ratings、rating_history 删当前并清历史 | D01、D04、D07 | T4、T6 |
| R4.6 | 新增短评 | reviews 独立编号，作者作品可重复 | D01、D03 | T4 |
| R4.7 | 修改短评 | reviews、review_history 核作者，原序号不变 | D01、D07 | T4 |
| R4.8 | 删除短评 | reviews、review_history、review_likes 级联清理 | D04、D07 | T4 |
| R5.1 | 高分榜 | work_rating_stats 精确均分、人数依次降序，双同并列跳号 | D05 | T6 |
| R5.2 | 评分统计 | ratings、work_rating_stats 只计当前明细 | D03、D05 | T6 |
| R5.3 | 分布统计 | work_rating_stats 五档补零 | D05 | T6 |
| R5.4 | 评分写入及统计 | ratings、work_rating_stats 改删后重算 | D03、D05 | T6 |
| R6.1 | 创建片单 | playlists 主人外键与必填资料 | D04 | T7a |
| R6.2 | 加入作品并填写推荐语 | list_items 的联合主键拒绝重复，两个外键指向 playlists、works | D04 | T7a |
| R6.3 | 移除作品 | list_items、playlists 校验主人，只删目标成员 | D04 | T7a |
| R6.4 | 删除片单 | playlists、list_items 级联清成员 | D04 | T7a |
| R6.5 | 查询片单与条目 | playlists、list_items、works、source_snapshots 保留空单 | D04 | T7a |
| R7.1 | 点赞 | review_likes、reviews 组合唯一且非本人 | D03 | T5、T7b |
| R7.2 | 取消点赞 | review_likes 仅删本人目标 | D04 | T7b |
| R7.3 | 短评计数 | review_likes、reviews 按短评计数补零 | D05 | T7b |
| R8.1 | 关注 | follow_periods 开放时段唯一 | D07 | T5、T7c |
| R8.2 | 关注 | follow_periods 两端不同 | D07 | T5、T7c |
| R8.3 | 取关 | follow_periods 关闭同向开放段 | D07 | T7c |
| R8.4 | 关注和粉丝查询 | follow_periods 当前段双向检索 | D06、D07 | T7c |
| R8.5 | 动态查询 | follow_periods、ratings、reviews、rating_history、review_history 按开放段查询当前内容并排序 | D06、D07 | T7c |

**来源核对。** 本批清洗文件来自用户保存的公开电影详情页，首次在线尝试收到 HTTP 302 后停止。文件修改时间仅估计保存时间。清洗基线有 40 部影片、75 条发行、50 条导演关联、104 条类型关联、40 份原分、200 条示例短评，异常 0。下表取自清洗文件。[导入用例](../tests/acceptance/setup.py)覆盖空模式首次导入与重复导入。

| 来源条目 | 标题年份与发行 | 导演及类型 | 来源分与短评 |
|---|---|---|---|
| 25793398《海洋奇缘 Moana》 | 2016，11 月 25 日中国大陆、11 月 23 日美国，保留页面顺序 | 罗恩·克莱蒙兹等 4 位署名，动画、歌舞、奇幻、冒险 | 7.5，2–10，5 条 |
| 1291580《杀死比尔 Kill Bill: Vol. 1》 | 2003，9 月 29 日好莱坞首映、10 月 10 日美国发行 | 昆汀·塔伦蒂诺，动作、惊悚、犯罪 | 8.4，2–10，5 条 |

## 二、ER 图

![新豆瓣全表关系图，顶端为来源，中部为作品和互动，下方为账号与关注](diagrams/er.png)

[可放大的矢量图](diagrams/er.svg)

图中 PK 为主键，FK 为外键，UK 标出部分额外唯一键，完整约束见第四节。每条线的 **1** 端是子行必须引用的一个父项，`0..*` 端允许一个父项尚无或已有多个子项，唯一例外是每个快照最多一份原分 **0..1**。蓝灰线表示有引用时限制删除，紫线表示级联删除。线条交叉处不表示连接。两条从 users 到 follow_periods 的线分别对应发起人和目标。两张历史表均引用上级唯一的 publication_seq。普通视图和共享序列没有外键，不计入实体数。

## 三、关系模式与拆表理由

- **账号与会话**。一个账号可以多次登录。token_hash 指向某一次登录，退出时只删除该会话。用户名忽略大小写唯一，昵称可以相同。应用验证带盐慢哈希，登录后从未过期会话推导身份。
- **作品与来源**。works 用站点和条目号唯一定位。标题、简介和年代表达某次采集结果，放在 source_snapshots。发行事件保留原注与类别，年份可以与首次发行年不同。导演和类型各用一张关联表实现与快照的多对多关系，position 表示原始顺序。假设同名异年的两片来源号不同，则站内身份独立。本批无同名实样。
- **标记、评分和短评**。用户与影片通过三种关系相连。一个组合可以只有标记，可以只有评分，也能发表多条独立短评。评分用联合主键限制有效次数，短评用独立编号供点赞。编辑形成旧版，历史只存可变的星级或正文、版本起点及其时间。当前行保存归属和原始发布时间。
- **片单与点赞**。一名用户能建多张片单，一部影片可进多张片单。推荐语随片单和作品的组合变化。用户与短评之间的多对多关系由 review_likes 表达，两个用户可以赞同一条短评。赞数按短评号聚合。
- **关注与动态**。用户间有方向的多对多关系允许互关。甲取关后再关注乙形成第二段。只关联当前开放段和现存内容，保留分段与编辑历史供核查。

## 四、逐表字段字典

每张表的主键、附加唯一性和检查列在表前。字段表给出默认来源和父行删除影响。“无”表示无默认值。全部标识键不可更新，引用均立即检查，限制表示存在引用就拒删，级联仅向下。除可留空的片单简介和推荐语外，所有 text 必填且去掉空白后非空，正文保留段落，所有 position 从 1 起且为正整数。自增和共享序号均为正数，允许跳号，未经授权的调用方不能指定。所有时间用带时区的时刻，按 UTC 传递。业务时间由数据库写入，来源时间保留文件值。会话摘要须为 32 字节。除明确列出的两个结束字段外均不可空。

### 1. `users` · R2

用户名去首尾空白后做 NFC，保留原始大小写。注册、登录和升级预检统一使用 PostgreSQL 的 `lower(username COLLATE "und-x-icu")`。片单名只去首尾空白并区分大小写，同一创建者不能重名，不同创建者可以重名。

一行代表一个注册账号。主键 `(user_id)`。唯一 `lower(username COLLATE "und-x-icu")`。用户名去首尾空白、NFC 后忽略大小写判重，昵称可重复。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `user_id` | bigint | 否 | 自增 | — | 账号编号 |
| `username` | text | 否 | 无 | — | 登录名 |
| `password_hash` | text | 否 | 无 | — | 含算法、盐及参数的口令验证串 |
| `nickname` | text | 否 | 无 | — | 展示昵称 |
| `registered_at` | timestamptz | 否 | 数据库当前时刻 | — | 注册时刻 |
| `is_demo` | boolean | 否 | false | — | 演示身份，创建后固定，登录与会话校验均排除 |

### 2. `auth_sessions` · R2

一行代表一次已认证登录。主键 `(token_hash)`。expires_at 晚于 created_at，退出删除本次会话。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `token_hash` | bytea | 否 | 无 | — | 随机会话令牌的32字节摘要 |
| `user_id` | bigint | 否 | 无 | `users.user_id` 级联 | 所属账号 |
| `created_at` | timestamptz | 否 | 数据库当前时刻 | — | 登录时刻 |
| `expires_at` | timestamptz | 否 | 无 | — | 失效时刻 |

### 3. `works` · R1/R3

一行代表一部稳定的影片及其豆瓣来源键。主键 `(work_id)`。唯一 `site,subject_id`。site 固定 douban_movie，subject_id 为数字文本，标题和年份都不判重。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `work_id` | bigint | 否 | 自增 | — | 本地作品号 |
| `site` | text | 否 | 无 | — | 来源站点 |
| `subject_id` | text | 否 | 无 | — | 站内原始条目号 |

### 4. `source_snapshots` · R1/R3

一行代表一部影片的一版完整来源页面所对应的清洗资料。主键 `(snapshot_id)`。唯一 `work_id,sha256`、`work_id,version_no`。version_no、byte_count 均大于零，sha256 为64位小写十六进制，year 在1至9999之间。本批 method 为 offline，time_source 为 file_mtime_utc。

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

### 5. `work_releases` · R1/R3

一行代表某版影片的一条发行事件。主键 `(snapshot_id,position)`。唯一 `snapshot_id,release_date,label`。kind 限地区、电影节、首映、重映、特别版。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `snapshot_id` | bigint | 否 | 无 | `source_snapshots.snapshot_id` 限制 | 所属快照 |
| `position` | integer | 否 | 无 | — | 发行序位 |
| `release_date` | date | 否 | 无 | — | 发行日期 |
| `label` | text | 否 | 无 | — | 来源原注 |
| `kind` | text | 否 | 无 | — | 清洗分类 |

### 6. `directors` · R1/R3

一行代表一条暂定的导演身份资料。主键 `(director_id)`。姓名可重复，不能当作跨片身份依据。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `director_id` | bigint | 否 | 自增 | — | 本地导演号 |
| `name` | text | 否 | 无 | — | 署名 |

### 7. `work_directors` · R1/R3

一行代表某版影片的一位导演署名。主键 `(snapshot_id,director_id)`。唯一 `snapshot_id,position`。按原序列展示。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `snapshot_id` | bigint | 否 | 无 | `source_snapshots.snapshot_id` 限制 | 所属快照 |
| `director_id` | bigint | 否 | 无 | `directors.director_id` 限制 | 导演 |
| `position` | integer | 否 | 无 | — | 署名序位 |

### 8. `tags` · R1/R3

一行代表一个电影类型标签。主键 `(tag_id)`。唯一 `name`。使用清洗后规范名称。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `tag_id` | bigint | 否 | 自增 | — | 标签号 |
| `name` | text | 否 | 无 | — | 类型名称 |

### 9. `work_tags` · R1/R3

一行代表某版影片与一个类型的关联。主键 `(snapshot_id,tag_id)`。唯一 `snapshot_id,position`。同版不重复挂载。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `snapshot_id` | bigint | 否 | 无 | `source_snapshots.snapshot_id` 限制 | 所属快照 |
| `tag_id` | bigint | 否 | 无 | `tags.tag_id` 限制 | 类型 |
| `position` | integer | 否 | 无 | — | 类型序位 |

### 10. `source_ratings` · R1/R3

一行代表一版来源的原站汇总分。主键 `(snapshot_id)`。本来源 worst=2、best=10，value 在二者之间且含端点。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `snapshot_id` | bigint | 否 | 无 | `source_snapshots.snapshot_id` 限制 | 所属快照 |
| `value` | numeric | 否 | 无 | — | 原站分值 |
| `worst` | numeric | 否 | 无 | — | 量表下限 |
| `best` | numeric | 否 | 无 | — | 量表上限 |
| `locator` | text | 否 | 无 | — | 原始字段位置 |

### 11. `source_comments` · R1/R3

一行代表一版来源展示的一条示例短评。主键 `(snapshot_id,source_id)`。唯一 `snapshot_id,position`。source_id 为数字文本，无站内作者或发表时间。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `snapshot_id` | bigint | 否 | 无 | `source_snapshots.snapshot_id` 限制 | 所属快照 |
| `source_id` | text | 否 | 无 | — | 原站短评编号 |
| `position` | integer | 否 | 无 | — | 展示序位 |
| `body` | text | 否 | 无 | — | 来源正文 |

### 12. `work_statuses` · R2/R4

一行代表一位用户对一部影片的当前状态。主键 `(user_id,work_id)`。status 仅限想看、在看、看过，未标记则无行。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `user_id` | bigint | 否 | 无 | `users.user_id` 限制 | 标记者 |
| `work_id` | bigint | 否 | 无 | `works.work_id` 限制 | 影片 |
| `status` | text | 否 | 无 | — | 当前标记 |
| `updated_at` | timestamptz | 否 | 数据库当前时刻 | — | 最近设定时刻，切换时同步刷新 |

### 13. `ratings` · R2/R4/R5/R8

一行代表一位用户对一部影片的一次当前有效评分。主键 `(user_id,work_id)`。唯一 `publication_seq`。stars 用无精度限制的 numeric，检查 1 至 5 且等于 trunc(stars)，version_seq 不小于 publication_seq，updated_at 不早于 created_at。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `user_id` | bigint | 否 | 无 | `users.user_id` 限制 | 评分人 |
| `work_id` | bigint | 否 | 无 | `works.work_id` 限制 | 影片 |
| `stars` | numeric | 否 | 无 | — | 当前星级 |
| `publication_seq` | bigint | 否 | 共享序号 | — | 本次发表号 |
| `created_at` | timestamptz | 否 | 数据库当前时刻 | — | 原发表时间 |
| `version_seq` | bigint | 否 | 初始等于发表号 | — | 当前版本起点 |
| `updated_at` | timestamptz | 否 | 数据库当前时刻 | — | 当前版本时间 |

### 14. `reviews` · R2/R4/R7/R8

一行代表一条现存站内短评。主键 `(review_id)`。唯一 `publication_seq`。作者与作品组合允许重复，版本序号和时间检查同 ratings。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `review_id` | bigint | 否 | 自增 | — | 独立自增短评号 |
| `user_id` | bigint | 否 | 无 | `users.user_id` 限制 | 作者 |
| `work_id` | bigint | 否 | 无 | `works.work_id` 限制 | 影片 |
| `body` | text | 否 | 无 | — | 当前正文 |
| `publication_seq` | bigint | 否 | 共享序号 | — | 本次发表号 |
| `created_at` | timestamptz | 否 | 数据库当前时刻 | — | 原发表时间 |
| `version_seq` | bigint | 否 | 初始等于发表号 | — | 当前版本起点 |
| `updated_at` | timestamptz | 否 | 数据库当前时刻 | — | 当前版本时间 |

### 15. `rating_history` · R4/R8

一行代表某次未删除评分被改写前的一版。主键 `(publication_seq,version_seq)`。version_seq 不小于 publication_seq，stars 用无精度限制的 numeric，检查 1 至 5 且等于 trunc(stars)。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `publication_seq` | bigint | 否 | 无 | `ratings.publication_seq` 级联 | 评分发表号 |
| `version_seq` | bigint | 否 | 无 | — | 旧版生效序号 |
| `stars` | numeric | 否 | 无 | — | 旧星级 |
| `changed_at` | timestamptz | 否 | 无 | — | 该版开始时刻 |

### 16. `review_history` · R4/R8

一行代表某条未删除短评被改写前的一版。主键 `(publication_seq,version_seq)`。version_seq 不小于 publication_seq。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `publication_seq` | bigint | 否 | 无 | `reviews.publication_seq` 级联 | 短评发表号 |
| `version_seq` | bigint | 否 | 无 | — | 旧版生效序号 |
| `body` | text | 否 | 无 | — | 旧正文 |
| `changed_at` | timestamptz | 否 | 无 | — | 该版开始时刻 |

### 17. `playlists` · R2/R6

一行代表一个用户拥有的片单。主键 `(playlist_id)`。同一创建者的片单名经 playlist_key 去首尾空白后唯一，区分大小写。空片单合法。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `playlist_id` | bigint | 否 | 自增 | — | 片单号 |
| `owner_id` | bigint | 否 | 无 | `users.user_id` 限制 | 主人 |
| `name` | text | 否 | 无 | — | 名称 |
| `description` | text | 否 | 空串 | — | 片单简介，可单独编辑、清空 |
| `created_at` | timestamptz | 否 | 数据库当前时刻 | — | 创建时刻 |

### 18. `list_items` · R6

一行代表一部影片在一个片单中的成员关系。主键 `(playlist_id,work_id)`。同片可进不同片单，本单重复新增拒绝。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `playlist_id` | bigint | 否 | 无 | `playlists.playlist_id` 级联 | 片单 |
| `work_id` | bigint | 否 | 无 | `works.work_id` 限制 | 影片 |
| `recommendation` | text | 否 | 空串 | — | 本单对该片的推荐语，可单独编辑、清空 |

### 19. `review_likes` · R7

一行代表一个用户对一条站内短评的有效赞。主键 `(user_id,review_id)`。只允许给他人点赞，目标作者由应用核对。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `user_id` | bigint | 否 | 无 | `users.user_id` 限制 | 点赞人 |
| `review_id` | bigint | 否 | 无 | `reviews.review_id` 级联 | 目标短评 |

### 20. `follow_periods` · R8

一行代表一次有方向的连续关注时段。主键 `(start_seq)`。条件唯一 `(follower_id,followed_id)`，仅限 end_seq 为空。两用户不同。结束两列同时为空或同时有值，结束号大于开始号，结束时间不早于开始时间。

| 字段 | PostgreSQL 类型 | 可空 | 默认或写入来源 | 引用与父项删除 | 含义 |
|---|---|---|---|---|---|
| `start_seq` | bigint | 否 | 共享序号 | — | 关注生效序号 |
| `follower_id` | bigint | 否 | 无 | `users.user_id` 限制 | 关注者 |
| `followed_id` | bigint | 否 | 无 | `users.user_id` 限制 | 被关注者 |
| `started_at` | timestamptz | 否 | 数据库当前时刻 | — | 关注生效时刻 |
| `end_seq` | bigint | 是 | 空 | — | 取关生效序号 |
| `ended_at` | timestamptz | 是 | 空 | — | 取关时刻 |

## 五、完整性、写入和删除

**导入与来源。** 一个批次使用一个事务，按 `(site,subject_id)` 定位并锁作品。相同作品和页面摘要重放必须逐项相同，否则回滚核查。新摘要才追加本片下一版。先检查字段，再核对快照有一份原分和至少一条日期、导演署名、类型及示例短评，各数组序位从 1 连续。外键只能保证引用的父项存在，子项齐全由导入器验证。只有完成对账的版本才能提交，列表、关键词和类型筛选都基于最大已提交 version_no。该值表示本地收录次序，无法证明官方新旧。

| 清洗值 | 入库路径与核查 |
|---|---|
| source.site、subject_id | works 保留原字符串 |
| source.bytes、url、retrieved_at、time_source、method、sha256 | source_snapshots 的 byte_count 及其余同名列，离线保存依据 file_mtime_utc |
| title、year、summary | 同版快照三列，保留完整简介与段落 |
| releases[] | work_releases 保留 date → release_date、label、kind，复合地区标签不拆 |
| directors[]、genres[] | 每个新快照按署名位置暂定导演号，重放复用，不能把 41 种写法认成 41 人。类型按规范名复用，关联保留原序位 |
| rating | source_ratings 保留 value、worst、best，source → locator，禁止反推个人票 |
| comments[] | source_comments 用 source_id、text → body 和原序位。逐项核对 source、source_url 与 works.site、快照 url 一致，不符整批回滚。分版显示，标示作者未提供，禁止点赞及进入动态 |

**权限与事务。** 游客能检索作品、看详情、榜单与公开片单。个人记录、关注和粉丝列表及动态仅查当前用户。用户写入先校验登录态，拒绝由请求体指定操作者。评分在类型转换前拒绝小数、布尔值、空值和越界值。所有权检查与写操作在同一事务，更新和删除同时限定作者及目标。评分再核发表号，避免旧请求误改重评。修改片单先按主人锁定片单。点赞需核验目标是他人站内短评，接口先核作者，数据库再由 review_likes_no_self 触发器核对作者，直接写入自赞返回 23514。重复新增报冲突并保留原事实，重复撤销不产生额外扣减。用户名规范化、会话有效期、权限及输入类型须有应用层验证。

| 操作 | 数据库影响 | 仍然保留的事实 |
|---|---|---|
| 删除评分 | 删除当前行，按发表号级联清空 rating_history | 标记、短评、点赞及其他人的票 |
| 删除短评 C | 按发表号清 review_history，按独立短评号清 review_likes | 评分、标记、其他短评及对应赞 |
| 移除片单成员 | 只删目标 (playlist_id,work_id) 和推荐语 | 片单本身、影片及其他成员 |
| 删除 P1 | 清除 P1 和其所有 list_items | P2 中 X 及推荐语、影片 X 和只在 P1 出现的 Y |
| 取关 | 关闭该方向的开放段，两结束字段同时写入 | 历史段与反向关系仍在，动态隐藏该作者的全部内容 |
| 登出 | 删除对应 token_hash | 账号、其他会话及社区内容 |

账号注销、删除作品、修改或删除来源均无业务入口。存在限制型引用时不能删父行。账号到会话的级联只描述数据库行为。

**D07 的写入顺序。** 所有发表、编辑、关注和取关用同一正向递增的 `activity_seq`，不循环，缓存 1，回滚可跳号。发表或改删先锁作者账号，关注或取关锁被关注者账号，多账号按编号升序锁定。应用需在同一事务内先锁再写，序列单独使用无法保证提交顺序。数据库负责生成和保护序号，禁止业务调用者手填或回拨。两表各自的唯一约束只能检查表内。首次发表只取一次序号，两序号相同，两时间相同。真实改动先把旧 version_seq、旧 updated_at 及旧值写入对应历史，再为当前版本取新序号与时间。归档失败整笔回滚。同值更新不新增版本。历史表无独立业务写入口。闭段禁止回填、修改、重开或删除，重新关注仅可新增开放段，部分唯一索引只能约束开放段。

## 六、查询与索引

以下按 P04 约定列出额外索引，未注明方向的列升序。第四节的主键和唯一键已可供查询复用。新增索引须在写入时维护，实际是否使用取决于数据分布和执行计划。

| 额外索引或条件唯一键 | 过滤与排序 | 为什么已有键不够 |
|---|---|---|
| auth_sessions(user_id) | 按账号定位已有会话 | token_hash 主键适合单次鉴权 |
| source_snapshots(title,work_id) | 原文精确片名查找、片名和编号正序 | (work_id,version_no) 可倒扫本片末版，未按片名排列 |
| users_username_ci | lower(username COLLATE "und-x-icu") 唯一 | 判重与登录忽略大小写 |
| playlists_owner_name_key | owner_id 与 playlist_key(name) 联合唯一 | 仅同一创建者去首尾空白后不得重名 |
| work_tags(tag_id,snapshot_id) | 按类型反查快照，再限各片末版 | 主键以快照开头，用于由片查类型 |
| work_directors(director_id,snapshot_id) | 查该导演号关联的快照 | 主键方向相反，姓名不能用于确认身份 |
| playlists(owner_id,created_at DESC,playlist_id) | 主人等值，先新后旧，同刻小号在前 | 片单主键只能单独定位片单 |
| list_items(work_id,playlist_id) | 由影片查所属片单，按片单号排列 | 主键便于单内查片，首列不同 |
| ratings(work_id,stars) | 按片计人数、星值和及五档 | 主键便于按用户查分，首列不同 |
| reviews(work_id,created_at DESC,review_id) | 作品短评按时间倒序，同刻按评号升序 | review_id 只能点查，发表号不能代替作品号 |
| review_likes(review_id,user_id) | 查每条短评的全部赞 | 用户在前的主键可查本人已赞 |
| follow_periods(follower_id,followed_id) 开放段唯一 | end_seq IS NULL，按关注者查当前关注并防重复 | 主键是时段号，历史段允许同向重复 |
| follow_periods(followed_id,follower_id) 仅开放段 | end_seq IS NULL，按被关注者查粉丝 | 与上一项查询方向相反 |
| follow_periods(follower_id,followed_id,start_seq) | 读者的全部时段，按作者和开始号定位 | 当前名单不包括闭段 |
| ratings(user_id,created_at DESC,publication_seq DESC) | 个人评分或指定作者的近期评分 | 主键第二列为作品号，不是发布时间 |
| reviews(user_id,created_at DESC,publication_seq DESC) | 个人短评或指定作者的近期短评 | 作品短评索引首列为作品号 |

另可直接复用 users(username) 登录、tags(name) 找类型、各快照的 (snapshot_id,position) 读原序、work_statuses 联合主键查个人状态、历史表 (publication_seq,version_seq) 倒扫截点前版本。导演反查和按影片查片单是模型支持的访问方向，课程未要求独立入口。

**检索与统计**　[执行计划实验代码](../tests/catalog_plans.py)可比较原查询、字符数组 GIN 候选与局部聚合。当前使用原片名子串复核和统一统计视图。

早期查询计划核对使用同批 40 部影片。关键词“比尔”命中 1 部，动作标签命中 7 部。两次都顺序扫描快照并排序选版。标签条件另顺序扫描 104 条关联，保留 7 条。原片名索引与规范化后包含检索的表达式不同。反查索引的首列符合标签过滤方向，当前小样本未选用该索引。完整性检查对四类子表分别执行 40 次，数据增多后宜复测其扫描量与行数估计。

## 七、统计与一致性

**多表计数反例。** 影片 X 有两票（一星、五星）、三条站内短评、两个标签。按作品号把两票与短评、快照及标签关联后，`count(*)` 得到 2 × 3 × 2 = 12，两个星档各被计了 6 次。此时均分碰巧还是 3，单看均分发现不了错误。先按作品聚合当前评分，再单独读取短评与类型。实测评分人数为 2，星数和为 6，一星和五星各 1 人，均分为 3。不能用 `DISTINCT stars` 去重，否则同星的两位用户只剩一票。见 [P16 反例与判定](../tests/p16/checks.py)。

**评分精度。** 在 P15，0.6、1.5、4.8、5.4 赋给 smallint 时分别变成 1、2、5、5，检查得到的是转换后的值。P16 当前表和历史表都先存无固定小数位的 numeric 再检查整数和范围。合法的 3.00 与 3 相等。统计时只对已验证的整星转 smallint 求和，保留 bigint 总分，应用对外返回整数星级。调用方自己预先舍入的值或旧版已经舍入的值无法从结果还原。

`work_rating_stats` 是普通视图，每部影片一行。先按 ratings.work_id 聚合当前评分，再由 works 左连接聚合结果。仅对缺失的计数、总和及五档补零。详情和榜单共用同一口径，提交后新快照重算，无须维护冗余分数、票数或排名。多条查询组成一次读取时用同一个一致快照，如只读可重复读事务。

| 输出列 | 类型与可空性 | 定义 |
|---|---|---|
| work_id | bigint 必有 | 作品号 |
| rating_count | bigint 必有 | 当前评分行数，空集为 0 |
| star_sum | bigint 必有 | 星值总和，空集为 0 |
| avg_stars | numeric 可空 | 总星值以数值除法除以人数，零人为空，保留未展示舍入值 |
| display_stars | numeric(2,1) 可空 | 非负均分四舍五入至一位，零人为空，由页面显示“暂无评分” |
| star_1、star_2、star_3、star_4、star_5 | 各 bigint 必有 | 按对应星级逐档计数，缺档填 0，接口按 1 到 5 排列 |

两人同打 4 星得到 2 人、均分 4.0、四星 2 票。两种类型、三条短评、两张票若直接全部连接会展开为 12 行。按评分先聚合并分别获取其他集合能避免重复计票。五档和必须等于人数，按 1 到 5 加权必须等于总星值。站内赞数也按 review_id 独立计数。

**T6 预期推演**。以下均为假设用户操作，分布按 1 星到 5 星排列，供实测对照。

| 操作 | 当前票 | 总星值 | 人数 | 展示均分 | 五档人数 | 上榜 |
|---|---|---:|---:|---:|---|---|
| 初始 | 无 | 0 | 0 | 暂无评分 | 0,0,0,0,0 | 否 |
| 甲评 5 | 甲 5 | 5 | 1 | 5.0 | 0,0,0,0,1 | 是 |
| 乙评 3 | 甲 5、乙 3 | 8 | 2 | 4.0 | 0,0,1,0,1 | 是 |
| 甲改 1 | 甲 1、乙 3 | 4 | 2 | 2.0 | 1,0,1,0,0 | 是 |
| 乙删分 | 甲 1 | 1 | 1 | 1.0 | 1,0,0,0,0 | 是 |
| 甲删分 | 无 | 0 | 0 | 暂无评分 | 0,0,0,0,0 | 否 |

**动态验收**　P16 按当前关注关系展示全部未删评分和短评，包含关注前和取关间隔期发表的内容。取关即全部隐藏，重关后恢复最新版。排序键是原始发表时间和发表号，编辑不重排。

## 八、核心 SQL 示例

Q1 至 Q4 把来源资料已经完整入库作为前提，便于在 psql 逐段复核。应用另用 [COMPLETE 和 LATEST](../app/catalog/queries.py) 防止残缺版本影响展示。每个快照须有关联原分，且发行、导演、类型、来源短评四组各非空，组内序位唯一、为正，条数等于最大序位。先筛完整快照，再按作品号取最大版次。分版来源只列完整版本。片单和榜单也复用这套末版条件。Q2 的来源行额外保留 locator 供核查，接口不返回它。

示例用于 PostgreSQL 的 psql，使用带引号的变量传值。下面是测试参数，编号须替换为测试库实际编号。运行时应用应绑定参数，从有效会话取 user_id。查询结果供应用按[接口契约](api.md)第 3–5 节组装。Q1 的 q 由调用方先去首尾空白并做 NFC，纯空白传空串。Q1 演示全部匹配行，应用在分页前计 total。Q4 的 total 另按视图中有效作品数统计。Q2 的来源分三列组成 reference_rating，locator 仅供追溯。Q5 的 before_time 接收 before_at，示例取实际页长，应用检测前页时可多取一条，正序结果中去掉多取的最早一条后再生成游标。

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

输入词先去首尾空白并转 NFC。类型号数组为空时不限制，否则必须命中所有去重后的类型，未知编号导致空集。先选末版再匹配，避免旧版标题误命中。strpos 按普通文本处理百分号、下划线和反斜杠，无结果返回空集合。

```sql
WITH last_version AS (
  SELECT DISTINCT ON (work_id) work_id, snapshot_id, title, year
  FROM source_snapshots ORDER BY work_id, version_no DESC
), p AS (
  SELECT lower(:'q'::text) AS q, :'tag_ids'::bigint[] AS ids
)
SELECT s.work_id, s.title, s.year
FROM last_version s CROSS JOIN p
WHERE (p.q = '' OR strpos(lower(normalize(s.title, NFC)), p.q) > 0)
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

三条查询在同一快照执行。首条无行需区分作品不存在与导入不完整。第二条按版展示，第三条保留无赞及同一作者的多条短评。

```sql
SELECT st.*, s.title, s.year, s.summary, s.version_no,
  ARRAY(SELECT jsonb_build_object('director_id',d.director_id,'name',d.name) FROM work_directors wd JOIN directors d USING (director_id)
        WHERE wd.snapshot_id = s.snapshot_id ORDER BY wd.position) AS directors,
  ARRAY(SELECT jsonb_build_object('tag_id',t.tag_id,'name',t.name) FROM work_tags wt JOIN tags t USING (tag_id)
        WHERE wt.snapshot_id = s.snapshot_id ORDER BY wt.position) AS tags,
  ARRAY(SELECT jsonb_build_object('release_date', r.release_date, 'label', r.label, 'kind', r.kind)
        FROM work_releases r WHERE r.snapshot_id = s.snapshot_id ORDER BY r.position) AS releases
FROM source_snapshots s JOIN work_rating_stats st USING (work_id)
WHERE s.work_id = :'work_id'::bigint ORDER BY s.version_no DESC LIMIT 1;

SELECT w.site, w.subject_id, s.snapshot_id, s.version_no, s.url, s.retrieved_at, s.time_source, s.method,
       sr.value, sr.worst, sr.best, sr.locator,
       ARRAY(SELECT jsonb_build_object('source_id', c.source_id, 'body', c.body)
             FROM source_comments c WHERE c.snapshot_id = s.snapshot_id
             ORDER BY c.position) AS comments
FROM works w JOIN source_snapshots s USING (work_id)
LEFT JOIN source_ratings sr USING (snapshot_id)
WHERE w.work_id = :'work_id'::bigint ORDER BY s.version_no;

SELECT r.review_id, r.user_id, r.work_id, r.publication_seq, r.version_seq, u.nickname, r.body, r.created_at, r.updated_at,
       (SELECT count(*) FROM review_likes l WHERE l.review_id = r.review_id) AS like_count
FROM reviews r JOIN users u USING (user_id)
WHERE r.work_id = :'work_id'::bigint ORDER BY r.created_at DESC, r.review_id;
```

### Q3 · 个人记录、公开片单及双向名单

按本人独立查四类事实，避免互相展开。片单详情允许查他人，空单的成员字段为空时返回空数组。关注和粉丝均须过滤闭段。

```sql
SELECT user_id, work_id, status, updated_at FROM work_statuses
WHERE user_id = :'user_id'::bigint ORDER BY updated_at DESC, work_id;
SELECT user_id, work_id, stars, publication_seq, created_at, version_seq, updated_at FROM ratings
WHERE user_id = :'user_id'::bigint ORDER BY created_at DESC, publication_seq DESC;
SELECT r.review_id, r.user_id, r.work_id, r.body, r.publication_seq, r.created_at,
       r.version_seq, r.updated_at, u.nickname,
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
SELECT u.user_id, u.nickname FROM follow_periods f JOIN users u ON u.user_id=f.followed_id
WHERE f.follower_id = :'user_id'::bigint AND f.end_seq IS NULL ORDER BY u.user_id;
SELECT u.user_id, u.nickname FROM follow_periods f JOIN users u ON u.user_id=f.follower_id
WHERE f.followed_id = :'user_id'::bigint AND f.end_seq IS NULL ORDER BY u.user_id;
```

### Q4 · 评分核对和榜单

先查明细与视图。榜单按精确分数比较，名次等于精确均分更高或均分相同且票数更多的影片数加一，同名次再按作品号排序。用 numeric 交叉乘避免整数乘积溢出和除法舍入产生的假并列。此写法最坏需逐对比较，适合小样本复核。票数相同时，4.8、4.8、4.6 排 1、1、3，4.04 排在 4.00 之前，展示均为 4.0。先算全榜再分页。

```sql
SELECT user_id, stars FROM ratings WHERE work_id = :'work_id'::bigint ORDER BY user_id;
SELECT * FROM work_rating_stats WHERE work_id = :'work_id'::bigint;
WITH scored AS (
  SELECT * FROM work_rating_stats WHERE rating_count > 0
)
SELECT s.*, card.title, card.year,
       1 + (SELECT count(*) FROM scored h
            WHERE (h.star_sum::numeric * s.rating_count, h.rating_count) >
                  (s.star_sum::numeric * h.rating_count, s.rating_count)) AS rank_no
FROM scored s JOIN LATERAL (
  SELECT title, year FROM source_snapshots sv WHERE sv.work_id=s.work_id
  ORDER BY version_no DESC LIMIT 1
) card ON true
ORDER BY rank_no, s.work_id LIMIT :'limit_n'::integer OFFSET :'offset_n'::bigint;
```

### Q5 · 关注动态

P16 按当前关注关系展示全部未删评分和短评，包含关注前和取关间隔期发表的内容。取关即全部隐藏，重关后恢复最新版。排序键是原始发表时间和发表号，编辑不重排。先选最近一批再正序显示。向前翻页使用本批最早一条的时刻与发表号为排他上界。

```sql
WITH bounds AS (
  SELECT NULLIF(:'before_time','')::timestamptz AS t,
         NULLIF(:'before_seq','')::bigint AS seq
), live AS (
  SELECT 'rating'::text AS kind, publication_seq, user_id, work_id, created_at,
         version_seq, updated_at, stars, NULL::bigint AS review_id, NULL::text AS body
  FROM ratings
  UNION ALL
  SELECT 'review', publication_seq, user_id, work_id, created_at,
         version_seq, updated_at, NULL::smallint, review_id, body
  FROM reviews
), recent AS (
  SELECT l.*
  FROM follow_periods f JOIN live l ON l.user_id = f.followed_id CROSS JOIN bounds b
  WHERE f.follower_id = :'user_id'::bigint AND f.end_seq IS NULL
    AND (b.t IS NULL OR (l.created_at, l.publication_seq) < (b.t, b.seq))
  ORDER BY l.created_at DESC, l.publication_seq DESC LIMIT :'limit_n'::integer
)
SELECT * FROM recent ORDER BY created_at, publication_seq;
```

## 九、写入权限与回归

[建表脚本](../db/schema.sql)由库所有者执行。[授权模板](../db/grants.sql)区分导入与应用角色。应用仅可更新指定业务列，评分与短评旧版本由触发器保存。取关只更新相应方向的开放段，设置 end_seq 为 DEFAULT，避免整行回写误触发关闭。账号按编号顺序加锁，事务结束时释放。

[隔离测试程序](../tests/p16/__main__.py)覆盖新建、升级与回滚。更换版本前请查看[升级说明](upgrade-p16.md)。历史版本用于核查，动态仅查询当前关注对象的现存内容。
