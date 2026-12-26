# 电影样本的来源、清洗与入库

[数据目录](../data/README.md)列出随仓库提供的清洗文件、来源元数据和复验入口。

**40 部电影全部来自 2026 年 12 月 17 日用浏览器保存的豆瓣电影公开详情页。** 早期脚本请求详情页遇到 HTTP 302，未跟随跳转，随后停止在线采集。在线探查没有取得本批样本。实际流程是浏览器保存主页面，程序离线提取字段、清洗，再整批导入 PostgreSQL。

课程要求从豆瓣爬取少量公开数据，提交采集、清洗、导入脚本和清洗文件，并将样本全部入库。本项目只选电影，以详情页的电影类型作为标签。浏览器保存这一步需要人工操作，现有证据能复核保存后的处理过程，不能证明脚本在线抓取成功。

## 一部电影如何入库

以[《霸王别姬》的来源记录](../data/raw/1291546/source.json)为例。在[清洗文件](../data/clean/movies.json)中查条目号 `1291546`，可对照[导入日志](testing/evidence/import.txt)中的同一编号。片名、年份、简介和参考分随来源快照保存，发行、导演、类型和短评分别按原顺序保存。

| 核对项 | 《霸王别姬》 | 全批入库结果 |
|---|---|---|
| 作品与快照 | 条目号 1291546，1993 年，第 1 版 | `works` 40 部，`source_snapshots` 40 份，均有片名、年份和简介 |
| 发行 | 1993-07-26（中国大陆）、1993-01-01（中国香港） | `work_releases` 75 条，保留原日期与地区或场次说明 |
| 导演 | 陈凯歌 | `work_directors` 50 条署名，按作品计次，同名不推断为同一人 |
| 类型 | 剧情、爱情、同性 | `tags` 18 种，`work_tags` 104 条关联 |
| 来源评分 | 9.6，页面明示量表为 2–10 | 40 份，保存在快照的 `source_rating` 列 |
| 来源短评 | 5 条，保留原编号和正文 | `source_comments` 200 条，每部 5 条，200 个不同编号 |

**来源分和站内投票分开统计。** 仅导入这批样本后，40 部电影的站内票数均为 0，均分为 `NULL`。默认本地启动还会执行[演示脚本](../scripts/seed_demo.py)，由两个不可登录的演示账号另写入 80 票和 80 条合成短评。此时《霸王别姬》有两张 5 星票，站内均分为 5.0，豆瓣参考分仍为 9.6。演示票计入站内统计和榜单。见[演示数据说明](demo-seed.md)、[重跑测试](testing/evidence/test_seed_demo.txt)和[数据库专项复核](database-verification.md)。

## 从原件到数据库的检查

1. **核对原页。** [批量脚本](../scripts/p01_batch.py)核对浏览器保存网址、`og:url` 和条目号，逐字节比较主页面与归档。[解析脚本](../scripts/collect.py)检查文件长度、SHA-256 和页面结构。40 份元数据均为 `offline`，`retrieved_at` 取原文件最后修改时间的 UTC 值（`file_mtime_utc`），只能估计保存时间。
2. **核对七类字段。** 逐片比对名称、年代和发行日期、导演、类型、简介、评分、短评。8 部电影有展开版简介，优先取全文。参考分取自 JSON-LD 的 `aggregateRating`，与页面显示分交叉核对。短评按来源编号和正文逐条比对。
3. **清洗与去重。** [清洗脚本](../scripts/clean.py)将文本统一为 Unicode NFC，整理空白并保留正文段落，校验日期和原评分量表。同一条目完全相同的记录只保留一份，并记录重复项。同号内容冲突、短评编号重复或必要字段缺失均记入[异常清单](../data/clean/exceptions.json)。本批清单为 `[]`。
4. **整批写入并读回。** [导入脚本](../scripts/import_data.py)默认校验内置清洗文件的 SHA-256、空异常清单和 40 个不同条目号。按站点和条目号定位作品，再按网页摘要识别快照。提交前逐片读回字段及子表顺序。首次导入为 `COMMIT 40 new 40`，重复导入为 `COMMIT 40 new 0`，七张表的行数均未变。[回滚测试](testing/evidence/import_check.txt)中，第二条记录缺评分或同摘要片名冲突时，整批回滚。追加数据用下面的 `--batch` 入口。

## 如何复核

| 手头材料 | 可做的检查 | 已记录的结果 |
|---|---|---|
| 仓库内的元数据与清洗文件 | [T1-01M](../tests/acceptance/setup.py) 逐片比较来源元数据 | [40 份匹配](testing/evidence/acceptance.txt)，未读取 HTML |
| 临时合成网页 | 在仓库根目录运行 `python -B -X utf8 -m tests.source_check` | [离线测试通过](testing/evidence/source_check.txt)，覆盖摘要变化、缺失量表、编号冲突等情形 |
| 本地留存的 40 份原始 HTML 和配套元数据 | 对各归档目录调用 `scripts.clean.clean(folders)`，与交付的电影数组逐字段比较 | [原件重放记录](testing/source-replay.json)显示输入 40 份、输出 40 部、重复 0、拒绝 0，`issues=[]`，`all_fields_equal=true` |

仓库随附[逐片元数据](../data/raw/)和清洗结果，日常建库可直接导入。要检查选定提交中每个条目都有 `source.json`，运行[提交文件核对](README.md#核对交付提交)。复验网页字节需要本地留存的原件。请在独立副本中按[依赖清单](../requirements.txt)准备环境，再把对应主页面放在各自的 `data/raw/<条目号>/page.html`，与 `source.json` 配对。运行 `python -B -X utf8 -m scripts.clean` 会写入清洗目录。

## 导入内置样本

在仓库根目录按[分步运行](../README.md#分步运行)准备虚拟环境和 PostgreSQL，再依次执行以下命令。建库输出 `Ready douban_real` 后执行导入。

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -B -X utf8 -m scripts.local_db setup
if ($LASTEXITCODE -ne 0) { throw 'Database setup failed' }
& $py -B -X utf8 -m scripts.import_data
```

导入脚本以加载角色连接本项目的 `douban_real`。终端列出七张来源表的 `before` 和 `after` 行数，以及每部电影的来源号、作品号、快照号、版号、`new` 或 `reuse` 和字段核对结果。失败时先看错误中的行号、条目号和字段。摘要或异常清单校验失败时，检查仓库内置文件是否与当前代码版本配套。缺 `works` 表或连接失败时，回到[启动检查](../README.md#启动失败时检查什么)确认集群和建表结果。

## 追加批次

用已核实的来源准备与[内置电影文件](../data/clean/movies.json)同结构的非空 JSON 数组。文件名换成实际路径，在现行库已建好且数据库运行时执行。

```powershell
.\.venv\Scripts\python.exe -B -X utf8 -m scripts.import_data --batch .\movies-next.json
```

| 位置 | 输入 |
|---|---|
| `source` | `site` 为 `douban_movie`，`subject_id` 为数字字符串，`url` 为同一条目的规范详情网址。另需整数 `bytes`、带时区的 `retrieved_at`、`time_source`、`method`、原页面的 64 位小写十六进制 `sha256` |
| 作品 | `title`、整数 `year`、`summary` |
| 发行、导演和类型 | `releases` 数组内每项有 `date`、`label`、`kind`。`directors` 和 `genres` 是文本数组，这三类数组均须非空，导入时按数组顺序记位置 |
| 来源评分与短评 | `rating` 含 `value`、`worst=2`、`best=10` 和定位原分的 `source`。非空 `comments` 数组中的每项有 `source_id`、`text`，另有与归属来源一致的 `source` 和 `source_url` |

追加时提供原页摘要和字段，脚本校验结构并与已存快照比较。已有条目的新摘要生成下一版，重复摘要需要字段及顺序一致。同号同摘要但字段冲突时，根据错误回查原件，再提交整个批次。新版本保留旧快照，站内内容继续指向同一个 `work_id`。[追加与重跑证据](testing/evidence/batches.txt)记录了增加作品和版本、冲突回滚、重放、重启后的结果。

## 原件重放命令

在单独副本中准备配对的 40 份本地 HTML 与元数据，按[快速启动](../README.md#快速启动)安装依赖。在副本的仓库根目录核对原件并重新清洗。第一条命令从浏览器保存主页面的目录逐页比对已配对的归档，原件的修改时间须与元数据中的时间一致。只有配对归档时，可直接执行清洗命令。

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -B -X utf8 .\scripts\p01_batch.py 'D:\douban-saved-pages'
if ($LASTEXITCODE -ne 0) { throw 'Original-page verification failed' }
& $py -B -X utf8 -m scripts.clean
```

原件核对报错时，根据文件名检查网址、条目号和配对文件是否一致。清洗过程会重写 `exceptions.json`，有拒绝项或批次计数不符时保留原 `movies.json`。重放后可将生成结果与交付文件逐字段对照，已记录的结果见[原件重放记录](testing/source-replay.json)。
