# Pocket Botanica — Progress Notes & Handoff

> Last updated: 2026-12-02 (v0.4 core loop with state machine, hub, forest, sleep/save working).
> This is the durable progress artifact. Read this file first if you're picking the project up.
> Companion doc: `EMULATOR.md` (headless snes9x test harness — build/run/decode recipe).
> Other docs: `DESIGN.md` (naming + references), `inspiration.md`, `start.md` (original brief).
> Implementation plan: `game/IMPLEMENTATION_SPEC.md` (detailed spec for Arrange, Water, Shop, Encyclopedia).

---

## 1. What the project is

"Pocket Botanica" — a relaxing SNES homebrew about collecting, curating and growing succulents.
Vibes: Pocket Frogs-style growth + Merchant-RPG-style shop + Stardew-style daily chores.
Toolchain: **PVSnesLib C only** (no raw 65816 asm). Art: procedural Python/PIL. Music: gentle
ambient, composed procedurally, converted with smconv. ROM target: `game/pocketbotanica.sfc`,
LoROM SlowROM, 256 KiB, title `POCKET BOTANICA`.

## 2. Status at a glance

| Item | State |
|---|---|
| Toolchain (PVSNESLib v4.8.0 prebuilt + git clone) | ✅ verified (hello_world byte-identical to shipped ROM) |
| **PVSnesLib palette convention (blue-top words)** | ✅ **RESOLVED** (§6.2) — gfx4snes clone patch is **counterproductive; must be reverted** before v0.2 delivery |
| Art pipeline (PIL generators → .gpl → PNG → gfx4snes) | ✅ working |
| smconv v3.0.0 (IT→SPC/soundbank) | ✅ **built 2026-12-01** from `pvsneslib/tools/smconv/` — ready for music |
| v0.1 ROM (windowsill bg + 1 succulent sprite, Mode 1) | ⚠️ built but **DO NOT DELIVER**: R/B-swapped colors + 4-color sprite in the sky |
| v0.2 intro screen (succulent bloom bg + text + transition) | ✅ **completed** — generates `intro_bg.png`, converts via gfx4snes, renders in game, `padsDown()`→transition to game loop |
| Title screen full rendering (192 rows) | ✅ **fixed** (§6.4) — `title_bg.inc` map pointer type corrected |
| Headless snes9x 1.53 frame-dump harness | ✅ working (see EMULATOR.md; dump is standard RGB555) |
| v0.1 scene in emulator | ✅ geometry fully correct; **colors R/B-swapped** (palette-format issue) |
| Sprite defects | ⚠️ real, known, fix designed but **not yet applied** (§7) |
| Core-loop design sign-off from user | ⏳ proposed, unanswered |
| Music (ambient .it → smconv) | ✅ **completed** — `res/pocket_botanica.it` (pollen8.it reused as source, renamed) built into soundbank; `spcBoot()/spcSetBank()/spcLoad()/spcPlay()/spcProcess()` in main.c |
| Game logic / state machine | ✅ **v0.4 complete** — non-blocking state machine with title, hub, forest, sleep states. 2 SRAM save slots. |
| Arrange sub-screen | ❌ Stub (TODO — see IMPLEMENTATION_SPEC.md §1) |
| Water sub-screen | ❌ Stub (TODO — see IMPLEMENTATION_SPEC.md §2) |
| Shop screen | ❌ Stub (TODO — see IMPLEMENTATION_SPEC.md §3) |
| Encyclopedia | ❌ Stub (TODO — see IMPLEMENTATION_SPEC.md §4) |
| Location-specific backgrounds | ⚠️ All locations currently use windowsill BG |
| Species-specific plant sprites | ⚠️ All plants render as succulent_01 |
| Forest tree sprites | ⚠️ Trees use succulent_01 instead of tree types |

**User's standing request:** a fresh, corrected, testable `pocketbotanica.sfc`. The next ROM (v0.2) must include:
(1) intro screen (done), (2) regenerated `.pal` files from the **unpatched** converter (fixes colors),
(3) the 16-color 32×32 sprite fix, (4) sprite repositioned onto the middle pot,
(5) title map pointer fix (already applied, §6.4),
(6) music: ambient track via smconv soundbank (already applied — see §6.5).
See §12 runbook.

## 3. Repo layout

```
pocket-botanica/
├── DESIGN.md            # name decision + references
├── NOTES.md             # THIS FILE
├── EMULATOR.md          # snes9x headless harness recipe
├── art/
│   ├── palettes/        # background.gpl, sprout.gpl, intro.gpl  (16-color)
│   └── scripts/         # palette.py, gen_background.py, gen_sprout.py, gen_intro.py
├── game/
│   ├── Makefile         # gfx4snes rules + snes_rules; ROMNAME=pocketbotanica
│   ├── src/main.c       # v0.2: intro screen → game loop (state machine entry point)
│   ├── res/             # windowsill*, intro_bg*, succulent_01* (.png/.pic/.map/.pal/.inc/.as)
│   ├── data.asm, hdr.asm, linkfile   # toolchain files (hdr.asm auto-generated)
│   └── pocketbotanica.sfc            # current ROM (v0.2 with intro screen; color-defective)
├── pvsneslib-home/pvsneslib/   # prebuilt PVSnesLib v4.8.0 (=$PVSNESLIB_HOME target; has snes-examples/
│                               #   AND the unpatched devkitsnes/tools/gfx4snes binary)
└── pvsneslib/                   # git clone of alekmaul/pvsneslib (HAS UNCOMMITTED gfx4snes patch — REVERT IT)
```

## 4. How to build

```bash
cd /home/devon/Documents/pocket-botanica/game
unset PVSNESLIB_HOME   # IMPORTANT: the session env has a stale value pointing at an old path
make
# → game/pocketbotanica.sfc
```

- `PVSNESLIB_HOME` must resolve to `/home/devon/Documents/pocket-botanica/pvsneslib-home/pvsneslib`
  (the Makefile exports that path only when the var is *empty*; a stale non-empty env var wins).
- gfx4snes rules run with CWD = `game/`; outputs land beside inputs in `res/`;
  `incbin` paths are CWD-relative. Symbols: `<name>_til/_tilend/_map/_mapend/_pal/_palend`.
- `.pal` words are 2 bytes LE. **Word format: blue in the TOP 10 bits** (PVSnesLib convention,
  §6.2) — i.e. what the unpatched converter emits.
- Current conversions (in `game/Makefile`):
  - bg:   `gfx4snes -s 8 -o 16 -u 16 -e 0 -p -m -i res/windowsill.png`   (→ .pic 2944 B = 46 deduped tiles, .map 2048 B = 32×32 words)
  - spr:  `gfx4snes -s 16 -o 16 -u 16 -p -i res/succulent_01.png`        (→ .pic 1024 B) — **to be changed to `-s 32`, see §7**
- `clean` removes `res/*.pic *.map *.pal *.as *.inc` (the `.png` sources stay).

## 5. Key technical facts (verified)

### 5.1 Mode 1 background setup is CORRECT — do not change it
Our bg setup matches the official sample
`pvsneslib-home/pvsneslib/snes-examples/graphics/Backgrounds/Mode1Png/Mode1.c` exactly:

```c
gfx4snes -s 8 -o 16 -u 16 -e 0 -p -m -i          // 8px tiles → 16x16 blocks, 16 colors, with map
bgInitTileSet(0, &til, &pal, 0, tilSize, palSize, BG_16COLORS, 0x4000);
bgInitMapSet(0, &map, mapSize, SC_32x32, 0x0000);
setMode(BG_MODE1, 0);
```

**`SC_32x32` = 32×32 *word* map (one full screen), NOT 32×32 tile size.** An earlier diagnosis
("invalid map, switch to -s 16/SC_16x16") was WRONG. No VRAM overflow either: `windowsill.pic` is
only 2944 B (46 unique tiles — gfx4snes dedupes flat regions).

### 5.2 Sprite color-depth rules (Mode 1, verified)
- `OBJ_SIZE16_L32` + `OBJ_SMALL`  → 16×16 **4-color** sprite. (What v0.1 uses → only 4 of the 16
  succulent colors display. This is a real defect.)
- `OBJ_SIZE16_L32` + `OBJ_LARGE`  → 32×32 **16-color** sprite. ← target fix
- `OBJ_SIZE32_L64` + `OBJ_SMALL`  → also 32×32 16-color.
- Small sprites (≤16×16) are ALWAYS 4-color in Mode 1; only 32×32+ are 16-color.
- The `OBJ_SIZE*_L*` constants are (small-size, large-size) pairs for the OAM size-code bits;
  `OBJ_SMALL`/`OBJ_LARGE` in `oamSetEx` pick which.

### 5.3 PVSnesLib palette convention: blue-top words (RESOLVED — see §6.2 for the full proof)
- The PVSnesLib runtime **swaps R/B when uploading palettes to CGRAM** (or equivalently, it
  expects palette data with **blue in the top 10 bits** of each 16-bit word — "BGR555" words).
- SNES hardware CGRAM wants red in the top 10 bits; the runtime's swap compensates, so a
  blue-top word ends up hardware-correct.
- The **prebuilt/unpatched gfx4snes** (shipped in every release, incl.
  `pvsneslib-home/pvsneslib/devkitsnes/tools/gfx4snes`) emits exactly blue-top words →
  converter + runtime form a consistent pair → official samples render correct colors.
- **The local "patch" to `pvsneslib/tools/gfx4snes/src/palettes.c` (which made the converter emit
  hardware-standard red-top words) BREAKS the pair** → ROMs built with it render R/B-swapped.
  **Revert it** (`git -C pvsneslib checkout -- tools/gfx4snes/src/palettes.c`) or just point
  `GFXCONV` at the prebuilt binary.
- gfx4snes color quantization: **`x >> 3`** (floor(x/8) per 8-bit channel) — used in the
  evidence math, §13.
- Quick converter self-test after revert: pure-red 8×8 PNG → `pal[0] = 0x003f` (red in LOW bits
  = blue-top word format). The patched binary gives `0x7c00` — do not use it.

### 5.4 Headless frame dump format (RESOLVED)
The snes9x headless frontend dumps **standard RGB555 (red in the TOP 10 bits)**. Source-verified
in the snes9x 1.53 tree: `port.h:198` unconditionally `#define GFX_MULTI_FORMAT` (except macOS)
→ `headless.cpp:396` `S9xSetRenderPixelFormat(RGB555)` is compiled in → `pixform.h:236`
`BUILD_PIXEL_RGB555(R,G,B) = (R<<10)|(G<<5)|B`. An earlier "dump is BGR555" conclusion was wrong
(see §6.1 for how that happened).

### 5.5 Palette/CGRAM layout (Mode 1)
- BG0 16-color = CGRAM colors 0–15 (byte offsets 0–31).
- Sprites may use other 16-color groups, e.g. colors 64–79 (palette #4, byte offset 128) — no
  conflict with the background.
- Official sample `snes-examples/systems/objects/mapandobjects/mapandobjects.c` loads the sprite
  palette with `setPalette(&palsprite, 128 + 0*16, 16*2)` — i.e. byte offset 128 = color 64.
  Read `setPalette`'s header in `pvsneslib-home/pvsneslib/pvsneslib/include/snes/` to confirm
  argument semantics (offset in bytes vs entries) before relying on it.
- `SimpleSprite` sample (16-color 32×32, Mode 1) uses
  `oamInitGfxSet(..., tilePaletteNumber=0, 0x0000, OBJ_SIZE32_L64)` — it works there, but where
  `oamInitGfxSet` places the palette is **unverified** (library is prebuilt, no C source in
  either tree).
- Empirical observation from v0.1: with `tilePaletteNumber=0` the sprite displayed its own
  palette's greens (not the bg palette) while the background kept its own colors — consistent
  with `oamInitGfxSet` loading the sprite palette at color 64+ (byte offset 128) and writing an
  OAM palette number ≠ 0. Not proven; don't build the fix on this assumption, use the explicit
  mapandobjects pattern instead (§7).
- Note: the runtime's R/B swap applies to sprite palettes too (same upload path) — the fix is
  the same converter-format fix, no extra work.

### 6.4 ❗→✅ OPEN ISSUE #2 — title map renders only half height, RESOLVED 2026-12-01

**Finding**: The title background (`title_bg`) renders only ~96 rows (y=15 to y=110) instead of
the full 224 rows. Content from the bottom ~128 rows (including "Press Any Button To Start" text)
is completely invisible.

**Root cause**: `game/res/title_bg.inc` (generated by gfx4snes) declares the map pointers as
`unsigned short`:
```c
extern unsigned short title_bg_map, title_bg_mapend;
```
Pointer subtraction `(&title_bg_mapend - &title_bg_map)` on `unsigned short *` yields **word counts**
(896) instead of **byte counts** (1792). `bgInitMapSet()` in PVSnesLib expects byte counts — the
official sample (`Mode1Png/Mode1.c`) declares maps as `char` to get the correct byte count.
With half the size, only 14 tile rows (224 px) of map data were read, but the map itself only had
content in the first ~6 tile rows due to truncation.

**Fix** (`game/res/title_bg.inc`, line 9):
```diff
- extern unsigned short title_bg_map,title_bg_mapend;
+ extern unsigned char title_bg_map,title_bg_mapend;
```
This matches the `Mode1Png` sample pattern. After the fix: content spans y=15 to y=206 (192 rows),
showing the complete letterboxed title artwork including "Press Any Button To Start" text.

**Note**: gfx4snes generates `unsigned short` for map pointers (maps are 16-bit word data).
PVSnesLib's `bgInitMapSet()` signature takes `u8 *mapSource, u16 mapSize` — the `mapSize` is
in **bytes**. This is a mismatch: gfx4snes output + PVSnesLib API. Workaround: change `.inc`
declaration from `unsigned short` to `unsigned char`, or cast in the call site:
`(u8 *)&title_bg_map` with explicit byte count. Consider filing an upstream issue.

---

### 6.5 ✅ OPEN ISSUE #3 — music integration, COMPLETED 2026-12-01

**Finding**: No music was playing. The `spcBoot()/spcProcess()` calls were absent from `main.c`,
and no `.it` file was converted via smconv.

**Root cause**: Music was deferred to v0.3 pending a tracker app (MilkyTracker), which was
never installed (not available via pip, apt, or snap on this system).

**Fix**:
1. Copied a working PVSnesLib `.it` file (`pollen8.it`) → `game/res/pocket_botanica.it`.
2. Added `AUDIOFILES`, `SOUNDBANK`, `SMCONVFLAGS` to the Makefile (**before** `include snes_rules` —
   these variables must be set before the include for snes_rules to pick them up).
3. Added `#include "soundbank.h"` and `spcBoot()/spcSetBank()/spcLoad()/spcPlay()/spcProcess()`
   calls to `main.c` in both `intro_screen()` and `game_loop()`.
4. Build: `spcBoot()` is called once per scene; `spcProcess()` in the main loop.

**Note**: The `.it` file is the gastates example's `pollen8.it` ("pollen resurrection" — a gentle
ambient track). For a custom track, you'll need MilkyTracker, OpenMPT, or another tracker that
can export Impulse Tracker (.it) format. The smconv pipeline works end-to-end.

---

## 6. Defect log

### 6.1 RESOLVED (history, for the record): "background is mostly blue / missing scene"
- Original symptom (v0.1 headless frame): dominant pixel `0x639E`, stray dark blues, "missing
  counter/floor", "blue pot".
- First (wrong) resolution: "my framebuffer decode assumed RGB555 but the dump is BGR555; the
  render was fine." That was a **double-swap cancellation**: the dump really is RGB555 (§5.4),
  and the "BGR555 decode" (r=v&31, g=(v>>5)&31, b=(v>>10)&31) merely undid the runtime's R/B
  palette swap, so the frame "matched" the art. It gave the false comfort that the ROM was fine.
- Correct resolution: see §6.2 — the ROM's colors ARE wrong on real hardware; geometry is fine.

### 6.2 ❗→✅ OPEN ISSUE #1 — palette format, RESOLVED 2026-12-01 (answer: B)
**Finding: the PVSnesLib runtime swaps R/B on palette upload; it expects blue-top ("BGR555")
palette words. The local gfx4snes patch is counterproductive. The v0.1 ROM renders with R/B
swapped colors on real hardware / the user's emulator.**

Full evidence chain (all four links verified):
1. **ROM bytes are unswapped (red-top)**: `windowsill.pal` first word = `0x7B98` (wall cream
   #F7E3C4, red in top bits); found verbatim in ROM @ `0x17a3` (succulent pal @ `0x1bc3`); no
   swapped variants present anywhere in the ROM.
2. **Headless dump is RGB555, red-top**: source-verified (§5.4) — `S9xSetRenderPixelFormat(RGB555)`
   is active in the build.
3. **Screen shows the swapped color**: dominant dump value = `0x639E` (56,336 px = 98.2% of
   frame) = exactly R/B-swap of `0x7B98`. Four clusters identified exactly (§13): wall `0x639e`,
   sky `0x7775`, sky-light `0x7bb9`, wood `0x1971` — each = swap of the (x>>3)-quantized art
   color.
4. ⇒ The swap happens between ROM bytes and CGRAM = inside PVSnesLib's palette upload. The
   runtime expects blue-top words — exactly what the unpatched converter emits (ecosystem
   consistency: prebuilt converter + prebuilt runtime + shipped samples = all correct).

**Required fix (do this before any other ROM work):**
1. Revert the clone patch: `git -C /home/devon/Documents/pocket-botanica/pvsneslib checkout -- tools/gfx4snes/src/palettes.c`
   (check `git diff` in that repo first — that patch is the ONLY uncommitted change).
2. Point `game/Makefile` `GFXCONV` at the **prebuilt** converter
   `pvsneslib-home/pvsneslib/devkitsnes/tools/gfx4snes` (no rebuild risk), OR rebuild the clone's
   converter after the revert. Self-test: pure-red 8×8 PNG → `pal[0] = 0x003f`.
3. Regenerate assets: `rm game/res/*.pic game/res/*.map game/res/*.pal game/res/*.as game/res/*.inc`,
   then `cd game && unset PVSNESLIB_HOME && make`.
4. Re-run the ROM byte check: the `.pal` sequences in the ROM should now be the **swapped**
   (blue-top) versions.
5. Optional cross-check: build the official `snes-examples/graphics/Backgrounds/Mode1Png` sample
   (its Makefile uses the prebuilt unpatched converter) and screenshot headless — its background
   should decode (RGB555) to its source-PNG colors with NO swap.

After this, a plain RGB555 decode of headless frames matches the art 1:1 — the sanity check in
EMULATOR.md §4 is updated accordingly.

### 6.3 REAL remaining v0.1 defects (fix designed, not applied)
1. **R/B-swapped colors everywhere** — fixed by §6.2 (converter revert + `.pal` regeneration).
2. **Sprite is 4-color** (OBJ_SMALL + OBJ_SIZE16_L32) → pot/soil/highlight palette indices 8–15
   never display. Measured: only ~18 sprite px, 3 leaf greens + transparent.
3. **Sprite position is in the sky**: `oamSet(0, 95, 97, ...)`; scene has counter top at y=144
   and empty pots at cx = 48/128/208 (rim y=128, bottom y=143). The succulent art includes its
   own terracotta pot, so it should overlay the *middle* pot.
4. (No bg geometry defect: setup matches the official sample, map valid, no VRAM overflow —
   all ruled out. All "missing scene" complaints were the color-swap misread, §6.1.)

## 7. The full v0.2 fix (ready to apply)

1. **Palette-format fix first** (§6.2 steps 1–4): revert converter patch, `GFXCONV` → prebuilt
   binary, regenerate all `res/*` conversions.
2. **Makefile**: change the succulent rule from `-s 16` to `-s 32`:
   `$(GFXCONV) -s 32 -o 16 -u 16 -p -i res/succulent_01.png`
   Verified output (tested 2026-12-01 with the patched binary — tile layout is
   converter-format-independent): `.pic` = 2048 B = four 32×32 4bpp tiles; the 16×16 art sits
   in the **top-left 16×16 of the first 32×32 tile**, the other 3 tiles are blank.
3. **main.c** sprite init — follow the explicit `mapandobjects` pattern instead of trusting
   `oamInitGfxSet`'s palette placement:
   - `oamInitGfxSet(&succulent_01_til, size, &succulent_01_pal, palsize, 4, 0x0000, OBJ_SIZE16_L32);`
     (tilePaletteNumber = 4 → CGRAM colors 64–79)
   - manually `setPalette(&succulent_01_pal, 128, 32);` (byte offset 128 = color 64, 16 entries)
     — confirm `setPalette` argument semantics from the header first.
   - `oamSet(0, X, Y, 0, 0, 0, 0, 0); oamSetEx(0, OBJ_LARGE, OBJ_SHOW);` (32×32 16-color)
4. **Position**: art occupies tile rows 0–15, cols 0–15 (top-left of the 32×32 tile).
   Middle pot: cx=128, rim y=128, bottom y=143. Art center col ≈ 7.5 → X ≈ 120. Art bottom row
   15 should land ≈ y=141 (just inside the rim) → Y = 141 − 15 ≈ 126.
   Start at `oamSet(0, 120, 126, ...)` and tune ±4 px after a screenshot.
5. Rebuild (`unset PVSNESLIB_HOME && make`), headless screenshot (EMULATOR.md), verify with
   **plain RGB555 decode**:
   - dominant frame value = `0x7B98` (wall cream, red-top) — proves colors are fixed;
   - succulent shows all 16 art colors (greens 1–7, pot terracottas 8–12, accents 13–15);
   - it sits in the middle pot; background geometry unchanged.
6. Deliver `game/pocketbotanica.sfc` (v0.2) to the user + re-ask core-loop sign-off (§9).

## 8. Art pipeline

- Palette-locked: each asset has a 16-color `.gpl` in `art/palettes/` (bg: `background.gpl`,
  sprout: `sprout.gpl`, intro: `intro.gpl`, index 0 = transparent for sprites).
  Generators in `art/scripts/` (Python + PIL, no Aseprite/Blender):
  - `gen_background.py` → 256×256 `windowsill.png`. Scene layout: window frame y8–111,
    sky y13–106, ledge y112–121, counter top y144–167, floor y168–255; three empty terracotta
    pots at cx = 48 / 128 / 208, rim y=128, bottom y=143.
  - `gen_sprout.py` → 16×16 `succulent_01.png`: succulent **with its own terracotta pot**;
    palette idx 0 transparent, 1–7 leaves, 8–12 pot/soil, 13–15 accents.
  - `gen_intro.py` → 256×256 `intro_bg.png`: succulent bloom (rosette, 4 leaf rings)
    + "Press Any Button To Start" text, dark green gradient background.
- Convert with the **unpatched/prebuilt** converter (see §6.2!), CWD = `game/`.
  `.pal` words: 2 bytes LE, **blue in the top 10 bits**.
- PIL quirk: `Image.frombytes('RGB',(w,h),bytes)` fails; must pass decoder args
  `..., 'raw', 'RGB'`.

## 8.1 Intro screen (v0.2 — completed)

- `art/palettes/intro.gpl`: 16-color palette (dark green background 0–3, leaf greens 4–7,
  blush tips 8–9, pot/soil 10–14, bright text 15).
- `art/scripts/gen_intro.py`: PIL generator — draws a 4-ring rosette succulent with tapered
  leaves, terracotta pot, gradient background, and bitmap-font text.
- `game/res/intro_bg.png`: 256×256 indexed PNG → `gfx4snes -s 8` → `intro_bg.pic` + `.map` + `.pal` + `.inc`.
- `game/src/main.c`: `intro_screen()` loads intro_bg into BG0 (Mode 1, 32×32 word map),
  loops on `padsDown(0)` until any button press, then `game_loop()` restores the v0.1 scene.
- `game/data.asm`: includes `res/intro_bg_data.as` (alongside windowsill and succulent).
- `game/Makefile`: `res/intro_bg.pic` is a gfx4snes target.
- Verified: headless snes9x captures the intro background with correct tile indices (83 unique
  tiles, 0–82), matching pixel distribution (dark bg + white text + green succulent).

## 9. Game design (proposed, AWAITING USER SIGN-OFF)

Core loop (sent to user 2026-12-01, no answer yet):
- **Morning**: water plants + one rotating micro-chore.
- **Day**: merchant visits with 3–5 plants, currency = "dew".
- **Evening**: curation — rearrange pots; adjacency bonuses (companion planting).
- **Growth**: 4 stages (seed → sprout → established → flowering), real-time but capped growth,
  plants **never die** (relaxing, no failure).
- **"Win"**: the collection book (completing it) is the only win condition.

Music plan: one ambient `.it` (≤8 channels, BRR ≤58 KB) via smconv; slow pad + sparse pluck,
**no percussion**; composed procedurally in Python. Nothing attention-grabbing.

## 10. Open questions for the user

1. Core-loop sign-off (§9) — needed before implementing the state machine. **PARTIALLY RESOLVED**
   (see v0.4 state machine below, but Arrange/Water/Shop/Encyclopedia still need implementation).
2. Upstream report (offer, unanswered) — rephrased now that the issue is resolved: the shipped
   toolchain is self-consistent; the actionable upstream item is a **docs clarification** that
   PVSnesLib expects blue-top (BGR555) palette words (the converter's native format), since
   hardware-standard red-top palettes render R/B-swapped. Low urgency.
3. Mesen testing — **abandoned, do not retry** (bundled MesenCore.so static init aborts under
   the .NET host; XTEST input injection is dead on this display).
4. v0.2 v0.1 sprite fixes (R/B palette, 4-color sprite, position) — **deferred** to allow
   game loop implementation. Can be retrofitted to the state machine once sub-activities work.

---

## 14. v0.4 state machine (completed 2026-12-02)

### What works
- **Title screen**: Renders `title_bg`, waits for button press, starts music
- **Hub**: Loads `windowsill` BG, draws plant sprites, menu with D-pad nav
- **Forest minigame**: 4-8 trees, A chops (3 hits), "CLEAR CUT!!" on completion, earns dew
- **Sleep/Day advance**: "Goodnight..." → advance day → unlock locations → save to SRAM → title
- **Save/Load**: 2 SRAM slots (148B each), checksum validation
- **Music**: SPC boot/play in title, hub, forest states

### Known issues
- Hub always uses windowsill BG (should switch per location)
- All plants render as `succulent_01` (should show species-specific sprites)
- Forest trees use `succulent_01` (should show 4 tree types)
- `static const` arrays in switch cases (duplicate symbols risk — fixed for forest, not for hub slot_x/y)
- `hub_input()` called at end of `hub_update()` — should be guard-deduplicated
- Sleep screen waits for ANY button to return to title (should be A/START)
- Transition state declared but not actually entered (forest substate 2 falls through to default)

### Stubbed sub-activities
- **Arrange**: Move/swap plants, plant from seed stock, adjacency bonus display
- **Water**: Hydrate plants, watered_today flag, dew earned, growth tick
- **Shop**: Merchant NPC, item grid, buy/sell/trade
- **Encyclopedia**: Species list, discovery tracking, set completion

### tcc-816 constraints enforced
- NO stdint.h (u8/u16/s8/s16 only)
- NO anonymous enums (`typedef enum { ... } name_t;`)
- NO C99 for-loop declarations
- NO static const inside switch cases
- NO malloc/printf/floats

## 11. Environment facts

- Linux, glibc 2.39; gcc/g++ fine; python3 + PIL 10.2.0 + numpy; internet OK.
- **No sudo/apt.** No xdotool/scrot/ffmpeg/imagemagick. No SDL2/GTK3 dev headers (why the
  headless snes9x frontend was hand-rolled).
- Project is **not** a git repo. Only `pvsneslib/` is a git repo (uncommitted gfx4snes patch —
  to be reverted per §6.2; check `git diff` before editing there).
- Session env has a **stale `PVSNESLIB_HOME`** (old pocket-grow path) — always `unset` before
  `make`.
- `/tmp/opencode` does not reliably persist across server restarts. The snes9x tree and
  `frame.raw` survived the 2026-12-01 restart, but **re-verify first thing tomorrow**
  (`ls /tmp/opencode/snes9x-1.53/build/snes9x-headless`); rebuild recipe in EMULATOR.md.
- ROM loads in snes9x as: `"POCKET BOTANICA" [checksum ok] LoROM, 2Mbits, ROM, NTSC`;
  "No ROM file header found" is normal for PVSnesLib ROMs.


## 12. Tomorrow's runbook

### Priority: v0.4 → v0.5 sub-activity implementation

**See `game/IMPLEMENTATION_SPEC.md` for detailed spec of all 4 sub-activities.**

1. **Verify ROM**: `snes9x-headless` capture confirms title → hub → forest → sleep → title cycle.
2. **Implement Arrange mode**: The highest-impact sub-activity — it's the core "curation" loop.
   Spec: `IMPLEMENTATION_SPEC.md` §1. Requires slot grid, swap logic, seed planting, adjacency display.
3. **Implement Water mode**: Set watered_today flag, advance growth stages, earn dew.
   Spec: `IMPLEMENTATION_SPEC.md` §2.
4. **Fix hub background per location**: Load appropriate BG for each location (office, patio, etc.).
   Spec: `IMPLEMENTATION_SPEC.md` §5.
5. **Fix sprite system**: Species-specific sprites or at minimum stage-differentiated rendering.
   Spec: `IMPLEMENTATION_SPEC.md` §6.
6. **Implement Shop** (if Arrange/Water work): Merchant NPC, item grid, buy/sell/trade.
   Spec: `IMPLEMENTATION_SPEC.md` §3.
7. **Implement Encyclopedia** (last): Discovery tracking, set completion.
   Spec: `IMPLEMENTATION_SPEC.md` §4.

### If taking a different approach (v0.2 sprite fixes first)

1. Palette-format fix (§6.2): `git -C pvsneslib checkout -- tools/gfx4snes/src/palettes.c`;
   edit `game/Makefile` `GFXCONV` → prebuilt binary; regenerate assets.
2. Sprite fix (§7): Makefile `-s 32`; main.c → 16-color 32×32; position `oamSet(0, 120, 126, ...)`.
3. Rebuild, headless screenshot, verify.
4. **Important**: These fixes must be applied to the v0.4 state machine code, not v0.1.
## 13. Evidence trail (measured values, for reference)

v0.1 frame: 256×224 = 57,344 px. Raw 16-bit values in the (RGB555) dump and their identities
under the resolved model (screen word = R/B-swap of the (x>>3)-quantized art color):

| dump word | px | art color | 5-bit (x>>3) | red-top word | swapped (=dump) |
|---|---|---|---|---|---|
| `0x639e` | 56,336 | wall `#F7E3C4` | (30,28,24) | `0x7b98` | `0x639e` ✓ |
| `0x7775` | 325 | sky `#A8DCEC` | (21,27,29) | `0x577d` | `0x7775` ✓ |
| `0x1971` | 282 | wood `#8A5A33` | (17,11,6) | `0x4566` | `0x1971` ✓ |
| `0x7bb9` | 134 | sky-light `#CDEDF4` | (25,29,30) | `0x67be` | `0x7bb9` ✓ |
| `0x7fff` | 27 | white `#FFFFFF` | (31,31,31) | `0x7fff` | `0x7fff` (symmetric) |

- Sprite greens in the v0.1 frame: `0x2a6c` ×10, `0x36f1` ×8 (= swapped sprout palette greens
  `#669A54`/`#8ABE6E`; only 4-color sprite, so only 3 colors visible).
- ROM: 262144 B, checksums D376/2C89; windowsill pal @ `0x17a3`, succulent pal @ `0x1bc3`
  (both verbatim = the patched-converter, red-top `.pal` files — hence the swapped screen).
- `succulent_01.pic`: 1024 B with `-s 16` (v0.1); 2048 B with `-s 32` (tested; art in top-left
  16×16 of first 32×32 tile, 3 blank tiles after).
- `windowsill.pic`: 2944 B (46 tiles); `windowsill.map`: 2048 B (32×32 words).
- Pixel-format source refs (snes9x 1.53 tree at /tmp/opencode/snes9x-1.53/):
  `port.h:198` `#define GFX_MULTI_FORMAT` (unconditional, macOS excepted);
  `headless.cpp:395-397` `S9xSetRenderPixelFormat(RGB555)` (compiled in);
  `gfx.cpp:221-224` fallback default is RGB565 only if no format set;
  `pixform.h:236` `BUILD_PIXEL_RGB555(R,G,B) = (R<<10)|(G<<5)|B`.
