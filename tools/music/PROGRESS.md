# Music progress notes — "First Light" (dawn arpeggio track)

Paused end of day 2026-12-05. Resume here in the morning.

## What the user heard (their feedback on the first build)

> "i hear only the C, F, G, D, D3 at about 120 beat per minute (just guestimating).
> I don't hear arpeggios nor do i really hear the difference between single notes or
> the chord. and the instrument tonality sounds very squashes, still like its a drum
> almost. not close at all to a flute or nice stringed instrument."

They heard the CORRECT progression (C–F–G–D + chord lows) — module wiring is right.
The build they heard was tempo=56/speed=3. Everything below explains why it sounded
wrong and what is fixed / still to fix.

## Root causes found (all verified from source)

1. **SNESMOD tempo semantics differ from IT.** From `pvsneslib/pvsneslib/snesmod/sm_spc_wla.asm`
   (`Module_ChangeTempo`) + snes9x timer model:
   - timer period written = `(0x5000 / BPM) & 0xFF` — **low 8 bits only; wraps below BPM 129**
     (0x5000/56 = 365 → truncates to 109!). Always use **BPM ≥ 129**.
   - `rows/sec = 7848 / (period × speed)`  (7848 = 1,004,544 Hz SPC clock / 128 prescaler)
   - Verified empirically: tempo=56/speed=3 → 24 rows/sec (measured 7.2 events/sec,
     15 events per 50-row cycle). Every note was a ~42 ms blip → "squashed drum" sound,
     blurred arpeggio.
   - Fix applied: **tempo=200, speed=27 → period=102 → 2.85 rows/sec (~350 ms/note).**

2. **Notes decay via `ch_fadeout`, multiplied into final gain** (asm: `Channel_ProcessAudio`
   volume calc `V*CV*SV*GV*VEV*FADE`; fadeout starts 255 on note, decremented by the
   instrument's Fadeout byte every tick).
   - **IMPORTANT: smconv divides by 4** — `it2spc.c:735`: `ins->Fadeout = source->Fadeout / 4`.
     ins9's IT fadeout = 8 → SNESMOD fadeout = **2** → decay = 255/2 = 127 ticks.
     At speed 27 that's 4.7 rows ≈ **1.65 s** per note (the held chord died in 1.65 s too).
   - Planned fix (NOT YET APPLIED): patch ins9's IT fadeout byte to **4** → SNESMOD fadeout 1
     → 255 ticks = 9.4 rows ≈ **3.3 s** natural decay at speed 27. (IT fadeout 0–3 all map to
     0 = infinite sustain — avoid 0 unless you want no natural decay at all.)
   - ins9 header offset: `ins_table[9] + 20` (low byte of the 16-bit Fadeout field).

3. **SNESMOD never writes KOFF during playback.** Notes sustain until retriggered on the
   same channel (voice restart) or silenced via gain→0. Consequences:
   - Chord on ch1/ch2 would **drone under the whole next loop** (those channels are never
     touched in patterns 0–3). Must actively release it.
   - **Note-off gotcha:** IT note-off (note ≥ 0xFE) IS supported (`sm_spc_wla.asm:1289`:
     254=note cut, ≥255=note off → clears CF_NOTE|CF_KEYON). BUT if the same event also
     carries an instrument byte, `Channel_ResetVolume` runs (CF_INSTR set) and **re-sets
     CF_KEYON + resets fadeout → note-off is cancelled**. The current row-12 release events
     (note=0xFF + instr=10 + vol) are therefore NO-OPS.
   - Correct release: event with **note=0xFF + volume-column byte, NO instrument byte**
     (raw IT mask 0x05 → smconv expands to 0x55: note+vol only), vol=0x00 as belt-and-braces
     mute (vcmd 0 < 65 → direct volume set → gain 0).
   - `Channel_ProcessEnvelope` (no-envelope path): KEYON clear → quits without fade bookkeeping;
     CF_FADE stays set, fadeout keeps counting → with fadeout patch (value 1) the chord is
     silent via natural decay well before the release row anyway. Release row is backup.

## Current state (as of pause)

- `tools/music/build_dawn_it.py`: updated with TRI_AMP=80, TEMPO=200, SPEED=27,
  row-12 note-off events on ch0/1/2. **Still needs the two pending edits below.**
- `game/res/pocket_botanica_dawn.it`: regenerated with fadeout patch + fixed release
  events (tempo 200/speed 27/amp 80, row-12 = note-off+vol0, no instr byte).
- `game/pocketbotanica.sfc`: built, md5 `6d9dbc751a7c9f4d9f32d69dcc8ed54e` (supersedes
  `adbf5d05...`). Headless-verified (see TODO step 3). **User has not heard either build
  yet** — the last one they heard was the tempo-56/speed-3 version.
- `game/Makefile`: `AUDIOFILES := res/pocket_botanica_dawn.it`.
- `game/src/main.c`: `spcLoad(MOD_POCKET_BOTANICA_DAWN)`.
- Calm track intact: `res/pocket_botanica_calm.it`, archive in `res/music_archive/`.
- Emulator harness `/tmp/opencode/snes9x-1.53/build/snes9x-headless`: KON-DBG hook (caps at
  120 events) + new KOFF-DBG hook added to `apu/SNES_SPC.cpp` (recompiled, relinked).
  Recipe in earlier notes: compile `../apu/SNES_SPC.cpp` → `apu/SNES_SPC.o`, relink with
  CORE_OBJS from `build-headless.sh`. Run: `rm -f ~/.snes9x-headless/*.srm;
  ./snes9x-headless <rom> <frames> out.raw /tmp/opencode/boot.script`.

## Morning TODO (in order)

1. ~~**Generator edits**~~ — DONE (both applied):
   a. ~~Patch ins9 fadeout~~ → `d[ins_table[9] + 20] = 4` (assert high byte 0).
      smconv divides by 4 → SNESMOD fadeout 1 → 255 ticks = 9.4 rows ≈ 3.3 s decay.
   b. ~~Release events~~ → `ev_release(ch)` = raw mask 0x05 (note+vol, no instr),
      note=0xFF, vol=0x00; `enc_event` now takes an explicit mask + optional instr.
2. ~~Regenerate + verify~~ — DONE: itparse shows pat4 row0 chord (E3/G3/C4 vol 0x21),
   row12 OFF+vol0 on ch0/1/2; ins9 fadeout=4; smp10 triangle intact.
3. ~~Build + headless verify~~ — DONE: ROM md5 `6d9dbc751a7c9f4d9f32d69dcc8ed54e`;
   1200-frame run: 18 key-ons at ~2.85 rows/sec, chord (0x01/0x02/0x04) at ~frame 880,
   next-cycle wake ~frame 1052, no asserts, no hangs. (No KOFF expected in playback —
   SNESMOD silences via gain, not KOFF; the 9 boot-time key-offs are normal.)
4. ~~Hand ROM to user~~ — user ear-tested the tempo-fixed build: "tempo is definitely
   fixed" but pacing differs from their keyboard version (pace sheet being written by
   user — see tools/music/PROGRESS.md history in git) and it "still sounds like
   percussion".
5. **E1 ENVELOPE FIX — DONE & verified (Dec 6).** Diagnosis: the percussion character
   is the ENVELOPE, not the waveform: envelope-OFF voice = instant ~8 ms onset +
   linear 3.3 s fade = plucked/marimba envelope. Fix: custom volume envelope on ins9
   (nodes: y0@x0 → y64@x12 → y0@x33; flags 0x05 = Enabled|Sustain, sustain node 1;
   smconv exports duration=Δx, slope=Δy×256/Δx; SNESMOD holds sustain while KEYON,
   note-off resumes envelope, end→fade). Release events changed to BARE note-off
   (raw mask 0x01, note 0xFF, no instr byte — would trigger Channel_ResetVolume and
   cancel it; no vol byte — would hard-cut the release). Gain-log verified in emulator:
   12-tick attack ramps, 3-voice chord ramps, 21-tick release glide to 0 on note-off.
   ROM md5 `b81fb27fdc5dcaa3daff221e0151f90c` — awaiting user ear-test.
   NOTE: arpeggio notes are 0.35 s apart vs 0.44 s attack → they swell but don't reach
   full before replacement ("rolling swell"); if muddy, shorten attack node x1=12 → 8.
6. **E2 WAVEFORM v2 — planned, pending user's target-timbre answer** (flute ≈ near-sine
   + breath noise; cello ≈ richer harmonics + slight detune beating; pad ≈ …):
   fix loop-point discontinuity (current triangle ends 123, loops to 128 = 5/255 step
   repeated at ~261 Hz), add ~-30 dB noise floor ("breath/bow" — masks BRR 4-bit block
   quantization crunch + adds organic non-static texture). Keep 66-sample loop (rate =
   f×L constraint: 132 samples would push C4 playback to ~34 kHz).
   MIDI does NOT help timbre (no timbre info; ceiling = SNES font + BRR + engine).
6. Housekeeping when approved: ISSUES.md build 009 section; spec update; decide on commits.
   Git status at pause: modified = `game/IMPLEMENTATION_SPEC.md`, `game/Makefile`,
   `game/soundbank.asm`, `game/soundbank.h`, `game/src/main.c`; untracked = `game/ISSUES.md`,
   `game/archive-builds/pocketbotanica.sfc.008`, `game/res/pocket_botanica_calm.it`,
   `game/res/pocket_botanica_dawn.it`, `tools/music/`. (`game/*.sfc` gitignored —
   archive-builds/ is the tracked copy.) Emulator debug hooks are test-only, live in /tmp.

## Key reference facts

- Instrument 10 (1-based) = ins9 = smp10, the only envelope-OFF (steady) voice; ins6/11
  share the pulsing `64→4→23→4` loop envelope (suspected sci-fi warp source); smp10
  overwritten with clean triangle (66 bytes, looped, 8-bit, ptr 0x584a).
- Music arc: C(C4E4G4) → F(F4A4C5) → G(G4B4D5) → Dm(D4F4A4, wider spacing + softer vols)
  → C(E3G3C4 held chord). First 3 rise in volume (0x22/0x2c/0x36), 4th softens
  (0x2c→0x23→0x1a), chord 0x21. 50 rows/cycle ≈ 17.5 s at current tempo.
- IT pattern event encoding: `chvar=(ch+1)|0x80`, raw mask byte (bit0=note, bit1=instr,
  bit2=vol) expanded by smconv via nibble-swap-OR (0x07→0x77); then note, instr, vol bytes;
  0x00 ends row.
- Only ONE module fits in the soundbank; symbol `MOD_POCKET_BOTANICA_DAWN` (=0) comes from
  the .it filename via smconv.