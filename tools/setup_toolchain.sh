#!/bin/sh
# Install the pinned PVSnesLib toolchain (v4.8.0) into pvsneslib-home/.
# The toolchain is third-party and intentionally NOT tracked in git; the
# game/musiclab Makefiles resolve it repo-relative at ../pvsneslib-home/pvsneslib.
#
# Usage: tools/setup_toolchain.sh   (re-run with the dir absent, or after
# removing pvsneslib-home/ to change versions)
set -e

VER=4.8.0
ROOT=$(cd "$(dirname "$0")/.." && pwd)
DEST="$ROOT/pvsneslib-home"

if [ -d "$DEST/pvsneslib" ] && [ -z "$1" ]; then
	echo "pvsneslib-home/pvsneslib already present; nothing to do."
	echo "(remove it or pass --force to reinstall)"
	exit 0
fi

case $(uname -s) in
Linux)
	ZIP=pvsneslib_480_64b_linux_release.zip
	SHA=2ff760177c05fb1cf9f7eb33f5d430ffbac5bccaa90996d70f322f08405cee49
	;;
Darwin)
	ZIP=pvsneslib_480_64b_darwin_release.zip
	SHA=9677aa5b31a9ac5c166ca91faab1acad553bca0f4a779b322082f8eb7564b87c
	;;
*)
	echo "unsupported OS: $(uname -s) (install PVSnesLib manually for now)" >&2
	exit 1
	;;
esac

URL="https://github.com/alekmaul/pvsneslib/releases/download/$VER/$ZIP"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

echo "downloading $URL"
curl -fsSL -o "$TMP/$ZIP" "$URL"

if command -v sha256sum >/dev/null 2>&1; then
	echo "$SHA  $TMP/$ZIP" | sha256sum -c -
elif command -v shasum >/dev/null 2>&1; then
	echo "$SHA  $TMP/$ZIP" | shasum -a 256 -c -
else
	echo "warning: no sha256 tool found; skipping checksum" >&2
fi

unzip -q "$TMP/$ZIP" -d "$TMP/x"

# The zip root may nest the two dirs one level deep; locate devkitsnes by its
# snes_rules instead of assuming a fixed layout.
RULES=$(find "$TMP/x" -type f -name snes_rules -path "*devkitsnes*" | head -1)
[ -n "$RULES" ] || { echo "zip did not contain devkitsnes/snes_rules" >&2; exit 1; }
SRC=$(cd "$(dirname "$RULES")/.." && pwd)

[ "$1" = "--force" ] && rm -rf "$DEST/pvsneslib"
mkdir -p "$DEST"
cp -R "$SRC" "$DEST/pvsneslib"

echo "installed PVSnesLib $VER at $DEST/pvsneslib"
echo "verify: cd game && unset PVSNESLIB_HOME && make"
