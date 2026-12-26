"""Build Markdown and Allure 2 from one isolated run; never merge previous results."""
import argparse
import ast
import html
from collections import Counter
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4
from tests.scenarios import SCENARIOS, validate, table, explanation

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT.parent / "NewDouban-materials/test-runs"
REPORT_SOURCES = {"tests/report.py", "tests/scenarios.py", "tests/report_check.py", "tests/manual_import.py"}
REPORT_PAGES = ("results.md", "test-cases.md", "assertions.md", "performance.md", "database-experiments.md")
GROUPS = dict(T1="01 导入与查询", T2="02 用户与会话", T3="03 检索与筛选", T4="04 评分与短评",
              T5="05 数据库约束", T6="06 统计与排名", T7a="07 社区 · 片单", T7b="07 社区 · 点赞",
              T7c="07 社区 · 关注动态", C="08 并发事务")
MODULES = {
    "report_check": ("报告生成器自检","场景映射、数值序列化、预期与实际差异、HTML 转义和缺失项","自检全部通过，96 条断言恰好覆盖一次"),
    "manual_page_check": ("人工记录页回归","隔离浏览器上下文，当前目录的页面及固定只读基线响应","15 项默认待测，旧版 14 项导入保留记录，M15 初始未测试，支持图片保存、刷新及 JSON/HTML 导出"),
    "db_experiments": ("数据库错误写法对照","两票同为 4 星、两标签、三短评、零票电影","错误联表计为 12 票，DISTINCT 星级漏为 1 票，正确查询为 2 票且保留零票电影"),
    "upgrade": ("迁移及兼容性","P15 旧库与冲突样本","检查迁移、旧数据与新接口"),
    "import": ("初始化","40 部离线电影","连续导入两次，复用快照"),
    "batches": ("追加与重启","损坏 JSON、99001 的两个版本","检查整批回滚、重放和重启后最新版本"),
    "source_check": ("离线来源解析","临时 HTML、缺字段和重复短评号","有效样本通过，异常样本被拒"),
    "import_check": ("导入一致性","合成电影及异常批次","核对版本与失败回滚"),
    "common_check": ("数据库连接","不同配置和角色","核验权限与隔离级别"),
    "startup_check": ("服务启动","40 部电影、GET /health","逐片读回，健康检查 200"),
    "test_seed_demo": ("演示数据","内置快照和两个演示账号","核对重复初始化与冲突"),
    "auth": ("账号回归","校验用户名、会话及并发注册","重复注册仅一个成功，过期会话失效"),
    "catalog": ("目录回归","片名、标签及分页参数","检查组合条件与分页边界"),
    "community": ("社区回归","两人操作短评、点赞及片单","核对所有权、重复写和删除联动"),
    "social": ("关注回归","关注关系及动态游标","检查可见性与分页"),
    "ratings.write": ("评分写入","同人同片并发提交","只保留一票"),
    "ratings.ranking": ("排名回归","并列及跨页样本","准确排序及并列名次"),
    "ratings.reconcile": ("统计对账","并发增改删","按评分明细重算，分布和均分一致"),
    "m2_check": ("跨模块集成","多用户与电影样本","执行 M2 集成脚本并核对断言"),
    "m3_check": ("全链路回归","HTTP 会话、多用户读写","执行 M3 集成脚本并核对断言"),
    "acceptance": ("综合验收","独立样本与双事务","完成逐条核验"),
    "sql.run": ("SQL 专项","临时库执行 checks.sql","约束、排名和统计结果符合脚本预期"),
    "catalog_plans": ("10 查询性能","40 部电影追加 10,000 部，五轮交替执行","查询结果相等，10,040 个名次逐项一致"),
    "journey": ("09 浏览器与恢复","两个 Chromium 会话、霸王别姬、2→5 星、短评、点赞、关注、片单",
                "3 人 4.0→5.0，重复赞仍 1，编号查询直达主页，关注与粉丝名单同步，动态 2→0→2→0→2，重启及恢复后 16 表与序列一致")
}


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",",":"))


def lines(path):
    return [json.loads(s) for s in path.read_text("utf8").splitlines()]


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf8")


def details(row):
    group = row["case"].split("-")[0]
    steps, inputs, expected, actual = [], [], [], []
    for s in row["steps"]:
        if "method" in s:
            label = s["user"]+" "+s["method"]+" "+s["path"]
            steps.append(label)
            inputs.append(label+(" "+dump(s["body"]) if s["body"] is not None else ""))
            for key, values in [("expected_http",expected),("actual_http",actual)]:
                values.append(" ".join(str(v) for v in s[key] if v is not None))
        elif "sql" in s:
            steps.append(s.get("ddl") or ("执行写入" if "INSERT" in s["sql"] and not s["sql"].startswith("SELECT") else "查询核验"))
            inputs.append(s["sql"]+(" "+dump(s["params"]) if s.get("params") else ""))
        elif "pair" in s:
            steps.append("两个事务同时提交，再由第三连接核对")
            inputs.append("甲对 X 同时提交 2 星和 5 星")
        elif "input" in s:
            steps.extend(["导入后提交","独立连接读回 7 表并比对字段"])
            inputs.append(s["input"])
        elif "import_audit" in s:
            steps.append("追加对照片")
            inputs.append("91313 暮潮")
    if not steps:
        steps = [row["operation"]]
        inputs = ["data/clean/movies.json 与 40 份 source.json"] if group=="T1" else ["见前置条件及原始记录"]

    def outcome(codes):
        return "HTTP " + " → ".join(codes) if codes else "仅数据库核验，无 HTTP 请求"
    return steps, inputs, outcome(expected), outcome(actual)


def emit(folder, row, key, group, title, description, steps, attachments, category):
    status = "passed" if row["result"]=="PASS" else "failed"
    result = dict(uuid=str(uuid4()),historyId=sha256(key.encode()).hexdigest(),fullName="NewDouban."+key,
                  name=key+" · "+title, descriptionHtml=description, stage="finished", status=status,
                  start=row["start"], stop=row["stop"], attachments=[],
                  labels=[dict(name=k,value=v) for k,v in (("parentSuite",category),("suite",group),
                          ("epic","新豆瓣"),("feature",group),("story",title),("host","localhost"),("thread","回归"))],
                  steps=[dict(name=f"{i}. {v}",stage="finished",status=status if i==len(steps) else "unknown")
                         for i,v in enumerate(steps,1)])
    if status=="passed":
        for item in result["steps"]:
            item["status"]="passed"
    else:
        result["statusDetails"] = {"message":description}
    for name, content, mime in attachments:
        source = str(uuid4())+"-attachment."+name.split(".")[-1]
        (folder/source).write_bytes(content)
        result["attachments"].append(dict(name=name,source=source,type=mime))
    path=folder/(result["uuid"]+"-result.json")
    save(path,result)
    return path


def publish_report(report, dest, *, manual=None):
    """Publish one self-contained snapshot without rewriting the course documents or their evidence."""
    summary = json.loads((report/"evidence/summary.json").read_text("utf8"))
    if not summary.get("complete"):
        raise ValueError("Cannot publish an incomplete run")
    dest.mkdir(parents=True, exist_ok=True)
    current = dest/"generated"
    if current.exists() and not (current/".newdouban-report").is_file():
        raise FileExistsError(f"Refusing to replace an unmanaged directory: {current}")

    # Stage on the same volume. A missing page or a copy error leaves the previous publication intact.
    with TemporaryDirectory(dir=dest, prefix=".publish-") as folder:
        temp = Path(folder)
        staged, previous = temp/"new", temp/"previous"
        shutil.copytree(report/"evidence", staged/"evidence")
        for name in REPORT_PAGES:
            shutil.copyfile(report/name, staged/name)
        if manual is not None:
            combined = json.loads((manual/"combined-summary.json").read_text("utf8"))
            if Path(combined["automatic_report"]).resolve() != report.resolve():
                raise ValueError("Manual results refer to another automatic report")
            shutil.copytree(manual/"evidence", staged/"evidence", dirs_exist_ok=True)
            for name in ("manual-results.md", "manual-results.html"):
                shutil.copyfile(manual/name, staged/name)
            save(staged/"evidence/manual-summary.json", combined)
            summary["manual"] = {k: combined[k] for k in (
                "archive", "cases", "screenshots", "source_screenshots", "submitted", "review", "allure")}
            summary["automatic_allure_entries"] = combined["automatic_allure_entries"]
            summary["allure_entries"] = combined["combined_allure_entries"]
            summary["combined_statuses"] = combined["combined_statuses"]
            save(staged/"evidence/summary.json", summary)
            overview = staged/"results.md"
            auto_text = overview.read_text("utf8").replace("，Allure 共 ", "，Allure 自动部分共 ")
            overview.write_text(
                f"# 合并测试结果\n\n[Allure 面板](../allure.html)共 {summary['allure_entries']} 项，"
                f"其中自动回归 `{summary['run']}` 占 {summary['automatic_allure_entries']} 项，"
                f"[人工验收](manual-results.md)占 {combined['cases']} 项。"
                "详见[合并摘要](evidence/manual-summary.json)。下文的耗时仅统计自动回归。\n\n"
                + auto_text, encoding="utf8")
        (staged/".newdouban-report").write_text(summary["run"], encoding="utf8")
        # The local acceptance site serves this single generated file at its existing URL.
        panel = temp/"allure.html"
        shutil.copyfile((manual or report)/"dashboard/index.html", panel)
        if current.exists():
            current.rename(previous)
        try:
            staged.rename(current)
            panel.replace(dest/"allure.html")
        except OSError:
            if not staged.exists():
                current.rename(staged)
            if previous.exists():
                previous.rename(current)
            raise
    print("已发布", current/"results.md", flush=True)


def build(out, publish=False):
    modules = lines(out/"modules.jsonl")
    cases = lines(out/"acceptance/cases.jsonl") if (out/"acceptance/cases.jsonl").exists() else []
    complete = (set(r["module"] for r in modules)==set(MODULES) and len(modules)==len(MODULES)
                and len({r["case"] for r in cases})==len(cases)==96
                and all(r["result"]=="PASS" for r in modules+cases))
    report = out/("report_"+uuid4().hex[:8])
    raw = report/"evidence"
    raw.mkdir(parents=True)
    allure = report/"allure-results"
    allure.mkdir()
    env = cases[0]["environment"] if cases else "P17"
    (allure/"environment.properties").write_text("Run="+out.name+"\nStack="+env+"\n",encoding="utf8")
    date = datetime.fromtimestamp(modules[0]["start"]/1000).astimezone().isoformat(timespec="seconds")
    counts = Counter(r["result"] for r in cases)
    summary = dict(run=out.name,start=date,environment=env,complete=complete,
                   modules=Counter(r["result"] for r in modules),cases=counts,
                   manual="独立填写，未计入自动测试")
    save(raw/"summary.json",summary)
    shutil.copyfile(out/"modules.jsonl",raw/"modules.jsonl")
    if cases:
        shutil.copyfile(out/"acceptance/cases.jsonl",raw/"cases.jsonl")
    if cases and len(cases)==96:
        validate(cases)
    by_id={r["case"]:r for r in cases}
    docs=["# 业务场景验收报告", f"{date} · {out.name} · {env}",
          "36 个业务场景覆盖 96 条底层断言，每条恰好归属一次。场景按所含断言共同判定。每个技术组重新初始化，组内连续执行。甲、乙、丙的编号为 1、2、3，X、Y 的编号为 1、2。",
          "预期来自脚本中预先声明的夹具与规则，实际来自本轮请求和独立数据库读取。字段表分别解释两者，保留原始精度。PostgreSQL Decimal 在 JSONL 中保存为字符串，数值字段按数值比较，正文、用户名和布尔值保持原类型比较。口令不保存。人工验收另行填写。",
          "|业务场景|测试目的|底层断言|人工对应|结果|", "|---|---|---|---|---|"]
    assertion_docs=["# 底层断言逐字段实测", f"{date} · {out.name}",
        "全部 96 条断言均保留。[业务场景](test-cases.md)提供分组阅读入口。[JSONL](evidence/cases.jsonl)保存 SQL、参数、响应及起止时间。每个字段独立解释预期和实际，空集合也参与比较。"]
    last=None
    for i,r in enumerate(cases,1):
        key=r["case"]
        g=key.split("-")[0]
        if g!=last:
            assertion_docs.append(f'<a id="{g.lower()}"></a>\n\n## {GROUPS[g]}')
            last=g
        steps,inputs,exp,got=details(r)
        pre=r["pre"]+("，接续 "+r["after"] if r["after"] else "")
        assertion_docs.append(f'<a id="{key.lower()}"></a>\n\n'+f"### {key}　{r['operation']}\n\n前置条件　{pre}\n\n"+
            "\n".join(f"{n}. {v}" for n,v in enumerate(steps,1))+
            "\n\n测试输入\n\n```text\n"+"\n".join(inputs)+"\n```\n\n"+
            f"预期请求结果　{exp}\n\n实际请求结果　{got}\n\n"+explanation(r)+"\n\n"+table(r)+
            f"\n\n**{r['result']}** · 原始证据第 {i} 行 [JSONL](evidence/cases.jsonl#L{i})")
    scenario_rows=[]
    for key,title,purpose,members,manual in SCENARIOS if len(cases)==96 else []:
        rows=[by_id[c] for c in members]
        passed=all(r["result"]=="PASS" for r in rows)
        scenario_rows.append(dict(id=key,title=title,purpose=purpose,assertions=members,manual=manual,result="PASS" if passed else "FAIL"))
        docs.append(f"|[{key} {title}](#{key.lower()})|{purpose}|{'、'.join(members)}|{manual}|{'PASS' if passed else 'FAIL'}|")
    for scenario in scenario_rows:
        key,title,purpose,members,manual=(scenario[k] for k in ("id","title","purpose","assertions","manual"))
        rows=[by_id[c] for c in members]
        pre=rows[0]["pre"]+("，先完成 "+rows[0]["after"] if rows[0]["after"] else "")
        procedures=[]
        inputs=[]
        for r in rows:
            procedures.extend(f"{r['case']}　{s}" for s in details(r)[0])
            inputs.extend(details(r)[1])
        docs.append(f'<a id="{key.lower()}"></a>\n\n## {key} {title}\n\n测试目的　{purpose}\n\n前置条件　{pre}\n\n'+
            "\n".join(f"{i}. {s}" for i,s in enumerate(procedures,1))+"\n\n测试输入\n\n```text\n"+"\n".join(inputs)+"\n```\n\n"+
            "\n\n".join(f"### {r['case']} {r['operation']}\n\n{explanation(r)}\n\n"+table(r)+
                f"\n\n请求预期　{details(r)[2]}\n\n请求实际　{details(r)[3]}\n\n证据见 [底层断言](assertions.md#{r['case'].lower()}) 与 JSONL 第 {cases.index(r)+1} 行。" for r in rows)+
            f"\n\n场景判定　**{scenario['result']}**。人工用例关联　{manual}。")
        desc='<h3>测试目的</h3><p>'+html.escape(purpose)+'</p><h3>前置条件</h3><p>'+html.escape(pre)+'</p>'
        desc+='<h3>编号步骤</h3><ol>'+''.join('<li>'+html.escape(s)+'</li>' for s in procedures)+'</ol>'
        desc+='<h3>测试输入</h3><pre>'+html.escape("\n".join(inputs))+'</pre>'
        desc+=''.join('<h3>'+html.escape(r['case']+' '+r['operation'])+'</h3><p>'+html.escape(explanation(r))+'</p><p>'+html.escape(details(r)[2]+' / 实测 '+details(r)[3])+'</p>'+table(r,True) for r in rows)
        record=dict(result=scenario['result'],start=min(r['start'] for r in rows),stop=max(r['stop'] for r in rows))
        result_path=emit(allure,record,key,GROUPS[rows[0]['case'].split('-')[0]],title,desc,
             [r['case']+' '+r['operation']+' '+r['result'] for r in rows],
             [(key+'.json',json.dumps(rows,ensure_ascii=False,indent=2).encode(),'application/json')],"业务场景")
        item=json.loads(result_path.read_text('utf8'))
        for step,r in zip(item['steps'],rows):
            step.update(status='passed' if r['result']=='PASS' else 'failed',start=r['start'],stop=r['stop'],description=explanation(r))
        save(result_path,item)
    summary['business_scenarios']=dict(Counter(r['result'] for r in scenario_rows))
    summary['stop']=datetime.fromtimestamp(max(m['stop'] for m in modules)/1000).astimezone().isoformat(timespec='seconds')
    summary['duration_seconds']=round((max(m['stop'] for m in modules)-min(m['start'] for m in modules))/1000,3)
    summary['allure_entries']=len(scenario_rows)+len(modules)-(1 if len(scenario_rows)==36 else 0)
    save(raw/'summary.json',summary)
    save(raw/'scenarios.json',scenario_rows)
    (report/'test-cases.md').write_text("\n\n".join(docs)+"\n",encoding='utf8')
    (report/'assertions.md').write_text("\n\n".join(assertion_docs)+"\n",encoding='utf8')
    overview = ["# 本轮自动测试",f"{date} · {env} · {out.name}","",
                f"模块通过 {summary['modules']['PASS']}/{len(modules)}，其中综合验收通过 {counts['PASS']}/{len(cases)}。"
                "Allure 将综合验收展开为 36 个业务场景，其余模块各展示一次。96 条底层断言包含于场景步骤，人工验收另行记录。","",
                "|模块|输入|预期及操作|实际结果节选|判定与日志|","|---|---|---|---|---|"]
    for m in modules:
        key = m["module"]
        title, inputs, exp = MODULES[key]
        path = out/(key+".log")
        log = path.read_text("utf8",errors="replace") if path.exists() else "无日志"
        log = re.sub(r"(?i)[A-Z]:\\Users\\[^\\\r\n]+\\",r"<USER>\\",log).replace(str(ROOT),"<ROOT>")
        (raw/(key+".txt")).write_text(log,encoding="utf8")
        tail = (log.strip().splitlines() or ["无输出"])[-1].replace("|","/")[:140]
        overview.append(f"|{key} · {title}|{inputs}|{exp}|{tail}|[{m['result']}](evidence/{key}.txt)|")
        if key=="acceptance" and len(scenario_rows)==36:
            continue
        attachments=[(key+".txt",log.encode(),"text/plain")]
        if key=="journey":
            for file in ("rating.png","people.png","profile.png","feed.png","restore.json"):
                if (out/file).exists():
                    shutil.copyfile(out/file,raw/file)
                    attachments.append((file,(out/file).read_bytes(),"image/png" if file.endswith("png") else "application/json"))
        if key=="db_experiments" and (out/"db-experiments.json").exists():
            payload=json.loads((out/"db-experiments.json").read_text("utf8"))
            shutil.copyfile(out/"db-experiments.json",raw/"db-experiments.json")
            attachments.append(("db-experiments.json",(out/"db-experiments.json").read_bytes(),"application/json"))
            experiment_docs=["# 数据库错误写法对照",date,
                "错误查询是专门构造的教学反例，预期错误结果在运行前写入脚本。反例复现成功不表示产品存在同类缺陷。正确查询与生产统计视图同时核验。所有 SQL 和输入均保存在本轮证据中。"]
            for e in payload["experiments"]:
                experiment_docs.extend(["## "+e["id"]+" "+e["title"],"测试目的　"+e["purpose"],"前置条件及输入　"+e["input"],
                    "\n".join(f"{i}. {s}" for i,s in enumerate(e["steps"],1)),"```sql\n"+e["sql"]+"\n```",
                    "|核验字段|预期|实际|一致|","|---|---|---|---|",
                    *[f"|{k}|{v}|{e['actual'][k]}|{'是' if v==e['actual'][k] else '否'}|" for k,v in e["expected"].items()],
                    "计算与判定说明　"+e["explanation"],"判定　"+e["result"]])
            experiment_docs.append("[机器可读原始结果](evidence/db-experiments.json)")
            (report/"database-experiments.md").write_text("\n\n".join(experiment_docs)+"\n",encoding="utf8")
        emit(allure,m,key,title,title,"<p>输入　"+html.escape(inputs)+"</p><p>预期　"+html.escape(exp)+"</p><p>实测　"+html.escape(tail)+"</p><p>完整过程见附件。</p>",
             [inputs,exp,tail],attachments,"专项回归")
        if key=="catalog_plans":
            perf = ["# 完整回归中的查询对照", f"{out.name} · 模块开始于 {datetime.fromtimestamp(m['start']/1000).astimezone().isoformat(timespec='seconds')}","",
                    "下表只取本轮 catalog_plans 日志。课程报告中的独立专项计时另行保存。","",
                    "两个查询先逐行对比，再交替执行五轮 EXPLAIN ANALYZE，取中位数。耗时受本机负载和缓存影响。"
                    "real40 搜索海，银同时筛选两种标签，no_index 在事务内移除索引后搜索银河。rank1000 对照前 20 条，stats20 对照 20 部的聚合方式。","",
                    "|场景|结果数|基准 ms|对照 ms|基准块数|对照块数|","|---|---|---|---|---|---|"]
            for name,n,pairs in re.findall(r"^(\S+) equal (\d+) median ms/blocks (\[.*\])",log,re.M):
                (a,b),(c,d)=ast.literal_eval(pairs)
                perf.append(f"|{name}|{n}|{a}|{c}|{b}|{d}|")
            perf.extend(["",*[s for s in log.splitlines() if s.startswith(("rank10040","PASS exact"))],
                         "","[本轮执行计划路径与输出](evidence/catalog_plans.txt)"])
            (report/"performance.md").write_text("\n".join(perf)+"\n",encoding="utf8")
    if (out/"provenance.json").exists():
        provenance=json.loads((out/"provenance.json").read_text("utf8"))
        current=source_manifest()
        changed=[p for p in dict.fromkeys([*provenance["source_sha256"],*current]) if provenance["source_sha256"].get(p)!=current.get(p)]
        provenance["source_unchanged_during_run"]=not changed
        provenance["changed_sources_since_run_start"]=changed
        provenance["report_generation_source_sha256"]=current
        provenance["test_subject_unchanged"]=not (set(changed)-REPORT_SOURCES)
        save(raw/"provenance.json",provenance)
        if not provenance["test_subject_unchanged"]:
            complete=False
            summary["complete"]=False
            save(raw/"summary.json",summary)
        overview.extend(["",f"业务场景通过 {summary['business_scenarios'].get('PASS',0)}/{len(scenario_rows)}，Allure 共 {summary['allure_entries']} 项。",
            f"总耗时 {summary['duration_seconds']} 秒。结束时间 {summary['stop']}。",
            "[源码与命令记录](evidence/provenance.json)包含 Git 提交、工作区修改、源码摘要和运行命令。未提交的源码变更也纳入摘要。",
            "[数据库错误写法对照](database-experiments.md) · [本轮查询对照](performance.md) · [业务场景](test-cases.md) · [全部底层断言](assertions.md)"])
        if changed:
            overview.append("开始运行后调整的文件为 "+"、".join(changed)+"。报告生成器修正独立于业务源码，保留运行开始与报告生成时两份源码摘要。")
    (report/"results.md").write_text("\n".join(overview)+"\n",encoding="utf8")
    cli = shutil.which("allure")
    if not cli:
        raise RuntimeError("Install Allure 2 CLI and Java")
    subprocess.run([cli,"generate","allure-results","--single-file","-o","dashboard"],cwd=report,check=True)
    print(report, summary,flush=True)
    if not complete:
        raise SystemExit("Incomplete or failed run. Report retained outside repository.")
    if publish:
        publish_report(report, ROOT/"docs/testing")


def source_manifest():
    files=[]
    for folder in ('app','scripts','tests','db'):
        files.extend(p for p in (ROOT/folder).rglob('*') if p.is_file() and p.suffix in ('.py','.sql','.js','.css','.html') and '__pycache__' not in p.parts)
    files.extend((ROOT/'docs/testing/manual').glob('*'))
    return {str(p.relative_to(ROOT)).replace('\\','/'):sha256(p.read_bytes()).hexdigest() for p in sorted(files)}


def record_provenance(out):
    def git(*args):
        return subprocess.check_output(['git',*args],cwd=ROOT,encoding='utf8').strip()
    save(out/'provenance.json',dict(command=[sys.executable,*sys.argv],python=sys.version,
        git_head=git('rev-parse','HEAD'),git_status=git('status','--short'),source_sha256=source_manifest(),
        started=datetime.now().astimezone().isoformat(timespec='seconds'),
        full_suite_database_connect_timeout_seconds=15,application_default_connect_timeout_seconds=5))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("name",nargs="?",default="run_"+datetime.now().strftime("%Y%m%d_%H%M%S"))
    parser.add_argument("--existing",action="store_true")
    parser.add_argument("--publish",action="store_true",help="更新 docs/testing/generated/ 和 Allure 面板，保留整理稿及其证据")
    args=parser.parse_args()
    if not args.name.isidentifier():
        parser.error("Invalid run name")
    out=BASE/args.name
    if not args.existing:
        if out.exists():
            parser.error("Choose a new name")
        out.mkdir(parents=True)
        record_provenance(out)
        ret=subprocess.run([sys.executable,"-B","-X","utf8","-u","-m","tests.p16",args.name,"--full"])
        if ret.returncode and not (out/"modules.jsonl").exists():
            raise SystemExit(ret.returncode)
        build(out,args.publish and not ret.returncode)
        raise SystemExit(ret.returncode)
    build(out,args.publish)
