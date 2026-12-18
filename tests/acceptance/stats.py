from collections import Counter
from decimal import Decimal, ROUND_HALF_UP

from scripts.import_data import load_batch
from tests.import_check import movie
from .audit import connection, api, read, standard, log
from .business import R, V


def manual(n,total,bins):
    avg = Decimal(total)/n if n else None
    return dict(n=n,sum=total,bins=list(map(int,bins)),avg=Decimal(f"{avg:.16f}") if n else None,
                display=str(avg.quantize(Decimal(".1"),rounding=ROUND_HALF_UP)) if n else None)


def project(stats):
    avg = stats["avg_stars"]
    assert avg is None or isinstance(avg,str)
    return dict(n=stats["rating_count"],sum=stats["star_sum"],avg=Decimal(avg) if avg is not None else None,
                display=stats["display_stars"],bins=[stats[f"star_{k}"] for k in range(1,6)])


def snapshot(label, votes, expected, positions, write=None, review_count=3, extra=False):
    # Never read the tested view for the independent reference.
    hands = {1:expected,2:manual(2,8,"00101")}
    raw = {1:votes,2:[(1,5),(2,3)]}
    if extra:
        hands[3] = manual(3,8,"11001")
        raw[3] = [(1,2),(2,5),(3,1)]
    ranks = api(0,"GET","/rankings")
    ranking = [(row["work"]["work_id"],row["rank_no"]) for row in ranks["items"]]
    sql = "SELECT user_id,stars FROM ratings WHERE work_id=%s ORDER BY user_id"
    current = {}
    for wid, hand in hands.items():
        path = f"/works/{wid}"
        rows = read(sql,(wid,))
        stars = [s for _,s in rows]
        bins = Counter(stars)
        calc = manual(len(stars),sum(stars),"".join(str(bins[i]) for i in range(1,6)))
        detail = api(0,"GET",path)
        stats = api(0,"GET",path+"/stats")
        ranked = next((project(row["stats"]) for row in ranks["items"] if row["work"]["work_id"]==wid),None)
        current[wid] = dict(rows=rows,calculated=calc,detail=project(detail["stats"]),stats=project(stats),ranking=ranked)
        if wid==1:
            meta = [len(detail["tags"]),len(detail["reviews"]),detail["sources"][0]["reference_rating"]["value"]]
        if wid==3:
            log.action(independent_sample=detail["title"],source=detail["subject_id"])
    expected_values = {k:dict(rows=raw[k],calculated=v,detail=v,stats=v,ranking=v if v["n"] else None) for k,v in hands.items()}
    actual_self = [[(r["work_id"],r["stars"]) for r in api(i,"GET","/me/records")["ratings"] if r["work_id"]==1] for i in (1,2)]
    wanted_self = [[(1,s) for j,s in votes if j==i] for i in (1,2)]
    log.verify(label,[expected_values,positions,len(positions),[2,review_count,7.5],wanted_self,expected if write else None],
               [current,ranking,ranks["total"],meta,actual_self,project(write["stats"]) if write else None])


def stats():
    standard("T6","X 从零票起，Y 两票均分 4，另连逐票核算")
    empty = manual(0,0,"00000")
    top = manual(1,5,"00001")
    first,tied,last = [(1,1),(2,2)],[(1,1),(2,1)],[(2,1),(1,2)]
    snapshot("0 初始",[],empty,[(2,1)])
    a = api(1,"POST",R,{"stars":5})
    ar = R+"/"+str(a["rating"]["publication_seq"])
    snapshot("1 甲 5",[(1,5)],top,first,a)
    api(1,"POST",R,{"stars":1},409,"RATING_EXISTS")
    snapshot("1a 甲重复新增 1 星被拒",[(1,5)],top,first)
    api(2,"PATCH",ar,{"stars":4},403,"FORBIDDEN")
    snapshot("1b 乙改甲被拒",[(1,5)],top,first)
    b = api(2,"POST",R,{"stars":3})
    br = R+"/"+str(b["rating"]["publication_seq"])
    snapshot("2 乙 3",[(1,5),(2,3)],manual(2,8,"00101"),tied,b)
    change = api(1,"PATCH",ar,{"stars":1})
    snapshot("3 甲 5 改 1",[(1,1),(2,3)],manual(2,4,"10100"),last,change)
    snapshot("4 乙删",[(1,1)],manual(1,1,"10000"),last,api(2,"DELETE",br))
    snapshot("5 甲删至零票",[],empty,[(2,1)],api(1,"DELETE",ar))

    standard("T6","同星组，另建新片 91313 作为低分对照",(1,2,3))
    with connection("owner") as db:
        log.action(import_audit=load_batch(db,[movie(91313,"P13A 暮潮")]))
    for i,s in enumerate((2,5,1),1):
        api(i,"POST","/works/3/ratings",{"stars":s})
    a = api(1,"POST",R,{"stars":4})
    snapshot("同均分 4，Y 两票领先 X 一票",[(1,4)],manual(1,4,"00010"),
             [(2,1),(1,2),(3,3)],a,extra=True)
    b = api(2,"POST",R,{"stars":4})
    equal = manual(2,8,"00020")
    order = [(1,1),(2,1),(3,3)]
    snapshot("同星两票，X 两标签三短评，新片 2+5+1，名次 1、1、3",[(1,4),(2,4)],equal,order,b,extra=True)
    api(1,"POST",V,{"body":"只增一评"})
    snapshot("增一评不改票数",[(1,4),(2,4)],equal,order,review_count=4,extra=True)

    standard("T6","三票 5、5、1，独立初态",(1,2,3))
    for i,s in enumerate((5,5,1),1):
        c = api(i,"POST",R,{"stars":s})
    snapshot("三票总分 11，均分 11/3",[(1,5),(2,5),(3,1)],manual(3,11,"10002"),last,c)
