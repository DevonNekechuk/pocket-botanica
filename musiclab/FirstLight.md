pace for song is 90 beat per minute - around 667 ms per note with equal pacing

first progression played with dynamics moving from mezzo-piano to forte
C4 E4 G4 F4 A4 C5 G4 B4 D5 D4 F4 A4 

second progression played with dynamics moving from forte to mezzo-piano
C4 E4 G4 F4 A4 C5 G4 B4 D5 D4 G4 E4 

the final resting chord is played in pianissimo - very softly and held for 6 beats
chord(E3-G3-C4) 

then repeat

---

## Assistant notes — snapping plan & open questions (added 2026-12-06)

Your spec reads cleanly; nothing below changes your performance content.
Open questions are Q1..Q5 — answer inline here or in chat.

### Beat ↔ row-grid map (proposed, pending Q1)

- SNESMOD rows are whole ticks, so exact 667 ms isn't representable. The
  nearest row-grid point is **tempo=140, speed=36 → 670 ms per row (+0.5%)**.
- 1 note = 1 row. Progression = 12 rows ≈ 8.0 s. Final-chord hold = 6 rows
  ≈ 4.0 s. Full cycle = 12+12+6 = 30 rows ≈ 20.1 s, then loops.
- Side benefit: at 670 ms spacing the ~445 ms envelope swell finishes inside
  each note (the current 350 ms spacing cut every note off mid-swell).

### Dynamics mapping (proposed numbers, pending Q3)

IT volume column: 0x00–0x40 = set (0x41+ would be a slide, which we avoid).

| word        | proposed vol | note            |
|-------------|--------------|-----------------|
| pianissimo  | 0x14 (20)    | pp              |
| mezzo-piano | 0x28 (40)    | mp              |
| forte       | 0x40 (64)    | f (max of set)  |

### Decisions (answered 2026-12-06)

- Q1: **yes** — 667 ms per single note (~2× slower than the old 350 ms build).
- Q2: **keep `D4 G4 E4`** (assistant pick) — chord-tone preview / appoggiatura
  lead-in into the final C chord. Swap to `D4 F4 A4` if it fights the resolve.
- Q3: **per-chord steps** — the 3 notes of a chord share one volume level.
- Q4: **seamless** — 1 note = 1 row, no gaps between chords.
- Q5: **breath** — a short silence after the 6-beat chord before the loop.

### Open questions

- **Q1 (rate):** confirm 667 ms is per single note — 12 notes ≈ 8 s per
  progression, i.e. ~2× slower than the current 350 ms build. Yes?
- **Q2 (notes):** progression 2 ends `D4 G4 E4` (progression 1 ends
  `D4 F4 A4`). Intentional voice-lead into the final C chord, or a slip?
- **Q3 (dynamics shape):** smooth per-note ramp across the 12 notes, or
  per-chord steps (the 3 notes of a chord share one level)?
- **Q4 (gaps):** seamless note stream, or a short breath (1 empty row)
  between each 3-note chord?
- **Q5 (loop):** after the 6-beat chord, restart progression 1 immediately
  at mp, or insert a breath first?

