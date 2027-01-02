S=/private/tmp/claude-501/s/033122054864/scratchpad; cd $S/work
for n in "$@"; do /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python npcs2.py -- only=$n to=$S/shotwt/assets/source_models/npcs root=$S/shotwt 2>&1 | grep -E 'Error|line [0-9]|MADE|^NPC'; done
