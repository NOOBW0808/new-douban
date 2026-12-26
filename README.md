# 新豆瓣 · 电影评分与兴趣社区

用 FastAPI 与 PostgreSQL 实现的本地电影社区。游客可浏览电影、按片名和类型检索、查看详情与榜单。注册登录后可标记观影状态、打分、写短评、管理片单、点赞、关注和查看动态。网页由同一服务提供，启动时直接使用仓库内的 40 部电影样本。

## 快速启动

在 Windows PowerShell 中进入仓库根目录。已验证的环境为 Python 3.14.7 和支持 ICU 的 PostgreSQL 14.24。将 PostgreSQL 的 `bin` 目录加入 PATH，确认 `initdb --version` 和 `pg_ctl --version` 可用。项目使用 `"und-x-icu"` 排序规则。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\local.ps1 run
```

`run` 会启动项目专用的 PostgreSQL 集群，创建 `douban_real`、建表和授权、导入 40 部电影、添加演示互动，再启动网站。打开 [http://127.0.0.1:8000/](http://127.0.0.1:8000/)。如果 PostgreSQL 工具未加入 PATH，在 `run` 后加 `-PgBin 'D:\PostgreSQL\14\bin'`。网页端口占用时可加 `-WebPort 8080`，并改用对应网址。

首次启动后，在另一个 PowerShell 窗口核对健康检查和作品数。

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
(Invoke-RestMethod http://127.0.0.1:8000/api/works).total
```

健康检查应返回 `status = ok` 和 `database = postgresql`，干净库首次导入后作品数应为 40。打开首页，搜“比尔”进入《杀死比尔》。注册登录后标记“看过”、打一票、写一条短评。电影详情上的站内票数应增加 1，“我的记录”中可找到这三项。改分时票数不变，删分后票数恢复。

## 常见任务

| 想做什么 | 从哪里开始 |
| --- | --- |
| 初始化演示库，稍后再开网站 | 把启动命令末尾的 `run` 换成 `setup` |
| 单独导入电影，从零票开始测试，或启动已有库 | [分步运行](#分步运行) |
| 核对来源原件，或为电影追加来源版本 | [数据目录](data/README.md) · [追加批次](docs/source.md#追加批次) |
| 查看建表、权限和升级步骤 | [数据库目录](db/README.md) · [P15/P16 旧库升级](docs/upgrade-p17.md) |
| 核对两名用户的评分、权限与榜单 | [用内置电影复跑 API](docs/api.md#65-用内置电影复跑评分与榜单) |
| 阅读接口，运行测试或核对结果 | [API](docs/api.md) · [测试说明](docs/testing/README.md) · [合并结果](docs/testing/results.md) · [Allure](docs/testing/allure.html) · [证据索引](docs/testing/evidence/README.md) |
| 找课程材料并核对选定提交 | [文档与交付地图](docs/README.md) · [提交文件核对](docs/README.md#核对交付提交) · [AI 使用记录](docs/ai/README.md) |
| 停止本地服务 | 网站终端按 Ctrl+C，再用启动命令将 `run` 换成 `stop` |

## 分步运行

在仓库根目录按[快速启动](#快速启动)安装依赖，并把 PostgreSQL 工具加入 PATH。以下命令依次建库、导入内置电影并启动网站。导入末行首次为 `COMMIT 40 new 40`，同一批次重跑为 `COMMIT 40 new 0`。

```powershell
$py = '.\.venv\Scripts\python.exe'
$env:NEWDOUBAN_PROFILE = 'real'
& $py -B -X utf8 -m scripts.local_db setup
if ($LASTEXITCODE -ne 0) { throw 'Database setup failed' }
& $py -B -X utf8 -m scripts.import_data
if ($LASTEXITCODE -ne 0) { throw 'Source import failed' }
& $py -B -X utf8 -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

干净库只导入电影时，站内票数为 0，榜单为空。要添加演示互动，可在启动 Uvicorn 前执行 `& $py -B -X utf8 -m scripts.seed_demo`。在 40 部样本的新库上会添加 80 票和 80 条站内短评，详见[演示数据说明](docs/demo-seed.md)。已有现行库时，将 `setup` 改为 `start`，成功后直接启动 Uvicorn。

集群、数据库端口和日志位于 `%LOCALAPPDATA%\NewDouban\<项目路径摘要>`，启动时会打印位置。移动项目或在另一目录克隆后，脚本会使用对应新路径的集群。

## 启动失败时检查什么

| 现象 | 检查 |
| --- | --- |
| 找不到 `initdb` 或 `pg_ctl` | 检查 PostgreSQL 的 `bin` 目录，或用 `-PgBin` 指定安装位置 |
| `Expected 16 tables` | 核对打印的集群位置，按[旧库升级指南](docs/upgrade-p17.md)处理 |
| `P02 movies.json SHA-256` 或 `P02 exceptions` | 恢复与代码版本配套的[清洗文件](data/README.md)，自备数据走[追加批次](docs/source.md#追加批次) |
| 演示账号、内容冲突或缺快照 | 按[演示数据说明](docs/demo-seed.md#出错时检查什么)核对 |
| 端口连接被拒绝、`/health` 返回 500 或干净库作品数为 0 | 核对 Uvicorn 端口、集群 `server.log` 和导入命令末尾的 `COMMIT` |

## 项目结构

| 位置 | 职责 |
| --- | --- |
| [`app/`](app/) | FastAPI 服务、业务模块与网页 |
| [`data/`](data/README.md) | 清洗结果、来源元数据及数据使用说明 |
| [`db/`](db/README.md) | 建表、角色授权和旧库升级 SQL |
| [`scripts/`](scripts/) | 采集、清洗、建库、导入和本地运行 |
| [`tests/`](tests/) | SQL 校验、接口、并发、迁移和查询计划复验 |
| [`docs/`](docs/README.md) | 数据库设计、API、测试结果与 AI 使用记录 |
