ifneq ($(strip $(PVSNESLIB_HOME)),)
$(error "Please create an environment variable PVSNESLIB_HOME by following this guide: https://github.com/alekmaul/pvsneslib/wiki/Installation")
endif

export PVSNESLIB_HOME := /home/devon/Documents/pocket-botanica/pvsneslib-home/pvsneslib

# ROMNAME is used in snes_rules file (game name: Pocket Botanica, see ../DESIGN.md)
export ROMNAME := pocketbotanica
export ROMTITLE := POCKET BOTANICA

# Music: convert .it files to soundbank (MUST be before snes_rules include)
# v0.6+: ships the relaxed alternate arrangement. The original energetic
# theme is preserved at res/pocket_botanica.it and archived under
# res/music_archive/ (see res/music_archive/MUSIC_ARCHIVE.md to switch back).
AUDIOFILES := res/pocket_botanica_relaxed.it
export SOUNDBANK := soundbank
SMCONVFLAGS := -s -o $(SOUNDBANK) -V -b 5

include $(PVSNESLIB_HOME)/devkitsnes/snes_rules

# The prebuilt devkitsnes copy of gfx4snes (as shipped in every upstream release)
# swaps the red and blue channels of SNES palette output. Use the patched
# build vendored at ../tools/gfx4snes instead.
GFXCONV := ../tools/gfx4snes/gfx4snes

.PHONY: all gfx musics cleanGfxRes

all: musics gfx $(ROMNAME).sfc

gfx: res/windowsill.pic res/title_bg.pic res/succulent_01.pic

res/windowsill.pic: res/windowsill.png
	@echo convert background ... $(notdir $@)
	$(GFXCONV) -s 8 -o 16 -u 16 -e 0 -p -m -i $<

res/intro_bg.pic: res/intro_bg.png
	@echo convert intro background ... $(notdir $@)
	$(GFXCONV) -s 8 -o 16 -u 16 -e 0 -p -m -i $<

res/title_bg.pic: res/title_bg.png
	@echo convert title screen ... $(notdir $@)
	$(GFXCONV) -s 8 -o 16 -u 16 -e 0 -p -m -i $<

res/succulent_01.pic: res/succulent_01.png
	@echo convert sprite ... $(notdir $@)
	$(GFXCONV) -s 16 -o 16 -u 16 -p -i $<

clean: cleanBuildRes cleanRom cleanGfx cleanGfxRes

cleanGfxRes:
	@echo clean graphics data
	@rm -f res/*.pic res/*.map res/*.pal res/*.as res/*.inc
