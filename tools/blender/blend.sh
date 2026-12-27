#!/bin/bash
# Blender in the background, at most three at a time on this 8 GB machine (waits for a free place):
#   tools/blender/blend.sh tools/blender/plains_nature.py [only=...]
# A .gd script goes to Godot instead, one at a time: tools/blender/blend.sh tools/render/plains_sheet.gd --only=mill_ --out=/dir
script="$1"; shift
root="$(cd "$(dirname "$0")/../.." && pwd)"
case "$script" in *.gd) kind=godot; max=1;; *) kind=blender; max=3;; esac
while :; do
  for i in $(seq 1 $max); do
    slot="/tmp/oathless_${kind}_$i"
    if mkdir "$slot" 2>/dev/null; then
      echo $$ > "$slot/pid"; trap 'rm -rf "$slot"' EXIT
      if [ $kind = godot ]; then
        /Applications/Godot.app/Contents/MacOS/Godot --path "$root" --always-on-top --script "res://$script" -- "$@"
      else
        /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python "$root/$script" -- "$@" 2>&1 | grep -vE "^(Blender 5|INFO|[0-9:]+ \| INFO|Blender quit|$)"
      fi
      exit
    fi
    [ -f "$slot/pid" ] && ! kill -0 "$(cat "$slot/pid")" 2>/dev/null && rm -rf "$slot"
  done
  sleep 2
done
