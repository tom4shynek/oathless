# Brightwood kit (archived)

A sunny, painterly, saturated look for the 3D forest: the same families and names as
the Wildwood 3D kit, plus built things. All assets are procedural and original.
The game no longer uses it. It is kept here as a design kit, out of the game:
`archive/` has a `.gdignore`, so Godot does not import it.

| Folder | What |
|---|---|
| `models/` | glTF models + `textures/` + `catalog.json` (was `assets/source_models/brightwood/`) |
| `ground/` | ground textures (was `assets/textures/ground_bright/`) |
| `blender/` | `brightwood.py`, `brightwood_tex.py`: the generator (imports `wildwood.py` from `tools/blender/`) |
| `docs/` | contact sheets (`brightwood_*.png`), the same views in both kits (`world_*`, `compare_wildwood_*`), `game_spawn.jpg` |

## Bringing it back

1. Copy `models/` → `assets/source_models/brightwood/` and `ground/` → `assets/textures/ground_bright/`.
2. Copy `blender/*.py` → `tools/blender/` (then it can be rebuilt:
   `Blender -b --factory-startup --python tools/blender/brightwood.py -- textures models`).
3. Point `ForestWorld.MODELS_DIR` / `GROUND_DIR` at the copies. The commit that archived
   the kit (`git log -- archive/brightwood`) shows the code that switched kits
   (`ForestWorld.KITS`, the brighter light, water and grade) and the encampment fallback
   for a kit without goblin pieces.
