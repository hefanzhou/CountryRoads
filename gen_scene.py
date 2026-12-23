# -*- coding: utf-8 -*-
"""把细化稿转成语义化场景 JSON（编辑器默认场景）。坐标为画布像素。

与 gen_plan.py 的几何完全一致，区别是这里输出的是"图元"而不是 SVG：
田块/水面/山体是 poly，房屋是 house，道路是 road，老宅是一个 compound，图例是一个 legend。
"""
import json
import math
import random

random.seed(20261221)
DY = 54          # 原图标题栏高度，画布整体下移
els = []


def add(e):
    els.append(e)
    return e


def P(kind, pts, fill="", stroke="", sw=1, dash="", smooth=False, op=1, decor="", name="", **kw):
    e = dict(type="poly", kind=kind, pts=[[round(x, 1), round(y, 1)] for x, y in pts],
             fill=fill, stroke=stroke, sw=sw, dash=dash, smooth=smooth, op=op, decor=decor, name=name)
    e.update(kw)
    return add(e)


def L(kind, pts, stroke, sw=1, dash="", smooth=False, name="", arrow="", **kw):
    e = dict(type="line", kind=kind, pts=[[round(x, 1), round(y, 1)] for x, y in pts],
             stroke=stroke, sw=sw, dash=dash, smooth=smooth, arrow=arrow, name=name)
    e.update(kw)
    return add(e)


def R(pts, width, name=""):
    return add(dict(type="road", pts=[[round(x, 1), round(y, 1)] for x, y in pts], width=width,
                    fill="#ecdcb8", edge="#9c8456", mask="#efe9d8", maskOn=True, smooth=False, name=name))


def S(kind, x, y, r, name=""):
    return add(dict(type="symbol", kind=kind, x=round(x, 1), y=round(y, 1), r=round(r, 1), name=name))


def T(x, y, s, size=13, anchor="middle", weight="normal", fill="#2e2a24", rot=0, halo=True, name=""):
    return add(dict(type="text", x=round(x, 1), y=round(y, 1), text=s, size=size, anchor=anchor,
                    weight=weight, fill=fill, rot=rot, halo=halo, name=name))


def H(x, y, w, h, badge="", fill="#a58763", stroke="#4a3a2a", ridge="auto", name=""):
    return add(dict(type="house", x=x, y=y, w=w, h=h, badge=badge, fill=fill, stroke=stroke,
                    ridge=ridge, name=name))


def in_poly(x, y, pts):
    c = False
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def dist_seg(px, py, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0 if L2 == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


# ------------------------------------------------------------------ 田坝
P("ground", [(0, 0), (1000, 0), (1000, 1400), (0, 1400)], fill="#efe9d8", name="图面底色")
field_base = [(24, 40), (716, 40), (726, 700), (726, 1030), (660, 1030), (560, 1012),
              (470, 990), (400, 955), (350, 928), (300, 905), (250, 902), (24, 902)]
P("ground", field_base, fill="#e3eac9", name="田坝底色")

plots = []
for xs in [(24, 151), (151, 211), (237, 320), (320, 415)]:
    for ys in [(44, 168), (168, 292), (292, 418), (418, 545), (545, 672), (672, 800), (800, 890)]:
        plots.append((xs[0], xs[1], ys[0], ys[1]))
for xs in [(415, 512), (512, 605), (605, 716)]:
    for ys in [(44, 170), (170, 292), (705, 845), (845, 1010)]:
        plots.append((xs[0], xs[1], ys[0], ys[1]))

greens = ["#dfe7c4", "#d7e2ba", "#e5eacb", "#d3dfb4", "#e0e6bf", "#dbe5bd"]
winter = {(237, 320, 672, 800), (151, 211, 292, 418), (512, 605, 845, 1010)}
for p in plots:
    x0, x1, y0, y1 = p
    quad = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    if p in winter:
        P("field", quad, fill="#cfe1d8", stroke="#7f9f95", sw=1.1, decor="waves", name="冬水田")
    else:
        P("field", quad, fill=random.choice(greens), stroke="#8f8562", sw=1.1, name="田块")

L("ridge", [(30, 240), (179, 406)], "#8f8562", 1.5, name="斜田埂")
L("ridge", [(30, 590), (179, 689)], "#8f8562", 1.5, name="斜田埂")

# ------------------------------------------------------------------ 后山
foot = [(700, -10), (694, 90), (706, 190), (714, 300), (712, 410), (704, 520), (708, 630),
        (716, 740), (730, 840), (752, 905), (790, 945), (845, 958), (905, 948), (960, 932), (1010, 925)]
P("hill", foot + [(1010, -10)], fill="#cddbb8", stroke="#6f8f5c", sw=1.6, name="后山")


def foot_x(y):
    pts = foot[:11]
    for i in range(len(pts) - 1):
        if pts[i][1] <= y <= pts[i + 1][1]:
            t = (y - pts[i][1]) / (pts[i + 1][1] - pts[i][1])
            return pts[i][0] + t * (pts[i + 1][0] - pts[i][0])
    return 1010


for k, d in enumerate([40, 84, 134, 192, 258]):
    pts = []
    for x, y in foot:
        dd = d * (1 + 0.16 * math.sin(y / 85.0 + d * 0.7))
        pts.append((x + dd, y))
    L("contour", pts, "#6f8f5c", 1.6 if k % 2 == 0 else 1.0, smooth=True, name="等高线")

patches = [[(762, 58), (862, 38), (884, 112), (792, 142)],
           [(792, 556), (892, 536), (908, 622), (804, 646)]]
for pts in patches:
    P("plot", pts, fill="#e3dcae", stroke="#a39a63", sw=1.0, decor="hatch",
      hatchColor="#a39a63", hatchGap=16, hatchAngle=0, hatchDash="4 3", name="坡耕地")

mt_path = [(688, 330), (730, 318), (775, 285), (815, 240), (850, 180), (888, 118)]
L("path", mt_path, "#8a6f4a", 2.4, dash="5 4", smooth=True, name="上山路")

excl_boxes = [(912, 300, 958, 500), (810, 625, 930, 655), (770, 250, 845, 285), (775, 70, 870, 110), (800, 570, 900, 615)]
trees = []
tries = 0
while len(trees) < 165 and tries < 4000:
    tries += 1
    y = random.uniform(6, 915)
    x = random.uniform(foot_x(y) + 14, 996)
    if any(in_poly(x, y, p) for p in patches):
        continue
    if any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in excl_boxes):
        continue
    if min(dist_seg(x, y, mt_path[i], mt_path[i + 1]) for i in range(len(mt_path) - 1)) < 12:
        continue
    if any(math.hypot(x - tx, y - ty) < 13 for tx, ty in trees):
        continue
    trees.append((x, y))

for x, y in trees:
    r = random.uniform(3.8, 6.2)
    S("tree" if random.random() < 0.62 else "pine", x, y, r, name="树")

# ------------------------------------------------------------------ 道路
R([(224, 30), (224, 902)], 22, name="穿过田野的泥土路")
R([(-12, 902), (250, 902), (300, 905), (350, 928), (400, 955), (470, 990), (560, 1012),
   (660, 1028), (760, 1040), (880, 1045), (1012, 1040)], 32, name="从小山坡那边过来的泥土公路")
R([(503, 700), (503, 800), (505, 900), (505, 998)], 16, name="村道")
R([(424, 448), (320, 450), (226, 448)], 9, name="田间小路")

# ------------------------------------------------------------------ 水系
pond = [(378, 283), (398, 300), (403, 340), (400, 380), (396, 418), (382, 432), (366, 424),
        (356, 390), (353, 340), (358, 300)]
P("water", pond, fill="#b9d8e0", stroke="#4a8aa0", sw=1.6, smooth=True, decor="waves", name="池塘")
P("stone", [(400, 356), (408, 356), (408, 361), (400, 361)], fill="#d6cdb8", stroke="#6b6352", sw=0.8, name="洗衣石板")
P("stone", [(400, 364), (408, 364), (408, 369), (400, 369)], fill="#d6cdb8", stroke="#6b6352", sw=0.8, name="洗衣石板")

yt = [(66, 968), (140, 958), (240, 956), (330, 966), (392, 985), (420, 1040), (418, 1100), (400, 1170),
      (360, 1225), (306, 1262), (214, 1286), (120, 1284), (70, 1268), (56, 1200), (52, 1100), (56, 1020)]
P("water", yt, fill="#b9d8e0", stroke="#4a8aa0", sw=1.8, smooth=True, decor="waves", name="堰塘")
dam = [(420, 1040), (418, 1100), (400, 1170), (360, 1225), (306, 1262), (214, 1286)]
L("dam", dam, "#9a875f", 7, smooth=True, name="堰堤")
L("dam", dam, "#6b5a3a", 1.2, smooth=True, name="堰堤边线")
P("box", [(412, 1068), (428, 1068), (428, 1080), (412, 1080)], fill="#efe9d8", stroke="#6b5a3a", sw=1, name="溢洪口")
L("ditch", [(428, 1074), (452, 1086), (480, 1112), (500, 1152)], "#5b93a8", 2.6, smooth=True, name="溢洪沟")
P("box", [(244, 952), (256, 952), (256, 962), (244, 962)], fill="#5b93a8", stroke="#2f667a", sw=1, name="放水口")
L("ditch", [(250, 952), (250, 930), (246, 880), (246, 200)], "#5b93a8", 2.6, name="灌溉水沟")
P("box", [(242, 894), (252, 894), (252, 910), (242, 910)], fill="#8a7650", stroke="#5a4a30", sw=0.8, name="涵管")
for yy in (168, 292, 418, 545, 672):
    L("ditch", [(246, yy), (262, yy)], "#5b93a8", 1.6, arrow="end", name="进水口")

# ------------------------------------------------------------------ 小村
vg = [(415, 300), (680, 296), (690, 330), (688, 690), (660, 706), (430, 706), (414, 690)]
P("ground", vg, fill="#f2e8d1", stroke="#a8956f", sw=1.5, dash="7 5", name="村界")

LANE = "#dccba8"
for (x, y, w, h, nm) in [(420, 336, 266, 14, "北巷"), (418, 486, 268, 14, "主巷"),
                         (616, 350, 10, 136, "东侧巷"), (495, 500, 12, 152, "通南口巷"), (500, 652, 14, 54, "南口巷")]:
    P("lane", [(x, y), (x + w, y), (x + w, y + h), (x, y + h)], fill=LANE, name=nm)

P("yard", [(422, 380), (466, 380), (466, 455), (422, 455)], fill="#ead9b4", stroke="#a8956f", sw=1.0, dash="4 3", name="晒坝")

houses = [(452, 300, 56, 34), (516, 298, 56, 36), (580, 300, 56, 34),
          (426, 502, 54, 34), (490, 500, 56, 36), (556, 502, 56, 34), (622, 500, 56, 36),
          (430, 554, 58, 34), (498, 552, 58, 36), (566, 554, 58, 34),
          (446, 606, 60, 34), (516, 604, 60, 36)]
for i, (x, y, w, h) in enumerate(houses):
    H(x, y, w, h, badge=str(i + 1), name="%d 号民居" % (i + 1))

add(dict(type="compound", x=466, y=350, w=156, h=135, gate="W",
         wallFill="#efe2c6", wallStroke="#3b2c1f", roof="#7f6247", roofStroke="#3b2c1f",
         labels=True, name="老宅·三进四合院"))

H(632, 442, 24, 14, fill="#b79c79", ridge="none", name="猪圈")
H(660, 442, 22, 14, fill="#b79c79", ridge="none", name="柴房")

S("well", 447, 472, 6, name="水井")

for (x, w, nm) in [(425, 70, "菜地"), (514, 70, "菜地"), (590, 70, "菜地")]:
    P("plot", [(x, 652), (x + w, 652), (x + w, 696), (x, 696)], fill="#d9e6b8", stroke="#7f9a55", sw=1.0,
      decor="hatch", hatchColor="#7f9a55", hatchGap=9, hatchAngle=0, hatchDash="", name=nm)
P("plot", [(632, 552), (684, 552), (684, 590), (632, 590)], fill="#d9e6b8", stroke="#7f9a55", sw=1.0,
  decor="hatch", hatchColor="#7f9a55", hatchGap=9.5, hatchAngle=0, hatchDash="", name="菜地")

bamboo_spots = [(644, 306), (656, 316), (668, 304), (676, 318), (648, 326), (664, 330),
                (640, 360), (654, 370), (670, 358), (680, 374), (642, 386), (660, 392), (676, 390),
                (600, 616), (614, 626), (630, 614), (646, 624), (658, 612), (604, 634), (624, 636), (644, 634)]
for bx, by in bamboo_spots:
    S("bamboo", bx, by, 4.2, name="竹丛")
S("banyan", 428, 318, 14, name="黄葛树")

# ------------------------------------------------------------------ 标注
T(90, 610, "稻田", 15, weight="bold", fill="#4d5c2e", name="稻田")
T(280, 612, "稻田", 15, weight="bold", fill="#4d5c2e", name="稻田")
T(278, 742, "冬水田", 12, fill="#3f6b78", name="冬水田")
T(366, 486, "秧田", 12, fill="#4d5c2e", name="秧田")
T(204, 300, "穿过田野的泥土路", 12.5, fill="#6b5a3a", rot=-90, name="路名")
T(256, 560, "灌溉水沟", 11.5, fill="#2f667a", rot=-90, name="水沟")
T(270, 882, "涵管", 10.5, fill="#5a4a30", name="涵管")
T(322, 442, "田间小路", 11, fill="#6b5a3a", name="路名")
T(492, 850, "村道", 11.5, fill="#6b5a3a", rot=-90, name="路名")
T(618, 1024, "从小山坡那边过来的泥土公路", 13, weight="bold", fill="#5a4a30", rot=7, name="路名")

T(378, 356, "池塘", 13, weight="bold", fill="#1f4e5f", name="池塘")
T(228, 1128, "堰塘", 23, weight="bold", fill="#1f4e5f", name="堰塘")
T(228, 1152, "蓄水灌溉 · 养鱼", 11.5, fill="#2f667a", name="堰塘注")
T(432, 1220, "堰堤", 12, fill="#5a4a30", name="堰堤")
T(436, 1066, "溢洪口", 11, anchor="start", fill="#2f667a", name="溢洪口")
T(268, 948, "放水口", 10.5, fill="#2f667a", name="放水口")

for i, ch in enumerate("村子后的小山"):
    T(936, 338 + i * 27, ch, 21, weight="bold", fill="#3f5b36", name="后山")
T(862, 646, "等高线（示意）", 11.5, fill="#3f5b36", name="等高线")
T(824, 96, "坡耕地", 11.5, fill="#6b6233", name="坡耕地")
T(850, 596, "坡耕地", 11.5, fill="#6b6233", name="坡耕地")
T(806, 270, "上山路", 10.5, fill="#6b5a3a", name="上山路")

T(544, 341, "北巷", 10.5, fill="#6b6152", name="北巷")
T(556, 497, "主巷", 10.5, fill="#6b6152", name="主巷")
T(444, 424, "晒坝", 12.5, weight="bold", fill="#6b5a3a", name="晒坝")
T(444, 440, "（晒谷）", 10, fill="#6b5a3a", name="晒坝注")
T(438, 469, "水井", 11, anchor="end", fill="#2f667a", name="水井")
T(428, 294, "黄葛树", 11, fill="#3a5f34", name="黄葛树")
T(655, 412, "三进四合院", 12.5, weight="bold", fill="#3b2c1f", name="老宅")
T(655, 428, "（老宅）", 11, fill="#3b2c1f", name="老宅注")
T(456, 398, "大门", 10.5, fill="#3b2c1f", name="大门")
T(644, 468, "猪圈", 9.5, fill="#6b5a3a", name="猪圈")
T(671, 468, "柴房", 9.5, fill="#6b5a3a", name="柴房")
T(660, 344, "竹林", 11, fill="#3f6b38", name="竹林")
T(628, 656, "竹林", 11, fill="#3f6b38", name="竹林")
T(460, 700, "菜地", 11, fill="#4d6a2e", name="菜地")
T(658, 598, "菜地", 10.5, fill="#4d6a2e", name="菜地")
T(503, 718, "南口", 10.5, fill="#6b5a3a", name="南口")
T(404, 440, "村口", 10.5, anchor="end", fill="#6b5a3a", name="村口")

# ------------------------------------------------------------------ 图例
legend_items = [
    ["field", "稻田 / 田块"], ["ridge", "田埂"], ["road", "泥土路 / 泥土公路"],
    ["lane", "村道 / 田埂路"], ["water", "池塘 / 堰塘"], ["ditch", "灌溉水沟 / 溢洪沟"],
    ["old", "老宅（三进四合院）"], ["house", "民居（编号 1–12）"], ["yard", "院墙 / 天井 / 晒坝"],
    ["veg", "菜地 / 坡耕地"], ["tree", "树木 / 竹林"], ["cont", "山体等高线（示意）"],
]
legend_notes = [
    "① 图面未标方向、未按比例，细化稿只沿用草图的空间关系。",
    "② 老宅按“背山面田”推定为坐东朝西，门厅→天井→堂屋→",
    "    天井→后堂；院墙、厢房、天井为示意。",
    "③ 12 户民居的排布、晒坝、水井、竹林、菜地为示意。",
    "④ 田块划分、灌溉水沟、堰堤与溢洪口位置为示意。",
    "⑤ 山体等高线、坡耕地为示意，未含实测高程。",
]
add(dict(type="legend", x=598, y=1076, scale=1.0, title="图例",
         items=legend_items, notes=legend_notes, name="图例与说明"))

# ------------------------------------------------------------------ 整体下移 + 标题
def shift(e, dx, dy):
    t = e["type"]
    if t in ("poly", "line", "road"):
        for p in e["pts"]:
            p[0] = round(p[0] + dx, 1)
            p[1] = round(p[1] + dy, 1)
    elif t in ("house", "compound", "legend", "symbol", "text"):
        e["x"] = round(e["x"] + dx, 1)
        e["y"] = round(e["y"] + dy, 1)


for e in els:
    shift(e, 0, DY)

T(22, 37, "故乡小村平面图（细化稿）", 23, anchor="start", weight="bold", halo=False, name="标题")
T(980, 36, "丘陵 · 由三进四合院扩建 · 十余户 · 示意，未按比例", 12.5, anchor="end",
  fill="#6b6152", halo=False, name="副标题")

for i, e in enumerate(els):
    e["id"] = "e%d" % (i + 1)
    e.setdefault("visible", True)
    e.setdefault("locked", False)

scene = dict(version=1, w=1000, h=1400 + DY + 20, bg="#f6f1e4", image=None, elements=els)
with open("scene.json", "w", encoding="utf-8") as f:
    json.dump(scene, f, ensure_ascii=False, separators=(",", ":"))

from collections import Counter
print("elements:", len(els), dict(Counter(e["type"] for e in els)))
