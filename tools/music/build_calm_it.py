#!/usr/bin/env python3
"""Build a calm 'gentle melody + soft pads' module by reusing pollen8.it's
proven structure (instruments/samples/BRR/offsets untouched) and replacing
only the PATTERN section + order + tempo.

Calm-by-construction: very sparse notes (low density), soft low volumes,
slow tempo, only sustained/soft instruments (no SPLAT/PISS/glitch drums).

Output: game/res/pocket_botanica_calm.it
"""
import struct, shutil, os

# Resolve paths relative to this script so the tool is portable:
# tools/music/build_calm_it.py -> repo root is two levels up.
_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(os.path.dirname(_HERE))
SRC = os.path.join(_REPO, 'game', 'res', 'pocket_botanica.it')  # == pollen8.it
DST = os.path.join(_REPO, 'game', 'res', 'pocket_botanica_calm.it')

# ---- file layout (verified) ----
OFF_SPEED   = 50
OFF_TEMPO   = 51
OFF_ORDERS  = 192          # 256 bytes
OFF_PATTAB  = 0x248        # 18 x u32
PAT_COUNT   = 18
PAT_SEC_START = 0x2DE6     # first pattern
PAT_SEC_END   = 0x4D70     # BRR data begins here (must not move)

# ---- note helper: itparse convention note = 12*octave + semitone (C=0) ----
def nn(oct, semi): return oct * 12 + semi
C,D,E,F,G,A,B = 0,2,4,5,7,9,11
# soft, sustained instruments (avoid percussive 7,9,11,12,13,14,16)
INS_PAD = 6     # 'lp rectangle'  (lowpass -> soft)
INS_MELO= 10    # 'quiet 3-step'  (quiet -> soft)
INS_BASS= 0     # 'saw1' at very low volume
VOL_PAD = 0x22
VOL_MELO= 0x2a
VOL_BASS= 0x1c

# ---------- music ----------
# Gentle progression: Cmaj - Amin - Fmaj - Gmaj (I-vi-IV-V), one chord/pattern.
# Each pattern = 32 rows. ch0=pad root, ch1=pad fifth (open 5th = ambient),
# ch3=sparse melody. Notes use itparse convention (C4=48). No bass/percussion.
def chord_pattern(root, fifth, melody):
    rows = [[] for _ in range(32)]
    # pad: open fifth at row 0 and row 16 (slow chord change), soft
    rows[0]  = [(0, root,  INS_PAD, VOL_PAD), (1, fifth, INS_PAD, VOL_PAD)]
    rows[16] = [(0, root,  INS_PAD, VOL_PAD), (1, fifth, INS_PAD, VOL_PAD)]
    for (r, note) in melody:
        rows[r].append((3, note, INS_MELO, VOL_MELO))
    return rows

# explicit gentle melody notes (range ~E4..G5), stepwise & consonant, 1 per 8 rows
mel_C = [(4, 52), (12, 55), (20, 57), (28, 55)]   # E4 G4 A4 G4  over C
mel_A = [(4, 57), (12, 60), (20, 59), (28, 57)]   # A4 C5 B4 A4  over Am
mel_F = [(4, 57), (12, 60), (20, 65), (28, 64)]   # A4 C5 F5 E5  over F
mel_G = [(4, 59), (12, 62), (20, 67), (28, 66)]   # B4 D5 G5 F#5 over G

patterns = [
    chord_pattern(36, 43, mel_C),   # Cmaj: pad C3(36)+G3(43)
    chord_pattern(33, 40, mel_A),   # Amin: pad A2(33)+E3(40)
    chord_pattern(29, 36, mel_F),   # Fmaj: pad F2(29)+C3(36)
    chord_pattern(31, 38, mel_G),   # Gmaj: pad G2(31)+D3(38)
]
ORDER = [0, 1, 2, 3, 0, 1, 2, 3]   # gentle progression, 2 cycles
TEMPO = 52
SPEED = 3

# ---------- IT pattern encoder ----------
def enc_event(ch, note, instr, vol):
    # chvar = (ch+1)|0x80 (mask follows). mask 0x07 = note+instr+vol.
    return bytes([(ch + 1) | 0x80, 0x07, note & 0xFF, instr & 0xFF, vol & 0xFF])

def enc_pattern(rows):
    data = bytearray()
    for row in rows:
        for (ch, note, instr, vol) in row:
            data += enc_event(ch, note, instr, vol)
        data += b'\x00'   # end-of-row
    return bytes(data), len(rows)

# ---------- build ----------
d = bytearray(open(SRC, 'rb').read())
assert len(d) == 29369, len(d)
assert d[0x2DE6:0x2DE6+2] != b''  # sanity

# 1) encode all patterns, lay them out from PAT_SEC_START
sec = bytearray()
pat_offsets = []
for rows in patterns:
    pdata, nrows = enc_pattern(rows)
    pat_offsets.append(PAT_SEC_START + len(sec))
    sec += struct.pack('<HH', len(pdata), nrows) + b'\x00\x00\x00\x00'
    sec += pdata
assert len(sec) <= (PAT_SEC_END - PAT_SEC_START), f"pattern section too big: {len(sec)}"
# pad with zeros up to PAT_SEC_END so BRR data does not move
sec += b'\x00' * (PAT_SEC_END - PAT_SEC_START - len(sec))
d[PAT_SEC_START:PAT_SEC_END] = sec

# 2) pat_table: point used entries at new patterns; unused -> pattern 0
for i in range(PAT_COUNT):
    off = pat_offsets[i] if i < len(pat_offsets) else pat_offsets[0]
    struct.pack_into('<I', d, OFF_PATTAB + 4*i, off)

# 3) order table
orders = ORDER + [0xFF] + [0xFF] * (256 - len(ORDER) - 1)
d[OFF_ORDERS:OFF_ORDERS+256] = bytes(orders)

# 4) tempo / speed
d[OFF_TEMPO] = TEMPO
d[OFF_SPEED] = SPEED

# 5) title (offset 4, 26 bytes) - no longer "pollen resurrection"
title = b'Succulent Dreams\x00'
d[4:4+26] = title[:26].ljust(26, b'\x00')

open(DST, 'wb').write(bytes(d))
print(f"wrote {DST} ({len(d)} bytes)")
print(f"  patterns: {len(patterns)} at {[hex(x) for x in pat_offsets]}")
print(f"  pattern section used {len(sec)} bytes (cap {PAT_SEC_END-PAT_SEC_START})")
print(f"  order={ORDER} tempo={TEMPO} speed={SPEED}")
for i, rows in enumerate(patterns):
    notes = sum(len(r) for r in rows)
    print(f"  pat{i}: {notes} notes / 32 rows = density {notes/32:.2f}")