#!/usr/bin/env python3
"""The Cat Clearly Did Not Knock Over That Mug.

Procedurally draws one square picture: a wide-eyed orange tabby sitting
calmly beside a freshly tipped coffee mug, one coffee-wet paw still raised,
a trail of pawprints leading from the spill straight to the cat, and the
caption its face is making: "IT WAS LIKE THAT / WHEN I GOT HERE."

Standard library only. Writes /output/entry.png (1024x1024, < 1 MiB).
Rendered at 2x and box-downsampled for anti-aliased edges.
"""

import math
import os
import struct
import zlib

S = 2                 # supersample factor
W = H = 1024
CW = CH = W * S

# palette (r, g, b)
CREAM = (250, 238, 214)
WALL_TOP = (252, 231, 199)
WALL_BOT = (246, 205, 160)
WOOD = (196, 138, 86)
WOOD_D = (164, 108, 62)
WOOD_L = (216, 162, 108)
CAT = (240, 150, 66)
CAT_D = (205, 105, 38)
CAT_L = (252, 196, 130)
BELLY = (255, 240, 218)
PINK = (244, 150, 150)
NOSE = (214, 96, 104)
GREEN = (86, 160, 92)
INK = (58, 38, 28)
MUG = (198, 52, 52)
MUG_D = (158, 36, 40)
COFFEE = (92, 52, 30)
COFFEE_D = (66, 36, 20)
COFFEE_L = (140, 92, 56)
WHITE = (255, 252, 246)
BAND = (62, 40, 30)
SKY = (188, 224, 238)


class Canvas:
    def __init__(self):
        self.px = bytearray(CW * CH * 3)

    def _span(self, y, x0, x1, color, alpha):
        if y < 0 or y >= CH:
            return
        x0 = max(0, x0)
        x1 = min(CW - 1, x1)
        if x1 < x0:
            return
        base = (y * CW + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 255:
            self.px[base:base + n * 3] = bytes(color) * n
        else:
            a = alpha / 255.0
            ia = 1.0 - a
            r, g, b = color
            px = self.px
            for i in range(base, base + n * 3, 3):
                px[i] = int(r * a + px[i] * ia)
                px[i + 1] = int(g * a + px[i + 1] * ia)
                px[i + 2] = int(b * a + px[i + 2] * ia)

    def rect(self, x, y, w, h, color, alpha=255):
        x0, y0 = int(x * S), int(y * S)
        x1, y1 = int((x + w) * S) - 1, int((y + h) * S) - 1
        for yy in range(y0, y1 + 1):
            self._span(yy, x0, x1, color, alpha)

    def vgrad(self, y0, y1, top, bot):
        for yy in range(int(y0 * S), int(y1 * S)):
            t = (yy / S - y0) / max(1.0, y1 - y0)
            c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
            self._span(yy, 0, CW - 1, c, 255)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        y0, y1 = int((cy - ry) * S), int((cy + ry) * S)
        for yy in range(y0, y1 + 1):
            dy = (yy / S - cy) / ry
            if abs(dy) >= 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            self._span(yy, int((cx - dx) * S), int((cx + dx) * S), color, alpha)

    def polygon(self, pts, color, alpha=255):
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys) * S), int(max(ys) * S)
        n = len(pts)
        for yy in range(y0, y1 + 1):
            y = yy / S
            xs = []
            for i in range(n):
                x1, yy1 = pts[i]
                x2, yy2 = pts[(i + 1) % n]
                if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                    xs.append(x1 + (y - yy1) / (yy2 - yy1) * (x2 - x1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(yy, int(xs[i] * S), int(xs[i + 1] * S), color, alpha)

    def capsule(self, p1, p2, width, color, alpha=255):
        r = width / 2.0
        x0 = int((min(p1[0], p2[0]) - r) * S)
        x1 = int((max(p1[0], p2[0]) + r) * S)
        y0 = int((min(p1[1], p2[1]) - r) * S)
        y1 = int((max(p1[1], p2[1]) + r) * S)
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        length2 = dx * dx + dy * dy or 1.0
        for yy in range(y0, y1 + 1):
            y = yy / S
            run_start = None
            for xx in range(x0, x1 + 2):
                inside = False
                if xx <= x1:
                    x = xx / S
                    t = max(0.0, min(1.0, ((x - p1[0]) * dx + (y - p1[1]) * dy) / length2))
                    ddx = x - (p1[0] + t * dx)
                    ddy = y - (p1[1] + t * dy)
                    inside = ddx * ddx + ddy * ddy <= r * r
                if inside and run_start is None:
                    run_start = xx
                elif not inside and run_start is not None:
                    self._span(yy, run_start, xx - 1, color, alpha)
                    run_start = None

    def arc(self, cx, cy, radius, width, a0, a1, color, alpha=255):
        """Thick arc; angles in degrees, 0 = +x, growing clockwise (y down)."""
        r_out = radius + width / 2.0
        r_in = radius - width / 2.0
        x0, x1 = int((cx - r_out) * S), int((cx + r_out) * S)
        y0, y1 = int((cy - r_out) * S), int((cy + r_out) * S)
        for yy in range(y0, y1 + 1):
            y = yy / S - cy
            run_start = None
            for xx in range(x0, x1 + 2):
                inside = False
                if xx <= x1:
                    x = xx / S - cx
                    d = math.hypot(x, y)
                    if r_in <= d <= r_out:
                        ang = math.degrees(math.atan2(y, x)) % 360
                        inside = a0 <= ang <= a1 if a0 <= a1 else (ang >= a0 or ang <= a1)
                if inside and run_start is None:
                    run_start = xx
                elif not inside and run_start is not None:
                    self._span(yy, run_start, xx - 1, color, alpha)
                    run_start = None

    def downsample(self):
        out = bytearray(W * H * 3)
        px = self.px
        for y in range(H):
            row0 = (2 * y) * CW * 3
            row1 = (2 * y + 1) * CW * 3
            obase = y * W * 3
            for x in range(W):
                i0 = row0 + 6 * x
                i1 = row1 + 6 * x
                o = obase + 3 * x
                out[o] = (px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) >> 2
                out[o + 1] = (px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4]) >> 2
                out[o + 2] = (px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5]) >> 2
        return out


# --- tiny stroke font (uppercase), glyph box 0..0.62 wide, 0..1 tall ---
def _arc_pts(cx, cy, rx, ry, a0, a1, n=10):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
            for i in range(n + 1)]


GLYPHS = {
    "A": [[(0, 1), (0.31, 0), (0.62, 1)], [(0.15, 0.66), (0.47, 0.66)]],
    "C": [_arc_pts(0.34, 0.5, 0.3, 0.5, -55, -305)],
    "E": [[(0.56, 0), (0, 0), (0, 1), (0.56, 1)], [(0, 0.5), (0.46, 0.5)]],
    "G": [_arc_pts(0.34, 0.5, 0.3, 0.5, -55, -330),
          [(0.62, 0.58), (0.38, 0.58)], [(0.62, 0.58), (0.62, 0.92)]],
    "H": [[(0, 0), (0, 1)], [(0.62, 0), (0.62, 1)], [(0, 0.5), (0.62, 0.5)]],
    "I": [[(0.31, 0), (0.31, 1)], [(0.08, 0), (0.54, 0)], [(0.08, 1), (0.54, 1)]],
    "K": [[(0, 0), (0, 1)], [(0.58, 0), (0.02, 0.52)], [(0.18, 0.4), (0.6, 1)]],
    "L": [[(0, 0), (0, 1), (0.56, 1)]],
    "N": [[(0, 1), (0, 0), (0.62, 1), (0.62, 0)]],
    "O": [_arc_pts(0.31, 0.5, 0.31, 0.5, 0, 360, 16)],
    "R": [[(0, 1), (0, 0), (0.4, 0)], _arc_pts(0.4, 0.26, 0.22, 0.26, -90, 90),
          [(0.4, 0.52), (0, 0.52)], [(0.3, 0.52), (0.62, 1)]],
    "S": [[(0.56, 0.16), (0.4, 0.02), (0.16, 0.04), (0.04, 0.2), (0.1, 0.38),
           (0.34, 0.48), (0.54, 0.58), (0.58, 0.78), (0.42, 0.97), (0.16, 0.98),
           (0.02, 0.86)]],
    "T": [[(0, 0), (0.62, 0)], [(0.31, 0), (0.31, 1)]],
    "W": [[(0, 0), (0.14, 1), (0.31, 0.34), (0.48, 1), (0.62, 0)]],
    ".": [[(0.31, 0.94), (0.31, 1.0)]],
    " ": [],
}


def draw_text(cv, text, cx, y, height, color, width=6.0):
    adv = height * 0.82
    total = adv * len(text) - height * 0.2
    x = cx - total / 2.0
    for ch in text:
        for stroke in GLYPHS[ch]:
            pts = [(x + gx * height, y + gy * height) for gx, gy in stroke]
            for a, b in zip(pts, pts[1:]):
                cv.capsule(a, b, width, color)
        x += adv


def pawprint(cv, cx, cy, scale, color, alpha=255):
    cv.ellipse(cx, cy, 16 * scale, 12 * scale, color, alpha)
    for dx, dy in ((-18, -13), (-6, -19), (7, -19), (18, -12)):
        cv.ellipse(cx + dx * scale, cy + dy * scale, 6.5 * scale, 8 * scale,
                   color, alpha)


def draw_scene(cv):
    # room: wall, window, crooked fish picture, wooden table
    cv.vgrad(0, 620, WALL_TOP, WALL_BOT)
    cv.rect(70, 70, 240, 300, WHITE)                       # window frame
    cv.rect(88, 88, 204, 264, SKY)
    cv.ellipse(240, 150, 34, 34, (255, 214, 110))          # sun
    cv.ellipse(152, 324, 60, 24, (150, 196, 140))          # hill
    cv.ellipse(252, 332, 46, 19, (130, 184, 126))
    cv.rect(182, 88, 12, 264, WHITE)
    cv.rect(88, 210, 204, 12, WHITE)
    # crooked picture of a fish (the room felt it too)
    cv.polygon([(735, 96), (945, 128), (925, 268), (715, 236)], (120, 84, 52))
    cv.polygon([(752, 116), (928, 143), (912, 248), (736, 221)], CREAM)
    cv.ellipse(822, 182, 52, 26, (96, 168, 196))
    cv.polygon([(868, 182), (902, 158), (902, 206)], (96, 168, 196))
    cv.ellipse(794, 176, 7, 7, INK)

    cv.rect(0, 620, W, 280, WOOD)                          # tabletop
    for i, yy in enumerate(range(668, 900, 58)):
        cv.rect(0, yy, W, 5, WOOD_D, 160)
        for gx in range(40 + (i % 3) * 90, W, 260):
            cv.capsule((gx, yy + 26), (gx + 120, yy + 22), 4, WOOD_L, 110)
    cv.rect(0, 620, W, 10, WOOD_L)

    # soft shadows
    cv.ellipse(445, 868, 265, 42, (90, 55, 30), 90)
    cv.ellipse(790, 852, 190, 34, (90, 55, 30), 90)

    # coffee spill: puddle blob reaching from mug toward the cat
    for cx, cy, rx, ry in ((800, 838, 165, 40), (690, 852, 120, 32),
                            (600, 840, 80, 24), (905, 812, 70, 26)):
        cv.ellipse(cx, cy, rx, ry, COFFEE)
    cv.ellipse(760, 830, 90, 18, COFFEE_L, 150)            # sheen
    cv.capsule((660, 846), (770, 838), 7, COFFEE_L, 170)
    for cx, cy, r in ((560, 812, 9), (532, 848, 7), (618, 790, 6),
                      (952, 862, 8), (888, 772, 5)):
        cv.ellipse(cx, cy, r, r * 0.7, COFFEE)
    # wet pawprints stamped through the spill, heading for the cat
    pawprint(cv, 706, 864, 0.9, COFFEE_L, 215)
    pawprint(cv, 806, 852, 0.85, COFFEE_L, 200)
    pawprint(cv, 632, 886, 0.75, COFFEE_D, 210)

    # body
    cv.ellipse(440, 700, 205, 185, CAT)
    cv.ellipse(285, 790, 95, 85, CAT)                      # haunches
    cv.ellipse(595, 790, 95, 85, CAT)
    cv.ellipse(440, 740, 106, 132, BELLY)
    for sx, sy in ((268, 640), (258, 700), (612, 640), (622, 700)):
        cv.capsule((sx, sy), (sx + (26 if sx < 440 else -26), sy + 44), 15,
                   CAT_D, 190)
    # coffee splatter on the belly (more evidence)
    for cx, cy, r in ((492, 700, 8), (516, 728, 5), (470, 742, 4)):
        cv.ellipse(cx, cy, r, r, COFFEE, 220)

    # planted front leg + paw, and a second paw peeking out
    cv.capsule((348, 726), (342, 842), 56, CAT)

    # tail curled in front of the haunches, tip aimed at the spill
    cv.capsule((238, 812), (292, 872), 54, CAT)
    cv.capsule((292, 872), (452, 886), 54, CAT)
    cv.capsule((452, 886), (560, 870), 50, CAT)
    for x in (322, 398, 472, 528):
        cv.capsule((x, 852), (x + 8, 898), 13, CAT_D, 200)
    cv.ellipse(566, 868, 28, 22, CAT_L)
    # front paws resting on top of the tail, very casual
    cv.ellipse(342, 852, 46, 25, CAT_L)
    for dx in (-18, 0, 18):
        cv.capsule((342 + dx, 838), (342 + dx, 858), 5, CAT_D, 200)
    cv.ellipse(500, 862, 42, 23, CAT_L)
    for dx in (-16, 2, 20):
        cv.capsule((500 + dx, 848), (500 + dx, 868), 5, CAT_D, 200)

    # head
    cv.polygon([(292, 300), (318, 128), (428, 218)], CAT)  # ears
    cv.polygon([(588, 300), (562, 128), (452, 218)], CAT)
    cv.polygon([(322, 272), (336, 176), (402, 228)], PINK)
    cv.polygon([(558, 272), (544, 176), (478, 228)], PINK)
    cv.ellipse(440, 385, 198, 178, CAT)
    cv.ellipse(440, 470, 128, 92, BELLY)                   # muzzle
    for dx in (-52, 0, 52):                                # forehead stripes
        cv.capsule((440 + dx, 230), (440 + dx * 0.85, 264), 13, CAT_D, 210)
    for sx, sy, ex, ey in ((262, 400, 306, 414), (266, 452, 310, 452),
                           (618, 400, 574, 414), (614, 452, 570, 452)):
        cv.capsule((sx, sy), (ex, ey), 13, CAT_D, 180)     # cheek stripes

    # huge innocent eyes, pupils slid away from the mug
    for ex in (362, 518):
        cv.ellipse(ex, 378, 54, 64, WHITE)
        cv.ellipse(ex - 14, 362, 32, 40, GREEN)
        cv.ellipse(ex - 16, 360, 17, 26, INK)
        cv.ellipse(ex - 24, 346, 9, 11, WHITE)
        cv.ellipse(ex - 4, 378, 5, 6, WHITE)
        cv.arc(ex, 378, 57, 5, 195, 345, INK, 160)         # upper eyelid
    # short raised brow ticks (surprise, not a second pair of eyes)
    cv.capsule((318, 296), (366, 282), 10, CAT_D)
    cv.capsule((562, 296), (514, 282), 10, CAT_D)
    cv.ellipse(318, 462, 30, 17, PINK, 110)                # blush
    cv.ellipse(562, 462, 30, 17, PINK, 110)

    # nose + deadpan mouth + one tiny fang
    cv.polygon([(416, 448), (464, 448), (440, 476)], NOSE)
    cv.capsule((440, 476), (440, 492), 6, INK)
    cv.arc(418, 488, 22, 6, 20, 160, INK)
    cv.arc(462, 488, 22, 6, 20, 160, INK)
    cv.polygon([(452, 506), (468, 506), (460, 528)], WHITE)
    # whiskers; one carries a coffee droplet
    for sx, sy, ex, ey in ((350, 462, 196, 430), (348, 488, 200, 492),
                           (354, 512, 226, 552), (530, 462, 606, 442),
                           (532, 488, 600, 490), (526, 512, 588, 536)):
        cv.capsule((sx, sy), (ex, ey), 5, (120, 84, 60), 220)
    cv.ellipse(598, 446, 6, 9, COFFEE)

    # raised paw in front of everything, still dripping beside the mug:
    # the arm is outlined so it reads against head, body and wall alike
    cv.capsule((538, 652), (628, 552), 68, CAT_D)
    cv.capsule((538, 652), (628, 552), 56, CAT)
    cv.ellipse(640, 536, 46, 42, CAT_L)
    for dx, dy in ((-32, -27), (-11, -38), (12, -38), (32, -25)):
        cv.ellipse(640 + dx, 536 + dy, 14, 17, CAT_L)
    cv.ellipse(640, 545, 18, 14, PINK)                     # paw pad
    for dx, dy in ((-27, -21), (0, -30), (27, -21)):
        cv.ellipse(640 + dx, 536 + dy, 7, 9, PINK)
    cv.ellipse(648, 592, 6, 11, COFFEE)                    # drip
    cv.ellipse(648, 628, 4, 7, COFFEE, 200)
    cv.ellipse(618, 582, 5, 5, COFFEE, 220)                # splatter

    # tipped mug on its side, opening toward the viewer-right
    cv.arc(786, 706, 50, 19, 180, 360, MUG_D)              # handle, attached
    cv.polygon([(716, 700), (856, 724), (846, 842), (706, 816)], MUG)
    cv.ellipse(711, 758, 28, 59, MUG_D)                    # base
    cv.ellipse(711, 758, 17, 43, (186, 62, 62))
    pawprint(cv, 778, 782, 1.15, CREAM, 235)               # mug logo
    cv.ellipse(850, 783, 44, 63, CREAM)                    # rim
    cv.ellipse(850, 783, 34, 52, COFFEE_D)                 # coffee inside
    cv.ellipse(840, 759, 14, 22, COFFEE_L, 200)
    cv.polygon([(854, 818), (886, 842), (864, 858), (840, 834)], COFFEE)

    # steam curls over the fresh spill (solid pale ribbons, no alpha beads)
    for base_x in (756, 848):
        pts = [(base_x + 15 * math.sin(i / 2.0), 692 - i * 12) for i in range(9)]
        for a, b in zip(pts, pts[1:]):
            cv.capsule(a, b, 11, (249, 241, 229))
    # a spoon and coffee beans flung across the table
    cv.capsule((918, 880), (972, 862), 9, (196, 200, 206))
    cv.ellipse(908, 884, 20, 12, (214, 218, 224))
    for bx, by in ((664, 812), (934, 796), (596, 862)):
        cv.ellipse(bx, by, 10, 7, COFFEE_D)
        cv.capsule((bx - 7, by), (bx + 7, by), 3, COFFEE_L)

    # caption band: the alibi
    cv.rect(0, 900, W, 124, BAND)
    cv.rect(0, 900, W, 6, MUG)
    pawprint(cv, 92, 968, 1.15, CREAM, 190)
    pawprint(cv, 932, 968, 1.15, CREAM, 190)
    draw_text(cv, "IT WAS LIKE THAT", 512, 918, 40, CREAM, 6.5)
    draw_text(cv, "WHEN I GOT HERE.", 512, 966, 40, CREAM, 6.5)


def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    cv = Canvas()
    draw_scene(cv)
    rgb = cv.downsample()
    try:
        os.makedirs("/output", exist_ok=True)
        out = "/output/entry.png"
        size = write_png(out, rgb)
    except OSError:
        os.makedirs("output", exist_ok=True)
        out = "output/entry.png"
        size = write_png(out, rgb)
    print(f"wrote {out}: {W}x{H} PNG, {size} bytes")


if __name__ == "__main__":
    main()
