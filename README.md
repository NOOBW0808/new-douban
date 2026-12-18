# 新豆瓣 · 电影评分与兴趣社区

用 FastAPI 和 PostgreSQL 实现的本地电影社区。游客可以按片名、多种类型查找电影，查看详情与榜单。登录后可以标记、打分、写短评、整理片单、点赞和关注其他用户。页面由同一服务提供，无需前端构建。仓库附带 40 部电影的清洗数据，日常运行无需访问豆瓣。

## 快速导航

| 查看内容 | 入口 |
|---|---|
| 数据库设计与建表 | [需求、字段字典、索引与 SQL 示例](docs/database-design.md) · [ER 图](docs/diagrams/er.svg) · [建表](db/schema.sql) · [授权](db/grants.sql) |
| 样本与演示数据 | [来源说明](docs/source.md) · [电影数据](data/clean/movies.json) · [来源导入](scripts/import_data.py) · [演示账号](docs/demo-seed.md) |
| 系统与接口 | [服务入口](app/main.py) · [电影页面](app/web/index.html) · [33 个业务接口](docs/api.md) |
| 测试代码 | [集成与升级验收](tests/p16/__main__.py) · [查询计划实验](tests/catalog_plans.py) |

## 快速启动

在 Windows 普通用户的 PowerShell 中进入仓库根目录。已验证 Python 3.14.7 和带 ICU 的 PostgreSQL 14.24。把 PostgreSQL 的 bin 加入 PATH，确保 `initdb`、`pg_ctl`、`psql`、`createdb` 可用，且数据库提供 `und-x-icu` 排序规则。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\scripts\local.ps1 run
```

在浏览器打开 [http://127.0.0.1:8000/](http://127.0.0.1:8000/)。搜索“比尔”可找到《杀死比尔》。注册后另行登录，即可给影片评分和写短评。按 Ctrl+C 停止网站，再用 `.\scripts\local.ps1 stop` 关闭数据库。

[启动脚本](scripts/local.ps1)会创建本项目专用的本地集群与 `douban_real` 数据库，执行建表、授权和两次导入，再启动网站。重复运行会复用已有数据。现行 P17 使用 16 张表。已有 P15 或 P16 库先阅读[升级说明](docs/upgrade-p17.md)。脚本支持 `-PgBin 'D:\PostgreSQL\14\bin'` 指定工具目录，`-WebPort 8080` 更换网站端口。

| 命令 | 作用 |
|---|---|
| `.\scripts\local.ps1 setup` | 建库、导入电影和演示互动 |
| `.\scripts\local.ps1 run` | 完成初始化并启动网站 |
| `.\scripts\local.ps1 test` | 在独立临时集群运行回归测试，结束后释放集群 |
| `.\scripts\local.ps1 stop` | 关闭当前项目的本地数据库，保留数据 |

## 分步运行

如需单独控制导入步骤，安装依赖后依次执行以下命令。仅使用豆瓣来源数据时可跳过 `scripts.seed_demo`。

```powershell
$py = '.\.venv\Scripts\python.exe'
Remove-Item Env:NEWDOUBAN_PROFILE -ErrorAction SilentlyContinue
& $py -B -X utf8 -m scripts.local_db setup
& $py -B -X utf8 -m scripts.import_data
& $py -B -X utf8 -m scripts.seed_demo
& $py -B -X utf8 -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

在另一个终端检查 `Invoke-RestMethod http://127.0.0.1:8000/health` 和 `(Invoke-RestMethod http://127.0.0.1:8000/api/works).total`，初次导入后应有 40 部。网站默认使用 [real 配置](.env.example)。集群、随机端口与本地口令放在用户目录下，Windows 路径为 `%LOCALAPPDATA%\NewDouban\<项目路径摘要>`。移动项目或重新克隆会使用独立数据目录。

## 追加电影或新版本

先执行一次 `.\scripts\local.ps1 setup`。将清洗结果按 [样本文件](data/clean/movies.json) 的结构存为非空 JSON 数组，在项目根目录执行以下命令，将路径换成实际文件。

```powershell
.\.venv\Scripts\python.exe -B -X utf8 -m scripts.import_data --batch .\movies-next.json
```

每条须包含来源、片名、年份、简介、原分以及非空的发行、导演、类型、来源短评数组。`source.sha256` 是原页面摘要，追加时由数据提供方给出。相同作品的新摘要按文件顺序追加版本，重复摘要逐字段核对后复用。任一行缺项、冲突或违反约束会让整批回滚。成功时输出版本、`new` 或 `reuse` 和提交总数。再次运行 `setup` 或 `run` 会复核内置样本并保留追加数据。

## 数据与规则

- 40 份豆瓣参考分与 200 条来源短评按快照保留。两名不可登录的演示用户另有 80 条评分和 80 条短评，计入站内统计。
- 多选类型时，最新完整快照须匹配全部所选类型。榜单依次按未舍入均分、票数降序排列，二者相同才并列。
- 同一人对同一影片有一票，主动改分才会更新。可以写多条独立短评。关注后能看到作者全部现存评分和短评，取关后从动态中隐藏。
- 用户名忽略大小写并保留显示写法。同一用户的片单名称去除首尾空白后唯一。简介和推荐语可以留空或修改，重复加片保留已有推荐语。

## 项目结构

```text
app/       FastAPI 服务、业务模块、网页和静态资源
data/      clean 中的电影样本与 raw 中的来源元数据
db/        建表、角色授权及旧库升级 SQL
docs/      数据库设计、ER 图、接口和数据来源说明
scripts/   采集、清洗、建库、导入和本地运行脚本
tests/     SQL 校验、接口、并发、升级和查询计划实验
```

## 测试

运行 `.\scripts\local.ps1 test` 可执行隔离回归。测试代码包含离线来源解析与清洗、导入、账号、检索、评分、约束、统计、社区互动、并发与升级检查。来源解析也可单独执行 `python -B -X utf8 -m tests.source_check`，使用临时合成网页，不访问网络。新生成的结果写入仓库同级的 `NewDouban-materials/test-runs/`，终端显示完整位置。

另运行 `python -B -X utf8 -m tests.catalog_plans` 可在临时库对照旧查询、检查实际索引路径，并从原始投票独立核对 10,040 部电影的名次。见[数据分布、耗时与适用范围](docs/query-plans.md)。
