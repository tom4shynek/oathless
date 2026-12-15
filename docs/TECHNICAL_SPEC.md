# OATHLESS – Technical Specification

_Last updated: Sprint 02 – Basic combat, bigger world_

## 0. The 3D world (main scene since "World 3D")

The game is moving to real 3D. Today the 3D main scene has the forest world, a walking player
primitive gathering (stone axe + pickaxe on a hotbar, felling trees, mining rocks, drops,
pickup into the inventory) and first combat (a sword and a storm wand with auto-targeted
lightning, player health, goblin warriors and shamans in camps, fireballs, coin loot). Crafting and building still live only in the 2D game
(`scenes/main/main.tscn`, sections 2–7), which stays runnable and tested until they move over.
The 3D gathering reuses the 2D data and systems: `ItemDefinition`, `WeaponDefinition`
(`harvest_damage`), `HarvestableDefinition`, `Inventory`, `ToolBelt`, the `Toolbar` and
`ResourcePanel` UI.

| Piece | File | Role |
|---|---|---|
| `Main3D` | `scenes/main3d/main_3d.tscn`, `scripts/main3d/main_3d.gd` | Composition root: render settings, `ForestWorld`, `PlayerInput` (InputRouter + Keyboard), `Player3D`, `FollowCamera3D`, hint label. `-- --autotest` forwards to the 2D scene (smoke test); `-- --shots=/abs/dir` walks a short loop and saves screenshots |
| `ForestWorld` | `scripts/world3d/forest_world.gd` | Builds the 240 × 240 m forest at start (seeded): terrain mesh, pond, chunked MultiMesh forest, collision, sun/sky/fog/SSAO/glow, effects, colour grade. Queries: `height_at()`, `is_walkable()` (map edge, pond, slope > `max_walk_slope`), `spawn_point()`. `apply_render_settings()` = FXAA, 2048 shadow atlas, cheap SSAO/fog |
| `ForestTerrain` | `scripts/world3d/forest_terrain.gd` | Height field (plateau + cliff, hill, pond hollow, clearing, paths), normals/slope, splat maps. Also five fixed `MEADOWS` + `GLADES` (10) random glades (`openings`, `opening_mask()`: gentler ground, no forest, golden grass drifts), the levelled goblin encampment (`ENCAMP_C`/`ENCAMP_R`, `encamp_mask()`, `encamp_gate()`) and a side path to its gate (`paths`). `path_dist()` and `opening_mask()` read grids baked once (`_bake_fields`) – the scatter asks them ~10⁶ times |
| `ForestScatter` | `scripts/world3d/forest_scatter.gd` | Places the Wildwood 3D kit by forest rules; `trees`, `obstacles` (x, z, radius), `glow_spots`; draws 32 m chunks of MultiMeshes |
| `ForestFx` | `scripts/world3d/forest_fx.gd` | Campfire, glowing mushrooms, fireflies, leaves, dust, ground mist |
| `Player3D` | `scenes/player3d/player_3d.tscn`, `scripts/player3d/player_3d.gd` | CharacterBody3D (capsule, layer 2, mask 1), the hero model `assets/source_models/hero/hero.glb` (from `tools/blender/hero.py`: hooded wool cloak, linen tunic, boots; 19 bones, idle + walk, ~19k tris) – walk anim speed scaled by ground speed / 2.7 m/s. Moves by `InputProvider.get_move_vector()` (up = north, `view_yaw` turns it), `max_speed` 4.2 m/s, height from the terrain, stops where `is_walkable()` is false (per axis, so it slides along edges). Sets the global shader parameter `player_world` |
| Hero generator | `tools/blender/hero.py` | Lofted body and clothes, numpy textures + normal maps (in `hero/textures`, embedded in the GLB), distance-to-bone skinning, keyframed idle (3 s) and walk (0.72 s) actions. Faces Blender −Y = Godot +Z. Check renders: `docs/hero/` |
| Gathering (3D) | `scripts/world3d/forest_harvest.gd` (`ForestHarvest`, `world.harvest`), `scripts/player3d/gatherer_3d.gd`, `scripts/items/resource_drop_3d.gd`, `pickup_collector_3d.gd` | `ForestScatter` records trees and free-standing rocks it places (`harvest_refs`: model, chunk, MultiMesh index, obstacle) and the chunk nodes. `ForestHarvest` turns them into targets with health from the `HarvestableDefinition`s whose `families_3d` name the family (`data/harvestables/forest_tree|rock|boulder.tres`); `find_target()` (reach to the edge + arc), `hit()` (tool damage by `kind`, chips, shake). At 0 hp the instance is hidden in its MultiMesh and a stand-in falls (trees: topple away from the player, bounce, sink after 2 s; a stump from the kit stays and the collision shrinks to it) or crumbles (rocks: collision off); the drop item spills as `ResourceDrop3D` (hovering, glinting `drop_model_3d`, group `drops_3d`). `Gatherer3D` on the player: hotbar keys → `ToolBelt.select`, attack → swing: turns to the nearest target, `Player3D.play_action("chop", swing_time_3d)`, blow at `hit_at_3d`, a press during a swing queues one more. The tool shows in the right hand (`Player3D.hold()` → BoneAttachment3D on `hand.R`, `Player3D.grip`). `PickupCollector3D` pulls drops within 2.4 m into the `Inventory`. Player scene: `Inventory` (starts with stone axe + pickaxe), `Tools` (slots 1 axe, 2 pickaxe), `Gatherer`, `Pickup`. HUD: `Toolbar` + `ResourcePanel` (wood, stone) |
| Combat (3D) | `scripts/enemies3d/enemy_3d.gd` (`Enemy3D`, `scenes/enemies3d/enemy_3d.tscn`), `fireball_3d.gd`, `enemy_camps_3d.gd`, `scripts/ui/player_health_bar.gd` | Through `HealthComponent` + `HitInfo` + `receive_hit()` like the 2D game. `EnemyDefinition` 3D group (`data/enemies/goblin_warrior|shaman.tres`): model, health, speeds, aggro / leash radius, attack (`melee` blow at `attack_hit_at_3d` if the player is in reach and in front, or `ranged` = `Fireball3D`, keeps `keep_distance_3d`, casts only with a clear line), loot (`drop_item` coin, min/max, model). `Enemy3D` states idle → wander (round home) → chase (aggro or hit; alerts its camp) → attack → hurt (stagger + shove; an attack is interrupted only before its blow) → return (leash or the player fell; heals) → dead (falls, spills coins via `ResourceDrop3D.spill`, sinks, freed). Billboard health bar after damage, white hit flash. `Fireball3D`: straight, no homing, bursts on the player (chest within 0.55 m), physics layer 1, the ground or after 2.6 s. `EnemyCamps3D` (`Enemies` node in the main scenes): a camp of `members` (2 warriors + 1 shaman) at the `ruins` and `stone_ring` sites, one on the pond's far shore opposite the homestead (`across_pond`), plus `extra_camps` (7) open spots 26–`extra_radius` (100) m from the spawn and ≥ 30 m apart; the encampment (`stronghold_site`) holds `stronghold_groups` (4) bands of `stronghold_members` – by the fire with the `stronghold_boss` (`goblin_chief.tres`: the warrior model at `model_scale_3d` 1.4, 34 HP, 6 damage, `poise_3d` 0.6 = less knockback and stagger, 25–40 coins), under each tower, among the tents (`stronghold_camps`); a wiped camp returns after 120 s once the player is 35 m away. Player: `Health` (20), `receive_hit()` (0.5 s invulnerability, shove, `hurt` anim), regen +1 / 1.5 s after 8 s without damage, at 0 `die` anim and no control → main scene revives at the spawn after 3.5 s. `Gatherer3D` swings hit every `Enemy3D` in the arc (`damage_3d`, `knockback_3d`; the sword cleaves) before trying the harvest; it turns to the nearest enemy first. Ranged weapons (`WeaponDefinition.ranged_3d`, the storm wand): `TargetSelector3D` ($Targeting on the player) marks the nearest living enemy within `range_3d` while such a weapon is in hand (sticky unless another is 1.5 m closer; `Enemy3D.set_targeted`: `assets/shaders/outline_3d.gdshader` as material_overlay with the hit flash as next_pass, a gold ring at its feet, the health bar); the swing (`zap` anim) turns to it and at `hit_at_3d` fires a `LightningBolt3D` (`scripts/combat/`: steers after its target, jagged camera-facing ribbon trail re-forked each frame, bursts on it / layer 1 / the ground / end of range; no target = straight ahead). Hotbar: 1 sword, 2 wand, 3 axe, 4 pickaxe. HUD: `PlayerHealthBar` (bar + drain trail + red flash), coins in the `ResourcePanel` |
| Goblin encampment kit (Blender) | `tools/blender/goblin_camp.py` | Built on `wildwood_build.py` (same logs, thatch, granite) + three new textures in the kit's photographic style (`hide` – patched, stitched hides; `gob_cloth` – rust-red homespun; `bone`): `gob_palisade` (3), `gob_gate`, `gob_tent` (cone, ridge, dome), `gob_longhut`, `gob_tower`, `gob_totem` (2), `gob_firepit`, `gob_spikes` (2), `gob_rack` (2), `gob_banner` (2), `gob_bones` (2) → `assets/source_models/wildwood_3d` (catalog merged); contact sheet `docs/wildwood_3d/wildwood_goblin.png` |
| Map, minimap | `scripts/world3d/forest_map_data.gd`, `assets/shaders/ui/world_map.gdshader`, `scripts/ui/map_view.gd`, `minimap.gd`, `world_map.gd` | `ForestMapData` (`ForestWorld.map_data()`): height field as an RF texture, the terrain splats, a canopy texture baked at 1 px/m (R tree crowns, G buildings). The shader paints it as a map on old paper (splat washes, NW hill shading, 1.5 m contours, hatched cliffs, painted crowns with a lit rim, the pond with ripples, the palisade ring with its gate, a survey grid, grain, sepia). `MapView`: the shader in a rect (`view_center`, `view_size`, round or square) + drawn markers – player arrow, camps (red / grey when cleared, `EnemyCamps3D.alive_in()`), the encampment banner with its goblin count, homesteads, ruins, the stone ring, labels in a serif `SystemFont`. `Minimap` (HUD, top right, 70 m across, north up): wood ring with gold edges, ticks, N, the M key; caption = `ForestWorld.place_name()`; the encampment points from the rim when off the map. `WorldMap` (CanvasLayer 20, `PROCESS_MODE_ALWAYS`): M toggles (action `toggle_map`, registered in code if the project lacks it), Esc closes; pauses the game; framed sheet + legend; wheel zoom to the cursor, drag pan, Space = centre on you |
| Goblins, sword, coins (Blender) | `tools/blender/combat3d.py` | Reuses `hero.py` (loft, skinning, posing): `goblin_warrior.glb`, `goblin_shaman.glb` (hero bone names, weapons skinned to the hands; actions idle, walk, attack / cast, hurt, die) → `assets/source_models/goblins/`; `sword.glb`, `coins.glb`, `wand.glb` → `assets/source_models/gear/`; the coin and wand icons. Hero gained `slash`, `zap`, `hurt`, `die` |
| Tools and drops (Blender) | `tools/blender/tools3d.py` | Stone axe, stone pickaxe (grip at origin, haft +Y, edge +Z), drop_wood (log length with sawn ends), drop_stone → `assets/source_models/tools/`. The hero has a `chop` action (0.8 s, blow at 0.5) |
| `FollowCamera3D` | `scripts/camera3d/follow_camera_3d.gd` | Fixed yaw 0 / pitch 55°, fov 34, distance 24 (12–42, wheel), eases after the player |
| Forest viewer | `scenes/world3d/forest_viewer.tscn`, `scripts/world3d/forest_viewer.gd`, `viewer_camera.gd` | Same world with a free camera; screenshots and performance probes (see `docs/forest_3d/README.md`) |

| Brightwood copy | `scenes/main3d/main_3d_bright.tscn` (`Main3D.kit = "brightwood"`) | The same world (seed, terrain, layout, effects) dressed in the **Brightwood** kit: sunny, painterly, saturated. `ForestWorld.kit` picks the kit from `ForestWorld.KITS` (models dir + ground textures dir); empty = `-- --kit=<name>` or wildwood. Bright kit = blue sky with a procedural cloud cover, higher sun, more ambient light, light aerial haze, no volumetric fog, blue-teal pond, softer grade |
| `ForestSettlement` | `scripts/world3d/forest_settlement.gd` | For kits with buildings (`ForestScatter.extras` = the kit has `hut`; both kits do): two homesteads (cottage, well, wood pile, crates, hay, fence, signpost; ground levelled with `ForestTerrain.flatten()`), ruined hall on the plateau, standing-stone ring on the hill, ruins by the pond and in the forest, the **goblin encampment** (`_goblin_encampment()`: palisade ring – one row of small obstacles per section via `_put_long()` – with a gate open towards the side path, spike barricades and banners outside, two watchtowers inside the gate, the chief's long hut at the back, a fire pit with real flames (`ForestScatter.fire_spots` → `ForestFx`), totems, 6–8 hide tents round the fire, racks, bone piles, crates; sites `encampment`, `encampment_fire`, `encampment_tower_0|1`; a kit without the `gob_*` pieces gets a fence ring, a hut and hay), reeds and lily pads; flagstones on the path and extra flower patches only in a kit with `paving` (Brightwood). Places it built are in `ForestScatter.sites` (the viewer adds close-up shots of them). Uses its own random stream (`srng`), so the shared layout keeps its rocks and plants; trees avoid the buildings (747 vs 791) |
| Brightwood kit | `tools/blender/brightwood.py`, `brightwood_tex.py` | Built on the Wildwood generator (same families and names) with its own textures, palette, puffy broadleaf tree, chiselled rocks, plus 14 new families (fence, ruin_wall/arch/pillar, hut, well, signpost, log_pile, crates, standing_stone, paving, reeds, haystack, lilypads). → `assets/source_models/brightwood/`, `assets/textures/ground_bright/`. Sheets: `docs/brightwood/` |
| Wildwood built things | `tools/blender/wildwood_build.py` | The same 13 built families (no paving) in Wildwood's realistic look: notched log cabin with mossy thatch and fieldstone chimney, crooked split-rail fences, rough granite masonry with moss and ivy, fieldstone well, firewood stack, iron-banded barrel. Reuses the kit's bark / wood-end / granite / foliage textures plus new `planks`, `thatch`, `stone_block`; adds only these families to `assets/source_models/wildwood_3d/`. Sheet: `docs/wildwood_3d/wildwood_built.png` |

Collision: one `StaticBody3D` "Obstacles" (layer 1) with a vertical cylinder per trunk, rock,
stump, log and the campfire. Terrain has no collider: height comes from the height field.

Shaders (`assets/shaders/world3d/`): `terrain`, `foliage` (wind) / `foliage_static` (low plants:
clover, ivy, flowers, dock, mushrooms, stones, twigs – no vertex work) sharing
`foliage_common.gdshaderinc`, `surface` (bark, rock), `wind.gdshaderinc` (gentle: trunk 0.16,
flutter 0.01, grass 0.03), `water` (depth tint, refraction, screen-space reflections of the
banks and a cloudy sky where rays leave the screen, sun glint), `post`, and
`occlusion_fade.gdshaderinc`: crowns and tall rocks between the camera and the player are
dithered away (not in the shadow pass, so their shadows stay). Global shader parameter
`player_world` (project setting `shader_globals`), y < −500 = off.

Performance (Apple M1, 1600×900): ~38–43 ms GPU (~23–27 FPS). Shadows ~12–17 ms and SSAO ~7–9 ms
are the big costs; wind is negligible (static grass measured 37.7 vs 38.0 ms).

## 1. Platform & rendering

| Setting | Value | Why |
|---|---|---|
| Engine | Godot 4.8 stable | |
| Renderer | **Forward+** on desktop (main scene is the 3D world: volumetric fog, SSAO), Mobile override on mobile (`rendering_method.mobile`) | The 3D forest needs Forward+; the 2D game runs on either |
| Main scene | `scenes/main3d/main_3d.tscn` (3D world, walk only). The 2D game: `scenes/main/main.tscn` | See §0 below |
| Base resolution | 1920×1080, stretch `canvas_items`, aspect `expand` | Crisp illustrated art on any aspect ratio (incl. phones) |
| Window (desktop) | 1600×900 | Fits laptop screens |
| Texture filter | Linear | Painted art, not pixel art |
| Physics | 60 ticks/s, **physics interpolation ON** | Smooth motion on 120 Hz displays without jitter |

### Draw order
1. `Ground` (z −10) – one Polygon2D with `ground.gdshader` (procedural painted grass, dirt path, bare patches, darker forest floor).
2. `Pond` (z −8) – `pond.gdshader` on a quad + lily pads.
3. `GroundDecor` (z −5) – flat pebbles.
4. Shadows (z −1 relative) – soft ellipse under every prop and the player, so a shadow never covers a character.
5. `Entities` – **y-sorted**: trees, bushes, rocks, structures, plants, player, fire particles. Origin = ground contact point.
   Cast shadows (`CastShadow`, z −1) sit under everything here.
6. Lighting: `CanvasModulate` (slightly cool ambient) + 4 warm `PointLight2D` "sun patches".
7. `PostFX` CanvasLayer – vignette.
8. `HUD` CanvasLayer – controls hint, F3 debug readout.

## 2. Scene structure

```
Main (Node2D, scripts/main/main.gd)            scenes/main/main.tscn
├─ PlayerInput (InputRouter)
│  └─ Keyboard (KeyboardInputProvider)
├─ Level (instance of scenes/levels/forest_clearing.tscn, scripts/world/level.gd)
│  ├─ Ground (Polygon2D + ground shader)
│  ├─ Pond (scripts/world/pond.gd)
│  │  ├─ Surface (Polygon2D + pond shader)
│  │  ├─ Body/Collision (StaticBody2D + CollisionPolygon2D, built from radii)
│  │  └─ LilyPads
│  ├─ GroundDecor
│  ├─ GroundCover (z −4): one GroundCoverLayer (MultiMesh) per grass/flower sprite
│  ├─ Entities (y_sort_enabled)
│  │  ├─ tree_oak_1_0 … (instances of scenes/world/prop.tscn)
│  │  ├─ GoblinSpawner1…3 (EnemySpawner, y-sorted) └─ Enemy …
│  │  └─ Player (added at runtime by Main)
│  ├─ SpawnPoint (Marker2D)
│  ├─ PointsOfInterest (Marker2D per named place)
│  ├─ Lighting (CanvasModulate + 3 flickering fire lights)
│  └─ WorldBoundary (created at runtime by Level)
├─ CameraRig (Camera2D, scripts/camera/camera_rig.gd)
├─ PostFX/Vignette
├─ HUD (scripts/ui/hud.gd) – health bar, Hint, Debug
└─ HitStop (added at runtime by Main)

Player (CharacterBody2D, scripts/player/player.gd)   scenes/player/player.tscn
├─ Collision (circle r=14 at the feet)
├─ Health (HealthComponent, 10 HP)
├─ Hurtbox (Area2D, layer 4 player_hurtbox)
├─ Combat (PlayerCombat, weapon = data/weapons/short_sword.tres; equip() swaps it)
├─ Visual (scripts/player/player_visual.gd, sheets = data/characters/archer_*.tres) – Shadow, CastShadow, Body
├─ Slash (SlashEffect)
├─ Inventory (Inventory, 24 slots, starts with sword, pickaxe, axe)
├─ Tools (ToolBelt: hotbar slots 1–3 → items in Inventory)
└─ PickupCollector (Area2D r=96, mask 7 pickups → Inventory)

Enemy (CharacterBody2D, scripts/enemies/enemy.gd)    scenes/enemies/enemy.tscn
├─ Collision, Shadow, CastShadow, Body
├─ Health (HealthComponent) + Hurtbox (layer 5 enemy_hurtbox)
└─ HealthBar

Prop (Node2D, scripts/world/prop.gd, @tool)           scenes/world/prop.tscn
├─ Shadow (Sprite2D, z −1)
├─ Sprite (Sprite2D, optional sway material)
├─ Body/Collision (StaticBody2D + capsule from footprint)
└─ Occlusion/Shape (Area2D – detects the player behind tall props)
```

## 3. Script responsibilities

| Script | Responsibility |
|---|---|
| `systems/input/input_provider.gd` | Abstract intent source: `get_move_vector()` (0..1 length), `consume_zoom_delta()` |
| `systems/input/keyboard_input_provider.gd` | Reads InputMap actions (WASD/arrows, wheel, +/-; gamepad stick bound too) |
| `systems/input/scripted_input_provider.gd` | Intent set from code (tests; later cutscenes/AI) |
| `systems/input/input_router.gd` | Merges child providers: strongest movement wins, zoom summed |
| `scripts/player/player.gd` | Movement: acceleration, deceleration, turn boost, `move_and_slide`, 8-way `facing` + `facing_changed` signal |
| `scripts/player/player_visual.gd` | Plays 8-direction sheets from a `CharacterSheets` set (`set_sheets()` on tool change); walk frame = distance travelled; turn squash; drives the player's cast shadow |
| `scripts/player/character_sheets.gd` | Data: idle/walk/attack/dodge sheets + pivot, one set per tool held |
| `scripts/player/tool_belt.gd` | Hotbar data: items on keys 1–3, selected slot, `tool_changed`; only tools in the Inventory are selectable |
| `scripts/world/cast_shadow.gd` | Shared 2D cast shadow (flipped, slanted silhouette with flat-colour shader) |
| `scripts/world/flicker_light.gd` | Fire light flicker (campfire, brazier, lantern) |
| `tools/render/sprite_studio.gd`, `render_assets.gd` | 3D→2D sprite rendering, catalog of models, character sheets |
| `scripts/camera/camera_rig.gd` | Exponential follow, look-ahead, max-lag cap, world limits, smooth zoom API |
| `scripts/world/prop_definition.gd` | Data resource for a prop (texture, footprint, shadow, sway, occlusion) |
| `scripts/world/prop.gd` | Builds a prop from its definition; fades out when the player is behind it |
| `scripts/world/pond.gd` | Pond quad + collision ellipse from `radii`; `ellipse_distance()` helper |
| `scripts/world/level.gd` | World bounds, invisible boundary walls, `spawn_player()` |
| `scripts/main/main.gd` | Composition root: spawns player, wires input, camera, HUD, smoke test |
| `scripts/ui/hud.gd` | Controls hint fade-out, F3 debug readout |
| `scripts/debug/smoke_test.gd` | Automated checks (`-- --autotest`) |
| `tools/art/painter.gd`, `generate_placeholder_art.gd` | Procedural "painted" placeholder sprites |
| `tools/build_world.gd` | Writes `data/props/*.tres` and lays out the test level |
| `scripts/world/ground_cover_layer.gd` | Grass/flowers as one MultiMesh per sprite; level stores only positions + scales |
| `scripts/combat/health_component.gd` | HP, invulnerability; signals `health_changed`, `damaged`, `died` |
| `scripts/combat/hurtbox.gd` | Hittable area; forwards `HitInfo` to a HealthComponent |
| `scripts/combat/melee_query.gd` | Static shape query: hurtboxes within reach and arc |
| `scripts/combat/player_combat.gd` | Attack (windup/active/recovery) + dodge (dash, i-frames), input buffering |
| `scripts/combat/weapon_definition.gd` | Weapon data (damage, reach, arc, timings, knockback, hitstop) |
| `scripts/combat/slash_effect.gd`, `damage_number.gd`, `health_bar.gd`, `hit_stop.gd` | Hit feedback |
| `scripts/enemies/enemy_definition.gd` | Enemy data: stats, behaviour tuning, sprite sheets |
| `scripts/enemies/enemy.gd` | Non-aggressive AI: idle → wander; hit → hurt → flee; death anim + fade |
| `scripts/enemies/enemy_spawner.gd` | Keeps N enemies alive around itself, respawns after a delay |
| `scripts/items/item_definition.gd` | Item data (GDD §11.4): stable `id`, name, icon, stack size, category |
| `scripts/world/harvestable_definition.gd` | Harvest data: health, damage multiplier, drop item + min/max, leftover prop, effect |
| `scripts/world/harvestable.gd` | Harvest logic for one prop (HealthComponent + multiplier), created on the first hit |
| `scripts/world/debris_burst.gd` | One-shot chip particles on hits and breaks |
| `scripts/items/drop_spawner.gd` | Scatters N `ResourceDrop`s around a point (used by props; later enemies, chests) |
| `scripts/items/resource_drop.gd` | Item lying in the world: pop-out arc, bob, flies to a collector |
| `scripts/items/pickup_collector.gd` | Player's pickup radius; hands drops to the storage |
| `scripts/inventory/inventory.gd` | The player's slot inventory: stacking up to `max_stack`, `add`/`remove`/`can_add`/`get_amount`; signals `slot_changed`, `item_added`, `item_removed`, `changed` |
| `scripts/inventory/item_stack.gd` | Contents of one slot (item + amount) |
| `scripts/ui/item_slot.gd` (+ `scenes/ui/item_slot.tscn`) | Reusable slot view: icon, count, key hint, empty / filled / selected / unavailable |
| `scripts/ui/inventory_window.gd` (+ `.tscn`) | Centered grid window, one ItemSlot per inventory slot, redraws on `slot_changed` |
| `scripts/ui/toolbar.gd` (+ `.tscn`) | Bottom-centre hotbar from the ToolBelt; click selects |
| `scripts/ui/ui_style.gd` | Shared panel / slot colours and label style |
| `scripts/ui/resource_panel.gd` | HUD rows (name, amount, icon); a row per resource type, auto-added |

## 4. Input architecture

```
Keyboard / gamepad ─► KeyboardInputProvider ─┐
(future) touch     ─► VirtualJoystickProvider ┼─► InputRouter ─► Player.input_provider
tests / AI         ─► ScriptedInputProvider ──┘                └► CameraRig.input_provider (zoom)
```
Movement code only ever sees a Vector2 of length ≤ 1, so analog sticks and a
virtual joystick give proportional speed for free. Actions: `move_left/right/up/down`,
`zoom_in/out`, `toggle_debug`, `attack` (left mouse, J, pad X), `dodge` (Space, K, pad B),
`hotbar_1..3` (keys 1–3), `inventory` (I, Tab – handled by the HUD, it's UI).
One-shot actions go through `InputProvider.consume_action(ATTACK | DODGE | hotbar_action(i))`,
so touch buttons later are just another provider. UI controls accept their clicks, so a click
on the toolbar or inventory never reaches the attack action.

## 5. Movement & camera parameters (defaults)

| Parameter | Value |
|---|---|
| Player max speed | 280 px/s |
| Acceleration / deceleration | 1900 / 2400 px/s² (≈0.15 s to full speed, ≈0.12 s to stop) |
| Turn boost | ×1.5 when reversing |
| Camera follow sharpness | 7 (exponential, frame-rate independent) |
| Look-ahead | 70 px at full speed |
| Max camera lag | 160 px |
| Zoom | 0.6–1.6, step 0.1, smoothed |

## 6. Test level – Forest Clearing

World 12800×9600 px (≈192×144 m at 67 px/m), deterministic (seed 7041) from `tools/build_world.gd`,
built from the own Wildwood kit (`tree_ww_*`, `rock_ww_*`, `ww_*` sprites; Kenney models remain only in
the camp and the ruins). Picture: `docs/map_overview.png` (`tools/render/map_overview.gd`).
Places: central clearing (6200,4900) with camp (5600,4650), open building ground east of the spawn
and a lake (7350,5350, radii 560×330); graveyard ruins (8900,2900); red-rock outcrop (9900,7400);
autumn grove (3300,7100); goblin meadow (2700,2700); 6 smaller forest glades (`CLEARINGS`, max 12
for the ground shader). Winding dirt paths from `PATH_ANCHORS` (noise-wobbled, max 64 points).
Regions (`_region()`): conifer north/east, autumn grove, wetland round the lake (willows, birches),
granite outcrop south-east, meadow, mixed woods elsewhere. Forest density = noise field × distance from
clearings, paths and lake, thick at the map edge; species come in stands (second noise field).
Then: solitary trees in clearings, young trees + bushes at forest edges and paths, undergrowth
(ferns, bushes, saplings) grouped round trunks, deadwood (logs, stumps, branches), rock groups with
moss, stones, grass and ferns at their foot, grass/flower patches as MultiMeshes. Ground: 7 tileable
textures (`assets/textures/ground`) height-blended by two splat maps the builder bakes from the
placed objects (`forest_clearing_splat_a/b.res`: forest floor, dirt, moss, gravel / dry grass, mud,
canopy shade). Placement checks use a
spatial hash per layer (solid / tree canopy / undergrowth). Kit trees are harvestable
(`data/harvestables/tree_ww.tres`, leave kit stumps); kit rocks above a small boulder use boulder.
Goblin spawners: meadow ×7, three groups of 3. About 4,300 nodes in Entities + ~12,000 grass/flower
instances in 58 MultiMeshes; 60 FPS (vsync) on the dev Mac.

## 6b. Combat

Physics layers: 1 `world`, 2 `player`, 3 `enemies`, 4 `player_hurtbox`, 5 `enemy_hurtbox`,
6 `harvestable` (prop bodies), 7 `pickups` (resource drops).
Player body mask = world + enemies (it can't walk through goblins, except while dodging).

| Step | What happens |
|---|---|
| Attack pressed (buffered 0.18 s) | face input direction, small lunge, movement at 80 % speed |
| windup 0.07 s → strike | `MeleeQuery` circle r=84 at chest, arc 130°, mask enemy_hurtbox + harvestable → `receive_hit(HitInfo)` on each target once |
| active 0.06 s + recovery 0.12 s (whole swing 0.25 s) | recovery can be cancelled by a dodge |
| Hit landed | `PlayerCombat.attack_hit` → Main: HitStop 0.045 s (watchdog max 0.25 s) + camera shake; enemy flashes, knockback 430 px/s, damage number, health bar |
| Dodge | 0.22 s dash at 760 px/s (eased), invulnerable, passes through enemies; 0.35 s cooldown |

Goblin minion (`data/enemies/goblin_minion.tres`): 3 HP, walks 62 px/s inside its spawner radius,
flees 1.5 s after a hit, never attacks. Respawn after 18 s. The `died` signal (with `xp_reward`
on the definition) is the hook for XP and loot later.

Tests: `tools/tests/test_combat.gd` (isolated, headless) and the combat part of the smoke test.
Manual sandbox: `scenes/debug/combat_arena.tscn` (run with F6 in the editor).
Markers in `Level/PointsOfInterest` name these places (used by the smoke-test tour).

## 6c. Resource gathering

Three separate parts: **harvestable object** (Prop + HarvestableDefinition) → **drop**
(`DropSpawner` / `ResourceDrop`) → **storage** (the player's `Inventory`, see 6d).

Shared damage interface: anything with `receive_hit(hit: HitInfo) -> bool`. `MeleeQuery` returns
enemy `Hurtbox`es (reach + arc) and the owners of `harvestable` bodies touching a circle in front of
the swing (r = 0.55 × reach, centred 0.5 × reach ahead), each once per swing.

| Data | Health | Drops | Leaves |
|---|---|---|---|
| `data/harvestables/tree.tres` | 5 | 2–4 wood | stump (`stump_1/2/big`) |
| `data/harvestables/tree_autumn.tres` | 5 | 2–4 wood | `stump_autumn` |
| `data/harvestables/rock.tres` | 8 | 2–3 stone | nothing |
| `data/harvestables/boulder.tres` (boulders, slabs) | 12 | 4–6 stone | nothing |

`PropDefinition.harvest` links a prop to one of these; `build_world.gd` sets it for every `tree` and
`rock` prop. Props stay cheap: `Harvestable` (and its HealthComponent) is created on the first hit.
On hit: white flash + shake + chips. On break: a copy of the sprite topples (trees) or squashes
(rocks), chips, drops scatter around (biased away from the player), then the prop becomes its
leftover (`definition` swapped) or is freed. `Prop.harvested(prop, harvest)` is emitted.

Drops pop out in a 0.45 s arc, can be picked up 0.25 s after landing, and fly to the player's
`PickupCollector` (radius 96, mask pickups) → `Inventory.add()` → `ResourcePanel` + inventory
window update. A drop that doesn't fit is not attracted (or falls back if the inventory filled up
while it flew). `respawn_time` exists in the data but is not implemented yet.

Each hit carries its `WeaponDefinition` (`HitInfo.weapon`); a harvestable takes
`weapon.damage_against(kind)` (`harvest_damage[kind]`, else `damage`) × `damage_multiplier`.

Tests: `tools/tests/test_harvest.gd` (isolated) and the harvest part of the smoke test (every tree
and rock on the map harvestable, chop a real tree, mine a real rock, collect, HUD values).

## 6d. Inventory & tools

```
ItemDefinition (data/items) ──weapon──► WeaponDefinition (data/weapons) ──character_sheets──► CharacterSheets (data/characters)
Inventory (player) ◄── PickupCollector         ToolBelt.slots ──refs──► items in Inventory
   │ slot_changed / changed                      │ tool_changed
   ▼                                             ▼
InventoryWindow, ResourcePanel, Toolbar      Player → PlayerCombat.equip(weapon) → weapon_changed → PlayerVisual.set_sheets
```

| Tool | Swing | vs enemies | vs tree (5 HP) | vs rock (8 HP) / boulder (12) |
|---|---|---|---|---|
| Short Sword | 0.25 s, arc 130°, reach 84, knockback 430 | 1 (goblin: 3 hits) | 1 → 5 hits | 1 → 8 / 12 hits |
| Stone Axe | 0.32 s, arc 100°, reach 80, knockback 260 | 1 | 3 → 2 hits | 1 → 8 / 12 hits |
| Stone Pickaxe | 0.32 s, arc 100°, reach 80, knockback 260 | 1 | 1 → 5 hits | 3 → 3 / 4 hits |

Stacks: wood and stone 50 per slot; tools 1. Inventory 24 slots (`slot_count`), 6 columns.
The world keeps running while the inventory is open (survival – no safe pause); the window eats
mouse clicks, so the player can't swing while it's open, and the toolbar hides.
Switching tools mid-swing finishes the swing with the old tool.

Tests: `tools/tests/test_inventory.gd` (stacking, limits, tool belt, tool damage, full-inventory
pickup) and the smoke test (keys 1/3, toolbar click without attacking, axe/pickaxe harvesting,
I/Tab window and its contents).

## 6e. Crafting & building

```
Player ─ Interactor (Area2D, mask 9) ── E ──► Interactable (layer 9) ── used ──► CraftingStation / door BuildPiece
                                    └─ interacted ─► Hud ─► CraftingWindow.open(station, inventory)
CraftingWindow ─► Crafting.can_craft / missing / craft(recipe, inventory)   (all-or-nothing, rollback)
RecipeDefinition (data/recipes): ingredients: [ItemAmount] → result ItemDefinition (data/items, category "building")
ItemDefinition.build_piece ─► BuildPieceDefinition (data/building): placement, art_id, collision, …
Hammer item (opens_building_mode) ─ ToolBelt ─► Player._on_tool_changed ─► Builder.set_active + combat.attacks_enabled=false
Builder (player child): pointer (InputProvider.get_pointer_world_position) ─► BuildingGrid.snap ─► validate ─► ghost BuildPiece
        click (ATTACK) ─► BuildingGrid.place ─► inventory.remove(item, 1) ─► signals feedback / placed / selection_changed
BuildPanel (HUD) listens to Builder + Inventory.
```

- **Grid:** `BuildingGrid` (created by `Level` as `Entities/Buildings`, y-sorted). Cell = one
  1.3-unit tile projected by the art camera: 182 × 135.25 px (from the render manifest). Cells
  hold a `ground` (floor or stairs) and a `roof` slot; edges `Vector3i(x, y, 0|1)` (vertical line
  left of cell x / horizontal line above cell y) hold `wall` and `door`.
- **Rotation** 0 E, 1 N, 2 W, 3 S. Edge pieces: even rotation = vertical edge, odd = horizontal,
  the mouse picks the nearest grid line; the rotation also picks which side's sprite is used.
  Stairs climb towards their rotation.
- **Rules** (per `Placement`, so stone/fence variants reuse them): FLOOR free cell; WALL edge with
  a floor on either side; DOOR edge whose wall `accepts_door`; ROOF floored cell with a wall on one
  of its edges or a roofed neighbour; STAIRS free cell whose facing neighbour has a floor and no
  solid wall between. Plus: in range (560 px from the player to the cell), inside the level bounds,
  physics query of the footprint (floors/stairs: world props only; walls/doors: also player and
  enemies; other building pieces are ignored – group `building`).
- **Pieces:** one scene `scenes/building/build_piece.tscn` for every piece and for the ghost
  (no collision, green / red tint), so the preview matches exactly. Sprites + pivots + offsets
  come from `assets/sprites/building/manifest.json` (`BuildArt`), rendered in 4 rotations by
  `render_assets.gd -- --building`. Collision: walls 16 px thick along the edge; doorway walls two
  side pieces leaving a 40 % opening; door panel fills it when closed (E toggles, sprite
  `door_wood_open`); floors, stairs and roofs walkable. Walls/doors/roofs fade when the player is
  behind/under them. Floors z −3, stairs z −2, walls y-sort, roofs y-sort at their cell's south edge.
- **Ghost / feedback:** ghost sprite in its own colours (z 60) + `GridOverlay` (z 59): grid lines,
  pulsing footprint (cell or edge) green/red, reason text when invalid. New pieces flash + dust.
  Floors/stairs hide walk-through decor (`footprint == 0`, not harvestable) on their cell.
- **Pick up:** `BuildingGrid.piece_at()` = topmost piece whose sprite has an opaque pixel under the
  cursor (`BuildArt.is_opaque_at`, ±6 px so plank gaps count); hovered piece is tinted.
  `removal_blocker()` refuses when something rests on it; `remove()` frees it and restores decor;
  `Builder.try_pick_up()` adds `piece.source_item` back to the inventory.
- **Input:** `interact` E, `build_rotate` R, `build_next` Q, `build_pickup` RMB, `cancel` Esc (first Esc deselects the
  piece, second leaves building mode back to the previous tool), place = attack (LMB). Debug
  builds: F9 gives 100 wood + 40 stone (`debug_give_resources`).
- **Crafting UI:** recipe list left (icons, dimmed when you can't afford), details right
  (icon, description, materials with "you have N" green/red, missing line, result, Craft). Craft is
  disabled without materials or inventory room. Closes on E, Esc, ✕, or walking > 190 px away.

| Piece | Wood | Placement |
|---|---|---|
| Wooden Floor | 10 | cell |
| Wooden Wall / Wall with Door Opening / Wall with Window | 10 | floor edge |
| Wooden Door | 8 | into a door opening |
| Wooden Roof | 12 | above floor next to wall/roof |
| Wooden Stairs | 12 | free cell leading onto a floor |

Tests: `tools/tests/test_building.gd` (recipes, crafting + rollback, every grid rule, obstacles,
collision, door, Builder consume/no-consume, ghost colours) and the smoke test (walk to the table,
E, craft by clicking Craft, close via E/Esc/walking away, key 4, click a piece, build a house with
scripted mouse + clicks, invalid placement, R, door E, Esc out).

## 7. Art pipeline

```
assets/source_models/<kit>/*.glb  ──tools/render/render_assets.gd──►  assets/sprites/env/<id>.png
                                                                      assets/sprites/env/manifest.json
                                  ──--character=<id> (CHARACTERS)───►  assets/sprites/characters/<id>_<anim>.png + <id>.json
manifest.json ──tools/build_world.gd──► data/props/<id>.tres (PropDefinition) ──► scenes/levels/forest_clearing.tscn
```
One orthographic camera for everything: 48° pitch, 140 px per unit, per-kit scale (`KIT_SCALE`) so the
packs agree. Key light from the camera side upper-left. Character sheets: rows = 8 directions
(0 = right, clockwise in 45° steps), columns = frames; height normalised per character (archer 118 px,
goblin 92 px). A weapon model can be attached to a bone (archer: sword on `arm-right`);
`--preview` writes a quick strip to user:// for tuning.
