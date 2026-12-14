# 3D forest world – viewer

The 160 × 160 m forest is now the game's main world (`scenes/main3d/main_3d.tscn`, see
TECHNICAL_SPEC §0). This viewer shows the same world with a free camera, for tuning the look:

    /Applications/Godot.app/Contents/MacOS/Godot --path . res://scenes/world3d/forest_viewer.tscn

Camera: WASD / arrows pan (Shift faster), Q/E turn, wheel zoom, right drag turn + tilt.
Extra user args after `--`: `--shots=/abs/dir` (screenshots from preset spots + FPS, then quit),
`--hq` (MSAA 2x + 4096 shadow atlas), `--scale=0.8` (FSR render scale),
`--off=vfog,ssao,shadows,glow,msaa,small,trees,fx,post,terrain,water,sky` and
`--skip=forest,env,fx` (performance probes).

| File | What |
|---|---|
| `scripts/world3d/forest_world.gd` | `ForestWorld`: builds everything at start; sun, sky, fog, SSAO, glow, grade; collision; height/walkable queries |
| `scripts/world3d/forest_terrain.gd` | Height field (granite plateau with cliffs, hill, pond hollow, clearing, path) + splat maps |
| `scripts/world3d/forest_scatter.gd` | Places the Wildwood 3D kit by forest rules, draws it as chunked MultiMeshes; obstacle list |
| `scripts/world3d/forest_fx.gd` | Campfire (flames, embers, smoke, flickering light), glowing mushrooms, fireflies, leaves, dust, ground mist |
| `scripts/world3d/forest_viewer.gd`, `viewer_camera.gd` | This viewer: free camera, screenshots, probes |
| `assets/shaders/world3d/` | terrain (7 ground textures + triplanar granite), foliage (wind) / foliage_static, surface (bark/rock), water (screen-space reflections), occlusion fade, post grade |

Models: `assets/source_models/wildwood_3d`, built by
`Blender -b --factory-startup --python tools/blender/wildwood.py -- 3d models` (same kit, but foliage
cards face up/out instead of towards the sprite camera, lighter conifers).
Ground textures are shared with the 2D game (`assets/textures/ground`).

Performance on an Apple M1 at 1600×900: ~23–27 FPS. Costs: shadows ~12–17 ms, SSAO ~7–9 ms,
effects ~8 ms, the rest is foliage overdraw. Wind costs almost nothing (static grass: 37.7 vs 38.0 ms).
