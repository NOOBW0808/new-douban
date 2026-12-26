# 旧库升级到 P17

先确认手头的数据库，再选择操作。当前交付的 P17 有 16 张业务表，结构见[建表文件](../db/schema.sql)。

| 手头的库 | 操作 |
|---|---|
| 新建数据库 | 按 [README](../README.md#快速启动)初始化，直接建立现行结构 |
| 已有现行 P17，缺片名 GIN 索引 | 项目自带集群在下一次 `scripts.local_db setup` 时补建索引。自管库由所有者执行 [upgrade_search.sql](../db/upgrade_search.sql)，此步骤可重跑 |
| 已有 P15 | 先按 [P15 → P16](upgrade-p16.md)升级，核对成功后继续本页 |
| 已有 P16 | 备份后执行本页的 P16 → P17 流程 |

## 升级前

停止网站及其他数据库写入，用 `psql` 连接计划维护的库。项目自带集群的目录、端口和连接方法见 [P16 指南的升级前步骤](upgrade-p16.md#升级前)。记录当前评分、短评、点赞、片单和有效关注数，保留可核对的影片和账号样本。

```sql
SELECT current_database(), current_user, inet_server_port();
SELECT to_regclass('public.follow_periods') AS old_follows,
       to_regclass('public.follows') AS current_follows,
       to_regclass('public.source_ratings') AS old_source_ratings,
       EXISTS (SELECT FROM information_schema.columns
               WHERE table_schema='public' AND table_name='users' AND column_name='is_demo') AS has_demo_flag;
```

P16 预期有 `follow_periods` 和 `source_ratings`，有 `users.is_demo`，`follows` 为空。若是 P15 归档结构，演示标记不存在。自管库先检查有无快照缺少来源分，若有结果，先用原始材料核对。

```sql
SELECT s.snapshot_id, s.work_id, s.version_no
FROM public.source_snapshots s
LEFT JOIN public.source_ratings r USING (snapshot_id)
WHERE r.snapshot_id IS NULL
ORDER BY s.snapshot_id;
```

## 项目自带的本地集群

在仓库根目录安装[依赖](../requirements.txt)，把同一套 PostgreSQL 的 `pg_ctl`、`pg_dump` 和 `pg_restore` 加到 PATH。已有集群若处于停止状态，先执行 `start`。核对输出目录和端口指向原项目的集群，再运行迁移。

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -B -X utf8 -m scripts.local_db start
if ($LASTEXITCODE -ne 0) { throw 'Database start failed' }
& $py -B -X utf8 -m scripts.upgrade_p17
if ($LASTEXITCODE -ne 0) { throw 'P17 upgrade failed' }
& $py -B -X utf8 -m scripts.local_db setup
if ($LASTEXITCODE -ne 0) { throw 'Post-upgrade setup failed' }
```

[迁移程序](../scripts/upgrade_p17.py)只处理该集群的 `douban_real`。它以所有者身份创建自定义格式备份 `douban_real_p16_*.dump`，运行 `pg_restore --list` 后才执行事务，输出 `Backup:` 路径和 `P17 migration committed`。备份在项目集群的用户目录下。最后一条 `setup` 检查 16 张表、补建片名索引并刷新授权。若迁移已提交而最后一步失败，修复错误后重跑最后一步。

## 自管 PostgreSQL

将下列变量设为已经核对过的连接信息。以目标库所有者登录，先使用 `pg_dump -Fc` 备份目标库，用 `pg_restore --list` 核对清单。需要在另一实例恢复时，另用 `pg_dumpall --globals-only` 保存所需角色定义并妥善保管。自管库使用自己的数据库及角色名时，按 [授权模板](../db/grants.sql)填写实际角色再执行授权。

```powershell
$ndPort = 5432
$ndOwner = 'nd_owner'
$ndDatabase = 'douban_real'
$ndBackup = Join-Path $HOME ('newdouban-p16-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.dump')
pg_dump -h 127.0.0.1 -p $ndPort -U $ndOwner -d $ndDatabase -Fc -f $ndBackup
if ($LASTEXITCODE -ne 0) { throw 'Backup failed' }
pg_restore --list $ndBackup
if ($LASTEXITCODE -ne 0) { throw 'Backup listing failed' }
psql -X -h 127.0.0.1 -p $ndPort -U $ndOwner -d $ndDatabase -v ON_ERROR_STOP=1 -f db/upgrade_p17.sql
if ($LASTEXITCODE -ne 0) { throw 'P17 upgrade failed' }
psql -X -h 127.0.0.1 -p $ndPort -U $ndOwner -d $ndDatabase -v ON_ERROR_STOP=1 -f db/upgrade_search.sql
if ($LASTEXITCODE -ne 0) { throw 'Search index setup failed' }
```

SQL 文件自带事务，并设置 5 秒锁等待上限。缺少来源分、导演署名引用错误或锁超时会使迁移失败并回滚。以原页面或已核实记录补齐来源数据，锁超时则检查未结束的写入后重试。迁移提交后独立执行索引脚本，建索引期间可能阻塞对快照的写入。索引失败可在修复原因后单独重跑。

## 升级后核对

以库所有者重新连接迁移目标，检查表、索引和代表性记录。

```sql
SELECT count(*) AS public_tables FROM pg_tables WHERE schemaname='public';
SELECT to_regclass('public.follows') AS follows,
       to_regclass('public.follow_periods') AS old_follows,
       to_regclass('public.snapshots_chars') AS search_index;
SELECT snapshot_id, source_rating FROM public.source_snapshots ORDER BY snapshot_id LIMIT 5;
SELECT follower_id, followed_id, created_at FROM public.follows ORDER BY 1, 2 LIMIT 5;
```

当前评分、短评的内容与发表号，点赞、片单以及有效关注保留。关注的 `created_at` 来自原 `started_at`。导演姓名和顺序按快照保留。历史编辑版本、已结束的关注记录和旧导演编号可在升级前备份中查到。现行 API 的相应对象没有 `director_id` 或 `version_seq` 字段。

启动现行服务后检查电影详情、自己的记录、关注和粉丝列表。只检验迁移后的已有数据时，按 [README 的已有库命令](../README.md#分步运行)启动。交付中的[隔离迁移日志](testing/evidence/upgrade.txt)来自旧结构归档和测试记录，覆盖缺原分回滚、原分和导演顺序恢复、当前关系保留及索引补建。

## 需要退回旧版时

SQL 在提交前失败，核对错误后仍可查原库。已经提交时，保留当前库和备份，把迁移前的备份恢复到一个单独的空库。下面的端口、所有者和备份路径取上一节的设置，或换成本地恢复环境的值。使用未被占用的恢复库名，有关角色须已存在。

```powershell
$ndRestore = 'douban_restore_check'
createdb -h 127.0.0.1 -p $ndPort -U $ndOwner $ndRestore
if ($LASTEXITCODE -ne 0) { throw 'Create restore database failed' }
pg_restore --exit-on-error -h 127.0.0.1 -p $ndPort -U $ndOwner -d $ndRestore $ndBackup
if ($LASTEXITCODE -ne 0) { throw 'Restore failed' }
```

用恢复库核对表结构、代表性记录、角色授权及旧版应用所需数据。切回对应的旧版程序前，逐项核对升级后产生的写入。备份只包含备份时已有的记录。
