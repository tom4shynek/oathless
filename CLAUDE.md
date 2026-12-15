# OATHLESS – notes for Claude / AI collaborators

Premium-feeling 2D top-down survival RPG (open world, base building, crafting,
action RPG combat, progression, gathering). Modern **hand-painted illustration**
look – never pixel art. PC first, iOS later.

- Engine: **Godot 4.8**, typed GDScript. Main scene = the **3D forest world**
  (`scenes/main3d/main_3d.tscn`, Forward+; walking, gathering – axe / pickaxe, felling,
  mining, pickup – and combat – sword, lightning wand with auto-target, health, goblin camps and the encampment, coin loot – minimap and the full map on M – so far). The 2D game with all its
  systems is `scenes/main/main.tscn` until they move to 3D (see TECHNICAL_SPEC §0).
- Godot binary on this machine: `/Applications/Godot.app/Contents/MacOS/Godot`
- Read `docs/GDD.md` (game design, MVP plan, AI rules – the source of truth for
  *what* to build; working title in it is WILDEROOT), `docs/TECHNICAL_SPEC.md`
  (architecture as built) and `docs/DEVELOPMENT_LOG.md` (what was done, known
  issues) before changing anything.

## Working rules (from GDD §14–15)

- The user waived GDD §14's "plan → wait for approval": just build, and explain
  the architecture in the summary afterwards. Ask first only when they request it.
- Every system testable on its own; run tests and an error check after each change.
- Don't rewrite working systems without a reason; follow the existing structure.
- No game content hardcoded in system logic – content lives in `data/` Resources
  with stable unique string IDs.
- Systems talk through signals.
- Done = implemented, runs in Godot, no known runtime errors, tested, docs and
  `docs/DEVELOPMENT_LOG.md` updated, nothing existing broken.

## Commands (run from the project folder)

```bash
# Open the editor
/Applications/Godot.app/Contents/MacOS/Godot --path . -e
# Play (the 3D world; add -- --hq for MSAA + sharper shadows)
/Applications/Godot.app/Contents/MacOS/Godot --path .
# Play the 2D game
/Applications/Godot.app/Contents/MacOS/Godot --path . res://scenes/main/main.tscn
# 3D world: screenshots of a short walk, then quit
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top -- --shots=/abs/dir
# Isolated 3D world / walking / gathering / combat tests
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . --script res://tools/tests/test_world3d.gd
# Re-import after adding/changing assets (also refreshes class_name cache)
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . --import
# Automated smoke test of the 2D game (exit code 0 = all checks passed; the 3D main scene forwards it)
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . -- --autotest
# Isolated combat tests (health, melee arc, enemy lifecycle)
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . --script res://tools/tests/test_combat.gd
# Isolated harvesting tests (storage, trees, rocks, drops, pickup)
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . --script res://tools/tests/test_harvest.gd
# Isolated inventory / tool tests
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . --script res://tools/tests/test_inventory.gd
# Isolated crafting / building tests
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . --script res://tools/tests/test_building.gd
# Same, windowed, saving screenshots
/Applications/Godot.app/Contents/MacOS/Godot --path . -- --autotest --shots=/abs/dir
# Render 3D source models (assets/source_models) into 2D sprites. Needs a window:
# no --headless; --always-on-top stops macOS from throttling the background window
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top --script res://tools/render/render_assets.gd
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top --script res://tools/render/render_assets.gd -- --character=character_archer   # or minion_goblin; add --preview to tune
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top --script res://tools/render/render_assets.gd -- --characters-preview
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top --script res://tools/render/render_assets.gd -- --icons   # item icons → assets/sprites/items
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top --script res://tools/render/render_assets.gd -- --building   # building pieces, 4 rotations → assets/sprites/building
# Regenerate the few painted sprites (soft shadow, reeds, lily pads)
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . --script res://tools/art/generate_placeholder_art.gd
# Regenerate the Wildwood kit (Blender): textures + glTF models → assets/source_models/wildwood,
# ground textures → assets/textures/ground (add only=spruce,oak to rebuild some families)
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/wildwood.py -- textures models
# then re-import, render (add -- --only=ww_ to render just the kit) and refresh the contact sheets → docs/wildwood
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top --script res://tools/render/kit_sheet.gd
# Brightwood: the same 3D world in the sunny painterly kit (main scene copy; viewer: -- --kit=brightwood)
/Applications/Godot.app/Contents/MacOS/Godot --path . res://scenes/main3d/main_3d_bright.tscn
# Regenerate the Brightwood kit (textures + models → assets/source_models/brightwood, ground → assets/textures/ground_bright)
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/brightwood.py -- textures models
# 3D kit contact sheets → docs/<kit>/ (needs a window)
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top --script res://tools/render/kit_sheet_3d.gd -- --kit=brightwood   # or --kit=wildwood (→ docs/wildwood_3d), --groups=built
# 3D forest viewer (free camera WASD/QE/wheel, screenshots, perf probes; see docs/forest_3d/README.md)
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top res://scenes/world3d/forest_viewer.tscn -- --shots=/abs/dir
# The hero (player model, Blender): → assets/source_models/hero/hero.glb; add -- preview for check renders → docs/hero
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/hero.py -- preview
# its models: the 3D build of the Wildwood kit → assets/source_models/wildwood_3d
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/wildwood.py -- 3d models
# + its built things (huts, fences, ruins, well...; realistic) into the same folder
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/wildwood_build.py -- textures models
# Hand tools + dropped wood/stone models (3D gathering) → assets/source_models/tools
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/tools3d.py
# Goblins (warrior, shaman), the hero's sword and storm wand, coins + icons (Blender) → assets/source_models/goblins|gear; add only=shaman to rebuild one
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/combat3d.py -- preview
# Goblin encampment kit (palisade, gate, tents, long hut, tower, totems...) → wildwood_3d; add only=gob_tent to rebuild one
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/goblin_camp.py -- textures models
# 3D world: just the meadow / encampment / map screenshots
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top -- --shots=/abs/dir --world-shots-only
# Bird's-eye picture of the whole level → docs/map_overview.png (needs a window)
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top --script res://tools/render/map_overview.gd
# Rebuild the test level – OVERWRITES manual edits to forest_clearing.tscn
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . --script res://tools/build_world.gd
```

## Folder layout

| Folder | Contents |
|---|---|
| `assets/` | `source_models/` (Kenney CC0 3D models, input of the render tool), `sprites/env` (rendered props + `manifest.json`), `sprites/characters` (8-direction sheets), `sprites/decor|fx` (painted bits), `shaders/` |
| `scenes/` | `.tscn` files: `main/`, `player/`, `world/` (reusable pieces), `levels/` |
| `scripts/` | Behaviour attached to scenes: `main/`, `player/`, `camera/`, `world/`, `combat/`, `enemies/`, `ui/`, `debug/`; 3D: `main3d/`, `world3d/` (forest world), `player3d/`, `camera3d/` |
| `systems/` | Cross-cutting game systems independent of any scene (today: `input/`) |
| `data/` | Content as resources: `props/` (PropDefinition), `weapons/` (WeaponDefinition), `enemies/` (EnemyDefinition), `items/` (ItemDefinition), `harvestables/` (HarvestableDefinition), `characters/` (CharacterSheets), `recipes/` (RecipeDefinition), `building/` (BuildPieceDefinition), `stations/` |
| `tools/` | Editor/CLI-only scripts: `render/` (3D→2D sprite studio), `art/` (painted placeholders), `blender/` (procedural Wildwood kit + textures, Blender-only, ignored by Godot), `build_world.gd` (level builder). Not used at runtime |
| `game-assets-test/` | Raw downloaded packs. Ignored by Godot (`.gdignore`) and git; copy what you need into `assets/source_models/` |
| `docs/` | Spec and development log |

## Conventions

- Typed GDScript everywhere (`var x: float = 0.0`, typed loops, typed returns).
- One responsibility per script; keep scripts small. Composition happens in
  `scripts/main/main.gd`, not inside gameplay scripts.
- Gameplay never reads devices directly – go through an `InputProvider`
  (`systems/input/`). New control schemes = new provider under `InputRouter`.
- Anything that should y-sort with the player lives under `Level/Entities`
  and has its origin at its **ground contact point**.
- New environment prop = new `PropDefinition` `.tres` in `data/props/`, reusing
  `scenes/world/prop.tscn`. No new code.
- Sprite convention: `PropDefinition.pivot` = ground contact pixel (rendered sprites
  get it from the manifest). Legacy painted sprites: `(width/2, height-8)`, `base_margin = 8`.
- Art pipeline: add a model to `CATALOG` in `tools/render/render_assets.gd` → render →
  `build_world.gd` turns the manifest into `data/props/*.tres`. All sprites share one
  camera (48° pitch, 140 px/unit) so they match.
- Physics layers: 1 `world`, 2 `player`, 3 `enemies`, 4 `player_hurtbox`, 5 `enemy_hurtbox`,
  6 `harvestable`, 7 `pickups`, 9 `interactables` (E – `Interactable` / player `Interactor`).
- Anything hittable implements `receive_hit(hit: HitInfo) -> bool` (Hurtbox, Prop).
- New resource = `ItemDefinition` in `data/items/`. New harvestable kind = `HarvestableDefinition`
  in `data/harvestables/`, linked from `PropDefinition.harvest` (for generated props: in
  `_harvest_for()` in `build_world.gd`). Items live only in the player's `Inventory`.
- New tool = `WeaponDefinition` in `data/weapons/` (`harvest_damage` per harvestable `kind`) +
  `ItemDefinition` with `weapon` set and `max_stack = 1`; add it to `Tools.slots` /
  `Inventory.starting_items` in `player.tscn`. For it to show in hand: a `CHARACTERS` entry in
  the render tool + `data/characters/*.tres`, linked as `character_sheets`.
- Node-typed exports set in a `.tscn` need `node_paths=PackedStringArray("prop")` in the node header.
- New recipe = `RecipeDefinition` in `data/recipes/` (ingredients as `ItemAmount`), added to a
  `CraftingStation.recipes` (e.g. `scenes/crafting/crafting_table.tscn`).
- New building piece = render entry in `BUILD_ART` (render tool, `--building`) + `BuildPieceDefinition`
  in `data/building/` (placement rule, art id, collision) + an `ItemDefinition` with `build_piece`
  + a recipe. Same `build_piece.tscn`, no new code. New placement *rule* = a `Placement` value and a
  branch in `BuildingGrid._rule()`.
- Building mode belongs to the `Builder` on the player, active while an item with
  `opens_building_mode` (the Hammer) is selected; place = the attack action.
- Combat goes through `HealthComponent` + `Hurtbox` + `HitInfo`; never subtract HP directly.
  3D: new enemy = `EnemyDefinition` (3D group) in `data/enemies/` + a skinned glb; add it to
  `EnemyCamps3D.members` in the main scenes. Physics layer 3 (`enemies`) = Enemy3D bodies.
- Headless level builds can't save MultiMesh buffers: store data, build meshes on load
  (see `GroundCoverLayer`).
- Keep the smoke test green; extend it when adding systems it can check.
- Do not implement systems outside the current sprint's scope.
- Update `docs/DEVELOPMENT_LOG.md` at the end of every sprint.
