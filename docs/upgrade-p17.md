# 升级到 16 张表的 P17

新库直接执行 `scripts/local.ps1 setup`。已有 P17 库运行 `.\scripts\local.ps1 setup` 或 `run` 会自动补建[片名 GIN 索引](../db/upgrade_search.sql)，可重复执行。自管库由所有者在 P17 结构就绪后执行该 SQL。首次建索引期间可能阻塞对来源快照的写入，建议避开导入时段。旧版本的表结构需手动升级。P15 先按 [P16 说明](upgrade-p16.md) 升级，再执行下列步骤。P16 只执行本页步骤。

停掉网站和采集任务。升级保留评分和短评当前值、发表号、点赞、片单、当前关注及其开始时间。旧编辑版本、已结束的关注记录和临时导演编号只保留在备份中。导演姓名和顺序按快照保留。新接口不再返回 `director_id` 和 `version_seq`。

在项目根目录激活虚拟环境，使用项目自带集群时执行以下 PowerShell 命令。备份放在项目外，先验证备份目录可读，命令出错时停止。

```powershell
python -m scripts.local_db start
if ($LASTEXITCODE) { throw 'start failed' }
python -m scripts.upgrade_p17
if ($LASTEXITCODE) { throw 'upgrade failed' }
.\scripts\local.ps1 setup
```

[升级脚本](../db/upgrade_p17.sql) 在事务内复制来源分和署名，保留当前关注。缺少原分或等待锁超过 5 秒会中止并回滚。先核查缺项，不能以站内平均分代替来源分。升级完成后核对电影详情、个人记录和双向关注。重复运行 setup 可重新授权及核对数据。

自管 PostgreSQL 请先备份目标库及角色，使用库所有者在目标 P16 库单独执行 SQL 文件，再按 [授权模板](../db/grants.sql) 为自定义角色授权。提交后若要退回旧版，在单独空库用 pg_restore 恢复升级前备份，核对新增写入后切回对应的旧版程序。
