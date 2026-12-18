# P15 → P16 升级

新建库使用 [schema.sql](../db/schema.sql)。已有 P15 项目库使用 [upgrade_p16.sql](../db/upgrade_p16.sql)，按库单独执行。适用于项目默认的 douban_ 库名、nd_ 对应应用角色和原约束名。测试库同样需要升级或在独立目录重新建库。setup 不迁移旧表。

1. 暂停应用写入，备份目标数据库和角色并验证可恢复。按本机项目配置核对端口、库名和所有者。评分列转换需要独占锁和额外磁盘空间。升级使用 5 秒锁等待上限，争用时先退出，留到维护窗口重试。
2. 以库所有者连接指定目标，在执行前检查下列结果，特别是当前库名和违规明细。

```sql
SELECT current_database(), current_user, inet_server_port();
SELECT l.user_id, l.review_id FROM public.review_likes l
JOIN public.reviews r USING (review_id, user_id)
ORDER BY l.review_id, l.user_id;
```

3. 在项目根目录用本机已经核对过的连接参数运行。以下命令以 PowerShell 环境中的端口和目标库变量为例。请使用单独的 psql 进程，不要在外部再包事务。

```powershell
psql -X -h 127.0.0.1 -p $env:PGPORT -U nd_owner -d $env:PGDATABASE -v ON_ERROR_STOP=1 -f db/upgrade_p16.sql
```

脚本在同一事务内锁定用户、片单、短评和点赞表，统一检查历史自赞、用户名忽略大小写后的冲突、同一主人片单名去首尾空白后的冲突。任一违规就抛出 23514、p16_data_conflicts，DETAIL 按组列出完整的账号 ID 与原名、主人 ID 与片单 ID 和原名、点赞人及短评 ID。由数据所有者核实，脚本不会改名、合并或删记录。依赖 PostgreSQL 中的 ICU 排序规则 `und-x-icu`，预检可运行 `SELECT to_regcollation('"und-x-icu"');`，若为空请先在支持 ICU 的 PostgreSQL 实例验证迁移。锁等待、视图依赖或约束异常均使本次事务失效，连接退出后自动回滚。排除原因后可重跑。若提交后需要退回旧版，应同时恢复升级前备份与对应应用，并另行核对升级后的新增写入。

4. 确认两列为无固定小数位的 numeric，演示标记默认为 false，统计视图可用，片单两列可写。已有真实账号保持普通身份。原本已被 smallint 舍入的值无法反推原始小数。

```sql
SELECT table_name,column_name,data_type,numeric_scale,column_default
FROM information_schema.columns WHERE table_schema='public'
AND (table_name,column_name) IN (('ratings','stars'),('rating_history','stars'),
    ('users','is_demo'),('playlists','description'),('list_items','recommendation'));
SELECT count(*) FROM public.work_rating_stats;
SELECT tgname FROM pg_trigger WHERE tgrelid='public.review_likes'::regclass AND NOT tgisinternal;
SELECT has_column_privilege('nd_' || substr(current_database(),8) || '_app',
    'public.playlists','description','UPDATE'),
    has_column_privilege('nd_' || substr(current_database(),8) || '_app',
    'public.list_items','recommendation','UPDATE');
```

P16 用户名索引 users_username_ci 使用 ICU 小写表达式，注册重名返回 409 USERNAME_TAKEN。片单索引 playlists_owner_name_key 使用主人 ID 和去首尾空白的名称，重名返回 409 PLAYLIST_NAME_TAKEN。

P16 保留统计视图的对象标识和授权。事务内部先用列类型一致的临时定义解除对评分列的依赖，改型后在提交前恢复实际查询。演示数据初始化与升级分开，见 [README](../README.md)。

在独立环境复验可执行 `python -B -X utf8 -m tests.p16 replay01`。每次另取新名称。该命令启动全新临时集群，使用本项目 P15 归档和 P16 新建脚本验证，不使用任何已有数据库。
