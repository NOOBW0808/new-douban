from collections import Counter
from functools import partial
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import json
from pathlib import Path
import re
import sys
from threading import Thread
from urllib.request import urlopen

from PIL import Image
from playwright.sync_api import sync_playwright

root=Path.cwd()
report=Path(sys.argv[1]).resolve()
published=root/'docs/testing'
generated=published/'generated/evidence'
summary=json.loads((generated/'manual-summary.json').read_text('utf8'))
assert summary==json.loads((report/'combined-summary.json').read_text('utf8'))
panel_summary=json.loads((generated/'summary.json').read_text('utf8'))
assert panel_summary['run']==summary['automatic_run']
assert panel_summary['allure_entries']==summary['combined_allure_entries']==74
assert panel_summary['manual']['review']==summary['review']
archive=generated/summary['archive']
source=Path(sys.argv[2])
assert sha256(source.read_bytes()).hexdigest()==summary['source_sha256']==sha256((archive/'source.json').read_bytes()).hexdigest()
manifest=json.loads((archive/'image-manifest.json').read_text('utf8'))
assert len(manifest)==summary['screenshots']==50
previous=published/'evidence/manual_20261221_2270d29d/source.json'
assert sha256(previous.read_bytes()).hexdigest()==summary['previous_sha256']
import base64
def digests(source):
    data=json.loads(source.read_bytes())
    return {(cid,sha256(base64.b64decode(i['url'].split(',')[1])).hexdigest())
            for cid,r in data['results'].items() for i in r['images']}
assert len(digests(source))==40 and len(digests(previous))==35
assert {(m['case'],m['sha256']) for m in manifest}==digests(source)|digests(previous)
assert sum(m['id'].startswith('first-') for m in manifest)==10
for item in manifest:
    file=archive/item['file']
    assert sha256(file.read_bytes()).hexdigest()==item['sha256']
    with Image.open(file) as image:
        image.verify()
results=[json.loads(p.read_text('utf8')) for p in (report/'allure-results').glob('*-result.json')]
assert len(results)==74
assert dict(Counter(r['status'] for r in results))=={'passed':74}
manual=[r for r in results if r['fullName'].startswith('NewDouban.manual.')]
assert len(manual)==15
assert {r['name'].split(' · ')[0] for r in manual}=={f'M{i:02}' for i in range(1,16)}
for r in manual:
    cid=r['name'][:3]
    images={a['name'].split(' · ')[0]:sha256((report/'allure-results'/a['source']).read_bytes()).hexdigest()
            for a in r['attachments'] if a['type'].startswith('image/')}
    assert all(images[m['id']]==m['sha256'] for m in manifest if m['case']==cid)
    if cid=='M09':
        assert images['自动核验']==sha256((archive/'original-playlist.png').read_bytes()).hexdigest()
    if cid in ('M09','M10','M15'):
        assert any((report/'allure-results'/a['source']).read_bytes()==(archive/'database-observation.json').read_bytes()
                   for a in r['attachments'] if a['type']=='application/json')
assert all('start' not in r and 'stop' not in r for r in manual)
assert all((report/'allure-results'/a['source']).is_file() for r in results for a in r.get('attachments',[]))
auto=Path(summary['automatic_report'])/'allure-results'
for file,digest in summary['source_files']['automatic_result_sha256'].items():
    assert sha256((auto/file).read_bytes()).hexdigest()==digest==sha256((report/'allure-results'/file).read_bytes()).hexdigest()
assert len(summary['source_files']['automatic_result_sha256'])==59
auto_attachments=[a['source'] for r in results if r not in manual for a in r.get('attachments',[])]
for filename in auto_attachments:
    assert (auto/filename).read_bytes()==(report/'allure-results'/filename).read_bytes()
assert sum(len(r.get('attachments',[])) for r in results)==summary['allure_attachment_count']
assert (report/'dashboard/index.html').read_bytes()==(published/'allure.html').read_bytes()

class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(published)))
worker=Thread(target=server.serve_forever,daemon=True)
worker.start()
observations={}
try:
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        context=browser.new_context(viewport=dict(width=1440,height=1000))
        page=context.new_page()
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        for label,url in [('offline',(published/'allure.html').as_uri()),('http',sys.argv[3] if len(sys.argv)>3 else f'http://127.0.0.1:{server.server_port}/allure.html')]:
            errors.clear()
            response=page.goto(url,wait_until='load')
            if label=='http':
                # Large standalone reports can be evicted from Chromium's inspector cache.
                with urlopen(url,timeout=20) as online:
                    assert response.ok and online.read()==(published/'allure.html').read_bytes()
            page.wait_for_function("document.body.innerText.includes('74')")
            page.goto(url+'#suites',wait_until='load')
            page.get_by_text('人工验收',exact=True).click()
            page.get_by_text('01 业务流程',exact=True).click()
            page.get_by_text('M09 · 片单与推荐语',exact=True).click()
            page.get_by_text('复核结论',exact=True).first.wait_for()
            body=page.inner_text('body')
            (report/f'{label}-body.txt').write_text(body,encoding='utf8')
            assert '原始判定' in body and '复核通过' in body
            assert '“无敌”' in body and '原片单 1' in body and '404' in body
            page.get_by_text(re.compile('^first-M09-05 ·')).click()
            page.wait_for_function("Array.from(document.querySelectorAll('img')).some(i=>i.complete && i.naturalWidth>100)")
            page.screenshot(path=str(report/f'manual-allure-{label}.png'))
            page.get_by_text('M10 · 关注与动态',exact=True).first.click()
            page.wait_for_function("document.body.innerText.includes('2→0→2')")
            page.get_by_text('M15 · 按编号查找用户与主页',exact=True).first.click()
            page.wait_for_function("document.body.innerText.includes('9999999')")
            observations[label]=dict(cases=74,manual_cases=15,verified_details=["M09","M10","M15"],screenshot_attachment_loaded=True,javascript_errors=list(errors))
            assert not errors,errors
        page.goto((published/'manual-results.html').as_uri())
        page.locator('#M14').wait_for()
        page.locator('img').evaluate_all("xs=>xs.forEach(i=>i.loading='eager')")
        page.wait_for_function("document.querySelectorAll('img').length===50 && Array.from(document.querySelectorAll('img')).every(i=>i.complete && i.naturalWidth>0)")
        assert page.locator('article').count()==15
        assert '原片单 1' in page.locator('#M09').inner_text()
        assert '2→0→2' in page.locator('#M10').inner_text()
        page.locator('#M09').scroll_into_view_if_needed()
        page.screenshot(path=str(report/'manual-review-page.png'))
        observations['manual_html']=dict(cases=15,images=50,all_images_loaded=True,javascript_errors=list(errors))
        assert not errors,errors
        context.close()
        browser.close()
finally:
    server.shutdown()
    server.server_close()
    worker.join(5)
observations['publication']=dict(automatic_run=summary['automatic_run'],report=report.name,imported_at=summary['imported_at'],
                                 panel_sha256=sha256((published/'allure.html').read_bytes()).hexdigest())
observations['artifacts']=dict(original_bytes_preserved=True,images_verified=50,automatic_results_unchanged=59,
                              automatic_attachments_unchanged=len(auto_attachments),
                              allure_entries=74,statuses={'passed':74},attachments=sum(len(r.get('attachments',[])) for r in results))
(report/'manual-import-verification.json').write_text(json.dumps(observations,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(observations,ensure_ascii=False,indent=2))
