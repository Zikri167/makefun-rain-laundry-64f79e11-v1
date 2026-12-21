#!/usr/bin/env python3
"""One Image: Rain Starts the Second the Laundry Goes Out.

Flat vector-style cartoon drawn with a tiny stdlib rasterizer.
Writes one 1024x1024 PNG. Deterministic, offline, stdlib only.
"""
import math
import os
import struct
import sys
import zlib

W = H = 1024

# palette
INK = (38, 34, 48)
SKY = (178, 229, 240)
SKY2 = (214, 243, 238)
SUN = (255, 201, 60)
SUN2 = (255, 226, 120)
CLOUD = (62, 76, 102)
CLOUD_D = (43, 54, 78)
CLOUD_L = (92, 110, 140)
RAIN = (64, 170, 255)
RAIN_L = (150, 216, 255)
WHITE = (255, 253, 246)
WET = (150, 178, 205)
WET_D = (108, 143, 182)
RED = (232, 62, 72)
RED_D = (196, 42, 58)
BLUE = (48, 96, 200)
BLUE_D = (34, 70, 158)
TEAL = (24, 158, 150)
TEAL_D = (16, 120, 116)
YELLOW = (255, 190, 56)
ORANGE = (245, 128, 48)
SKIN = (244, 183, 140)
SKIN_D = (222, 152, 108)
HAIR = (52, 36, 34)
DRESS = (146, 74, 178)
DRESS_D = (116, 52, 148)
GROUND = (126, 196, 104)
GROUND_D = (96, 168, 84)
WET_GROUND = (86, 128, 96)
DIRT = (226, 196, 150)
ROOF = (196, 84, 62)
WALL = (250, 226, 180)
CAT = (245, 150, 70)
POT = (198, 96, 62)
LEAF = (52, 160, 84)

buf = bytearray(W * H * 3)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i + 3] = bytes(c)


def fill_rect(x0, y0, x1, y1, c):
    x0, y0 = max(0, int(x0)), max(0, int(y0))
    x1, y1 = min(W - 1, int(x1)), min(H - 1, int(y1))
    row = bytes(c) * max(0, x1 - x0 + 1)
    for y in range(y0, y1 + 1):
        i = (y * W + x0) * 3
        buf[i:i + len(row)] = row


def poly(pts, c):
    """Scanline polygon fill."""
    ys = [p[1] for p in pts]
    y0, y1 = max(0, int(math.floor(min(ys)))), min(H - 1, int(math.ceil(max(ys))))
    n = len(pts)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, yy1 = pts[i]
            x2, yy2 = pts[(i + 1) % n]
            if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                xs.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            fill_rect(math.ceil(xs[i]), y, math.floor(xs[i + 1]), y, c)


def ellipse(cx, cy, rx, ry, c, rot=0.0):
    pts = []
    for i in range(48):
        a = 2 * math.pi * i / 48
        x, y = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + x * math.cos(rot) - y * math.sin(rot),
                    cy + x * math.sin(rot) + y * math.cos(rot)))
    poly(pts, c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def line(x1, y1, x2, y2, width, c):
    """Thick round-capped line."""
    r = width / 2.0
    x0, x3 = int(min(x1, x2) - r - 1), int(max(x1, x2) + r + 1)
    y0, y3 = int(min(y1, y2) - r - 1), int(max(y1, y2) + r + 1)
    dx, dy = x2 - x1, y2 - y1
    L2 = dx * dx + dy * dy or 1.0
    for y in range(max(0, y0), min(H - 1, y3) + 1):
        for x in range(max(0, x0), min(W - 1, x3) + 1):
            t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / L2))
            px, py = x1 + t * dx, y1 + t * dy
            if (x - px) ** 2 + (y - py) ** 2 <= r * r:
                put(x, y, c)


def outline_poly(pts, width=9, c=INK):
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        line(x1, y1, x2, y2, width, c)


def shape(pts, c, width=9):
    poly(pts, c)
    outline_poly(pts, width)


def disc(cx, cy, r, c, width=9):
    circle(cx, cy, r + width / 2, INK)
    circle(cx, cy, r, c)


def oval(cx, cy, rx, ry, c, width=9, rot=0.0):
    ellipse(cx, cy, rx + width / 2, ry + width / 2, INK, rot)
    ellipse(cx, cy, rx, ry, c, rot)


def arc(cx, cy, rx, ry, a0, a1, width, c):
    steps = 40
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], width, c)
        prev = p


def drop(cx, cy, s, tilt=0.18):
    """Fat teardrop, tip up, leaning slightly."""
    pts = []
    for i in range(40):
        a = 2 * math.pi * i / 40
        # teardrop: narrow at top (a near -pi/2), round at bottom
        r = s * (0.72 + 0.38 * math.sin(a))
        x = r * math.cos(a) * 0.78
        y = r * math.sin(a) - s * 0.55 * max(0.0, -math.sin(a)) ** 2
        pts.append((cx + x + tilt * (-y), cy + y))
    shape(pts, RAIN, 8)
    ellipse(cx - s * 0.22, cy + s * 0.28, s * 0.16, s * 0.30, RAIN_L, -0.4)


def splash(cx, cy, s):
    """Splash crown: spikes radiating up/out from an impact point."""
    for ang, ln in ((-2.6, 0.9), (-2.1, 1.25), (-1.57, 1.45), (-1.05, 1.25), (-0.55, 0.9)):
        x2 = cx + s * ln * math.cos(ang)
        y2 = cy + s * ln * math.sin(ang)
        line(cx, cy, x2, y2, 11, RAIN)
        circle(x2, y2, 10, RAIN)
        circle(x2, y2, 10, INK) if False else None
    ellipse(cx, cy + 4, s * 0.85, s * 0.30, RAIN_L)


def pin(x, y, c=YELLOW):
    shape([(x - 9, y - 26), (x + 9, y - 26), (x + 7, y + 16), (x - 7, y + 16)], c, 6)
    line(x - 8, y - 4, x + 8, y - 4, 5, INK)


def draw():
    # ---- sky: sunny left, storm mass looming right ----
    fill_rect(0, 0, W - 1, H - 1, SKY)
    # warm sunny wedge on the left; the storm mass will cut the diagonal
    poly([(0, 0), (600, 0), (300, 860), (0, 860)], SKY2)
    circle(150, 152, 168, (255, 241, 186))
    # sun, still shining top-left
    for i in range(8):
        a = i * math.pi / 4 + 0.2
        line(150 + 92 * math.cos(a), 152 + 92 * math.sin(a),
             150 + 138 * math.cos(a), 152 + 138 * math.sin(a), 16, SUN)
    disc(150, 152, 74, SUN, 9)
    circle(150, 152, 52, SUN2)
    # small innocent white cloud left
    for cx, cy, r in ((330, 150, 44), (382, 132, 56), (436, 152, 42)):
        circle(cx, cy, r + 5, INK)
    for cx, cy, r in ((330, 150, 44), (382, 132, 56), (436, 152, 42)):
        circle(cx, cy, r, WHITE)
    fill_rect(292, 148, 474, 188, WHITE)
    line(292, 188, 474, 188, 9, INK)

    # storm cloud: huge dark mass jutting over the clothesline
    blobs = [(560, 210, 105), (660, 140, 135), (790, 105, 150), (925, 130, 145),
             (1005, 225, 115), (880, 235, 120), (730, 245, 115), (605, 285, 88),
             (985, 330, 80), (845, 320, 82)]
    for cx, cy, r in blobs:
        circle(cx, cy, r + 6, INK)
    for cx, cy, r in blobs:
        circle(cx, cy, r, CLOUD)
    fill_rect(560, 0, W - 1, 180, CLOUD)
    # darker belly + lighter top lumps for menace
    for cx, cy, r in ((700, 275, 78), (845, 300, 86), (965, 300, 70), (600, 300, 58)):
        circle(cx, cy, r, CLOUD_D)
    for cx, cy, r in ((735, 95, 74), (885, 78, 82), (625, 130, 58)):
        circle(cx, cy, r, CLOUD_L)
    # angry scalloped lower edge redraw
    arc(700, 275, 78, 78, 0.15 * math.pi, 0.9 * math.pi, 9, INK)
    arc(845, 300, 86, 86, 0.1 * math.pi, 0.9 * math.pi, 9, INK)
    arc(965, 300, 70, 70, 0.1 * math.pi, 0.85 * math.pi, 9, INK)

    # ---- ground ----
    poly([(0, 838), (W, 812), (W, H), (0, H)], GROUND)
    line(0, 838, W, 812, 9, INK)
    poly([(560, 826), (W, 812), (W, H), (700, H)], GROUND_D)
    # dry dirt patch left, wet spots only on the right
    ellipse(250, 940, 230, 52, DIRT)
    ellipse(250, 940, 230, 52, DIRT)
    for cx, cy, rx in ((700, 930, 74), (855, 968, 96), (620, 985, 58), (955, 905, 52)):
        ellipse(cx, cy, rx, rx * 0.26, WET_GROUND)
        ellipse(cx - rx * 0.3, cy - 4, rx * 0.4, rx * 0.11, RAIN_L)

    # house wall + roof sliver, far left edge
    shape([(-10, 560), (86, 540), (86, 845), (-10, 850)], WALL, 9)
    shape([(-16, 566), (60, 468), (128, 540), (96, 576), (-6, 592)], ROOF, 9)
    shape([(18, 650), (68, 646), (68, 730), (18, 734)], SKY, 7)
    line(43, 648, 43, 732, 6, INK)

    # ---- clothesline poles ----
    line(96, 392, 78, 852, 15, INK)
    line(96, 392, 78, 852, 8, (140, 96, 62))
    line(958, 330, 972, 838, 15, INK)
    line(958, 330, 972, 838, 8, (140, 96, 62))

    # ---- laundry (big shapes, line runs 92,386 -> 960,326) ----
    def line_y(x):
        return 386 + (326 - 386) * (x - 92) / (960 - 92)

    # red dress, left
    dy = line_y(205)
    dress = [(168, dy), (242, dy - 4), (232, dy + 92), (272, dy + 238),
             (138, dy + 242), (178, dy + 92)]
    shape(dress, RED, 10)
    poly([(178, dy + 92), (232, dy + 92), (240, dy + 140), (170, dy + 140)], RED_D)
    for cx, cy in ((190, dy + 180), (228, dy + 205), (205, dy + 150)):
        circle(cx, cy, 11, WHITE)
    # blue trousers
    py = line_y(345)
    pants = [(292, py), (398, py - 6), (404, py + 240), (362, py + 244),
             (346, py + 108), (330, py + 246), (288, py + 242)]
    shape(pants, BLUE, 10)
    fill_rect(292, py, 398, py + 30, BLUE_D)
    line(292, py + 32, 400, py + 26, 7, INK)
    shape([(306, py + 44), (338, py + 42), (336, py + 84), (308, py + 86)], BLUE_D, 6)

    # striped towel, right of shirt: long enough that its striped left
    # edge still shows beside the owner's head
    ty = line_y(735)
    towel = [(646, ty + 2), (806, ty - 8), (812, ty + 318), (652, ty + 326)]
    shape(towel, WHITE, 10)
    for i, c in enumerate((TEAL, YELLOW, TEAL, ORANGE, TEAL, YELLOW, TEAL)):
        yy = ty + 28 + i * 42
        poly([(648, yy), (808, yy - 9), (809, yy + 19), (649, yy + 28)], c)
    outline_poly(towel, 10)

    # pair of socks, far right
    for sx, c in ((848, YELLOW), (902, TEAL)):
        sy = line_y(sx + 20)
        sock = [(sx, sy), (sx + 42, sy - 3), (sx + 42, sy + 74),
                (sx + 66, sy + 96), (sx + 60, sy + 128), (sx + 8, sy + 122),
                (sx, sy + 92)]
        shape(sock, c, 8)
        line(sx + 2, sy + 22, sx + 42, sy + 20, 8, WHITE)

    # BIG white shirt, center focal
    sy = line_y(540)
    shirt = [(462, sy + 6), (500, sy - 14), (585, sy - 18), (622, sy + 2),
             (688, sy + 78), (626, sy + 128), (624, sy + 300),
             (458, sy + 306), (456, sy + 130), (394, sy + 84)]
    shape(shirt, WHITE, 11)
    # collar + placket + buttons
    arc(542, sy - 8, 44, 30, 0.05 * math.pi, 0.95 * math.pi, 9, INK)
    line(542, sy + 24, 542, sy + 300, 6, (196, 204, 214))
    for by in (sy + 70, sy + 130, sy + 190, sy + 250):
        circle(542, by, 7, (170, 182, 198))
    # sleeve shading
    poly([(456, sy + 130), (394, sy + 84), (430, sy + 52), (458, sy + 96)], (232, 238, 244))
    outline_poly(shirt, 11)

    # the clothesline itself, over the tops
    line(92, 386, 960, 326, 7, INK)
    # clothespins
    pin(178, line_y(178), ORANGE)
    pin(234, line_y(234), YELLOW)
    pin(306, line_y(306), TEAL)
    pin(386, line_y(386), ORANGE)
    pin(492, line_y(492), RED)
    pin(596, line_y(596), YELLOW)
    pin(686, line_y(686), ORANGE)
    pin(788, line_y(788), TEAL)
    pin(868, line_y(868), RED)
    pin(922, line_y(922), YELLOW)

    # ---- first rain: only a handful of fat drops, right over the laundry ----
    # each one hangs BELOW the cloud belly so it reads against the sky
    drop(652, 330, 30)
    drop(724, 306, 24)
    drop(800, 338, 27)
    drop(876, 312, 22)
    drop(612, 282, 20)
    drop(936, 352, 24)
    drop(700, 452, 22)   # falling past the towel
    drop(892, 478, 24)   # heading for the socks / owner

    # wet blotch spreading on the fresh shirt: irregular, soaked-through
    blotch = [(492, sy + 150), (516, sy + 126), (548, sy + 138), (578, sy + 124),
              (602, sy + 156), (588, sy + 188), (600, sy + 214), (562, sy + 238),
              (528, sy + 224), (500, sy + 240), (482, sy + 204), (496, sy + 176)]
    poly(blotch, WET)
    ellipse(542, sy + 178, 36, 34, WET_D)
    ellipse(508, sy + 206, 20, 16, WET_D)
    ellipse(578, sy + 200, 17, 14, WET_D)
    # drip streak running down from the blotch
    line(542, sy + 232, 540, sy + 282, 13, WET)
    circle(540, sy + 288, 10, WET)
    # THE drop: biggest, still whole, an instant above the splash crown
    splash(542, sy + 132, 44)
    drop(542, sy + 74, 46)
    # small wet spot starting on the towel corner too
    ellipse(790, ty + 40, 28, 20, WET)
    splash(792, ty + 28, 24)
    drop(792, ty - 6, 20)

    # ---- cat fleeing under the line ----
    ellipse(330, 796, 74, 34, CAT, -0.08)
    outline_pts = [(330 + 74 * math.cos(a), 796 + 34 * math.sin(a))
                   for a in [i * math.pi / 12 for i in range(24)]]
    outline_poly(outline_pts, 7)
    disc(408, 772, 34, CAT, 8)
    shape([(384, 748), (392, 714), (410, 740)], CAT, 7)
    shape([(412, 742), (434, 716), (438, 750)], CAT, 7)
    circle(420, 768, 6, INK)
    arc(436, 786, 12, 9, 0.1 * math.pi, 0.9 * math.pi, 5, INK)
    line(262, 786, 196, 724, 15, INK)
    line(262, 786, 196, 724, 8, CAT)
    for lx, ly in ((292, 824), (330, 830), (372, 824)):
        line(lx, 818, lx - 16, 852, 12, INK)
        line(lx, 818, lx - 16, 852, 6, CAT)
    line(306, 772, 300, 812, 9, RED_D)
    line(344, 766, 340, 812, 9, RED_D)

    # plant pots
    for px, py2 in ((140, 856), (560, 880)):
        shape([(px - 34, py2), (px + 34, py2), (px + 24, py2 + 52), (px - 24, py2 + 52)], POT, 8)
        for a in (-0.9, -0.45, 0.0, 0.45, 0.9):
            line(px, py2 - 4, px + 52 * math.sin(a), py2 - 58 * math.cos(a), 13, LEAF)
            circle(px + 52 * math.sin(a), py2 - 58 * math.cos(a), 13, LEAF)

    # ---- owner: big, foreground right, caught mid-pin ----
    # reaching arm, elbow bent out left of her head so the just-pinned
    # gesture stays visible: shoulder -> elbow -> hand on the clothespin
    line(736, 636, 640, 516, 58, INK)
    line(736, 636, 640, 516, 44, SKIN)
    line(640, 516, 620, 398, 54, INK)
    line(640, 516, 620, 398, 41, SKIN)
    # daster sleeve on the upper arm
    line(736, 636, 682, 566, 80, INK)
    line(736, 636, 682, 566, 64, DRESS)
    circle(682, 566, 15, YELLOW)
    # body: daster trapezoid
    body = [(700, 612), (856, 600), (918, 946), (648, 958)]
    shape(body, DRESS, 11)
    # daster pattern: big simple dots + hem band
    for cx, cy in ((716, 700), (792, 676), (852, 716), (740, 786), (826, 806),
                   (700, 862), (790, 884), (868, 876), (752, 930)):
        circle(cx, cy, 17, YELLOW)
        circle(cx, cy, 7, WHITE)
    poly([(656, 906), (910, 896), (918, 946), (648, 958)], DRESS_D)
    outline_poly(body, 11)
    # legs + sandals
    line(724, 952, 716, 996, 34, INK)
    line(724, 952, 716, 996, 22, SKIN)
    line(842, 950, 852, 994, 34, INK)
    line(842, 950, 852, 994, 22, SKIN)
    ellipse(706, 1002, 40, 13, ORANGE)
    ellipse(864, 1000, 40, 13, ORANGE)
    # other arm down, holding the now-empty basket + last sock
    line(856, 648, 922, 800, 56, INK)
    line(856, 648, 922, 800, 42, SKIN)
    line(856, 648, 888, 716, 74, INK)
    line(856, 648, 888, 716, 58, DRESS)
    # basket
    basket = [(852, 824), (996, 812), (972, 930), (876, 938)]
    shape(basket, (222, 170, 96), 10)
    for i in range(3):
        yy = 852 + i * 30
        line(862 + i * 4, yy, 988 - i * 6, yy - 8, 7, (176, 126, 66))
    for xx in (896, 930, 962):
        line(xx, 820, xx - 6, 932, 7, (176, 126, 66))
    outline_poly(basket, 10)
    arc(924, 822, 62, 52, math.pi, 2 * math.pi, 12, INK)
    # last sock dangling from her hand over the basket
    sock = [(898, 796), (938, 792), (938, 848), (962, 868), (954, 896),
            (908, 892), (898, 862)]
    shape(sock, RED, 8)
    line(900, 818, 938, 816, 8, WHITE)
    # hands: one still ON the clothespin at the white shirt
    disc(618, 386, 27, SKIN, 8)
    line(600, 368, 596, 344, 15, INK)
    line(600, 368, 596, 344, 9, SKIN)
    disc(922, 806, 26, SKIN, 8)

    # head: big, turned up at the cloud, side-eye
    disc(778, 492, 102, SKIN, 11)
    # ear
    disc(874, 516, 22, SKIN, 8)
    circle(874, 516, 9, SKIN_D)
    # hair cap + bun (sanggul)
    disc(856, 398, 46, HAIR, 9)
    circle(856, 398, 20, (84, 60, 54))
    arc(778, 492, 100, 100, math.pi * 0.95, math.pi * 2.02, 56, HAIR)
    arc(778, 492, 102, 102, math.pi * 0.95, math.pi * 2.02, 9, INK)
    # hairline sweep
    arc(760, 470, 88, 78, math.pi * 1.02, math.pi * 1.72, 26, HAIR)
    # cheeks
    ellipse(706, 552, 24, 15, (246, 160, 140))
    ellipse(838, 548, 22, 14, (246, 160, 140))
    # wide eyes, pupils rolled up-left toward the cloud
    oval(726, 500, 27, 32, WHITE, 8)
    oval(800, 492, 27, 32, WHITE, 8)
    circle(714, 482, 13, INK)
    circle(788, 474, 13, INK)
    circle(710, 477, 4, WHITE)
    circle(784, 469, 4, WHITE)
    # brows on bare forehead skin: one arched high, one flat -- "seriously? now?"
    arc(724, 470, 32, 22, math.pi * 1.05, math.pi * 1.95, 11, INK)
    line(770, 462, 830, 466, 11, INK)
    # nose
    arc(756, 536, 16, 20, -0.4 * math.pi, 0.55 * math.pi, 8, SKIN_D)
    # mouth: small flat O of disbelief
    oval(752, 588, 17, 21, (150, 62, 62), 8)
    ellipse(752, 596, 10, 9, (196, 96, 96))
    # a first drop lands on her forehead, left of the raised brow
    splash(692, 462, 17)
    drop(692, 436, 21)

    # a couple of motion ticks by her raised hand (just pinned it!)
    for x1, y1, x2, y2 in ((560, 318, 540, 288), (648, 314, 660, 282)):
        line(x1, y1, x2, y2, 9, INK)


_NEG = bytes((-i) & 255 for i in range(256))
_ABS = bytes(i if i < 128 else 256 - i for i in range(256))


def _byte_sub(a, b, low_mask, high_mask):
    """Per-byte (a - b) mod 256 for equal-length bytes, SWAR-style."""
    ai = int.from_bytes(a, "big")
    ni = int.from_bytes(b.translate(_NEG), "big")
    s = ((ai & low_mask) + (ni & low_mask)) ^ ((ai ^ ni) & high_mask)
    return s.to_bytes(len(a), "big")


def write_png(path):
    raw = bytearray()
    stride = W * 3
    low_mask = int.from_bytes(b"\x7f" * stride, "big")
    high_mask = int.from_bytes(b"\x80" * stride, "big")
    prev = bytes(stride)
    for y in range(H):
        row = bytes(buf[y * stride:(y + 1) * stride])
        # try None/Sub/Up/Average filters, keep the one with the smallest
        # sum of absolute signed bytes (flat art compresses best that way)
        left = b"\x00\x00\x00" + row[:-3]
        li = int.from_bytes(left, "big")
        pi = int.from_bytes(prev, "big")
        avg = ((li & pi) + (((li ^ pi) >> 1) & low_mask)).to_bytes(stride, "big")
        candidates = (
            (0, row),
            (1, _byte_sub(row, left, low_mask, high_mask)),
            (2, _byte_sub(row, prev, low_mask, high_mask)),
            (3, _byte_sub(row, avg, low_mask, high_mask)),
        )
        f, data = min(candidates, key=lambda c: sum(c[1].translate(_ABS)))
        raw.append(f)
        raw += data
        prev = row

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    draw()
    write_png(out)


if __name__ == "__main__":
    main()
