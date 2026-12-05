#!/usr/bin/env python3
"""Pocket Sill — first succulent sprite: rosette in a terracotta pot.

16x16, 4bpp. Grows into a growth-stage sheet later; for now this is the
pipeline proof for the sprite path (PNG -> gfx4snes -> .pic).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from palette import load_gpl, save_indexed
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PALETTE = load_gpl(os.path.join(ROOT, "art", "palettes", "sprout.gpl"))
assert len(PALETTE) == 16, f"sprout palette must have 16 colors, has {len(PALETTE)}"

# palette indices
TRANSPARENT = 0
LEAF_DK, LEAF_MD, LEAF_LT, LEAF_PALE, LEAF_HI = 1, 2, 3, 4, 5
BLUSH, BLUSH_LT = 6, 7
POT, POT_SH, POT_RIM, SOIL, SOIL_DK = 8, 9, 10, 11, 12
HIGHLIGHT, SHADOW, SOIL_LT = 13, 14, 15

S = 16
img = Image.new("P", (S, S), 0)
px = img.load()


def put(x, y, idx):
    if 0 <= x < S and 0 <= y < S:
        px[x, y] = idx


# ------------------------------------------------------------- the pot ----
# rim
for x in range(3, 13):
    put(x, 10, POT_RIM)
put(11, 10, POT_SH)
put(12, 10, POT_SH)
# soil visible just under the rim
for x in range(4, 12):
    put(x, 9, SOIL)
put(5, 9, SOIL_DK)
put(8, 9, SOIL_DK)
put(10, 9, SOIL_DK)
# body, tapering
rows = {11: (3, 12), 12: (3, 12), 13: (4, 11), 14: (4, 11), 15: (5, 10)}
for y, (l, r) in rows.items():
    for x in range(l, r + 1):
        put(x, y, POT_SH if x >= r - 2 else POT)
put(4, 11, POT)
put(4, 12, POT)
put(5, 15, SHADOW)

# -------------------------------------------------------- the rosette -----
CX, CY = 8, 5


def leaf(angle_deg, length, blush_tip=False):
    """Draw one tapered leaf from the center outward at angle_deg (0 = up)."""
    th = math.radians(angle_deg)
    dx, dy = math.sin(th), -math.cos(th)
    drawn = []
    for t in range(length):
        x = round(CX + dx * t)
        y = round(CY + dy * t)
        if (x, y) not in drawn:
            drawn.append((x, y))
            # color by depth from center
            if t <= 1:
                c = LEAF_MD
            elif t <= 2:
                c = LEAF_LT
            elif t <= length - 2:
                c = LEAF_PALE
            else:
                c = BLUSH if blush_tip else LEAF_HI
            # width: 2px near the base, 1px at the tip
            if t <= 1:
                put(x, y, c)
                put(x + (1 if dx > 0.1 else -1 if dx < -0.1 else 0), y, c)
                put(x, y + (1 if dy > 0.1 else -1 if dy < -0.1 else 0), c)
            else:
                put(x, y, c)


# outer ring of 8 leaves, every 45 degrees
for i, ang in enumerate(range(0, 360, 45)):
    leaf(ang, 5, blush_tip=(i % 3 == 0))
# inner ring of 8 shorter leaves, offset by 22.5 degrees
for i, ang in enumerate(range(22, 360, 45)):
    leaf(ang, 3, blush_tip=(i % 4 == 0))

# bright center
put(CX - 1, CY, LEAF_HI)
put(CX, CY, LEAF_HI)
put(CX, CY - 1, LEAF_PALE)
put(CX - 1, CY + 1, LEAF_MD)

save_indexed(img, PALETTE, os.path.join(ROOT, "game", "res", "succulent_01.png"))
