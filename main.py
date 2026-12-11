#!/usr/bin/env python3
"""The Fridge at 3 A.M. — one image, drawn procedurally with the stdlib only.

Story: a cheese wedge is sunbathing under the fridge bulb as if it were the
beach sun, while an egg fans it with a lettuce leaf and a tomato sips a
drink beside it. Everyone else is asleep on the top shelf.

The picture is rasterised at 2x and box-downsampled for clean edges, then
written as a PNG with zlib/struct. Fully deterministic: no randomness, no
network, no third-party packages.
"""

import math
import os
import struct
import sys
import zlib

SIZE = 1024
SS = 2  # supersampling factor
W = SIZE * SS
H = SIZE * SS


def C(hexstr):
    """'#rrggbb' -> (r, g, b)."""
    return (int(hexstr[1:3], 16), int(hexstr[3:5], 16), int(hexstr[5:7], 16))


# Palette
INK = C("#22303c")        # outlines / faces
NIGHT_TOP = C("#05081a")
NIGHT_BOT = C("#14213f")
DOOR = C("#1d3a47")
DOOR_EDGE = C("#2c5568")
BODY = C("#33505f")
WALL = C("#97bbae")
BACK = C("#d9eee2")
BACK_LOW = C("#bcdccb")
SHELF = C("#f7fbf8")
SHELF_EDGE = C("#9dbdb2")
GLOW = C("#ffe9a3")
BULB = C("#fff6c4")
CHEESE = C("#ffc93c")
CHEESE_DARK = C("#eda51f")
RIND = C("#f08a1d")
EGG = C("#fffdf4")
LETTUCE = C("#57b34c")
LETTUCE_DARK = C("#3d8f36")
TOMATO = C("#e8402f")
TOMATO_DARK = C("#c22e20")
PINK = C("#ffb3a0")
WHITE = C("#ffffff")


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def blend(self, x, y, color, alpha):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            if alpha >= 255:
                self.px[i:i + 3] = bytes(color)
            elif alpha > 0:
                a = alpha / 255.0
                self.px[i] = int(self.px[i] * (1 - a) + color[0] * a)
                self.px[i + 1] = int(self.px[i + 1] * (1 - a) + color[1] * a)
                self.px[i + 2] = int(self.px[i + 2] * (1 - a) + color[2] * a)

    def fill_all(self, top, bottom):
        for y in range(H):
            t = y / (H - 1)
            row = bytes((
                int(top[0] + (bottom[0] - top[0]) * t),
                int(top[1] + (bottom[1] - top[1]) * t),
                int(top[2] + (bottom[2] - top[2]) * t),
            )) * W
            self.px[y * W * 3:(y + 1) * W * 3] = row

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        x0, x1 = int(cx - rx), int(cx + rx)
        y0, y1 = int(cy - ry), int(cy + ry)
        for y in range(max(0, y0), min(H, y1 + 1)):
            dy = (y - cy) / ry
            if abs(dy) > 1:
                continue
            span = rx * math.sqrt(1 - dy * dy)
            x0 = max(0, int(cx - span))
            x1 = min(W, int(cx + span) + 1)
            if alpha >= 255:
                i = (y * W + x0) * 3
                self.px[i:i + (x1 - x0) * 3] = bytes(color) * (x1 - x0)
            else:
                for x in range(x0, x1):
                    self.blend(x, y, color, alpha)

    def ellipse_ring(self, cx, cy, rx, ry, width, color, alpha=255):
        cx, cy, rx, ry, width = cx * SS, cy * SS, rx * SS, ry * SS, width * SS
        x0, x1 = int(cx - rx - width), int(cx + rx + width)
        y0, y1 = int(cy - ry - width), int(cy + ry + width)
        for y in range(max(0, y0), min(H, y1 + 1)):
            for x in range(max(0, x0), min(W, x1 + 1)):
                d = math.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
                if abs(d - 1.0) * min(rx, ry) <= width / 2:
                    self.blend(x, y, color, alpha)

    def circle(self, cx, cy, r, color, alpha=255):
        self.ellipse(cx, cy, r, r, color, alpha)

    def poly(self, points, color, alpha=255):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys)), int(max(ys))
        n = len(pts)
        for y in range(max(0, y0), min(H, y1 + 1)):
            nodes = []
            for i in range(n):
                x1, y1p = pts[i]
                x2, y2p = pts[(i + 1) % n]
                if (y1p <= y < y2p) or (y2p <= y < y1p):
                    nodes.append(x1 + (y - y1p) / (y2p - y1p) * (x2 - x1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                x0 = max(0, int(nodes[i]))
                x1 = min(W, int(nodes[i + 1]) + 1)
                if alpha >= 255:
                    j = (y * W + x0) * 3
                    self.px[j:j + (x1 - x0) * 3] = bytes(color) * (x1 - x0)
                else:
                    for x in range(x0, x1):
                        self.blend(x, y, color, alpha)

    def rrect(self, x0, y0, x1, y1, r, color, alpha=255):
        self.poly([(x0 + r, y0), (x1 - r, y0), (x1, y0 + r), (x1, y1 - r),
                   (x1 - r, y1), (x0 + r, y1), (x0, y1 - r), (x0, y0 + r)],
                  color, alpha)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x1 - r, y1 - r), (x0 + r, y1 - r)):
            self.circle(cx, cy, r, color, alpha)

    def line(self, p1, p2, width, color, alpha=255):
        x1, y1 = p1[0] * SS, p1[1] * SS
        x2, y2 = p2[0] * SS, p2[1] * SS
        w = width * SS / 2
        dx, dy = x2 - x1, y2 - y1
        length2 = dx * dx + dy * dy or 1
        for y in range(max(0, int(min(y1, y2) - w - 1)),
                       min(H, int(max(y1, y2) + w + 2))):
            for x in range(max(0, int(min(x1, x2) - w - 1)),
                           min(W, int(max(x1, x2) + w + 2))):
                t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / length2))
                d = math.hypot(x - (x1 + t * dx), y - (y1 + t * dy))
                if d <= w:
                    self.blend(x, y, color, alpha)

    def polyline(self, points, width, color, alpha=255, close=False):
        seq = list(points) + ([points[0]] if close else [])
        for a, b in zip(seq, seq[1:]):
            self.line(a, b, width, color, alpha)
        for p in points:
            self.circle(p[0], p[1], width / 2, color, alpha)

    def arc(self, cx, cy, rx, ry, start_deg, end_deg, width, color, alpha=255):
        steps = 40
        pts = []
        for i in range(steps + 1):
            a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.polyline(pts, width, color, alpha)

    def downsample(self):
        out = bytearray(SIZE * SIZE * 3)
        for y in range(SIZE):
            for x in range(SIZE):
                r = g = b = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * W + x * SS) * 3
                    for dx in range(SS):
                        i = base + dx * 3
                        r += self.px[i]
                        g += self.px[i + 1]
                        b += self.px[i + 2]
                o = (y * SIZE + x) * 3
                n = SS * SS
                out[o], out[o + 1], out[o + 2] = r // n, g // n, b // n
        return out


def write_png(path, rgb):
    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def zzz(cv, x, y, s):
    """A sleepy 'Z' drawn as three strokes."""
    cv.polyline([(x, y), (x + s, y), (x, y + s), (x + s, y + s)], 5,
                C("#7fa8c9"), 220)


def closed_eyes(cv, cx, cy, gap=16, r=9):
    cv.arc(cx - gap, cy, r, r * 0.7, 15, 165, 4.5, INK)
    cv.arc(cx + gap, cy, r, r * 0.7, 15, 165, 4.5, INK)


def sunglasses(cv, cx, cy, half_gap=34, lens_rx=30, lens_ry=22, tilt=0):
    for sgn in (-1, 1):
        lx, ly = cx + sgn * half_gap, cy + sgn * tilt
        cv.ellipse(lx, ly, lens_rx, lens_ry, INK)
        cv.ellipse(lx - lens_rx * 0.35, ly - lens_ry * 0.35,
                   lens_rx * 0.28, lens_ry * 0.22, WHITE, 200)
    cv.line((cx - half_gap + lens_rx * 0.6, cy - tilt * 0.4),
            (cx + half_gap - lens_rx * 0.6, cy + tilt * 0.4), 7, INK)


def draw():
    cv = Canvas()
    cv.fill_all(NIGHT_TOP, NIGHT_BOT)

    # Light spilling onto the kitchen floor.
    cv.ellipse(530, 990, 430, 60, GLOW, 46)
    cv.ellipse(530, 985, 300, 42, GLOW, 40)

    # Open door panel on the left, with bins.
    cv.poly([(152, 62), (56, 112), (56, 918), (152, 966)], DOOR)
    cv.polyline([(152, 62), (56, 112), (56, 918), (152, 966)], 5, DOOR_EDGE)
    for by in (300, 540, 770):
        cv.poly([(66, by), (146, by - 26), (146, by + 34), (66, by + 60)],
                C("#27505f"))
        cv.line((66, by + 60), (146, by + 34), 6, DOOR_EDGE)
    # Bottles peeking from the door bins.
    for bx, by, col in ((92, 300, C("#d94f30")), (122, 292, C("#e8b93b")),
                        (96, 540, C("#7ab648")), (124, 532, C("#b04a8a"))):
        cv.rrect(bx - 13, by - 58, bx + 13, by + 6, 8, col)
        cv.rrect(bx - 6, by - 76, bx + 6, by - 56, 4, col)

    # Fridge body and interior.
    cv.rrect(150, 40, 902, 986, 34, BODY)
    cv.rrect(178, 68, 874, 958, 26, WALL)
    cv.poly([(178, 94), (238, 128), (238, 898), (178, 932)], C("#93bcae"))
    cv.poly([(874, 94), (814, 128), (814, 898), (874, 932)], C("#93bcae"))
    cv.poly([(204, 68), (848, 68), (814, 128), (238, 128)], C("#bcdcd2"))
    cv.poly([(238, 128), (814, 128), (814, 898), (238, 898)], BACK)
    cv.poly([(238, 640), (814, 640), (814, 898), (238, 898)], BACK_LOW, 120)

    # Bulb glow, rays, bulb. Glow stays inside the cabinet.
    for rx, ry, a in ((295, 255, 30), (222, 200, 40), (152, 148, 54),
                      (92, 94, 70)):
        cv.ellipse(526, 362, rx, ry, GLOW, a)
    for tx in (345, 440, 526, 615, 705):
        cv.line((526, 175), (tx, 545), 15, GLOW, 66)
    cv.rrect(500, 92, 552, 124, 8, C("#8fa3ad"))
    cv.circle(526, 152, 36, BULB)
    cv.ellipse_ring(526, 152, 36, 36, 5, C("#e8b93b"))
    cv.arc(526, 148, 11, 13, 0, 360, 4, C("#e08a1e"))

    # Little wall clock on the back panel: hands at 3:00.
    cv.circle(756, 186, 30, WHITE)
    cv.ellipse_ring(756, 186, 30, 30, 5, C("#5b7d8c"))
    cv.line((756, 186), (756, 166), 5, INK)
    cv.line((756, 186), (774, 186), 5, INK)
    cv.circle(756, 186, 4, INK)

    # --- Top shelf: everyone asleep -------------------------------------
    # Pickle jar
    cv.rrect(268, 252, 336, 352, 14, C("#bfe3d8"))
    cv.rrect(262, 236, 342, 258, 8, C("#3d8f36"))
    for px in (288, 312):
        cv.ellipse(px, 306, 13, 36, C("#57a047"))
    closed_eyes(cv, 302, 292, gap=15, r=8)
    zzz(cv, 330, 196, 26)
    zzz(cv, 366, 168, 18)
    # Ketchup bottle
    cv.rrect(392, 262, 442, 352, 16, C("#d93a2b"))
    cv.poly([(398, 266), (436, 266), (426, 226), (408, 226)], C("#d93a2b"))
    cv.rrect(404, 208, 430, 228, 5, WHITE)
    cv.rrect(400, 292, 434, 330, 6, C("#fff3d6"))
    closed_eyes(cv, 417, 306, gap=11, r=7)
    # Jam jar
    cv.rrect(486, 272, 560, 352, 14, C("#8e3a7a"))
    cv.rrect(480, 254, 566, 276, 8, C("#e8b93b"))
    closed_eyes(cv, 523, 306, gap=15, r=8)
    cv.arc(523, 322, 10, 7, 20, 160, 4, INK)
    zzz(cv, 566, 216, 22)
    # Butter block on a dish
    cv.ellipse(656, 348, 62, 12, WHITE)
    cv.rrect(612, 298, 700, 346, 10, C("#ffe28a"))
    closed_eyes(cv, 656, 318, gap=14, r=8)
    # Egg carton with two sleepy eggs
    cv.poly([(716, 352), (800, 352), (790, 318), (726, 318)], C("#c9a876"))
    for ex in (742, 774):
        cv.ellipse(ex, 306, 17, 22, EGG)
        cv.arc(ex, 304, 6, 4, 15, 165, 3.5, INK)
    zzz(cv, 786, 246, 20)
    # Shelf board
    cv.rrect(226, 352, 826, 376, 8, SHELF)
    cv.line((226, 376), (826, 376), 5, SHELF_EDGE)

    # --- Hero shelf ------------------------------------------------------
    cv.rrect(216, 742, 836, 770, 8, SHELF)
    cv.line((216, 770), (836, 770), 5, SHELF_EDGE)
    cv.ellipse(505, 748, 305, 15, C("#7fa8a0"), 80)    # soft shadow
    # Plate + striped cracker towel
    cv.ellipse(505, 726, 292, 46, C("#dceef7"))
    cv.ellipse_ring(505, 726, 292, 46, 6, C("#8fc3dd"))
    cv.poly([(268, 726), (742, 726), (700, 688), (312, 688)], C("#f3d9a4"))
    for i, sx in enumerate(range(330, 700, 62)):
        if i % 2 == 0:
            cv.poly([(sx, 724), (sx + 30, 724), (sx + 18, 690), (sx - 8, 690)],
                    C("#e86a5a"), 200)

    # Egg attendant with a lettuce-leaf fan (left)
    cv.line((268, 648), (330, 566), 13, INK)          # fanning arm
    cv.poly([(322, 576), (268, 486), (330, 430), (408, 462), (420, 540),
             (368, 592)], LETTUCE)
    for lx, ly in ((286, 462), (330, 434), (384, 448), (416, 500), (404, 556)):
        cv.circle(lx, ly, 26, LETTUCE)
    cv.polyline([(340, 566), (352, 470)], 5, LETTUCE_DARK)
    cv.polyline([(346, 520), (306, 486)], 4, LETTUCE_DARK)
    cv.polyline([(350, 508), (392, 486)], 4, LETTUCE_DARK)
    cv.ellipse(252, 636, 60, 76, EGG)
    cv.ellipse_ring(252, 636, 60, 76, 5, C("#cbbfa5"))
    cv.circle(272, 618, 7, INK)                        # eyes on the cheese
    cv.circle(298, 622, 7, INK)
    cv.arc(284, 640, 12, 9, 25, 155, 5, INK)           # proud smile
    cv.ellipse(240, 646, 13, 8, PINK, 170)
    cv.line((214, 676), (178, 716), 12, INK)           # other arm
    cv.line((232, 708), (224, 742), 12, INK)           # legs
    cv.line((272, 708), (282, 742), 12, INK)
    cv.ellipse(220, 746, 17, 8, INK)
    cv.ellipse(288, 746, 17, 8, INK)

    # Cheese wedge sunbathing (centre).
    body = [(316, 652), (420, 566), (560, 506), (648, 492), (672, 560),
            (668, 668), (560, 700), (400, 698), (330, 682)]
    cv.poly(body, CHEESE)
    cv.polyline(body, 6, CHEESE_DARK, close=True)
    # Rind along the tall edge
    cv.poly([(648, 492), (672, 560), (668, 668), (636, 676), (638, 560),
             (622, 500)], RIND)
    # Holes
    for hx, hy, hr in ((420, 640, 20), (560, 640, 15), (380, 600, 12),
                       (600, 560, 12)):
        cv.circle(hx, hy, hr, CHEESE_DARK, 190)
        cv.arc(hx, hy, hr, hr, 200, 330, 4, C("#c9821a"))
    # Near arm resting on its belly
    cv.polyline([(470, 656), (540, 682), (596, 664)], 14, INK)
    cv.circle(600, 662, 12, INK)
    # Sunglasses + grin + cheek
    cv.line((446, 566), (402, 596), 8, INK)            # strap to the tip
    sunglasses(cv, 512, 572, half_gap=38, lens_rx=34, lens_ry=25, tilt=-6)
    cv.arc(516, 612, 30, 20, 15, 165, 7, INK)
    cv.ellipse(448, 616, 17, 10, PINK, 180)
    # Crossed legs with shoes, stopping clear of the tomato
    cv.line((612, 680), (686, 652), 15, INK)
    cv.line((606, 698), (678, 700), 15, INK)
    cv.ellipse(694, 648, 20, 11, C("#33505f"))
    cv.ellipse(686, 702, 20, 11, C("#33505f"))
    # Sunscreen bottle on the towel by its tip
    cv.rrect(330, 668, 360, 714, 8, C("#fff3d6"))
    cv.rrect(338, 652, 352, 670, 4, C("#e86a5a"))
    cv.circle(345, 690, 9, C("#f0a832"))

    # Tomato sipping a drink (right)
    cv.circle(772, 636, 62, TOMATO)
    cv.ellipse_ring(772, 636, 62, 62, 5, TOMATO_DARK)
    cv.poly([(772, 566), (748, 592), (796, 592)], LETTUCE_DARK)
    cv.poly([(726, 584), (760, 588), (740, 606)], LETTUCE)
    cv.poly([(818, 584), (784, 588), (804, 606)], LETTUCE)
    cv.line((772, 574), (772, 552), 8, LETTUCE_DARK)
    sunglasses(cv, 772, 624, half_gap=27, lens_rx=24, lens_ry=18)
    cv.circle(772, 662, 8, INK)                        # sipping mouth
    cv.line((726, 676), (700, 716), 12, INK)           # arm to cup
    cv.poly([(676, 706), (716, 706), (708, 752), (684, 752)], C("#bfe8f7"))
    cv.line((696, 706), (764, 656), 7, C("#e86a5a"))   # straw
    cv.ellipse(696, 706, 20, 6, C("#8fc3dd"))
    cv.line((744, 694), (738, 744), 12, INK)           # dangling legs
    cv.line((798, 694), (806, 744), 12, INK)
    cv.ellipse(734, 750, 16, 8, INK)
    cv.ellipse(812, 750, 16, 8, INK)

    # --- Crisper drawer --------------------------------------------------
    cv.rrect(238, 792, 814, 924, 18, C("#a8d4cc"))
    cv.rrect(254, 808, 798, 908, 14, C("#c4e6dc"))
    for cx, cy in ((320, 884), (372, 862), (424, 888), (636, 866),
                   (688, 890), (738, 864)):            # greens inside
        cv.ellipse(cx, cy + 12, 34, 24, LETTUCE_DARK, 72)
    for cx in (500, 560):                              # carrot tips
        cv.poly([(cx - 16, 908), (cx + 16, 908), (cx, 848)], C("#f08a1d"), 200)
        cv.polyline([(cx, 848), (cx - 14, 822)], 6, LETTUCE_DARK, 200)
        cv.polyline([(cx, 848), (cx + 14, 822)], 6, LETTUCE_DARK, 200)
    cv.rrect(466, 812, 586, 830, 9, C("#7fa8a0"))      # handle

    # Cool rim of night around the interior edges.
    cv.rrect(178, 68, 874, 958, 26, C("#0a1428"), 0)   # no-op keeps order clear
    return cv


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    folder = os.path.dirname(out)
    if folder:
        os.makedirs(folder, exist_ok=True)
    rgb = draw().downsample()
    size = write_png(out, rgb)
    print(f"wrote {out}: {SIZE}x{SIZE}, {size} bytes")


if __name__ == "__main__":
    main()
