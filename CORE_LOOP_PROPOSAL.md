# Pocket Botanica — Core Game Loop Proposal

> A relaxing, cozy, incremental collection-and-nurture game for the SNES.
> Inspired by: Pocket Frogs (collection + habitat curation), Merchant RPG
> (timer-based dispatch cycle), Stardew Valley (daily routine + progression).
> Built in C with PVSnesLib; no floats, no malloc, no standard C libs.

---

## 1. Vibe & Design Philosophy

**Pocket Botanica** is a quiet game about tending a small collection of succulents.
There is no failure state. Plants never die. You cannot "lose." The only goals
are self-directed: fill the collection book, grow rare specimens, arrange your
display beautifully, earn dew to buy more.

**Core principles:**
- **Cozy first** — every interaction is gentle. No timers with penalties,
  no urgency. Growth happens per day, not per second.
- **Incremental progress** — small, satisfying unlocks at every scale
  (new species, new location, new display bonus, new encyclopedia page).
- **Player expression** — arranging pots is a core activity. Adjacency
  bonuses reward thoughtful placement across all locations.
- **Collection-driven** — the "win condition" is the succulent encyclopedia,
  but you play for the journey, not the destination.
- **Play it your way** — the Forest Management minigame offers a break
  from plant care whenever you want it.

---

## 2. Growing Locations (5 Unlockable Areas)

The game is structured around **5 growing locations**, starting with one
and progressively unlocking more. Each location has its own background,
plant capacity, and visual identity.

### Location List

| # | Location | Unlocks | Plant Slots | Visual Theme |
|---|----------|---------|-------------|-------------|
| 1 | **Windowsill Hub** | Day 1 (starting area) | 8 (2×4) | Sunny window, terracotta pots, wood counter |
| 2 | **Office Grow Station** | Day 10 | 8 (2×4) | Desk with monitor, desk lamp, office chair |
| 3 | **Patio Trolley** | Day 25 | 12 (3×4) | Outdoor cart with wheels, sky background |
| 4 | **Basement Grow Room** | Day 50 | 16 (4×4) | Dim room, grow lights, shelves |
| 5 | **The Greenhouse** | Day 100 | 20 (4×5) | Glass walls, lush greenery, mist effects |

### Location Mechanics

- **Unlock condition**: Based on **day count** (not sessions). Each day
  the player goes to sleep, the day counter increments.
- **Day thresholds**: 1 → 10 → 25 → 50 → 100 (soft curve, achievable
  in ~60–120 real play sessions at a leisurely pace).
- **Per-location capacity**: Each location has a fixed number of display
  slots. You must have a seed of a species unlocked for that location
  before you can plant it there.
- **Location switching**: From the hub menu, select a location to
  travel there. A short transition screen shows the name ("Office Grow Station")
  before arriving.
- **Cross-location adjacency**: Adjacency bonuses only apply within a
  single location (plants on the windowsill don't boost plants in the greenhouse).
- **Visual variety**: Each location has its own background image, color
  palette, ambient lighting, and background sprite details (office chair,
  desk lamp, patio plants, grow lights, greenhouse mist).

### Location Unlock Flow

```
Day 1: Windowsill Hub (8 slots) — your home base
  │
  │ Water daily, grow species, fill encyclopedia
  │
  ▼
Day 10: Office Grow Station (8 slots) — "You have a green thumb.
         Time to set up a workspace."
  │
  ▼
Day 25: Patio Trolley (12 slots) — "Fresh air. Time to expand."
  │
  ▼
Day 50: Basement Grow Room (16 slots) — "Your collection deserves
         a dedicated space."
  │
  ▼
Day 100: The Greenhouse (20 slots) — "You've become a real botanist."
```

Unlock notifications appear as text on the transition screen, with a
small fanfare sprite animation.

---

## 3. High-Level Game Loop

```
┌─────────────────────────────────────────────────────────┐
│                  TITLE SCREEN                           │
│          (succulents + "Press Any Button")               │
│          Day X · Dew: ####                              │
└────────────────────┬────────────────────────────────────┘
                     │ padsDown()
                     ▼
┌─────────────────────────────────────────────────────────┐
│              MAIN HUB: [Current Location]               │
│                                                         │
│  Visual: succulent sprites in pots at this location     │
│  Background: location-specific (window/desk/outdoor...) │
│                                                         │
│  ┌─────────────────────────────────────────────────┐    │
│  │  [Arrange]  [Water]  [Shop]  [Encyclopedia]     │    │
│  │  [Forest]   [Sleep]                               │    │
│  └─────────────────────────────────────────────────┘    │
└──────┬──────────┬──────────┬──────────┬─────────────────┘
       │          │          │          │
       ▼          ▼          ▼          ▼
    [Arrange] [Water]   [Shop]  [Encyclopedia]
    [Forest]  [Sleep]
```

### 3.1 Menu Activities (6 Buttons)

| Button | Activity | Description |
|--------|----------|-------------|
| **A** | **Arrange** | Move plants between slots in current location. Adjacency bonuses. |
| **B** | **Water** | Hydrate all plants at this location. Triggers growth tick. Earns dew. |
| **X** | **Shop** | Visit the merchant. Buy seeds, pots, soil, fertilizer, scenery. |
| **Y** | **Encyclopedia** | Browse the Succulentsdex. View discovered species and set bonuses. |
| **L** | **Forest** | Play the Forest Management minigame. (See §3.2) |
| **R** | **Go To Sleep** | End the day. Advances day counter. Saves game. Returns to title. |

**Note**: A/B are used for Arrange/Water (the core daily chores).
X/Y for Shop/Encyclopedia (information/exploration). L for Forest (the
break), R for Sleep (end session). This layout maps naturally to the
SNES controller.

### 3.2 Forest Management Minigame

**Purpose**: A non-sequitur break from plant care. Chaotic, satisfying,
brief. The antithesis of cozy — but short enough that it doesn't break
the game's vibe.

**What you see**: A forest background (green/brown gradient with sky).
4–8 tree sprites appear at random positions. Each tree has a health bar
(3 hits to fell).

**Mechanics:**
- **4–8 trees** spawn at random (x, y) positions on screen.
- **A button** = chop the closest tree (closest by screen distance).
  The selected tree flashes red and loses 1 health per hit.
- Trees fall with an animation: shake 3 frames, then tip over and
  disappear.
- When all trees are chopped: screen flashes, text reads **"Clear Cut!!"**
  in large letters.
- After "Clear Cut!!": 2-second pause, then return to the hub.
- **Reward**: Earn 1–5 dew based on number of trees felled (1 dew per tree).
  No penalty for failing — you always get back to your hub.

**Tree types** (visual variety, no gameplay difference):
1. Pine tree (tall, narrow)
2. Oak tree (short, wide canopy)
3. Birch tree (slender, white trunk)
4. Palm tree (tropical, fronds)

**SNES implementation**: 4–8 tree sprites (16×16 or 24×24). Each tree
has a health counter (uint8). Tree position = fixed grid (avoid overlap).
"Clear Cut!!" text = PVSnesLib console text render. Background =
pre-rendered .pic tileset.

---

## 4. Daily Cycle (Stardew-Style Day System)

Time flows in **days**, not real-time seconds. Each play session = one day.

### 4.1 Day Flow

```
Session start (load from title) → Do chores → Go To Sleep → Day advances
```

**During a session**, you can:
- Water plants (triggers growth tick)
- Arrange plants (set up adjacency bonuses)
- Visit the shop (buy/sell)
- Browse the encyclopedia
- Play Forest Management

**End of session**: Press R → "Go To Sleep" → day counter increments → game saves.

### 4.2 Growth Ticks

Each day, a plant grows when:
1. It has been **watered at least once that day**, AND
2. It is **not already at stage 3** (flowering), AND
3. It is **in a location you've visited today** (you must go to the
   location to water it — you can't water office plants from the windowsill)

Growth is **per-day**, not per-session-within-a-day. One watering per
day is enough, even if you water multiple times during a session.

### 4.3 Hydration Tracking

- Each plant has a `watered_today` flag (boolean).
- When you water in a location, all plants at that location get `watered_today = true`.
- When you "Go To Sleep", all `watered_today` flags are reset.
- Plants at locations you **haven't visited today** keep their previous
  `watered_today` state (they're effectively "forgotten" until you visit again).

### 4.4 Location Visitation

- Each location has a `visited_today` flag.
- Traveling to a location sets `visited_today = true`.
- At sleep time, all `visited_today` flags reset.

This means: if you have plants in the Office and only visit the Windowsill,
the Office plants don't get watered and don't grow that day. Encourages
visiting each location.

### 4.5 Seed Production

- Plants at stage 3 (flowering) have a chance to produce a seed each day
  they are watered.
- Base chance: 10% per plant per day.
- Modified by: adjacency bonuses (+5% per adjacent matching type),
  encyclopedia set bonuses (+2% per set completed).
- Seed goes into the `seed_stock` array for that species.

### 4.6 Dew Earning

Dew earned per day (sum of all sources):
1. **Base watering**: 1 dew per plant watered
2. **Adjacency bonuses**: +1 dew per active bonus pair
3. **Forest Management**: 1 dew per tree felled
4. **Seed selling**: player-chosen (in shop)
5. **Set completion**: 50–100 dew lump sum (one-time)

---

## 5. Shop (Consistent Stock)

The merchant's shop **does not change** based on progress. Every day, the
shop shows **5 random items** from the full catalog, each with a dew price.

### Shop Catalog (~30 items)

| Category | Items | Price Range |
|----------|-------|-------------|
| Seeds | 20+ succulent species | 10–80 dew |
| Pots | 8 cosmetic pot types | 15–50 dew |
| Soil | 5 soil types | 10–30 dew |
| Fertilizer | Advances plant 1 stage | 20–40 dew |
| Scenery | Background decorations | 25–100 dew |

### Shop Mechanics

- **5 items per day**, randomly selected from the full catalog.
- Prices are fixed per item (a Cactus seed always costs 25 dew).
- You can buy multiple copies of the same item.
- **Trade-in**: Sell 3 identical seeds for 1 random seed of a type you
  don't own yet (great for completing sets). Trade-in available every day.
- **No progression scaling**: Rare seeds appear in the shop from Day 1,
  but they're expensive (50–80 dew). Common seeds are cheap (10–25 dew).
  Progression is about earning enough dew, not unlocking better shop tiers.

---

## 6. Encyclopedia (Succulentsdex)

- **~40 species** total across all 5 locations.
- Each species discovered at stage 2 (established) shows a full-color
  illustration and description.
- Species grouped into **8 sets of 5** (Desert, Trailing, Rosette,
  Spine, Aquatic, Color, Mini, Giant).
- Completing a set grants: 50–100 dew + passive bonus (e.g., +2%
  seed production, +1 base dew).
- Undiscovered species show as a silhouette with "???" name.

---

## 7. Save System (2 Slots)

**Save data structure** (estimated ~150 bytes per slot):

```c
typedef struct {
    // --- Player state ---
    uint16   dew;                    // current dew (2)
    uint16   day;                    // current day number (2)
    uint16   total_dew_earned;       // lifetime dew (2)
    uint8    current_location;       // active location 0-4 (1)
    
    // --- Plants (per slot, 5 locations × max slots) ---
    // Location 0: Windowsill (8 slots)
    // Location 1: Office (8 slots)
    // Location 2: Patio (12 slots)
    // Location 3: Basement (16 slots)
    // Location 4: Greenhouse (20 slots)
    // Total: 64 slots
    uint8    plants[64];             // 0=empty, 1+=species ID (64)
    uint8    stages[64];             // growth stage 0-3 (64)
    
    // --- Unlock tracking ---
    uint8    discovered[5];          // 40 species bitmask (5)
    uint8    location_unlocked[5];   // bit 0=unlocked (5)
    uint8    set_bonuses[8];         // completed sets (8)
    uint8    fertilizer_count;       // in inventory (1)
    
    // --- Inventory ---
    uint8    pots_owned[16];         // cosmetic pots (16 bits packed)
    uint8    soils_owned[8];         // soil types (8 bits packed)
    uint8    scenery_owned[8];       // scenery items (8 bits packed)
    
    // --- Seed stock ---
    uint8    seed_stock[40];         // seeds per species (40)
    
    // --- Metadata ---
    uint8    slot_name[16];          // save slot name (16)
} savegame_t;
```

Total: ~148 bytes per slot. 2 slots = ~296 bytes. Within SNES SRAM.

PVSnesLib provides `SramRead`/`SramWrite` for save data. Slot select
screen shown at title: "Slot 1" / "Slot 2".

---

## 8. Screens & States

| Screen | Background | Key Sprites | Notes |
|--------|-----------|-------------|-------|
| Title | Succulent art | None | Day counter, dew total shown |
| Hub | Location bg | Plants in slots | 6 menu buttons |
| Arrange | Location bg (zoomed) | Selected plant | Arrow to move, A to confirm |
| Water | Location bg (close-up) | Plants + water drops | All plants at location |
| Shop | Shop interior | Merchant NPC | Item list + prices |
| Encyclopedia | Encyclo bg | Species illustration | Page flip navigation |
| Forest | Forest bg | 4–8 trees | A to chop, "Clear Cut!!" |
| Sleep | Black screen | None | "Goodnight..." text, then title |
| Location travel | Black → fade in | Location name text | Transition effect |

---

## 9. Technical Constraints & Approaches

### 9.1 Memory Budget

| Resource | Budget | Usage |
|----------|--------|-------|
| ROM | 256 KiB (8 banks) | ~180 KiB used, ~76 KiB free |
| SRAM | 32 KiB | ~300 bytes (2 slots) |
| WRAM | 64 KiB | ~12 KiB for game state, ~52 KiB free |
| VRAM | 128 KiB | ~100 KiB for tiles, ~28 KiB free |
| CGRAM | 1 KiB | ~640 bytes for palettes |

### 9.2 Key Technical Decisions

1. **No floating point**: All integer math. Growth = ×110/100 for bonuses.
2. **No malloc**: Everything statically allocated. 64 plant slots fixed.
3. **Sprite management**: Max 8 active sprites per screen. Reuse sprite
   objects when switching locations.
4. **VBlank rendering**: All VRAM/palette changes in VBlank-safe routines.
5. **Random numbers**: LCG seeded from day number for shop, from session
   start for Forest minigame.
6. **Text rendering**: PVSnesLib console for menus, custom bitmap font
   for species names.
7. **Music**: `spcProcess()` every frame. "pollen resurrection" track.
   Forest minigame: stop music, play SFX only (simple tones).

---

## 10. UI/UX Flow

```
                    ┌─────────────┐
                    │   Title     │  Day 1 · Dew: 0
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │   Hub       │  ← Windowsill (Location 0)
                    └──┬──┬──┬──┬──┘
                       │  │  │  │
                    ┌──▼┐│  │  │
                    │Ar││  │  │    Arrange: move plants, set bonuses
                    │r──│  │  │    (A confirm, B cancel)
                    │r ││  │  │
                    └──┬┘│  │  │
                       │  │  │  │
                    ┌──▼┐│  │  │    Water: hydrate, grow, earn dew
                    │Wa││  │  │    (A water all, B cancel)
                    │t ││  │  │
                    └──┬┘│  │  │
                       │  │  │  │
                    ┌──▼┐│  │  │    Shop: browse, buy, trade
                    │Sh││  │  │    (A buy, B back, X trade)
                    │p ││  │  │
                    └──┬┘│  │  │
                       │  │  │  │
                    ┌──▼┐│  │  │    Encyclopedia: flip pages,
                    │En││  │  │    discover species (Y prev, A next)
                    │c ││  │  │
                    └──┬┘│  │  │
                       │  │  │  │
                    ┌──▼┐│  │  │    Forest: chop trees, earn dew
                    │Fo││  │  │    (A chop closest, B flee)
                    │re││  │  │
                    └──┬┘│  │  │
                       │  │  │  │
                    ┌──▼┐│  │  │    Sleep: end day, advance counter
                    │Sl││  │  │    (R confirm sleep, B cancel)
                    │e ││  │  │
                    └──┘  └──┘
```

### 10.1 Input Layout

| Button | Action |
|--------|--------|
| D-pad Up | Move selection up / previous page |
| D-pad Down | Move selection down / next page |
| D-pad Left | Move selection left |
| D-pad Right | Move selection right |
| A | Confirm / Select / Water / Chop tree |
| B | Back / Cancel / Flee Forest |
| X | Shop (on hub) |
| Y | Encyclopedia (on hub) |
| L | Forest (on hub) |
| R | Go To Sleep (on hub) |

### 10.2 Visual Feedback

- **New location unlock**: Flash "NEW LOCATION UNLOCKED!" text with
  a small sparkle animation, then fade to new background.
- **Plant grows**: Sprite swap with gentle scale-up effect.
- **Dew earned**: Small floating "+N dew" text above watered plants.
- **Tree felled**: Shake → tip → disappear animation.
- **Clear Cut!!**: Full-screen flash, large text, 2-second hold.
- **Go To Sleep**: Screen fades to black, "Goodnight..." text,
  brief pause, return to title with day counter incremented.

---

## 11. Art Pipeline Requirements

### 11.1 New Background Assets

| Asset | Size | Palette | Notes |
|-------|------|---------|-------|
| Office Grow Station bg | 256×224 | office.gpl | Desk, monitor, lamp, shelves |
| Patio Trolley bg | 256×224 | patio.gpl | Outdoor cart, sky, potted plants |
| Basement Grow Room bg | 256×224 | basement.gpl | Shelves, grow lights, dim |
| Greenhouse bg | 256×224 | greenhouse.gpl | Glass, lush greenery, mist |
| Shop interior bg | 256×224 | shop.gpl | Counter, merchant, shelves |
| Encyclopedia bg | 256×224 | encyclo.gpl | Book page, border, title |
| Forest bg | 256×224 | forest.gpl | Trees, sky, ground |
| Sleep transition | N/A | N/A | Black fade |
| Location travel | N/A | N/A | Name text on black |

### 11.2 Sprite Assets

| Asset | Size | Palette | Notes |
|-------|------|---------|-------|
| 4 tree types × 3 states | 24×24 each | tree.gpl | Standing, shaking, fallen |
| Merchant NPC | 32×32 | merch.gpl | Idle animation, dialog |
| Water drop particle | 8×8 | water.gpl | Falling animation |
| 40 species × 4 stages | 16×16 each | sprout.gpl | Procedurally generated |
| Flower sprites (stage 3) | 16×16 each | flower.gpl | On top of mature plants |
| 8 pot variations | 16×16 each | pot.gpl | Cosmetic overlay |
| 5 soil variations | 8×8 each | soil.gpl | Pot base overlay |
| 10 scenery items | 16×16 each | misc.gpl | Background decorations |
| Encyclopedia illustrations | 24×24 each | encyclo.gpl | Discovery art |
| Silhouette sprite | 16×16 | black.gpl | Undiscovered species |
| Menu cursor | 8×8 | cursor.gpl | Selection indicator |
| Sparkle particle | 8×8 | sparkle.gpl | Unlock effects |

---

## 12. Phased Implementation Plan

### Phase 1: Location System + Hub
- Location data structure (5 locations, 64 total slots)
- Hub screen shows current location name and plants
- Location switching with transition screen
- Pre-placed plants at Windowsill only (Day 1)
- **Deliverable**: You can switch between locations (even locked ones
  for testing), see plants at each location.

### Phase 2: Sleep + Daily Cycle
- "Go To Sleep" button (R on hub)
- Day counter increment
- Save/load with 2 slots
- Watering mechanic with `watered_today` flags
- Basic growth tick (water → advance stage)
- **Deliverable**: You can water plants, advance days, save/load.

### Phase 3: Forest Management Minigame
- Forest background
- 4–8 tree sprites with health
- A to chop, shake + tip animation
- "Clear Cut!!" screen
- Dew reward
- **Deliverable**: Playable minigame that returns you to hub.

### Phase 4: Shop + Seeds + Growth
- Shop screen with merchant
- Random item generation (consistent catalog)
- Buy/sell/trade mechanics
- Seed stock management
- Plant placement from seed
- **Deliverable**: You can buy seeds, plant them, grow plants.

### Phase 5: Encyclopedia + Location Unlocks
- Encyclopedia screen with species data
- Discovery tracking (bitmask)
- Set bonuses
- Location unlock on day thresholds
- Unlock notification screens
- **Deliverable**: Full collection tracking and progression.

### Phase 6: Polish
- Adjacency bonuses
- Particle effects (water, sparkles, dew floating)
- Music integration (Forest = SFX only)
- Location background sprites (office chair, patio plants, etc.)
- Save slot select at title
- **Deliverable**: Complete, polished v1.0.

---

## 13. Design Decisions Summary

| Decision | Answer | Rationale |
|----------|--------|-----------|
| Growing locations | 5, progressive unlocks | Expands gameplay scope, gives goals |
| Session model | Manual "Go To Sleep" (R) | Player controls pacing, no auto-save pressure |
| Growth timing | Per-day, not real-time | Stardew-style, cozy pacing |
| Shop behavior | Consistent, all items always available | No frustration from missing items, progression via dew |
| Save slots | 2 | Light experimentation, no penalty |
| Cheat codes | None | Clean design, no hidden complexity |
| Forest minigame | Chaotic break from plants | Non-sequitur fun, earns small dew reward |
| Location capacity | 8 → 8 → 12 → 16 → 20 | Exponential growth, feels rewarding |
| Unlock threshold | Day 10/25/50/100 | Soft curve, achievable in ~60–120 sessions |
