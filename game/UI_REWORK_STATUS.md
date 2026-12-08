# UI rework — debug status & plan (2026-12-08)

Durable checkpoint for the v0.10 text-readability surgery (uncommitted UI rework).
Paused mid-implementation: root cause is **fully found and verified**; the fix is
**designed but not yet written**. This doc records the insights, the in-flight
state, and the exact next steps.

Tree state at pause:

- HEAD = `c9bf506` (art vibrancy pass, frozen/un-archived). `origin/main` = `8d24acd` (build 009). Push blocked on GitHub PAT.
- Uncommitted: `game/src/main.c` (surgery + one TEMP probe, see below), `game/ISSUES.md`, untracked `game/res/ui_tiles.inc`, `tools/art/gen_ui_tiles.py`.
- TEMP probe in `main.c` title case 1 (~line 1163): `consoleDrawText(2, 2, "AaBb0123 !#@$");` — diagnostic only, remove before finalizing.

---

## 1. Root cause of the black screen — CONFIRMED

The surgery placed a **16 B/tile (2bpp planar) font** at `0xA000` (word `0x5000`),
but mode-1 BG0 (the text layer) fetches **32 B/tile (4bpp)** (`TileShift=5`,
verified live: `[conv0] TS=5`). Consequences:

1. Map cell value 0 (every cleared text-map cell) fetches tile 0 = bytes
   `0xA000..0xA01F` = glyph0 (16 B) + glyph1 (16 B) packed as one 4bpp tile.
   Glyph1 (`!`) has ink, so **tile 0 is non-blank** (probe: `buf=1`, ctl
   baseline: `buf=2` = BLANK_TILE).
2. BG0 draws first in mode 1 with depth Zl=43 (Zh=47 for tiles with bit 13).
   The whole screen gets painted at depth 43 with pixels whose palette entries
   are 0x0000 (text palette entries 4-15 are zero, and entry 0 is 0x0000 by
   design) — **invisible but Z-blocking**.
3. BG1 art draws at Zl=42 → loses `Z1 > DB` on every pixel → no art anywhere.
   Backdrop (Z1=1) is blocked too. Result: fully black screen.

Evidence chain (headless snes9x fork, f=89 unless noted):

- `[conv0]` cur: `buf=1 pc0=04` vs ctl: `buf=2 pc0=00` (BG0 tile 0 blank status).
- `[dt16]` (art tile draw): cur `Z1=42 DB=43` (Z-lost) vs ctl `Z1=42 DB=0`.
- `[post]` pre-backdrop: cur 0 non-black px vs ctl 28672.
- Earlier PATCH_ART (0xD000 fill) / PATCH_TXT (0xB000 fill) behaviors all
  consistent with BG0 Z-blocking.
- The old "CGRAM entry 0 zeroed" anomaly is **not a bug**: `text_pal_ext[0]`
  is 0x0000 by design ("0 = transparent"); cur CGRAM matches the code.

Also resolved: `SL=8 LC=7` in tile-draw probes is normal — BG0 VOffset=1 →
VirtAlign=1 → first draw starts at tile row 1 for 7 lines.

## 2. SNES 4bpp tile format — decoded and verified 3 ways

This is the format gfx4snes emits for `.pic` sheets and snes9x decodes; all
correctly-rendering art uses it.

Per 8x8 tile, 32 bytes:

- Row `r` (0-7) uses source bytes `s0=d[2r]`, `s1=d[2r+1]`, `s2=d[2r+16]`, `s3=d[2r+17]`.
- Pixel `N` (0=leftmost) = `s0.bit(7-N) | s1.bit(7-N)<<1 | s2.bit(7-N)<<2 | s3.bit(7-N)<<3`.
- I.e. bytes 0-15 = bitplanes 0-1 (plane j of row r at byte 2r+j), bytes 16-31 =
  bitplanes 2-3 (plane j of row r at byte 16+2r+j). Each plane-row byte has
  **bit 7 = leftmost pixel**.

Verification:

1. snes9x `ConvertTile4` + `pixbit` model (note `LSB_FIRST` is defined,
   port.h:335) reproduced emulator cache output exactly for two calibration
   tiles (PASS=1: in `12 34 .. 56 78` → row `00 0C 0A 0F 08 06 05 00`;
   PASS=2: in `11 11 .. 11 11` → row `00 00 00 0F 00 00 00 0F`).
2. End-to-end capture: the PASS=1 tile rendered on screen as the predicted
   gray levels `[_,12,10,15,8,6,5,_]` (0-bytes = transparent → art beneath).
3. Source-level match: gfx4snes `tiles.c: tiles_save()` packs exactly this way
   (`for b in 0,2: for y: plane b row, plane b+1 row`, `data = data<<1 | bit`
   over x=0..7 → bit 7 = pixel 0). `title_bg.pic` tile 0 decodes to a
   plausible image structure under this model.

Cache/draw semantics (snes9x): decoded tile cache row = 8 bytes, each byte a
palette index used directly (`ScreenColors[Pix]`); pixel index 0 = transparent
(skipped). Blank detection: all-zero decode → `BLANK_TILE` → layer skips the
cell entirely (no Z write).

## 3. consoleDrawText char→tile mapping — VERIFIED

Probe: built ROM with `consoleDrawText(2, 2, "AaBb0123 !#@$")` on the title
screen, dumped WRAM `scr_txt_font_map` (0x7E8008) via the harness `.wram`
sidecar (dump covers RAM[0x8000..0x8810]; map at dump offset 8).

Result: map cell = `(char - 0x20) | 0x2000`.

- 'A' (0x41) → 0x2021, 'a' (0x61) → 0x2041, ' ' (0x20) → 0x2000, etc.
- Glyph tile index = `char - 0x20` → glyphs live at tiles 0-95.
- Bit 13 (0x2000) is set on every text cell. In snes9x it is the per-tile
  priority bit (`(Tile & 0x2000) ? Zh : Zl`): text layer Zh=47/Zl=43, art
  Zh=46/Zl=42. Both text depths beat art; harmless for the single-layer panel.

## 4. VRAM layout (word addresses; byte addr = 2x)

| Region | Word | Byte | Contents |
|---|---|---|---|
| Font tiles | 0x5000-0x55FF | 0xA000-0xABFF | tiles 0-95 = chars 0x20-0x7F, 96 x 32 B |
| Box tiles | 0x5600-0x571F | 0xAC00-0xAD3F | tiles 96-104, 9 x 32 B |
| Text map | 0x5800-0x5BFF | 0xB000-0xB7FF | 32x32 u16 |
| Art tiles | 0x1000 | 0x2000 | .pic sheets (4bpp, correct) |
| Art map | 0x6800 | 0xD000 | entries have bit 10 set → CGRAM 16-31 |

The word addresses in `main.c` are already correct for 32 B/tile — only the
tile *data format* is wrong. Tile 0 must be fully blank (space char maps to
tile 0, and cleared cells map to tile 0).

## 5. Fix design (NOT yet implemented)

1. `tools/art/gen_ui_tiles.py`: replace the 16 B/tile 2bpp packing with
   32 B/tile 4bpp bitplane packing:

   ```python
   def pack_tile4(px):
       """px: 8x8 matrix of palette indices 0-15. Matches gfx4snes tiles_save()."""
       out = []
       for b in (0, 2):            # bitplane pairs
           for y in range(8):
               for bb in (b, b + 1):
                   data = 0
                   for x in range(8):
                       data = (data << 1) | (1 if (px[y][x] & (1 << bb)) else 0)
                   out.append(data)
       return bytes(out)
   ```

   - `font_tiles()`: 96 tiles; tile 0 (space) = all-zero px (blank); letter
     tiles: glyph pixel → idx 2 (white ink), non-glyph → idx 1 (navy backing,
     keeps the opaque-box-cell design). Mask source `/tmp/opencode/fonttest/font.raw`
     exists (if lost: ink plane is recoverable from the current ui_font_bin —
     `p1` plane = `data[2r+1]`, bit `7-x` = pixel x ink).
   - `box_tiles()`: same packing, design chars 0-3 = palette indices.
   - Sizes: font 3072 B, box 288 B. Update docstrings/comments (no more
     "16 bytes per tile / 2bpp planar").
2. `game/src/main.c`:
   - Remove the TEMP probe line (title case 1).
   - `text_commit()` fixup: change `if (map[...] == 0)` to
     `if ((map[...] & 0x1FFF) == 0)` so **space cells inside panel rects**
     (0x2000, not caught by `== 0`) get BOX_FILL — otherwise art bleeds
     through panels at every space (the tile-0-transparent requirement makes
     spaces transparent).
   - Fix stale comments: layout block (~lines 63-84) still describes the
     abandoned "panel in art layer tile window, tile 960 / 0x9800 / 0x4C00"
     design and calls ui_box_tiles "4bpp planar like the .pic sheets" (now
     true again after the fix); text_panel comment says "2bpp tiles".
3. Rebuild (`cd game && unset PVSNESLIB_HOME && make`), verify per §7.

## 6. Harness / tooling state (all in /tmp/opencode — EPHEMERAL, not in repo)

snes9x 1.53 fork at `/tmp/opencode/snes9x-1.53`, build dir `build/`:

- `headless.cpp`: `PATCH_FONTTEST` hook (f=85: test tile @0xA000 + gray-ramp
  CGRAM 0-15 into `PPU.CGDATA` and `IPPU.ScreenColors`; f=89: arm
  `g_snes9x_dbg_text1` AFTER cache flush), `CACHEFLUSH`, `PATCH_ART`,
  `PATCH_TXT`, `PATCH_TILE0`, `pv_*` render-time snapshots, `<frame> DUMP=`
  scripts (`.vram .cgram .regs .regs2 .oam .wram .dsp .ppu .ippu` sidecars;
  `.wram` = RAM[0x8000..0x8810]).
- `tile.cpp`: `[conv]`/`[conv0b]` probes in GET_CACHED_TILE (decode results +
  VRAM bytes), `[dt16]`/`[dtx0]` probes in the unclipped DRAW_TILE macro
  (Offset/StartLine/LineCount/Z1/DB/S/palette).
- `gfx.cpp`: `[dbg0/1]` (BG config at f=89), `[dbgT0/1]` (first tile fetch),
  `[post]` pre/post-DrawBackdrop non-black counts, `[clip]`, `[zbuf]`,
  `[bg0/1]` render-entry state.
- Gotchas learned: probe flags must be armed AFTER the f=89 CACHEFLUSH or they
  see stale cache decodes; `Z1` is a macro (`#define Z1 GFX.Z1`) — writing
  `GFX.Z1` inside probed macros self-expands; harness frame hooks run at frame
  boundaries (off-by-one vs render-time one-shots); link list must include
  `tile.o` (dropping it once caused undefined S9xSelectTile* refs).
- Rebuild: compile changed `.o` with
  `-O2 -std=gnu++14 -w -fpermissive -DMITSHM -include cstdint -include unistd.h -I.. -I../apu -I../filter`,
  relink with full object list (headless.o apu/*.o bsx.o c4*.o cheats*.o clip.o
  conffile.o controls.o cpu*.o crosshairs.o dma.o dsp*.o fx*.o gfx.o globals.o
  logger.o memmap.o movie.o obc1.o ppu.o reader.o sa1*.o screenshot.o sdd1*.o
  seta*.o snapshot.o snes9x.o spc7110.o srtc.o tile.o filter/*.o -lm -lpthread).
- Run: `rm -f ~/.snes9x-headless/*.srm && timeout 120 ./snes9x-headless <rom> 90 <out.raw> <script>`.
- Control build: `/tmp/opencode/ctl009/game/pocketbotanica.sfc` (c9bf506).
- `pvsneslib` headers/libs: `/tmp/opencode/ctl009/pvsneslib-home/pvsneslib`
  (precompiled only, no sources; doxygen html has no consoleDrawText impl).
- capstone installed (`pip --break-system-packages`) but its MOS65XX 65816 mode
  is broken (CS_ERR_MODE); don't rely on it for disassembly.

## 7. Verification plan after the fix

1. `make` → run harness 90 frames → title screen must show the art (no black
   screen); capture non-black pixel count should jump to ~ctl levels.
2. Temporarily re-add a title-screen probe: `text_panel(4, 10, 24, 6);` +
   `consoleDrawText(6, 11, "THE QUICK BROWN FOX");` → capture → expect solid
   navy field, clean 1px light/mid border, white glyphs, **no art bleed at
   spaces**, no jagged edges.
3. Remove probe, rebuild, final clean capture.
4. User emulator confirmation (ground truth) — then formalize build 010
   (ISSUES.md section, archive `pocketbotanica.sfc.010`, commit, push needs PAT).

## 8. Dead ends — do NOT re-test

INIDISP/blanking; static PPU/IPPU/OAM/regs state; VRAM churn; stale tile cache
(CACHEFLUSH changes nothing); ZBuffer depth blocking (empty at frame start);
palette routing (art=CGRAM 16-31 via map bit 10, verified); CGDATA/ScreenColors
staleness (render-time == dump-time); stale ROM; window-register writes
($2123-26 never written; computed clip Count=1 L=0 R=256 both builds);
"entry 0 zeroed" (by design, see §1).

## 9. Constraints (unchanged)

- 816-tcc: no stdint.h (u8/u16/s8/s16), no anonymous enums, no C99 for-loops,
  no malloc/printf/floats, no `static const` in switch cases, C89 + static
  helpers, non-blocking state machines.
- Build: `cd game|musiclab && unset PVSNESLIB_HOME && make`; ROM exactly
  256 KB; hdr.asm AUTOHDR.
- Do not archive as a build or label a release until user approves.
- `artwork_source/` and `samples/` stay gitignored.
- User is audio/visual ground truth (headless harness muted).
- Pre-existing stripe artifact (ISSUES #8, x%8 in {3,4}) is NOT from this
  rework; art frozen — leave alone.

## 10. Open follow-ups (after black screen + text verified)

- Loop throttling (~1 main-loop iteration per 3 frames, NMI every frame) —
  re-verify against the fixed ROM; likely cosmetic but worth a look.
- CGRAM 64-79 divergence (cur ramp vs ctl sparse) — unidentified writer,
  $2122 untraced; low priority, no known visual impact.
- REGTRACE coverage gaps ($2108-0A, $210B-0C, $2122, $2123-26 untraced) —
  extend only if a future bug needs it.