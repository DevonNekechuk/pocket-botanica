# Music archive — durable artifacts

This directory holds the **original energetic theme** ("pollen resurrection",
v0.4/v0.5 music) so it can always be restored, even though the shipped game
now plays the slower, more relaxed alternate track.

## Contents

| File | What it is |
|---|---|
| `pocket_botanica_energetic_v1.it` | The original Impulse Tracker module (110 BPM, speed 3, 20 orders, ~3.5 min/loop). Byte-identical to `res/pocket_botanica.it` as shipped in v0.5. md5 `08d0cf97acfa5f12d3cce8b3254ba2a4`. |
| `pocket_botanica_energetic_v1.spc` | Standalone SPC render of the same module (`smconv -o ... res/pocket_botanica.it`). md5 `64328f7cd29ae90f820e6166b16f9135`. Kept for reference/playback outside the game; the game does **not** load it. |

## Currently shipped track

`res/pocket_botanica_relaxed.it` — same samples/instruments/patterns as the
original, but re-arranged and slowed down:

- tempo 110 -> 76 BPM (speed stays 3, so ~30% slower rows/sec)
- new 20-order arrangement (~4.2 min/loop) using only the calm pattern cast
  {17, 15, 16} (sparse motifs) and {13, 6, 5, 7} (pads / gentle pulse);
  the busy/energetic patterns (0-4, 8-12, 14) are left unplayed
- title tag: `pollen resurrection (R)`

The original `.it` is **not** deleted: `res/pocket_botanica.it` is still in
place, and this directory is the durable copy.

## How to go back to the energetic track

Only two lines change; no assets need regenerating:

1. `game/Makefile`:
   ```
   AUDIOFILES := res/pocket_botanica.it
   ```
   (point it back at the original; or copy
   `res/music_archive/pocket_botanica_energetic_v1.it` over
   `res/pocket_botanica_relaxed.it`)
2. `game/src/main.c`:
   ```
   spcLoad(MOD_POCKET_BOTANICA);
   ```
   (the generated `soundbank.h` names the symbol after the file, so switching
   `AUDIOFILES` back also switches the symbol back; rebuild with
   `cd game && unset PVSNESLIB_HOME && make`)

`spcPlay(0)` / `spcSetModuleVolume(100)` / loop behaviour are unchanged —
the player loops whichever single module is in the soundbank (default:
restart from the beginning).
