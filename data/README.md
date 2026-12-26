# 电影数据

日常建库直接使用 [40 部电影的清洗文件](clean/movies.json)。它与来源元数据一起保留在仓库，启动无需访问豆瓣。

| 文件或目录 | 用途 |
| --- | --- |
| [`clean/movies.json`](clean/movies.json) | 内置导入批次，包含作品、发行、导演、类型、简介、来源评分和短评 |
| [`clean/exceptions.json`](clean/exceptions.json) | 清洗异常清单。内置批次要求清单为空 |
| `raw/<条目号>/source.json` | 逐片记录条目网址、字节数、摘要和保存时间来源，可先查看[《霸王别姬》的元数据](raw/1291546/source.json) |
| `raw/<条目号>/page.html` | 与元数据配对的本地网页原件，用于逐字节复核和重放。原件另行留存，仓库随附元数据和清洗结果 |
| [演示数据脚本](../scripts/seed_demo.py) | 可选的站内评分和短评，由两个演示账号生成并计入站内统计。豆瓣参考分和来源短评存入来源快照 |

## 按任务运行

先按[快速启动](../README.md#快速启动)安装依赖，再在仓库根目录设置 `$py = '.\.venv\Scripts\python.exe'`。在独立副本中重放清洗，因为清洗会写入 `data/clean/`。

| 要做的事 | Python 模块入口 |
| --- | --- |
| 归档或检查单张已保存的 HTML | [`scripts.collect`](../scripts/collect.py) 的 `save` 和 `inspect` 子命令，参数见 `& $py -m scripts.collect save --help` 和 `& $py -m scripts.collect inspect --help` |
| 按目录核对浏览器原件 | [批量核对脚本](../scripts/p01_batch.py)接收浏览器保存主页面的目录，运行示例见[原件重放](../docs/source.md#原件重放命令) |
| 从配对归档重新清洗 | `& $py -B -X utf8 -m scripts.clean`。原件需按条目号与各自的 `source.json` 配对 |
| 将内置电影导入 PostgreSQL | [建库后](../README.md#分步运行)运行 `& $py -B -X utf8 -m scripts.import_data` |
| 追加自己的清洗批次 | `& $py -B -X utf8 -m scripts.import_data --batch .\movies-next.json`，将文件名换成实际路径。字段和版本规则见[追加批次](../docs/source.md#追加批次) |
| 为新库加入演示评分和短评 | 导入电影后运行 `& $py -B -X utf8 -m scripts.seed_demo`，数量和冲突检查见[演示数据说明](../docs/demo-seed.md) |

查看[来源、清洗及入库说明](../docs/source.md)可以沿一个条目核对原件、清洗数据与入库结果。[原件重放记录](../docs/testing/source-replay.json)保存了对 40 部电影逐字段比对的结果。要核对某次提交是否带齐 40 份元数据，运行[提交文件核对](../docs/README.md#核对交付提交)，清单从该提交内的电影 JSON 生成。
