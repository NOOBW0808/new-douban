"""Self-contained regression checks for report semantics and Allure records."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tests.scenarios import SCENARIOS, comparisons, equivalent, flatten, named, table, validate
from tests.report import REPORT_PAGES, emit, publish_report, save, source_manifest


class PublicationChecks(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.dest = self.root/"testing"
        self.generated = self.dest/"generated"
        self.panel = self.dest/"allure.html"

    def make_report(self, run):
        report = self.root/run
        (report/"evidence").mkdir(parents=True)
        (report/"dashboard").mkdir()
        save(report/"evidence/summary.json", dict(run=run, complete=True, allure_entries=59))
        (report/"evidence/catalog_plans.txt").write_text(run, encoding="utf8")
        for name in REPORT_PAGES:
            (report/name).write_text(run, encoding="utf8")
        (report/"dashboard/index.html").write_text(run, encoding="utf8")
        return report

    def test_preserve_course_documents_and_evidence(self):
        (self.dest/"evidence").mkdir(parents=True)
        originals = [*REPORT_PAGES, "README.md", "database-tests.md", "manual-results.md",
                     "evidence/summary.json", "evidence/catalog_plans.txt"]
        for name in originals:
            (self.dest/name).write_bytes(b"original\r\n")
        for run in ("first", "second"):
            publish_report(self.make_report(run), self.dest)
            for name in originals:
                self.assertEqual((self.dest/name).read_bytes(), b"original\r\n")
            for name in (*REPORT_PAGES, "evidence/catalog_plans.txt"):
                self.assertEqual((self.generated/name).read_text("utf8"), run)
            self.assertEqual(self.panel.read_text("utf8"), run)

    def test_combined_then_automatic_does_not_mix_runs(self):
        auto = self.make_report("first")
        manual = self.root/"manual"
        (manual/"evidence/archive").mkdir(parents=True)
        (manual/"dashboard").mkdir()
        for name in ("manual-results.md", "manual-results.html", "dashboard/index.html"):
            (manual/name).write_bytes(b"combined")
        save(manual/"combined-summary.json", dict(automatic_report=str(auto), archive="archive",
             cases=15, screenshots=50, source_screenshots=40, submitted={}, review={}, allure={},
             automatic_allure_entries=59, combined_allure_entries=74, combined_statuses={"passed":74}))
        publish_report(auto, self.dest, manual=manual)
        summary = self.generated/"evidence/summary.json"
        self.assertEqual(json.loads(summary.read_text("utf8"))["allure_entries"], 74)
        self.assertEqual(self.panel.read_bytes(), b"combined")
        self.assertTrue((self.generated/"manual-results.md").is_file())
        overview = (self.generated/"results.md").read_text("utf8")
        for fragment in ("共 74 项", "`first` 占 59 项", "[人工验收](manual-results.md)占 15 项"):
            self.assertIn(fragment, overview)
        second = self.make_report("second")
        with self.assertRaises(ValueError):
            publish_report(second, self.dest, manual=manual)
        self.assertEqual(self.panel.read_bytes(), b"combined")
        publish_report(second, self.dest)
        self.assertEqual(json.loads(summary.read_text("utf8"))["allure_entries"], 59)
        self.assertEqual((self.generated/"results.md").read_text("utf8"), "second")
        for name in ("manual-results.md", "manual-results.html", "evidence/manual-summary.json", "evidence/archive"):
            self.assertFalse((self.generated/name).exists())

    def test_reject_incomplete_or_unmanaged_publication(self):
        report = self.make_report("first")
        self.generated.mkdir(parents=True)
        (self.generated/"notes.md").write_bytes(b"notes")
        with self.assertRaises(FileExistsError):
            publish_report(report, self.dest)
        self.assertEqual((self.generated/"notes.md").read_bytes(), b"notes")
        save(report/"evidence/summary.json", dict(complete=False))
        with self.assertRaises(ValueError):
            publish_report(report, self.dest)
        self.assertFalse(self.panel.exists())

    def test_failed_publication_keeps_previous_report_and_dashboard(self):
        publish_report(self.make_report("first"), self.dest)
        second = self.make_report("second")
        with patch.object(Path, "replace", side_effect=PermissionError), self.assertRaises(PermissionError):
            publish_report(second, self.dest)
        (second/"performance.md").unlink()
        with self.assertRaises(FileNotFoundError):
            publish_report(second, self.dest)
        self.assertEqual((self.generated/"results.md").read_bytes(), b"first")
        self.assertEqual(self.panel.read_bytes(), b"first")
        self.assertEqual(set(self.dest.iterdir()), {self.panel, self.generated})


class ReportChecks(unittest.TestCase):
    def test_catalog(self):
        cases=[dict(case=c) for row in SCENARIOS for c in row[3]]
        self.assertEqual(len(SCENARIOS),36)
        validate(cases)
        with self.assertRaises(ValueError):
            validate(cases[:-1])
        with self.assertRaises(ValueError):
            validate(cases[:-1]+cases[:1])

    def test_separate_expected_and_actual(self):
        row=dict(case='T3-02',expected=[2,[1,2]],actual=[1,[1]])
        self.assertEqual(sum(not r[3] for r in comparisons(row)),2)
        self.assertIn('匹配总数',table(row))

    def test_empty_and_null(self):
        self.assertNotEqual(flatten([]),flatten(None))
        row=dict(case='T5-01',expected=['INVALID_INPUT',[]],actual=['INVALID_INPUT',[[4]]])
        self.assertTrue(any(not r[3] for r in comparisons(row)))

    def test_html_escape(self):
        row=dict(case='T3-01',expected=[[1,'<script>|x']],actual=[[1,'<script>|x']])
        self.assertNotIn('<script>',table(row,True))
        self.assertIn('&lt;script&gt;',table(row,True))
        self.assertIn('&#124;',table(row))

    def test_same_star_two_votes(self):
        stats=dict(n=2,sum=8,bins=[0,0,0,2,0],avg='4',display='4.0')
        work=dict(rows=[[1,4],[2,4]],**{k:deepcopy(stats) for k in ('calculated','detail','stats','ranking')})
        row=dict(case='T6-10',expected=[{'1':work},[[1,1]],1,[2,3,7.5],[[],[]],None])
        row['actual']=deepcopy(row['expected'])
        row['actual'][0]['1']['stats']['bins'][3]=1
        differences=[r for r in comparisons(row) if not r[3]]
        self.assertEqual(len(differences),1)
        self.assertIn('统计视图 / 星级人数 / 4 星',differences[0][0])

    def test_scalar_false(self):
        row=dict(case='C-01',expected=[2,1,[['23505','ratings_pkey']],1,True],actual=[2,1,[['23505','ratings_pkey']],1,False])
        self.assertEqual(sum(not r[3] for r in comparisons(row)),1)

    def test_serialized_decimal(self):
        self.assertTrue(equivalent('1.0000000000000000','1.00000000000000000000',numeric=True))
        self.assertFalse(equivalent('1.0','1.00'))
        row=dict(case='T4-05',expected=[['看过',5,'正文']],actual=[['看过','5','正文']])
        self.assertTrue(all(r[3] for r in comparisons(row)))
        row['actual']=[['看过','4','正文']]
        self.assertEqual(sum(not r[3] for r in comparisons(row)),1)
        row=dict(case='T2-01',expected=[4,'5','昵称',True],actual=[4,5,'昵称',True])
        self.assertEqual(sum(not r[3] for r in comparisons(row)),1)

    def test_allure_failure(self):
        with TemporaryDirectory() as folder:
            p=emit(Path(folder),dict(result='FAIL',start=1,stop=2),'check','组','标题','<p>结果</p>',['步骤'],[('a.txt',b'x','text/plain')],'自检')
            result=json.loads(p.read_text('utf8'))
            self.assertEqual(result['status'],'failed')
            self.assertEqual(result['steps'][0]['status'],'failed')
            self.assertTrue((Path(folder)/result['attachments'][0]['source']).exists())

    def test_source_manifest(self):
        manifest=source_manifest()
        self.assertIn('tests/scenarios.py',manifest)
        self.assertTrue(all(len(x)==64 for x in manifest.values()))


if __name__=='__main__':
    unittest.main(verbosity=2)
