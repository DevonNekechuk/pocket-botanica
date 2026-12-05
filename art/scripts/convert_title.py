#!/usr/bin/env python3
"""Pocket Botanica — title screen converter (fixed).

Takes the user-provided high-res PNG and converts it to a SNES Mode 1
background (256×224, 16-color, 4bpp).

Strategy: scale to width 256 (height ≈192), letterbox to 256×224.
This preserves the full composition: title + succulents + text.
"""
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from palette import load_gpl, save_indexed
from PIL import Image, ImageOps

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SRC = os.path.join(ROOT, 'game', 'Pocket_Botanica.png')
PAL_PATH = os.path.join(ROOT, 'art', 'palettes', 'title.gpl')
OUT = os.path.join(ROOT, 'game', 'res', 'title_bg.png')

W, H = 256, 224

# Load source
img = Image.open(SRC).convert('RGB')
src_w, src_h = img.size
print(f'Source: {src_w}×{src_h} (ratio {src_w/src_h:.3f})')

# Step 1: Scale to width 256
scale = W / src_w
new_h = int(src_h * scale)
print(f'Scaled to: {W}×{new_h} (ratio {W/new_h:.3f})')

img = img.resize((W, new_h), Image.Resampling.LANCZOS)

# Step 2: Letterbox to 256×224 (center vertically, black bars top/bottom)
letterbox = Image.new('RGB', (W, H), (0, 0, 0))
top_offset = (H - new_h) // 2
letterbox.paste(img, (0, top_offset))

# Boost contrast for SNES readability
letterbox = ImageOps.autocontrast(letterbox, cutoff=1.0)

# Step 3: Quantize to palette colors
palette = load_gpl(PAL_PATH)
assert len(palette) == 16

def nearest_palette_idx(rgb, pal):
    min_dist = float('inf')
    best = 0
    for i, (pr, pg, pb) in enumerate(pal):
        dr = rgb[0] - pr
        dg = rgb[1] - pg
        db = rgb[2] - pb
        dist = 2*dr*dr + 4*dg*dg + 3*db*db
        if dist < min_dist:
            min_dist = dist
            best = i
    return best

# Quantize pixel-by-pixel
quantized = Image.new('P', (W, H))
for y in range(H):
    for x in range(W):
        r, g, b = letterbox.getpixel((x, y))
        quantized.putpixel((x, y), nearest_palette_idx((r, g, b), palette))

# Set palette on the quantized image
pal_data = []
for r, g, b in palette:
    pal_data.extend([r, g, b])
# Pad to 256 colors
while len(pal_data) < 768:
    pal_data.extend([0, 0, 0])
quantized.putpalette(pal_data)

# Save
save_indexed(quantized, palette, OUT)

# Show distribution
from collections import Counter
pixels = list(quantized.getdata())
dist = Counter(pixels)
print(f'\nColor distribution:')
for idx, count in dist.most_common():
    r, g, b = palette[idx]
    print(f'  [{idx:2d}] #{r:02x}{g:02x}{b:02x}  x{count:>5}  ({count*100/(W*H):.1f}%)')

print(f'\nSaved to {OUT}')
print(f'Top offset for letterbox: {top_offset}px')
