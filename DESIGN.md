# Pocket Botanica — Project Notes

A relaxing, cozy SNES homebrew about collecting, curating and growing succulents.
Built in C with the PVSnesLib toolchain (no raw 65816 asm).

## Decisions

### Name
**Pocket Botanica** — final name (decided 2026-12-01).
- Early candidates were "Pocket Grow" and "Pocket Leaf"; "Pocket Botanica" was chosen instead.
- The project folder, ROM target (`ROMNAME` in `game/Makefile`, output `game/pocketbotanica.sfc`) and SNES header title (`ROMTITLE := POCKET BOTANICA`, 15 chars — the 16-char field limit) all use the final name.

## References
- `start.md` — original plan and PVSnesLib development workflow.
- `inspiration.md` — mechanics notes from the three reference games (Pocket Frogs, Merchant RPG, Stardew Valley).
