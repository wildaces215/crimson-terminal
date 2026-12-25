#!/bin/sh
# Installs the crimson shortcut and its icon.
#
#   Desktop   crimson            -> launches the shell in a terminal window
#   Menu      crimson            -> same
#   Menu      crimson logo       -> opens the wordmark poster
#
# The shell binary is installed to ~/.local/bin/crimson so the shortcut keeps working
# when the build tree moves. Set CRIMSON_APP to build from a different checkout.
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
data="${XDG_DATA_HOME:-$HOME/.local/share}"
app_dir="$data/applications"
icon_dir="$data/icons/hicolor/512x512/apps"
bin_dir="$HOME/.local/bin"
desktop_dir="$HOME/Desktop"
app_src="${CRIMSON_APP:-}"
if [ -z "$app_src" ]; then
    for candidate in "$root/app" "$HOME/Documents/Hermes/crimson"; do
        if [ -x "$candidate/crimson" ]; then
            app_src="$candidate"
            break
        fi
    done
fi

[ -f "$root/png/crimson-poster-1440x900.png" ] || {
    printf 'crimson-logo: poster missing under %s\n' "$root" >&2
    exit 1
}

# --- the shell itself -------------------------------------------------------
mkdir -p "$bin_dir"
if [ -n "$app_src" ] && [ -x "$app_src/crimson" ]; then
    install -m 0755 "$app_src/crimson" "$bin_dir/crimson"
    printf 'binary   %s (from %s)\n' "$bin_dir/crimson" "$app_src/crimson"
elif [ -x "$bin_dir/crimson" ]; then
    printf 'binary   %s (existing; no fresh build found)\n' "$bin_dir/crimson"
else
    printf 'crimson-logo: no crimson binary; build it with "blood build -o crimson" in %s\n' "$root/app" >&2
    exit 1
fi

# --- the terminal wrapper ---------------------------------------------------
install -m 0755 "$root/desktop/crimson-launch" "$bin_dir/crimson-launch"

# --- icons and entries ------------------------------------------------------
mkdir -p "$app_dir" "$icon_dir" "$desktop_dir"
cp "$root/png/crimson-mark-512.png" "$icon_dir/crimson.png"

render() {
    sed -e "s|__ROOT__|$root|g" -e "s|__HOME__|$HOME|g" "$1"
}

render "$root/desktop/crimson.desktop" > "$app_dir/crimson.desktop"
render "$root/desktop/crimson-logo.desktop" > "$app_dir/crimson-logo.desktop"
chmod +x "$app_dir/crimson.desktop" "$app_dir/crimson-logo.desktop"

# The desktop gets the app; the poster stays one click away in the menu.
render "$root/desktop/crimson.desktop" > "$desktop_dir/crimson.desktop"
chmod +x "$desktop_dir/crimson.desktop"

# Earlier installs put the poster shortcut on the desktop; retire ours, leave anything else.
old="$desktop_dir/crimson-logo.desktop"
if [ -f "$old" ] && grep -q 'The crimson wordmark poster' "$old" 2>/dev/null; then
    rm -f "$old"
    printf 'removed  %s (poster shortcut; still in the application menu)\n' "$old"
fi

# GNOME only launches desktop files it considers trusted.
if command -v gio >/dev/null 2>&1; then
    gio set "$desktop_dir/crimson.desktop" metadata::trusted true 2>/dev/null || true
fi

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$app_dir" >/dev/null 2>&1 || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -q "$data/icons/hicolor" 2>/dev/null || true
fi

printf 'installed\n  desktop  %s\n  menu     %s\n           %s\n  icon     %s\n' \
    "$desktop_dir/crimson.desktop" "$app_dir/crimson.desktop" "$app_dir/crimson-logo.desktop" "$icon_dir/crimson.png"
