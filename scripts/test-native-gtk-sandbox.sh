#!/usr/bin/env bash
# Independently verify the real GTK image loader and chooser on a private display.
set -euo pipefail
script_dir=$(cd -- "$(dirname -- "$(readlink -f "$0")")" && pwd)
if [[ $# -ne 1 ]]; then
    echo "Usage: $0 fresh-output-directory" >&2
    exit 2
fi
output=$1
[[ ! -e $output ]] || { echo "Use a fresh GTK fixture output directory." >&2; exit 2; }
mkdir -p -- "$output"
output=$(cd -- "$output" && pwd)
profile=$(mktemp -d -t roamsend-gtk-test.XXXXXXXX)
trap 'rm -rf -- "$profile"' EXIT
export XDG_CONFIG_HOME="$profile/config" XDG_DATA_HOME="$profile/data"
export XDG_CACHE_HOME="$profile/cache" XDG_STATE_HOME="$profile/state"
export XDG_RUNTIME_DIR="$profile/runtime"
mkdir -p "$XDG_CONFIG_HOME" "$XDG_DATA_HOME" "$XDG_CACHE_HOME" "$XDG_STATE_HOME" "$XDG_RUNTIME_DIR"
chmod 700 "$XDG_RUNTIME_DIR"
# Configure only this disposable session's real GTK portal backend.
mkdir -p "$XDG_CONFIG_HOME/xdg-desktop-portal"
printf '[preferred]\ndefault=gtk\norg.freedesktop.impl.portal.FileChooser=gtk\n' > "$XDG_CONFIG_HOME/xdg-desktop-portal/portals.conf"
export XDG_SESSION_TYPE=x11 XDG_CURRENT_DESKTOP=GNOME GDK_BACKEND=x11 GTK_A11Y=always NO_AT_BRIDGE=0
unset WAYLAND_DISPLAY
timeout --signal=TERM --kill-after=5s 60s \
    bash "$script_dir/run-native-linux-unprivileged.sh" \
    xvfb-run --auto-servernum --error-file="$output/xvfb.log" \
    --server-args='-screen 0 1280x960x24 -nolisten tcp -dpi 96' \
    dbus-run-session -- /usr/bin/python3 "$script_dir/test-native-gtk-sandbox.py" \
    "$output/report.json" 2>&1 | tee "$output/fixture.log"
