#!/usr/bin/env python3
"""Pocket Botanica — intro screen background, 256x256 Mode 1 (4bpp, 16 colors).

Large succulent in full bloom, centered, with "Press Any Button To Start" text below.
"""
import os, math, sys

sys.path.insert(0, os.path.dirname(__file__))
from palette import load_gpl, save_indexed
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PALETTE = load_gpl(os.path.join(ROOT, "art", "palettes", "intro.gpl"))
assert len(PALETTE) == 16

# Palette indices
BKGRND, BKGRND_DK, BG_MED, BG_LT = 0, 1, 2, 3
LEAF_DK, LEAF_MD, LEAF_LT, LEAF_PALE, LEAF_HI = 4, 5, 6, 7, 8
BLUSH, BLUSH_LT = 9, 10
POT, POT_RIM, SOIL, SOIL_DK = 11, 12, 13, 14
TEXT = 15

W, H = 256, 256
img = Image.new("P", (W, H))
px = img.load()


def put(x, y, idx):
    """Set pixel (x, y) to palette index idx."""
    if 0 <= x < W and 0 <= y < H:
        px[x, y] = idx


def rect(x0, y0, x1, y1, idx):
    """Fill rectangle [x0, x1] x [y0, y1]."""
    for y in range(max(0, y0), min(H, y1 + 1)):
        for x in range(max(0, x0), min(W, x1 + 1)):
            px[x, y] = idx


def circle(cx, cy, r, idx):
    """Fill circle centered at (cx, cy) with radius r."""
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            if 0 <= x < W and 0 <= y < H and (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                px[x, y] = idx


def ellipse(cx, cy, rx, ry, idx):
    """Fill ellipse centered at (cx, cy)."""
    for y in range(cy - ry, cy + ry + 1):
        for x in range(cx - rx, cx + rx + 1):
            if 0 <= x < W and 0 <= y < H:
                dx = (x - cx) / rx
                dy = (y - cy) / ry
                if dx * dx + dy * dy <= 1.0:
                    px[x, y] = idx


# ====================================== bitmap font ======================================

# Character bitmaps: each char is a list of 7 rows, each row is a string of 0/1 (5 wide)
# Only ASCII 32 (space) – 122 (z) that we need.
FONT = {
    'A': ['010','101','101','111','101','101','101'],
    'B': ['110','101','101','110','101','101','110'],
    'D': ['110','101','101','101','101','101','110'],
    'E': ['111','100','100','111','100','100','111'],
    'G': ['011','100','100','110','101','101','010'],
    'L': ['100','100','100','100','100','100','111'],
    'N': ['101','101','101','101','101','101','101'],  # diagonal approximation
    'O': ['010','101','101','101','101','101','010'],
    'P': ['110','101','101','110','100','100','100'],
    'R': ['110','101','101','110','101','101','110'],
    'S': ['011','100','100','010','001','001','110'],
    'T': ['111','010','010','010','010','010','010'],
    'U': ['101','101','101','101','101','101','010'],
    'Y': ['101','101','101','010','010','010','010'],
    ' ': ['000','000','000','000','000','000','000'],
    'a': ['000','000','011','010','011','101','010'],
    'b': ['100','100','101','110','101','101','110'],
    'c': ['000','000','011','100','100','100','011'],
    'd': ['001','001','010','110','010','010','011'],
    'e': ['000','000','011','101','111','100','011'],
    'f': ['010','100','111','100','100','100','010'],
    'g': ['000','010','101','110','101','101','011'],
    'h': ['100','100','101','110','101','101','101'],
    'i': ['100','000','100','100','100','100','010'],
    'j': ['001','000','001','001','001','001','010'],
    'k': ['100','100','101','110','101','100','100'],
    'm': ['000','000','101','111','101','101','101'],
    'n': ['000','000','101','110','101','101','101'],
    'o': ['000','000','011','101','101','101','011'],
    'q': ['000','000','010','110','010','010','101'],
    's': ['000','000','011','100','011','001','110'],
    't': ['010','100','111','100','100','100','010'],
    'u': ['000','000','101','101','101','110','010'],
    'v': ['000','000','101','101','101','010','010'],
    'w': ['000','000','101','101','101','101','010'],
    'y': ['000','010','101','101','010','010','011'],
    'z': ['000','000','110','010','010','100','111'],
    'P': ['110','101','101','110','100','100','100'],  # uppercase P
    '.': ['000','000','000','000','000','100','100'],
}


def get_char(c):
    """Return the 7-row bitmap for character c, or the space bitmap if not found."""
    return FONT.get(c.upper(), FONT[' '])


def draw_char(x, y, c, color):
    """Draw a single character at pixel position (x, y) with the given color."""
    rows = get_char(c)
    for row_idx, row in enumerate(rows):
        ry = y + row_idx
        for col_idx, bit in enumerate(row):
            if bit == '1':
                put(x + col_idx, ry, color)


def draw_text(x, y, text, color):
    """Draw a string of text starting at pixel position (x, y)."""
    cx = x
    for ch in text:
        draw_char(cx, y, ch, color)
        # Advance by width + 1 spacing
        rows = get_char(ch)
        cx += len(rows[0]) + 1
    return cx  # return next x position


# ====================================== background ======================================

# Dark gradient: top darker, bottom slightly lighter
for y in range(H):
    brightness = 20 + (y * 12 // H)  # 20..32
    idx = min(3, brightness // 8)  # 0..3
    rect(0, y, W - 1, y, idx)


# ====================================== succulent ======================================

# Center of canvas
CC = 128  # center column
SY = 64   # succulent center row (leaves radiate from here)
RY = 96   # rim row (bottom of pot visible)
PY = 112  # pot bottom row


# Pot (terracotta)
# Rim
for x in range(CC - 28, CC + 29):
    put(x, RY - 2, POT_RIM)
    put(CC + 26, RY - 2, POT)
    put(CC + 27, RY - 2, POT)
put(CC + 28, RY - 2, SOIL_DK)

# Soil (visible under rim)
for x in range(CC - 24, CC + 25):
    put(x, RY - 3, SOIL)
    if x % 3 == 0:
        put(x, RY - 3, SOIL_DK)

# Pot body — trapezoid from width 56 at top to 48 at bottom
for i, y in enumerate(range(RY - 1, PY + 1)):
    t = i / (PY - RY)
    half_w = int(28 - t * 4)
    for x in range(CC - half_w, CC + half_w + 1):
        shade = POT if x < CC - half_w + 8 else POT_RIM
        put(x, y, shade)


# ====================================== rosette leaves ======================================

# Multi-layered succulent rosette: 3 rings of leaves radiating from center
# Each leaf is drawn as a tapered shape from center outward


def draw_leaf(cx, cy, angle_deg, length, width_at_base, color_chain):
    """Draw a tapered leaf from center outward at given angle.

    color_chain: list of color indices — leaf colored by depth from center.
    """
    th = math.radians(angle_deg)
    dx = math.sin(th)  # horizontal
    dy = -math.cos(th)  # vertical (negative = up)

    for t in range(length):
        x = round(cx + dx * t)
        y = round(cy + dy * t)
        if x < 0 or x >= W or y < 0 or y >= H:
            continue

        # Width: starts wide at base, tapers to 1 at tip
        if t <= 1:
            w = width_at_base
        elif t <= length * 0.7:
            w = max(2, int(width_at_base * (1 - t / length * 0.5)))
        else:
            w = max(1, 2 - int((t - length * 0.7) / (length * 0.3) * 2))

        # Color by depth
        color_idx = min(len(color_chain) - 1, t * len(color_chain) // length)
        color = color_chain[color_idx]

        # Draw leaf cross-section
        for offset in range(-w // 2, w // 2 + 1):
            # Perpendicular offset
            perp_x = round(x + offset * dy)
            perp_y = round(y - offset * dx)
            put(perp_x, perp_y, color)


# Leaf color chains (depth → color)
LEAVES_DARK = [LEAF_DK, LEAF_MD, LEAF_LT]
LEAVES_MED = [LEAF_MD, LEAF_LT, LEAF_PALE]
LEAVES_LIGHT = [LEAF_LT, LEAF_PALE, LEAF_HI]
LEAVES_BLUSH = [LEAF_PALE, BLUSH, BLUSH_LT]


# Outer ring: 12 long leaves, every 30°
for i in range(12):
    angle = i * 30
    length = 32
    width = 4
    chain = LEAVES_DARK if i % 3 == 0 else LEAVES_MED
    draw_leaf(CC, SY - 4, angle, length, width, chain)

# Middle ring: 8 medium leaves, every 45°, offset by 15°
for i in range(8):
    angle = i * 45 + 15
    length = 22
    width = 3
    chain = LEAVES_MED if i % 2 == 0 else LEAVES_BLUSH
    draw_leaf(CC, SY - 2, angle, length, width, chain)

# Inner ring: 6 short leaves, every 60°, offset by 30°
for i in range(6):
    angle = i * 60 + 30
    length = 14
    width = 3
    chain = LEAVES_LIGHT
    draw_leaf(CC, SY, angle, length, width, chain)

# Center rosette: tight spiral of small leaves
for i in range(8):
    angle = i * 45
    length = 8
    width = 2
    chain = [LEAF_PALE, LEAF_HI]
    draw_leaf(CC, SY + 2, angle, length, width, chain)

# Bright center point
circle(CC, SY + 2, 3, LEAF_HI)
circle(CC - 1, SY + 1, 2, LEAF_PALE)


# ====================================== text ======================================

# "Press Any Button To Start" at row 15 (y=120, which is exactly 8*15)
text = "Press Any Button To Start"
draw_text(16, 120, text, TEXT)  # x=16 for some padding

# Calculate actual text width for centering check
text_width = 0
for ch in text:
    text_width += len(get_char(ch)) + 1
# text_width ≈ 79px, starts at 16, ends at ~95 — well within 256

# ====================================== save ======================================

save_indexed(img, PALETTE, os.path.join(ROOT, "game", "res", "intro_bg.png"))
