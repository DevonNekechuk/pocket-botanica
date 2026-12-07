#!/usr/bin/env python3
"""Build the 'First Light' morning-waking gentle arpeggio piece.

Reuses pollen8.it's proven scaffolding and replaces ONLY the pattern section +
order table + tempo, plus two sample/instrument swaps:

  * ins9  (pattern instr 10) -> smp[9]  (IT #10): FLUTE MELODY. The sample slot
    holds a trimmed wav sustain loop (or a triangle in 'tri' mode); fadeout 0 +
    a swell-sustain-release envelope replace the old pulsing one.
  * ins10 (pattern instr 11) -> smp[10] (IT #11): BED VOICE. The slot holds a
    4-period near-pure sine pad loop with subtle per-cycle drift (see
    warm_bed); fadeout 0 + a pad envelope (fast attack, steady sustain, gentle
    note-off release).

Music (per musiclab/FirstLight.md pace sheet): two 12-note progressions +
a held resting chord, then loop. I - IV - V - ii (- lead-in) in C major.
  1. I IV V ii : C4E4G4 F4A4C5 G4B4D5 D4F4A4  -- mezzo-piano -> forte
  2. I IV V +  : C4E4G4 F4A4C5 G4B4D5 D4G4E4  -- forte -> mezzo-piano
  3. C (hold)  : E3-G3-C4 together, pp, 6 beats, breath, loop
Flute melody: seamless 1-note-per-row at ~607 ms/note, one octave up.
Bed voice (sine-stack pad): for each 3-note arpeggio triplet the triplet's own
notes are laid as a block chord on ch1/2/3 -- an octave below the flute line --
at ~42% of the flute's volume column (ins10's gv 0x04 vs ins9's 0x08 puts it at
~21% of the melody), held across the triplet's 3 rows.
"""
import struct, os, math, wave, sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(os.path.dirname(_HERE))
SRC = os.path.join(_REPO, 'game', 'res', 'pocket_botanica.it')   # == pollen8.it
DST = os.path.join(_REPO, 'game', 'res', 'pocket_botanica_dawn.it')

# argv: [1] output .it, [2] voice sample source: "tri" (default) or a .wav path.
# A .wav is trimmed to its sustain loop and written into the sample slot with a
# C5Speed computed from the measured fundamental, so smconv's auto PitchBase
# (it2spc.c: log2(C5Speed/8363)*768) keeps it in tune.
OUT = sys.argv[1] if len(sys.argv) > 1 else DST
SAMPLE_SRC = sys.argv[2] if len(sys.argv) > 2 else 'tri'

# ---- file layout (verified; identical to build_calm_it.py) ----
OFF_SPEED     = 50
OFF_TEMPO     = 51
OFF_ORDERS    = 192          # 256 bytes
OFF_PATTAB    = 0x248        # 18 x u32
PAT_COUNT     = 18
PAT_SEC_START = 0x2DE6       # first pattern
PAT_SEC_END   = 0x4D70       # instrument/sample data begins here (must not move)

# ---- the voice ----
INS_FLUTE = 10               # pattern instrument -> ins9  -> IT sample 10 (flute)
INS_TRI   = 11               # pattern instrument -> ins10 -> IT sample 11 (triangle)
SMP_INDEX = 9                # 0-based flute sample slot (IT #10; smconv:
                             # SampleIndex = Notemap[60].Sample - 1)
SMP_TRI   = 10               # 0-based triangle sample slot (IT #11)
TRI_AMP   = 80               # triangle amplitude (centered on 128)
TRI_MID   = 128
TRI_LEN   = 66               # triangle loop length (samples)

# ---- note numbers (C4 = 48 = middle C, generator convention) ----
E3, G3 = 40, 43
C4, D4, E4, F4, G4, A4, B4, C5, D5 = 48, 50, 52, 53, 55, 57, 59, 60, 62

# ---- per-chord dynamic levels (IT volume column; set-range is 0x00-0x40) ----
# Pace-sheet Q3: per-chord steps -- the 3 notes of a chord share one level.
V_PP, V_MP, V_F = 0x14, 0x28, 0x40     # pianissimo / mezzo-piano / forte
V_M1,  V_M2     = 0x30, 0x38           # intermediate steps, mp -> f
V_P1,  V_P2     = 0x38, 0x30           # intermediate steps, f  -> mp

def ev(ch, note, vol, ins):
    return (ch, 0x07, note, ins, vol)

def ev_release(ch):
    """Chord release: a BARE IT note-off (0xFF) — note-only event (raw mask 0x01,
    no instr byte, no volume-column byte). Three engine facts drive this:
    - SNESMOD never writes KOFF; a note only goes quiet via gain->0.
    - An instrument byte in the same event triggers Channel_ResetVolume, which
      re-sets CF_KEYON and cancels the note-off entirely.
    - A volume-column byte would hard-set ch_volume and clip the smooth envelope
      release (gain jumps instead of gliding), so no vol byte either.
    With ins9's custom envelope (written below), the note-off releases the
    sustain node and the envelope glides y 64->0 over ~28 ticks (~0.8 s)."""
    return (ch, 0x01, NOTE_OFF, None, None)

# ---- patterns: each is a list of rows; a row is a list of events ----
# Seamless stream (pace-sheet Q4): 1 note = 1 row, no gaps; per-chord
# dynamics (Q3): the 3 notes of a chord share one volume level.
NOTE_OFF = 0xFF

def prog(notes, vols):
    """Flute melody on ch0 (1 note/row, one octave up). For each 3-note triplet
    the triangle lays a block chord on ch1/2/3 at the triplet's own notes --
    an octave below the flute line -- at ~42% of the flute's level, held across
    the triplet's 3 rows (the next triplet retriggers it): a warm, quiet bed
    under the arpeggio."""
    r = [[] for _ in range(len(notes))]
    for i, (n, v) in enumerate(zip(notes, vols)):
        r[i] = [ev(0, n + 12, v, INS_FLUTE)]
    for t in range(4):
        row = 3 * t
        chord = notes[row:row + 3]
        tv = max(0x08, int(vols[row] * 0.42))
        r[row] += [ev(1, chord[0], tv, INS_TRI),
                   ev(2, chord[1], tv, INS_TRI),
                   ev(3, chord[2], tv, INS_TRI)]
    return r

# 1) I IV V ii -- mezzo-piano -> forte in four chord-level steps
pat0 = prog([C4, E4, G4,  F4, A4, C5,  G4, B4, D5,  D4, F4, A4],
            [V_MP]*3 + [V_M1]*3 + [V_M2]*3 + [V_F]*3)
# 2) I IV V + lead-in (D4 G4 E4, pace-sheet Q2) -- forte -> mezzo-piano
pat1 = prog([C4, E4, G4,  F4, A4, C5,  G4, B4, D5,  D4, G4, E4],
            [V_F]*3 + [V_M2]*3 + [V_M1]*3 + [V_MP]*3)
# 3) resting chord: flute E4-G4-C5 (the E3-G3-C4 voicing an octave up) together
#    at pp, held 6 rows; the triangle bed's ch3 is released here (ch1/2 get
#    retriggered to flute by the chord). Bare note-off on row 6 -> 28-tick
#    release glide, then a 3-row breath so the loop seam lands on silence
#    (pace-sheet Q5).
pat2 = [[] for _ in range(10)]
pat2[0] = [ev(0, E3 + 12, V_PP, INS_FLUTE), ev(1, G3 + 12, V_PP, INS_FLUTE),
           ev(2, C4 + 12, V_PP, INS_FLUTE), ev_release(3)]
pat2[6] = [ev_release(0), ev_release(1), ev_release(2)]

patterns = [pat0, pat1, pat2]
ORDER = [0, 1, 2]     # arc, breath, loop

# ---- tempo ----
# SNESMOD timing (verified from sm_spc_wla.asm + snes9x timer model):
#   timer period = (0x5000 / BPM) & 0xFF   <-- low byte only; wraps below BPM 129!
#   rows/sec     = 7848 / (period * speed)
# tempo=150 -> period=136; speed=35 -> 1.649 rows/sec = 607 ms per row: the
# pace sheet's 670 ms sped up ~10% on the nearest row-grid point. Envelope
# tick = 1/speed = 28.6 ms (see envelope nodes below).
TEMPO = 150
SPEED = 35

# ---------- IT pattern encoder (same as build_calm_it.py, verified) ----------
def enc_event(ch, mask, note, instr, vol):
    # chvar = (ch+1)|0x80 ; raw mask (bit0=note, bit1=instr, bit2=vol) is expanded
    # by smconv via nibble-swap-OR: 0x07 -> 0x77 (note+instr+vol), 0x01 -> 0x11.
    # Bytes follow in mask order: note, [instr], [vol]; None omits a byte.
    out = bytes([(ch + 1) | 0x80, mask, note & 0xFF])
    if instr is not None:
        out += bytes([instr & 0xFF])
    if vol is not None:
        out += bytes([vol & 0xFF])
    return out

def enc_pattern(rows):
    data = bytearray()
    for row in rows:
        for (ch, mask, note, instr, vol) in row:
            data += enc_event(ch, mask, note, instr, vol)
        data += b'\x00'   # end-of-row
    return bytes(data), len(rows)

# ---------- clean triangle waveform ----------
def clean_triangle(n):
    out = bytearray()
    for i in range(n):
        phase = i / n
        # triangle wave -1..1 that starts/ends at 0 (smooth loop, no click)
        tri = math.asin(math.sin(2 * math.pi * phase)) * 2 / math.pi
        val = int(round(TRI_MID + TRI_AMP * tri))
        out.append(max(0, min(255, val)))
    return bytes(out)

# ---------- bed waveform: near-pure sine + subtle per-cycle variation ----------
# The pure triangle read as "rough/gravelly" (corners -> grainy BRR encoding,
# reedy odd harmonics), and the first sine stack (2nd at -9 dB) still read as
# gritty. Near-pure sine now: fundamental + a -26 dB whisper of 2nd for a touch
# of body, nothing else (verified: 5th+ below -66 dB).
#
# Variation: the loop holds CYCLES periods, each subtly different (amp drift
# +/-1.5%, 2nd-harmonic level/phase shimmer). Physics caveat: in a looping
# sample the pattern revisits at (note_rate / CYCLES) -- at bed pitch that is
# ~4 ms, far too fast to hear as breathing, so the depths stay tiny: the drift
# is micro-texture (sidebands ~ -40 dBc), not tremolo. Real slow breathing
# would need a multi-KB loop (variation rate = playback_rate / loop_samples).
#
# Amplitude is RMS-matched to the old bed (~40) so loudness is unchanged.
# Each cycle starts/ends at phase 0, so the 264-sample loop is click-free at
# the seam, and 4 periods per loop keep the pitch identical to the 66-sample
# single-period loop at the same C5Speed.
BED_CYCLES   = 4
BED_N_PER    = 66              # samples per period (unchanged -> tuning intact)
BED_AMP      = 56              # RMS-matched to the old bed (peak ~60)
# per cycle: (amp, 2nd-harmonic level, 2nd-harmonic phase offset rad)
BED_CYCLE_MOD = [
    (1.000, 0.050,  0.00),
    (0.985, 0.038,  0.18),
    (1.012, 0.062, -0.12),
    (0.994, 0.045,  0.07),
]

def warm_bed(n_per, cycles):
    out = bytearray()
    for c in range(cycles):
        amp, h2, ph2 = BED_CYCLE_MOD[c % len(BED_CYCLE_MOD)]
        for i in range(n_per):
            ph = 2 * math.pi * i / n_per
            v = math.sin(ph) + h2 * math.sin(2 * ph + ph2)
            val = int(round(TRI_MID + BED_AMP * amp * v))
            out.append(max(0, min(255, val)))
    return bytes(out)

def prep_wav_sample(path):
    """Trim a 16-bit mono .wav to a clean sustain loop; return (bytes8, loop_len, c5speed).

    Loop points are rising zero-crossings of the mean-removed signal inside the
    steady sustain region, so loop start->end spans an integer number of waveform
    periods (click-free). C5Speed = rate * 523.25 / f0 makes the sample sound C5
    at that playback rate, which is what smconv's auto PitchBase expects."""
    w = wave.open(path, 'rb')
    assert w.getnchannels() == 1 and w.getsampwidth() == 2, "need 16-bit mono wav"
    rate = w.getframerate()
    n = w.getnframes()
    s16 = list(struct.unpack('<%dh' % n, w.readframes(n)))
    w.close()

    # mean-center: the rips carry a DC offset; zero-crossings and the 8-bit
    # conversion must use the centered signal or the loop is phase-discontinuous
    mean = sum(s16) / n
    cent = [v - mean for v in s16]

    # fundamental via autocorrelation on a center window
    c, L = n // 4, n // 2
    seg = cent[c:c+L]
    best = (0, 0)
    for lag in range(int(rate / 2000), min(int(rate / 60), L - 1)):
        r = sum(seg[i] * seg[i + lag] for i in range(L - lag)) / (L - lag)
        if r > best[0]:
            best = (r, lag)
    f0 = rate / best[1]

    # skip the attack (first ~25%); the sustain is steady from there on.
    # (A peak-RMS threshold is unreliable: a single transient spike sets the
    #  reference and pushes the onset to the tail.)
    sus = n // 4
    # rising zero-crossings at/after the sustain onset (centered signal)
    zc = [i for i in range(sus + 1, n - 1) if cent[i - 1] < 0 <= cent[i]]
    if len(zc) < 2:
        raise SystemExit("no usable loop region in %s" % path)
    start, end = zc[0], zc[-1]
    data8 = bytes(max(0, min(255, 128 + (int(v) >> 8))) for v in cent[start:end])
    c5 = int(round(rate * 523.25 / f0))
    print(f"  wav {os.path.basename(path)}: rate={rate} f0={f0:.1f}Hz "
          f"loop[{start}:{end}] len={end-start} c5speed={c5}")
    return data8, end - start, c5

# ---------- build ----------
d = bytearray(open(SRC, 'rb').read())
assert len(d) == 29369, len(d)

# 0) the melody voice sample (SMP_INDEX): triangle ('tri' mode) or a wav
# sustain loop. Locate the sample header by walking the header exactly like
# itparse does:
def parse_tables(d):
    o = 30; o += 2                      # pattern highlight
    length      = struct.unpack_from('<H', d, o)[0]; o += 2
    ins_count   = struct.unpack_from('<H', d, o)[0]; o += 2
    smp_count   = struct.unpack_from('<H', d, o)[0]; o += 2
    pat_count   = struct.unpack_from('<H', d, o)[0]; o += 2
    o += 2 + 2 + 2 + 2                  # cwtv cmwt flags special
    o += 1 + 1                          # globalvol mixvol
    o += 1 + 1                          # speed tempo
    o += 1 + 1                          # sep pwd
    msg_len = struct.unpack_from('<H', d, o)[0]; o += 2
    o += 4                              # msg offset
    o += 4                              # reserved
    o += 64 + 64                        # pan vol
    o += 256                            # orders
    ins_table = [struct.unpack_from('<I', d, o + 4*i)[0] for i in range(ins_count)]; o += 4*ins_count
    smp_table = [struct.unpack_from('<I', d, o + 4*i)[0] for i in range(smp_count)]; o += 4*smp_count
    return ins_table, smp_table

ins_table, smp_table = parse_tables(d)

# 0a) patch ins9 (= pattern instrument 10, our voice) fadeout: IT fadeout byte at
# header+20 (low; high is 0). smconv divides by 4 (it2spc.c:735). We set 0 ->
# SNESMOD fadeout 0 = infinite sustain (no natural decay): the resting chord
# must hold steady for its 6 beats, and every arpeggio voice is monophonic on
# ch0 (retrigger cuts the old note) or explicitly released, so nothing drones.
INS9_HDR = ins_table[9]
assert d[INS9_HDR + 21] == 0, "unexpected fadeout high byte"
d[INS9_HDR + 20] = 0

# 0b) custom volume envelope for ins9 — THE anti-percussion fix.
# The old envelope-OFF voice had: instant ~8 ms onset (hardware gain rise) +
# linear 3.3 s fadeout = a plucked/marimba ENVELOPE, which reads as percussion
# no matter how clean the waveform is. SNESMOD envelopes (verified in
# sm_spc_wla.asm): nodes {y: 0..64, x: tick position}; sustain = single node
# held while KEYON; note-off resumes the envelope; end -> CF_FADE. smconv
# exports duration = next.x - x (must be 1..255, u8 in SNESMOD) and slope =
# (dy*256)/duration (Q8 per tick). 1 tick = 1/speed s = 28.6 ms at speed 35.
# Design: 16-tick swell attack (457 ms) -> sustain -> 28-tick release (800 ms).
# At 607 ms/note the attack completes inside each note.
ENV_FLAGS = 0x05                    # Enabled | Sustain, no loop
ENV_NODES = [(0, 0), (64, 16), (0, 44)]   # (y, x-ticks): attack 16, release 28
env_off = INS9_HDR + 304            # VolumeEnvelope: flag,len,loopst,loopend,sustst,susten + 25x{y:u8,x:u16}
assert d[env_off] == 0, "ins9 envelope expected OFF"
d[env_off]     = ENV_FLAGS
d[env_off + 1] = len(ENV_NODES)
d[env_off + 2] = 0                  # LoopStart (unused)
d[env_off + 3] = 0                  # LoopEnd
d[env_off + 4] = 1                  # SustainStart = node 1
d[env_off + 5] = 1                  # SustainEnd   = node 1 (SNESMOD: one sustain node only)
for i, (y, x) in enumerate(ENV_NODES):
    p = env_off + 6 + 3 * i
    d[p] = y
    struct.pack_into('<H', d, p + 1, x)

smp_hdr = smp_table[SMP_INDEX]
smp_flags = d[smp_hdr + 18]
assert not (smp_flags & 2), "expected 8-bit sample"
# The voice sample (smp[9]) ships loop-OFF and 2122 samples long; whatever we
# put there must be explicitly looped, length-set and tuned, or it plays as a
# one-shot. Force loop ON and write Length/LoopStart/LoopEnd/C5Speed.
d[smp_hdr + 18] = smp_flags | 0x10            # loop on (keep 8-bit)
struct.pack_into('<I', d, smp_hdr + 52, 0)    # LoopStart
if SAMPLE_SRC == 'tri':
    smp_ptr = struct.unpack_from('<I', d, smp_hdr + 72)[0]
    d[smp_ptr:smp_ptr + TRI_LEN] = clean_triangle(TRI_LEN)
    loop_len, c5 = TRI_LEN, 8678
else:
    data8, loop_len, c5 = prep_wav_sample(SAMPLE_SRC)
    smp_ptr = len(d)
    d += data8                                # append at EOF; earlier offsets unchanged
    struct.pack_into('<I', d, smp_hdr + 72, smp_ptr)
struct.pack_into('<I', d, smp_hdr + 48, loop_len)  # Length
struct.pack_into('<I', d, smp_hdr + 56, loop_len)  # LoopEnd
struct.pack_into('<I', d, smp_hdr + 60, c5)        # C5Speed (tuning)
print(f"sample idx {SMP_INDEX} (IT #{SMP_INDEX+1}): src={SAMPLE_SRC} "
      f"loop_len={loop_len} c5={c5} ptr={smp_ptr:#x}")

# 0c) bed sample: smp[10] (IT #11) is what ins10's notemap points at (verified:
# notemap_samples=[11]). The base slot holds a 66-sample DC blip. The new bed
# loop is BED_CYCLES*BED_N_PER samples (4 periods -> pitch identical to the
# old single-period loop at the same C5Speed), so it is appended at EOF and the
# slot repointed, exactly like the flute sample.
tri_hdr = smp_table[SMP_TRI]
tri_flags = d[tri_hdr + 18]
assert not (tri_flags & 2), "expected 8-bit bed sample"
tri_len0 = struct.unpack_from('<I', d, tri_hdr + 48)[0]
assert tri_len0 == BED_N_PER, f"bed sample length {tri_len0} != {BED_N_PER}"
d[tri_hdr + 18] = tri_flags | 0x10            # loop on (keep 8-bit)
bed_len = BED_CYCLES * BED_N_PER
bed_ptr = len(d)
d += warm_bed(BED_N_PER, BED_CYCLES)          # append at EOF; offsets unchanged
struct.pack_into('<I', d, tri_hdr + 72, bed_ptr)   # SamplePointer
struct.pack_into('<I', d, tri_hdr + 48, bed_len)   # Length
struct.pack_into('<I', d, tri_hdr + 52, 0)         # LoopStart
struct.pack_into('<I', d, tri_hdr + 56, bed_len)   # LoopEnd
struct.pack_into('<I', d, tri_hdr + 60, 8678)      # C5Speed (base tuning)
print(f"sample idx {SMP_TRI} (IT #{SMP_TRI+1}): near-pure sine bed "
      f"loop_len={bed_len} ({BED_CYCLES} cycles) c5=8678 ptr={bed_ptr:#x}")

# 0d) ins10 (= pattern instrument 11, the bed): fadeout 0 = infinite sustain
# (the bed is retriggered every triplet and explicitly released at the resting
# chord), and replace pollen8's pulsing 4-node envelope -- the same "sci-fi
# tremolo" ins9 had -- with a pad: 4-tick attack (114 ms) -> sustain ->
# 20-tick release (571 ms) when note-off fires. Same envelope layout as ins9.
INS10_HDR = ins_table[10]
d[INS10_HDR + 20] = 0                        # fadeout low byte
d[INS10_HDR + 21] = 0                        # high byte -> 0 = infinite sustain
ENV_TRI_FLAGS = 0x05                         # Enabled | Sustain, no loop
ENV_TRI_NODES = [(0, 0), (64, 4), (0, 24)]   # (y, x-ticks): attack 4, release 20
env10 = INS10_HDR + 304                      # VolumeEnvelope
assert d[env10] == 0x07, "ins10 envelope expected the pulsing default"
d[env10]     = ENV_TRI_FLAGS
d[env10 + 1] = len(ENV_TRI_NODES)
d[env10 + 2] = 0                             # LoopStart (unused)
d[env10 + 3] = 0                             # LoopEnd
d[env10 + 4] = 1                             # SustainStart = node 1
d[env10 + 5] = 1                             # SustainEnd
for i, (y, x) in enumerate(ENV_TRI_NODES):
    p = env10 + 6 + 3 * i
    d[p] = y
    struct.pack_into('<H', d, p + 1, x)

# 1) encode patterns into the pattern section
sec = bytearray()
pat_offsets = []
for rows in patterns:
    pdata, nrows = enc_pattern(rows)
    pat_offsets.append(PAT_SEC_START + len(sec))
    sec += struct.pack('<HH', len(pdata), nrows) + b'\x00\x00\x00\x00'
    sec += pdata
assert len(sec) <= (PAT_SEC_END - PAT_SEC_START), f"pattern section too big: {len(sec)}"
sec += b'\x00' * (PAT_SEC_END - PAT_SEC_START - len(sec))   # pad so data doesn't move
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

# 5) title
title = b'First Light\x00'
d[4:4+26] = title[:26].ljust(26, b'\x00')

open(OUT, 'wb').write(bytes(d))
print(f"wrote {OUT} ({len(d)} bytes)")
print(f"  patterns at {[hex(x) for x in pat_offsets]}")
print(f"  order={ORDER} tempo={TEMPO} speed={SPEED}")
for i, rows in enumerate(patterns):
    notes = sum(len(r) for r in rows)
    print(f"  pat{i}: {len(rows)} rows, {notes} events")