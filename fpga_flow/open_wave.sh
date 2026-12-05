#!/usr/bin/env bash
# Launch the extracted user-space GTKWave on a waveform file.
# Usage: bash open_wave.sh "<windows or wsl path to .fst/.vcd>"
set -e
ROOT="$HOME/gtkwave_pkg"
export LD_LIBRARY_PATH="$ROOT/root/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export GSETTINGS_SCHEMA_DIR="$ROOT/root/usr/share/glib-2.0/schemas"
P="$(wslpath -u "$1" 2>/dev/null || printf '%s' "$1")"
exec "$ROOT/root/usr/bin/gtkwave" "$P"
