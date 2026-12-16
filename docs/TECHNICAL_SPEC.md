# OATHLESS – Technical Specification

_Last updated: the living world – 672 m, ten places, 16 animated creatures, gathering_

OATHLESS is a survival RPG in a 3D forest (Godot 4.8, Forward+). One main scene,
`scenes/main/main_3d.tscn`: the Wildwood world (672 × 672 m, built at start from a seed),
the hero, gathering (axe, pickaxe, by hand), combat (sword, storm wand), wildlife and monsters,
goblin camps and the encampment, ten named places, minimap and the full map on M. The earlier 2D version of the game and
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
| `Main3D` | `scenes/main/main_3d.tscn`, `scripts/main/main_3d.gd` | Composition root: render settings, `ForestWorld`, `PlayerInput` (InputRouter + Keyboard), `Player3D`, `FollowCamera3D`, hint label. `-- --shots=/abs/dir` hands over to `Showcase` (`scripts/main/showcase.gd`): pictures of walking, gathering, a fight, every place, wild bands, maps (`--only=places,maps`; `perf` prints frame costs) |
| `ForestWorld` | `scripts/world/forest_world.gd` | Builds the 672 × 672 m forest at start (seeded): terrain mesh, pond, chunked MultiMesh forest, collision, sun/sky/fog/SSAO/glow, effects, colour grade. Queries: `height_at()`, `is_walkable()` (map edge, pond, slope > `max_walk_slope`), `spawn_point()`. `apply_render_settings()` = FXAA, 2048 shadow atlas, cheap SSAO/fog |
| `ForestTerrain` | `scripts/world/forest_terrain.gd` | Height field (plateau + cliff, hill, pond hollow, clearing, paths), normals/slope, splat maps. Also the fixed `MEADOWS` (13) + `GLADES` (34) random glades (`openings`, `opening_mask()`: gentler ground, no forest, golden grass drifts), the levelled goblin encampment (`ENCAMP_C`/`ENCAMP_R`, `encamp_mask()`, `encamp_gate()`) and side paths (`WorldPlaces.PATHS`), the levelled places and ponds of `WorldPlaces`. `path_dist()` and `opening_mask()` read grids baked once (`_bake_fields`) – the scatter asks them ~10⁶ times |
| `ForestScatter` | `scripts/world/forest_scatter.gd` | Places the Wildwood kit by forest rules; `trees`, `obstacles` (x, z, radius), `glow_spots`; draws 32 m chunks of MultiMeshes |
| `ForestFx` | `scripts/world/forest_fx.gd` | Campfire, glowing mushrooms, fireflies, leaves, dust, ground mist |
| `Player3D` | `scenes/player/player_3d.tscn`, `scripts/player/player_3d.gd` | CharacterBody3D (capsule, layer 2, mask 1), the hero model `assets/source_models/hero/wanderer.gltf` (from `tools/blender/hero_sculpt.py`; clothes are separate meshes: hooded wool cloak, linen tunic, boots; 19 bones, ~19k tris). Runs (a stick only tipped = walks). The legs turn where he moves, the body where he aims (`face()`, held 0.45 s after a swing; the back twists up to 66°, beyond ~110° he runs backwards). Dodge roll (`roll()`, `InputProvider.DODGE`): 0.62 s, 4.3 m, untouchable 0.03–0.46 s (`evaded`), 0.45 s rest, a press waits 0.22 s, breaks off swings and picking. Moves by `InputProvider.get_move_vector()` (up = north, `view_yaw` turns it), `max_speed` 5 m/s, height from the terrain, stops where `is_walkable()` is false (per axis, so it slides along edges). Sets the global shader parameter `player_world` |
| Hero animation | `scripts/player/hero_animator.gd`, `step_fx_3d.gd`, `tools/blender/hero_moves.py` | `HeroAnimator` mixes the clips bone by bone each drawn frame: one stride phase moved on by the distance covered (`STRIDE`, same numbers as in `hero_moves.py`, so feet don't slide), weights for idle / walk / run / run_back; an action on the upper body while he goes, on the whole body when he stands (`Part.WHOLE`: roll, fall, picking); twist of the back; lean into pushes and turns; every change melts from the current pose. `stepped` → dust (`StepFx3D`) |
| Hero generator | `tools/blender/hero.py` | Lofted body and clothes, numpy textures + normal maps (in `hero/textures`, embedded in the GLB), distance-to-bone skinning, keyframed idle (3 s) and walk (0.72 s) actions. Faces Blender −Y = Godot +Z. Check renders: `docs/hero/` |
| Gathering (3D) | `scripts/world/forest_harvest.gd` (`ForestHarvest`, `world.harvest`), `scripts/player/gatherer_3d.gd`, `scripts/items/resource_drop_3d.gd`, `pickup_collector_3d.gd` | `ForestScatter` records trees and free-standing rocks it places (`harvest_refs`: model, chunk, MultiMesh index, obstacle) and the chunk nodes. `ForestHarvest` turns them into targets with health from the `HarvestableDefinition`s whose `families_3d` name the family (`data/harvestables/forest_tree|rock|boulder.tres`); `find_target()` (reach to the edge + arc), `hit()` (tool damage by `kind`, chips, shake). At 0 hp the instance is hidden in its MultiMesh and a stand-in falls (trees: topple away from the player, bounce, sink after 2 s; a stump from the kit stays and the collision shrinks to it) or crumbles (rocks: collision off); the drop item spills as `ResourceDrop3D` (hovering, glinting `drop_model_3d`, group `drops_3d`). `Gatherer3D` on the player: hotbar keys → `ToolBelt.select`, attack → swing: turns to the nearest target, `Player3D.play_action("chop", swing_time_3d)`, blow at `hit_at_3d`, a press waits up to 0.45 s for its turn, a held action swings on, two cuts in a row alternate `slash` / `slash_back` with a small step in, `move_multiplier` = his speed meanwhile; `SwingArc3D` draws the streak behind the blade. The tool shows in the right hand (`Player3D.hold()` → BoneAttachment3D on `hand.R`, `Player3D.grip`). `PickupCollector3D` pulls drops within 2.4 m into the `Inventory`. Player scene: `Inventory` (starts with stone axe + pickaxe), `Tools` (slots 1 axe, 2 pickaxe), `Gatherer`, `Pickup`. HUD: `Toolbar` + `ResourcePanel` (wood, stone) |
| Places | `scripts/world/world_places.gd`, `location_layouts.gd`, `forest_locations.gd`, `tools/world/bake_footprints.gd` | `WorldPlaces`: the ten named places (centre, radius, map icon), ponds, named woods, paths. `LocationLayouts`: the objects, lamps and inhabitants of each place. `ForestLocations` builds them; big objects block by circles baked into `wildwood/footprints.json` (bake again after changing those models) |
| Finds in the woods | `scripts/world/wild_site_layouts.gd`, `forest_wild_sites.gd` | `WildSiteLayouts.SITES`: the kinds of small places (count, radius, where, ground, objects, lamps, fires, bands, chests). `ForestWildSites` finds room for them (own random stream, biggest first) and fills `ForestScatter.wild_sites`; `WildSpawns3D`, `EnemyCamps3D`, `WorldChests3D`, `ExperienceRewards` (sets `found`) and `MapView` read that list |
| Picking by hand | `scripts/player/forager_3d.gd`, `scripts/ui/forage_prompt.gd` | `Forager3D` keeps the nearest plant or loose thing (`HarvestableDefinition.by_hand()`) as `offer`, the interact action (E) picks it with `ForestHarvest.gather()`. Tools never hit plants. Ores are `rock` harvestables for the pickaxe with lucky finds in `extra_drops` |
| Enemies (3D) | `scripts/enemies/enemy_3d.gd`, `enemy_attacks_3d.gd`, `enemy_marks_3d.gd`, `fireball_3d.gd`, `ground_strike_3d.gd`, `enemy_definition.gd` (`data/enemies/`) | Through `HealthComponent` + `HitInfo` + `receive_hit()`. `Enemy3D` states: idle (with a pastime: graze, howl) → wander → chase → attack → hurt → return / flee → dead. `temper`: aggressive, neutral (fights when hurt), skittish (runs when hurt), timid (runs when approached); the band reacts together. `EnemyAttacks3D` does the blow, the projectile (`Fireball3D.style`: fire, crystal, venom, web, knife) or the second attack (`special`: bolt, roots, shock = `GroundStrike3D` with a warning ring, howl). Clip speed follows ground speed (`walk_anim_speed_3d`, `run_anim_speed_3d`). Four-legged ones lean with the slope (`body_length_3d`). No path finding: turns from water and cliffs (`_steer`), side-steps trunks when stuck. Loot: `LootEntry` lines, each rolled on its own. `EnemyMarks3D`: health bar, elite name, target ring |
| Spawning | `scripts/enemies/enemy_bands_3d.gd` (base), `enemy_camps_3d.gd`, `wild_spawns_3d.gd`, `spawn_group.gd` (`data/spawns/`) | `EnemyBands3D`: bands, living counts, return after `respawn_time` once the player is 45 m away, sleep beyond 66 m (group `enemies_awake` = those that play). `EnemyCamps3D`: goblin camps (`members`) at settlement sites, across the pond and in the woods; the encampment's `stronghold_groups` with `stronghold_elites` (Chieftain, Shaman). `WildSpawns3D`: each `SpawnGroup` at a `place` (spots from `LocationLayouts` "beings") or in `habitats` (meadow, wood, road, water, a kind of `WorldPlaces.WOODS`) with distance limits |
| Player's fight | `scripts/player/`, `scripts/combat/status_effects.gd`, `scripts/ui/player_frame.gd`, `status_icons.gd` | `StatusEffects`: poison (a point each 0.8 s) and slowing or holding, brought by `HitInfo`. Player: `Health` (20), `receive_hit()` (0.5 s invulnerability, shove, `hurt` anim), regen +1 / 1.5 s after 8 s without damage, at 0 `die` anim and no control → main scene revives at the spawn after 3.5 s. `Gatherer3D` swings hit every `Enemy3D` in the arc (`damage_3d`, `knockback_3d`; the sword cleaves) before trying the harvest; it turns to the nearest enemy first. Ranged weapons (`WeaponDefinition.ranged_3d`, the storm wand): `TargetSelector3D` ($Targeting on the player) marks the nearest living enemy within `range_3d` (fighting ones first, peaceful animals last) while such a weapon is in hand (sticky unless another is 1.5 m closer; `Enemy3D.set_targeted`: `assets/shaders/outline_3d.gdshader` as material_overlay with the hit flash as next_pass, a gold ring at its feet, the health bar); the swing (`zap` anim) turns to it and at `hit_at_3d` fires a `LightningBolt3D` (`scripts/combat/`: steers after its target, drawn by `LightningArc`: ribbons with a white core and blue glow, forked, reshaped ~28× a second, tied to the wand's tip at first; `WandCharge3D` gathers at the tip before, `LightningHit3D` is the flash, ground wave, sparks and current over the enemy; bursts on it / layer 1 / the ground / end of range; no target = straight ahead). Hotbar: 1 sword, 2 wand, 3 axe, 4 pickaxe. HUD: `PlayerFrame` (portrait, level, bar + drain trail, red flash), coins in the `ResourcePanel` |
| `HeroOutfit` | `scripts/player/hero_outfit.gd` | Static `dress(hero, ids)` / `undress(hero)`: hangs armour meshes on the hero's skeleton and hides the clothes they cover; `hold_shield()`. Driven by `Equipment` |
| Equipment, levels, talents | `scripts/progression/`, `scripts/player/equipment.gd`, `scripts/items/equipment_definition.gd`, `equipment_set.gd`, `data/sets/`, `data/talents/` | `PlayerStats` ($Stats) adds up bonuses (`{stat: amount}`, names in `Stats`) from three givers: `Progression` (experience, level, points), `Equipment` (8 slots, sets, dresses the hero) and `TalentTree` (reads `data/talents`, row thresholds 0/3/6/9/12, `requires`, refund). Player3D, Gatherer3D, TargetSelector3D, PickupCollector3D and `ForestHarvest.bonus_yield` ask for totals. Armour: share taken away = defense / (defense + 60); fractions of small numbers become a chance (`PlayerStats.whole`). `ExperienceRewards` listens to kills, harvests and place names |
| Windows | `scripts/ui/game_window.gd`, `character_window.gd`, `talent_window.gd`, `talent_node.gd`, `tooltip_card.gd`, `hero_preview.gd`, `item_slot.gd` | `GameWindow`: CanvasLayer 20, always processing, key from `action()`/`keys()`, group `game_windows` decides the pause. `ItemSlot` drags itself as data; `CharacterWindow._on_dropped()` says what each move means |
| Crafting | `scripts/crafting/`, `scripts/ui/crafting_window.gd`, `recipe_row.gd`, `item_facts.gd`, `data/stations/`, `data/recipes/` | `StationDefinition` (model, size, light, verb), `RecipeDefinition` (stations, ingredients, result, experience). `StationYard` (run last by `ForestScatter`) clears and paints the places (`ForestScatter.stations`), `WorldStations3D` builds a `CraftingStation3D` on each. `Forager3D` offers the nearest station or well; `station_used` → `CraftingWindow.open_at()`. `Crafting` holds the rules, signal `crafted` → `ExperienceRewards`, `LootFeed`. `ItemFacts` writes what an item does for tooltips and the window |
| Treasure | `scripts/treasure/chest_definition.gd` (`data/chests/`), `treasure_chest_3d.gd`, `world_chests_3d.gd` | `WorldChests3D` places the chests and refills them; a chest is found through the group `chests_3d` by `Forager3D` (opens it) and `MapView`; signal `chest_opened` → `ExperienceRewards` |
| Title screen | `scenes/title/title.tscn`, `scripts/title/`, `assets/title/`, `assets/shaders/title/` | `TitleScreen` (first scene; `--play` and `--shots` skip it) puts together `TitleBackdrop` and `TitleMenu`, loads the world's scene on a thread and changes to it behind a `LoadingScreen`. `TitleStage` builds a small diorama from a dictionary (kit models, forest, figures, light, fog; also used by `tools/render/title_variants.gd`); `half_view` leaves out what the camera cannot see. `TitleBackdrop`: the giant bear's `idle` looped, `HeadLook` (SkeletonModifier3D) turns neck and head after the pointer or at will, breath, camera drift, `roar()`. `Fireflies3D`: a MultiMesh on slow loops with pulses, four of them real lamps. `TitleMenu.ITEMS`: Continue and Load Game need a saved journey, Continue shines as soon as there is one; signal `chosen(id)`. The 3D picture has at most 840 rows (FSR), the menu full resolution |
| Saving | `systems/save/save_games.gd`, `scripts/main/game_saver.gd`, `scripts/title/load_table.gd`, `save_row.gd`, `scripts/ui/save_mark.gd` | `SaveGames` (static): one journey = one file in `user://saves`, two lines of JSON (header for the table, state), written beside the old one and swapped in; the one before stays as `.bak` and is used when the last is damaged. `GameSaver` collects `save_state()` of every part on the main thread (2-3 ms), writes on `WorkerThreadPool`, reads the picture back from the GPU asynchronously. When: every 60 s, 2.5 s after something that matters (at most every 12 s), and at once when the window closes; not while fallen. Kept: backpack, hotbar, equipment, level, talents, places and finds, chests and their refill, what was felled, mined and picked, everything lying on the ground, dead enemies and their return, place and health. Not kept: where living enemies are, poison and other effects. `LoadTable` shows the journeys, asks before deleting |
| Pause menu | `scripts/ui/pause_menu.gd` | `PauseMenu` (a `GameWindow`, action `pause_menu`): opens only when no other window is open; emits `chosen(id)`, `main_3d.gd` saves and leaves |
| Loading | `scripts/ui/loading_screen.gd`, `assets/title/` | `LoadingScreen.step(part, words)` moves the line and lets a frame be drawn. `ForestWorld.progress` / `ForestScatter.progress` (Callables, set by `Main3D`) are awaited between the building passes and while the worker threads sow and paint; not set = the world is ready as soon as it is in the tree (tests, viewer). Signal `built`, flag `is_built`. The forest is identical either way |
| HUD | `scripts/ui/player_frame.gd`, `toolbar.gd`, `experience_bar.gd`, `menu_buttons.gd`, `loot_feed.gd`, `announcer.gd`, `boss_bar.gd`, `damage_numbers.gd`, `controls_hint.gd`, `resource_panel.gd` | Views only, wired in `Main3D._add_hud()`. Look: `UiStyle`, `WoodPanel` |
| Goblin encampment kit (Blender) | `tools/blender/goblin_camp.py` | Built on `wildwood_build.py` (same logs, thatch, granite) + three new textures in the kit's photographic style (`hide` – patched, stitched hides; `gob_cloth` – rust-red homespun; `bone`): `gob_palisade` (3), `gob_gate`, `gob_tent` (cone, ridge, dome), `gob_longhut`, `gob_tower`, `gob_totem` (2), `gob_firepit`, `gob_spikes` (2), `gob_rack` (2), `gob_banner` (2), `gob_bones` (2) → `assets/source_models/wildwood` (catalog merged); contact sheet `docs/wildwood/wildwood_goblin.png` |
| Map, minimap | `scripts/world/forest_map_data.gd`, `assets/shaders/ui/world_map.gdshader`, `scripts/ui/map_view.gd`, `minimap.gd`, `world_map.gd` | `ForestMapData` (`ForestWorld.map_data()`): height field as an RF texture, the terrain splats, a canopy texture baked at 1 px/m (R tree crowns, G buildings). The shader paints it as a map on old paper (splat washes, NW hill shading, 1.5 m contours, hatched cliffs, painted crowns with a lit rim, the pond with ripples, the palisade ring with its gate, a survey grid, grain, sepia). `MapView`: the shader in a rect (`view_center`, `view_size`, round or square) + drawn markers – player arrow, camps (red / grey when cleared, `EnemyCamps3D.alive_in()`), the encampment banner with its goblin count, homesteads, ruins, the stone ring, labels in a serif `SystemFont`. `Minimap` (HUD, top right, 70 m across, north up): wood ring with gold edges, ticks, N, the M key; caption = `ForestWorld.place_name()`; the encampment points from the rim when off the map. `WorldMap` (CanvasLayer 20, `PROCESS_MODE_ALWAYS`): M toggles (action `toggle_map`, registered in code if the project lacks it), Esc closes; pauses the game; framed sheet + legend; wheel zoom to the cursor, drag pan, Space = centre on you |
| Sword, wand, coins (Blender) | `tools/blender/combat3d.py` | `sword.glb`, `coins.glb`, `wand.glb` → `assets/source_models/gear/`; the coin and wand icons. (Its two old goblins are retired.) |
| Tools (Blender) | `tools/blender/tools3d.py` | Stone axe, stone pickaxe (grip at origin, haft +Y, edge +Z) → `assets/source_models/tools/`. The hero has a `chop` action (0.8 s, blow at 0.5) |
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
(wheel, +/−), `attack` (left mouse, J, pad X), `interact` (E, pad A), `dodge` (Space, pad B, added by `KeyboardInputProvider`), `hotbar_1..4` (keys 1–4; 5–9 and 0 are added by `KeyboardInputProvider`). One-shot actions go
through `InputProvider.consume_action(ATTACK | INTERACT | DODGE | hotbar_action(i))`, held ones through `is_action_held()`. The map registers its own
`toggle_map` (M) if the project lacks it; Esc (`ui_cancel`) closes it.

## 4. Content and art pipeline

All models and textures are procedural and original, made in Blender 5.x headless
(`tools/blender/`, ignored by Godot):

| Script | Output |
|---|---|
| `wildwood.py` (+ `wildwood_tex.py`) | The Wildwood kit: trees, bushes, plants, rocks, logs → `assets/source_models/wildwood/` (+ `catalog.json`), ground textures → `assets/textures/ground/` |
| `wildwood_build.py` | Huts, well, fences, ruins, yard props → same folder |
| `goblin_camp.py` | The goblin encampment pieces → same folder |
| `tools3d.py` | Stone axe, pickaxe → `assets/source_models/tools/` |
| `hero.py` | The first hero → `hero/hero.glb` (no longer in the game); its skeleton, animations and texture helpers are used by the newer generators |
| `hero_sculpt.py` | The hero, clothes as separate meshes → `assets/source_models/hero/wanderer.gltf` |
| `combat3d.py` | Sword, wand, coins → `gear/`; coin and wand icons → `assets/icons/` |
| `creatures.py` (+ `sculpt.py`) | 12 animals and enemies, detailed and unrigged → `tools/blender/creatures.blend`, pictures → `docs/creatures/` |
| `creatures_game.py` | The same 12, light and baked → `creatures/<id>.gltf`, then rigged by the next script |
| `creatures_rig.py` | Skeleton, weights and clips for all 16 → into `creatures/<id>.gltf` + `<id>_rig.bin` (plain Python + numpy, no Blender scene; `only=wolf,bear`) |
| `resources3d.py` | 7 minerals, 12 plants (3 variants each) → `wildwood/` |
| `items3d.py` | The 30 raw materials as they lie on the ground → `items/<item id>.gltf`; icons from them: `tools/render/item_icons.gd` |
| `treasure3d.py` | 4 chests (`Body` + hinged `Lid`) → `chests/`, 7 finds and 5 processed materials → `items/` |
| `provisions3d.py` | Potions, meals, bandage, water, spirit essence, bear claw → `items/` |
| `arms3d.py`, `armor3d.py` | Weapons → `weapons/`, armour sets on the hero's bones → `armor/` |
| `locations.py` | Object sets of the small locations: `wolf_*`, `anc_*`, `cave_*`, `shrine_*` (64 models) → the wildwood kit; assembled in `tools/render/location_sheet.gd` |
| `forest_finds.py` | Things to find in the woods: `rune_*`, `old_*`, `camp_*`, `giant_*` (71 models) → the wildwood kit |
| `forest_finds2.py` | The second set: `lore_*` (the old people), `folk_*` (left behind), `war_*`, `hex_*` (witches), `dell_*` (wonders of the forest), 71 models → the wildwood kit |
| `elites.py` | The 4 elite enemies, from the parts of `creatures.py`, baked by `creatures_game.py` → `creatures/` |
| `stations3d.py` | The 8 crafting stations → `stations/<station id>.gltf`; argument `textures` repaints `timber` and `suede` |

`ForestScatter` discovers families from the kit's `catalog.json` by name (`<family>_<nn>`), so a
new family is a new model in the kit plus a rule where it grows. Contact sheets of the kit:
`tools/render/kit_sheet_3d.gd` → `docs/wildwood/`.
