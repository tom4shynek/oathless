# OATHLESS – Technical Specification

_Last updated: cleanup – the 3D Wildwood game is the only version_

OATHLESS is a survival RPG in a 3D forest (Godot 4.8, Forward+). One main scene,
`scenes/main/main_3d.tscn`: the Wildwood world (240 × 240 m, built at start from a seed),
the hero, gathering (axe, pickaxe), combat (sword, storm wand), goblin camps and the
goblin encampment, minimap and the full map on M. The earlier 2D version of the game and
the Brightwood kit were removed; Brightwood's models and generator are kept, unused, in
`archive/brightwood/` (see its README).

## 1. Platform & rendering

| Setting | Value | Why |
|---|---|---|
| Engine | Godot 4.8 stable | |
| Renderer | **Forward+** | Volumetric fog, SSAO, screen-space water reflections |
| Main scene | `scenes/main/main_3d.tscn` | |
| Base resolution | 1920×1080, stretch `canvas_items`, aspect `expand` | HUD scales on any aspect ratio |
| Window (desktop) | 1600×900 | Fits laptop screens |
| Physics | 60 ticks/s, **physics interpolation ON** | Smooth motion on 120 Hz displays |
| Physics layers (3D) | 1 `world` (obstacles, fireballs), 2 `player`, 3 `enemies` | |

## 2. Parts of the game

| Piece | File | Role |
|---|---|---|
| `Main3D` | `scenes/main/main_3d.tscn`, `scripts/main/main_3d.gd` | Composition root: render settings, `ForestWorld`, `PlayerInput` (InputRouter + Keyboard), `Player3D`, `FollowCamera3D`, hint label. `-- --shots=/abs/dir` walks a short loop and saves screenshots |
| `ForestWorld` | `scripts/world/forest_world.gd` | Builds the 240 × 240 m forest at start (seeded): terrain mesh, pond, chunked MultiMesh forest, collision, sun/sky/fog/SSAO/glow, effects, colour grade. Queries: `height_at()`, `is_walkable()` (map edge, pond, slope > `max_walk_slope`), `spawn_point()`. `apply_render_settings()` = FXAA, 2048 shadow atlas, cheap SSAO/fog |
| `ForestTerrain` | `scripts/world/forest_terrain.gd` | Height field (plateau + cliff, hill, pond hollow, clearing, paths), normals/slope, splat maps. Also five fixed `MEADOWS` + `GLADES` (10) random glades (`openings`, `opening_mask()`: gentler ground, no forest, golden grass drifts), the levelled goblin encampment (`ENCAMP_C`/`ENCAMP_R`, `encamp_mask()`, `encamp_gate()`) and a side path to its gate (`paths`). `path_dist()` and `opening_mask()` read grids baked once (`_bake_fields`) – the scatter asks them ~10⁶ times |
| `ForestScatter` | `scripts/world/forest_scatter.gd` | Places the Wildwood kit by forest rules; `trees`, `obstacles` (x, z, radius), `glow_spots`; draws 32 m chunks of MultiMeshes |
| `ForestFx` | `scripts/world/forest_fx.gd` | Campfire, glowing mushrooms, fireflies, leaves, dust, ground mist |
| `Player3D` | `scenes/player/player_3d.tscn`, `scripts/player/player_3d.gd` | CharacterBody3D (capsule, layer 2, mask 1), the hero model `assets/source_models/hero/hero.glb` (from `tools/blender/hero.py`: hooded wool cloak, linen tunic, boots; 19 bones, idle + walk, ~19k tris) – walk anim speed scaled by ground speed / 2.7 m/s. Moves by `InputProvider.get_move_vector()` (up = north, `view_yaw` turns it), `max_speed` 4.2 m/s, height from the terrain, stops where `is_walkable()` is false (per axis, so it slides along edges). Sets the global shader parameter `player_world` |
| Hero generator | `tools/blender/hero.py` | Lofted body and clothes, numpy textures + normal maps (in `hero/textures`, embedded in the GLB), distance-to-bone skinning, keyframed idle (3 s) and walk (0.72 s) actions. Faces Blender −Y = Godot +Z. Check renders: `docs/hero/` |
| Gathering (3D) | `scripts/world/forest_harvest.gd` (`ForestHarvest`, `world.harvest`), `scripts/player/gatherer_3d.gd`, `scripts/items/resource_drop_3d.gd`, `pickup_collector_3d.gd` | `ForestScatter` records trees and free-standing rocks it places (`harvest_refs`: model, chunk, MultiMesh index, obstacle) and the chunk nodes. `ForestHarvest` turns them into targets with health from the `HarvestableDefinition`s whose `families_3d` name the family (`data/harvestables/forest_tree|rock|boulder.tres`); `find_target()` (reach to the edge + arc), `hit()` (tool damage by `kind`, chips, shake). At 0 hp the instance is hidden in its MultiMesh and a stand-in falls (trees: topple away from the player, bounce, sink after 2 s; a stump from the kit stays and the collision shrinks to it) or crumbles (rocks: collision off); the drop item spills as `ResourceDrop3D` (hovering, glinting `drop_model_3d`, group `drops_3d`). `Gatherer3D` on the player: hotbar keys → `ToolBelt.select`, attack → swing: turns to the nearest target, `Player3D.play_action("chop", swing_time_3d)`, blow at `hit_at_3d`, a press during a swing queues one more. The tool shows in the right hand (`Player3D.hold()` → BoneAttachment3D on `hand.R`, `Player3D.grip`). `PickupCollector3D` pulls drops within 2.4 m into the `Inventory`. Player scene: `Inventory` (starts with stone axe + pickaxe), `Tools` (slots 1 axe, 2 pickaxe), `Gatherer`, `Pickup`. HUD: `Toolbar` + `ResourcePanel` (wood, stone) |
| Combat (3D) | `scripts/enemies/enemy_3d.gd` (`Enemy3D`, `scenes/enemies/enemy_3d.tscn`), `fireball_3d.gd`, `enemy_camps_3d.gd`, `scripts/ui/player_health_bar.gd` | Through `HealthComponent` + `HitInfo` + `receive_hit()`. `EnemyDefinition` (`scripts/enemies/enemy_definition.gd`; `data/enemies/goblin_warrior|shaman|chief.tres`): model, health, speeds, aggro / leash radius, attack (`melee` blow at `attack_hit_at_3d` if the player is in reach and in front, or `ranged` = `Fireball3D`, keeps `keep_distance_3d`, casts only with a clear line), loot (`drop_item` coin, min/max, model). `Enemy3D` states idle → wander (round home) → chase (aggro or hit; alerts its camp) → attack → hurt (stagger + shove; an attack is interrupted only before its blow) → return (leash or the player fell; heals) → dead (falls, spills coins via `ResourceDrop3D.spill`, sinks, freed). Billboard health bar after damage, white hit flash. `Fireball3D`: straight, no homing, bursts on the player (chest within 0.55 m), physics layer 1, the ground or after 2.6 s. `EnemyCamps3D` (`Enemies` node in the main scene): a camp of `members` (2 warriors + 1 shaman) at the `ruins` and `stone_ring` sites, one on the pond's far shore opposite the homestead (`across_pond`), plus `extra_camps` (7) open spots 26–`extra_radius` (100) m from the spawn and ≥ 30 m apart; the encampment (`stronghold_site`) holds `stronghold_groups` (4) bands of `stronghold_members` – by the fire with the `stronghold_boss` (`goblin_chief.tres`: the warrior model at `model_scale_3d` 1.4, 34 HP, 6 damage, `poise_3d` 0.6 = less knockback and stagger, 25–40 coins), under each tower, among the tents (`stronghold_camps`); a wiped camp returns after 120 s once the player is 35 m away. Player: `Health` (20), `receive_hit()` (0.5 s invulnerability, shove, `hurt` anim), regen +1 / 1.5 s after 8 s without damage, at 0 `die` anim and no control → main scene revives at the spawn after 3.5 s. `Gatherer3D` swings hit every `Enemy3D` in the arc (`damage_3d`, `knockback_3d`; the sword cleaves) before trying the harvest; it turns to the nearest enemy first. Ranged weapons (`WeaponDefinition.ranged_3d`, the storm wand): `TargetSelector3D` ($Targeting on the player) marks the nearest living enemy within `range_3d` while such a weapon is in hand (sticky unless another is 1.5 m closer; `Enemy3D.set_targeted`: `assets/shaders/outline_3d.gdshader` as material_overlay with the hit flash as next_pass, a gold ring at its feet, the health bar); the swing (`zap` anim) turns to it and at `hit_at_3d` fires a `LightningBolt3D` (`scripts/combat/`: steers after its target, jagged camera-facing ribbon trail re-forked each frame, bursts on it / layer 1 / the ground / end of range; no target = straight ahead). Hotbar: 1 sword, 2 wand, 3 axe, 4 pickaxe. HUD: `PlayerHealthBar` (bar + drain trail + red flash), coins in the `ResourcePanel` |
| Goblin encampment kit (Blender) | `tools/blender/goblin_camp.py` | Built on `wildwood_build.py` (same logs, thatch, granite) + three new textures in the kit's photographic style (`hide` – patched, stitched hides; `gob_cloth` – rust-red homespun; `bone`): `gob_palisade` (3), `gob_gate`, `gob_tent` (cone, ridge, dome), `gob_longhut`, `gob_tower`, `gob_totem` (2), `gob_firepit`, `gob_spikes` (2), `gob_rack` (2), `gob_banner` (2), `gob_bones` (2) → `assets/source_models/wildwood` (catalog merged); contact sheet `docs/wildwood/wildwood_goblin.png` |
| Map, minimap | `scripts/world/forest_map_data.gd`, `assets/shaders/ui/world_map.gdshader`, `scripts/ui/map_view.gd`, `minimap.gd`, `world_map.gd` | `ForestMapData` (`ForestWorld.map_data()`): height field as an RF texture, the terrain splats, a canopy texture baked at 1 px/m (R tree crowns, G buildings). The shader paints it as a map on old paper (splat washes, NW hill shading, 1.5 m contours, hatched cliffs, painted crowns with a lit rim, the pond with ripples, the palisade ring with its gate, a survey grid, grain, sepia). `MapView`: the shader in a rect (`view_center`, `view_size`, round or square) + drawn markers – player arrow, camps (red / grey when cleared, `EnemyCamps3D.alive_in()`), the encampment banner with its goblin count, homesteads, ruins, the stone ring, labels in a serif `SystemFont`. `Minimap` (HUD, top right, 70 m across, north up): wood ring with gold edges, ticks, N, the M key; caption = `ForestWorld.place_name()`; the encampment points from the rim when off the map. `WorldMap` (CanvasLayer 20, `PROCESS_MODE_ALWAYS`): M toggles (action `toggle_map`, registered in code if the project lacks it), Esc closes; pauses the game; framed sheet + legend; wheel zoom to the cursor, drag pan, Space = centre on you |
| Goblins, sword, coins (Blender) | `tools/blender/combat3d.py` | Reuses `hero.py` (loft, skinning, posing): `goblin_warrior.glb`, `goblin_shaman.glb` (hero bone names, weapons skinned to the hands; actions idle, walk, attack / cast, hurt, die) → `assets/source_models/goblins/`; `sword.glb`, `coins.glb`, `wand.glb` → `assets/source_models/gear/`; the coin and wand icons. Hero gained `slash`, `zap`, `hurt`, `die` |
| Tools and drops (Blender) | `tools/blender/tools3d.py` | Stone axe, stone pickaxe (grip at origin, haft +Y, edge +Z), drop_wood (log length with sawn ends), drop_stone → `assets/source_models/tools/`. The hero has a `chop` action (0.8 s, blow at 0.5) |
| `FollowCamera3D` | `scripts/camera/follow_camera_3d.gd` | Fixed yaw 0 / pitch 55°, fov 34, distance 24 (12–42, wheel), eases after the player |
| Forest viewer | `scenes/world/forest_viewer.tscn`, `scripts/world/forest_viewer.gd`, `viewer_camera.gd` | Same world with a free camera; screenshots and performance probes (see `docs/forest_3d/README.md`) |
| `ForestSettlement` | `scripts/world/forest_settlement.gd` | Two homesteads (cottage, well, wood pile, crates, hay, fence, signpost; ground levelled with `ForestTerrain.flatten()`), ruined hall on the plateau, standing-stone ring on the hill, ruins by the pond and in the forest, the **goblin encampment** (`_goblin_encampment()`: palisade ring – one row of small obstacles per section via `_put_long()` – with a gate open towards the side path, spike barricades and banners outside, two watchtowers inside the gate, the chief's long hut at the back, a fire pit with real flames (`ForestScatter.fire_spots` → `ForestFx`), totems, 6–8 hide tents round the fire, racks, bone piles, crates; sites `encampment`, `encampment_fire`, `encampment_tower_0|1`), reeds and lily pads. Places it built are in `ForestScatter.sites` (the viewer adds close-up shots of them). Uses its own random stream (`srng`), so the shared layout keeps its rocks and plants; trees avoid the buildings (747 vs 791) |
| Wildwood built things | `tools/blender/wildwood_build.py` | Built families in Wildwood's realistic look: notched log cabin with mossy thatch and fieldstone chimney, crooked split-rail fences, rough granite masonry with moss and ivy, fieldstone well, firewood stack, iron-banded barrel. Reuses the kit's bark / wood-end / granite / foliage textures plus new `planks`, `thatch`, `stone_block`; adds these families to `assets/source_models/wildwood/`. Sheet: `docs/wildwood/wildwood_built.png` |

Collision: one `StaticBody3D` "Obstacles" (layer 1) with a vertical cylinder per trunk, rock,
stump, log and the campfire. Terrain has no collider: height comes from the height field.

Shaders (`assets/shaders/world/`): `terrain`, `foliage` (wind) / `foliage_static` (low plants:
clover, ivy, flowers, dock, mushrooms, stones, twigs – no vertex work) sharing
`foliage_common.gdshaderinc`, `surface` (bark, rock), `wind.gdshaderinc` (gentle: trunk 0.16,
flutter 0.01, grass 0.03), `water` (depth tint, refraction, screen-space reflections of the
banks and a cloudy sky where rays leave the screen, sun glint), `post`, and
`occlusion_fade.gdshaderinc`: crowns and tall rocks between the camera and the player are
dithered away (not in the shadow pass, so their shadows stay). Global shader parameter
`player_world` (project setting `shader_globals`), y < −500 = off.
| Shared data and systems | `scripts/items/item_definition.gd`, `scripts/combat/weapon_definition.gd`, `health_component.gd`, `hit_info.gd`, `scripts/world/harvestable_definition.gd`, `scripts/inventory/`, `scripts/player/tool_belt.gd`, `scripts/ui/toolbar.gd`, `item_slot.gd`, `resource_panel.gd`, `ui_style.gd` | Items (`data/items/`), weapons and tools (`data/weapons/`), harvestables (`data/harvestables/`), health and hits, the inventory, the hotbar (`ToolBelt` + `Toolbar`), the resource counts. Item icons: `assets/icons/` |

Collision: one `StaticBody3D` "Obstacles" (layer 1) with a vertical cylinder per trunk, rock,
stump, log and the campfire. Terrain has no collider: height comes from the height field.

Shaders (`assets/shaders/world/`): `terrain`, `foliage` (wind) / `foliage_static` (low plants:
clover, ivy, flowers, dock, mushrooms, stones, twigs – no vertex work) sharing
`foliage_common.gdshaderinc`, `surface` (bark, rock), `wind.gdshaderinc` (gentle: trunk 0.16,
flutter 0.01, grass 0.03), `water` (depth tint, refraction, screen-space reflections of the
banks and a cloudy sky where rays leave the screen, sun glint), `post`, and
`occlusion_fade.gdshaderinc`: crowns and tall rocks between the camera and the player are
dithered away (not in the shadow pass, so their shadows stay). Global shader parameter
`player_world` (project setting `shader_globals`), y < −500 = off.

Performance (Apple M1, 1600×900): ~38–43 ms GPU (~23–27 FPS). Shadows ~12–17 ms and SSAO ~7–9 ms
are the big costs; wind is negligible (static grass measured 37.7 vs 38.0 ms).

## 3. Input architecture

```
Keyboard / gamepad ─► KeyboardInputProvider ─┐
(future) touch     ─► VirtualJoystickProvider ┼─► InputRouter ─► Player3D, Gatherer3D, FollowCamera3D
tests / shots      ─► ScriptedInputProvider ──┘
```
Gameplay never reads devices directly. Movement is a Vector2 of length ≤ 1 (analog-ready).
Actions in `project.godot`: `move_left/right/up/down` (WASD, arrows, left stick), `zoom_in/out`
(wheel, +/−), `attack` (left mouse, J, pad X), `hotbar_1..4` (keys 1–4). One-shot actions go
through `InputProvider.consume_action(ATTACK | hotbar_action(i))`. The map registers its own
`toggle_map` (M) if the project lacks it; Esc (`ui_cancel`) closes it.

## 4. Content and art pipeline

All models and textures are procedural and original, made in Blender 5.x headless
(`tools/blender/`, ignored by Godot):

| Script | Output |
|---|---|
| `wildwood.py` (+ `wildwood_tex.py`) | The Wildwood kit: trees, bushes, plants, rocks, logs → `assets/source_models/wildwood/` (+ `catalog.json`), ground textures → `assets/textures/ground/` |
| `wildwood_build.py` | Huts, well, fences, ruins, yard props → same folder |
| `goblin_camp.py` | The goblin encampment pieces → same folder |
| `tools3d.py` | Stone axe, pickaxe, dropped wood / stone → `assets/source_models/tools/` |
| `hero.py` | The hero → `assets/source_models/hero/hero.glb` |
| `combat3d.py` | Goblin warrior and shaman, sword, wand, coins → `goblins/`, `gear/`; coin and wand icons → `assets/icons/` |

`ForestScatter` discovers families from the kit's `catalog.json` by name (`<family>_<nn>`), so a
new family is a new model in the kit plus a rule where it grows. Contact sheets of the kit:
`tools/render/kit_sheet_3d.gd` → `docs/wildwood/`.
