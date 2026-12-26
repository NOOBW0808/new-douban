"""Exercise the manual recorder in an ephemeral browser, without business writes."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]


class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_GET(self):
        if self.path=='/testing/readiness':
            body=json.dumps(dict(ready=True,messages=['只读基线测试响应'],movies=40,ratings=2,display='5.0',manual_accounts=0,checked='test')).encode()
            self.send_response(200)
            self.send_header('Content-Type','application/json')
            self.end_headers()
            self.wfile.write(body)
        else:
            super().do_GET()


def main():
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(ROOT/'docs')))
    thread=Thread(target=server.serve_forever,daemon=True)
    thread.start()
    url=f'http://127.0.0.1:{server.server_port}/testing/manual/'
    errors=[]
    try:
        with TemporaryDirectory(prefix='manual-recorder-') as folder,sync_playwright() as pw:
            browser=pw.chromium.launch()
            ctx=browser.new_context(accept_downloads=True)
            page=ctx.new_page()
            page.on('pageerror',lambda err:errors.append(str(err)))
            page.goto(url)
            page.locator('article').last.wait_for()
            assert page.locator('article').count()==15
            assert '重新关注' in page.locator('#M10').inner_text()
            assert '查找用户' in page.locator('#M15').inner_text()
            assert page.locator('[data-status]').evaluate_all("xs=>xs.every(x=>x.value==='未测试')")
            assert page.locator('#M05 ol li').count()==3
            assert '12/3=4.0' in page.locator('#M05').inner_text()
            assert '包含' in page.locator('#M01').inner_text()
            page.locator('#baseline').click()
            page.locator('#baseline-message').filter(has_text='已重新读取').wait_for()
            page.locator('#tester').fill('临时自动回归，不是人工验收')
            page.locator('[data-actual="M01"]').fill('临时保存验证 <tag> | 内容')
            page.locator('[data-status="M01"]').select_option(label='阻塞')
            # A generated 1x1 PNG exercises image persistence, no fabricated business screenshot.
            import base64
            png=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII=')
            page.locator('[data-files="M01"]').set_input_files(dict(name='recorder-probe.png',mimeType='image/png',buffer=png))
            page.locator('#M01 img').first.wait_for()
            page.evaluate("""async (encoded) => {
              const zone=document.querySelector('[data-paste="M01"]');
              const dt=new DataTransfer();
              dt.items.add(new File([Uint8Array.from(atob(encoded),c=>c.charCodeAt(0))],'clipboard.png',{type:'image/png'}));
              zone.dispatchEvent(new ClipboardEvent('paste',{bubbles:true,clipboardData:dt}));
            }""",base64.b64encode(png).decode('ascii'))
            page.locator('#M01 img').nth(1).wait_for()
            assert '粘贴' in page.locator('#M01').inner_text()
            page.reload()
            page.locator('#M01 img').first.wait_for()
            assert page.locator('#M01 img').count()==2
            assert page.locator('[data-actual="M01"]').input_value()=='临时保存验证 <tag> | 内容'
            assert page.locator('[data-status="M01"]').input_value()=='阻塞'
            with page.expect_download() as event:
                page.locator('#json').click()
            file=Path(folder)/'results.json'
            event.value.save_as(file)
            data=json.loads(file.read_text('utf8'))
            assert data['schema']==1 and data['results']['M01']['images'][0]['name']=='recorder-probe.png'
            assert data['results']['M01']['images'][1]['name'].startswith('M01-粘贴-')
            assert data['results']['M01']['images'][1]['url']==data['results']['M01']['images'][0]['url']
            assert len(data['cases'])==15 and len(data['cases'][4]['steps'])==3
            assert data['cases'][-1]['id']=='M15'
            with page.expect_download() as event:
                page.locator('#html').click()
            html=Path(folder)/'manual.html'
            event.value.save_as(html)
            report=ctx.new_page()
            report.goto(html.as_uri())
            assert report.locator('article').count()==15
            assert report.locator('#M01').count()==0
            assert '12/3=4.0' in report.inner_text('body')
            assert report.locator('img').evaluate_all('xs=>xs.every(x=>x.complete && x.naturalWidth>0)')
            report.close()
            # Old schema-1 exports do not need the new catalog fields.
            data.pop('cases')
            data['results'].pop('M15')
            data['results']['M10'].update(status='通过',actual='旧版关注记录')
            file.write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
            page.on('dialog',lambda d:d.accept())
            page.locator('#import').set_input_files(file)
            page.wait_for_function("document.querySelector('#M10 textarea').value==='旧版关注记录'")
            page.reload()
            page.locator('#M01 img').first.wait_for()
            assert page.locator('[data-actual="M01"]').input_value()=='临时保存验证 <tag> | 内容'
            assert page.locator('#M10 select').input_value()=='通过'
            assert page.locator('#M15 select').input_value()=='未测试'
            assert page.locator('#M15 textarea').input_value()==''
            with page.expect_download() as event:
                page.locator('#json').click()
            event.value.save_as(file)
            migrated=json.loads(file.read_text('utf8'))['results']
            assert migrated.pop('M15')==dict(status='未测试',actual='',images=[])
            assert migrated==data['results']
            assert not errors,errors
            ctx.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(5)
    print('PASS 15 manual cases, numbered steps, baseline display, file and clipboard paste screenshot persistence, JSON/HTML export, legacy 14 results unchanged, M15 untested, zero JS errors; ephemeral context removed')


if __name__=='__main__':
    main()
