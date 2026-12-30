#!/bin/sh
# Builds a .deb from a compiled crimson ELF.
#
#   packaging/build-deb.sh VERSION PATH/TO/crimson [OUTDIR]
#
# The binary is expected to come from a container of the oldest Ubuntu you
# support — glibc only moves forward, so building on a newer one raises the
# floor for everyone. Nothing here needs a source tree: dpkg-deb packs a staged
# root, which is why there is no debian/rules to maintain.
set -eu

version=${1:?usage: build-deb.sh VERSION BINARY [OUTDIR]}
binary=${2:?usage: build-deb.sh VERSION BINARY [OUTDIR]}
out=${3:-.}
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
arch=$(dpkg --print-architecture)

[ -x "$binary" ] || { printf 'not an executable: %s\n' "$binary" >&2; exit 1; }

stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT INT TERM

install -Dm 0755 "$binary"                        "$stage/usr/bin/crimson"
install -Dm 0644 "$root/packaging/crimson.desktop" "$stage/usr/share/applications/crimson.desktop"
install -Dm 0644 "$root/png/crimson-mark-512.png"  "$stage/usr/share/icons/hicolor/512x512/apps/crimson.png"
install -Dm 0644 "$root/LICENSE"                   "$stage/usr/share/doc/crimson/copyright"
install -Dm 0644 "$root/README.md"                 "$stage/usr/share/doc/crimson/README.md"

size=$(du -sk "$stage/usr" | cut -f1)
install -d "$stage/DEBIAN"
cat > "$stage/DEBIAN/control" <<EOF
Package: crimson
Version: $version
Section: shells
Priority: optional
Architecture: $arch
Depends: libc6 (>= 2.34)
Installed-Size: $size
Maintainer: wildaces215 <wildaces215@users.noreply.github.com>
Homepage: https://github.com/wildaces215/crimson-terminal
Description: a small interactive shell written in Blood
 crimson is a truecolor shell drawn with block glyphs: a wordmark on every
 paint, a prompt that knows its directory and git branch, and a status badge
 under every command. Everything that is not a builtin runs through sh -c,
 with both streams captured, so stderr gets its own gutter and the exit
 status is printed underneath.
EOF
chmod 0644 "$stage/DEBIAN/control"

mkdir -p "$out"
dpkg-deb --root-owner-group --build "$stage" "$out/crimson_${version}_${arch}.deb"
