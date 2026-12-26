# PostgreSQL 建库、授权与升级

本目录的 SQL 按目标库的状态选用。执行命令时从仓库根目录进入，先按[快速启动](../README.md#快速启动)准备 Python 依赖和支持 `und-x-icu` 的 PostgreSQL。

| 目标或现状 | SQL 和执行身份 | 项目入口与核对 |
| --- | --- | --- |
| 空库建立现行 P17 结构 | 库及对象所有者运行 [schema.sql](schema.sql)，一次建齐 16 张表、约束、触发器、统计视图和片名 GIN 索引 | [本地建库脚本](../scripts/local_db.py)在 `setup` 中发现 `public.works` 缺失时加载。建表后做[结构核对](#核对结构与权限) |
| 给 P17 库配置运行角色 | 所有者把 [grants.sql](grants.sql) 中的 `{app}`、`{loader}` 替换为已创建的角色标识符，再执行各条授权 | 本地 `setup` 代入 `nd_real_app` 和 `nd_real_loader` 并执行。按[角色权限实测](../docs/database-verification.md#3-直接写入与并发)核对可写范围 |
| P15 升到 P16 | P15 对象所有者备份后执行 [upgrade_p16.sql](upgrade_p16.sql)。脚本检查历史自赞、重名及评分列类型，目标库须有对应的项目应用角色 | [P15 → P16 指南](../docs/upgrade-p16.md)给出 `psql` 命令、版本识别和升级后检查。核对成功再执行下一步 |
| P16 升到 P17 | P16 对象所有者备份后执行 [upgrade_p17.sql](upgrade_p17.sql)。脚本把来源评分和导演姓名归入快照结构，迁移有效关注 | [项目迁移程序](../scripts/upgrade_p17.py)专用于本地 `douban_real`，先备份并核对清单，再执行 SQL。自管库的执行、核对和恢复步骤见 [P16 → P17 指南](../docs/upgrade-p17.md) |
| P17 已有库缺片名字符索引 | `source_snapshots` 所有者运行 [upgrade_search.sql](upgrade_search.sql)，可重复执行。建索引期间可能阻塞快照写入 | 本地 `setup` 检查表数后执行补建；自管库命令见[旧库升级指南](../docs/upgrade-p17.md#自管-postgresql)。核对索引定义并按需复跑[检索实验](../docs/testing/performance.md) |

## 本地建库和授权

在已安装运行依赖的 Python 环境中运行以下命令，只准备数据库和角色。出现 `Ready douban_real` 后，可按[分步运行](../README.md#分步运行)导入电影、选装演示数据和启动网站。

```powershell
python -B -X utf8 -m scripts.local_db setup
```

本地脚本以 UTF8、C 区域设置和 `scram-sha-256` 认证初始化集群，仅监听 `127.0.0.1`。运行角色和端口由 [app/settings.py](../app/settings.py) 读取。Windows 默认使用 `%LOCALAPPDATA%\NewDouban` 下与检出路径对应的子目录保存集群状态、端口和角色凭据。应用默认连接 `douban_real`，使用 `nd_real_app`，导入使用 `nd_real_loader`。

`nd_owner` 创建目标库和角色，为运行角色授予该库的 `CONNECT`，收回 `PUBLIC` 在 `public` 上的建对象权限，再应用授权模板。`scripts/local.ps1 setup` 还会导入电影及演示互动。已有 P15 或 P16 库先按上表迁移。迁移到 P17 后再次执行本地 `setup`，补建索引并刷新授权。

使用自管 PostgreSQL 执行这些 SQL 时，先准备 UTF8 目标库和具备登录能力的应用与导入角色，确认目标库提供 `"und-x-icu"`，并配置服务器认证、库的 `CONNECT` 以及 `public` 的 `USAGE`。库所有者连接该库，从仓库根目录以 `psql -X -v ON_ERROR_STOP=1` 执行 `-f db/schema.sql`。把 `grants.sql` 渲染为使用实际角色名的 SQL，再由对象所有者在同一库的 `public` 下执行。模板里的花括号占位符由本地 Python 脚本处理，直接交给 `psql` 会报语法错。上述步骤准备自管库里的对象和权限，仓库内的应用连接函数仍从本地集群目录读取连接参数。[角色设计](../docs/database-design.md#九数据库角色与访问权限)、[应用连接设置](../app/settings.py)

## 核对结构与权限

在目标库的 `psql` 中执行下面的只读查询。现行结构的 `public` 下有 16 张普通表、`work_rating_stats` 视图和 `snapshots_chars` GIN 索引。片名索引按 Unicode NFC 规范化后的小写字符数组建索引。

```sql
SELECT current_database(), current_user, inet_server_port();
SELECT count(*) AS public_tables FROM pg_tables WHERE schemaname = 'public';
SELECT to_regclass('public.work_rating_stats') AS stats_view;
SELECT indexdef FROM pg_indexes
WHERE schemaname = 'public' AND indexname = 'snapshots_chars';
```

分别以应用和导入角色建立新连接，检查第一条查询的库名、角色和端口，再核对两类权限。应用角色可读 `work_rating_stats`、插入评分的 `user_id`、`work_id`、`stars`，不可写入来源行。导入角色可插入来源行并锁定 `works`，不可创建站内用户。对导入角色而言，`subject_id` 的列更新授权服务于行锁，触发器仍会拒绝改写原有行。[授权模板](grants.sql)、[角色实测](../docs/database-verification.md#3-直接写入与并发)

`Ready douban_real` 表示本地建库脚本完成结构准备和授权。确认连接和基本权限后，仍可用临时库的[数据库专项复核](../docs/database-verification.md)核验字段字典、外键、约束和核心查询。[升级回归日志](../docs/testing/evidence/upgrade.txt)记录旧库迁移、失败回滚和索引补建结果。
