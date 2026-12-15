# OATHLESS – notes for Claude / AI collaborators

Survival RPG in a 3D forest, **Wildwood** (open world, gathering, action combat;
crafting, base building and progression to come). Realistic, moody, procedural
look: every model and texture is generated in Blender by our own scripts. PC first,
iOS later.

- Engine: **Godot 4.8**, typed GDScript, **Forward+**. Main scene `scenes/main/main_3d.tscn`:
  the 240 × 240 m Wildwood world (meadows, glades, pond, plateau, homesteads, ruins, the
  goblin encampment), walking, gathering (axe / pickaxe, felling, mining, pickup), combat
  (sword, lightning wand with auto-target, health, goblin camps, the Goblin Chieftain, coin
  loot), minimap and the full map on M.
- This is the only version. The old 2D game and the Brightwood kit were removed;
  Brightwood is kept, unused, in `archive/brightwood/` (ignored by Godot).
- Godot binary on this machine: `/Applications/Godot.app/Contents/MacOS/Godot`
- Read `docs/GDD.md` (game design, MVP plan, AI rules – the source of truth for
  *what* to build; working title in it is WILDEROOT; written for the earlier 2D plan, the
  design still holds), `docs/TECHNICAL_SPEC.md` (architecture as built) and
  `docs/DEVELOPMENT_LOG.md` (what was done, known issues) before changing anything.

## Working rules (from GDD §14–15)

- The user waived GDD §14's "plan → wait for approval": just build, and explain
  the architecture in the summary afterwards. Ask first only when they request it.
- Every system testable on its own; run tests and an error check after each change.
- Don't rewrite working systems without a reason; follow the existing structure.
- No game content hardcoded in system logic – content lives in `data/` Resources
  with stable unique string IDs.
- Systems talk through signals.
- Everything in the world must match the Wildwood style (realistic, weathered, moody).
- Done = implemented, runs in Godot, no known runtime errors, tested, docs and
  `docs/DEVELOPMENT_LOG.md` updated, nothing existing broken.

## Commands (run from the project folder)

```bash
# Play (add -- --hq for MSAA + sharper shadows)
/Applications/Godot.app/Contents/MacOS/Godot --path .
# Open the editor
/Applications/Godot.app/Contents/MacOS/Godot --path . -e
# Tests: world, walking, gathering, combat, encampment, maps (exit code 0 = all passed)
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . --script res://tools/tests/test_world3d.gd
# Re-import after adding/changing assets (also refreshes the class_name cache)
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . --import
# Screenshots of a scripted play-through (walk, gather, fight, meadow, encampment, maps), then quit
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top -- --shots=/abs/dir
# ... only the meadow / encampment / map screenshots
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top -- --shots=/abs/dir --world-shots-only
# Forest viewer (free camera WASD/QE/wheel, screenshots, perf probes; see docs/forest_3d/README.md)
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top res://scenes/world/forest_viewer.tscn -- --shots=/abs/dir
# Kit contact sheets → docs/wildwood/ (needs a window; --groups=trees,undergrowth,rocks,wood,built,goblin)
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top --script res://tools/render/kit_sheet_3d.gd

# Blender generators (headless; add only=name,name to rebuild some families/models), then re-import:
# the Wildwood kit (trees, plants, rocks, logs) → assets/source_models/wildwood, ground → assets/textures/ground
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/wildwood.py -- textures models
# its built things (huts, well, fences, ruins, crates...) into the same folder
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/wildwood_build.py -- textures models
# the goblin encampment (palisade, gate, tents, long hut, tower, totems...) into the same folder
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/goblin_camp.py -- textures models
# hand tools + dropped wood/stone → assets/source_models/tools
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/tools3d.py
# the hero → assets/source_models/hero/hero.glb (preview = check renders → docs/hero)
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/hero.py -- preview
# goblins, sword, wand, coins + icons → assets/source_models/goblins|gear, assets/icons
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/combat3d.py -- preview
```

## Folder layout

| Folder | Contents |
|---|---|
| `scenes/` | `main/` (the main scene), `player/`, `enemies/`, `world/` (forest viewer), `ui/` (toolbar, item slot) |
| `scripts/` | `main/` (composition root), `world/` (terrain, scatter, settlement, harvest, fx, map data), `player/` (Player3D, gathering, targeting, tool belt), `enemies/` (Enemy3D, camps, fireball, EnemyDefinition), `camera/`, `combat/` (health, hits, weapons, lightning), `items/`, `inventory/`, `ui/` (HUD, minimap, full map) |
| `systems/` | Cross-cutting systems independent of any scene (today: `input/`) |
| `data/` | Content as resources: `items/`, `weapons/`, `enemies/`, `harvestables/` |
| `assets/` | `source_models/` (glTF/glb from our Blender scripts: `wildwood` kit + `catalog.json`, `hero`, `goblins`, `gear`, `tools`), `textures/ground/`, `shaders/` (`world/`, `ui/`), `icons/` (item icons) |
| `tools/` | Not used at runtime: `blender/` (generators, ignored by Godot), `render/kit_sheet_3d.gd`, `tests/test_world3d.gd` |
| `docs/` | GDD, spec, development log; screenshots `forest_3d/`, kit sheets `wildwood/`, `hero/`, `goblins/` |
| `archive/` | Unused material kept for reference (Brightwood kit). Ignored by Godot (`.gdignore`) |
| `game-assets-test/` | Raw downloaded packs, local only. Ignored by Godot and git |

## Conventions

- Typed GDScript everywhere (`var x: float = 0.0`, typed loops, typed returns).
- One responsibility per script; keep scripts small. Composition happens in
  `scripts/main/main_3d.gd`, not inside gameplay scripts.
- Gameplay never reads devices directly – go through an `InputProvider`
  (`systems/input/`). New control schemes = new provider under `InputRouter`.
- Blender front is −Y = Godot +Z. Kit models are `<family>_<nn>`; `ForestScatter` finds
  families from `catalog.json`. A new kit family = a model in a generator + a rule where it
  grows (`ForestScatter`) or is built (`ForestSettlement`).
- The world is seeded: `ForestSettlement` uses its own random stream so the shared layout
  keeps its places; don't add random draws to the shared passes without a reason.
- Physics layers (3D): 1 `world`, 2 `player`, 3 `enemies`.
- Anything hittable implements `receive_hit(hit: HitInfo) -> bool`. Combat goes through
  `HealthComponent` + `HitInfo`; never subtract HP directly.
- New item = `ItemDefinition` in `data/items/` (icon in `assets/icons/`). New harvestable
  = `HarvestableDefinition` in `data/harvestables/` with `families_3d`. Items live only in
  the player's `Inventory`.
- New tool or weapon = `WeaponDefinition` in `data/weapons/` (`harvest_damage` per harvestable
  `kind`, model, swing) + `ItemDefinition` with `weapon` set and `max_stack = 1`; add it to the
  player's `Tools.slots` / `Inventory.starting_items` in `scenes/player/player_3d.tscn`.
- New enemy = `EnemyDefinition` in `data/enemies/` + a skinned glb; add it to `EnemyCamps3D`
  (`members`, `stronghold_members`) in the main scene.
- Node-typed exports set in a `.tscn` need `node_paths=PackedStringArray("prop")` in the node header.
- Keep `test_world3d.gd` green; extend it when adding systems it can check.
- Do not implement systems outside the current sprint's scope.
- Update `docs/DEVELOPMENT_LOG.md` at the end of every sprint.
