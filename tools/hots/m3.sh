#!/usr/bin/env bash
# Headless Blender + m3studio. Uses tools/blender as the Blender user-scripts dir and --factory-startup,
# so the user's Blender preferences and add-ons are neither read nor changed.
# Override the Blender binary with BLENDER=... if needed.
HERE="$(cd "$(dirname "$0")" && pwd)"
TOOLS="$(cd "$HERE/.." && pwd)"
BLENDER="${BLENDER:-$TOOLS/blender45/blender-4.5.18-windows-x64/blender.exe}"   # 4.x required: m3studio uses Action.fcurves, removed in Blender 5.0
export BLENDER_USER_SCRIPTS="$(cygpath -w "$TOOLS/blender/scripts" 2>/dev/null || echo "$TOOLS/blender/scripts")"
export PYTHONPATH="$(cygpath -w "$HERE" 2>/dev/null || echo "$HERE")"
exec "$BLENDER" -b --factory-startup --python-exit-code 1 --python "$HERE/m3blender.py" -- "$@" 2>&1 \
  | grep -vE '^(Blender [0-9]|Read prefs|Read blend|Warning: Unable to find Blender|$)'
