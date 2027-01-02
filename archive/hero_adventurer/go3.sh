S=/private/tmp/claude-501/s/033122054864/scratchpad; B=/Applications/Blender.app/Contents/MacOS/Blender; G=/Applications/Godot.app/Contents/MacOS/Godot; cd $S/work
[ "$1" = bake ] && $B -b --factory-startup --disable-autoexec /Users/tomashynek/Downloads/Meshy_AI_Fantasy_Adventurer_Character_20270101_image-to-3d-texture.blend --python step1.py -- $S/work 2>&1 | grep -E '##|Error|Traceback|line'
$B -b --factory-startup --python step3.py -- $S/work 2>&1 | grep -E '##|Error|Traceback|line [0-9]|fist|floor' || exit
$B -b --factory-startup --python tile.py -- $S/work/sheet.jpg 3 $S/work/p_{front,side,back,rest,close,face}.png | grep -i error
P=$(ls /Applications/Blender.app/Contents/Resources/*/python/bin/python3* | head -1); W=$S/shotwt
mkdir -p $W/hold; H=$W/assets/source_models/hero; rm -rf $H/wanderer.bin $H/wanderer_moves.bin $H/wanderer_textures/cr_adventurer*.jpg
cp out/wanderer.gltf out/wanderer.bin $H/; cp out/wanderer_textures/* $H/wanderer_textures/
cd $W && $P tools/blender/hero_moves.py && $G --headless --path $W --import </dev/null 2>&1 | grep -E 'SCRIPT ERROR|ERROR' | grep -v terrain | head
