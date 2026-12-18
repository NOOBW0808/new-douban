from secrets import token_urlsafe
from .audit import api, log, standard, read, NAMES

X = "/works/1"
R = X+"/ratings"
V = X+"/reviews"


def accounts():
    standard("T2","两名新用户分别注册、登录",())
    for u in [4,5]:
        credentials = dict(username=NAMES[u],password=token_urlsafe())
        body = dict(**credentials,nickname="新"+str(u))
        a = api(u,"POST","/users",body)
        api(u,"GET","/me",status=401,code="AUTH_REQUIRED")
        log.verify(f"{NAMES[u]} 注册，另行登录前无身份",[u,NAMES[u],"新"+str(u),True],
                   [a["user_id"],a["username"],a["nickname"],bool(a["registered_at"])])
        api(u,"POST","/sessions",dict(username=NAMES[u],password=token_urlsafe()),401,"BAD_CREDENTIALS")
        api(u,"GET","/me",status=401,code="AUTH_REQUIRED")
        account = api(u,"POST","/sessions",credentials)["account"]
        me = api(u,"GET","/me")
        log.verify(f"{NAMES[u]} 错密拒绝，再以正确密码登录",[a,a],[account,me])
    api(4,"POST","/users",body,409,"USERNAME_TAKEN")
    log.verify("重复注册乙",[(5,)],read("SELECT count(*) FROM users"))
    for u in [4,5]:
        api(u,"PUT",X+"/status",{"status":"想看"})
        api(u,"POST",R,{"stars":u})
        api(u,"POST",V,{"body":NAMES[u]})
        api(u,"POST","/playlists",{"name":NAMES[u],"description":"记录"})
    for u in [4,5]:
        p = api(u,"GET","/me/records")
        log.verify(f"{NAMES[u]} 四类记录仅本人",[[u]]*4,
                   [[row.get("user_id",row.get("owner_id")) for row in p[key]]
                    for key in ["statuses","ratings","reviews","playlists"]])
    api(4,"DELETE","/sessions/current",status=204)
    api(4,"POST","/works/2/ratings",{"stars":1},401,"AUTH_REQUIRED")
    api(4,"GET",X)
    log.verify("甲退出后写入失败，公开读、乙身份有效",[[],5],
               [read("SELECT stars FROM ratings WHERE user_id=4 AND work_id=2"),api(5,"GET","/me")["user_id"]])


def browse():
    standard("T3","游客、甲两种身份，X 有标签 1、2，Y 仅 2",(1,))
    for u in (0,1):
        label = NAMES[u]+" "
        tags = api(u,"GET","/tags")["items"]
        log.verify(label+"标签",[(1,"甲类"),(2,"乙类")],sorted((t["tag_id"],t["name"]) for t in tags))
        for q,ids in [("",[1,2]),("?q=x",[1]),("?tag_id=1",[1]),("?tag_id=1&tag_id=2",[1]),
                      ("?q=X&tag_id=2",[1]),("?q=Y&tag_id=1",[]),("?q=none",[]),("?q=%25",[])]:
            result = api(u,"GET","/works"+q)
            log.verify(label+"列表"+q,[len(ids),ids],[result["total"],[w["work_id"] for w in result["items"]]])
        x = api(u,"GET",X)
        log.verify(label+"详情、来源分、来源短评和全部站内短评",
                   ["测试 X",2026,"合成数据",["测试导演"],["甲类","乙类"],7.5,5,0,None,
                    [(1,2,"乙评 X 一"),(2,2,"乙评 X 二"),(3,3,"丙评 X")]],
                   [x["title"],x["year"],x["summary"],[d["name"] for d in x["directors"]],[t["name"] for t in x["tags"]],
                    x["sources"][0]["reference_rating"]["value"],len(x["sources"][0]["comments"]),
                    x["stats"]["rating_count"],x["stats"]["avg_stars"],sorted((v["review_id"],v["user_id"],v["body"]) for v in x["reviews"])])


def content():
    standard("T4","甲、乙，X 初始无评分")
    api(0,"PUT",X+"/status",{"status":"想看"},401,"AUTH_REQUIRED")
    api(0,"POST",V,{"body":"游客"},401,"AUTH_REQUIRED")
    for status in ("想看","在看","看过"):
        api(1,"PUT",X+"/status",{"status":status})
        log.verify("甲切换"+status+"，无伴生评分、短评",[(status,None,None)],read(
            "SELECT status,stars,body FROM work_statuses LEFT JOIN ratings USING(user_id,work_id) "
            "LEFT JOIN reviews USING(user_id,work_id) WHERE user_id=1 AND work_id=1"))
    r = api(1,"POST",R,{"stars":5})["rating"]["publication_seq"]
    v = api(1,"POST",V,{"body":"甲初稿"})["review_id"]
    rp,vp = R+"/"+str(r),"/reviews/"+str(v)
    sql = ("SELECT status,stars,body,(SELECT count(*) FROM rating_history),(SELECT count(*) FROM review_history) "
           "FROM work_statuses LEFT JOIN ratings USING(user_id,work_id) LEFT JOIN reviews USING(user_id,work_id) WHERE user_id=1 AND work_id=1")
    log.verify("甲发表，乙读回",[(5,"甲初稿")],[(w["stats"]["star_sum"],next(t["body"] for t in w["reviews"] if t["review_id"]==v)) for w in [api(2,"GET",X)]])
    for path,body in [(rp,{"stars":2}),(vp,{"body":"代改"})]:
        for method in ["PATCH","DELETE"]:
            api(2,method,path,body if method=="PATCH" else None,403,"FORBIDDEN")
            log.verify("乙越权 "+method+" "+path,[("看过",5,"甲初稿",0,0)],read(sql))
    api(2,"POST",vp+"/likes")
    api(1,"PATCH",rp,{"stars":1})
    api(1,"PATCH",vp,{"body":"定稿"})
    log.verify("作者各改一次，归档",[("看过",1,"定稿",1,1)],read(sql))
    api(1,"DELETE",rp)
    log.verify("删分保留标记、短评和赞",[[("看过",None,"定稿",0,1)],1],[read(sql),api(2,"GET",vp+"/likes")["like_count"]])
    new = api(1,"POST",R,{"stars":2})["rating"]
    api(1,"PATCH",rp,{"stars":3},404,"NOT_FOUND")
    api(1,"DELETE",vp,status=204)
    log.verify("重评换号，旧号无效，删评清赞和历史，保留新分", [True,[("看过",2,None,0,0)],[(0,)]],
               [new["publication_seq"]!=r,read(sql),read("SELECT count(*) FROM review_likes")])


def playlists():
    standard("T7a","甲已有片单 1，乙无片单")
    p = api(1,"POST","/playlists",dict(name="双片",description="甲收藏"))
    path = "/playlists/"+str(p["playlist_id"])
    log.verify("甲创建，乙查看空单",[1,"双片","甲收藏",True,[]],
               [p["owner_id"],p["name"],p["description"],bool(p["created_at"]),api(2,"GET",path)["items"]])
    items = path+"/items"
    api(2,"POST",items,dict(work_id=1,recommendation="越权"),403,"FORBIDDEN")
    for i in (1,2):
        api(1,"POST",items,dict(work_id=i,recommendation="推荐"+str(i)))
    api(1,"POST",items,dict(work_id=1,recommendation="替换"),409,"ITEM_EXISTS")
    api(2,"DELETE",items+"/1",status=403,code="FORBIDDEN")
    api(2,"DELETE",path,status=403,code="FORBIDDEN")
    for u in (1,2):
        cards = api(u,"GET","/users/1/playlists")["items"]
        detail = api(u,"GET",path)
        log.verify(NAMES[u]+" 看甲列表、明细，越权和重复未覆盖",[[1,2],[(1,"推荐1"),(2,"推荐2")]],
                   [sorted(c["playlist_id"] for c in cards),[(i["work_id"],i["recommendation"]) for i in detail["items"]]])
    api(1,"DELETE",items+"/1",status=204)
    log.verify("甲移 X 留 Y",[2],[i["work_id"] for i in api(1,"GET",path)["items"]])
    api(1,"DELETE",path,status=204)
    api(2,"GET",path,status=404,code="NOT_FOUND")
    log.verify("删单清明细，原单推荐语及两片仍在",[(1,2,"甲推荐 Y",2)],read("SELECT playlist_id,work_id,recommendation,(SELECT count(*) FROM works) FROM list_items"))


def likes():
    standard("T7b","甲乙丙，短评 1 属乙，初始 0 赞",(1,2,3))
    p = "/reviews/1/likes"
    api(2,"POST",p,status=403,code="FORBIDDEN")
    for u,method,n in [(0,"GET",0),(1,"POST",1),(1,"重复",1),(1,"DELETE",0),(1,"POST",1),(3,"POST",2),(1,"DELETE",1),(1,"DELETE",1)]:
        if method=="重复":
            api(u,"POST",p,status=409,code="LIKE_EXISTS")
        elif method!="GET":
            api(u,method,p+("/me" if method=="DELETE" else ""))
        current = api(0,"GET",p)
        detail = api(0,"GET",X)
        log.verify(NAMES[u]+" "+method+" 公开赞数与逐评详情",[n,[(1,n),(2,0),(3,0)]],
                   [current["like_count"],sorted((v["review_id"],v["like_count"]) for v in detail["reviews"])])
    api(2,"DELETE","/reviews/1",status=204)
    api(1,"GET",p,status=404,code="NOT_FOUND")
    log.verify("乙删评后赞清空",[],read("SELECT * FROM review_likes"))


def social():
    standard("T7c","甲乙无关系，乙已有关注前内容")
    follow = "/me/following"
    p = follow+"/2"

    def check_lists():
        return [[v["user_id"] for v in api(u,"GET",path)["items"]] for u in (1,2) for path in (follow,"/me/followers")]

    def feed():
        return [(e["user_id"],e["kind"],e.get("stars",e.get("body"))) for e in api(1,"GET","/me/feed")["items"]]

    log.verify("甲未关注",[],feed())
    api(1,"POST",follow+"/1",status=422,code="SELF_FOLLOW")
    api(1,"POST",p)
    api(1,"POST",p,status=409,code="FOLLOW_EXISTS")
    previous = [(2,"rating",3),(2,"review","乙评 X 一"),(2,"review","乙评 X 二")]
    log.verify("拒自关、拒重复，关注前评分及短评可见",[[[2],[],[],[1]],previous],[check_lists(),feed()])
    api(2,"POST",follow+"/1")
    seq = api(2,"POST",R,{"stars":2})["rating"]["publication_seq"]
    vid = api(2,"POST",V,{"body":"首版"})["review_id"]
    rp,vp = R+"/"+str(seq),"/reviews/"+str(vid)
    log.verify("互关，乙先评分后短评",[[[2],[2],[1],[1]],previous+[(2,"rating",2),(2,"review","首版")]],[check_lists(),feed()])
    api(2,"PATCH",rp,{"stars":5})
    api(2,"PATCH",vp,{"body":"段内改"})
    history = previous+[(2,"rating",5),(2,"review","段内改")]
    log.verify("段内编辑，原序展示",history,feed())
    api(1,"DELETE",p)
    api(1,"DELETE",p)
    api(2,"PATCH",rp,{"stars":1})
    api(2,"PATCH",vp,{"body":"段外改"})
    api(2,"POST",V,{"body":"空档发表"})
    log.verify("两次取关，反向独立，全部隐藏",[[[],[2],[1],[]],[]],[check_lists(),feed()])
    api(1,"POST",p)
    api(2,"POST",V,{"body":"重关发表"})
    tail = [(2,"review","空档发表"),(2,"review","重关发表")]
    log.verify("重关看最新版及空档",previous+[(2,"rating",1),(2,"review","段外改")]+tail,feed())
    api(2,"DELETE",rp)
    api(2,"DELETE",vp,status=204)
    api(2,"POST",R,{"stars":4})
    log.verify("删除移除旧内容，重评另计",previous+tail+[(2,"rating",4)],feed())
