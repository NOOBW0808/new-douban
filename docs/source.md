# 样本来源与清洗

本批数据来自 2026 年 12 月 17 日在浏览器中保存的 40 个豆瓣电影公开详情页。早期在线采集请求遇到 HTTP 302 后停止，实际样本全部由离线解析取得。保存时间采用原文件修改时间的 UTC 值，只是估计值。

| 环节 | 输入与检查 | 结果 |
|---|---|---|
| [采集与解析](../scripts/collect.py) | [批量核对](../scripts/p01_batch.py)检查页面条目号、网址、文件大小、SHA-256 与结构化字段 | 40 个来源编号，每个保留一份 [source.json](../data/raw/1291546/source.json) |
| [清洗](../scripts/clean.py) | 文本做 NFC 归一化，检查必需字段、日期、量表、署名、分类与短评序号 | [40 部电影](../data/clean/movies.json)，[异常清单](../data/clean/exceptions.json)为空 |
| [导入](../scripts/import_data.py) | 同一事务按站点和条目号定位作品，核对快照与子表，失败回滚 | 75 条发行记录、50 条导演署名、104 条类型关联、40 份来源评分、200 条来源短评 |
| [演示互动](demo-seed.md) | [脚本](../scripts/seed_demo.py)为两名不可登录的示例用户插入合成内容 | 80 票、80 条短评，重跑无重复 |

启动只读清洗结果。仓库附带每个条目的来源元数据，便于核对网址、时间和摘要。原始网页与浏览器资源留在本地。测试 T1-01M 逐片核对元数据，无法单独验证原始网页字节。

仅复查原件时，使用独立副本，先按 `requirements.txt` 安装依赖（已包含 beautifulsoup4 4.15.0），并把每份相同的原档放回 `data/raw/条目号/page.html`，保留配套的 `source.json`。运行 `python -X utf8 scripts/clean.py` 或 `python -X utf8 -m scripts.clean` 会重新生成清洗文件。导入程序固定校验本批文件摘要，其他样本不能直接替换。

`python -B -X utf8 -m tests.source_check` 使用临时合成网页检查离线归档、解析、清洗、去重和摘要校验，不访问网络，也不改动现有数据。完整隔离回归已包含该检查。
