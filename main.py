#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

Stdlib-only deterministic renderer. Writes a 1024x1024 PNG to
$MAKEFUN_OUTPUT_DIR/entry.png, or /output/entry.png when unset.
"""
import math
import os
import struct
import zlib

W = H = 1024
px = bytearray(W * H * 3)

# Palette: deliberately high-contrast for thumbnail legibility.
NAVY = (18, 24, 54)
TEAL = (0, 128, 140)
YELLOW = (255, 214, 64)
RED = (220, 32, 48)
WHITE = (255, 255, 255)
BLACK = (20, 18, 24)
ORANGE = (246, 139, 31)
ORANGE_D = (196, 88, 16)
CREAM = (255, 224, 178)
PINK = (255, 105, 145)
PINK_D = (224, 62, 105)
GRAY = (52, 58, 72)
KEY = (238, 240, 244)
KEY_D = (178, 186, 200)


def set_px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(c)


def rect(x0, y0, x1, y1, c):
    x0, x1 = max(0, int(x0)), min(W, int(x1))
    y0, y1 = max(0, int(y0)), min(H, int(y1))
    row = bytes(c) * max(0, x1 - x0)
    for y in range(y0, y1):
        i = (y * W + x0) * 3
        px[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, c):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        if not 0 <= y < H:
            continue
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        rect(cx - dx, y, cx + dx + 1, y + 1, c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def ring(cx, cy, rx, ry, width, c):
    for y in range(int(cy - ry - width), int(cy + ry + width) + 1):
        for x in range(int(cx - rx - width), int(cx + rx + width) + 1):
            v = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            inner_rx, inner_ry = max(1, rx - width), max(1, ry - width)
            vi = ((x - cx) / inner_rx) ** 2 + ((y - cy) / inner_ry) ** 2
            if v <= 1.0 and vi >= 1.0:
                set_px(x, y, c)


def polygon(points, c):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            rect(nodes[i], y, nodes[i + 1] + 1, y + 1, c)


def thick_line(x1, y1, x2, y2, width, c):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1)) + 1)
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, c)


def rounded_rect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, c)


# Compact 5x7 bitmap font (only glyphs this scene needs).
FONT = {
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'B': ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    'C': ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    'D': ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'F': ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    'G': ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    'I': ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    'J': ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    'K': ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    'L': ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'P': ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    'Q': ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    'U': ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    'V': ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    'W': ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    'X': ["10001", "01010", "00100", "00100", "00100", "01010", "10001"],
    'Y': ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    'Z': ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    '-': ["00000", "00000", "00000", "01110", "00000", "00000", "00000"],
    '!': ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    ';': ["00000", "00110", "00110", "00000", "00110", "00110", "01100"],
    ' ': ["00000"] * 7,
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale if s else 0


def draw_text(s, cx, y, scale, c):
    x = int(cx - text_width(s, scale) / 2)
    for ch in s:
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    rect(x + gx * scale, y + gy * scale,
                         x + (gx + 1) * scale, y + (gy + 1) * scale, c)
        x += 6 * scale


def draw():
    # --- Red alert banner: full-width top strip, nothing can occlude it ---
    rect(0, 0, W, H, TEAL)
    rect(0, 0, W, 118, RED)
    draw_text("REPLY-ALL SENT!", 512, 27, 9, WHITE)
    # --- Screen behind: dark monitor with huge gibberish ---
    rounded_rect(28, 134, 996, 258, 24, NAVY)
    draw_text("ASDFGHJKL;", 512, 158, 12, YELLOW)

    # --- Ears (behind face), tips clear of the screen text ---
    polygon([(200, 490), (252, 262), (430, 378)], ORANGE)
    polygon([(824, 490), (772, 262), (594, 378)], ORANGE)
    polygon([(256, 438), (282, 330), (378, 392)], PINK)
    polygon([(768, 438), (742, 330), (646, 392)], PINK)
    # Ear outlines for thumbnail punch.
    thick_line(200, 490, 252, 262, 16, BLACK)
    thick_line(252, 262, 430, 378, 16, BLACK)
    thick_line(824, 490, 772, 262, 16, BLACK)
    thick_line(772, 262, 594, 378, 16, BLACK)

    # --- Giant face filling the frame ---
    ellipse(512, 600, 378, 314, BLACK)          # outline halo
    ellipse(512, 600, 362, 300, ORANGE)
    # Forehead stripes, below where the speech bubble will sit.
    for x, y1, y2 in ((395, 420, 466), (512, 428, 480), (629, 420, 466)):
        thick_line(x, y1, x, y2, 28, ORANGE_D)
    # Cheek stripes.
    thick_line(176, 592, 266, 610, 24, ORANGE_D)
    thick_line(188, 668, 272, 668, 24, ORANGE_D)
    thick_line(848, 592, 758, 610, 24, ORANGE_D)
    thick_line(836, 668, 752, 668, 24, ORANGE_D)
    # Cream muzzle.
    ellipse(512, 728, 208, 126, CREAM)

    # --- Huge innocent wide eyes, glancing sideways ---
    for cx in (368, 656):
        ellipse(cx, 562, 112, 124, BLACK)
        ellipse(cx, 562, 100, 112, WHITE)
        ellipse(cx + 34, 582, 46, 58, BLACK)    # pupil pushed to the side
        circle(cx + 50, 554, 17, WHITE)         # big highlight
        circle(cx + 16, 608, 9, WHITE)
    # Raised worried brows, clear of both bubble and eyes.
    thick_line(285, 448, 445, 424, 26, BLACK)
    thick_line(739, 448, 579, 424, 26, BLACK)

    # --- Nose + tiny "o" mouth of denial ---
    polygon([(466, 676), (558, 676), (512, 722)], PINK_D)
    ring(512, 780, 34, 40, 15, BLACK)
    # Whiskers on the free cheek only; the raised paw covers the other side,
    # and half-hidden whisker stubs would read as stray marks.
    for (x1, y1, x2, y2) in ((702, 706, 838, 672), (702, 748, 836, 758)):
        thick_line(x1, y1, x2, y2, 10, WHITE)

    # --- Speech bubble: NOT ME! Centered above the brows. No tail: a tail
    # from a centered bubble lands between the eyes and reads as a fang. ---
    ellipse(512, 338, 250, 90, BLACK)
    ellipse(512, 338, 238, 78, WHITE)
    draw_text("NOT ME!", 512, 303, 10, RED)

    # --- Keyboard along the bottom: oversized keys ---
    rect(0, 846, W, H, GRAY)
    rect(0, 846, W, 862, BLACK)
    rows = ["QWERTYUIOP", "ASDFGHJKL;", "ZXCVBNM"]
    for r, row in enumerate(rows):
        y0 = 876 + r * 50
        kw = 92
        total = len(row) * kw + (len(row) - 1) * 8
        x0 = (W - total) // 2
        for i, ch in enumerate(row):
            kx = x0 + i * (kw + 8)
            rounded_rect(kx, y0, kx + kw, y0 + 42, 8, KEY_D)
            rounded_rect(kx, y0, kx + kw, y0 + 36, 8, KEY)
            draw_text(ch, kx + kw // 2, y0 + 7, 4, BLACK)

    # --- Raised paw, pads to camera (denying gesture), left ---
    ellipse(158, 690, 128, 150, BLACK)
    ellipse(158, 690, 114, 136, ORANGE)
    ellipse(158, 730, 58, 50, PINK)             # main pad
    for dx, dy in ((-72, -70), (-26, -96), (26, -96), (72, -70)):
        ellipse(158 + dx, 690 + dy, 26, 34, PINK)

    # --- Other huge paw planted squarely on the keys, bottom right ---
    ellipse(800, 918, 196, 104, BLACK)
    ellipse(800, 912, 182, 92, ORANGE)
    for dx in (-120, -42, 42, 120):             # toe separations
        thick_line(800 + dx, 852, 800 + dx, 916, 12, ORANGE_D)
    for dx in (-82, 0, 82):                     # toe beans peeking
        ellipse(800 + dx, 946, 30, 20, PINK)


def png_bytes():
    raw = b"".join(b"\x00" + bytes(px[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    draw()
    data = png_bytes()
    assert W <= 1024 and H <= 1024, "dimension cap exceeded"
    assert len(data) <= 1_048_576, "size cap exceeded: %d bytes" % len(data)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
