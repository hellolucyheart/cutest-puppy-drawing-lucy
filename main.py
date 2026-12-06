#!/usr/bin/env python3
"""Draw the Cutest Puppy — a pure-stdlib procedural puppy portrait.

Writes exactly one file, /output/entry.png (1024x1024, under 1 MiB):
a cream puppy sitting front-on with floppy caramel ears, huge glossy
eyes, a pink tongue and a little red bow, on a warm peach backdrop
sprinkled with hearts, stars and paw prints.

No third-party packages, no network, no fonts: every shape is drawn
with scanline fills into an RGB buffer and encoded as PNG with zlib.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- palette
CREAM = (246, 223, 184)      # main fur
CREAM_LIGHT = (253, 239, 216)  # belly / muzzle
CREAM_DARK = (233, 199, 148)   # shading fur
OUTLINE = (176, 122, 63)     # soft brown outline
CARAMEL = (169, 111, 60)     # floppy ears
CARAMEL_LIGHT = (198, 143, 84)  # inner ear
DARK = (43, 26, 18)          # eyes / nose
PINK = (244, 154, 165)       # tongue / blush
PINK_DEEP = (232, 110, 128)
RED = (228, 87, 75)          # bow
RED_DARK = (192, 62, 52)
BG_TOP = (255, 243, 223)
BG_BOTTOM = (255, 221, 184)
BACKDROP = (251, 217, 200)
DOT = (246, 200, 159)
HEART = (238, 120, 130)
STAR = (247, 196, 90)


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)

    def _span(self, y, x0, x1, color):
        """Fill one horizontal run (clamped) with an opaque colour."""
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        base = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        self.buf[base:base + n * 3] = bytes(color) * n

    def _blend_span(self, y, x0, x1, color, alpha):
        if y < 0 or y >= self.h or alpha <= 0:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        inv = 1.0 - alpha
        for x in range(x0, x1 + 1):
            i = (y * self.w + x) * 3
            self.buf[i] = int(color[0] * alpha + self.buf[i] * inv)
            self.buf[i + 1] = int(color[1] * alpha + self.buf[i + 1] * inv)
            self.buf[i + 2] = int(color[2] * alpha + self.buf[i + 2] * inv)

    def fill_ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        cx, cy = int(cx), int(cy)
        rx, ry = float(rx), float(ry)
        for dy in range(-int(ry), int(ry) + 1):
            t = dy / ry
            if abs(t) > 1:
                continue
            half = rx * math.sqrt(max(0.0, 1.0 - t * t))
            if alpha >= 1.0:
                self._span(cy + dy, cx - half, cx + half, color)
            else:
                self._blend_span(cy + dy, cx - half, cx + half, color, alpha)

    def fill_circle(self, cx, cy, r, color, alpha=1.0):
        self.fill_ellipse(cx, cy, r, r, color, alpha)

    def fill_poly(self, pts, color, alpha=1.0):
        """Scanline polygon fill (even-odd). pts: list of (x, y)."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys)), int(max(ys))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x1, y1p = pts[i]
                x2, y2p = pts[(i + 1) % n]
                if (y1p <= y < y2p) or (y2p <= y < y1p):
                    t = (y - y1p) / (y2p - y1p)
                    xs.append(x1 + t * (x2 - x1))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                if alpha >= 1.0:
                    self._span(y, xs[k], xs[k + 1], color)
                else:
                    self._blend_span(y, xs[k], xs[k + 1], color, alpha)

    def rotated_ellipse_poly(self, cx, cy, rx, ry, deg, steps=48):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        for i in range(steps):
            t = 2 * math.pi * i / steps
            x = rx * math.cos(t)
            y = ry * math.sin(t)
            pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
        return pts

    def stamp_circle(self, cx, cy, r, color):
        self.fill_circle(int(cx), int(cy), int(r), color)

    def thick_line(self, x1, y1, x2, y2, width, color):
        steps = int(math.hypot(x2 - x1, y2 - y1)) + 1
        for i in range(steps + 1):
            t = i / max(1, steps)
            self.stamp_circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                              width / 2.0, color)

    def arc(self, cx, cy, r, a0, a1, width, color):
        """Arc from angle a0 to a1 (degrees, 0 = east, clockwise positive)."""
        n = max(8, int(abs(a1 - a0) / 3))
        for i in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * i / n)
            self.stamp_circle(cx + r * math.cos(a), cy + r * math.sin(a),
                              width / 2.0, color)

    def heart(self, cx, cy, s, color):
        pts = []
        for i in range(64):
            t = 2 * math.pi * i / 64
            x = 16 * math.sin(t) ** 3
            y = (13 * math.cos(t) - 5 * math.cos(2 * t)
                 - 2 * math.cos(3 * t) - math.cos(4 * t))
            pts.append((cx + x * s / 16.0, cy - y * s / 16.0))
        self.fill_poly(pts, color)

    def star4(self, cx, cy, r, color):
        pts = []
        for i in range(8):
            ang = math.pi / 2 + i * math.pi / 4
            rr = r if i % 2 == 0 else r * 0.28
            pts.append((cx + rr * math.cos(ang), cy - rr * math.sin(ang)))
        self.fill_poly(pts, color)

    def paw_print(self, cx, cy, s, color, alpha=1.0):
        self.fill_ellipse(cx, cy + 6 * s, 13 * s, 10 * s, color, alpha)
        for dx, dy in ((-16, -8), (0, -14), (16, -8)):
            self.fill_ellipse(cx + dx * s, cy + dy * s, 6 * s, 7.5 * s,
                              color, alpha)


# ---------------------------------------------------------------- png out
def write_png(canvas, path):
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)  # filter: none
        raw += canvas.buf[y * stride:(y + 1) * stride]
    data = zlib.compress(bytes(raw), 9)

    def chunk(tag, payload):
        c = struct.pack(">I", len(payload)) + tag + payload
        return c + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", data) + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- scene
def draw_puppy(cv):
    # --- backdrop: warm gradient + soft pink disc + faint dots
    for y in range(H):
        t = y / (H - 1)
        r = int(BG_TOP[0] + (BG_BOTTOM[0] - BG_TOP[0]) * t)
        g = int(BG_TOP[1] + (BG_BOTTOM[1] - BG_TOP[1]) * t)
        b = int(BG_TOP[2] + (BG_BOTTOM[2] - BG_TOP[2]) * t)
        cv._span(y, 0, W - 1, (r, g, b))
    cv.fill_circle(512, 520, 405, BACKDROP)
    for (dx, dy) in ((-380, -330), (-300, 260), (330, -300), (390, 240),
                     (-420, 40), (430, -40), (0, -430), (-180, 400),
                     (200, 410)):
        cv.fill_circle(512 + dx, 520 + dy, 16, DOT)

    # --- floating decorations (behind the puppy)
    cv.heart(185, 250, 26, HEART)
    cv.heart(845, 295, 22, HEART)
    cv.heart(880, 640, 18, HEART)
    cv.heart(150, 690, 20, HEART)
    cv.star4(255, 150, 22, STAR)
    cv.star4(790, 145, 18, STAR)
    cv.star4(905, 480, 14, STAR)
    cv.star4(120, 470, 14, STAR)
    cv.paw_print(205, 855, 1.0, OUTLINE, alpha=0.25)
    cv.paw_print(825, 835, 0.9, OUTLINE, alpha=0.25)

    # --- soft ground shadow
    cv.fill_ellipse(512, 935, 265, 34, (120, 70, 30), alpha=0.16)

    # --- tail (curled, right side, behind body)
    cv.fill_poly(cv.rotated_ellipse_poly(748, 795, 78, 36, -28), CARAMEL)
    cv.fill_poly(cv.rotated_ellipse_poly(772, 762, 34, 20, -28),
                 CREAM_LIGHT)

    # --- body
    cv.fill_ellipse(512, 795, 223, 168, OUTLINE)          # outline rim
    cv.fill_ellipse(512, 790, 215, 160, CREAM)            # body
    cv.fill_ellipse(512, 835, 140, 100, CREAM_LIGHT)      # belly patch

    # --- back paws peeking out at the sides
    cv.fill_ellipse(322, 905, 72, 42, CREAM)
    cv.fill_ellipse(702, 905, 72, 42, CREAM)
    cv.thick_line(300, 890, 300, 920, 4, OUTLINE)
    cv.thick_line(724, 890, 724, 920, 4, OUTLINE)

    # --- front paws (outlined so they read against the belly)
    cv.fill_ellipse(432, 902, 70, 55, OUTLINE)
    cv.fill_ellipse(592, 902, 70, 55, OUTLINE)
    cv.fill_ellipse(432, 898, 64, 50, CREAM_LIGHT)
    cv.fill_ellipse(592, 898, 64, 50, CREAM_LIGHT)
    for px in (432, 592):
        cv.thick_line(px - 18, 880, px - 18, 925, 4, OUTLINE)
        cv.thick_line(px + 18, 880, px + 18, 925, 4, OUTLINE)

    # --- floppy ears (behind the head so they frame it)
    cv.fill_poly(cv.rotated_ellipse_poly(298, 445, 82, 158, 16), CARAMEL)
    cv.fill_poly(cv.rotated_ellipse_poly(726, 445, 82, 158, -16), CARAMEL)
    cv.fill_poly(cv.rotated_ellipse_poly(312, 470, 48, 105, 16),
                 CARAMEL_LIGHT)
    cv.fill_poly(cv.rotated_ellipse_poly(712, 470, 48, 105, -16),
                 CARAMEL_LIGHT)

    # --- head
    cv.fill_circle(512, 415, 243, OUTLINE)                # outline rim
    cv.fill_circle(512, 415, 235, CREAM)                  # head
    # forehead tuft
    cv.fill_poly([(462, 205), (486, 168), (505, 205)], CREAM_DARK)
    cv.fill_poly([(505, 205), (528, 162), (548, 205)], CREAM_DARK)
    cv.fill_poly([(548, 205), (566, 172), (582, 208)], CREAM_DARK)

    # --- little red bow on top of the head
    cv.fill_poly([(618, 192), (668, 158), (668, 226)], RED)
    cv.fill_poly([(618, 192), (568, 158), (568, 226)], RED)
    cv.fill_poly([(622, 188), (668, 162), (664, 222)], RED_DARK)
    cv.fill_poly([(614, 188), (568, 162), (572, 222)], RED_DARK)
    cv.fill_circle(618, 192, 17, RED_DARK)
    cv.fill_circle(618, 192, 12, RED)

    # --- blush cheeks
    cv.fill_ellipse(348, 505, 50, 30, PINK, alpha=0.38)
    cv.fill_ellipse(676, 505, 50, 30, PINK, alpha=0.38)

    # --- muzzle
    cv.fill_ellipse(462, 522, 88, 64, CREAM_LIGHT)
    cv.fill_ellipse(562, 522, 88, 64, CREAM_LIGHT)

    # --- tongue peeking out (under the mouth lines)
    cv.fill_ellipse(512, 592, 36, 44, PINK)
    cv.fill_ellipse(512, 592, 36, 44, PINK_DEEP, alpha=0.0)  # keep shape
    cv.thick_line(512, 566, 512, 622, 4, PINK_DEEP)

    # --- nose (big, soft, rounded)
    cv.fill_poly([(470, 460), (554, 460), (538, 508), (486, 508)], DARK)
    cv.fill_ellipse(512, 484, 38, 20, DARK)
    cv.fill_ellipse(495, 474, 11, 6, (255, 255, 255), alpha=0.85)

    # --- mouth: a happy little "w" under the nose
    cv.arc(480, 512, 30, 15, 165, 7, (122, 74, 38))
    cv.arc(544, 512, 30, 15, 165, 7, (122, 74, 38))

    # --- freckles on the muzzle
    for (fx, fy) in ((420, 545), (448, 558), (604, 545), (576, 558)):
        cv.fill_circle(fx, fy, 4, (150, 100, 60))

    # --- big glossy eyes
    for ex in (418, 606):
        cv.fill_circle(ex, 395, 48, DARK)
        cv.fill_circle(ex - 15, 378, 15, (255, 255, 255))
        cv.fill_circle(ex + 14, 408, 6, (255, 255, 255), alpha=0.9)
        # happy raised brows
        cv.arc(ex, 330, 52, 200, 340, 8, (122, 74, 38))
        # eyelashes at the outer top corner
        side = -1 if ex < 512 else 1
        for k in range(3):
            bx = ex + side * (34 + k * 6)
            by = 356 + k * 5
            cv.thick_line(bx, by, bx + side * 14, by - 16, 5, DARK)

    # --- tiny hearts floating near the puppy
    cv.heart(300, 640, 14, HEART)
    cv.heart(730, 630, 14, HEART)


def main():
    cv = Canvas(W, H)
    draw_puppy(cv)
    out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    path = os.path.join(out, "entry.png")
    size = write_png(cv, path)
    print(f"wrote {path} ({size} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
