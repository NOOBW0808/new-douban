"""Explicitly seed two marked, non-login users for the frozen 40 movies."""
import argparse

from app.settings import connect
from scripts.import_data import ImportMismatch, frozen_movies

ACCOUNTS = (("demo_reel", "放映员（演示）"), ("demo_frame", "逐帧看（演示）"))
DISABLED = "!newdouban-demo-v1"

# Synthetic opinions keyed by Douban subject, independent of source scores and comments.
SAMPLES = {
    "1291546": ((5, "戏台上几次回眸，比台词更让人难忘。"), (5, "同一出戏隔了许多年再看，滋味全变了。")),
    "1291552": ((5, "烽火一座座亮起来时最激动。"), (4, "舍不得告别夏尔，几个结尾我都愿意等。")),
    "1291557": ((4, "狭长的楼梯把两个人的距离拍得很近。"), (5, "每次音乐响起，都像又错过了一次开口的机会。")),
    "1291561": ((5, "海上列车那一段安静得刚刚好。"), (5, "千寻从不敢迈步到独自上车，变化很自然。")),
    "1291573": ((3, "小草在蚂蚁眼里成了森林，很有趣。"), (4, "马戏团误打误撞的桥段最逗。")),
    "1291580": ((4, "几场打戏各有自己的颜色。"), (3, "雪地那场决斗很美，前面的打斗稍长。")),
    "1291818": ((5, "开场那桌菜，让我隔着屏幕都饿了。"), (4, "家里的大消息总要等到饭桌上才说。")),
    "1291828": ((4, "电影院里观众的反应也成了一部电影。"), (5, "最后那卷胶片把童年的遗憾补上了。")),
    "1291832": ((4, "故事绕了一圈回到餐馆，很痛快。"), (3, "闲聊很有意思，有几段我得回头理清时间。")),
    "1291839": ((5, "雨夜里的霓虹让这座城市有了温度。"), (4, "最想多看几眼那些旧照片。")),
    "1291841": ((5, "婚礼的热闹衬得书房格外安静。"), (4, "最后那扇门合上时，人物关系已经变了。")),
    "1291879": ((4, "树林里的光影让每段叙述都显得可疑。"), (5, "同一件事听了几遍，反而越来越难判断。")),
    "1291999": ((4, "快餐店外匆匆的人群很有香港的味道。"), (4, "从没想过一罐菠萝也能讲失恋。")),
    "1292052": ((5, "广播里传出歌声的瞬间很动人。"), (4, "最喜欢两位朋友在院子里慢慢聊天。")),
    "1292224": ((4, "病房里的几场集体讨论看得人紧张。"), (5, "那场看不见的球赛让我记了很久。")),
    "1292226": ((5, "飞船和音乐一起旋转的画面太迷人了。"), (3, "太空的寂静很震撼，后半段需要再看一遍。")),
    "1292260": ((4, "河流越往深处走，画面越像梦。"), (3, "直升机的声音在片头就让人不安。")),
    "1292288": ((5, "同一个画面里远近人物的动作都值得看。"), (4, "从几位旧识口中拼出的一生仍留下很多空白。")),
    "1293182": ((5, "一张桌子周围的站位变化也能带动情绪。"), (5, "有人肯花时间重新想一遍证词，真好。")),
    "1293460": ((4, "路灯下的那段舞让我也想踩水。"), (5, "录音棚里的意外比正式演出还好笑。")),
    "1293838": ((4, "双日落把少年想远行的心情拍出来了。"), (4, "两个机器人拌嘴的段落很可爱。")),
    "1293847": ((5, "雪里荡秋千的画面一直留在脑海里。"), (4, "一座小公园让漫长的公文流程有了意义。")),
    "1294194": ((4, "固定机位里一家人的进出很有分量。"), (5, "许多大事都从饭桌旁的只言片语传来。")),
    "1294638": ((4, "自行车飞起来时，童年的想象有了形状。"), (4, "孩子们想办法帮朋友回家的过程最暖。")),
    "1295399": ((5, "最后的泥地战场依旧看得清每个人的位置。"), (5, "守村之前的准备让每个角色都活了起来。")),
    "1297294": ((4, "楼梯间的镜头让我跟着眩晕。"), (3, "绿色灯光下的重逢看得人发冷。")),
    "1299131": ((5, "两代人的故事交替出现，越看越唏嘘。"), (4, "年轻时的街区生活拍得尤其细致。")),
    "1401118": ((5, "决斗前的眼神和配乐把等待拉得很长。"), (4, "三个人一路拆台，寻宝戏也有了喜感。")),
    "1438652": ((4, "开场的对话让我一直屏住呼吸。"), (3, "酒馆那场戏的紧张感来得很慢。")),
    "1907966": ((3, "走出山洞后的颜色一下子亮了。"), (4, "爸爸努力跟上家人的样子很可爱。")),
    "2131459": ((5, "开头几乎没有对白，孤独感却很清楚。"), (5, "两个机器人在太空里跳舞的段落太浪漫了。")),
    "3592854": ((5, "高速追逐里每辆车的方向都很清楚。"), (4, "沙暴之后突然安静下来的一刻很有力量。")),
    "3927734": ((4, "连水花都由积木拼出来，细节很有趣。"), (3, "笑点太密了，想暂停看看背景里的小设计。")),
    "6307447": ((4, "雪地和南方庄园的色调反差很大。"), (3, "两个人一路同行的对白最吸引我。")),
    "25793398": ((4, "海洋像有自己的小脾气。"), (4, "航海的歌一响，就想跟着出发。")),
    "25887288": ((3, "秋天的森林和冰雪放在一起很好看。"), (4, "姐妹分头面对困难的段落让我很投入。")),
    "26374197": ((5, "漫画网点和分格在大银幕上动了起来。"), (5, "纵身一跃时倒过来的城市太漂亮了。")),
    "27010768": ((5, "光看上下楼梯的方向就能读懂两家人的处境。"), (4, "同一场雨落在两个家里，后果截然不同。")),
    "27622447": ((4, "挤在小屋里吃饭的声音很有生活气。"), (5, "海边那一天越是轻松，后来越让人惦记。")),
    "37154591": ((3, "这个题材让我期待角色造型的变化。"), (2, "比起怪物外形，我更想看到人物的内心变化。")),
}


def _account(db, username, nickname):
    row = db.execute(
        """SELECT user_id, username, nickname, is_demo, password_hash FROM users
           WHERE lower(username COLLATE "und-x-icu") = lower(%s::text COLLATE "und-x-icu")
           FOR UPDATE""",
        (username,),
    ).fetchone()
    if row:
        if row[1:] != (username, nickname, True, DISABLED):
            raise ImportMismatch(f"演示用户名冲突 {username}，原账号保持不变")
        return row[0], 0
    uid, = db.execute(
        """INSERT INTO users(username,nickname,password_hash,is_demo)
           VALUES (%s,%s,%s,true) RETURNING user_id""", (username, nickname, DISABLED),
    ).fetchone()
    return uid, 1


def seed_demo(db):
    movies = frozen_movies()
    if set(SAMPLES) != {m["source"]["subject_id"] for m in movies}:
        raise ImportMismatch("演示清单与电影清单不一致")
    added = {"users": 0, "ratings": 0, "reviews": 0}
    with db.transaction():
        db.execute("SELECT pg_advisory_xact_lock(60406)")
        works = {}
        for movie in movies:
            source = movie["source"]
            subject = source["subject_id"]
            row = db.execute(
                """SELECT work_id FROM works JOIN source_snapshots USING(work_id)
                   WHERE site=%s AND subject_id=%s AND sha256=%s AND title=%s""",
                (source["site"], subject, source["sha256"], movie["title"]),
            ).fetchone()
            if not row:
                raise ImportMismatch(f"缺少匹配的影片快照 {subject}，请先完成来源导入")
            works[subject] = row[0]

        for index, (username, nickname) in enumerate(ACCOUNTS):
            uid, new = _account(db, username, nickname)
            added["users"] += new
            for subject, wid in works.items():
                stars, comment = SAMPLES[subject][index]
                body = "【演示短评】" + comment
                key = (uid, wid)
                rating = db.execute(
                    "SELECT stars FROM ratings WHERE user_id=%s AND work_id=%s FOR UPDATE", key,
                ).fetchone()
                reviews = db.execute(
                    "SELECT body FROM reviews WHERE user_id=%s AND work_id=%s FOR UPDATE", key,
                ).fetchall()
                if (rating and rating != (stars,)) or (reviews and reviews != [(body,)]):
                    raise ImportMismatch(f"演示内容冲突 {username} / {subject}，原记录保持不变")
                if not rating:
                    db.execute("INSERT INTO ratings(user_id,work_id,stars) VALUES (%s,%s,%s)", key + (stars,))
                    added["ratings"] += 1
                if not reviews:
                    db.execute("INSERT INTO reviews(user_id,work_id,body) VALUES (%s,%s,%s)", key + (body,))
                    added["reviews"] += 1
    return added


def main():
    argparse.ArgumentParser(description="向 douban_real 导入计入站内榜单的合成演示评分和短评").parse_args()
    try:
        with connect("real", "owner") as db:
            added = seed_demo(db)
    except ImportMismatch as exc:
        raise SystemExit(str(exc)) from exc
    print("COMMIT douban_real 演示数据（合成，参与站内统计）新增", added)


if __name__ == "__main__":
    main()
