#!/usr/bin/env python3
"""Render a deterministic one-image scene: The Fridge at 3 A.M.

The program uses only the Python standard library. It draws into an RGB
canvas, embeds a compact 5x7 bitmap font, and writes a valid PNG with a
hand-rolled encoder. Output is placed in OUT_DIR (default: /output).
"""

import math
import os
import struct
import zlib

W = 1024
H = 768
OUT_NAME = "entry.png"

# Palette
KITCHEN_DARK = (18, 20, 28)
KITCHEN_DARK2 = (28, 30, 40)
FLOOR = (35, 32, 30)
FRIDGE_OUTER = (210, 218, 225)
FRIDGE_OUTER_DARK = (170, 180, 190)
FRIDGE_INNER = (245, 238, 210)   # warm lit interior
FRIDGE_INNER_SHADOW = (225, 214, 180)
FRIDGE_WALL = (235, 226, 196)
SHELF = (200, 205, 210)
SHELF_SHADOW = (160, 168, 175)
DOOR_INNER = (220, 228, 235)
DOOR_EDGE = (185, 195, 205)
GLOW = (255, 248, 200)
GLOW2 = (255, 240, 170)
BULB = (255, 255, 230)
BULB_HOT = (255, 245, 180)
WIRE = (120, 120, 120)

INK = (30, 30, 35)
WHITE = (255, 255, 255)
RED = (210, 60, 60)
DARK_RED = (150, 40, 40)
BLUE = (70, 130, 200)
DARK_BLUE = (40, 80, 140)
GREEN = (90, 160, 80)
DARK_GREEN = (50, 110, 50)
YELLOW = (240, 200, 80)
ORANGE = (235, 150, 60)
PINK = (235, 170, 170)
BROWN = (140, 95, 60)
CREAM = (250, 245, 230)
GRAY = (150, 150, 155)
LIGHT_GRAY = (210, 210, 215)
MILK_WHITE = (245, 245, 250)
MILK_BLUE = (80, 140, 210)
PIZZA_CRUST = (225, 180, 110)
PIZZA_CHEESE = (255, 225, 120)
PIZZA_SAUCE = (200, 70, 50)
PICKLE_GREEN = (120, 180, 90)
PICKLE_DARK = (70, 130, 60)
JAR_GLASS = (200, 225, 235)
JAR_LID = (160, 170, 175)
CHEESE = (255, 210, 90)
CHEESE_DARK = (230, 180, 60)
TUPPERWARE = (180, 220, 255)
TUPPERWARE_LID = (120, 170, 220)
TUPPERWARE_DARK = (100, 150, 200)
SHADOW = (60, 55, 40)

IMG = bytearray(W * H * 3)


# ---------------------------------------------------------------------------
# Primitive drawing
# ---------------------------------------------------------------------------

def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def put_pixel(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        IMG[i] = color[0]
        IMG[i + 1] = color[1]
        IMG[i + 2] = color[2]


def fill_rect(x, y, w, h, color):
    x0 = max(0, int(x))
    y0 = max(0, int(y))
    x1 = min(W, int(x + w))
    y1 = min(H, int(y + h))
    if x1 <= x0 or y1 <= y0:
        return
    row = bytes(color) * (x1 - x0)
    for yy in range(y0, y1):
        start = (yy * W + x0) * 3
        IMG[start:start + len(row)] = row


def draw_rect_outline(x, y, w, h, color, t=2):
    fill_rect(x, y, w, t, color)
    fill_rect(x, y + h - t, w, t, color)
    fill_rect(x, y, t, h, color)
    fill_rect(x + w - t, y, t, h, color)


def fill_circle(cx, cy, r, color):
    x0 = int(math.floor(cx - r))
    x1 = int(math.ceil(cx + r))
    y0 = int(math.floor(cy - r))
    y1 = int(math.ceil(cy + r))
    rr = r * r
    for yy in range(y0, y1 + 1):
        dy = yy + 0.5 - cy
        if abs(dy) > r:
            continue
        dx = math.sqrt(max(0.0, rr - dy * dy))
        xa = int(math.ceil(cx - dx - 0.5))
        xb = int(math.floor(cx + dx - 0.5))
        if xb >= xa:
            fill_rect(xa, yy, xb - xa + 1, 1, color)


def fill_ellipse(cx, cy, rx, ry, color):
    x0 = int(math.floor(cx - rx))
    x1 = int(math.ceil(cx + rx))
    y0 = int(math.floor(cy - ry))
    y1 = int(math.ceil(cy + ry))
    rx2 = rx * rx
    ry2 = ry * ry
    for yy in range(y0, y1 + 1):
        dy = (yy + 0.5 - cy)
        if abs(dy) > ry:
            continue
        # (dx/rx)^2 + (dy/ry)^2 <= 1
        t = 1.0 - (dy * dy) / ry2
        if t < 0:
            continue
        dx = rx * math.sqrt(t)
        xa = int(math.ceil(cx - dx - 0.5))
        xb = int(math.floor(cx + dx - 0.5))
        if xb >= xa:
            fill_rect(xa, yy, xb - xa + 1, 1, color)


def fill_poly(points, color):
    pts = [(float(px), float(py)) for px, py in points]
    if len(pts) < 3:
        return
    y_min = max(0, int(math.floor(min(py for _, py in pts))))
    y_max = min(H - 1, int(math.ceil(max(py for _, py in pts))))
    n = len(pts)
    for yy in range(y_min, y_max + 1):
        sy = yy + 0.5
        xs = []
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= sy < y2) or (y2 <= sy < y1):
                xs.append(x1 + (sy - y1) * (x2 - x1) / (y2 - y1))
        if len(xs) < 2:
            continue
        xs.sort()
        for j in range(0, len(xs) - 1, 2):
            xa = int(math.ceil(xs[j] - 0.5))
            xb = int(math.floor(xs[j + 1] - 0.5))
            if xb >= xa:
                fill_rect(xa, yy, xb - xa + 1, 1, color)


def draw_line(x1, y1, x2, y2, color, width=1):
    x1 = int(round(x1))
    y1 = int(round(y1))
    x2 = int(round(x2))
    y2 = int(round(y2))
    dx = abs(x2 - x1)
    sx = 1 if x1 < x2 else -1
    dy = -abs(y2 - y1)
    sy = 1 if y1 < y2 else -1
    err = dx + dy
    half = max(0, width // 2)
    while True:
        if width <= 1:
            put_pixel(x1, y1, color)
        else:
            fill_rect(x1 - half, y1 - half, width, width, color)
        if x1 == x2 and y1 == y2:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x1 += sx
        if e2 <= dx:
            err += dx
            y1 += sy


def blend(c1, c2, amount):
    anti = 1.0 - amount
    return (
        int(c1[0] * anti + c2[0] * amount),
        int(c1[1] * anti + c2[1] * amount),
        int(c1[2] * anti + c2[2] * amount),
    )


def mix_pixel(x, y, color, amount):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        base = (IMG[i], IMG[i + 1], IMG[i + 2])
        c = blend(base, color, amount)
        IMG[i] = c[0]
        IMG[i + 1] = c[1]
        IMG[i + 2] = c[2]


def fill_circle_blend(cx, cy, r, color, amount):
    x0 = int(math.floor(cx - r))
    x1 = int(math.ceil(cx + r))
    y0 = int(math.floor(cy - r))
    y1 = int(math.ceil(cy + r))
    rr = r * r
    for yy in range(y0, y1 + 1):
        dy = yy + 0.5 - cy
        if abs(dy) > r:
            continue
        dx = math.sqrt(max(0.0, rr - dy * dy))
        xa = int(math.ceil(cx - dx - 0.5))
        xb = int(math.floor(cx + dx - 0.5))
        for xx in range(xa, xb + 1):
            mix_pixel(xx, yy, color, amount)


# ---------------------------------------------------------------------------
# 5x7 bitmap font
# ---------------------------------------------------------------------------

FONT = {
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "J": ("00111", "00010", "00010", "00010", "10010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "01100", "00100"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    "'": ("00100", "00100", "00000", "00000", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
}


def text_width(text, scale):
    if not text:
        return 0
    return (len(text) * 6 - 1) * scale


def draw_text(x, y, text, scale, color):
    text = text.upper()
    cx = int(round(x))
    cy = int(round(y))
    for ch in text:
        glyph = FONT.get(ch)
        if glyph is None:
            raise ValueError("unsupported glyph: %r" % ch)
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    fill_rect(cx + col * scale, cy + row * scale, scale, scale, color)
        cx += 6 * scale
    return text_width(text, scale)


# ---------------------------------------------------------------------------
# Scene drawing
# ---------------------------------------------------------------------------

def draw_kitchen_background():
    # Dark kitchen wall
    fill_rect(0, 0, W, H, KITCHEN_DARK)
    # subtle vertical gradient-like bands for depth
    for y in range(0, H, 4):
        shade = blend(KITCHEN_DARK, KITCHEN_DARK2, (y % 40) / 80.0)
        fill_rect(0, y, W, 4, shade)
    # faint counter/floor line behind fridge
    fill_rect(0, 700, W, 68, FLOOR)
    draw_line(0, 700, W, 700, (55, 50, 45), 2)
    # faint kitchen cabinet outlines in darkness (just to say "kitchen")
    draw_rect_outline(40, 120, 110, 180, (40, 42, 55), 2)
    draw_rect_outline(40, 320, 110, 120, (40, 42, 55), 2)
    fill_rect(92, 200, 6, 20, (55, 58, 70))
    fill_rect(92, 370, 6, 20, (55, 58, 70))
    # faint window moonlight on far left (no text)
    fill_rect(60, 80, 70, 90, (30, 36, 55))
    draw_rect_outline(60, 80, 70, 90, (50, 58, 80), 2)
    draw_line(95, 80, 95, 170, (50, 58, 80), 2)
    draw_line(60, 125, 130, 125, (50, 58, 80), 2)
    fill_circle(95, 110, 10, (220, 225, 235))


def draw_fridge():
    # Outer fridge body (cabinet)
    # shadow behind fridge
    fill_rect(150, 50, 860, 680, (10, 10, 14))
    # main fridge box (interior cavity visible)
    fill_rect(170, 60, 590, 640, FRIDGE_OUTER_DARK)
    # interior opening
    fill_rect(190, 80, 550, 600, FRIDGE_INNER)
    # warm interior wall shading
    fill_rect(190, 80, 550, 600, FRIDGE_INNER)
    # subtle darker corners inside
    for i in range(60):
        c = blend(FRIDGE_INNER, FRIDGE_INNER_SHADOW, i / 120.0)
        # top gradient
        fill_rect(190, 80 + i, 550, 1, c)
    # bottom interior shadow
    fill_rect(190, 620, 550, 60, FRIDGE_INNER_SHADOW)
    # inner side walls for depth
    fill_rect(190, 80, 18, 600, FRIDGE_WALL)
    fill_rect(722, 80, 18, 600, FRIDGE_INNER_SHADOW)

    # Shelves
    # top shelf (under bulb area) - small
    shelf_color = SHELF
    shelf_shadow = SHELF_SHADOW
    # shelf 1 (upper middle)
    fill_rect(208, 300, 514, 16, shelf_color)
    fill_rect(208, 316, 514, 4, shelf_shadow)
    # shelf 2 (lower middle) - main meeting floor
    fill_rect(208, 470, 514, 16, shelf_color)
    fill_rect(208, 486, 514, 4, shelf_shadow)
    # bottom floor of fridge
    fill_rect(208, 640, 514, 20, shelf_color)
    fill_rect(208, 660, 514, 6, shelf_shadow)

    # shelf lip highlights
    draw_line(208, 300, 722, 300, (230, 235, 240), 1)
    draw_line(208, 470, 722, 470, (230, 235, 240), 1)
    draw_line(208, 640, 722, 640, (230, 235, 240), 1)

    # Fridge frame border (front face)
    draw_rect_outline(170, 60, 590, 640, FRIDGE_OUTER_DARK, 6)
    draw_rect_outline(176, 66, 578, 628, (140, 150, 160), 2)

    # Door (opened to the right, showing inner side)
    # door outer edge
    fill_rect(740, 60, 230, 640, DOOR_EDGE)
    fill_rect(750, 70, 210, 620, DOOR_INNER)
    # door inner panel recesses (shelves on door)
    draw_rect_outline(770, 120, 170, 90, (170, 182, 192), 3)
    fill_rect(773, 123, 164, 84, (228, 235, 242))
    draw_rect_outline(770, 260, 170, 90, (170, 182, 192), 3)
    fill_rect(773, 263, 164, 84, (228, 235, 242))
    draw_rect_outline(770, 420, 170, 120, (170, 182, 192), 3)
    fill_rect(773, 423, 164, 114, (228, 235, 242))
    # door handle (on outer edge side)
    fill_rect(950, 300, 10, 140, (150, 160, 170))
    fill_rect(952, 302, 6, 136, (190, 200, 210))
    # door hinge/edge shadow
    fill_rect(740, 60, 10, 640, (150, 160, 170))

    # door top/bottom thickness hint
    fill_rect(740, 60, 230, 8, (170, 180, 190))
    fill_rect(740, 692, 230, 8, (150, 160, 170))


def draw_light_glow():
    # Warm glow from bulb at top center of fridge interior.
    # IMPORTANT: keep glow contained to the fridge interior so no arcs appear
    # on the dark kitchen wall (which looked like strange floating rainbows).
    cx, cy = 465, 132
    interior_x0, interior_x1 = 192, 738
    interior_y0, interior_y1 = 82, 678

    def glow_pixel(x, y, color, amount):
        if interior_x0 <= x < interior_x1 and interior_y0 <= y < interior_y1:
            mix_pixel(x, y, color, amount)

    def glow_circle(gcx, gcy, r, color, amount):
        x0 = int(math.floor(gcx - r))
        x1 = int(math.ceil(gcx + r))
        y0 = int(math.floor(gcy - r))
        y1 = int(math.ceil(gcy + r))
        rr = r * r
        for yy in range(y0, y1 + 1):
            if yy < interior_y0 or yy >= interior_y1:
                continue
            dy = yy + 0.5 - gcy
            if abs(dy) > r:
                continue
            dx = math.sqrt(max(0.0, rr - dy * dy))
            xa = int(math.ceil(gcx - dx - 0.5))
            xb = int(math.floor(gcx + dx - 0.5))
            if xa < interior_x0:
                xa = interior_x0
            if xb >= interior_x1:
                xb = interior_x1 - 1
            for xx in range(xa, xb + 1):
                glow_pixel(xx, yy, color, amount)

    # Soft warm pool centered around the bulb and spilling down to the meeting shelf.
    for r, a in [(240, 0.06), (200, 0.07), (160, 0.09), (125, 0.11), (95, 0.13), (65, 0.16)]:
        glow_circle(cx, cy + 10, r, GLOW, a)

    # Downward light cone / pool to brighten the middle shelf meeting area (focal point).
    for i in range(26):
        yy = 120 + i * 14
        half = 55 + i * 14
        alpha = 0.055 * (1.0 - i / 28.0)
        if alpha <= 0:
            continue
        x0 = max(interior_x0, int(cx - half))
        x1 = min(interior_x1 - 1, int(cx + half))
        for xx in range(x0, x1, 2):
            glow_pixel(xx, yy, GLOW2, alpha)

    # Extra warm emphasis on the meeting shelf zone.
    for yy in range(360, 500):
        t = 1.0 - abs(yy - 430) / 90.0
        if t < 0:
            continue
        alpha = 0.05 * t
        for xx in range(240, 700, 2):
            glow_pixel(xx, yy, (255, 244, 190), alpha)

    # bulb housing
    fill_rect(cx - 45, 82, 90, 28, (220, 220, 210))
    fill_rect(cx - 45, 82, 90, 4, (190, 190, 180))
    draw_rect_outline(cx - 45, 82, 90, 28, (160, 160, 150), 2)
    # bulb (the source)
    fill_ellipse(cx, 120, 28, 16, BULB)
    fill_ellipse(cx, 120, 22, 12, BULB_HOT)
    fill_ellipse(cx, 118, 12, 7, (255, 255, 245))
    # little wire/base
    fill_rect(cx - 10, 108, 20, 6, WIRE)


def draw_clock():
    # Digital clock on the inside back wall, top right area
    # This is the ONLY time/date text in the image.
    x, y, w, h = 585, 150, 120, 54
    # clock body
    fill_rect(x + 3, y + 3, w, h, (120, 110, 80))  # shadow
    fill_rect(x, y, w, h, (40, 40, 45))
    draw_rect_outline(x, y, w, h, (20, 20, 22), 2)
    fill_rect(x + 6, y + 6, w - 12, h - 12, (15, 35, 25))
    # display glow
    fill_rect(x + 8, y + 8, w - 16, h - 16, (20, 60, 40))
    # text "3:00 AM" - exact required string
    txt = "3:00 AM"
    scale = 2
    tw = text_width(txt, scale)
    tx = x + (w - tw) // 2
    ty = y + (h - 7 * scale) // 2
    # glow behind digits
    draw_text(tx + 1, ty + 1, txt, scale, (40, 120, 70))
    draw_text(tx, ty, txt, scale, (120, 255, 140))
    # small mounting nub
    fill_rect(x + w // 2 - 6, y - 4, 12, 4, (80, 80, 85))


def draw_speech_bubble():
    # Speech bubble from the chair (leftover container on podium)
    bx, by, bw, bh = 245, 175, 280, 58
    # bubble shadow
    fill_rect(bx + 3, by + 3, bw, bh, (120, 110, 85))
    fill_rect(bx, by, bw, bh, WHITE)
    draw_rect_outline(bx, by, bw, bh, INK, 2)
    # tail pointing down directly at the tupperware chair's lid/head
    # chair is centered at x=375, lid top around y=340
    tail = [(344, by + bh), (374, by + bh), (372, 340)]
    tail_shadow = [(347, by + bh + 2), (377, by + bh + 2), (375, 342)]
    fill_poly(tail_shadow, (120, 110, 85))
    fill_poly(tail, WHITE)
    # cover tail border overlap
    draw_line(346, by + bh - 1, 372, by + bh - 1, WHITE, 2)
    draw_line(344, by + bh, 372, 340, INK, 2)
    draw_line(374, by + bh, 372, 340, INK, 2)
    # text
    txt = "WHO ATE JERRY?"
    scale = 3
    tw = text_width(txt, scale)
    tx = bx + (bw - tw) // 2
    ty = by + (bh - 7 * scale) // 2
    draw_text(tx, ty, txt, scale, INK)


def draw_face(cx, cy, eye_dx=10, eye_y=-2, mood="neutral", scale=1):
    # simple dot eyes + brows. scale affects sizes.
    e = max(2, 2 * scale)
    # eyes
    fill_rect(int(cx - eye_dx - e // 2), int(cy + eye_y - e // 2), e, e, INK)
    fill_rect(int(cx + eye_dx - e // 2), int(cy + eye_y - e // 2), e, e, INK)
    # brows / mouth by mood
    bw = 8 * scale
    bh = 2 * scale
    if mood == "angry":
        # angry brows slanted down toward center
        draw_line(cx - eye_dx - bw // 2, cy + eye_y - 8 * scale, cx - eye_dx + bw // 2, cy + eye_y - 5 * scale, INK, max(1, scale))
        draw_line(cx + eye_dx - bw // 2, cy + eye_y - 5 * scale, cx + eye_dx + bw // 2, cy + eye_y - 8 * scale, INK, max(1, scale))
        # mouth frown
        draw_line(cx - 5 * scale, cy + 8 * scale, cx, cy + 6 * scale, INK, max(1, scale))
        draw_line(cx, cy + 6 * scale, cx + 5 * scale, cy + 8 * scale, INK, max(1, scale))
    elif mood == "guilty":
        # raised worried brows
        draw_line(cx - eye_dx - bw // 2, cy + eye_y - 8 * scale, cx - eye_dx + bw // 2, cy + eye_y - 9 * scale, INK, max(1, scale))
        draw_line(cx + eye_dx - bw // 2, cy + eye_y - 9 * scale, cx + eye_dx + bw // 2, cy + eye_y - 8 * scale, INK, max(1, scale))
        # wavy mouth
        draw_line(cx - 5 * scale, cy + 8 * scale, cx + 5 * scale, cy + 8 * scale, INK, max(1, scale))
    elif mood == "bored":
        # flat brows
        fill_rect(int(cx - eye_dx - bw // 2), int(cy + eye_y - 8 * scale), bw, max(1, scale), INK)
        fill_rect(int(cx + eye_dx - bw // 2), int(cy + eye_y - 8 * scale), bw, max(1, scale), INK)
        # straight mouth
        fill_rect(int(cx - 5 * scale), int(cy + 9 * scale), 10 * scale, max(1, scale), INK)
    elif mood == "alarmed":
        # high arched brows
        draw_line(cx - eye_dx - bw // 2, cy + eye_y - 7 * scale, cx - eye_dx, cy + eye_y - 10 * scale, INK, max(1, scale))
        draw_line(cx - eye_dx, cy + eye_y - 10 * scale, cx - eye_dx + bw // 2, cy + eye_y - 7 * scale, INK, max(1, scale))
        draw_line(cx + eye_dx - bw // 2, cy + eye_y - 7 * scale, cx + eye_dx, cy + eye_y - 10 * scale, INK, max(1, scale))
        draw_line(cx + eye_dx, cy + eye_y - 10 * scale, cx + eye_dx + bw // 2, cy + eye_y - 7 * scale, INK, max(1, scale))
        # small O mouth
        fill_rect(int(cx - 2 * scale), int(cy + 7 * scale), 4 * scale, 4 * scale, INK)
        fill_rect(int(cx - 1 * scale), int(cy + 8 * scale), 2 * scale, 2 * scale, WHITE)
    elif mood == "stern":
        # flat stern brows
        fill_rect(int(cx - eye_dx - bw // 2), int(cy + eye_y - 7 * scale), bw, max(2, scale), INK)
        fill_rect(int(cx + eye_dx - bw // 2), int(cy + eye_y - 7 * scale), bw, max(2, scale), INK)
        # firm mouth
        fill_rect(int(cx - 6 * scale), int(cy + 8 * scale), 12 * scale, max(2, scale), INK)
    elif mood == "smug":
        draw_line(cx - eye_dx - bw // 2, cy + eye_y - 7 * scale, cx - eye_dx + bw // 2, cy + eye_y - 7 * scale, INK, max(1, scale))
        draw_line(cx + eye_dx - bw // 2, cy + eye_y - 8 * scale, cx + eye_dx + bw // 2, cy + eye_y - 6 * scale, INK, max(1, scale))
        draw_line(cx - 4 * scale, cy + 8 * scale, cx + 4 * scale, cy + 7 * scale, INK, max(1, scale))


def draw_crate(x, y, w, h):
    # wooden crate/podium. (x,y) is top-left
    fill_rect(x + 3, y + 3, w, h, (90, 70, 45))  # shadow
    fill_rect(x, y, w, h, BROWN)
    draw_rect_outline(x, y, w, h, (80, 55, 35), 2)
    # planks
    for i in range(1, 4):
        yy = y + i * h // 4
        draw_line(x, yy, x + w, yy, (100, 65, 40), 1)
    # cross braces
    draw_line(x + 4, y + 4, x + w - 4, y + h - 4, (110, 75, 45), 2)
    draw_line(x + w - 4, y + 4, x + 4, y + h - 4, (110, 75, 45), 2)
    # top edge highlight
    fill_rect(x, y, w, 3, (170, 120, 75))


def draw_tupperware_chair(x, y):
    # The meeting leader: leftover container on podium.
    # (x,y) is bottom-center base reference point (sits on crate)
    # Container body
    bw, bh = 110, 70
    bx = x - bw // 2
    by = y - bh
    # shadow
    fill_rect(bx + 4, by + 6, bw, bh, (170, 160, 130))
    # body
    fill_rect(bx, by, bw, bh, TUPPERWARE)
    draw_rect_outline(bx, by, bw, bh, TUPPERWARE_DARK, 2)
    # lid
    fill_rect(bx - 6, by - 14, bw + 12, 18, TUPPERWARE_LID)
    draw_rect_outline(bx - 6, by - 14, bw + 12, 18, TUPPERWARE_DARK, 2)
    # lid handle bump
    fill_rect(x - 12, by - 20, 24, 8, TUPPERWARE_DARK)
    fill_rect(x - 10, by - 18, 20, 4, TUPPERWARE_LID)
    # leftovers inside (noodles/sauce visible through hint) - just a window
    fill_rect(bx + 10, by + 18, bw - 20, bh - 28, (230, 200, 150))
    draw_rect_outline(bx + 10, by + 18, bw - 20, bh - 28, TUPPERWARE_DARK, 1)
    # noodle squiggles
    draw_line(bx + 18, by + 30, bx + 35, by + 40, (220, 160, 80), 2)
    draw_line(bx + 35, by + 40, bx + 55, by + 30, (220, 160, 80), 2)
    draw_line(bx + 55, by + 30, bx + 75, by + 40, (220, 160, 80), 2)
    draw_line(bx + 25, by + 45, bx + 45, by + 35, (200, 120, 60), 2)
    draw_line(bx + 50, by + 45, bx + 70, by + 36, (200, 120, 60), 2)
    # red sauce blob
    fill_circle(bx + 50, by + 42, 5, PIZZA_SAUCE)

    # face on the front of container
    draw_face(x, by + 38, eye_dx=14, eye_y=-2, mood="angry", scale=2)

    # Arms: simple thick bent lines so they read clearly at thumbnail size.
    # left arm on hip
    draw_line(bx + 2, by + 42, bx - 22, by + 30, TUPPERWARE_DARK, 6)
    draw_line(bx - 22, by + 30, bx - 14, by + 54, TUPPERWARE_DARK, 6)
    fill_circle(bx - 14, by + 54, 4, TUPPERWARE_DARK)
    # right arm pointing accusingly at the audience (toward cheese)
    draw_line(bx + bw - 2, by + 38, bx + bw + 28, by + 18, TUPPERWARE_DARK, 6)
    draw_line(bx + bw + 28, by + 18, bx + bw + 72, by + 24, TUPPERWARE_DARK, 6)
    # pointing hand/finger
    fill_circle(bx + bw + 74, by + 24, 5, TUPPERWARE_DARK)
    fill_rect(bx + bw + 74, by + 21, 10, 5, TUPPERWARE_DARK)


def draw_pizza_slice(x, y):
    # Pizza slice sitting on shelf, facing left (toward chair)
    # (x,y) is bottom-center on shelf
    # slice pointing up
    pts = [(x, y - 85), (x - 45, y), (x + 45, y)]
    # shadow
    shadow_pts = [(p[0] + 4, p[1] + 4) for p in pts]
    fill_poly(shadow_pts, (180, 165, 120))
    fill_poly(pts, PIZZA_CHEESE)
    # crust at bottom
    fill_rect(x - 47, y - 12, 94, 16, PIZZA_CRUST)
    draw_rect_outline(x - 47, y - 12, 94, 16, (190, 140, 70), 2)
    # crust bumps
    for bx in range(x - 40, x + 45, 14):
        fill_circle(bx, y - 10, 5, (235, 190, 120))
    # sauce/pepperoni
    fill_circle(x - 10, y - 40, 8, PIZZA_SAUCE)
    fill_circle(x + 15, y - 30, 8, PIZZA_SAUCE)
    fill_circle(x, y - 60, 7, PIZZA_SAUCE)
    # cheese drips
    fill_circle(x - 20, y - 25, 4, (255, 235, 150))
    fill_circle(x + 20, y - 50, 4, (255, 235, 150))
    # outline
    draw_line(pts[0][0], pts[0][1], pts[1][0], pts[1][1], (200, 150, 70), 2)
    draw_line(pts[0][0], pts[0][1], pts[2][0], pts[2][1], (200, 150, 70), 2)
    # face
    draw_face(x, y - 38, eye_dx=10, eye_y=-2, mood="bored", scale=1)
    # little feet
    fill_rect(x - 18, y, 8, 8, PIZZA_CRUST)
    fill_rect(x + 10, y, 8, 8, PIZZA_CRUST)


def draw_cheese_wedge(x, y):
    # Cheese wedge sitting on shelf, facing left
    # (x,y) bottom-center
    # wedge shape
    pts = [(x - 50, y), (x + 50, y), (x + 35, y - 60), (x - 35, y - 60)]
    shadow_pts = [(p[0] + 4, p[1] + 4) for p in pts]
    fill_poly(shadow_pts, (180, 165, 110))
    fill_poly(pts, CHEESE)
    # top rind
    fill_rect(x - 37, y - 68, 74, 12, CHEESE_DARK)
    draw_rect_outline(x - 37, y - 68, 74, 12, (200, 150, 40), 2)
    # holes
    fill_circle(x - 20, y - 30, 7, CHEESE_DARK)
    fill_circle(x - 18, y - 28, 5, (245, 225, 130))
    fill_circle(x + 15, y - 20, 6, CHEESE_DARK)
    fill_circle(x + 17, y - 18, 4, (245, 225, 130))
    fill_circle(x + 5, y - 45, 5, CHEESE_DARK)
    fill_circle(x + 6, y - 44, 3, (245, 225, 130))
    # A bite missing from the side (the evidence!) - makes "who ate jerry" funnier
    bite_cx, bite_cy = x + 40, y - 50
    fill_circle(bite_cx, bite_cy, 10, FRIDGE_INNER)
    fill_circle(bite_cx - 4, bite_cy - 7, 5, FRIDGE_INNER)
    fill_circle(bite_cx - 4, bite_cy + 7, 5, FRIDGE_INNER)
    # crumbs near bite
    fill_rect(x + 52, y - 10, 3, 3, CHEESE_DARK)
    fill_rect(x + 58, y - 6, 2, 2, CHEESE_DARK)
    fill_rect(x + 48, y - 4, 2, 2, CHEESE_DARK)
    # outline
    draw_line(pts[0][0], pts[0][1], pts[1][0], pts[1][1], (200, 160, 50), 2)
    draw_line(pts[1][0], pts[1][1], pts[2][0], pts[2][1], (200, 160, 50), 2)
    draw_line(pts[2][0], pts[2][1], pts[3][0], pts[3][1], (200, 160, 50), 2)
    draw_line(pts[3][0], pts[3][1], pts[0][0], pts[0][1], (200, 160, 50), 2)
    # face (guilty because of the bite)
    draw_face(x - 2, y - 32, eye_dx=11, eye_y=-2, mood="guilty", scale=1)
    # sweat drop
    fill_circle(x + 18, y - 42, 3, (180, 220, 255))
    fill_poly([(x + 18, y - 48), (x + 15, y - 42), (x + 21, y - 42)], (180, 220, 255))
    # feet
    fill_rect(x - 20, y, 8, 7, CHEESE_DARK)
    fill_rect(x + 12, y, 8, 7, CHEESE_DARK)


def draw_pickle_jar(x, y):
    # Pickle jar in audience, sitting on shelf
    # (x,y) bottom-center
    bw, bh = 60, 90
    bx = x - bw // 2
    by = y - bh
    # shadow
    fill_rect(bx + 4, by + 6, bw, bh, (170, 160, 130))
    # jar body (glass)
    fill_rect(bx, by + 10, bw, bh - 10, JAR_GLASS)
    draw_rect_outline(bx, by + 10, bw, bh - 10, (140, 170, 185), 2)
    # lid
    fill_rect(bx - 4, by - 6, bw + 8, 20, JAR_LID)
    draw_rect_outline(bx - 4, by - 6, bw + 8, 20, (120, 130, 135), 2)
    # lid ridges
    for rx in range(bx, bx + bw + 4, 6):
        draw_line(rx, by - 4, rx, by + 12, (140, 150, 155), 1)
    # brine
    fill_rect(bx + 3, by + 35, bw - 6, bh - 38, (190, 220, 170))
    # pickles inside
    fill_ellipse(x - 10, y - 30, 8, 18, PICKLE_GREEN)
    fill_ellipse(x - 10, y - 30, 5, 14, (150, 200, 110))
    fill_ellipse(x + 10, y - 25, 8, 20, PICKLE_DARK)
    fill_ellipse(x + 10, y - 25, 5, 16, PICKLE_GREEN)
    fill_ellipse(x, y - 20, 7, 16, PICKLE_GREEN)
    # bumps on pickles
    for py in range(int(y - 45), int(y - 10), 6):
        put_pixel(int(x - 14), py, PICKLE_DARK)
        put_pixel(int(x + 15), py, (60, 110, 50))
    # glass shine
    fill_rect(bx + 6, by + 18, 4, 30, (230, 245, 250))
    # face on jar front
    draw_face(x, by + 45, eye_dx=10, eye_y=-2, mood="alarmed", scale=1)
    # feet
    fill_rect(x - 16, y, 8, 6, (140, 150, 155))
    fill_rect(x + 8, y, 8, 6, (140, 150, 155))


def draw_milk_carton_guard(x, y):
    # Milk carton standing guard by the door edge, peeking out.
    # (x,y) bottom-center
    bw, bh = 80, 140
    bx = x - bw // 2
    by = y - bh
    # shadow
    fill_rect(bx + 5, by + 5, bw, bh, (130, 130, 140))
    # carton body
    fill_rect(bx, by + 30, bw, bh - 30, MILK_WHITE)
    draw_rect_outline(bx, by + 30, bw, bh - 30, (180, 180, 190), 2)
    # gable top
    fill_poly([(bx, by + 30), (bx + bw, by + 30), (x, by)], MILK_WHITE)
    draw_line(bx, by + 30, x, by, (180, 180, 190), 2)
    draw_line(bx + bw, by + 30, x, by, (180, 180, 190), 2)
    # top fold
    fill_rect(x - 6, by + 4, 12, 28, (230, 230, 240))
    draw_rect_outline(x - 6, by + 4, 12, 28, (180, 180, 190), 1)
    # blue stripe label area (no text!)
    fill_rect(bx + 6, by + 70, bw - 12, 35, MILK_BLUE)
    draw_rect_outline(bx + 6, by + 70, bw - 12, 35, DARK_BLUE, 2)
    # simple milk drop icon on label (not text)
    fill_circle(x, by + 86, 8, WHITE)
    fill_poly([(x, by + 74), (x - 7, by + 87), (x + 7, by + 87)], WHITE)
    fill_circle(x, by + 87, 6, WHITE)

    # face (stern guard)
    draw_face(x, by + 52, eye_dx=12, eye_y=-2, mood="stern", scale=2)

    # arms crossed / guarding pose
    # left arm
    draw_line(bx, by + 75, bx - 20, by + 95, (200, 200, 210), 4)
    draw_line(bx - 20, by + 95, bx + 10, by + 105, (200, 200, 210), 4)
    # right arm
    draw_line(bx + bw, by + 75, bx + bw + 15, by + 95, (200, 200, 210), 4)
    draw_line(bx + bw + 15, by + 95, bx + bw - 10, by + 105, (200, 200, 210), 4)

    # feet
    fill_rect(x - 22, y, 12, 8, (200, 200, 210))
    fill_rect(x + 10, y, 12, 8, (200, 200, 210))

    # security badge: a clear little star/shield mark (no text)
    badge_cx = bx + bw - 14
    badge_cy = by + 112
    # shield base
    shield = [
        (badge_cx - 9, badge_cy - 8),
        (badge_cx + 9, badge_cy - 8),
        (badge_cx + 9, badge_cy + 2),
        (badge_cx, badge_cy + 12),
        (badge_cx - 9, badge_cy + 2),
    ]
    fill_poly(shield, YELLOW)
    draw_line(shield[0][0], shield[0][1], shield[1][0], shield[1][1], (170, 130, 30), 2)
    draw_line(shield[1][0], shield[1][1], shield[2][0], shield[2][1], (170, 130, 30), 2)
    draw_line(shield[2][0], shield[2][1], shield[3][0], shield[3][1], (170, 130, 30), 2)
    draw_line(shield[3][0], shield[3][1], shield[4][0], shield[4][1], (170, 130, 30), 2)
    draw_line(shield[4][0], shield[4][1], shield[0][0], shield[0][1], (170, 130, 30), 2)
    # star inside shield
    star = [
        (badge_cx, badge_cy - 5),
        (badge_cx + 2, badge_cy - 1),
        (badge_cx + 6, badge_cy - 1),
        (badge_cx + 3, badge_cy + 2),
        (badge_cx + 4, badge_cy + 6),
        (badge_cx, badge_cy + 3),
        (badge_cx - 4, badge_cy + 6),
        (badge_cx - 3, badge_cy + 2),
        (badge_cx - 6, badge_cy - 1),
        (badge_cx - 2, badge_cy - 1),
    ]
    fill_poly(star, (255, 245, 180))


def draw_sleepy_face(cx, cy, eye_dx=8, eye_y=-1, scale=1):
    # Closed sleepy eyes and a small "z" style mouth line.
    # closed eyes as horizontal lines
    for side in (-1, 1):
        ex = cx + side * eye_dx
        draw_line(ex - 4 * scale, cy + eye_y, ex + 4 * scale, cy + eye_y, INK, max(1, scale))
        # tiny lash down at outer corners
        if side == -1:
            draw_line(ex - 4 * scale, cy + eye_y, ex - 4 * scale, cy + eye_y + 2 * scale, INK, max(1, scale))
        else:
            draw_line(ex + 4 * scale, cy + eye_y, ex + 4 * scale, cy + eye_y + 2 * scale, INK, max(1, scale))
    # peaceful little mouth
    draw_line(cx - 3 * scale, cy + 7 * scale, cx + 3 * scale, cy + 7 * scale, INK, max(1, scale))


def draw_shelf_props():
    # A few background props to sell "fridge interior" but keep them subdued
    # Top shelf: a loaf/bread tin (tan) and a bowl in shadowy background
    # bread loaf on top shelf left - nervous
    jx, jy = 260, 300
    fill_rect(jx - 20, jy - 50, 40, 50, (210, 175, 120))  # loaf body
    draw_rect_outline(jx - 20, jy - 50, 40, 50, (170, 130, 85), 2)
    fill_ellipse(jx, jy - 50, 20, 10, (225, 190, 135))  # rounded top
    draw_line(jx - 20, jy - 50, jx + 20, jy - 50, (170, 130, 85), 1)
    # scoring lines
    draw_line(jx - 8, jy - 56, jx - 6, jy - 44, (185, 145, 95), 1)
    draw_line(jx, jy - 58, jx + 2, jy - 44, (185, 145, 95), 1)
    draw_line(jx + 8, jy - 56, jx + 10, jy - 44, (185, 145, 95), 1)
    # nervous face on the bread
    draw_face(jx, jy - 28, eye_dx=7, eye_y=-1, mood="alarmed", scale=1)

    # bowl on top shelf right
    bx, by = 620, 300
    fill_ellipse(bx, by - 12, 40, 12, (230, 225, 220))
    fill_ellipse(bx, by - 16, 36, 9, (245, 242, 238))
    draw_line(bx - 40, by - 12, bx + 40, by - 12, (190, 185, 180), 1)

    # bottom shelf: butter stick and a small jar
    # butter stick (asleep) - make it a readable character, not a dead prop
    btx, bty = 250, 610
    fill_rect(btx, bty, 70, 28, (250, 235, 150))
    draw_rect_outline(btx, bty, 70, 28, (220, 200, 100), 1)
    fill_rect(btx + 5, bty + 4, 60, 20, (255, 245, 180))
    # butter wrapper corner
    fill_poly([(btx, bty), (btx + 18, bty), (btx, bty + 14)], (245, 245, 245))
    # sleepy face
    draw_sleepy_face(btx + 38, bty + 12, eye_dx=10, eye_y=-1, scale=1)
    # tiny "Z" sleep marks
    draw_line(btx + 60, bty - 10, btx + 66, bty - 10, (180, 200, 220), 1)
    draw_line(btx + 66, bty - 10, btx + 60, bty - 4, (180, 200, 220), 1)
    draw_line(btx + 60, bty - 4, btx + 66, bty - 4, (180, 200, 220), 1)
    draw_line(btx + 68, bty - 18, btx + 76, bty - 18, (160, 185, 210), 1)
    draw_line(btx + 76, bty - 18, btx + 68, bty - 10, (160, 185, 210), 1)
    draw_line(btx + 68, bty - 10, btx + 76, bty - 10, (160, 185, 210), 1)

    # small jar
    fill_rect(560, 595, 40, 45, (180, 210, 190))
    draw_rect_outline(560, 595, 40, 45, (130, 160, 140), 1)
    fill_rect(556, 588, 48, 10, (140, 150, 145))


def draw_door_items():
    # Small items on door shelves to make it feel like a fridge door
    # top door shelf: ketchup-like bottle (no label text)
    bx, by = 835, 210
    fill_rect(bx - 12, by - 55, 24, 45, (200, 50, 40))
    draw_rect_outline(bx - 12, by - 55, 24, 45, (150, 30, 30), 1)
    fill_rect(bx - 8, by - 68, 16, 16, (180, 40, 35))
    fill_rect(bx - 5, by - 74, 10, 8, (160, 35, 30))
    # middle door shelf: small jar
    jx, jy = 870, 350
    fill_rect(jx - 15, jy - 40, 30, 40, (240, 230, 180))
    draw_rect_outline(jx - 15, jy - 40, 30, 40, (200, 190, 140), 1)
    fill_rect(jx - 18, jy - 48, 36, 10, (170, 160, 120))
    # bottom door shelf: can
    cx, cy = 840, 540
    fill_rect(cx - 18, cy - 50, 36, 50, (120, 170, 120))
    draw_rect_outline(cx - 18, cy - 50, 36, 50, (80, 120, 80), 1)
    fill_ellipse(cx, cy - 50, 18, 5, (150, 200, 150))
    fill_ellipse(cx, cy, 18, 5, (90, 140, 90))


def draw_floor_spill_shadow():
    # subtle light spill on kitchen floor from fridge
    for i in range(40):
        alpha = 0.03 * (1.0 - i / 40.0)
        y = 700 + i
        x0 = 220 - i * 2
        x1 = 740 + i * 2
        for x in range(max(0, x0), min(W, x1), 4):
            mix_pixel(x, y, (255, 245, 180), alpha)


def vignette_edges():
    # darken edges of whole image a bit to focus on fridge interior
    # row-wise for speed
    for y in range(H):
        dy = (y - 360) / 400.0
        dy2 = dy * dy
        row_off = y * W * 3
        for x in range(W):
            dx = (x - 470) / 540.0
            d = dx * dx + dy2
            if d > 0.75:
                t = min(0.50, (d - 0.75) * 0.55)
                i = row_off + x * 3
                r = IMG[i]; g = IMG[i+1]; b = IMG[i+2]
                anti = 1.0 - t
                IMG[i] = int(r * anti + 5 * t)
                IMG[i+1] = int(g * anti + 5 * t)
                IMG[i+2] = int(b * anti + 10 * t)


def render():
    draw_kitchen_background()
    draw_fridge()
    draw_light_glow()

    # Subtle shelf props (background)
    draw_shelf_props()
    draw_door_items()

    # Widen/strengthen the warm pool on the meeting shelf so the meeting reads as focal point.
    # Keep it inside the fridge interior only.
    for yy in range(320, 500):
        t = 1.0 - abs(yy - 420) / 110.0
        if t <= 0:
            continue
        alpha = 0.035 * t
        for xx in range(230, 720, 2):
            mix_pixel(xx, yy, (255, 246, 205), alpha)

    # The meeting scene (main focal point on middle shelf)
    # Middle shelf top surface is at y=470. Items sit on it (y=470 is their base)

    # Podium/crate for the chair
    draw_crate(330, 430, 90, 40)

    # Chair: leftover container standing on crate, giving speech
    draw_tupperware_chair(375, 430)

    # Speech bubble from chair
    draw_speech_bubble()

    # Audience facing the chair (to the right of chair, facing left)
    draw_pizza_slice(555, 470)
    draw_cheese_wedge(645, 470)
    draw_pickle_jar(700, 470)

    # Milk carton guard at door edge on bottom shelf, peeking in
    # Bottom shelf surface at y=640
    draw_milk_carton_guard(735, 640)

    # Clock on back wall (ONLY time text)
    draw_clock()

    # Floor light spill
    draw_floor_spill_shadow()

    # Vignette to focus attention
    vignette_edges()

    # A few warm highlight specks on the bulb area for charm (deterministic)
    fill_circle(465, 118, 3, (255, 255, 255))


# ---------------------------------------------------------------------------
# PNG writer
# ---------------------------------------------------------------------------

def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(IMG[y * stride:(y + 1) * stride])
    compressed = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", compressed)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as handle:
        handle.write(png)


def main():
    render()
    out_dir = os.environ.get("OUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, OUT_NAME))


if __name__ == "__main__":
    main()
