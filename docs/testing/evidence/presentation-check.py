import json
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright

root=Path.cwd()
out=Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=True)
observations={}
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    context=browser.new_context(viewport=dict(width=1440,height=1000))
    page=context.new_page()
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto('http://127.0.0.1:8011/testing/')
    page.locator('#M14').wait_for()
    assert page.locator('article').count()==14
    assert page.locator('[data-status]').evaluate_all("xs=>xs.every(x=>x.value==='未测试')")
    assert '自动基线检查' in page.inner_text('main')
    assert '首次基线' in page.locator('.baseline').inner_text()
    assert '画面要求' in page.locator('#M05').inner_text()
    assert len(page.locator('#M05 ol li').all())==3
    page.screenshot(path=str(out/'manual-ready.png'))
    observations['manual']=dict(cases=14,status='全部未测试',baseline=page.locator('.baseline').inner_text(),errors=list(errors))
    assert not errors
    for label,url in [('online','http://127.0.0.1:8011/testing/allure.html'),('offline',(root/'docs/testing/allure.html').as_uri())]:
        errors.clear()
        page.goto(url)
        page.wait_for_function("document.body.innerText.includes('test cases') || document.body.innerText.includes('测试用例')",timeout=45000)
        text=page.inner_text('body')
        assert '59' in text,text[:1500]
        page.goto(url+'#suites')
        page.get_by_text('业务场景',exact=True).click()
        page.get_by_text('06 统计与排名',exact=True).click()
        title=page.get_by_text('B24 · 同分排序与多表聚合',exact=True)
        title.click()
        page.get_by_text('独立计算 / 人数',exact=False).first.wait_for()
        body=page.inner_text('body')
        assert '核验字段' in body and '预期输出' in body and '实际结果' in body
        assert '评分输入边界' not in body or '统计' in body
        page.screenshot(path=str(out/f'allure-{label}.png'))
        assert not errors,errors
        observations[label]=dict(entries=59,scenario='B24',field_table=True,errors=list(errors))
    context.close()
    browser.close()
(out/'presentation-check.json').write_text(json.dumps(observations,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(observations,ensure_ascii=False,indent=2))
