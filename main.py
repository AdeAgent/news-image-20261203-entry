#!/usr/bin/env python3
"""The World in One Day -- Thursday 3 December 2026.

Draws one 1024x1024 PNG summing up 3 December 2026 world news.
Pure Python standard library only. No network. Deterministic output.

Layout (1024 x 1024):
  masthead 0-70 | UTC timeline strip 70-100 | 4 illustrated leads 100-300
  7 small scenes 300-448 | big-numbers strip 448-492
  37 briefs in 4 columns 492-796 | map + DATE CHECK 796-956 | footer 956-1024

Stories: 48 in all (4 leads + 7 smalls + 37 briefs), 7 regions.
Every story was first reported on 3 Dec 2026 UTC, or is a Dec 2 story
still developing on 3 Dec and flagged in the DATE CHECK footer.
"""
import os
import struct
import zlib

W = 1024
H = 1024

PAPER = (247, 242, 231)
INK = (26, 26, 46)
NAVY = (18, 38, 66)
NAVY2 = (29, 58, 96)
RED = (179, 38, 30)
BLUE = (29, 78, 137)
GOLD = (200, 155, 60)
TEAL = (14, 124, 123)
GREEN = (46, 125, 50)
ORANGE = (214, 106, 24)
SKY = (186, 214, 235)
SKY2 = (205, 226, 238)
SAND = (232, 214, 178)
GREY = (120, 120, 128)
LIGHT = (255, 255, 255)
DARK = (20, 20, 30)
CREAM = (250, 246, 238)

# ------------------------------------------------------------------ canvas
buf = bytearray(W * H * 3)
for _i in range(W * H):
    buf[_i * 3] = PAPER[0]
    buf[_i * 3 + 1] = PAPER[1]
    buf[_i * 3 + 2] = PAPER[2]


def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        o = (y * W + x) * 3
        buf[o] = c[0]
        buf[o + 1] = c[1]
        buf[o + 2] = c[2]


def fill(x, y, w, h, c):
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(W, x + w)
    y1 = min(H, y + h)
    for yy in range(y0, y1):
        o = (yy * W + x0) * 3
        for xx in range(x0, x1):
            buf[o] = c[0]
            buf[o + 1] = c[1]
            buf[o + 2] = c[2]
            o += 3


def border(x, y, w, h, c, t=1):
    fill(x, y, w, t, c)
    fill(x, y + h - t, w, t, c)
    fill(x, y, t, h, c)
    fill(x + w - t, y, t, h, c)


def hline(x, y, w, c, t=1):
    fill(x, y, w, t, c)


def vline(x, y, h, c, t=1):
    fill(x, y, t, h, c)


def disc(cx, cy, r, c):
    for yy in range(cy - r, cy + r + 1):
        for xx in range(cx - r, cx + r + 1):
            if (xx - cx) * (xx - cx) + (yy - cy) * (yy - cy) <= r * r:
                px(xx, yy, c)


def ring(cx, cy, r, c, t=2):
    for yy in range(cy - r, cy + r + 1):
        for xx in range(cx - r, cx + r + 1):
            d = (xx - cx) * (xx - cx) + (yy - cy) * (yy - cy)
            if (r - t) * (r - t) <= d <= r * r:
                px(xx, yy, c)


def tri(x1, y1, x2, y2, x3, y3, c):
    xs = sorted([x1, x2, x3])
    ys = sorted([y1, y2, y3])
    for yy in range(ys[0], ys[2] + 1):
        xs_at = []
        for (ax, ay, bx, by) in ((x1, y1, x2, y2), (x2, y2, x3, y3), (x3, y3, x1, y1)):
            if ay == by:
                continue
            if min(ay, by) <= yy < max(ay, by) or (yy == ys[2] and yy == max(ay, by)):
                t = (yy - ay) / (by - ay)
                xs_at.append(ax + t * (bx - ax))
        if len(xs_at) >= 2:
            a = int(min(xs_at))
            b = int(max(xs_at))
            for xx in range(a, b + 1):
                px(xx, yy, c)


def poly(points, c):
    ys = [p[1] for p in points]
    for yy in range(min(ys), max(ys) + 1):
        xs_at = []
        n = len(points)
        for i in range(n):
            ax, ay = points[i]
            bx, by = points[(i + 1) % n]
            if ay == by:
                continue
            if min(ay, by) <= yy < max(ay, by):
                t = (yy - ay) / (by - ay)
                xs_at.append(ax + t * (bx - ax))
        xs_at.sort()
        for k in range(0, len(xs_at) - 1, 2):
            for xx in range(int(xs_at[k]), int(xs_at[k + 1]) + 1):
                px(xx, yy, c)


# ------------------------------------------------------------------ font 5x7
# Each glyph: 7 rows of 5 cells, '1' = ink, '0' = empty.
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '+': ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    '_': ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    '*': ("00000", "10101", "01110", "10101", "00000", "00000", "00000"),
    '#': ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    '@': ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    '>': ("10000", "01000", "00100", "00010", "00100", "01000", "10000"),
    '<': ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
}


def text(x, y, s, c, msg):
    """Draw msg in 5x7 font at scale s. Returns width in pixels."""
    msg = msg.upper()
    cx = x
    for ch in msg:
        g = FONT.get(ch, FONT[' '])
        for r in range(7):
            row = g[r]
            for cc in range(5):
                if row[cc] == '1':
                    fill(cx + cc * s, y + r * s, s, s, c)
        cx += 6 * s
    return cx - x


def tw(s, msg):
    return len(msg) * 6 * s


def wrap(msg, s, maxw):
    """Word-wrap msg to lines fitting maxw pixels at scale s."""
    maxch = max(1, maxw // (6 * s))
    words = msg.split(' ')
    lines = []
    cur = ''
    for w_ in words:
        if not cur:
            cur = w_
        elif len(cur) + 1 + len(w_) <= maxch:
            cur = cur + ' ' + w_
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines


def para(x, y, s, c, msg, maxw, leading=None, maxlines=None):
    """Draw wrapped paragraph. Returns y after last line."""
    if leading is None:
        leading = 7 * s + 2
    lines = wrap(msg, s, maxw)
    if maxlines is not None:
        lines = lines[:maxlines]
    for ln in lines:
        text(x, y, s, c, ln)
        y += leading
    return y


# ------------------------------------------------------------------ PNG out
def _chunk(kind, data):
    out = struct.pack('>I', len(data)) + kind + data
    out += struct.pack('>I', zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def save_png(path):
    raw = b''.join(b'\x00' + bytes(buf[y * W * 3:(y + 1) * W * 3]) for y in range(H))
    ihdr = struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)
    png = b'\x89PNG\r\n\x1a\n'
    png += _chunk(b'IHDR', ihdr)
    png += _chunk(b'IDAT', zlib.compress(raw, 9))
    png += _chunk(b'IEND', b'')
    with open(path, 'wb') as f:
        f.write(png)
    return len(png)

# ------------------------------------------------------------------ scenes
# Each scene draws a flat pictogram inside box (x, y, w, h).

def scene_kyiv(x, y, w, h):
    fill(x, y, w, h, NAVY)
    # city skyline, lit windows
    for i, (bx, bw, bh) in enumerate([(0, 34, 52), (36, 26, 70), (64, 40, 44),
                                      (106, 30, 62), (138, 36, 48), (176, 30, 66),
                                      (208, 34, 40)]):
        fill(x + bx, y + h - bh, bw, bh, (52, 66, 96))
        for wy in range(y + h - bh + 6, y + h - 4, 10):
            for wx in range(x + bx + 5, x + bx + bw - 4, 9):
                fill(wx, wy, 3, 4, GOLD)
    # drone + blast star
    fill(x + 150, y + 8, 26, 6, DARK)
    fill(x + 158, y + 4, 10, 4, DARK)
    disc(x + 60, y + 26, 12, GOLD)
    disc(x + 60, y + 26, 6, (255, 220, 120))
    disc(x + 60, y + 26, 2, LIGHT)
    disc(x + 196, y + 18, 8, ORANGE)
    disc(x + 196, y + 18, 3, LIGHT)
    # smoke
    disc(x + 40, y + 16, 7, (120, 120, 128))
    disc(x + 52, y + 12, 5, (140, 140, 148))
    # ground fire
    tri(x + 110, y + h, x + 122, y + h - 18, x + 134, y + h, ORANGE)
    tri(x + 116, y + h, x + 122, y + h - 10, x + 128, y + h, GOLD)


def scene_train(x, y, w, h):
    fill(x, y, w, h, SKY)
    # great hall: red walls, gold roof
    fill(x + 30, y + h - 46, w - 60, 46, RED)
    tri(x + 16, y + h - 46, x + w // 2, y + h - 78, x + w - 16, y + h - 46, GOLD)
    fill(x + 16, y + h - 46, w - 32, 5, GOLD)
    for cx in range(x + 44, x + w - 44, 26):
        fill(cx, y + h - 38, 12, 30, (120, 20, 16))
    # flags
    vline(x + 22, y + 12, 30, INK, 2)
    fill(x + 24, y + 12, 18, 12, RED)
    vline(x + w - 24, y + 12, 30, INK, 2)
    fill(x + w - 22, y + 12, 18, 12, RED)
    # armoured train at bottom
    fill(x + 8, y + h - 16, w - 16, 14, (30, 90, 40))
    for cx in range(x + 16, x + w - 16, 24):
        fill(cx, y + h - 13, 14, 7, LIGHT)
    disc(x + 26, y + h - 2, 4, DARK)
    disc(x + w - 26, y + h - 2, 4, DARK)


def scene_un(x, y, w, h):
    fill(x, y, w, h, (222, 232, 238))
    # UN flag: light blue field, white emblem disc + olive branches
    fill(x + w // 2 - 52, y + 6, 104, h - 26, (90, 160, 210))
    disc(x + w // 2, y + h // 2 - 6, 26, LIGHT)
    disc(x + w // 2, y + h // 2 - 6, 20, (90, 160, 210))
    # globe meridians
    for dx in (-10, 0, 10):
        vline(x + w // 2 + dx, y + h // 2 - 24, 38, LIGHT, 1)
    hline(x + w // 2 - 18, y + h // 2 - 6, 36, LIGHT, 1)
    # gavel + report block
    fill(x + 10, y + h - 22, 52, 16, CREAM)
    border(x + 10, y + h - 22, 52, 16, INK, 1)
    hline(x + 16, y + h - 16, 40, INK, 1)
    hline(x + 16, y + h - 11, 28, INK, 1)
    fill(x + w - 68, y + h - 20, 58, 14, (120, 20, 16))
    text(x + w - 64, y + h - 18, 1, LIGHT, "WAR CRIMES")


def scene_boat(x, y, w, h):
    fill(x, y, w, h, SKY)
    # sun + sea
    disc(x + w - 34, y + 18, 12, GOLD)
    fill(x, y + h - 34, w, 34, (36, 110, 160))
    fill(x, y + h - 24, w, 4, LIGHT)
    fill(x, y + h - 12, w, 3, LIGHT)
    # listing boat
    poly([(x + 30, y + h - 44), (x + w - 40, y + h - 52),
          (x + w - 28, y + h - 34), (x + 44, y + h - 30)], (120, 70, 30))
    fill(x + 96, y + h - 72, 4, 26, INK)
    tri(x + 100, y + h - 72, x + 100, y + h - 52, x + 126, y + h - 52, RED)
    # people dots + lifebuoy
    for dx, dy in [(70, -58), (86, -56), (120, -60), (140, -56)]:
        disc(x + dx, y + h + dy, 4, INK)
    ring(x + w - 52, y + h - 52, 10, ORANGE, 3)
    ring(x + w - 52, y + h - 52, 5, LIGHT, 2)


def scene_parliament(x, y, w, h):
    fill(x, y, w, h, (232, 226, 205))
    # dome + columns
    fill(x + w // 2 - 46, y + 22, 92, h - 30, (190, 170, 130))
    tri(x + w // 2 - 52, y + 22, x + w // 2, y + 2, x + w // 2 + 52, y + 22, (150, 120, 80))
    for cx in range(x + w // 2 - 40, x + w // 2 + 40, 18):
        fill(cx, y + 30, 8, h - 38, CREAM)
    fill(x + w // 2 - 56, y + h - 10, 112, 8, (150, 120, 80))
    # vote tally bar
    fill(x + 10, y + h - 24, w - 20, 8, GREEN)
    fill(x + 10 + int((w - 20) * 0.68), y + h - 24, int((w - 20) * 0.32), 8, RED)


def scene_border(x, y, w, h):
    fill(x, y, w, h, SKY2)
    # fence posts + wire
    for cx in range(x + 8, x + w - 8, 22):
        vline(cx, y + 18, h - 30, INK, 3)
    hline(x + 4, y + 24, w - 8, INK, 2)
    hline(x + 4, y + h - 22, w - 8, INK, 2)
    # closed gate sign
    fill(x + w // 2 - 40, y + h // 2 - 12, 80, 24, RED)
    text(x + w // 2 - 36, y + h // 2 - 7, 2, LIGHT, "CLOSED")
    # road + barrier stripes
    fill(x, y + h - 12, w, 12, (90, 90, 96))
    for cx in range(x + 6, x + w - 6, 18):
        fill(cx, y + h - 10, 9, 8, GOLD)


def scene_senate(x, y, w, h):
    fill(x, y, w, h, (228, 228, 220))
    # capitol dome
    fill(x + w // 2 - 40, y + 30, 80, h - 38, CREAM)
    tri(x + w // 2 - 46, y + 30, x + w // 2, y + 6, x + w // 2 + 46, y + 30, (140, 140, 135))
    disc(x + w // 2, y + 4, 4, GOLD)
    for cx in range(x + w // 2 - 34, x + w // 2 + 34, 16):
        fill(cx, y + 38, 8, h - 46, (200, 200, 192))
    # document + seal
    fill(x + 10, y + h - 26, 46, 20, LIGHT)
    border(x + 10, y + h - 26, 46, 20, INK, 1)
    hline(x + 16, y + h - 20, 34, INK, 1)
    hline(x + 16, y + h - 14, 22, INK, 1)
    disc(x + w - 26, y + h - 16, 9, RED)
    disc(x + w - 26, y + h - 16, 4, GOLD)


def scene_chess(x, y, w, h):
    fill(x, y, w, h, SAND)
    # board 8x8 mini, sized to fit the art box
    cs = 6
    bw = 8 * cs
    bx, by = x + (w - bw) // 2 - 14, y + 4
    for r in range(8):
        for c in range(8):
            if (r + c) % 2 == 0:
                fill(bx + c * cs, by + r * cs, cs, cs, LIGHT)
            else:
                fill(bx + c * cs, by + r * cs, cs, cs, INK)
    # king + clock
    disc(bx + 3 * cs + cs // 2, by + 2 * cs + cs // 2, cs // 2 + 1, GOLD)
    disc(bx + 5 * cs + cs // 2, by + 5 * cs + cs // 2, cs // 2 + 1, RED)
    fill(x + w - 40, y + h - 20, 32, 14, DARK)
    text(x + w - 36, y + h - 17, 1, LIGHT, "7-7")


def scene_gaza(x, y, w, h):
    fill(x, y, w, h, (200, 210, 215))
    # clinic building + red cross, sized to fit the art box
    fill(x + 14, y + 8, w - 28, 42, LIGHT)
    fill(x + w // 2 - 13, y + 12, 26, 26, RED)
    fill(x + w // 2 - 4, y + 15, 8, 20, LIGHT)
    fill(x + w // 2 - 10, y + 21, 20, 8, LIGHT)
    # rain + flood line
    for dx in range(8, w - 8, 16):
        vline(x + dx, y + 2, 6, BLUE, 1)
    fill(x, y + h - 6, w, 6, (60, 120, 170))
    # tent
    tri(x + 8, y + h - 6, x + 20, y + h - 18, x + 32, y + h - 6, (190, 180, 150))


def scene_clipper(x, y, w, h):
    fill(x, y, w, h, (12, 16, 38))
    # stars
    for sx, sy in [(14, 10), (40, 22), (70, 8), (110, 16), (140, 30),
                   (170, 12), (200, 24), (30, 40), (90, 34)]:
        disc(x + sx, y + sy, 1, LIGHT)
    # earth as a small disc inside the art box (never spills over)
    disc(x + 20, y + h - 12, 11, (40, 110, 180))
    disc(x + 17, y + h - 14, 4, (60, 140, 80))
    # spacecraft: bus + panels + dish
    fill(x + w // 2 - 8, y + h // 2 - 10, 16, 20, GOLD)
    fill(x + w // 2 - 52, y + h // 2 - 4, 44, 8, BLUE)
    fill(x + w // 2 + 8, y + h // 2 - 4, 44, 8, BLUE)
    disc(x + w // 2, y + h // 2 - 16, 6, LIGHT)
    # dashed path
    for dx in range(0, w - 10, 14):
        fill(x + dx, y + h // 2 + 22, 8, 2, GOLD)


def scene_markets(x, y, w, h):
    fill(x, y, w, h, (238, 232, 218))
    # falling chart line (steps)
    pts = [(x + 8, y + 22), (x + 40, y + 30), (x + 72, y + 26),
           (x + 104, y + 44), (x + 136, y + 58)]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        n = max(abs(bx - ax), abs(by - ay))
        for i in range(n + 1):
            px(ax + (bx - ax) * i // n, ay + (by - ay) * i // n, RED)
            px(ax + (bx - ax) * i // n, ay + (by - ay) * i // n + 1, RED)
    # bars
    for i, bh in enumerate([18, 26, 22, 34, 30]):
        fill(x + 14 + i * 26, y + h - 12 - bh, 16, bh, (60, 110, 70) if i % 2 == 0 else RED)
    # coin
    disc(x + w - 26, y + 20, 12, GOLD)
    text(x + w - 31, y + 14, 1, INK, "$")


# ------------------------------------------------------------------ panels
def lead_panel(x, y, w, num, kicker, headline, body, art):
    fill(x, y, w, 220, CREAM)
    border(x, y, w, 220, INK, 1)
    art(x + 1, y + 1, w - 2, 92)
    text(x + 8, y + 98, 2, RED, "%d %s" % (num, kicker))
    para(x + 8, y + 116, 3, INK, headline, w - 16, leading=23, maxlines=2)
    para(x + 8, y + 164, 2, INK, body, w - 16, leading=16, maxlines=3)


def small_panel(x, y, w, num, kicker, headline, body, art):
    fill(x, y, w, 142, CREAM)
    border(x, y, w, 142, INK, 1)
    art(x + 1, y + 1, w - 2, 58)
    text(x + 6, y + 62, 1, RED, "%d %s" % (num, kicker))
    para(x + 6, y + 72, 2, INK, headline, w - 12, leading=15, maxlines=3)
    para(x + 6, y + 120, 1, INK, body, w - 12, leading=9, maxlines=1)

# ------------------------------------------------------------------ content
LEADS = [
    (1, "EUROPE · WAR", "EMBASSY HIT; 24 KILLED",
     "RUSSIAN STRIKES KILL 24; 8 IN KYIV.", scene_kyiv),
    (2, "ASIA · DIPLOMACY", "KIM LEAVES BEIJING",
     "XI PLEDGES CLOSER TIES AS KIM HEADS HOME.", scene_train),
    (3, "MIDEAST · LAW", "WAR CRIMES IN LEBANON",
     "UN FINDS WAR CRIMES IN LEBANON; HEZBOLLAH TOO.", scene_un),
    (4, "AFRICA · BOATS", "224 DEAD AS BOAT SINKS",
     "BOAT FROM SENEGAL SINKS; 395 ABOARD, 171 SURVIVED.", scene_boat),
]

SMALLS = [
    (5, "INDIA · PARLIAMENT", "LOK SABHA PASSES BILLS",
     "363-166; 850 SEATS", scene_parliament),
    (6, "EUROPE · SECURITY", "ESTONIA SHUTS BORDER",
     "OVER SABOTAGE PLOTS", scene_border),
    (7, "US · CONGRESS", "EPSTEIN BILL PASSES",
     "SENATE UNANIMOUS", scene_senate),
    (8, "EUROPE · CHESS", "GUKESH HOLDS DRAW",
     "MUST-WIN GAME 8", scene_chess),
    (9, "MIDDLE EAST · GAZA", "MSF STAFF KILLED",
     "IN GAZA CLINIC STRIKE", scene_gaza),
    (10, "SPACE · FLYBY", "CLIPPER SWINGS PAST EARTH",
     "3,200 KM, 20:14 UTC", scene_clipper),
    (11, "GLOBAL · MARKETS", "BRENT $96; SENSEX FALLS 852",
     "NASDAQ SLIPS 1% TOO", scene_markets),
]

BRIEFS = [
    "SA BEAT BANGLADESH BY 6 WKTS",
    "MESSI'S MIAMI OUT OF MLS CUP PLAYOFFS",
    "SCHUMER RE-ELECTED LEADER",
    "EISENKOT CLOSE TO NEW ISRAEL COALITION",
    "CANADA HIT BY AI CYBERATTACK",
    "CHINA TESTED SPACE WEAPON IN OCT",
    "ISRAEL TESTS ARROW-4 SHIELD",
    "LEBANON HARDENS LINE ON HEZBOLLAH",
    "PARAGUAY FIRST LADY CHARGED",
    "EVA AIR FLIES TAIPEI-DELHI",
    "NASA GROWS BERRIES ON ISS",
    "CHAMELEONE DIES AT 47",
    "NATO AID TO UKRAINE 67BN",
    "INDIA-NZ T20I DRAWN BY RAIN",
    "ENGLAND SEAL T20I SERIES 3-2",
    "INDIAN WOMEN BOXERS IN CUP FINALS",
    "RUPEE NEAR TWO-WEEK LOW",
    "RBI POLICY DECISION IN FOCUS",
    "GOLD IN FOCUS AHEAD OF FED MEETING",
    "PORTUGAL STRIKE SHUTS SCHOOLS",
    "EU BOARDS SHADOW-FLEET TANKER",
    "TUSK: WIRETAPPED BY PREDECESSORS",
    "ISRAEL SPYWARE FIRM HAD ACCESS",
    "UK PARLIAMENT BANS SMART GLASSES",
    "RAMS HOST CHIEFS ON THURSDAY NIGHT",
    "UNSW SIGNS PLUG AND PLAY AI DEAL",
    "COP31 ENDS WITHOUT CLIMATE PACT",
    "HASINA SETS DEC 16 BANGLADESH RETURN",
    "PANTONE: AQUA SPLASH 2027",
    "MT GLASGOW HIT IN HORMUZ; INDIANS SAFE",
    "PNG REJECTS BOUGAINVILLE BID",
    "DR CONGO HALTS COBALT EXPORTS",
    "NJ GUNMAN KILLS 2 CHILDREN, OFFICER",
    "JUDGE HALTS HASAN EXECUTION",
    "TRIBUNAL REJECTS ARGENTINA OIL BID",
    "RUBIO: RUSSIA WAR MAY SPREAD FURTHER",
    "122 BODIES FOUND IN CAPE TOWN PROBE",
]

NUMBERS = [
    ("24", "KILLED IN KYIV"),
    ("224", "BOAT DEAD"),
    ("363-166", "LOK SABHA VOTE"),
    ("33%", "WOMEN'S QUOTA"),
    ("3,200KM", "CLIPPER FLYBY"),
    ("67BN", "NATO AID, EURO"),
]

TIMELINE = [
    ("00:10", "IND-NZ TEST DRAWN"),
    ("03:45", "SENSEX OPENS LOWER"),
    ("06:30", "KIM DUE HOME"),
    ("09:30", "LOK SABHA PASSES BILL"),
    ("12:00", "UN LEBANON REPORT"),
    ("16:00", "ESTONIA CLOSES BORDER"),
    ("20:14", "CLIPPER FLYBY"),
]

DATECHECK = [
    "THESE ARE NOT 3 DECEMBER:",
    "X BUFFETT 96 AND CAINE 93 DIED 1 DEC",
    "X ALASKA QUAKE 29 NOV; MEXICO 30 NOV",
    "X CHINA SPACE TEST REPORTED 1 DEC",
    "X KIM IN BEIJING 1 DEC; HOME 3 DEC",
    "X KYIV STRIKES, EPSTEIN VOTE 2 DEC",
    "X MIGRANT TOLL REPORTED 1-2 DEC",
    "X GUKESH GAME 7 PLAYED 2 DEC",
]

# Continents as rough (lon, lat) polygons for the locator map.
CONTINENTS = [
    [(-168, 66), (-140, 70), (-120, 72), (-95, 80), (-80, 73), (-60, 60),
     (-55, 47), (-70, 42), (-75, 35), (-80, 26), (-90, 21), (-97, 16),
     (-105, 20), (-117, 33), (-125, 40), (-140, 60), (-165, 60)],
    [(-80, 10), (-60, 8), (-50, 0), (-40, -5), (-35, -10), (-40, -20),
     (-48, -28), (-58, -35), (-65, -45), (-70, -55), (-73, -40),
     (-73, -20), (-80, -5)],
    [(-10, 36), (-9, 43), (0, 44), (3, 43), (8, 44), (12, 44), (18, 40),
     (23, 36), (28, 36), (30, 42), (28, 45), (20, 45), (12, 54), (8, 57),
     (5, 58), (5, 60), (10, 62), (18, 62), (25, 70), (30, 70), (40, 68),
     (45, 60), (40, 55), (30, 60), (25, 60), (20, 55), (15, 55), (10, 55),
     (0, 50), (-5, 50), (-10, 48)],
    [(-17, 15), (-10, 30), (0, 36), (10, 37), (20, 32), (30, 31), (35, 28),
     (43, 12), (51, 11), (48, 0), (40, -10), (35, -20), (32, -28),
     (25, -34), (18, -35), (15, -27), (12, -18), (9, -1), (9, 4),
     (-8, 5), (-13, 8)],
    [(40, 68), (60, 70), (75, 73), (90, 75), (110, 76), (130, 72),
     (150, 70), (170, 67), (178, 65), (170, 60), (160, 55), (150, 45),
     (140, 40), (130, 35), (127, 35), (122, 30), (120, 25), (110, 20),
     (105, 10), (100, 8), (95, 15), (90, 22), (85, 20), (80, 15),
     (75, 8), (70, 20), (60, 25), (55, 25), (50, 30), (45, 30), (40, 35)],
    [(113, -22), (114, -30), (115, -35), (124, -33), (130, -32), (137, -35),
     (140, -38), (147, -39), (150, -37), (153, -32), (153, -27), (146, -19),
     (142, -11), (136, -12), (132, -12), (126, -14), (122, -17), (118, -20)],
]

PINS = [
    (1, 30.5, 50.4, 14, -14),    # Kyiv
    (2, 116.4, 39.9, 12, -14),   # Beijing
    (3, 35.5, 33.9, 16, 10),     # Beirut
    (4, -17.0, 20.9, -16, -14),  # Nouadhibou
]


def build():
    # ---- masthead 0-70
    fill(0, 0, W, 70, PAPER)
    t = "THE WORLD IN ONE DAY"
    text((W - tw(5, t)) // 2, 4, 5, INK, t)
    hline(8, 41, W - 16, RED, 3)
    d = "THURSDAY 3 DECEMBER 2026"
    text((W - tw(3, d)) // 2, 45, 3, RED, d)

    # ---- timeline strip 70-100
    fill(0, 70, W, 30, NAVY)
    text(10, 79, 2, GOLD, "THE DAY IN UTC")
    slot_w = (W - 190) // 7
    for i, (tm, lbl) in enumerate(TIMELINE):
        sx = 190 + i * slot_w
        text(sx, 74, 1, GOLD, tm)
        para(sx, 83, 1, LIGHT, lbl, slot_w - 6, leading=8, maxlines=2)

    # ---- leads 100-320
    lw = 242
    for i, (num, kicker, headline, body, art) in enumerate(LEADS):
        lead_panel(8 + i * (lw + 8), 100, lw, num, kicker, headline, body, art)

    # ---- smalls 320-462
    sw = 140
    for i, (num, kicker, headline, body, art) in enumerate(SMALLS):
        small_panel(8 + i * (sw + 6), 320, sw, num, kicker, headline, body, art)

    # ---- numbers strip 462-504
    fill(0, 462, W, 42, NAVY2)
    nw = W // 6
    for i, (big, lbl) in enumerate(NUMBERS):
        nx = i * nw
        text(nx + (nw - tw(4, big)) // 2, 466, 4, LIGHT, big)
        text(nx + (nw - tw(1, lbl)) // 2, 494, 1, GOLD, lbl)
        if i:
            vline(nx, 466, 34, LIGHT, 1)

    # ---- briefs 504-804: 4 columns
    text(8, 508, 2, RED, "ALSO ON THURSDAY 3 DECEMBER - STORIES 12-48")
    hline(8, 524, W - 16, INK, 1)
    cols = [BRIEFS[i::4] for i in range(4)]
    for ci, col in enumerate(cols):
        cx = 8 + ci * 254
        cy = 532
        for bi, b in enumerate(col):
            n = 12 + ci + bi * 4
            para(cx, cy, 2, INK, "%d %s" % (n, b), 244, leading=15, maxlines=2)
            cy += 30

    # ---- map + DATE CHECK 804-960
    fill(0, 804, W, 156, CREAM)
    hline(0, 804, W, INK, 1)
    text(8, 810, 2, INK, "WHERE IT HAPPENED - PINS 1-4 MARK THE LEADS")
    mx0, my0, mw, mh = 8, 828, 552, 124
    fill(mx0, my0, mw, mh, SKY2)
    border(mx0, my0, mw, mh, INK, 1)
    for cont in CONTINENTS:
        pts = [(mx0 + int((lon + 180) / 360 * mw),
                my0 + int((90 - lat) / 150 * mh)) for lon, lat in cont]
        poly(pts, SAND)
    for (num, lon, lat, dx, dy) in PINS:
        px_ = mx0 + int((lon + 180) / 360 * mw)
        py_ = my0 + int((90 - lat) / 150 * mh)
        disc(px_, py_, 8, RED)
        text(px_ - 3, py_ - 3, 1, LIGHT, str(num))
    # DATE CHECK right column
    dx0 = 576
    text(dx0, 810, 3, RED, "DATE CHECK")
    dy = 834
    for ln in DATECHECK:
        c = RED if ln.startswith("X ") or ln.endswith(":") else INK
        para(dx0, dy, 2, c, ln, 440, leading=15, maxlines=1)
        dy += 15

    # ---- footer 960-1024
    fill(0, 960, W, 64, NAVY)
    para(8, 966, 2, LIGHT,
         "SOURCES: REUTERS, BBC, AP, UN, NASA, XINHUA, WASHINGTON POST. EVERY STORY FIRST "
         "REPORTED 3 DEC 2026 OR UPDATED THAT DAY; DISPUTED CLAIMS ARE ATTRIBUTED.",
         W - 16, leading=15, maxlines=2)
    para(8, 996, 2, GOLD,
         "ILLUSTRATIONS ARE ORIGINAL DRAWINGS - NEWS-IMAGE-20261203",
         W - 16, leading=15, maxlines=2)


def main():
    build()
    out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "entry.png")
    n = save_png(path)
    print("wrote %s (%d bytes)" % (path, n))


if __name__ == "__main__":
    main()
