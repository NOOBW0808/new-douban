"""Checks for preserving manual provenance and representing evidence gaps."""
import base64
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tests.manual_import import EXPECTED_IDS, load_export, load_review, manual_result, with_history


PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII=')


class ManualImportChecks(unittest.TestCase):
    def setUp(self):
        self.temp=TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.path=self.root/'export.json'
        self.data=dict(schema=1,tester='测试者',environment='固定测试环境',updated='2026-12-20T16:19:20.562Z',
            cases=[dict(id=cid,title='标题',pre='前置',input='输入',expected='预期',steps=['步骤一']) for cid in sorted(EXPECTED_IDS)],
            results={cid:dict(status='通过',actual='通过测试',images=[]) for cid in sorted(EXPECTED_IDS)})
        self.data['results']['M09']['images']=[dict(name='../../original.png',url='data:image/png;base64,'+base64.b64encode(PNG).decode())]

    def write(self):
        self.path.write_text(json.dumps(self.data,ensure_ascii=False),encoding='utf8')
        return self.path

    def test_raw_bytes_and_image_preserved(self):
        raw,data,images=load_export(self.write())
        self.assertEqual(raw,self.path.read_bytes())
        self.assertEqual(data,self.data)
        self.assertEqual(images[0]['content'],PNG)
        self.assertEqual(images[0]['file'],'M09-01.png')
        self.assertEqual(images[0]['original_name'],'../../original.png')

    def test_missing_or_duplicate_cases_rejected(self):
        self.data['cases'][-1]=deepcopy(self.data['cases'][0])
        with self.assertRaises(ValueError):
            load_export(self.write())

    def test_legacy_catalog_still_imports(self):
        self.data['cases'].pop()
        del self.data['results']['M15']
        _,data,_=load_export(self.write())
        self.assertEqual(len(data['cases']),14)

    def test_history_keeps_distinct_images_and_current_ids(self):
        _,_,current=load_export(self.write())
        previous=deepcopy(current)
        self.assertEqual(with_history(current,previous),current)
        previous[0]['sha256']='other'
        merged=with_history(current,previous)
        self.assertEqual([i['file'] for i in merged],['first-M09-01.png','M09-01.png'])
        self.assertEqual(previous[0]['id'],'M09-01')

    def test_old_review_cannot_cover_new_export(self):
        _,data,images=load_export(self.write())
        review=dict(cases=[dict(id=cid,allure_status='passed',observed='画面',limitations='',evidence=[])
                           for cid in sorted(EXPECTED_IDS) if cid!='M15'])
        path=self.root/'review.json'
        path.write_text(json.dumps(review),encoding='utf8')
        with self.assertRaisesRegex(ValueError,'exported case'):
            load_review(path,data,images)

    def test_timezone_required(self):
        self.data['updated']='2026-12-20T16:19:20'
        with self.assertRaises(ValueError):
            load_export(self.write())

    def test_mime_mismatch_rejected(self):
        self.data['results']['M09']['images'][0]['url']='data:image/jpeg;base64,'+base64.b64encode(PNG).decode()
        with self.assertRaises(ValueError):
            load_export(self.write())

    def test_broken_preserves_submitted_verdict_and_omits_duration(self):
        raw,data,images=load_export(self.write())
        (self.root/'source.json').write_bytes(raw)
        case=next(c for c in data['cases'] if c['id']=='M09')
        case['title']='<script>标题</script>'
        note=dict(id='M09',allure_status='broken',review_status='待补验',observed='截图仍有片单',limitations='删除步骤待补验',evidence=['M09-01'])
        result=manual_result(self.root,case,data['results']['M09'],note,data,images,self.root)
        self.assertEqual(result['status'],'broken')
        self.assertNotIn('start',result)
        self.assertNotIn('stop',result)
        self.assertNotIn('<script>',result['descriptionHtml'])
        self.assertIn('待补验',result['statusDetails']['message'])
        attachment=next(a for a in result['attachments'] if a['type']=='application/json')
        saved=json.loads((self.root/attachment['source']).read_text('utf8'))
        self.assertEqual(saved['result']['status'],'通过')
        self.assertEqual(saved['result']['actual'],'通过测试')
        self.assertTrue(all((self.root/a['source']).exists() for a in result['attachments']))

    def test_nonexistent_review_screenshot_rejected(self):
        _,data,images=load_export(self.write())
        review=dict(cases=[dict(id=cid,allure_status='passed',observed='画面',limitations='',evidence=['M01-99']) for cid in sorted(EXPECTED_IDS)])
        path=self.root/'review.json'
        path.write_text(json.dumps(review),encoding='utf8')
        with self.assertRaises(ValueError):
            load_review(path,data,images)

    def test_review_cannot_silently_promote_unpassed_submission(self):
        self.data['results']['M01']['status']='阻塞'
        _,data,images=load_export(self.write())
        review=dict(cases=[dict(id=cid,allure_status='passed',observed='画面',limitations='',evidence=[]) for cid in sorted(EXPECTED_IDS)])
        path=self.root/'review.json'
        path.write_text(json.dumps(review),encoding='utf8')
        with self.assertRaises(ValueError):
            load_review(path,data,images)


if __name__=='__main__':
    unittest.main(verbosity=2)
