# 3D forest prototype (look only)

A 160 × 160 m piece of forest in real 3D, to judge whether a 3D world gets us to
the V Rising-like look. No game mechanics: only the world and a look-around camera.

Run (needs the Forward+ renderer; the game itself stays on Mobile):

    /Applications/Godot.app/Contents/MacOS/Godot --path . --rendering-method forward_plus res://prototypes/forest_3d/forest_3d.tscn

Camera: WASD / arrows pan (Shift faster), Q/E turn, wheel zoom, right drag turn + tilt.
Extra user args after `--`: `--shots=/abs/dir` (screenshots from preset spots + FPS, then quit),
`--hq` (MSAA 2x + 4096 shadow atlas), `--scale=0.8` (FSR render scale),
`--off=vfog,ssao,shadows,glow,msaa,small,trees,fx,post,terrain,water,sky` and
`--skip=forest,env,fx` (performance probes).

| File | What |
|---|---|
| `forest_3d.gd` | Builds everything at start; sun, sky, fog, SSAO, glow, grade; screenshots |
| `terrain.gd` | Height field (granite plateau with cliffs, hill, pond hollow, clearing, path) + splat maps |
| `scatter.gd` | Places the Wildwood 3D kit by forest rules, draws it as chunked MultiMeshes |
| `fx.gd` | Campfire (flames, embers, smoke, flickering light), glowing mushrooms, fireflies, leaves, dust, ground mist |
| `viewer_camera.gd` | Look-around camera |
| `shaders/` | terrain (7 ground textures + triplanar granite), foliage (alpha-tested, backlight, wind), surface (bark/rock), water, post grade |

Models: `assets/source_models/wildwood_3d`, built by
`Blender -b --factory-startup --python tools/blender/wildwood.py -- 3d models` (same kit, but foliage
cards face up/out instead of towards the sprite camera, lighter conifers).
Ground textures are shared with the 2D game (`assets/textures/ground`).

Performance on an Apple M1 at 1600×900: ~25–30 FPS. Costs: shadows ~12 ms, SSAO ~7 ms,
effects ~8 ms, the rest is foliage overdraw.
