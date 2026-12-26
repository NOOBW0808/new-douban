# P15 → P16 升级

这一步适用于仍使用 P15 结构的旧库。新库按 [README](../README.md#快速启动)初始化，已有 P16 库直接看 [P16 → P17](upgrade-p17.md)。本页的 SQL 使用原 P15 约束名，目标库须有项目的 `douban_<配置>` 库名及 `nd_<配置>_app` 应用角色。现行 `setup` 只建新库或检查现行库。

## 升级前

暂停应用及其他写入，用下列命令备份目标库并保留所需角色定义。可按[空库恢复方法](upgrade-p17.md#需要退回旧版时)验证备份。项目自带集群用下面的命令启动数据库并读出端口。请先安装[运行依赖](../README.md#快速启动)，确保 `pg_dump`、`pg_restore` 和 `psql` 可在 PATH 中找到。按实际目标修改数据库名和所有者。自管库用已核对的连接信息替代这些变量。

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -B -X utf8 -m scripts.local_db start
if ($LASTEXITCODE -ne 0) { throw 'Database start failed' }
$ndCluster = & $py -B -X utf8 -c 'from app.settings import HOME; print(HOME)'
if ($LASTEXITCODE -ne 0) { throw 'Could not locate project cluster' }
$ndPort = [int](Get-Content -LiteralPath (Join-Path $ndCluster 'port'))
$ndDatabase = 'douban_real'
$ndOwner = 'nd_owner'
$ndBackup = Join-Path $HOME ('newdouban-p15-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.dump')
pg_dump -h 127.0.0.1 -p $ndPort -U $ndOwner -d $ndDatabase -Fc -f $ndBackup
if ($LASTEXITCODE -ne 0) { throw 'Backup failed' }
pg_restore --list $ndBackup
if ($LASTEXITCODE -ne 0) { throw 'Backup listing failed' }
```

PostgreSQL 客户端按连接配置取密码或提示输入。项目默认所有者的凭据在集群目录的 `nd_owner` 文件中。以库所有者连接，检查数据库名、用户、端口、ICU 排序规则及历史自赞明细。在 PowerShell 执行 `psql -X -h 127.0.0.1 -p $ndPort -U $ndOwner -d $ndDatabase`，进入 `psql` 后运行下面的查询，随后用 `\q` 退出。

```sql
SELECT current_database(), current_user, inet_server_port();
SELECT to_regclass('public.follow_periods'), to_regclass('public.follows'),
       to_regcollation('"und-x-icu"');
SELECT l.user_id, l.review_id FROM public.review_likes l
JOIN public.reviews r USING (review_id, user_id)
ORDER BY l.review_id, l.user_id;
```

P15 有旧关注表 `follow_periods`。若 ICU 查询为空，须先在提供该排序规则的 PostgreSQL 实例验证迁移。改评分数据类型需要独占锁和额外空间，留出维护时间。

## 执行与排错

在仓库根目录运行 [upgrade_p16.sql](../db/upgrade_p16.sql)。脚本自带事务，直接从一个独立的 `psql` 进程执行。

```powershell
psql -X -h 127.0.0.1 -p $ndPort -U $ndOwner -d $ndDatabase -v ON_ERROR_STOP=1 -f db/upgrade_p16.sql
if ($LASTEXITCODE -ne 0) { throw 'P16 upgrade failed' }
```

脚本统一检查历史自赞、用户名忽略大小写后的冲突、同一主人片单名去首尾空白后的冲突。发现违规时，以 `23514` 和 `p16_data_conflicts` 中止，错误的 `DETAIL` 按组列出账号、片单和点赞的编号及原值。由数据所有者确认如何处理原记录，处理后再重跑。锁等待超过 5 秒、额外视图依赖或约束异常也会使事务失败，连接退出后回滚。

## 升级后核对

两列 `stars` 都应为无固定小数位的 `numeric`，`users.is_demo` 默认为 `false`，已有用户仍是普通身份。检查统计视图、限制自赞的触发器和两项列授权。原本已被 `smallint` 舍入的星值无法反推原始小数。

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

`users_username_ci` 使用 ICU 小写表达式，`playlists_owner_name_key` 使用主人 ID 和去首尾空白的名称。P16 保留统计视图的对象标识和授权，事务内先解除对评分列的类型依赖，改型后恢复实际查询。P16 验证完成后，继续 [P16 → P17](upgrade-p17.md)。如需退回，参照[单独空库恢复备份](upgrade-p17.md#需要退回旧版时)。

从仓库根目录运行下面的命令可在临时集群重走归档 P15 的升级和隔离回归。每次用一个新的运行名。现有[升级日志](testing/evidence/upgrade.txt)记录了自赞、重名、视图依赖失败后的回滚，以及成功迁移后两次核对。

```powershell
.\.venv\Scripts\python.exe -B -X utf8 -m tests.p16 replay01
```
