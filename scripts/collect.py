"""P01. Archive a public HTML page separately from field inspection.

This project's online trial hit an access check. Use 'save' only with a
lawfully saved public HTML file. 'inspect' never makes a network request.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import time
from urllib import error, request, robotparser

from bs4 import BeautifulSoup

RAW = Path(__file__).resolve().parents[1] / 'data' / 'raw'
BASE = 'https://movie.douban.com'
AGENT = 'NewDoubanCourseSample/1.0 (student project; low frequency)'
FIELDS = ('title', 'year_or_release', 'directors', 'genres', 'summary', 'rating', 'comments')
LIMIT = 6 * 1024 * 1024


def subject_id(url):
    m = re.fullmatch(r'https://movie\.douban\.com/subject/([0-9]+)/?', url)
    if not m:
        raise ValueError('请提供无查询参数的豆瓣电影单部详情页网址')
    return m[1]


def read_page(blob, sid):
    """Validate the page, without executing scripts or loading assets."""
    if not blob or len(blob) > LIMIT:
        raise ValueError('HTML 为空或超出 6 MiB')
    soup = BeautifulSoup(blob.decode('utf-8-sig'), 'html.parser')
    title = soup.title.get_text(strip=True) if soup.title else ''
    if re.search(r'验证码|安全验证|访问受限|异常请求|登录豆瓣|禁止访问', title):
        raise ValueError('检测到访问限制，停止该来源')
    if not soup.select_one('h1 [property="v:itemreviewed"]'):
        raise ValueError('非预期详情页或页面结构有变，停止并人工检查')
    urls = [n.get('href') or n.get('content') or '' for n in
            soup.select('link[rel="canonical"],meta[property="og:url"]')]
    urls.extend(doc['url'] for doc in movie_metadata(soup) if isinstance(doc.get('url'), str))
    ids = [m[1] for url in urls if (m := re.search(r'/subject/([0-9]+)(?:[/?#]|$)', url))]
    if not ids or set(ids) != {sid}:
        raise ValueError('缺少可核对的条目 ID 或原页与来源不符，需人工核查')
    return soup


def archive(blob, url, saved_at, method, root=RAW, *, time_source=None):
    sid = subject_id(url)
    when = datetime.fromisoformat(saved_at)
    if when.utcoffset() is None or when > datetime.now(timezone.utc):
        raise ValueError('原始保存时间须含时区且不能晚于现在')
    read_page(blob, sid)
    record = dict(subject_id=sid, url=url, retrieved_at=saved_at, method=method,
                  sha256=hashlib.sha256(blob).hexdigest(), bytes=len(blob))
    if time_source:
        record['time_source'] = time_source
    folder = root / sid
    folder.mkdir(parents=True, exist_ok=False)
    (folder / 'page.html').write_bytes(blob)
    (folder / 'source.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    return record


class StopRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(url, expected):
    req = request.Request(url, headers={'User-Agent': AGENT})
    with request.build_opener(StopRedirect()).open(req, timeout=20) as response:
        if response.status != 200 or response.headers.get_content_type() != expected:
            raise ValueError('响应状态或类型异常，停止该来源')
        data = response.read(LIMIT + 1)
        if len(data) > LIMIT:
            raise ValueError('响应超出大小限制')
        return data


def collect(url):
    """One public page only, no redirects, cookies, authentication or retries."""
    subject_id(url)
    policy = robotparser.RobotFileParser()
    policy.parse(fetch(BASE + '/robots.txt', 'text/plain').decode().splitlines())
    if not policy.can_fetch(AGENT, url):
        raise ValueError('robots.txt 未允许该条目，停止该来源')
    time.sleep(max(10, policy.crawl_delay(AGENT) or 0))
    blob = fetch(url, 'text/html')
    return archive(blob, url, datetime.now(timezone.utc).isoformat(), 'online')


def movie_metadata(soup):
    """Some saved movie descriptions contain literal newlines inside JSON strings."""
    for node in soup.select('script[type="application/ld+json"]'):
        try:
            doc = json.loads(node.get_text(), strict=False)
        except json.JSONDecodeError:
            continue
        if isinstance(doc, dict) and doc.get('@type') == 'Movie':
            yield doc


def parse_fields(soup):
    def values(selector):
        return [n.get_text() for n in soup.select(selector) if n.get_text().strip()]

    def first(selector):
        return next(iter(values(selector)), None)

    def rating_item(prop):
        node = soup.select_one(f'[property="v:{prop}"]')
        if node is not None:
            return node.get('content') or node.get_text() or None

    comments = []
    for item in soup.select('#comments-section .comment-item, #hot-comments .comment-item'):
        body = item.select_one('.comment-content .short, .short')
        if body and body.get_text().strip():
            comments.append({'source_id': item.get('data-cid') or item.get('id'),
                             'text': body.get_text()})
    # Keep the site's rating and its explicit scale, never infer the scale.
    rating = {'value': rating_item('average'), 'best': rating_item('best'),
              'worst': rating_item('worst'), 'source': 'HTML'}
    for doc in movie_metadata(soup):
        agg = doc.get('aggregateRating')
        if isinstance(agg, dict) and agg.get('ratingValue') is not None and agg.get('bestRating') is not None:
            rating = {'value': agg['ratingValue'], 'best': agg['bestRating'],
                      'worst': agg.get('worstRating'), 'source': 'JSON-LD aggregateRating'}
            break
    return dict(title=first('h1 [property="v:itemreviewed"]'),
                year_or_release=values('h1 .year, [property="v:initialReleaseDate"]'),
                directors=values('#info a[rel="v:directedBy"]'),
                genres=values('#info [property="v:genre"]'),
                summary=first('#link-report .all.hidden, #link-report-intra .all.hidden')
                        or first('[property="v:summary"]'),
                rating=rating, comments=comments)


def inspect(folder):
    source = json.loads((folder / 'source.json').read_text(encoding='utf-8'))
    blob = (folder / 'page.html').read_bytes()
    if len(blob) != source['bytes'] or hashlib.sha256(blob).hexdigest() != source['sha256']:
        raise ValueError('页面长度或哈希与原始记录不符')
    sid = subject_id(source['url'])
    if source['subject_id'] != sid or folder.name != sid:
        raise ValueError('归档路径与来源标识不一致')
    fields = parse_fields(read_page(blob, sid))
    missing = [key for key in FIELDS if not fields[key]]
    rating = fields['rating']
    for key in ('value', 'best', 'worst'):
        if key == 'worst' and rating[key] is None:
            continue  # An absent lower bound must stay unknown.
        if rating[key] is None or not re.fullmatch(r'\s*\d+(?:\.\d+)?\s*', str(rating[key])):
            missing.append('rating.' + key)
    if not any(k.startswith('rating.') for k in missing):
        if not 0 < float(rating['value']) <= float(rating['best']):
            missing.append('rating.invalid')
        elif rating['worst'] is not None and float(rating['value']) < float(rating['worst']):
            missing.append('rating.invalid')
    return {'source': source, 'fields': fields, 'missing': missing,
            'requires_manual_comparison': True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    save = modes.add_parser('save', help='归档本人合法保存的 UTF-8 公开 HTML')
    save.add_argument('html', type=Path)
    save.add_argument('--url', required=True)
    stamp = save.add_mutually_exclusive_group(required=True)
    stamp.add_argument('--saved-at', help='原始保存时间，ISO 8601，须含时区')
    stamp.add_argument('--use-file-time', action='store_true',
                       help='用浏览器原件的最后写入时间估计保存时间，保留时间来源')
    check = modes.add_parser('inspect', help='仅从归档读取并输出预览，不落清洗文件')
    check.add_argument('folder', type=Path)
    online = modes.add_parser('online', help='仅在来源允许且已解除限制后才可使用')
    online.add_argument('url')
    online.add_argument('--access-permitted', action='store_true', required=True)
    args = parser.parse_args()
    try:
        if args.mode == 'save':
            saved_at = args.saved_at
            if args.use_file_time:
                saved_at = datetime.fromtimestamp(args.html.stat().st_mtime, timezone.utc).isoformat()
            result = archive(args.html.read_bytes(), args.url, saved_at, 'offline',
                             time_source='file_mtime_utc' if args.use_file_time else 'provided')
        elif args.mode == 'inspect':
            result = inspect(args.folder)
        else:
            result = collect(args.url)
    except error.HTTPError as exc:
        print(f'HTTP {exc.code}，停止该来源，未跟随跳转或重试', file=sys.stderr)
        return 2
    except (OSError, ValueError, KeyError) as exc:
        print(f'停止处理，需核查来源或输入。{exc}', file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result.get('missing') else 0


if __name__ == '__main__':
    sys.exit(main())
