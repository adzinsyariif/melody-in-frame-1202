#!/usr/bin/env python3
"""Melody in Frame entry: renders a "Your Melody" presentation card.

Pure standard library (the sandbox image is python:3.13-slim, no PIL):
a supersampled RGB rasterizer, a hand-authored stroke font, and a manual
PNG encoder (zlib + struct). Writes entry.png to MAKEFUN_OUTPUT_DIR
(falling back to /output, then ./out for local runs).
"""

import binascii
import math
import os
import struct
import sys
import zlib

# --------------------------------------------------------------------------
# The entrant's real SYMPHONY Prelude data
# --------------------------------------------------------------------------

OWNER = "zynn.ai"
MELODY_NO = 854
# (note name, diatonic step from E4 bottom line, beats)
NOTES = [
    ("G4", 2, 1.0),
    ("A5", 10, 0.5),
    ("C5", 5, 1.0),
    ("C5", 5, 0.5),
    ("C4", -2, 1.0),
    ("C4", -2, 1.0),
    ("E4", 0, 1.0),
    ("E4", 0, 0.5),
]

# --------------------------------------------------------------------------
# Palette (warm ivory paper, deep ink, muted gold)
# --------------------------------------------------------------------------

PAPER = (248, 243, 232)
INK = (32, 36, 46)
INK_SOFT = (84, 88, 102)
GOLD = (138, 109, 31)
GOLD_LINE = (201, 164, 76)
STAFF = (58, 63, 74)
NOTE_FULL = (32, 36, 46)
NOTE_HALF = (150, 104, 20)

W = H = 1024
SS = 3  # supersampling factor


# --------------------------------------------------------------------------
# Stroke font. Glyph space: baseline y=0, cap height y=10, descenders to -3.5.
# Each glyph: (advance, "x,y x,y ...; x,y ...") polylines separated by ';'.
# --------------------------------------------------------------------------

_FONT_SRC = {
    "A": (6.0, "0,0 3,10 6,0; 1.3,3.4 4.7,3.4"),
    "B": (5.6, "0,0 0,10 3.4,10 4.9,8.7 4.9,6.7 3.4,5.4 0,5.4; 3.4,5.4 5.1,4.1 5.1,1.3 3.7,0 0,0"),
    "C": (5.8, "5.4,8.2 4.2,9.6 2.6,10 1.2,9.2 0.3,7.4 0.3,2.6 1.2,0.8 2.6,0 4.2,0.4 5.4,1.8"),
    "D": (5.8, "0,0 0,10 3.2,10 5.2,7.8 5.2,2.2 3.2,0 0,0"),
    "E": (5.6, "5.2,10 0,10 0,0 5.2,0; 0,5.2 4.4,5.2"),
    "F": (5.4, "5.2,10 0,10 0,0; 0,5.4 4.2,5.4"),
    "G": (6.0, "5.5,8.3 4.3,9.6 2.7,10 1.2,9.2 0.3,7.4 0.3,2.6 1.2,0.8 2.7,0 4.3,0.4 5.6,1.8 5.6,4.4 3.4,4.4"),
    "H": (6.0, "0,0 0,10; 6,0 6,10; 0,5 6,5"),
    "I": (6.0, "1,10 5,10; 3,10 3,0; 1,0 5,0"),
    "J": (6.0, "5.4,10 5.4,2 4.2,0.4 2.4,0 1,0.8 0.4,2"),
    "K": (6.0, "0,0 0,10; 5.6,10 0.6,4.8; 1.8,6.2 5.8,0"),
    "L": (5.6, "0,10 0,0 5.4,0"),
    "M": (6.8, "0,0 0,10 3.4,4.4 6.8,10 6.8,0"),
    "N": (6.0, "0,0 0,10 6,0 6,10"),
    "O": (6.0, "3,10 4.8,9.4 5.8,7.6 5.8,2.4 4.8,0.6 3,0 1.2,0.6 0.2,2.4 0.2,7.6 1.2,9.4 3,10"),
    "P": (5.8, "0,0 0,10 3.6,10 5.2,8.6 5.2,6.4 3.6,5 0,5"),
    "Q": (6.4, "3,10 4.8,9.4 5.8,7.6 5.8,2.4 4.8,0.6 3,0 1.2,0.6 0.2,2.4 0.2,7.6 1.2,9.4 3,10; 4,1.8 6.2,-0.6"),
    "R": (6.0, "0,0 0,10 3.6,10 5.2,8.6 5.2,6.4 3.6,5 0,5; 3.4,5 5.8,0"),
    "S": (6.0, "5.4,8.4 4.4,9.7 2.8,10 1.4,9.3 0.6,7.6 1.2,5.9 3,5 4.6,4.1 5.4,2.6 4.8,0.9 3.2,0 1.6,0.3 0.6,1.6"),
    "T": (6.4, "0,10 6.4,10; 3.2,10 3.2,0"),
    "U": (6.0, "0,10 0,2.4 1.2,0.6 3,0 4.8,0.6 6,2.4 6,10"),
    "V": (6.0, "0,10 3,0 6,10"),
    "W": (6.8, "0,10 1.6,0 3.4,7 5.2,0 6.8,10"),
    "X": (6.0, "0,0 6,10; 0,10 6,0"),
    "Y": (6.0, "0,10 3,5.2 6,10; 3,5.2 3,0"),
    "Z": (6.0, "0,10 6,10 0,0 6,0"),
    "a": (5.4, "5,7 5,0; 5,5.6 4,6.8 2.4,7 1,6.2 0.3,4.6 0.3,2.2 1,0.7 2.4,0 4,0.5 5,1.6"),
    "b": (5.4, "0,10 0,0; 0,1.8 1.2,0.4 2.8,0 4.4,0.8 5,2.4 5,4.6 4.4,6.2 2.8,7 1.2,6.6 0,5.2"),
    "c": (5.2, "4.8,5.8 3.8,6.8 2.4,7 1,6.2 0.3,4.8 0.3,2.2 1,0.7 2.4,0 3.8,0.3 4.8,1.4"),
    "d": (5.4, "5,10 5,0; 5,5.2 3.8,6.6 2.2,7 0.9,6.2 0.3,4.6 0.3,2.2 0.9,0.7 2.2,0 3.8,0.4 5,1.8"),
    "e": (5.4, "0.3,3.6 5,3.6 4.8,5.4 3.6,6.8 2,7 0.8,6 0.3,4.4 0.3,2.2 1,0.7 2.6,0 4,0.4 5,1.6"),
    "f": (4.8, "4.6,10 3.4,10 2.4,9 2.4,0; 0.8,7 4.2,7"),
    "g": (5.4, "5,7 5,-1.4 4.2,-3 2.4,-3.5 1,-3 0.4,-1.6; 5,5.2 3.8,6.6 2.2,7 0.9,6.2 0.3,4.6 0.3,2.2 0.9,0.7 2.2,0 3.8,0.4 5,1.8"),
    "h": (5.4, "0,10 0,0; 0,5 1.2,6.5 2.8,7 4.4,6.4 5,5 5,0"),
    "i": (4.8, "2.4,7 2.4,0; 2.4,9.5 2.4,9.6"),
    "j": (4.8, "4.4,7 4.4,-1.6 3.6,-3 2,-3.5 0.8,-2.8; 4.4,9.5 4.4,9.6"),
    "k": (5.2, "0,10 0,0; 4.8,7 0.4,3.4; 1.6,4.6 5,0"),
    "l": (4.4, "2.2,10 2.2,0"),
    "m": (8.4, "0,7 0,0; 0,5 1,6.5 2.4,7 3.6,6.4 4,5 4,0; 4,5 5,6.5 6.4,7 7.6,6.4 8,5 8,0"),
    "n": (5.4, "0,7 0,0; 0,5 1.2,6.5 2.8,7 4.4,6.4 5,5 5,0"),
    "o": (5.4, "2.6,7 4.2,6.4 5,4.8 5,2.2 4.2,0.6 2.6,0 1,0.6 0.2,2.2 0.2,4.8 1,6.4 2.6,7"),
    "p": (5.4, "0,7 0,-3.5; 0,5.2 1.2,6.6 2.8,7 4.4,6.2 5,4.6 5,2.2 4.4,0.7 2.8,0 1.2,0.4 0,1.8"),
    "q": (5.4, "5,7 5,-3.5; 5,5.2 3.8,6.6 2.2,7 0.9,6.2 0.3,4.6 0.3,2.2 0.9,0.7 2.2,0 3.8,0.4 5,1.8"),
    "r": (4.6, "0,7 0,0; 0,4.8 1.2,6.4 2.8,7 4.2,6.6"),
    "s": (5.0, "4.6,5.9 3.8,6.8 2.4,7 1.2,6.4 0.6,5.2 1.2,3.9 2.6,3.4 4,2.9 4.6,1.8 4,0.6 2.6,0 1.4,0.3 0.6,1.2"),
    "t": (5.0, "2.6,9.4 2.6,1.2 3.4,0.2 4.6,0; 0.8,7 4.4,7"),
    "u": (5.4, "0,7 0,2 0.9,0.6 2.4,0 4,0.5 5,1.8; 5,7 5,0"),
    "v": (5.4, "0,7 2.6,0 5.2,7"),
    "w": (5.6, "0,7 1.3,0 2.7,5.4 4.1,0 5.4,7"),
    "x": (5.2, "0,7 5,0; 0,0 5,7"),
    "y": (5.4, "0,7 2.6,2.6 5.2,7; 2.6,2.6 2,-1.2 1,-3 0.2,-3.4"),
    "z": (5.2, "0,7 5,7 0,0 5,0"),
    "0": (5.6, "2.8,10 4.4,9.3 5.2,7.4 5.2,2.6 4.4,0.7 2.8,0 1.2,0.7 0.4,2.6 0.4,7.4 1.2,9.3 2.8,10"),
    "1": (5.6, "1.4,8.4 3.2,10 3.2,0; 1.2,0 5.2,0"),
    "2": (5.8, "0.6,8.2 1.6,9.6 3.2,10 4.8,9.2 5.2,7.4 4.4,5.2 0.4,0 5.4,0"),
    "3": (5.8, "0.8,8.6 2.2,10 4,9.8 5,8.4 4.6,6.4 3.4,5.2 1.8,5; 3.4,5.2 4.8,4 5.2,2.2 4.4,0.6 2.8,0 1.2,0.4 0.6,1.6"),
    "4": (6.0, "4.2,0 4.2,10 0.4,3.4 5.8,3.4"),
    "5": (5.8, "5.2,10 1,10 0.8,5.8 2.4,6.6 4.2,6 5.2,4.4 5,2 3.8,0.4 2,0 0.8,0.6 0.4,1.8"),
    "6": (5.8, "5,8.8 3.8,9.8 2.2,9.6 0.8,7.8 0.4,4.6 0.8,1.8 2.2,0.3 3.8,0.2 5.2,1.6 5.2,3.8 4,5.2 2.2,5.2 0.8,4.2"),
    "7": (6.0, "0.4,10 5.6,10 2.8,0"),
    "8": (5.8, "3,5.4 1.6,6.4 1.2,8.2 2,9.7 3.4,10 4.6,9.4 5,7.8 4.2,6.2 3,5.4 1.6,4.4 1.2,2.2 2.2,0.4 3.8,0 5,0.8 5.4,2.6 4.6,4.4 3,5.4"),
    "9": (5.8, "0.8,1.2 2,0.3 3.6,0.4 5,2 5.4,5 5,8.2 3.8,9.7 2.2,9.8 0.8,8.6 0.6,6.4 1.8,5 3.6,4.9 5,5.8"),
    ".": (4.0, "2,0 2,0.1"),
    ",": (4.0, "2.4,0.8 2,-1.6"),
    ":": (4.0, "2,6.8 2,6.9; 2,0.2 2,0.3"),
    "·": (4.0, "2,4.8 2,4.9"),
    "-": (4.8, "0.4,4.6 4.4,4.6"),
    "—": (7.0, "0,4.6 7,4.6"),
    "/": (5.6, "1,0 4.6,10"),
    "(": (5.0, "4.4,10 2.6,8.6 1.8,6.4 1.8,3.6 2.6,1.4 4.4,0"),
    ")": (5.0, "0.6,10 2.4,8.6 3.2,6.4 3.2,3.6 2.4,1.4 0.6,0"),
    "#": (6.8, "2,0 2.8,10; 4.6,0 5.4,10; 0.4,3.6 6.4,3.6; 0.2,6.8 6.2,6.8"),
    "'": (4.0, "2.4,10 2,7.6"),
    "+": (5.2, "2.6,2.4 2.6,7.6; 0.2,5 5,5"),
    " ": (4.0, ""),
}


def _parse_font():
    font = {}
    for ch, (adv, src) in _FONT_SRC.items():
        strokes = []
        if src:
            for part in src.split(";"):
                pts = []
                for tok in part.split():
                    x, y = tok.split(",")
                    pts.append((float(x), float(y)))
                strokes.append(pts)
        font[ch] = (adv, strokes)
    return font


FONT = _parse_font()


# --------------------------------------------------------------------------
# Rasterizer (coordinates in final-image pixels; scaled by SS internally)
# --------------------------------------------------------------------------


class Canvas:
    def __init__(self, w, h, ss, bg):
        self.w = w * ss
        self.h = h * ss
        self.ss = ss
        self.buf = bytearray(bytes(bg) * (self.w * self.h))

    def _row_span(self, y, x0, x1, rgb):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w, x1)
        if x1 <= x0:
            return
        base = (y * self.w + x0) * 3
        self.buf[base:base + (x1 - x0) * 3] = bytes(rgb) * (x1 - x0)

    def fill_rect(self, x, y, w, h, rgb):
        ss = self.ss
        x0, x1 = int(x * ss), int((x + w) * ss)
        for yy in range(int(y * ss), int((y + h) * ss)):
            self._row_span(yy, x0, x1, rgb)

    def rect_outline(self, x, y, w, h, t, rgb):
        self.fill_rect(x, y, w, t, rgb)
        self.fill_rect(x, y + h - t, w, t, rgb)
        self.fill_rect(x, y, t, h, rgb)
        self.fill_rect(x + w - t, y, t, h, rgb)

    def fill_circle(self, cx, cy, r, rgb):
        ss = self.ss
        cx, cy, r = cx * ss, cy * ss, r * ss
        y0, y1 = int(cy - r), int(cy + r) + 1
        for yy in range(y0, y1):
            dy = yy + 0.5 - cy
            if abs(dy) >= r:
                continue
            dx = math.sqrt(r * r - dy * dy)
            self._row_span(yy, int(cx - dx), int(cx + dx) + 1, rgb)

    def thick_line(self, x0, y0, x1, y1, width, rgb):
        r = width / 2.0
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist / max(0.6, r * 0.55)))
        for i in range(steps + 1):
            t = i / steps
            self.fill_circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, rgb)

    def polyline(self, pts, width, rgb):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            self.thick_line(x0, y0, x1, y1, width, rgb)

    def fill_polygon(self, pts, rgb):
        ss = self.ss
        pts = [(x * ss, y * ss) for x, y in pts]
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys)), int(max(ys)) + 1
        n = len(pts)
        for yy in range(y0, y1):
            yc = yy + 0.5
            xs = []
            for i in range(n):
                x0, yy0 = pts[i]
                x1, yy1 = pts[(i + 1) % n]
                if (yy0 <= yc < yy1) or (yy1 <= yc < yy0):
                    xs.append(x0 + (yc - yy0) * (x1 - x0) / (yy1 - yy0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._row_span(yy, int(xs[i]), int(xs[i + 1]) + 1, rgb)

    def fill_ellipse_rot(self, cx, cy, rx, ry, angle_deg, rgb):
        ss = self.ss
        cx, cy, rx, ry = cx * ss, cy * ss, rx * ss, ry * ss
        a = math.radians(angle_deg)
        ca, sa = math.cos(a), math.sin(a)
        R = max(rx, ry)
        for yy in range(int(cy - R), int(cy + R) + 1):
            if yy < 0 or yy >= self.h:
                continue
            for xx in range(int(cx - R), int(cx + R) + 1):
                if xx < 0 or xx >= self.w:
                    continue
                dx, dy = xx + 0.5 - cx, yy + 0.5 - cy
                u = dx * ca + dy * sa
                v = -dx * sa + dy * ca
                if (u / rx) ** 2 + (v / ry) ** 2 <= 1.0:
                    base = (yy * self.w + xx) * 3
                    self.buf[base:base + 3] = bytes(rgb)

    # -- text ---------------------------------------------------------------

    def text_width(self, s, size, tracking=0.0):
        scale = size / 10.0
        total = 0.0
        for ch in s:
            adv, _ = FONT.get(ch, FONT[" "])
            total += (adv + tracking) * scale
        if s:
            total -= tracking * scale
        return total

    def text(self, s, x, y, size, rgb, tracking=0.0, weight=1.0, align="left"):
        """Draw text with baseline at y. size = cap height in final px."""
        scale = size / 10.0
        width = max(1.1, size * 0.085) * weight
        if align == "center":
            x -= self.text_width(s, size, tracking) / 2.0
        elif align == "right":
            x -= self.text_width(s, size, tracking)
        pen = x
        for ch in s:
            adv, strokes = FONT.get(ch, FONT[" "])
            for stroke in strokes:
                pts = [(pen + gx * scale, y - gy * scale) for gx, gy in stroke]
                if len(pts) == 1:
                    self.fill_circle(pts[0][0], pts[0][1], width / 2, rgb)
                else:
                    self.polyline(pts, width, rgb)
            pen += (adv + tracking) * scale
        return pen

    # -- output -------------------------------------------------------------

    def downscale(self):
        ss, w, h = self.ss, self.w, self.h
        ow, oh = w // ss, h // ss
        out = bytearray(ow * oh * 3)
        buf = self.buf
        area = ss * ss
        for oy in range(oh):
            for ox in range(ow):
                r = g = b = 0
                for dy in range(ss):
                    row = ((oy * ss + dy) * w + ox * ss) * 3
                    for dx in range(ss):
                        i = row + dx * 3
                        r += buf[i]
                        g += buf[i + 1]
                        b += buf[i + 2]
                o = (oy * ow + ox) * 3
                out[o] = r // area
                out[o + 1] = g // area
                out[o + 2] = b // area
        return bytes(out), ow, oh


def write_png(path, rgb, w, h):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        c += struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF)
        return c

    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# --------------------------------------------------------------------------
# Scene
# --------------------------------------------------------------------------


def _catmull_rom(pts, samples=8):
    """Smooth a polyline through its control points (Catmull-Rom spline)."""
    if len(pts) < 3:
        return pts
    ext = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for j in range(samples):
            t = j / samples
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t
                       + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t
                       + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    out.append(pts[-1])
    return out


def draw_clef(cv, x, staff_bottom_y, spacing, rgb):
    """A stylized treble clef, drawn as one flowing stroke.

    Coordinates are built in staff units: u = one staff space (spacing px),
    origin at the bottom staff line, y growing upward, then mapped to pixels.
    """
    # (x, y) in staff-space units, traced as a single pen path, bottom to top:
    # tail curl below the staff, spine up through the staff, top loop, then
    # back down into an open spiral around the G line (y=1).
    path = [
        (0.55, -1.70), (1.05, -1.95), (1.40, -1.60), (1.35, -0.80),
        (1.05, 0.10), (0.95, 1.10), (1.00, 2.30), (1.20, 3.50),
        (1.50, 4.60), (1.72, 5.50), (1.60, 6.20), (1.10, 6.45),
        (0.70, 6.10), (0.72, 5.40), (1.05, 4.60), (1.50, 3.70),
        (1.95, 2.80), (2.20, 1.90), (2.05, 1.10), (1.50, 0.70),
        (0.85, 0.80), (0.45, 1.30), (0.55, 2.00), (1.10, 2.35),
        (1.65, 2.15),
    ]
    pts = [(x + px * spacing, staff_bottom_y - py * spacing) for px, py in path]
    cv.polyline(_catmull_rom(pts, samples=10), spacing * 0.17, rgb)


def draw_flag(cv, sx, edge_y, spacing, direction, rgb):
    """An eighth-note flag: outer sweep + tapered inner return.

    direction=+1: flag hangs below edge_y (stem-up note, flag at stem top).
    direction=-1: flag rises above edge_y (stem-down note, flag at stem foot).
    """
    outer, inner = [], []
    for i in range(13):
        t = i / 12.0
        bulge = math.sin(t * math.pi * 0.58)
        outer.append((sx + spacing * 0.88 * bulge,
                      edge_y + direction * spacing * 1.45 * t))
        inner.append((sx + spacing * 0.34 * bulge,
                      edge_y + direction * (spacing * 1.45 * t - spacing * 0.30 * (1 - t))))
    cv.fill_polygon(outer + inner[::-1], rgb)


def draw_note(cv, cx, cy, spacing, stem_up, flagged, rgb):
    rx, ry = spacing * 0.66, spacing * 0.46
    cv.fill_ellipse_rot(cx, cy, rx, ry, -18, rgb)
    stem_len = spacing * 3.4
    sw = spacing * 0.13
    if stem_up:
        sx = cx + rx * 0.92
        cv.fill_rect(sx - sw / 2, cy - stem_len, sw, stem_len, rgb)
        if flagged:
            draw_flag(cv, sx + sw / 2, cy - stem_len, spacing, +1, rgb)
    else:
        sx = cx - rx * 0.92
        cv.fill_rect(sx - sw / 2, cy, sw, stem_len, rgb)
        if flagged:
            draw_flag(cv, sx + sw / 2, cy + stem_len, spacing, -1, rgb)


def render():
    cv = Canvas(W, H, SS, PAPER)

    # -- frame --------------------------------------------------------------
    cv.rect_outline(34, 34, W - 68, H - 68, 2.2, INK)
    cv.rect_outline(46, 46, W - 92, H - 92, 1.1, GOLD_LINE)
    for cx, cy in [(34, 34), (W - 34, 34), (34, H - 34), (W - 34, H - 34)]:
        cv.fill_polygon([(cx, cy - 9), (cx + 9, cy), (cx, cy + 9), (cx - 9, cy)], GOLD)

    cx = W / 2

    # -- heading ------------------------------------------------------------
    cv.text("SYMPHONY · PRELUDE", cx, 120, 27, GOLD, tracking=2.6, align="center")
    cv.text("Your Melody", cx, 252, 104, INK, tracking=0.4, align="center")
    cv.fill_rect(cx - 210, 296, 420, 1.6, GOLD_LINE)
    cv.fill_polygon([(cx, 290), (cx + 7, 297), (cx, 304), (cx - 7, 297)], GOLD)

    cv.text("Melody No. %d" % MELODY_NO, cx, 372, 66, INK, tracking=0.3, align="center")
    cv.text(OWNER, cx, 434, 40, INK_SOFT, tracking=0.6, align="center")

    # -- staff --------------------------------------------------------------
    spacing = 27
    staff_x0, staff_x1 = 120, W - 120
    staff_bottom = 644  # y of bottom line (E4); lines go upward
    line_t = 1.7
    for i in range(5):
        y = staff_bottom - i * spacing
        cv.fill_rect(staff_x0, y - line_t / 2, staff_x1 - staff_x0, line_t, STAFF)
    # opening barline (thin-thick) and closing double bar
    cv.fill_rect(staff_x0, staff_bottom - 4 * spacing, 2.0, 4 * spacing, STAFF)
    cv.fill_rect(staff_x0 + 5, staff_bottom - 4 * spacing, 6.0, 4 * spacing, STAFF)
    cv.fill_rect(staff_x1 - 8, staff_bottom - 4 * spacing, 2.0, 4 * spacing, STAFF)
    cv.fill_rect(staff_x1 - 2, staff_bottom - 4 * spacing, 2.0, 4 * spacing, STAFF)
    draw_clef(cv, staff_x0 + 18, staff_bottom, spacing, INK)

    note_x0, note_x1 = 252, W - 168
    xs = [note_x0 + (note_x1 - note_x0) * i / (len(NOTES) - 1) for i in range(len(NOTES))]

    # mid barline midway between the 4th and 5th notes
    mid_x = (xs[3] + xs[4]) / 2
    cv.fill_rect(mid_x - 1, staff_bottom - 4 * spacing, 2.0, 4 * spacing, STAFF)

    for (name, step, beats), x in zip(NOTES, xs):
        y = staff_bottom - step * spacing / 2.0
        # ledger lines
        if step <= -2:
            for ls in range(-2, step - 1, -2):
                ly = staff_bottom - ls * spacing / 2.0
                cv.fill_rect(x - spacing * 0.95, ly - line_t / 2, spacing * 1.9, line_t, STAFF)
        if step >= 10:
            for ls in range(10, step + 1, 2):
                ly = staff_bottom - ls * spacing / 2.0
                cv.fill_rect(x - spacing * 0.95, ly - line_t / 2, spacing * 1.9, line_t, STAFF)
        stem_up = step < 4
        flagged = beats < 1.0
        color = NOTE_HALF if flagged else NOTE_FULL
        draw_note(cv, x, y, spacing, stem_up, flagged, color)

    # -- labels under the staff ---------------------------------------------
    label_y = staff_bottom + 74
    for (name, step, beats), x in zip(NOTES, xs):
        cv.text(name, x, label_y, 36, INK, align="center", weight=1.15)
        dur = "1 beat" if beats >= 1.0 else "1/2 beat"
        cv.text(dur, x, label_y + 32, 20, INK_SOFT, align="center")

    # -- sequence strip -------------------------------------------------------
    seq = " · ".join(n[0] for n in NOTES)
    band_y = 826
    cv.fill_rect(120, band_y - 44, W - 240, 1.2, GOLD_LINE)
    cv.fill_rect(120, band_y + 26, W - 240, 1.2, GOLD_LINE)
    cv.text(seq, cx, band_y + 12, 40, INK, tracking=0.8, align="center")

    # -- footer ---------------------------------------------------------------
    cv.text("Prelude Pass No. %d · symphony-opus.pages.dev" % MELODY_NO,
            cx, 922, 23, INK_SOFT, tracking=0.5, align="center")

    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    if not os.path.isdir(out_dir):
        try:
            os.makedirs(out_dir, exist_ok=True)
        except OSError:
            out_dir = "out"
            os.makedirs(out_dir, exist_ok=True)
    cv = render()
    rgb, w, h = cv.downscale()
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, rgb, w, h)
    print("wrote %s (%dx%d, %d bytes)" % (path, w, h, size))
    return 0


if __name__ == "__main__":
    sys.exit(main())
