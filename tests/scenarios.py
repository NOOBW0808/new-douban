"""Business scenario catalog and lossless, named views of acceptance evidence."""
import html
import json
from decimal import Decimal, InvalidOperation


def ids(group, *numbers):
    return [f"{group}-{n:02}" for n in numbers]


# The order within each technical group is meaningful. A scenario may compare
# guest and signed-in reads from two separate parts of the same group.
SCENARIOS = [
    ("B01", "来源元数据可追溯", "核对交付样本的来源与固定清洗文件", ["T1-01M"], "M01"),
    ("B02", "空库初始化", "在独立 schema 建立完整的 16 张业务表", ids("T1",2), "M01"),
    ("B03", "首次导入字段覆盖", "按七张来源表核对行数，由独立连接验证提交及全部字段", ids("T1",3), "M01"),
    ("B00", "重复导入幂等性", "重复导入复用快照且不增行", ids("T1",4), "M01"),
    ("B04", "双账号注册与登录", "注册不自动授予登录身份，错误密码不能建立会话", ids("T2",1,2,3,4,5), "M02 M03"),
    ("B05", "个人记录归属", "两人的标记、评分、短评和片单分别归属本人", ids("T2",6,7), "M11"),
    ("B06", "退出后的访问边界", "退出撤销写入身份，公开阅读及另一人会话仍有效", ids("T2",8), "M03"),
    ("B07", "公开目录与标签", "游客和登录用户看到一致的标签及完整目录", ids("T3",1,2,11,12), "M01"),
    ("B08", "片名检索", "大小写检索命中同一电影", ids("T3",3,13), "M01"),
    ("B09", "标签及组合筛选", "多标签采用交集，并与片名条件共同生效", ids("T3",4,5,6,14,15,16), "M01"),
    ("B10", "空结果与特殊字符", "矛盾条件、无匹配词和百分号不会扩大结果集", ids("T3",7,8,9,17,18,19), "M01"),
    ("B11", "电影详情的数据边界", "分别呈现来源分、来源短评与本站评分、本站短评", ids("T3",10,20), "M01"),
    ("B12", "观影标记独立保存", "切换三种状态不会生成评分或短评", ids("T4",1,2,3), "M04"),
    ("B13", "内容发表与作者权限", "乙可读甲内容，越权修改或删除会被拒绝且数据不变", ids("T4",4,5,6,7,8), "M07 M11"),
    ("B14", "作者更新及独立删除", "改分和改评保留当前值，删分保留标记、短评与赞", ids("T4",9,10), "M06 M12"),
    ("B15", "重新评分与级联清理", "重新评分使用新发布编号，旧编号失效，删评清赞", ids("T4",11), "M12"),
    ("B16", "评分输入边界", "八种非法输入均拒绝，合法评分仍可写入", ids("T5",*range(1,10)), "M05"),
    ("B17", "账号和评分唯一性", "数据库直接写入也执行用户名和同人同片唯一约束", ids("T5",10,11), "自动 SQL"),
    ("B18", "星级和外键约束", "绕过接口后，CHECK、非空与作品外键仍有效", ids("T5",12,13,14,15), "自动 SQL"),
    ("B19", "社区关系约束", "片单项、点赞、关注唯一且禁止自关注", ids("T5",16,17,18,19), "自动 SQL"),
    ("B20", "零票与首次评分", "零票均分为空，新增一票后各统计出口一致", ids("T6",1,2), "M04 M05"),
    ("B21", "失败写入不污染统计", "重复和越权请求失败后票数、分布与榜单保持一致", ids("T6",3,4), "M11"),
    ("B22", "评分新增修改删除全周期", "逐票重算人数、总分和分布，删除至零票", ids("T6",5,6,7,8), "M05 M06 M12"),
    ("B23", "同分排序与多表聚合", "同均分按人数排序，相同星级分别计票，短评不放大票数", ids("T6",9,10,11), "自动 SQL"),
    ("B24", "循环小数展示", "11 除以 3 保持计算精度并展示为 3.7", ids("T6",12), "自动统计"),
    ("B25", "片单创建与公开阅读", "他人可以查看作者新建的空片单", ids("T7a",1), "M09"),
    ("B26", "片单项唯一与权限", "重复添加不覆盖推荐语，非作者不能修改或删除", ids("T7a",2,3), "M09 M11"),
    ("B27", "移除与删除片单", "移除单项保留其余项，删单清项且不影响电影和其他片单", ids("T7a",4,5), "M09"),
    ("B28", "点赞与重复点赞", "公开赞数从零到一，重复请求不会增加", ids("T7b",1,2,3), "M08"),
    ("B29", "取消与多人点赞", "分别计数多个点赞者，重复取消保持结果", ids("T7b",4,5,6,7,8), "M08"),
    ("B30", "删评清除点赞关系", "短评删除后关联点赞清空，原入口返回不存在", ids("T7b",9), "M12"),
    ("B31", "关注关系与历史动态", "自关注和重复关注被拒绝，关注后可读历史内容", ids("T7c",1,2), "M10"),
    ("B32", "互关及动态编辑", "双方关系独立，内容编辑在原发布次序显示当前值", ids("T7c",3,4), "M10"),
    ("B33", "取消与重新关注", "取消隐藏该作者动态，重新关注显示当前值和空档发表内容", ids("T7c",5,6), "M10"),
    ("B34", "动态删除与重新发布", "删除移除旧动态，重新评分产生新的发布记录", ids("T7c",7), "M12"),
    ("B35", "同人同片并发提交", "两个独立事务竞争唯一键，只允许一票提交", ids("C",1), "自动并发"),
]
SCENARIOS = [(f"B{i:02}", *row[1:]) for i,row in enumerate(SCENARIOS,1)]


def validate(cases):
    mapped = [c for _,_,_,members,_ in SCENARIOS for c in members]
    actual = [c["case"] for c in cases]
    if len(mapped) != 96 or len(set(mapped)) != 96 or set(mapped) != set(actual) or len(actual) != 96:
        raise ValueError("Business catalog must cover all 96 unique assertions exactly once")


def named(case, v):
    """Decode expected and actual independently, using only the declared shape."""
    g, n = case.split("-")
    n = int(n.rstrip("M"))
    if g == "T1":
        if n == 1:
            return {"来源元数据匹配份数":v}
        if n == 2:
            return dict(zip(("建表前表数","建表后表数"),v))
        tables = ("电影","来源快照","上映记录","导演关系","标签","标签关系","来源短评")
        return {**{stage:dict(zip(tables,v[i])) for i,stage in enumerate(("导入前行数","提交后行数","独立连接行数"))},
                "本次导入审计匹配数":v[3],"逐片全部字段相等":v[4]}
    if g == "T2":
        if n in (1,3):
            return dict(zip(("用户编号","用户名","昵称","注册时间存在"),v))
        if n in (2,4):
            return dict(zip(("登录返回账号","当前会话账号"),v))
        if n == 5:
            return {"用户总数":v[0][0]}
        if n in (6,7):
            return dict(zip(("标记所属用户","评分所属用户","短评所属用户","片单所属用户"),(x for x in v)))
        return {"退出后新增的评分":v[0],"乙会话用户编号":v[1]}
    if g == "T3":
        if n in (1,11):
            return {f"标签 {r[0]}":r[1] for r in v}
        if n in (10,20):
            names=("片名","年份","简介","导演","标签","来源参考分","来源短评数","本站评分人数","本站均分")
            return {**dict(zip(names,v)),"本站短评":{f"短评 {r[0]}":{"作者编号":r[1],"正文":r[2]} for r in v[9]}}
        return {"匹配总数":v[0],"电影编号顺序":v[1]}
    if g == "T4":
        def content(rows):
            return {f"记录 {i}":dict(zip(("观影状态","星级","短评正文"),r)) for i,r in enumerate(rows,1)}
        if n == 4:
            return {"总星数":v[0][0],"甲短评正文":v[0][1]}
        if n == 10:
            return {"甲内容":content(v[0]),"保留的点赞数":v[1]}
        if n == 11:
            return {"重评编号已改变":v[0],"甲内容":content(v[1]),"全库剩余点赞数":v[2][0][0]}
        return content(v)
    if g == "T5":
        if n <= 8:
            return {"接口错误码":v[0],"已保存评分":v[1]}
        if n == 9:
            return dict(zip(("同人另一电影评分行数","同片另一用户评分行数","合法点赞行数","合法关注行数"),v))
        return {"SQLSTATE":v[0][0],"约束或列名":v[0][1],"失败前后原表完全相同":v[1]}
    if g == "T6":
        def stats(s):
            if s is None:
                return None
            return {"人数":s["n"],"总星数":s["sum"],"星级人数":{f"{i} 星":x for i,x in enumerate(s["bins"],1)},
                    "精确均分":s["avg"],"一位小数展示":s["display"]}
        works={}
        for wid,item in v[0].items():
            works["电影 "+wid]={"原始投票":{f"用户 {r[0]}":r[1] for r in item["rows"]},
                **{label:stats(item[key]) for key,label in (("calculated","独立计算"),("detail","详情接口"),("stats","统计视图"),("ranking","排行榜接口"))}}
        return {"逐电影对账":works,"榜单名次顺序":{f"第 {i} 项":{"电影编号":r[0],"名次":r[1]} for i,r in enumerate(v[1],1)},
                "榜单电影总数":v[2],"X 标签数":v[3][0],"X 本站短评数":v[3][1],"X 来源参考分":v[3][2],
                "两人个人评分":{f"用户 {i}":{f"电影 {r[0]} 的星级":r[1] for r in x} for i,x in enumerate(v[4],1)},"写接口返回统计":stats(v[5])}
    if g == "T7a":
        if n == 1:
            return dict(zip(("作者编号","名称","描述","创建时间存在","空单内容"),v))
        if n in (2,3):
            return {"甲的片单编号":v[0],"本片单推荐语":{f"电影 {r[0]}":r[1] for r in v[1]}}
        if n == 4:
            return {"片单剩余电影编号":v}
        return {f"保留项 {i}":dict(zip(("片单编号","电影编号","推荐语","全库电影数"),r)) for i,r in enumerate(v,1)}
    if g == "T7b":
        return {"全库剩余点赞关系":v} if n == 9 else {"目标短评公开赞数":v[0],"详情逐评赞数":{f"短评 {r[0]}":r[1] for r in v[1]}}
    if g == "T7c":
        if n in (2,3,5):
            relations = dict(zip(("甲关注的人","甲的粉丝","乙关注的人","乙的粉丝"),v[0]))
            feed = v[1]
        else:
            relations,feed={},v
        return {**relations,"动态顺序":{f"第 {i} 条":{"作者编号":r[0],"类型":{"rating":"评分","review":"短评"}[r[1]],"当前内容":r[2]} for i,r in enumerate(feed,1)}}
    if g == "C":
        return {"独立事务连接数":v[0],"成功提交次数":v[1],"失败事务":{f"事务 {i}":{"SQLSTATE":r[0],"约束":r[1]} for i,r in enumerate(v[2],1)},
                "第三连接查到评分行数":v[3],"存留星级匹配提交者":v[4]}
    raise ValueError(case)


TRANSLATE={"user_id":"用户编号","username":"用户名","nickname":"昵称","registered_at":"注册时间"}


def flatten(value, prefix=""):
    if isinstance(value,dict) and value:
        return {p:v for k,x in value.items() for p,v in flatten(x,prefix+(" / " if prefix else "")+TRANSLATE.get(k,k)).items()}
    if isinstance(value,list) and any(isinstance(x,(list,dict)) for x in value):
        return {p:v for i,x in enumerate(value,1) for p,v in flatten(x,prefix+f" / 第 {i} 项").items()}
    return {prefix:value}


def display(value):
    if value is None:
        return "空值"
    if value is True or value is False:
        return "是" if value else "否"
    if isinstance(value,(dict,list)):
        return "空集合" if not value else "、".join(map(str,value))
    return str(value)


def comparisons(row):
    exp=flatten(named(row["case"],row["expected"]))
    got=flatten(named(row["case"],row["actual"]))
    missing=object()
    return [(k,display(exp[k]) if k in exp else "缺失",display(got[k]) if k in got else "缺失",
             equivalent(exp.get(k,missing),got.get(k,missing),numeric=k.endswith("精确均分"))) for k in dict.fromkeys([*exp,*got])]


def equivalent(expected, actual, numeric=False):
    # JSONL uses default=str for PostgreSQL Decimal. Reproduce the original
    # numeric comparison without coercing usernames, bodies or booleans.
    if numeric and isinstance(expected,str) and isinstance(actual,str):
        try:
            return Decimal(expected)==Decimal(actual)
        except InvalidOperation:
            return False
    if isinstance(expected,(int,float)) and not isinstance(expected,bool) and isinstance(actual,str):
        try:
            return Decimal(str(expected))==Decimal(actual)
        except InvalidOperation:
            return False
    return expected==actual


def table(row, html_mode=False):
    rows=comparisons(row)
    if html_mode:
        return '<table><tr><th>核验字段</th><th>预期输出</th><th>实际结果</th><th>一致</th></tr>'+''.join(
            '<tr>'+''.join('<td>'+html.escape(str(x))+'</td>' for x in (k,e,a,"是" if ok else "否"))+'</tr>' for k,e,a,ok in rows)+'</table>'
    def safe(s):
        return html.escape(str(s)).replace("|","&#124;").replace("\n","<br>")
    return "|核验字段|预期输出|实际结果|一致|\n|---|---|---|---|\n"+"\n".join(
        "|"+"|".join(safe(x) for x in (k,e,a,"是" if ok else "否"))+"|" for k,e,a,ok in rows)


def explanation(row):
    g=row["case"].split("-")[0]
    if g=="T6":
        return "人数按有效评分行计数，总星数逐票相加，均分为总星数除以人数，零票为空。1 至 5 星人数分别累计，相同星级分别计票。榜单按精确均分降序、人数降序，同键并列，后续名次跳号。表中独立计算、详情接口、统计视图和排行榜接口均逐字段展示。"
    if g=="T5":
        return "接口拒绝同时核对未写入。直接 SQL 用例同时核对 SQLSTATE、约束或列名及失败前后数据。23505 表示唯一约束，23514 表示 CHECK，23502 表示非空，23503 表示外键。"
    if g=="T1":
        return "来源分与本站分开保存。七张来源表的首次行数预先固定为 40、40、75、50、18、104、200。重复导入保持相同行数，由另一个数据库连接验证已提交数据。T1-01M 只证明元数据匹配，未读取原始 HTML。"
    if g=="T7c":
        return "关注是单向关系。动态显示当前有效内容及原发布顺序，取消关注隐藏该作者内容，重新关注恢复可见的历史及空档内容。"
    return "按记录中的固定夹具及操作顺序比对。甲、乙、丙的编号为 1、2、3，电影 X、Y 的编号为 1、2。每个技术组重新初始化，组内步骤连续执行。"
