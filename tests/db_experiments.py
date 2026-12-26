"""Execute deliberately incorrect SQL beside correct SQL in a disposable DB."""
from datetime import datetime
from decimal import Decimal
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time

import psycopg

from scripts.import_data import load_batch
from tests.import_check import movie
from tests.sql.run import run_cluster


NAIVE = """SELECT count(r.stars), sum(r.stars), avg(r.stars)::text
FROM works w JOIN source_snapshots s USING(work_id)
JOIN work_tags t USING(snapshot_id)
JOIN reviews v ON v.work_id=w.work_id
JOIN ratings r ON r.work_id=w.work_id WHERE w.work_id=1"""
DISTINCT = """SELECT count(DISTINCT r.stars), sum(DISTINCT r.stars)
FROM ratings r WHERE r.work_id=1"""
CORRECT = """WITH votes AS (
  SELECT work_id,count(*) AS n,sum(stars) AS total,avg(stars) AS mean
  FROM ratings GROUP BY work_id
)
SELECT w.work_id,coalesce(v.n,0),coalesce(v.total,0),v.mean::text
FROM works w LEFT JOIN votes v USING(work_id) ORDER BY w.work_id"""
INNER = """SELECT w.work_id,count(r.stars) FROM works w
JOIN ratings r USING(work_id) GROUP BY w.work_id ORDER BY w.work_id"""
VIEW = """SELECT work_id,rating_count,star_sum,avg_stars::text
FROM work_rating_stats ORDER BY work_id"""


def experiment(env, database, evidence):
    with psycopg.connect(host=env['PGHOST'],port=env['PGPORT'],user=env['PGUSER'],
                         password=env['PGPASSWORD'],dbname=database) as db:
        load_batch(db,[movie(91001,'聚合对照 X'),movie(91002,'零票 Y')])
        db.execute("INSERT INTO users(username,password_hash,nickname) VALUES ('compare_a','disabled','甲'),('compare_b','disabled','乙')")
        db.execute("INSERT INTO ratings(user_id,work_id,stars) VALUES (1,1,4),(2,1,4)")
        db.execute("INSERT INTO reviews(user_id,work_id,body) VALUES (1,1,'短评一'),(1,1,'短评二'),(2,1,'短评三')")
        db.commit()
        assert db.execute('SELECT count(*) FROM work_tags WHERE snapshot_id=1').fetchone()[0]==2
        def record(id,title,purpose,sql,expected,actual,explanation):
            actual={k:int(v) if isinstance(v,Decimal) and v==int(v) else v for k,v in actual.items()}
            # Expected constants are declared by the caller before comparison.
            row=dict(id=id,title=title,purpose=purpose,
                input='X 有两票 4 星、两个标签、三条短评；Y 无票。每次实验共用这份已提交初态。',
                steps=['建立并提交固定样本','执行所列 SQL','与预先声明的结果逐字段比较'],
                sql=sql,expected=expected,actual=actual,explanation=explanation,
                result='PASS' if expected==actual else 'FAIL',timestamp=datetime.now().astimezone().isoformat(timespec='seconds'))
            evidence.append(row)
            print(id,row['result'],json.dumps(actual,ensure_ascii=False,default=str),flush=True)
        n,total,mean=db.execute(NAIVE).fetchone()
        record('D01','多表联接放大票数','证明只检查均分无法发现重复计票',NAIVE,
            {'错误查询票数':12,'错误查询总星数':48,'错误查询均分':'4.0000000000000000'},
            {'错误查询票数':n,'错误查询总星数':total,'错误查询均分':mean},
            '两票 × 两标签 × 三短评产生 12 行，总分 8 × 6 = 48，均分仍为 4。该查询是故意写错的对照。')
        n,total=db.execute(DISTINCT).fetchone()
        record('D02','按星级去重导致漏票','证明 DISTINCT stars 不能修复联表重复',DISTINCT,
            {'错误去重票数':1,'错误去重总星数':4},{'错误去重票数':n,'错误去重总星数':total},
            '两个用户恰好都给 4 星，按星级去重会合并成一票。评分应按用户和电影的唯一记录计数。')
        rows=db.execute(CORRECT).fetchall()
        actual={'X 票数':rows[0][1],'X 总星数':rows[0][2],'X 均分':rows[0][3],
                'Y 票数':rows[1][1],'Y 总星数':rows[1][2],'Y 均分':rows[1][3]}
        record('D03','先聚合评分再关联','验证正确统计及零票保留',CORRECT,
            {'X 票数':2,'X 总星数':8,'X 均分':'4.0000000000000000','Y 票数':0,'Y 总星数':0,'Y 均分':None},actual,
            '仅在评分表逐票聚合，再 LEFT JOIN 电影。X 为 (4+4)/2=4，Y 无票，均分为空。')
        rows=db.execute(INNER).fetchall()
        record('D04','内联接遗漏零票电影','验证公开目录不能用有评分记录代替全部电影',INNER,
            {'错误查询电影数':1,'错误查询保留电影':'1'},
            {'错误查询电影数':len(rows),'错误查询保留电影':'、'.join(str(r[0]) for r in rows)},
            'INNER JOIN 仅保留 X，零票 Y 被遗漏。目录应保留 Y，榜单是否含零票需按业务规则单独处理。')
        rows=db.execute(VIEW).fetchall()
        record('D05','生产统计视图对照','将生产视图与固定手算结果比较',VIEW,
            {'X 票数':2,'X 总星数':8,'X 均分':'4.0000000000000000','Y 票数':0,'Y 均分':None},
            {'X 票数':rows[0][1],'X 总星数':rows[0][2],'X 均分':rows[0][3],'Y 票数':rows[1][1],'Y 均分':rows[1][3]},
            '生产视图必须与手算结果一致。相同星级两票、标签和短评均参与反例覆盖。')


def main():
    out=Path(sys.argv[1])
    out.mkdir(parents=True,exist_ok=True)
    start=time.time_ns()//1_000_000
    evidence=[]
    try:
        with TemporaryDirectory(prefix='newdouban-compare-') as folder:
            run_cluster(Path(folder),[],lambda env,db:experiment(env,db,evidence))
    finally:
        payload=dict(start=start,stop=time.time_ns()//1_000_000,experiments=evidence,
                     result='PASS' if len(evidence)==5 and all(r['result']=='PASS' for r in evidence) else 'FAIL')
        (out/'db-experiments.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2,default=str)+'\n',encoding='utf8')
    assert payload['result']=='PASS'
    print('PASS 5 database comparison experiments, temporary cluster removed')


if __name__=='__main__':
    main()
