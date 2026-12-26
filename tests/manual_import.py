"""Archive a manual export and add reviewed cases to an existing Allure report.

The automatic result files are copied unchanged. Manual verdicts, review notes
and screenshots retain separate provenance. This command performs no DB writes.
"""
import argparse
import base64
from collections import Counter
from datetime import datetime, timezone, timedelta
from hashlib import sha256
import html
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
from uuid import uuid4

from tests.report import publish_report


ROOT=Path(__file__).resolve().parents[1]
LEGACY_IDS={f'M{i:02}' for i in range(1,15)}
EXPECTED_IDS=LEGACY_IDS | {'M15'}
STATUSES={'通过':'passed','失败':'failed','阻塞':'broken','未测试':'skipped'}
IMAGE_TYPES={'png':'png','jpeg':'jpg','webp':'webp'}


def save(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


def load_export(path):
    raw=Path(path).read_bytes()
    data=json.loads(raw.decode('utf-8-sig'))
    if data.get('schema')!=1 or not isinstance(data.get('results'),dict) or not isinstance(data.get('cases'),list):
        raise ValueError('Expected schema-1 manual export with results and cases')
    keys=[c.get('id') for c in data['cases']]
    ids=set(keys)
    if len(keys)!=len(ids) or ids not in (LEGACY_IDS,EXPECTED_IDS) or set(data['results'])!=ids:
        raise ValueError('Expected M01 to M14 (legacy) or M01 to M15 exactly once')
    for key in ('tester','environment','updated'):
        if not isinstance(data.get(key),str) or not data[key].strip():
            raise ValueError('Missing export metadata '+key)
    stamp=datetime.fromisoformat(data['updated'].replace('Z','+00:00'))
    if stamp.tzinfo is None:
        raise ValueError('Export updated timestamp must carry a timezone')
    images=[]
    for case in data['cases']:
        cid=case['id']
        for field in ('title','pre','input','expected'):
            if not isinstance(case.get(field),str):
                raise ValueError('Invalid catalog field '+cid+'.'+field)
        if not isinstance(case.get('steps'),(str,list)):
            raise ValueError('Missing steps '+cid)
        if isinstance(case['steps'],list) and any(not isinstance(s,str) for s in case['steps']):
            raise ValueError('Invalid numbered steps '+cid)
        result=data['results'][cid]
        if result.get('status') not in STATUSES or not isinstance(result.get('actual'),str) or not isinstance(result.get('images'),list):
            raise ValueError('Invalid manual result '+cid)
        for index,item in enumerate(result['images'],1):
            if not isinstance(item.get('name'),str):
                raise ValueError('Image name required '+cid)
            match=re.fullmatch(r'data:image/(png|jpeg|webp);base64,([A-Za-z0-9+/=]+)',item.get('url',''))
            if not match:
                raise ValueError('Invalid image data URL '+cid)
            kind,encoded=match.groups()
            content=base64.b64decode(encoded,validate=True)
            if not content or len(content)>5*1024*1024:
                raise ValueError('Image is empty or larger than 5 MB '+cid)
            valid=(kind=='png' and content.startswith(b'\x89PNG\r\n\x1a\n')
                   or kind=='jpeg' and content.startswith(b'\xff\xd8\xff')
                   or kind=='webp' and content.startswith(b'RIFF') and content[8:12]==b'WEBP')
            if not valid:
                raise ValueError('Image content does not match MIME type '+cid)
            image=dict(case=cid,index=index,id=f'{cid}-{index:02}',file=f'{cid}-{index:02}.{IMAGE_TYPES[kind]}',
                       original_name=item['name'],mime='image/'+kind,bytes=len(content),sha256=sha256(content).hexdigest(),content=content)
            if kind=='png' and len(content)>=24:
                image['width'],image['height']=struct.unpack('>II',content[16:24])
            images.append(image)
    return raw,data,images


def with_history(current,previous):
    """Keep the current export's IDs, adding only missing evidence for each case."""
    seen={(im['case'],im['sha256']) for im in current}
    history=[]
    for im in previous:
        key=im['case'],im['sha256']
        if key not in seen:
            history.append(dict(im,id='first-'+im['id'],file='first-'+im['file'],origin='previous'))
            seen.add(key)
    return history+current


def load_review(path,data,images):
    review=json.loads(Path(path).read_text('utf8'))
    cases=review.get('cases',[])
    ids=set(data['results'])
    if len(cases)!=len(ids) or {c.get('id') for c in cases}!=ids:
        raise ValueError('Review must cover each exported case exactly once')
    refs={im['id'] for im in images}
    for row in cases:
        if row.get('allure_status') not in {'passed','failed','broken','skipped'}:
            raise ValueError('Invalid reviewed Allure status')
        if not row.get('observed') or not isinstance(row.get('limitations'),str):
            raise ValueError('Review observation and evidence scope required')
        if set(row.get('evidence',[]))-refs:
            raise ValueError('Review refers to a nonexistent screenshot')
        if row['allure_status']=='passed' and data['results'][row['id']]['status']!='通过':
            raise ValueError('Review cannot silently promote an unpassed manual result')
    return review


def steps(case):
    return case['steps'] if isinstance(case['steps'],list) else [case['steps']]


def paragraph(label,text):
    return '<p><b>'+html.escape(label)+'</b>　'+html.escape(text).replace('\n','<br>')+'</p>'


def description(case,result,note,data):
    content=paragraph('测试目的',case.get('purpose',case['title']))
    content+=paragraph('前置条件',case['pre'])
    content+='<ol>'+''.join('<li>'+html.escape(s)+'</li>' for s in steps(case))+'</ol>'
    for label,value in [('计划输入',case['input']),('本次实际输入',note.get('actual_inputs','未另行记录')),
                        ('预期输出',case['expected']),('测试者实际记录原文',result['actual']),
                        ('测试者原始判定',result['status']),('复核结论',note['review_status']),
                        ('实际结果与核验',note['observed']),('证据范围',note['limitations'])]:
        content+=paragraph(label,value)
    if note.get('follow_up'):
        content+=paragraph('待补验步骤',note['follow_up'])
    content+=paragraph('测试者及环境',data['tester']+' · '+data['environment'])
    content+=paragraph('时间依据','整份记录最后保存于 '+data['updated']+'。截图粘贴时间保存在原文件名，没有逐用例执行起止时间。')
    return content


def manual_result(folder,case,result,note,data,images,archive):
    cid=case['id']
    record=dict(uuid=str(uuid4()),historyId=sha256(('manual.'+cid).encode()).hexdigest(),
        testCaseId=sha256(('manual.'+cid).encode()).hexdigest(),fullName='NewDouban.manual.'+cid,
        name=cid+' · '+case['title'],stage='finished',status=note['allure_status'],
        descriptionHtml=description(case,result,note,data),
        labels=[dict(name=k,value=v) for k,v in [('parentSuite','人工验收'),
            ('suite','02 记录与持久化' if cid in ('M13','M14') else '01 业务流程'),
            ('feature','人工验收'),('story',case['title']),('tag','人工'),('tag',note['review_status']),
            ('owner',data['tester']),('severity','normal')]],
        parameters=[dict(name='测试方式',value='人工操作与截图复核'),dict(name='测试者原始判定',value=result['status']),
                    dict(name='复核结论',value=note['review_status']),dict(name='记录最后保存时间',value=data['updated'])],attachments=[])
    if note['allure_status']=='broken':
        record['statusDetails']=dict(message='人工步骤待补验。'+note['limitations'],trace=note.get('follow_up',''))
    elif note['allure_status']=='failed':
        record['statusDetails']=dict(message=note['observed'])
    def attach(name,content,mime,ext):
        source=str(uuid4())+'-attachment.'+ext
        (folder/source).write_bytes(content)
        record['attachments'].append(dict(name=name,source=source,type=mime))
    payload=dict(case=case,result={k:v for k,v in result.items() if k!='images'},review=note,
                 screenshots=[{k:v for k,v in im.items() if k!='content'} for im in images if im['case']==cid],
                 tester=data['tester'],environment=data['environment'],updated=data['updated'])
    attach(cid+' 原始文字及复核意见.json',json.dumps(payload,ensure_ascii=False,indent=2).encode('utf8'),'application/json','json')
    refs=set(note['evidence'])
    for im in images:
        if im['case']==cid or im['id'] in refs:
            attach(im['id']+' · '+im['original_name'],im['content'],im['mime'],im['file'].split('.')[-1])
    if cid=='M13':
        attach('完整人工导出原件 manual-results.json',(archive/'source.json').read_bytes(),'application/json','json')
    if cid in ('M09','M10','M15') and (archive/'database-observation.json').exists():
        attach('补充核验 · 只读 SQL 与接口.json',(archive/'database-observation.json').read_bytes(),'application/json','json')
    if cid=='M09' and (archive/'original-playlist.png').exists():
        attach('自动核验 · 原片单链接',(archive/'original-playlist.png').read_bytes(),'image/png','png')
    save(folder/(record['uuid']+'-result.json'),record)
    return record


def public_observation(path):
    data=json.loads(Path(path).read_text('utf8'))
    # Account identifiers already shown in screenshots are sufficient for review.
    # The observation keeps its original SQL and notes the omitted column values.
    if 'accounts' in data and 'username' in data['accounts']['columns']:
        idx=data['accounts']['columns'].index('username')
        for row in data['accounts']['rows']:
            row[idx]='[用户名已省略]'
        data['redacted_fields']=['accounts.rows[*].username']
    return data


def cli_path():
    executable=shutil.which('allure')
    if not executable:
        installed=Path('D:/allure-2.45.0/bin/allure.bat')
        if installed.is_file():
            executable=str(installed)
    if not executable:
        raise RuntimeError('Allure 2 CLI is required')
    return executable


def build(source,review_path,automatic_report,observation=None,publish=False,previous=None):
    raw,data,images=load_export(source)
    source_count=len(images)
    previous_digest=None
    if previous:
        older,prior,prior_images=load_export(previous)
        if prior['tester']!=data['tester'] or datetime.fromisoformat(prior['updated'])>=datetime.fromisoformat(data['updated']):
            raise ValueError('Expected an earlier export from the same tester')
        previous_digest=sha256(older).hexdigest()
        images=with_history(images,prior_images)
    review=load_review(review_path,data,images)
    for key,digest in [('source_sha256',sha256(raw).hexdigest()),('previous_sha256',previous_digest)]:
        if key in review and review[key]!=digest:
            raise ValueError('Review does not match '+key)
    notes={r['id']:r for r in review['cases']}
    auto=Path(automatic_report).resolve()
    auto_summary=json.loads((auto/'evidence/summary.json').read_text('utf8'))
    auto_files=list((auto/'allure-results').glob('*-result.json'))
    if not auto_summary.get('complete') or len(auto_files)!=auto_summary['allure_entries']:
        raise ValueError('Choose a completed automatic report with all Allure results')
    if any(json.loads(p.read_text('utf8'))['fullName'].startswith('NewDouban.manual.') for p in auto_files):
        raise ValueError('Automatic base already contains manual cases')
    stamp=datetime.fromisoformat(data['updated'].replace('Z','+00:00'))
    archive_name='manual_'+stamp.astimezone(timezone(timedelta(hours=8))).strftime('%Y%m%d')+'_'+sha256(raw).hexdigest()[:8]
    report=ROOT.parent/'NewDouban-materials/manual-reviews'/archive_name/('report_'+uuid4().hex[:8])
    archive=report/'evidence'/archive_name
    archive.mkdir(parents=True)
    (archive/'source.json').write_bytes(raw)
    shutil.copyfile(review_path,archive/'review.json')
    for im in images:
        (archive/im['file']).write_bytes(im['content'])
    manifest=[{k:v for k,v in im.items() if k!='content'} for im in images]
    save(archive/'image-manifest.json',manifest)
    if observation:
        observed=public_observation(observation)
        save(archive/'database-observation.json',observed)
        if observed.get('browser',{}).get('file')=='original-playlist.png':
            png=Path(observation).with_name('original-playlist.png').read_bytes()
            if sha256(png).hexdigest()!=observed['browser']['sha256']:
                raise ValueError('Browser screenshot digest mismatch')
            (archive/'original-playlist.png').write_bytes(png)
    summary=dict(schema=1,source_sha256=sha256(raw).hexdigest(),source_bytes=len(raw),tester=data['tester'],
        source_screenshots=source_count,previous_sha256=previous_digest,previous_only_screenshots=len(images)-source_count,
        environment=data['environment'],export_updated=data['updated'],
        export_updated_utc_plus_08=stamp.astimezone(timezone(timedelta(hours=8))).isoformat(timespec='milliseconds'),
        imported_at=datetime.now().astimezone().isoformat(timespec='seconds'),cases=len(data['cases']),screenshots=len(images),
        submitted=dict(Counter(r['status'] for r in data['results'].values())),
        review=dict(Counter(r['review_status'] for r in notes.values())),
        allure=dict(Counter(r['allure_status'] for r in notes.values())),
        automatic_run=auto_summary['run'],automatic_allure_entries=len(auto_files),combined_allure_entries=len(auto_files)+len(notes),
        automatic_report=str(auto),time_policy=review['time_policy'],archive=archive_name)
    save(archive/'summary.json',summary)
    allure=report/'allure-results'
    shutil.copytree(auto/'allure-results',allure)
    original_digests={p.name:sha256(p.read_bytes()).hexdigest() for p in auto_files}
    for case in data['cases']:
        manual_result(allure,case,data['results'][case['id']],notes[case['id']],data,images,archive)
    with (allure/'environment.properties').open('a',encoding='utf8') as env:
        env.write('\nManual.Tester='+data['tester'].replace('\n',' ')+'\nManual.ExportUpdated='+data['updated']+f'\nManual.Cases={len(notes)}\nManual.Screenshots={len(images)}\n')
    save(allure/'categories.json',[dict(name='人工验收步骤待补验',matchedStatuses=['broken'],messageRegex='人工步骤待补验[\\s\\S]*')])
    summary['automatic_results_unchanged']=all(sha256((allure/name).read_bytes()).hexdigest()==digest for name,digest in original_digests.items())
    if not summary['automatic_results_unchanged']:
        raise RuntimeError('Automatic evidence changed during merge')
    summary['combined_statuses']=dict(Counter(json.loads(p.read_text('utf8'))['status'] for p in allure.glob('*-result.json')))
    summary['source_files']=dict(importer_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
        review_sha256=sha256(Path(review_path).read_bytes()).hexdigest(),automatic_result_sha256=original_digests)
    tally='、'.join(str(v)+' 项 '+k for k,v in summary['combined_statuses'].items())
    review_tally='、'.join(str(v)+' 项'+k for k,v in summary['review'].items())
    ref='evidence/'+archive_name+'/'
    evidence_info=f"本次导出含 {source_count} 张截图。"
    if previous:
        evidence_info+=f"另保留首轮独有的 {len(images)-source_count} 张截图，编号以 first- 开头。两轮共 {len(images)} 张人工截图。"
    evidence_info+=review.get('round_note','')
    docs=['# 人工验收结果与复核',
        f"测试者 {data['tester']}。共 {len(data['cases'])} 项，{review_tally}。"+evidence_info,
        '测试环境按原始填写记录为 '+data['environment']+'。',
        '整份记录最后保存时间为 '+data['updated']+'，换算 UTC+08:00 为 '+summary['export_updated_utc_plus_08']+'。没有逐用例执行起止时间。',
        '下方逐项保留原始文字和原始判定，另列实际结果、核验方式与证据范围。',
        '[原始 JSON]('+ref+'source.json) · [复核意见]('+ref+'review.json) · [截图清单与摘要]('+ref+'image-manifest.json) · [导入摘要]('+ref+'summary.json)',
        '原始 JSON 的 SHA-256 为 `'+summary['source_sha256']+'`。归档文件与用户上传的原始字节一致。',
        '人工账号按用户编号区分。实际使用的账号、输入和截图见各项复核记录。',
        '|用例|标题|原始判定|复核结论|本项截图数|\n|---|---|---|---|---|']
    for case in data['cases']:
        cid=case['id']; note=notes[cid]
        docs[-1]+=f"\n|[{cid}](#{cid.lower()})|{case['title']}|{data['results'][cid]['status']}|{note['review_status']}|{sum(im['case']==cid for im in images)}|"
    html_cases=[]
    for case in data['cases']:
        cid=case['id'];result=data['results'][cid];note=notes[cid]
        docs.extend([f'<a id="{cid.lower()}"></a>\n\n## {cid} {case["title"]}',
            '测试目的　'+case.get('purpose',case['title']),'前置条件　'+case['pre'],
            '\n'.join(f'{i}. {s}' for i,s in enumerate(steps(case),1)),
            '计划输入　'+case['input'],'实际输入　'+note['actual_inputs'],'预期输出　'+case['expected'],
            '测试者实际记录原文\n\n```text\n'+result['actual']+'\n```',
            '原始判定　'+result['status']+'。复核结论　'+note['review_status']+'。',
            '实际结果与核验　'+note['observed'],'证据范围　'+note['limitations'],
            '截图索引　'+' · '.join('['+rid+']('+ref+next(im['file'] for im in images if im['id']==rid)+')' for rid in note['evidence'])])
        if note.get('follow_up'):
            docs.append('待补验步骤　'+note['follow_up'])
        gallery=''
        for im in images:
            if im['case']==cid:
                docs.append(f"![{im['id']} {html.escape(im['original_name'])}]({ref}{im['file']})")
                gallery+='<figure><img loading="lazy" alt="'+html.escape(im['id'])+'" src="'+ref+im['file']+'"><figcaption>'+html.escape(im['id']+' · '+im['original_name'])+'</figcaption></figure>'
        if cid=='M09' and (archive/'original-playlist.png').exists():
            docs.append('[自动核验截图 · 游客打开原片单链接]('+ref+'original-playlist.png)')
            gallery+='<p><a href="'+ref+'original-playlist.png">自动核验截图 · 游客打开原片单链接</a></p>'
        html_cases.append('<article id="'+cid+'"><h2>'+html.escape(cid+' '+case['title'])+'</h2>'+description(case,result,note,data)+gallery+'</article>')
    if observation:
        docs.extend(['## 导入后的只读状态核验',
            '[只读 SQL 与查询结果]('+ref+'database-observation.json)记录查询时点，查询未写入业务数据。该观察只说明查询时的状态。'])
    docs.extend(['## 与自动测试的关系',
        f"保留 {auto_summary['run']} 的 {len(auto_files)} 个自动 Allure 条目及其原始附件，合并后共 {summary['combined_allure_entries']} 项，其中 {tally}。自动测试仍为 24 个模块、96 条断言通过，自动执行日期与人工记录日期分别保留。",
        '本次工作导入人工材料并核验报告，没有重新执行整套自动业务测试。自动断言为人工结果提供补充证据，人工截图的具体覆盖范围已逐项注明。'])
    (report/'manual-results.md').write_text('\n\n'.join(docs)+'\n',encoding='utf8')
    page='<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>人工验收结果与复核</title><style>body{max-width:1100px;margin:30px auto;padding:0 20px;font:16px/1.7 system-ui;color:#234238}article{border-top:1px solid #cdd9d1;padding:20px 0}img{max-width:100%;height:auto}figcaption{overflow-wrap:anywhere;color:#52645b}b{color:#175d45}p{white-space:pre-wrap}</style><h1>人工验收结果与复核</h1><p>测试者 '+html.escape(data['tester'])+'。'+html.escape(review_tally)+'。'+html.escape(evidence_info)+'</p><p>记录最后保存于 '+html.escape(data['updated'])+'。原始 JSON 与逐项复核意见在随附 evidence 目录。</p>'+''.join(html_cases)+'</html>'
    (report/'manual-results.html').write_text(page,encoding='utf8')
    subprocess.run([cli_path(),'generate','allure-results','--single-file','-o','dashboard'],cwd=report,check=True)
    results=[json.loads(p.read_text('utf8')) for p in allure.glob('*-result.json')]
    summary['combined_statuses']=dict(Counter(r['status'] for r in results))
    summary['allure_attachment_count']=sum(len(r.get('attachments',[])) for r in results)
    if len(results)!=summary['combined_allure_entries'] or any(not (allure/a['source']).exists() for r in results for a in r.get('attachments',[])):
        raise RuntimeError('Allure result or attachment validation failed')
    save(archive/'summary.json',summary)
    save(report/'combined-summary.json',summary)
    if publish:
        publish_report(auto, ROOT/'docs/testing', manual=report)
    print(report,flush=True)
    print(json.dumps(summary,ensure_ascii=False,indent=2),flush=True)
    return report,summary


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('--review',type=Path,default=ROOT/'docs/testing/manual-review.json')
    parser.add_argument('--automatic-report',type=Path,required=True)
    parser.add_argument('--observation',type=Path)
    parser.add_argument('--previous',type=Path,help='Earlier manual export for missing screenshots')
    parser.add_argument('--publish',action='store_true',help='将指定的自动报告与人工记录一同发布到 docs/testing/generated/ 并更新 Allure 面板')
    args=parser.parse_args()
    build(args.source,args.review,args.automatic_report,args.observation,args.publish,args.previous)
