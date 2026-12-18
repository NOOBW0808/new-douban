"""P02: normalize the offline movie archives. Run from any working directory."""
from datetime import date, datetime
import json
from pathlib import Path
import re
import sys
import unicodedata

if __package__:
    from . import collect
else:
    import collect

OUT = collect.RAW.parent / 'clean'
BASELINE = {'movies': 40, 'releases': 75, 'directors': 50, 'genres': 104, 'comments': 200}


def text(value, field, paragraphs=False):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{field} 为空或非文本')
    value = unicodedata.normalize('NFC', value)
    if paragraphs:
        return '\n'.join(' '.join(line.split()) for line in value.splitlines() if line.strip())
    return ' '.join(value.split())


def release(value):
    value = text(value, 'release')
    match = re.fullmatch(r'(\d{4}-\d{2}-\d{2})\((.+)\)', value)
    if not match:
        raise ValueError(f'发行日期格式待核对 {value}')
    day = date.fromisoformat(match[1])
    label = text(match[2], 'release.label')
    # Keep the full label, including joint releases and edition details.
    kind = next((k for k in ('首映', '重映', '电影节', '特别版') if k in label), '地区')
    return dict(date=day.isoformat(), label=label, kind=kind)


def normalize(result):
    if result['missing']:
        raise ValueError('缺失或无效字段 ' + ', '.join(result['missing']))
    src, f = result['source'], result['fields']
    if src['method'] != 'offline' or src['time_source'] != 'file_mtime_utc':
        raise ValueError('来源方法或时间依据与 P01 不符')
    if datetime.fromisoformat(src['retrieved_at']).utcoffset() is None:
        raise ValueError('保存时间缺少时区')
    year, *dates = f['year_or_release']
    match = re.fullmatch(r'\((\d{4})\)', text(year, 'year'))
    if not match or not dates:
        raise ValueError('缺少独立年份或发行日期，回查原页')
    rating = f['rating']
    if (rating['worst'], rating['best']) != ('2', '10'):
        raise ValueError('未核实 2–10 原始量表')
    value = float(rating['value'])
    if not 2 <= value <= 10:
        raise ValueError('评分超出原始量表')
    comments = []
    for item in f['comments']:
        cid = item['source_id']
        if not isinstance(cid, str) or not re.fullmatch('[0-9]+', cid):
            raise ValueError('缺少有效短评来源编号')
        comments.append(dict(source_id=cid, source='douban_movie', source_url=src['url'],
                             text=text(item['text'], f'comments.{cid}', paragraphs=True)))
    return dict(source=dict(site='douban_movie', **src), title=text(f['title'], 'title'),
                year=int(match[1]), releases=[release(d) for d in dates],
                directors=[text(d, 'director') for d in f['directors']],
                genres=[text(g, 'genre') for g in f['genres']],
                summary=text(f['summary'], 'summary', paragraphs=True),
                rating=dict(value=value, worst=int(rating['worst']), best=int(rating['best']),
                            source=rating['source']), comments=comments)


def clean(folders):
    movies, owners, issues = {}, {}, []
    raw = duplicates = rejected = 0
    for folder in folders:
        raw += 1
        try:
            # inspect checks subject ID, URL, page metadata, bytes and SHA-256.
            data = collect.inspect(folder)
            movie = normalize(data)
            sid = movie['source']['subject_id']
            if sid in movies:
                if movies[sid] != movie:
                    raise ValueError('同一作品来源编号存在不同版本，须复核')
                duplicates += 1
                issues.append(dict(subject_id=sid, category='duplicate', reason='相同作品快照已保留'))
                continue
            ids = [c['source_id'] for c in movie['comments']]
            if len(ids) != len(set(ids)):
                raise ValueError('片内短评来源编号重复')
            for cid in ids:
                if cid in owners:
                    raise ValueError(f'短评编号 {cid} 与作品 {owners[cid]} 冲突')
            owners.update(dict.fromkeys(ids, sid))
            movies[sid] = movie
        except (OSError, ValueError, TypeError, KeyError) as exc:
            rejected += 1
            issues.append(dict(subject_id=folder.name, category='rejected', reason=str(exc)))
    rows = [movies[sid] for sid in sorted(movies, key=int)]
    counts = {'movies': len(rows)}
    for key in ('releases', 'directors', 'genres', 'comments'):
        counts[key] = sum(len(row[key]) for row in rows)
    return rows, issues, dict(raw=raw, duplicates=duplicates, rejected=rejected, **counts)


def write_json(path, contents):
    payload = json.dumps(contents, ensure_ascii=False, allow_nan=False, indent=2)
    path.write_text(payload + '\n', encoding='utf-8', newline='\n')


def main():
    folders = sorted(p for p in collect.RAW.iterdir() if p.is_dir() and re.fullmatch('[0-9]+', p.name))
    movies, issues, counts = clean(folders)
    for name, expected in BASELINE.items():
        if counts[name] != expected:
            issues.append(dict(category='baseline', field=name, expected=expected, actual=counts[name]))
    OUT.mkdir(parents=True, exist_ok=True)
    write_json(OUT / 'exceptions.json', issues)
    print(json.dumps(counts, ensure_ascii=False))
    if any(item['category'] != 'duplicate' for item in issues):
        print('核对未通过，详见 exceptions.json。本次未更新 movies.json。', file=sys.stderr)
        return 1
    write_json(OUT / 'movies.json', movies)
    return 0


if __name__ == '__main__':
    sys.exit(main())
