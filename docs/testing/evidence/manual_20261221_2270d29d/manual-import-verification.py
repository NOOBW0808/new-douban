from collections import Counter
from functools import partial
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import json
from pathlib import Path
import re
import sys
from threading import Thread

from PIL import Image
from playwright.sync_api import sync_playwright

root=Path.cwd()
report=Path(sys.argv[1]).resolve()
published=root/'docs/testing'
summary=json.loads((published/'evidence/manual-summary.json').read_text('utf8'))
archive=published/'evidence'/summary['archive']
source=Path(sys.argv[2])
assert sha256(source.read_bytes()).hexdigest()==summary['source_sha256']==sha256((archive/'source.json').read_bytes()).hexdigest()
manifest=json.loads((archive/'image-manifest.json').read_text('utf8'))
assert len(manifest)==35
for item in manifest:
    file=archive/item['file']
    assert sha256(file.read_bytes()).hexdigest()==item['sha256']
    with Image.open(file) as image:
        image.verify()
results=[json.loads(p.read_text('utf8')) for p in (report/'allure-results').glob('*-result.json')]
assert len(results)==73
assert dict(Counter(r['status'] for r in results))=={'passed':71,'broken':2}
manual=[r for r in results if r['fullName'].startswith('NewDouban.manual.')]
assert len(manual)==14
assert {r['name'].split(' · ')[0] for r in manual if r['status']=='broken'}=={'M09','M10'}
assert all('start' not in r and 'stop' not in r for r in manual)
assert all((report/'allure-results'/a['source']).is_file() for r in results for a in r.get('attachments',[]))
auto=Path(summary['automatic_report'])/'allure-results'
for file,digest in summary['source_files']['automatic_result_sha256'].items():
    assert sha256((auto/file).read_bytes()).hexdigest()==digest==sha256((report/'allure-results'/file).read_bytes()).hexdigest()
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
        for label,url in [('offline',(published/'allure.html').as_uri()),('http',f'http://127.0.0.1:{server.server_port}/allure.html')]:
            errors.clear()
            page.goto(url,wait_until='load')
            page.wait_for_function("document.body.innerText.includes('73')")
            page.goto(url+'#suites',wait_until='load')
            page.get_by_text('人工验收',exact=True).click()
            page.get_by_text('01 业务流程',exact=True).click()
            page.get_by_text('M09 · 片单与推荐语',exact=True).click()
            page.get_by_text('复核结论',exact=True).first.wait_for()
            body=page.inner_text('body')
            (report/f'{label}-body.txt').write_text(body,encoding='utf8')
            assert '71' in body and '原始判定' in body and '待补验' in body
            assert '“无敌”' in body and '片单仍在' in body
            page.get_by_text(re.compile('^M09-05 ·')).click()
            page.wait_for_function("Array.from(document.querySelectorAll('img')).some(i=>i.complete && i.naturalWidth>100)")
            page.screenshot(path=str(report/f'manual-allure-{label}.png'))
            page.get_by_text('M10 · 关注与动态',exact=True).first.click()
            page.wait_for_function("document.body.innerText.includes('重新关注步骤待补验')")
            observations[label]=dict(cases=73,manual_cases=14,m09_pending=True,screenshot_attachment_loaded=True,javascript_errors=list(errors))
            assert not errors,errors
        page.goto((published/'manual-results.html').as_uri())
        page.locator('#M14').wait_for()
        page.locator('img').evaluate_all("xs=>xs.forEach(i=>i.loading='eager')")
        page.wait_for_function("document.querySelectorAll('img').length===35 && Array.from(document.querySelectorAll('img')).every(i=>i.complete && i.naturalWidth>0)")
        assert page.locator('article').count()==14
        assert '待补验' in page.locator('#M09').inner_text()
        assert '待补验' in page.locator('#M10').inner_text()
        page.locator('#M09').scroll_into_view_if_needed()
        page.screenshot(path=str(report/'manual-review-page.png'))
        observations['manual_html']=dict(cases=14,images=35,all_images_loaded=True,javascript_errors=list(errors))
        assert not errors,errors
        context.close()
        browser.close()
finally:
    server.shutdown()
    server.server_close()
    worker.join(5)
observations['artifacts']=dict(original_bytes_preserved=True,images_verified=35,automatic_results_unchanged=59,
                              allure_entries=73,statuses={'passed':71,'broken':2},attachments=sum(len(r.get('attachments',[])) for r in results))
(report/'manual-import-verification.json').write_text(json.dumps(observations,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(observations,ensure_ascii=False,indent=2))
