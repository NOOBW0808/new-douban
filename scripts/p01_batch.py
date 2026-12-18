"""Archive saved movie pages on request and verify them against the original HTML."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
from html import unescape
import json
from pathlib import Path
import re
import sys

import collect


def saved_url(raw):
    marker = re.search(r'<!-- saved from url=\(\d+\)(\S+) -->', raw[:1024])
    if not marker:
        raise ValueError('缺浏览器保存网址')
    url = marker[1]
    sid = collect.subject_id(url)
    og = re.findall(r'<meta property="og:url" content="([^"]+)"', raw)
    if len(og) != 1 or collect.subject_id(og[0]) != sid:
        raise ValueError('og:url 与保存网址不符')
    if re.search(r'logout|nav-user-account|name="ck"', raw):
        raise ValueError('发现可能的账号信息，需人工复核')
    return url


def compare(raw, fields, url):
    """Independent source-line checks for this browser's saved HTML layout."""
    def find(pattern):
        return [unescape(x) for x in re.findall(pattern, raw, re.S)]

    def line(pattern):
        match = re.search(pattern, raw)
        if not match:
            raise ValueError('缺少原文定位 ' + pattern)
        return str(raw.count('\n', 0, match.start()) + 1)

    title = find(r'property="v:itemreviewed">([^<]+)</span>')
    years = find(r'<span class="year">([^<]+)</span>')
    dates = find(r'property="v:initialReleaseDate" content="([^"]+)"')
    directors = find(r'rel="v:directedBy">([^<]+)</a>')
    genres = find(r'property="v:genre">([^<]+)</span>')
    full = 'class="all hidden"' in raw
    selector = 'class="all hidden"' if full else 'property="v:summary"'
    summaries = find('<span ' + selector + r'>(.*?)</span>')
    comments = re.findall(r'<div class="comment-item" data-cid="(\d+)">.*?'
                          r'<span class="short">(.*?)</span>', raw, re.S)
    ids = [cid for cid, _ in comments]
    source_ids = find(r'class="comment-item" data-cid="(\d+)"')
    scripts = re.findall(r'<script type="application/ld\+json">(.*?)</script>', raw, re.S)
    if len(scripts) != 1:
        raise ValueError('无法唯一定位电影 JSON-LD')
    movie = json.loads(scripts[0], strict=False)
    if movie['@type'] != 'Movie' or collect.BASE + movie['url'] != url:
        raise ValueError('结构化来源不符')
    names = [unescape(d['name']) for d in movie['director']]
    rating = fields['rating']
    visible = find(r'property="v:average">([^<]+)</strong>')
    best = find(r'property="v:best" content="([^"]+)"')
    checks = {
        'title': title == [fields['title']] == [unescape(movie['name'])],
        'year_or_release': years + dates == fields['year_or_release']
                           and any(d.startswith(movie['datePublished']) for d in dates),
        'directors': directors == fields['directors'] and len(names) == len(directors)
                     and all(n.startswith(d) for n, d in zip(names, directors)),
        'genres': genres == fields['genres'] == movie['genre'],
        'summary': [s.replace('<br>', '') for s in summaries] == [fields['summary']],
        'rating': visible == [str(rating['value'])] and len(best) == 1
                  and float(best[0]) == float(rating['best'])
                  and all(find(r'"' + key + r'"\s*:\s*"([\d.]+)"') == [str(rating[name])]
                          for key, name in [('ratingValue', 'value'), ('bestRating', 'best'),
                                            ('worstRating', 'worst')]),
        'comments': ids == source_ids and len(ids) == len(set(ids))
                    and fields['comments'] == [dict(source_id=k, text=unescape(v)) for k, v in comments],
    }
    failed = [key for key, ok in checks.items() if not ok]
    if failed:
        raise ValueError('原文不符 ' + ', '.join(failed))
    positions = [line(p) for p in ('v:itemreviewed', 'class="year"', 'v:initialReleaseDate',
                                    'v:directedBy', 'v:genre', selector, '"ratingValue"', 'v:average')]
    return dict(lines='/'.join(positions), ids=ids, full=full, dates=len(dates))


def process(path, root, save=False):
    blob = path.read_bytes()
    raw = blob.decode('utf-8-sig')
    url = saved_url(raw)
    sid = collect.subject_id(url)
    folder = root / sid
    stamp = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat()
    created = False
    if not folder.exists() and save:
        collect.archive(blob, url, stamp, 'offline', root, time_source='file_mtime_utc')
        created = True
    if (folder / 'page.html').read_bytes() != blob:
        raise ValueError('同编号原件不同，保留现有归档')
    result = collect.inspect(folder)
    src = result['source']
    if (src['url'], src['method'], src['time_source'], src['retrieved_at']) != (
            url, 'offline', 'file_mtime_utc', stamp):
        raise ValueError('保存网址、方式或时间证据不同，保留现有归档')
    if result['missing']:
        raise ValueError('缺失或异常 ' + ', '.join(result['missing']))
    fields = result['fields']
    evidence = compare(raw, fields, url)
    return dict(file=path.name, src=src, title=fields['title'], rating=fields['rating'],
                directors=len(fields['directors']), genres=len(fields['genres']),
                created=created, **evidence)


def report(rows):
    lines = ['# P01 离线原件逐片核查', '',
             '仅列已通过原文比对的主页面。每行七类字段均相符。每个编号链接到归档元数据。'
             '原件位于 movies/，对应归档位于 data/raw/编号/page.html。'
             '时间为原件最后写入时间估计值（UTC），采集方式为 offline。', '',
             '| 条目 | 主文件 | 保存时间估计 | 字节 | SHA-256 |',
             '|---|---|---|---:|---|']
    for row in rows:
        s = row['src']
        sid = s['subject_id']
        lines.append(f"| [{sid}](../data/raw/{sid}/source.json) | {row['file']} | "
                     f"{s['retrieved_at']} | {s['bytes']} | {s['sha256']} |")
    lines += ['', '## 七项核对与原文位置', '',
              '片名链接为浏览器保存的网址。数量依次为发行日期（不含年份）、导演、类型。'
              '原文行号依次为片名、年、日期、导演、类型、简介、结构化评分、显示分。'
              '简介按完整正文所在节点定位。每条短评均核对编号与全文，按编号在原件中搜索 data-cid 可定位。', '',
              '| 编号 | 片名 | 日期/导演/类型 | 简介节点 | 评分（原量表） | 原文行号 | 短评编号 |',
              '|---|---|---|---|---|---|---|']
    for row in rows:
        s, r = row['src'], row['rating']
        node = 'all hidden' if row['full'] else 'v:summary'
        lines.append(f"| {s['subject_id']} | [{row['title']}]({s['url']}) | "
                     f"{row['dates']}/{row['directors']}/{row['genres']} | {node} | "
                     f"{r['value']}（{r['worst']}–{r['best']}） | {row['lines']} | "
                     f"{'、'.join(row['ids'])} |")
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--save', action='store_true', help='仅新增不存在的原始档案')
    parser.add_argument('--report', type=Path, help='全部通过后写入核对报告')
    args = parser.parse_args()
    paths = sorted(p for p in args.directory.iterdir() if p.is_file()
                   and p.suffix.lower() in ('.html', '.htm'))
    rows = {}
    failed = duplicates = 0
    for path in paths:
        try:
            row = process(path, collect.RAW, args.save)
            sid = row['src']['subject_id']
            if sid in rows:
                duplicates += 1
                print('重复原件', sid, path.name)
            else:
                rows[sid] = row
        except (OSError, ValueError, KeyError) as exc:
            print(path.name, exc, file=sys.stderr)
            failed += 1
    data = list(rows.values())
    created = sum(r['created'] for r in data)
    ids = [cid for r in data for cid in r['ids']]
    print(f'files={len(paths)} unique={len(rows)} new={created} reused={len(rows)-created} '
          f'duplicates={duplicates} failed={failed}')
    print('dates directors genres expanded comments distinct_comments:',
          *(sum(r[k] for r in data) for k in ('dates', 'directors', 'genres', 'full')),
          len(ids), len(set(ids)))
    for k in ('directors', 'genres', 'dates'):
        print(k, dict(sorted(Counter(r[k] for r in data).items())))
    extra = {p.name for p in collect.RAW.iterdir() if p.is_dir() and p.name.isdigit()} - rows.keys()
    if extra:
        print('未匹配原件的归档', sorted(extra))
    if not rows or failed or extra:
        return 1
    if args.report:
        args.report.write_text(report(data), encoding='utf-8', newline='\n')
        print('report sha256', hashlib.sha256(args.report.read_bytes()).hexdigest())
    return 0


if __name__ == '__main__':
    sys.exit(main())
