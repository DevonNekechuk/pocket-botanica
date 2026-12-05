#!/usr/bin/env python3
"""Shared palette helpers for the Pocket Sill pixel-art pipeline.

Every generated asset MUST be palette-locked: pixels are drawn by palette
index, never by free-form RGB, so the output PNG can never drift outside
the SNES CGRAM budget (16 colors per 4bpp layer).
"""
from PIL import Image


def load_gpl(path):
    """Load an Aseprite .gpl file. Returns a list of (r, g, b) tuples."""
    colors = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") and len(line) != 7:
                continue
            if line.startswith("#") and len(line) == 7:
                colors.append(tuple(int(line[i:i + 2], 16) for i in (1, 3, 5)))
    return colors


def save_indexed(img, palette, path):
    """Save an image whose pixel values are palette indices.

    img: PIL 'P' mode image, pixel values in [0, len(palette))
    palette: list of (r, g, b)
    Keeps the PNG palette-locked so gfx4snes sees exactly the right colors.
    """
    out = img.copy()
    full = list(palette) + [(0, 0, 0)] * (256 - len(palette))
    out.putpalette([c for rgb in full for c in rgb])
    out.save(path)
    print(f"wrote {path} ({len(palette)} colors, {img.size[0]}x{img.size[1]})")
    return out
