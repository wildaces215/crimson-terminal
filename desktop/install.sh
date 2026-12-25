#!/bin/sh
# Installs the crimson logo shortcut: a menu entry, a desktop icon, and the icon file.
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
data="${XDG_DATA_HOME:-$HOME/.local/share}"
app_dir="$data/applications"
icon_dir="$data/icons/hicolor/512x512/apps"
desktop_dir="$HOME/Desktop"
name=crimson-logo.desktop

[ -f "$root/png/crimson-poster-1440x900.png" ] || {
    printf 'crimson-logo: poster missing under %s\n' "$root" >&2
    exit 1
}

mkdir -p "$app_dir" "$icon_dir" "$desktop_dir"
cp "$root/png/crimson-mark-512.png" "$icon_dir/crimson.png"

sed "s|__ROOT__|$root|g" "$root/desktop/$name" > "$app_dir/$name"
chmod +x "$app_dir/$name"

cp "$app_dir/$name" "$desktop_dir/$name"
chmod +x "$desktop_dir/$name"

# GNOME only launches desktop files it considers trusted.
if command -v gio >/dev/null 2>&1; then
    gio set "$desktop_dir/$name" metadata::trusted true 2>/dev/null || true
fi

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$app_dir" >/dev/null 2>&1 || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -q "$data/icons/hicolor" 2>/dev/null || true
fi

printf 'installed %s\n  menu     %s\n  desktop  %s\n  icon     %s\n' \
    "$name" "$app_dir/$name" "$desktop_dir/$name" "$icon_dir/crimson.png"
