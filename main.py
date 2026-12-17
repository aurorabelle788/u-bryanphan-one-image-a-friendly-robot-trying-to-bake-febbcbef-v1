#!/usr/bin/env python3
"""A Friendly Robot Trying to Bake Bread.

A tiny, earnest kitchen robot, dusted in flour, proudly presents a
hilariously lopsided sourdough loaf.  Pure stdlib: the picture is drawn
with analytic shapes on a 2x supersampled buffer, box-downsampled for
anti-aliasing, and encoded as a PNG with zlib + struct.  Deterministic.
"""
import math
import os
import random
import struct
import zlib

S = 1024            # output size
SS = 2              # supersampling factor
W = S * SS          # working size
buf = bytearray(W * W * 3)


def C(hexstr):
    h = hexstr.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# palette -- warm kitchen, teal robot, golden loaf
INK = C('#4a2c20')        # warm dark brown outline
WALL_T = C('#ffe9c9')
WALL_B = C('#ffd9a6')
GLOW = C('#fff6df')
GLOW2 = C('#ffedc4')
FLOOR = C('#c97b4a')
FLOOR_D = C('#b06535')
WOOD = C('#a85f33')
TEAL = C('#2fb3a6')
TEAL_D = C('#1d8578')
TEAL_L = C('#7fe0d2')
FACE = C('#fff3dc')
CREAM = C('#fffaf0')
ORANGE = C('#ff9f43')
RED = C('#e8553e')
RED_D = C('#c73e2a')
PINK = C('#ffb3a0')
CRUST = C('#d98a3d')
CRUST_D = C('#b46524')
CRUST_L = C('#f2b25c')
CRUMB = C('#ffe3ae')
WHITE = C('#ffffff')
FLOUR = C('#fffdf6')


def span(y, x0, x1, col):
    """Fill horizontal span on working-buffer row y (working coords)."""
    if y < 0 or y >= W:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    n = x1 - x0 + 1
    buf[i:i + n * 3] = bytes(col) * n


def rect(x0, y0, x1, y1, col):
    for y in range(int(y0 * SS), int(y1 * SS) + 1):
        span(y, x0 * SS, x1 * SS, col)


def ellipse(cx, cy, rx, ry, col):
    y0 = int((cy - ry) * SS)
    y1 = int((cy + ry) * SS)
    for y in range(y0, y1 + 1):
        t = ((y / SS) - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(y, (cx - dx) * SS, (cx + dx) * SS, col)


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def polygon(pts, col):
    """Scanline polygon fill; pts in output coords."""
    ys = [p[1] for p in pts]
    y0 = int(min(ys) * SS)
    y1 = int(max(ys) * SS)
    n = len(pts)
    for y in range(y0, y1 + 1):
        fy = y / SS
        xs = []
        for i in range(n):
            x1, yy1 = pts[i]
            x2, yy2 = pts[(i + 1) % n]
            if (yy1 <= fy < yy2) or (yy2 <= fy < yy1):
                xs.append(x1 + (fy - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i] * SS, xs[i + 1] * SS, col)


def bez(p0, p1, p2, p3, steps=28):
    out = []
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] +
                    3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] +
                    3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out


def blob(segments, col):
    pts = []
    for seg in segments:
        pts.extend(bez(*seg)[:-1])
    polygon(pts, col)
    return pts


def capsule(x1, y1, x2, y2, r, col):
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L * r, dx / L * r
    polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
              (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col)
    circle(x1, y1, r, col)
    circle(x2, y2, r, col)


def polyline(pts, r, col):
    for a, b in zip(pts, pts[1:]):
        capsule(a[0], a[1], b[0], b[1], r, col)


def rrect(x0, y0, x1, y1, r, col):
    rect(x0 + r, y0, x1 - r, y1, col)
    rect(x0, y0 + r, x1, y1 - r, col)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, col)


def star(cx, cy, r, col):
    pts = []
    for i in range(8):
        ang = math.pi / 2 + i * math.pi / 4
        rad = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rad * math.cos(ang), cy - rad * math.sin(ang)))
    polygon(pts, col)


def in_poly(x, y, pts):
    inside = False
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


# ---------------------------------------------------------------- scene
def background():
    # warm wall gradient
    for y in range(W):
        t = y / W
        col = tuple(int(WALL_T[i] + (WALL_B[i] - WALL_T[i]) * t)
                    for i in range(3))
        span(y, 0, W - 1, col)
    # soft halo behind the hero (layered, posterised)
    circle(512, 500, 452, GLOW2)
    circle(512, 500, 408, GLOW)
    # faint wall tiles, upper area only
    tile = C('#f7cf9b')
    for gx in range(64, 1024, 128):
        rect(gx, 0, gx + 3, 300, tile)
    for gy in (96, 192, 288):
        rect(0, gy, 1024, gy + 3, tile)
    # bunting across the top
    cols = [RED, ORANGE, TEAL, C('#f6c453'), C('#ef7d9b')]
    for i in range(9):
        x = 30 + i * 112
        sag = 26 * math.sin(i / 8 * math.pi)
        polygon([(x, 6 + sag * 0.4), (x + 76, 6 + sag * 0.4 + 8),
                  (x + 38, 74 + sag)], cols[i % len(cols)])
    polyline([(0, 4), (256, 34), (512, 42), (768, 34), (1024, 4)], 3, INK)
    # window, top left
    rrect(52, 118, 252, 330, 26, INK)
    rrect(64, 130, 240, 318, 18, C('#bfe8f2'))
    circle(112, 182, 30, C('#ffd94d'))
    ellipse(180, 210, 52, 20, WHITE)
    ellipse(140, 252, 62, 18, WHITE)
    rect(146, 130, 158, 318, INK)
    rect(64, 216, 240, 228, INK)
    # shelf with jars, top right
    rect(772, 292, 984, 310, WOOD)
    rect(772, 292, 984, 298, C('#c47c47'))
    for jx, jc, jh in ((800, RED, 74), (866, TEAL, 96), (934, ORANGE, 64)):
        rrect(jx, 292 - jh, jx + 46, 292, 10, INK)
        rrect(jx + 5, 292 - jh + 5, jx + 41, 287, 8, jc)
        rect(jx + 8, 292 - jh - 12, jx + 38, 292 - jh + 2, WOOD)
    # counter / floor
    rect(0, 856, 1024, 1024, FLOOR)
    rect(0, 856, 1024, 874, C('#e09a5f'))
    rect(0, 874, 1024, 880, FLOOR_D)
    for gx in range(0, 1024, 170):
        rect(gx, 880, gx + 4, 1024, FLOOR_D)
    # soft shadow under robot
    ellipse(512, 936, 330, 40, C('#a85a2e'))
    ellipse(512, 932, 290, 34, C('#b06535'))


def robot_body():
    # stubby legs + shoes (below the loaf)
    capsule(452, 828, 446, 900, 26, TEAL_D)
    capsule(574, 828, 582, 900, 26, TEAL_D)
    ellipse(438, 918, 58, 26, INK)
    ellipse(438, 910, 54, 24, ORANGE)
    ellipse(590, 918, 58, 26, INK)
    ellipse(590, 910, 54, 24, ORANGE)
    rect(398, 884, 478, 898, CREAM)
    rect(550, 884, 630, 898, CREAM)
    # torso (mostly hidden behind loaf) with apron
    blob([((330, 560), (330, 470), (420, 452), (512, 452)),
          ((512, 452), (604, 452), (694, 470), (694, 560)),
          ((694, 560), (700, 760), (660, 852), (512, 856)),
          ((512, 856), (364, 852), (324, 760), (330, 560))], INK)
    blob([((342, 560), (342, 482), (426, 464), (512, 464)),
          ((512, 464), (598, 464), (682, 482), (682, 560)),
          ((682, 560), (688, 752), (650, 840), (512, 844)),
          ((512, 844), (374, 840), (336, 752), (342, 560))], TEAL)
    # red neckerchief peeking above the loaf
    polygon([(440, 478), (584, 478), (512, 574)], INK)
    polygon([(452, 486), (572, 486), (512, 560)], RED)
    circle(512, 492, 16, RED_D)
    # arms reaching out to grip the loaf (asymmetric: right droops lower)
    capsule(348, 566, 252, 648, 34, INK)
    capsule(348, 566, 252, 648, 26, TEAL)
    capsule(676, 566, 790, 724, 34, INK)
    capsule(676, 566, 790, 724, 26, TEAL)
    # flour handprint on the visible chest
    for hx, hy, hr in ((420, 516, 13), (402, 496, 7), (420, 490, 7),
                       (438, 496, 7)):
        circle(hx, hy, hr, FLOUR)


def loaf():
    # hilariously lopsided: one enormous dome rearing up on the left,
    # then the dough gives up and sags into a droopy tail on the right
    segs = [((232, 750), (176, 592), (262, 486), (408, 492)),
            ((408, 492), (512, 496), (560, 548), (636, 612)),
            ((636, 612), (748, 700), (830, 742), (822, 796)),
            ((822, 796), (812, 840), (700, 848), (560, 850)),
            ((560, 850), (400, 852), (282, 836), (250, 800)),
            ((250, 800), (236, 782), (234, 768), (232, 750))]
    pts = blob(segs, INK)
    # runaway bubble bump on the dome (inner crust covers its base)
    circle(330, 530, 48, INK)
    circle(330, 530, 40, CRUST)
    inner = [((248, 744), (194, 598), (274, 504), (408, 510)),
             ((408, 510), (502, 514), (550, 562), (624, 624)),
             ((624, 624), (736, 708), (812, 748), (804, 790)),
             ((804, 790), (794, 824), (692, 832), (558, 834)),
             ((558, 834), (404, 836), (296, 822), (266, 792)),
             ((266, 792), (254, 772), (250, 760), (248, 744))]
    blob(inner, CRUST)
    ellipse(318, 500, 18, 10, CRUST_L)
    # golden top highlight following the big dome
    blob([((282, 690), (252, 584), (322, 530), (420, 540)),
          ((420, 540), (500, 548), (548, 590), (600, 638)),
          ((600, 638), (510, 604), (400, 596), (338, 632)),
          ((338, 632), (306, 652), (288, 670), (282, 690))], CRUST_L)
    # toasted shading along the base
    blob([((268, 776), (420, 824), (640, 824), (768, 772)),
          ((768, 772), (740, 806), (620, 832), (420, 830)),
          ((420, 830), (330, 828), (284, 806), (268, 776))], CRUST_D)
    # three proud score slashes: tapered lenses of pale crumb
    for sx, sy, ln in ((330, 606, 124), (466, 646, 122), (592, 706, 104)):
        for dy, wid, col in ((7, 17, CRUST_D), (0, 13, CRUMB)):
            top, bot = [], []
            for i in range(17):
                t = i / 16
                x = sx + ln * t
                y = sy + 26 - 56 * t + dy
                w = wid * math.sin(math.pi * t) ** 0.7
                top.append((x + 0.42 * w, y - 0.91 * w))
                bot.append((x - 0.42 * w, y + 0.91 * w))
            polygon(top + bot[::-1], col)
    # flour dusting + toasted speckles (seeded, deterministic)
    rng = random.Random(20261217)
    loaf_pts = []
    for seg in inner:
        loaf_pts.extend(bez(*seg)[:-1])
    for _ in range(110):
        x = rng.uniform(240, 810)
        y = rng.uniform(510, 830)
        if in_poly(x, y, loaf_pts):
            r = rng.uniform(2, 4.5)
            circle(x, y, r, FLOUR if rng.random() < 0.4 else CRUST_D)
    for _ in range(11):  # soft flour patches, kept off the scores
        x = rng.uniform(290, 600)
        y = rng.uniform(525, 600)
        if in_poly(x, y, loaf_pts):
            ellipse(x, y, rng.uniform(9, 20), rng.uniform(4, 8),
                    C('#f7e3bb'))
    return pts


def mitts():
    # red checked oven mitts gripping both ends of the loaf
    for cx, cy, flip in ((230, 656, 1), (800, 740, -1)):
        circle(cx, cy, 62, INK)
        circle(cx, cy, 54, RED)
        ellipse(cx + 34 * flip, cy - 38, 26, 34, INK)   # thumb
        ellipse(cx + 34 * flip, cy - 38, 19, 27, RED)
        # checker pattern, clipped to the mitt circle
        for gy in range(int(cy - 54), int(cy + 54), 27):
            for gx in range(int(cx - 54), int(cx + 54), 27):
                if ((gx // 27) + (gy // 27)) % 2 == 0:
                    for yy in range(gy, gy + 27):
                        dx = math.sqrt(max(0, 50**2 - (yy - cy)**2))
                        span(yy * SS, max(gx, cx - dx) * SS,
                             min(gx + 26, cx + dx) * SS, RED_D)
        ellipse(cx - 16, cy - 22, 20, 12, C('#f2826b'))  # sheen


def head():
    # ear knobs
    for ex in (296, 728):
        circle(ex, 352, 40, INK)
        circle(ex, 352, 32, ORANGE)
        circle(ex, 352, 15, C('#e07f2e'))
    # head shell
    rrect(306, 168, 718, 512, 120, INK)
    rrect(318, 180, 706, 500, 110, TEAL)
    ellipse(512, 232, 150, 40, TEAL_L)          # enamel sheen
    # face screen
    rrect(352, 214, 672, 472, 92, INK)
    rrect(362, 224, 662, 462, 84, FACE)
    # raised proud brows
    polyline([(400, 298), (448, 278), (492, 292)], 9, INK)
    polyline([(534, 292), (578, 278), (626, 298)], 9, INK)
    # big earnest eyes, pupils glancing down at the loaf
    for ex in (446, 580):
        ellipse(ex, 352, 47, 58, INK)
        ellipse(ex, 352, 41, 52, WHITE)
        circle(ex + 4, 366, 25, INK)
        circle(ex + 4, 366, 25, C('#33302e'))
        circle(ex - 6, 354, 9, WHITE)
        circle(ex + 14, 378, 5, WHITE)
    # rosy cheeks + flour smudges
    ellipse(404, 424, 34, 20, PINK)
    ellipse(622, 424, 34, 20, PINK)
    ellipse(628, 402, 30, 13, FLOUR)
    ellipse(396, 446, 24, 10, FLOUR)
    circle(512, 398, 10, C('#f2a65a'))          # tiny nose light
    # open delighted grin
    blob([((462, 424), (486, 478), (540, 478), (564, 424)),
          ((564, 424), (536, 444), (490, 444), (462, 424))], INK)
    blob([((486, 452), (502, 470), (528, 470), (542, 452)),
          ((542, 452), (524, 442), (504, 442), (486, 452))], C('#ef7d9b'))
    # flour dust on the shell + a handprint
    rng = random.Random(7)
    for _ in range(60):
        x = rng.uniform(330, 700)
        y = rng.uniform(190, 500)
        if not (362 < x < 662 and 224 < y < 462):
            circle(x, y, rng.uniform(2, 6), FLOUR)
    # chef hat, slipping jauntily to one side
    for hx, hy, hr in ((404, 158, 62), (486, 122, 76), (568, 150, 60),
                       (448, 168, 58), (532, 170, 56)):
        circle(hx, hy, hr + 7, INK)
    for hx, hy, hr in ((404, 158, 62), (486, 122, 76), (568, 150, 60),
                       (448, 168, 58), (532, 170, 56)):
        circle(hx, hy, hr, WHITE)
    ellipse(446, 112, 40, 18, C('#f4f6f8'))     # hat shading
    polygon([(372, 196), (648, 176), (652, 232), (378, 252)], INK)
    polygon([(382, 202), (640, 183), (643, 226), (386, 244)], CREAM)
    for fx in range(420, 640, 44):              # hat band pleats
        polyline([(fx, 196 - (fx - 420) // 12), (fx + 4, 232 - (fx - 420) // 12)],
                 4, C('#e8dcc4'))
    ellipse(560, 196, 34, 12, FLOUR)            # flour on the hat band


def extras():
    # steam curls rising beside the head
    for sx, sy in ((268, 520), (764, 560)):
        pts = [(sx + 22 * math.sin(i / 9 * math.pi * 1.6), sy - i * 13)
               for i in range(10)]
        polyline(pts, 15, C('#a8c8c4'))
        polyline(pts, 10, C('#ffffff'))
    # sparkles of pride around the loaf
    for sx, sy, sr in ((176, 470, 26), (858, 430, 30), (884, 640, 22),
                       (150, 700, 20), (512, 96, 0)):
        if sr:
            star(sx, sy, sr, C('#f6c453'))
            star(sx, sy, sr * 0.45, WHITE)
    # tipped flour sack, bottom right
    blob([((846, 946), (838, 876), (884, 846), (928, 856)),
          ((928, 856), (968, 866), (972, 946), (946, 958)),
          ((946, 958), (900, 962), (852, 958), (846, 946))], INK)
    blob([((856, 940), (850, 884), (888, 858), (924, 866)),
          ((924, 866), (956, 876), (960, 940), (940, 948)),
          ((940, 948), (902, 952), (862, 950), (856, 940))], C('#e8c890'))
    ellipse(908, 866, 38, 14, FLOUR)
    rrect(880, 892, 936, 934, 8, CREAM)         # sack label
    capsule(908, 928, 908, 900, 3, C('#c98f3d'))  # wheat stalk
    for wy in (904, 914, 924):
        ellipse(898, wy, 9, 5, C('#e0aa4e'))
        ellipse(918, wy, 9, 5, C('#e0aa4e'))
    ellipse(852, 952, 62, 16, FLOUR)            # spilled flour
    # rolling pin, bottom left
    capsule(96, 936, 268, 912, 25, INK)
    capsule(96, 936, 268, 912, 19, C('#e0aa6e'))
    capsule(58, 942, 96, 936, 11, WOOD)
    capsule(268, 912, 306, 906, 11, WOOD)
    ellipse(210, 952, 74, 15, FLOUR)
    # scattered flour on the counter
    rng = random.Random(99)
    for _ in range(90):
        x = rng.uniform(40, 990)
        y = rng.uniform(886, 1000)
        if not (300 < x < 730 and y < 950):
            circle(x, y, rng.uniform(2, 5), FLOUR)


def downsample():
    """2x2 box average.  Each output row is computed with big-int lane
    arithmetic: bytes are expanded into 16-bit lanes (zero high byte),
    the four source rows added at once (lane sums <= 1020, so no carry
    between lanes), shifted, and masked back to bytes."""
    mask = int.from_bytes(b'\x00\xff' * (S * 3), 'big')
    out = bytearray(S * S * 3)
    stride = W * 3
    for y in range(S):
        total = 0
        for r in (2 * y, 2 * y + 1):
            row = bytes(buf[r * stride:(r + 1) * stride])
            for off in (0, 3):            # even / odd source pixels
                px = bytearray(S * 3)
                px[0::3] = row[off::6]
                px[1::3] = row[off + 1::6]
                px[2::3] = row[off + 2::6]
                lanes = bytearray(S * 6)
                lanes[1::2] = px
                total += int.from_bytes(lanes, 'big')
        avg = ((total >> 2) & mask).to_bytes(S * 6, 'big')
        out[y * S * 3:(y + 1) * S * 3] = avg[1::2]
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    stride = S * 3
    for y in range(S):
        raw.append(0)
        raw.extend(rgb[y * stride:(y + 1) * stride])

    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    png = (b'\x89PNG\r\n\x1a\n' +
           chunk(b'IHDR', struct.pack('>IIBBBBB', S, S, 8, 2, 0, 0, 0)) +
           chunk(b'IDAT', zlib.compress(bytes(raw), 9)) +
           chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(png)


def main():
    background()
    robot_body()
    loaf()
    mitts()
    head()
    extras()
    out = os.environ.get('OUTPUT', '/output/entry.png')
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    write_png(out, downsample())


if __name__ == '__main__':
    main()
