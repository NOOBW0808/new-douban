"""Render the P17 key diagram from the model, checking all FK endpoints."""
from pathlib import Path
import re
from xml.etree import ElementTree as ET

import pymupdf

HERE = Path(__file__).resolve().parent
model = (HERE.parent / "database-design.md").read_text(encoding="utf-8")
tables, refs = {}, {}
for chunk in re.split(r"^### \d+\. ", model.split("## 五、")[0], flags=re.M)[1:]:
    name = chunk.split("`")[1]
    pk = re.search(r"主键 `\(([^)]+)\)", chunk)[1]
    fks = re.findall(r"^\| `(\w+)` .*?\| `(\w+)\.(\w+)` (级联|限制)", chunk, re.M)
    tables[name] = (pk, [col for col, *_ in fks])
    for col, parent, target, policy in fks:
        refs[parent, name, col] = target, policy

# Centres in pixels. Each table is a 280 x 112 rectangle.
coords = {
    "tags": (550, 145), "source_snapshots": (940, 145),
    "work_directors": (185, 390),
    "work_tags": (550, 390), "work_releases": (1320, 390),
    "source_comments": (1680, 390), "works": (940, 488),
    "list_items": (185, 785), "work_statuses": (550, 785),
    "ratings": (940, 785), "reviews": (1310, 785),
    "playlists": (185, 1025),
    "review_likes": (1680, 1025), "users": (940, 1330),
    "auth_sessions": (350, 1330), "follows": (1530, 1330),
}
assert set(coords) == set(tables) and len(tables) == 16 and len(refs) == 20
svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", width="1880",
                 height="1430", viewBox="0 0 1880 1430")


def rect(x, y, w, h, fill, border="none"):
    ET.SubElement(svg, "rect", x=str(x), y=str(y), width=str(w), height=str(h),
                  fill=fill, stroke=border, **{"stroke-width": "1.6"})


def label(x, y, value, size=16, color="#23354b", bold=False):
    ET.SubElement(svg, "text", x=str(x), y=str(y), fill=color,
                  **{"font-size": str(size), "font-family": "Helvetica, Arial, sans-serif",
                     "font-weight": "bold" if bold else "normal"}).text = value


rect(0, 0, 1880, 1430, "#f6f9fc")
label(44, 47, "NEW DOUBAN    /    P17", 23, bold=True)
label(800, 46, "16 TABLES     20 FOREIGN KEYS", 18, bold=True)
label(1180, 46, "1   required parent", 17)
label(1380, 46, "0..*   optional children", 17)
for table, (x, y) in coords.items():
    pk, fk = tables[table]
    ink = "#175f62" if y < 500 else "#264970"
    if table == "follows":
        ink = "#6b4879"
    rect(x-140, y-56, 280, 112, "white", ink)
    rect(x-140, y-56, 280, 36, ink)
    label(x-128, y-31, table, 20, "white", True)
    label(x-128, y+8, "PK   " + pk.replace(",", ", "), 13 if table == "follows" else 15)
    if table == "playlists":
        label(x-128, y+28, "FK   owner_id", 15)
        label(x-128, y+47, "UK   owner_id, playlist_key(name)", 14)
    elif fk:
        label(x-128, y+35, "FK   " + ", ".join(fk), 15)
    else:
        uk = {"tags": "name", "works": "site, subject_id", "users": "lower(username) [ICU]"}
        label(x-128, y+35, "UK   " + uk[table] if table in uk else "name may repeat", 15)


def edge(a, b, k, start, end, bend=None):
    target, policy = refs.pop((a, b, k))
    color = "#8d4376" if policy == "级联" else "#446680"
    x, y = start
    u, v = end
    pts = [start, end] if bend is None else [start, (x, bend), (u, bend), end]
    if isinstance(bend, list):
        pts = [start, *bend, end]
    # Validate the route touches its nodes and never crosses any other card.
    for node, (px, py) in [(a, start), (b, end)]:
        cx, cy = coords[node]
        assert max(abs(px-cx)/140, abs(py-cy)/56) == 1, (node, start, end)
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        assert x1 == x2 or y1 == y2
        for cx, cy in coords.values():
            assert (max(x1, x2) <= cx-140 or min(x1, x2) >= cx+140 or
                    max(y1, y2) <= cy-56 or min(y1, y2) >= cy+56), (a, b, k)
    line = ET.SubElement(svg, "polyline", points=" ".join(f"{p},{q}" for p, q in pts),
                         stroke=color, fill="none", **{"stroke-width": "2.5",
                         "data-fk": f"{b}.{k}", "data-target": f"{a}.{target}"})
    ET.SubElement(line, "title").text = f"{b}.{k} -> {a}.{target}"
    many = "0..*"
    if y == v:
        label(x+9 if u>x else x-17, y-7, "1", color=color, bold=True)
        label(u-35 if u>x else u+7, v-7, many, color=color, bold=True)
    else:
        label(x+7, y+20 if v>y else y-8, "1", color=color, bold=True)
        label(u+7, v-8 if v>y else v+20, many, color=color, bold=True)


s = "source_snapshots"
edge("tags", "work_tags", "tag_id", (520,201), (520,334))
edge(s, "work_directors", "snapshot_id", (830,201), (245,334), 246)
edge(s, "work_tags", "snapshot_id", (890,201), (605,334), 290)
edge(s, "work_releases", "snapshot_id", (990,201), (1320,334), 290)
edge(s, "source_comments", "snapshot_id", (1050,201), (1680,334), 246)
edge("works", s, "work_id", (940,432), (940,201))
edge("works", "list_items", "work_id", (830,544), (185,729), 590)
edge("works", "work_statuses", "work_id", (885,544), (550,729), 638)
edge("works", "ratings", "work_id", (940,544), (940,729))
edge("works", "reviews", "work_id", (1040,544), (1310,729), 590)
edge("playlists", "list_items", "playlist_id", (185,969), (185,841))
edge("reviews", "review_likes", "review_id", (1380,841), (1680,969), 901)
edge("users", "playlists", "owner_id", (825,1274), (185,1081), 1210)
edge("users", "work_statuses", "user_id", (880,1274), (550,841), 1170)
edge("users", "ratings", "user_id", (925,1274), (845,841),
     [(925,1120), (740,1120), (740,896), (845,896)])
edge("users", "reviews", "user_id", (990,1274), (1250,841), 1130)
edge("users", "review_likes", "user_id", (1050,1274), (1680,1081), 1180)
edge("users", "auth_sessions", "user_id", (800,1330), (490,1330))
edge("users", "follows", "follower_id", (1080,1310), (1390,1310))
edge("users", "follows", "followed_id", (1080,1365), (1390,1365))
label(1195, 1300, "follower_id")
label(1195, 1355, "followed_id")
assert not refs
label(1240, 496, "ON DELETE", 17, bold=True)
label(1380, 496, "RESTRICT", 17, "#446680", True)
label(1508, 496, "CASCADE", 17, "#8d4376", True)
ET.indent(svg)
diagram = HERE / "er.svg"
ET.ElementTree(svg).write(diagram, encoding="utf-8", xml_declaration=True)
with pymupdf.open(diagram) as doc:
    page = doc[0]
    assert all(t in page.get_text() for t in tables)
    picture = page.get_pixmap(matrix=pymupdf.Matrix(1.5,1.5))
    picture.save(HERE / "er.png")
    print("OK", len(tables), "tables", len(svg.findall("polyline")), "references",
          picture.width, picture.height)
