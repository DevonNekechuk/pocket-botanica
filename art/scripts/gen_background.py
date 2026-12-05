#!/usr/bin/env python3
"""Pocket Sill — windowsill scene, 256x256 Mode 1 background (4bpp, 16 colors).

Layout (y ranges):
  0   - 7    wall (top margin)
  8   - 111  window: frame, sky, sun, clouds, muntins
  112 - 121  windowsill ledge
  122 - 143  wall (pots sit here, y128-143)
  144 - 167  counter / worktop
  168 - 255  wood plank floor
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from palette import load_gpl, save_indexed
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PALETTE = load_gpl(os.path.join(ROOT, "art", "palettes", "background.gpl"))
assert len(PALETTE) == 16, f"background palette must have 16 colors, has {len(PALETTE)}"

# palette indices (documented, used everywhere below)
WALL, WALL_SH, SKY, SKY_LT, SUN, CLOUD = 0, 1, 2, 3, 4, 5
WOOD, WOOD_DK, WOOD_LT, WOOD_MD, FLOOR_LT, FLOOR_DK = 6, 7, 8, 9, 10, 11
POT, POT_SH, WALL_LT, WOOD_DK2 = 12, 13, 14, 15

W, H = 256, 256
img = Image.new("P", (W, H))
px = img.load()


def rect(x0, y0, x1, y1, idx, inclusive=True):
    x1 += inclusive
    y1 += inclusive
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            px[x, y] = idx


def circle(cx, cy, r, idx):
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            if 0 <= x < W and 0 <= y < H and (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                px[x, y] = idx


def pot(cx, top=128, bottom=143):
    """Terracotta pot sitting on the counter (top surface at y=144)."""
    # rim
    rect(cx - 12, top, cx + 11, top + 1, POT)
    rect(cx - 12, top + 2, cx + 11, top + 2, POT_SH)  # rim underside
    # body, tapering from 22px to 16px
    for i, y in enumerate(range(top + 3, bottom + 1)):
        w = 22 - (i * 6) // (bottom - (top + 3) + 1)
        l, r = cx - w // 2, cx + w // 2 - 1
        rect(l, y, r, y, POT)
        rect(r - 3, y, r, y, POT_SH)  # right-side shading
    # contact shadow on the counter top
    rect(cx - 12, 144, cx + 11, 144, WOOD_MD)


# ---------------------------------------------------------------- scene ----
rect(0, 0, W - 1, H - 1, WALL)                       # wall base

# window: outer frame
rect(76, 8, 179, 111, WOOD)
rect(178, 8, 179, 111, WOOD_DK)                      # frame right shadow
rect(76, 110, 179, 111, WOOD_DK)                     # frame bottom shadow
# sky
rect(81, 13, 174, 106, SKY)
rect(81, 13, 174, 44, SKY_LT)                        # brighter upper sky
# sun
circle(97, 30, 9, SKY_LT)
circle(97, 30, 7, SUN)
# clouds (union of circles)
for cx, cy, r in ((140, 52, 6), (148, 54, 5), (134, 55, 4)):
    circle(cx, cy, r, CLOUD)
for cx, cy, r in ((104, 84, 4), (110, 85, 3), (98, 86, 3)):
    circle(cx, cy, r, CLOUD)
# muntins (crossbars)
rect(125, 13, 127, 106, WOOD)
rect(81, 58, 174, 60, WOOD)

# windowsill ledge under the window
rect(72, 112, 183, 114, WOOD_LT)
rect(72, 115, 183, 119, WOOD_MD)
rect(72, 120, 183, 121, WALL_SH)                     # shadow under ledge
# little framed print on the right wall
rect(200, 40, 228, 64, WOOD)
rect(203, 43, 225, 61, WALL_LT)
circle(214, 52, 5, WALL_SH)                          # a little "sun" print
# counter / worktop
rect(0, 143, W - 1, 143, WALL_SH)                    # shadow line above counter
rect(0, 144, W - 1, 147, WOOD_LT)                    # top surface
rect(0, 148, W - 1, 164, WOOD_MD)                    # front panel
rect(0, 165, W - 1, 167, WOOD_DK)                    # bottom edge
# floor: planks
rect(0, 168, W - 1, H - 1, FLOOR_LT)
for y in (176, 190, 204, 218, 232, 246):
    rect(0, y, W - 1, y + 1, FLOOR_DK)
row = 0
for y0, y1 in ((168, 175), (177, 189), (191, 203), (205, 217), (219, 231), (233, 245), (247, 255)):
    offset = 32 if row % 2 else 0
    for x in range(offset, W, 64):
        rect(x, y0, x + 1, y1, FLOOR_DK)
    row += 1

# three empty pots waiting for their plants
for cx in (48, 128, 208):
    pot(cx)

save_indexed(img, PALETTE, os.path.join(ROOT, "game", "res", "windowsill.png"))
