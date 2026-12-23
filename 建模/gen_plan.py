# -*- coding: utf-8 -*-
"""根据手绘草图生成细化的村庄平面图 SVG。坐标单位为画布像素（1000x1400）。"""
import math, random

random.seed(20261221)
W, H = 1000, 1400
TOP = 54
EXTRA = 20
PAPER = "#f6f1e4"
INK = "#2e2a24"

o = []
def add(s): o.append(s)

def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def poly(pts, fill="none", stroke="none", sw=1, dash=None, op=1):
    d = " ".join("%.1f,%.1f" % p for p in pts)
    ds = ' stroke-dasharray="%s"' % dash if dash else ""
    op_ = ' opacity="%s"' % op if op < 1 else ""
    return '<polygon points="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round"%s%s/>' % (d, fill, stroke, sw, ds, op_)

def pline(pts, stroke, sw=1, dash=None, fill="none", op=1):
    d = "M " + " L ".join("%.1f,%.1f" % p for p in pts)
    ds = ' stroke-dasharray="%s"' % dash if dash else ""
    op_ = ' opacity="%s"' % op if op < 1 else ""
    return '<path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round"%s%s/>' % (d, fill, stroke, sw, ds, op_)

def smooth(pts, stroke, sw=1, dash=None, fill="none", op=1, close=False):
    n = len(pts)
    if close:
        sx, sy = (pts[-1][0] + pts[0][0]) / 2, (pts[-1][1] + pts[0][1]) / 2
        d = "M %.1f,%.1f" % (sx, sy)
        for i in range(n):
            p, q = pts[i], pts[(i + 1) % n]
            d += " Q %.1f,%.1f %.1f,%.1f" % (p[0], p[1], (p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        d += " Z"
    else:
        d = "M %.1f,%.1f" % pts[0]
        for i in range(1, n - 1):
            p, q = pts[i], pts[i + 1]
            d += " Q %.1f,%.1f %.1f,%.1f" % (p[0], p[1], (p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        d += " L %.1f,%.1f" % pts[-1]
    ds = ' stroke-dasharray="%s"' % dash if dash else ""
    op_ = ' opacity="%s"' % op if op < 1 else ""
    return '<path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round"%s%s/>' % (d, fill, stroke, sw, ds, op_)

def text(x, y, s, size=13, anchor="middle", weight="normal", fill=INK, rot=None, halo=True):
    tf = ' transform="rotate(%s %s %s)"' % (rot, x, y) if rot is not None else ""
    st = ' paint-order="stroke" stroke="#ffffff" stroke-opacity="0.82" stroke-width="3" stroke-linejoin="round"' if halo else ""
    return '<text x="%s" y="%s" font-size="%s" text-anchor="%s" font-weight="%s" fill="%s"%s%s>%s</text>' % (
        x, y, size, anchor, weight, fill, st, tf, esc(s))

def vtext(x, y0, s, size=20, step=26, fill=INK, weight="bold"):
    out = []
    for i, ch in enumerate(s):
        out.append(text(x, y0 + i * step, ch, size, "middle", weight, fill))
    return "".join(out)

def wave(x, y, n=2, w=6):
    d = "M %.1f,%.1f" % (x, y)
    for _ in range(n):
        d += " q %.1f,-3 %.1f,0 t %.1f,0" % (w / 2, w, w)
    return '<path d="%s" fill="none" stroke="#5b93a8" stroke-width="1" stroke-linecap="round"/>' % d

def rect(x, y, w, h, fill, stroke="none", sw=1, dash=None, op=1):
    ds = ' stroke-dasharray="%s"' % dash if dash else ""
    op_ = ' opacity="%s"' % op if op < 1 else ""
    return '<rect x="%s" y="%s" width="%s" height="%s" fill="%s" stroke="%s" stroke-width="%s"%s%s/>' % (x, y, w, h, fill, stroke, sw, ds, op_)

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
    ax, ay = a; bx, by = b
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))

# ---------------------------------------------------------------- 画布
add('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" font-family="\'Microsoft YaHei\',\'PingFang SC\',\'Hiragino Sans GB\',\'Noto Sans CJK SC\',sans-serif">' % (W, H + TOP + EXTRA, W, H + TOP + EXTRA))
add('<rect width="%d" height="%d" fill="%s"/>' % (W, H + TOP + EXTRA, PAPER))
add(text(22, 37, "故乡小村平面图（细化稿）", 23, "start", "bold", halo=False))
add(text(980, 36, "丘陵 · 由三进四合院扩建 · 十余户 · 示意，未按比例", 12.5, "end", "normal", "#6b6152", halo=False))
add('<g transform="translate(0,%d)">' % TOP)

# ---------------------------------------------------------------- 田坝底色 + 田块
add(rect(0, 0, W, H, "#efe9d8"))
field_base = [(24, 40), (716, 40), (726, 700), (726, 1030), (660, 1030), (560, 1012),
              (470, 990), (400, 955), (350, 928), (300, 905), (250, 902), (24, 902)]
add(poly(field_base, "#e3eac9"))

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
    if p in winter:
        add(rect(x0, y0, x1 - x0, y1 - y0, "#cfe1d8", "#7f9f95", 1.1))
        for k in range(3):
            add(wave(x0 + 12 + k * 22, y0 + 26 + (k % 2) * 34, 2, 6))
    else:
        add(rect(x0, y0, x1 - x0, y1 - y0, random.choice(greens), "#8f8562", 1.1))

# 草图里左侧的两条斜向田埂
add(pline([(30, 240), (179, 406)], "#8f8562", 1.5))
add(pline([(30, 590), (179, 689)], "#8f8562", 1.5))

# ---------------------------------------------------------------- 后山
foot = [(700, -10), (694, 90), (706, 190), (714, 300), (712, 410), (704, 520), (708, 630),
        (716, 740), (730, 840), (752, 905), (790, 945), (845, 958), (905, 948), (960, 932), (1010, 925)]
hill = foot + [(1010, -10)]
add(poly(hill, "#cddbb8", "#6f8f5c", 1.6))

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
    add(smooth(pts, "#6f8f5c", 1.6 if k % 2 == 0 else 1.0))

# 坡耕地
patches = [[(762, 58), (862, 38), (884, 112), (792, 142)],
           [(792, 556), (892, 536), (908, 622), (804, 646)]]
for pts in patches:
    add(poly(pts, "#e3dcae", "#a39a63", 1.0))
    for t in [0.2, 0.4, 0.6, 0.8]:
        a = (pts[0][0] + t * (pts[3][0] - pts[0][0]), pts[0][1] + t * (pts[3][1] - pts[0][1]))
        b = (pts[1][0] + t * (pts[2][0] - pts[1][0]), pts[1][1] + t * (pts[2][1] - pts[1][1]))
        add(pline([a, b], "#a39a63", 0.8, "4 3"))

# 山路
mt_path = [(688, 330), (730, 318), (775, 285), (815, 240), (850, 180), (888, 118)]
add(smooth(mt_path, "#8a6f4a", 2.4, "5 4"))

# 山上的树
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
    kind = random.random()
    if kind < 0.62:
        add('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#7fa56a" stroke="#466d3f" stroke-width="0.8"/>' % (x, y, r))
    else:
        add('<path d="M %.1f,%.1f L %.1f,%.1f L %.1f,%.1f Z" fill="#5d8759" stroke="#33553a" stroke-width="0.8" stroke-linejoin="round"/>' % (
            x, y - r, x + r * 0.8, y + r * 0.7, x - r * 0.8, y + r * 0.7))

# ---------------------------------------------------------------- 道路
field_road = [(224, 30), (224, 902)]
highway = [(-12, 902), (250, 902), (300, 905), (350, 928), (400, 955), (470, 990), (560, 1012),
           (660, 1028), (760, 1040), (880, 1045), (1012, 1040)]
village_road = [(503, 700), (503, 800), (505, 900), (505, 998)]
ridge_path = [(424, 448), (320, 450), (226, 448)]

for pts, w in [(field_road, 22), (highway, 32), (village_road, 16), (ridge_path, 9)]:
    add(pline(pts, "#efe9d8", w + 16))
for pts, w in [(field_road, 22), (highway, 32), (village_road, 16), (ridge_path, 9)]:
    add(pline(pts, "#9c8456", w + 5))
for pts, w in [(field_road, 22), (highway, 32), (village_road, 16), (ridge_path, 9)]:
    add(pline(pts, "#ecdcb8", w))

# ---------------------------------------------------------------- 水系
# 池塘（村左上）
pond = [(378, 283), (398, 300), (403, 340), (400, 380), (396, 418), (382, 432), (366, 424),
        (356, 390), (353, 340), (358, 300)]
add(smooth(pond, "#4a8aa0", 1.6, fill="#b9d8e0", close=True))
for yy in (318, 352, 388):
    add(wave(366, yy, 2, 6))
add(rect(400, 356, 8, 5, "#d6cdb8", "#6b6352", 0.8))
add(rect(400, 364, 8, 5, "#d6cdb8", "#6b6352", 0.8))

# 堰塘
yt = [(66, 968), (140, 958), (240, 956), (330, 966), (392, 985), (420, 1040), (418, 1100), (400, 1170),
      (360, 1225), (306, 1262), (214, 1286), (120, 1284), (70, 1268), (56, 1200), (52, 1100), (56, 1020)]
add(smooth(yt, "#4a8aa0", 1.8, fill="#b9d8e0", close=True))
for (wx, wy) in [(110, 1010), (200, 1050), (300, 1020), (150, 1120), (270, 1150), (350, 1100), (200, 1220), (100, 1200)]:
    add(wave(wx, wy, 3, 7))
dam = [(420, 1040), (418, 1100), (400, 1170), (360, 1225), (306, 1262), (214, 1286)]
add(smooth(dam, "#9a875f", 7))
add(smooth(dam, "#6b5a3a", 1.2))
# 溢洪口 + 溢洪沟
add(rect(412, 1068, 16, 12, "#efe9d8", "#6b5a3a", 1))
add(smooth([(428, 1074), (452, 1086), (480, 1112), (500, 1152)], "#5b93a8", 2.6))
# 放水口 + 灌溉水沟
add(rect(244, 952, 12, 10, "#5b93a8", "#2f667a", 1))
ditch = [(250, 952), (250, 930), (246, 880), (246, 200)]
add(pline(ditch, "#5b93a8", 2.6))
add(rect(242, 894, 10, 16, "#8a7650", "#5a4a30", 0.8))
for yy in (168, 292, 418, 545, 672):
    add(pline([(246, yy), (262, yy)], "#5b93a8", 1.6))
    add('<path d="M 262,%.1f l -5,-3 v6 z" fill="#5b93a8"/>' % yy)

# ---------------------------------------------------------------- 小村
vg = [(415, 300), (680, 296), (690, 330), (688, 690), (660, 706), (430, 706), (414, 690)]
add(poly(vg, "#f2e8d1", "#a8956f", 1.5, "7 5"))

LANE = "#dccba8"
add(rect(420, 336, 266, 14, LANE))          # 北巷
add(rect(418, 486, 268, 14, LANE))          # 主巷（东西向）
add(rect(616, 350, 10, 136, LANE))          # 东侧南北巷
add(rect(495, 500, 12, 152, LANE))          # 通南口的南北巷
add(rect(500, 652, 14, 54, LANE))

# 晒坝
add(rect(422, 380, 44, 75, "#ead9b4", "#a8956f", 1.0, "4 3"))

ROOF = "#a58763"; ROOF_S = "#4a3a2a"
OLD = "#7f6247"; OLD_S = "#3b2c1f"

def house(x, y, w, h, num):
    s = rect(x, y, w, h, ROOF, ROOF_S, 1.2)
    if w >= h:
        s += pline([(x + 4, y + h / 2), (x + w - 4, y + h / 2)], ROOF_S, 1.0)
    else:
        s += pline([(x + w / 2, y + 4), (x + w / 2, y + h - 4)], ROOF_S, 1.0)
    cx, cy = x + w / 2, y + h / 2
    s += '<circle cx="%.1f" cy="%.1f" r="8" fill="#f6f1e4" stroke="%s" stroke-width="0.9"/>' % (cx, cy, INK)
    s += text(cx, cy + 3.6, str(num), 10.5, "middle", "bold", halo=False)
    return s

houses = [(452, 300, 56, 34), (516, 298, 56, 36), (580, 300, 56, 34),
          (426, 502, 54, 34), (490, 500, 56, 36), (556, 502, 56, 34), (622, 500, 56, 36),
          (430, 554, 58, 34), (498, 552, 58, 36), (566, 554, 58, 34),
          (446, 606, 60, 34), (516, 604, 60, 36)]
for i, hxy in enumerate(houses):
    add(house(*hxy, i + 1))

# 三进四合院
add(rect(466, 350, 156, 135, "#efe2c6", OLD_S, 2.2))        # 院墙
add(rect(490, 374, 40, 87, "#f8f0dc", "#b7a382", 0.9))      # 一进天井
add(rect(554, 374, 38, 87, "#f8f0dc", "#b7a382", 0.9))      # 二进天井
for (x, y, w, h) in [(468, 352, 22, 131), (530, 352, 24, 131), (592, 352, 28, 131),
                     (490, 352, 40, 22), (490, 461, 40, 22), (554, 352, 38, 22), (554, 461, 38, 22)]:
    add(rect(x, y, w, h, OLD, OLD_S, 1.2))
add(pline([(479, 356), (479, 479)], OLD_S, 1.1))
add(pline([(542, 356), (542, 479)], OLD_S, 1.1))
add(pline([(606, 356), (606, 479)], OLD_S, 1.1))
add(pline([(494, 363), (526, 363)], OLD_S, 1.0))
add(pline([(494, 472), (526, 472)], OLD_S, 1.0))
add(pline([(558, 363), (588, 363)], OLD_S, 1.0))
add(pline([(558, 472), (588, 472)], OLD_S, 1.0))
# 大门
add(rect(463, 408, 8, 24, "#f8f0dc", OLD_S, 1.0))
add('<circle cx="467" cy="408" r="2.2" fill="%s"/><circle cx="467" cy="432" r="2.2" fill="%s"/>' % (OLD_S, OLD_S))

# 猪圈 / 柴房
add(rect(632, 442, 24, 14, "#b79c79", ROOF_S, 1.0))
add(rect(660, 442, 22, 14, "#b79c79", ROOF_S, 1.0))

# 水井
add('<circle cx="447" cy="472" r="6" fill="#cfe1e4" stroke="#3f6b78" stroke-width="1.4"/>')
add('<circle cx="447" cy="472" r="2" fill="#3f6b78"/>')

# 菜地
for (x, w) in [(425, 70), (514, 70), (590, 70)]:
    add(rect(x, 652, w, 44, "#d9e6b8", "#7f9a55", 1.0))
    for k in range(1, 5):
        add(pline([(x + 4, 652 + k * 9), (x + w - 4, 652 + k * 9)], "#7f9a55", 0.7))
add(rect(632, 552, 52, 38, "#d9e6b8", "#7f9a55", 1.0))
for k in range(1, 4):
    add(pline([(636, 552 + k * 9.5), (680, 552 + k * 9.5)], "#7f9a55", 0.7))

# 竹林
def bamboo(cx, cy):
    s = ""
    for dx, dy, r in [(-3.2, 0, 4.2), (3.2, -1.2, 4.2), (0, 3.2, 3.8)]:
        s += '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#a5c47c" stroke="#5f8048" stroke-width="0.7"/>' % (cx + dx, cy + dy, r)
    return s

bamboo_spots = [(644, 306), (656, 316), (668, 304), (676, 318), (648, 326), (664, 330),
                (640, 360), (654, 370), (670, 358), (680, 374), (642, 386), (660, 392), (676, 390),
                (600, 616), (614, 626), (630, 614), (646, 624), (658, 612), (604, 634), (624, 636), (644, 634)]
for bx, by in bamboo_spots:
    add(bamboo(bx, by))

# 黄葛树
add('<circle cx="428" cy="318" r="14" fill="#6f9a5c" stroke="#3a5f34" stroke-width="1.3"/>')
add('<circle cx="424" cy="314" r="6" fill="#8bb374"/>')

# ---------------------------------------------------------------- 标注
add(text(90, 610, "稻田", 15, "middle", "bold", "#4d5c2e"))
add(text(280, 612, "稻田", 15, "middle", "bold", "#4d5c2e"))
add(text(278, 742, "冬水田", 12, "middle", "normal", "#3f6b78"))
add(text(366, 486, "秧田", 12, "middle", "normal", "#4d5c2e"))
add(text(204, 300, "穿过田野的泥土路", 12.5, "middle", "normal", "#6b5a3a", rot=-90))
add(text(256, 560, "灌溉水沟", 11.5, "middle", "normal", "#2f667a", rot=-90))
add(text(270, 882, "涵管", 10.5, "middle", "normal", "#5a4a30"))
add(text(322, 442, "田间小路", 11, "middle", "normal", "#6b5a3a"))
add(text(492, 850, "村道", 11.5, "middle", "normal", "#6b5a3a", rot=-90))
add(text(618, 1024, "从小山坡那边过来的泥土公路", 13, "middle", "bold", "#5a4a30", rot=7))

add(text(378, 356, "池塘", 13, "middle", "bold", "#1f4e5f"))
add(text(228, 1128, "堰塘", 23, "middle", "bold", "#1f4e5f"))
add(text(228, 1152, "蓄水灌溉 · 养鱼", 11.5, "middle", "normal", "#2f667a"))
add(text(432, 1220, "堰堤", 12, "middle", "normal", "#5a4a30"))
add(text(436, 1066, "溢洪口", 11, "start", "normal", "#2f667a"))
add(text(268, 948, "放水口", 10.5, "middle", "normal", "#2f667a"))

add(vtext(936, 338, "村子后的小山", 21, 27, "#3f5b36"))
add(text(862, 646, "等高线（示意）", 11.5, "middle", "normal", "#3f5b36"))
add(text(824, 96, "坡耕地", 11.5, "middle", "normal", "#6b6233"))
add(text(850, 596, "坡耕地", 11.5, "middle", "normal", "#6b6233"))
add(text(806, 270, "上山路", 10.5, "middle", "normal", "#6b5a3a"))

add(text(544, 341, "北巷", 10.5, "middle", "normal", "#6b6152"))
add(text(556, 497, "主巷", 10.5, "middle", "normal", "#6b6152"))
add(text(444, 424, "晒坝", 12.5, "middle", "bold", "#6b5a3a"))
add(text(444, 440, "（晒谷）", 10, "middle", "normal", "#6b5a3a"))
add(text(438, 469, "水井", 11, "end", "normal", "#2f667a"))
add(text(428, 294, "黄葛树", 11, "middle", "normal", "#3a5f34"))
add(text(655, 412, "三进四合院", 12.5, "middle", "bold", OLD_S))
add(text(655, 428, "（老宅）", 11, "middle", "normal", OLD_S))
add(text(479, 420, "门厅", 11.5, "middle", "normal", "#f6f1e4", rot=-90, halo=False))
add(text(542, 420, "堂屋", 11.5, "middle", "normal", "#f6f1e4", rot=-90, halo=False))
add(text(606, 420, "后堂", 11.5, "middle", "normal", "#f6f1e4", rot=-90, halo=False))
add(text(510, 421, "天井", 11, "middle", "normal", "#6b5a3a"))
add(text(573, 421, "天井", 11, "middle", "normal", "#6b5a3a"))
add(text(510, 367, "厢房", 10, "middle", "normal", "#f6f1e4", halo=False))
add(text(573, 367, "厢房", 10, "middle", "normal", "#f6f1e4", halo=False))
add(text(456, 398, "大门", 10.5, "middle", "normal", OLD_S))
add(text(644, 468, "猪圈", 9.5, "middle", "normal", "#6b5a3a"))
add(text(671, 468, "柴房", 9.5, "middle", "normal", "#6b5a3a"))
add(text(660, 344, "竹林", 11, "middle", "normal", "#3f6b38"))
add(text(628, 656, "竹林", 11, "middle", "normal", "#3f6b38"))
add(text(460, 700, "菜地", 11, "middle", "normal", "#4d6a2e"))
add(text(658, 598, "菜地", 10.5, "middle", "normal", "#4d6a2e"))
add(text(503, 718, "南口", 10.5, "middle", "normal", "#6b5a3a"))
add(text(404, 440, "村口", 10.5, "end", "normal", "#6b5a3a"))

# ---------------------------------------------------------------- 图例 + 说明
LX, LY, LW, LH = 598, 1076, 392, 332
add(rect(LX, LY, LW, LH, "#fbf7ec", "#b3a78c", 1.2))
add(text(LX + 14, LY + 24, "图例", 14, "start", "bold", halo=False))

items = [
    ("sw_field", "稻田 / 田块"), ("sw_ridge", "田埂"), ("sw_road", "泥土路 / 泥土公路"),
    ("sw_lane", "村道 / 田埂路"), ("sw_water", "池塘 / 堰塘"), ("sw_ditch", "灌溉水沟 / 溢洪沟"),
    ("sw_old", "老宅（三进四合院）"), ("sw_house", "民居（编号 1–12）"), ("sw_yard", "院墙 / 天井 / 晒坝"),
    ("sw_veg", "菜地 / 坡耕地"), ("sw_tree", "树木 / 竹林"), ("sw_cont", "山体等高线（示意）"),
]
for i, (k, label) in enumerate(items):
    col, row = i // 6, i % 6
    x = LX + 16 + col * 192
    y = LY + 44 + row * 23
    if k == "sw_field":
        add(rect(x, y - 10, 26, 13, "#dfe7c4", "#8f8562", 1.1))
    elif k == "sw_ridge":
        add(pline([(x, y - 3), (x + 26, y - 3)], "#8f8562", 1.6))
    elif k == "sw_road":
        add(rect(x, y - 10, 26, 13, "#ecdcb8", "#9c8456", 1.2))
    elif k == "sw_lane":
        add(rect(x, y - 9, 26, 11, "#dccba8", "#9c8456", 0.8))
    elif k == "sw_water":
        add(rect(x, y - 10, 26, 13, "#b9d8e0", "#4a8aa0", 1.2))
    elif k == "sw_ditch":
        add(pline([(x, y - 3), (x + 26, y - 3)], "#5b93a8", 2.6))
    elif k == "sw_old":
        add(rect(x, y - 10, 26, 13, OLD, OLD_S, 1.2))
    elif k == "sw_house":
        add(rect(x, y - 10, 26, 13, ROOF, ROOF_S, 1.2))
    elif k == "sw_yard":
        add(rect(x, y - 10, 26, 13, "#f8f0dc", OLD_S, 1.2))
    elif k == "sw_veg":
        add(rect(x, y - 10, 26, 13, "#d9e6b8", "#7f9a55", 1.0))
    elif k == "sw_tree":
        add('<circle cx="%.1f" cy="%.1f" r="5" fill="#7fa56a" stroke="#466d3f" stroke-width="0.8"/>' % (x + 7, y - 4))
        add(bamboo(x + 19, y - 5))
    elif k == "sw_cont":
        add(rect(x, y - 10, 26, 13, "#cddbb8", "#6f8f5c", 1.0))
        add(pline([(x + 3, y - 6), (x + 23, y - 2)], "#6f8f5c", 1.0))
    add(text(x + 34, y + 1, label, 11.5, "start", "normal", halo=False))

add(pline([(LX + 12, LY + 186), (LX + LW - 12, LY + 186)], "#b3a78c", 1.0))
add(text(LX + 14, LY + 206, "说明", 13.5, "start", "bold", halo=False))
notes = [
    "① 图面未标方向、未按比例，细化稿只沿用草图的空间关系。",
    "② 老宅按“背山面田”推定为坐东朝西，门厅→天井→堂屋→",
    "    天井→后堂；院墙、厢房、天井为示意。",
    "③ 12 户民居的排布、晒坝、水井、竹林、菜地为示意。",
    "④ 田块划分、灌溉水沟、堰堤与溢洪口位置为示意。",
    "⑤ 山体等高线、坡耕地为示意，未含实测高程。",
]
for i, s in enumerate(notes):
    add(text(LX + 14, LY + 226 + i * 18.5, s, 11, "start", "normal", "#4a4438", halo=False))

add('</g>')
add('</svg>')

with open("village_plan.svg", "w", encoding="utf-8") as f:
    f.write("\n".join(o))
print("ok", len(o))
