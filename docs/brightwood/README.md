# Brightwood kit

Sunny, painterly, saturated look for the 3D forest (style inspired by modern fantasy
survival games; all assets procedural and original). Same families and names as the
Wildwood 3D kit plus built things.

- Play: `Godot --path . res://scenes/main3d/main_3d_bright.tscn`
- Viewer: `Godot --path . --always-on-top res://scenes/world3d/forest_viewer.tscn -- --kit=brightwood`
- Kit: `Blender -b --factory-startup --python tools/blender/brightwood.py -- textures models`
- Sheets: `Godot --path . --always-on-top --script res://tools/render/kit_sheet_3d.gd -- --kit=brightwood`

| File | What |
|---|---|
| `brightwood_trees.png` | puffy broadleaf (oak, beech, autumn), birch, spruce, fir, pine, snag, twisted |
| `brightwood_undergrowth.png` | bushes, ferns, grass, flowers, plants, reeds, saplings |
| `brightwood_rocks.png` | boulders, clusters, slabs, stones, paving, standing stones |
| `brightwood_wood.png` | logs, stumps, roots, mushrooms, hut, well, fence, ruins, log pile, crates, hay, signpost, lily pads |
| `world_*.jpg` / `compare_wildwood_*.jpg` | the same viewpoints in both kits |
| `game_spawn.jpg` | in game with the hero |
