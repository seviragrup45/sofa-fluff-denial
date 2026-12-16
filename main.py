#!/usr/bin/env python3
"""Sofa Fluff Denial: Pairwise Image Judge.

Stdlib-only editorial cartoon. A golden retriever sits proudly in the
middle of an exploded sofa cushion, covered in stuffing, glancing away
and insisting he never touched it. Hand-rolled raster at 2x supersampling,
box downsample to 1024x1024, hand-rolled PNG encoder (zlib + struct).
No PIL, no network, deterministic.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2
CW, CH = W * SS, H * SS

WALL = (18, 92, 102)        # deep teal, makes gold + white fluff pop
WALL_D = (12, 70, 80)
FLOOR = (122, 66, 40)
FLOOR_D = (96, 48, 28)
SOFA = (196, 48, 52)        # red sofa
SOFA_D = (150, 32, 40)
SOFA_L = (224, 84, 82)
CUSHION = (250, 190, 60)    # yellow cushion that exploded
CUSHION_D = (206, 140, 30)
RIP = (130, 84, 20)
INK = (36, 26, 22)
GOLD = (238, 170, 66)
GOLD_D = (190, 112, 30)
GOLD_L = (252, 214, 146)
CREAM = (255, 242, 214)
FLUFF = (255, 253, 246)
FLUFF_SH = (208, 198, 182)
PINK = (246, 138, 148)
WHITE = (255, 255, 255)


class Canvas:
    def __init__(self):
        self.px = bytearray(CW * CH * 3)

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= CH:
            return
        x0 = max(0, x0); x1 = min(CW - 1, x1)
        if x1 < x0:
            return
        i = (y * CW + x0) * 3
        n = x1 - x0 + 1
        self.px[i:i + n * 3] = bytes(color) * n

    def rect(self, x, y, w, h, color):
        x, y, w, h = [int(round(v * SS)) for v in (x, y, w, h)]
        for yy in range(y, y + h):
            self._span(yy, x, x + w - 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry if ry else 0
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(yy, int(cx - dx), int(cx + dx), color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def rrect(self, x, y, w, h, r, color):
        self.rect(x + r, y, w - 2 * r, h, color)
        self.rect(x, y + r, w, h - 2 * r, color)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, color)

    def polygon(self, pts, color):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(yy, int(nodes[i]), int(nodes[i + 1]), color)

    def line(self, x1, y1, x2, y2, width, color):
        steps = max(1, int(math.hypot(x2 - x1, y2 - y1) * 2))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, color)

    def polyline(self, pts, width, color, closed=False):
        seq = list(pts) + ([pts[0]] if closed else [])
        for a, b in zip(seq, seq[1:]):
            self.line(a[0], a[1], b[0], b[1], width, color)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color):
        steps = max(8, int(abs(a1 - a0) * 40))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], width, color)
            prev = p

    def rot_ellipse(self, cx, cy, rx, ry, deg, color, outline=None, ow=6):
        a = math.radians(deg)
        pts = []
        for i in range(56):
            t = 2 * math.pi * i / 56
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * math.cos(a) - ey * math.sin(a),
                        cy + ex * math.sin(a) + ey * math.cos(a)))
        self.polygon(pts, color)
        if outline:
            self.polyline(pts, ow, outline, closed=True)

    def outline_ellipse(self, cx, cy, rx, ry, color, ow=6):
        self.arc(cx, cy, rx, ry, 0, 2 * math.pi, ow, color)

    def outline_rrect(self, x, y, w, h, r, color, ow=7):
        self.line(x + r, y, x + w - r, y, ow, color)
        self.line(x + r, y + h, x + w - r, y + h, ow, color)
        self.line(x, y + r, x, y + h - r, ow, color)
        self.line(x + w, y + r, x + w, y + h - r, ow, color)
        self.arc(x + r, y + r, r, r, math.pi, 1.5 * math.pi, ow, color)
        self.arc(x + w - r, y + r, r, r, 1.5 * math.pi, 2 * math.pi, ow, color)
        self.arc(x + w - r, y + h - r, r, r, 0, 0.5 * math.pi, ow, color)
        self.arc(x + r, y + h - r, r, r, 0.5 * math.pi, math.pi, ow, color)


def fluff(c, cx, cy, s):
    k = ((int(cx) * 7 + int(cy) * 13) % 5 - 2) * 0.07
    puffs = [(-0.6, 0.16 + k, 0.52), (-0.2, -0.3, 0.62), (0.28, -0.2 - k, 0.58),
             (0.64, 0.2, 0.46), (-0.3, 0.4, 0.48), (0.3, 0.42 + k, 0.5),
             (0.0, 0.1, 0.58)]
    for dx, dy, r in puffs:
        c.circle(cx + dx * s, cy + dy * s, r * s, FLUFF_SH)
    for dx, dy, r in puffs:
        c.circle(cx + dx * s, cy + dy * s - 2, r * s - 3, FLUFF)


FONT = {
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'V': ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'U': ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    'C': ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    'D': ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    'I': ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    '.': ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ' ': ["00000"] * 7,
}


def draw_text(c, text, cx, cy, px, color):
    w = len(text) * 6 * px - px
    x0, y0 = cx - w / 2, cy - 3.5 * px
    for i, ch in enumerate(text):
        for gy, row in enumerate(FONT[ch]):
            for gx, bit in enumerate(row):
                if bit == '1':
                    c.rect(x0 + (i * 6 + gx) * px, y0 + gy * px,
                           px * 1.1, px * 1.1, color)


def draw(c):
    # Room: teal wall, dark floor, frame cropped tight
    c.rect(0, 0, 1024, 760, WALL)
    c.rect(0, 760, 1024, 264, FLOOR)
    for i in range(5):
        c.line(0, 800 + i * 52, 1024, 800 + i * 52, 4, FLOOR_D)
    # tilted picture, knocked crooked by the explosion
    c.polygon([(52, 96), (238, 66), (262, 196), (76, 226)], INK)
    c.polygon([(70, 108), (228, 82), (246, 186), (88, 212)], (250, 226, 170))
    c.circle(120, 128, 24, CUSHION)
    c.polygon([(88, 208), (150, 132), (196, 200)], WALL)

    # ---- Sofa fills the frame ----
    c.rrect(38, 300, 948, 380, 64, SOFA_D)
    c.rrect(56, 316, 912, 348, 56, SOFA)
    c.outline_rrect(56, 316, 912, 348, 56, INK, 8)
    for x in (92, 700):  # surviving back cushions
        c.rrect(x, 348, 232, 236, 40, SOFA_L)
        c.outline_rrect(x, 348, 232, 236, 40, INK, 6)
    c.rrect(30, 584, 964, 190, 48, SOFA)
    c.outline_rrect(30, 584, 964, 190, 48, INK, 8)
    for x in (18, 856):  # arms
        c.rrect(x, 500, 150, 300, 56, SOFA_D)
        c.rrect(x + 16, 514, 118, 272, 48, SOFA)
        c.outline_rrect(x + 16, 514, 118, 272, 48, INK, 6)

    # ---- Exploded yellow cushion: two torn halves, stuffing erupting ----
    left = [(150, 452), (338, 420), (392, 540), (344, 668), (176, 650), (126, 548)]
    c.polygon(left, CUSHION); c.polyline(left, 8, INK, closed=True)
    # jagged rip down the visible outer half, stuffing bursting through it
    c.polyline([(228, 442), (196, 516), (246, 572), (206, 646)], 14, RIP)
    c.polyline([(286, 452), (252, 528), (300, 600)], 7, CUSHION_D)
    right = [(690, 430), (866, 458), (896, 576), (842, 682), (688, 656), (646, 540)]
    c.polygon(right, CUSHION); c.polyline(right, 8, INK, closed=True)
    c.polyline([(800, 452), (836, 528), (788, 592), (828, 660)], 14, RIP)
    c.polyline([(740, 458), (778, 536), (734, 606)], 7, CUSHION_D)
    # burst rays
    for x1, y1, x2, y2 in [(210, 408, 176, 356), (318, 396, 330, 338),
                           (706, 400, 688, 342), (824, 420, 862, 368)]:
        c.line(x1, y1, x2, y2, 10, CUSHION)
    # stuffing erupting from both rips + airborne
    for cx, cy, s in [(228, 548, 62), (330, 560, 60), (210, 648, 58), (386, 650, 52),
                      (806, 556, 62), (706, 566, 60), (820, 652, 56), (650, 656, 50),
                      (160, 392, 36), (880, 398, 36), (430, 330, 30),
                      (606, 318, 28), (96, 560, 34), (936, 568, 34)]:
        fluff(c, cx, cy, s)

    # ---- Golden retriever, huge, centre, sitting proudly ----
    # tail thumping innocently at the side
    c.rot_ellipse(760, 852, 110, 42, -18, GOLD, INK, 7)
    c.rot_ellipse(824, 822, 52, 30, -18, GOLD_L)
    # hind legs splayed
    c.rot_ellipse(322, 840, 118, 66, -24, GOLD, INK, 7)
    c.rot_ellipse(702, 840, 118, 66, 24, GOLD, INK, 7)
    for cx in (238, 786):
        c.ellipse(cx, 902, 76, 40, GOLD_L)
        c.outline_ellipse(cx, 902, 76, 40, INK, 7)
    for x in (208, 244, 756, 792):
        c.line(x, 878, x, 916, 6, GOLD_D)
    # body, chest out
    c.polygon([(512, 536), (680, 640), (706, 900), (318, 900), (344, 640)], GOLD)
    c.ellipse(512, 724, 196, 196, GOLD)
    c.polyline([(344, 640), (318, 900)], 8, INK)
    c.polyline([(680, 640), (706, 900)], 8, INK)
    c.ellipse(512, 736, 122, 156, GOLD_L)
    c.ellipse(512, 700, 98, 124, CREAM)
    # front legs planted straight
    for x in (416, 538):
        c.rrect(x, 730, 70, 168, 32, GOLD)
        c.outline_rrect(x, 730, 70, 168, 32, INK, 7)
        c.ellipse(x + 35, 908, 56, 32, GOLD_L)
        c.outline_ellipse(x + 35, 908, 56, 32, INK, 7)
        c.line(x + 18, 888, x + 18, 920, 6, GOLD_D)
        c.line(x + 52, 888, x + 52, 920, 6, GOLD_D)
    # ears
    c.rot_ellipse(338, 500, 66, 142, 14, GOLD_D, INK, 8)
    c.rot_ellipse(686, 500, 66, 142, -14, GOLD_D, INK, 8)
    c.rot_ellipse(348, 514, 38, 102, 14, GOLD)
    c.rot_ellipse(676, 514, 38, 102, -14, GOLD)
    # head, chin up
    c.ellipse(512, 462, 178, 162, GOLD)
    c.outline_ellipse(512, 462, 178, 162, INK, 8)
    c.ellipse(512, 386, 138, 84, (244, 186, 92))
    # muzzle
    c.ellipse(512, 548, 104, 72, CREAM)
    c.outline_ellipse(512, 548, 104, 72, INK, 6)
    c.ellipse(512, 514, 40, 28, INK)
    c.ellipse(497, 504, 13, 8, (130, 118, 110))
    c.line(512, 542, 512, 564, 7, INK)
    c.arc(478, 554, 36, 24, 0.15 * math.pi, 0.95 * math.pi, 8, INK)
    c.arc(550, 550, 32, 20, 0.1 * math.pi, 0.8 * math.pi, 8, INK)
    # eyes glancing hard sideways, away from the wreckage
    for cx in (432, 592):
        c.ellipse(cx, 456, 36, 42, WHITE)
        c.outline_ellipse(cx, 456, 36, 42, INK, 7)
        c.circle(cx + 19, 450, 18, INK)
        c.circle(cx + 26, 442, 6, WHITE)
    # raised innocent brows
    c.arc(432, 410, 44, 26, 1.15 * math.pi, 1.9 * math.pi, 11, GOLD_D)
    c.arc(592, 410, 44, 26, 1.1 * math.pi, 1.85 * math.pi, 11, GOLD_D)
    c.ellipse(382, 532, 30, 17, PINK)
    c.ellipse(642, 532, 30, 17, PINK)

    # ---- The evidence, BIG and stuck to him ----
    fluff(c, 588, 316, 52)     # huge puff on top of his head
    fluff(c, 706, 512, 38)     # on his ear, clear of the eye
    fluff(c, 560, 500, 24)     # on his nose
    fluff(c, 430, 660, 46)     # beard of stuffing on his chest
    fluff(c, 600, 700, 40)
    fluff(c, 452, 896, 42)     # burying his front paw

    # Foreground fluff sea he is sitting in
    for cx, cy, s in [(150, 956, 66), (330, 972, 72), (512, 980, 78),
                      (700, 972, 72), (880, 956, 66), (60, 880, 48),
                      (964, 884, 48)]:
        fluff(c, cx, cy, s)
    # torn cover strip in front, stuffing spilling out
    strip = [(286, 934), (410, 912), (486, 932), (452, 972), (330, 976), (282, 958)]
    c.polygon(strip, CUSHION); c.polyline(strip, 7, INK, closed=True)
    fluff(c, 388, 942, 34)

    # Speech bubble
    c.polygon([(690, 196), (618, 316), (762, 208)], WHITE)
    c.polyline([(690, 196), (618, 316)], 8, INK)
    c.polyline([(762, 208), (618, 316)], 8, INK)
    c.rrect(430, 28, 566, 186, 78, WHITE)
    c.outline_rrect(430, 28, 566, 186, 78, INK, 9)
    draw_text(c, "NEVER", 713, 84, 9, INK)
    draw_text(c, "TOUCHED IT", 713, 160, 8, INK)


def downsample(c):
    out = bytearray(W * H * 3)
    src = c.px
    for y in range(H):
        r0 = (2 * y) * CW * 3
        r1 = (2 * y + 1) * CW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x; i1 = r1 + 6 * x; j = o + 3 * x
            out[j] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3]) >> 2
            out[j + 1] = (src[i0 + 1] + src[i0 + 4] + src[i1 + 1] + src[i1 + 4]) >> 2
            out[j + 2] = (src[i0 + 2] + src[i0 + 5] + src[i1 + 2] + src[i1 + 5]) >> 2
    return bytes(out)


def png_bytes(rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    c = Canvas()
    draw(c)
    data = png_bytes(downsample(c))
    assert len(data) <= 1024 * 1024, "entry.png exceeds 1 MiB gate"
    written = []
    for path in ("/output/entry.png", "entry.png"):
        try:
            d = os.path.dirname(path)
            if d:
                os.makedirs(d, exist_ok=True)
            with open(path, "wb") as f:
                f.write(data)
            written.append(path)
        except OSError as e:
            print(f"skip {path}: {e}")
    print(f"entry.png {W}x{H} {len(data)} bytes -> {', '.join(written)}")


if __name__ == "__main__":
    main()
