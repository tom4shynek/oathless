# OATHLESS – Technical Specification

_Last updated: Sprint 01.5 – Visual upgrade_

## 1. Platform & rendering

| Setting | Value | Why |
|---|---|---|
| Engine | Godot 4.8 stable | |
| Renderer | Mobile (Metal on macOS/iOS, Vulkan elsewhere) | Same renderer on PC and iOS; full 2D lights/shaders support |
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
│  ├─ Entities (y_sort_enabled)
│  │  ├─ tree_01_0 … (instances of scenes/world/prop.tscn)
│  │  └─ Player (added at runtime by Main)
│  ├─ SpawnPoint (Marker2D)
│  ├─ Lighting (CanvasModulate + PointLight2D ×4)
│  └─ WorldBoundary (created at runtime by Level)
├─ CameraRig (Camera2D, scripts/camera/camera_rig.gd)
├─ PostFX/Vignette
└─ HUD (scripts/ui/hud.gd) – Hint, Debug

Player (CharacterBody2D, scripts/player/player.gd)   scenes/player/player.tscn
├─ Collision (circle r=13 at the feet)
└─ Visual (scripts/player/player_visual.gd)
   ├─ Shadow, FootLeft, FootRight, Body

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
| `scripts/player/player_visual.gd` | Plays 8-direction idle/walk sheets; walk frame = distance travelled; turn squash; drives the player's cast shadow |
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

## 4. Input architecture

```
Keyboard / gamepad ─► KeyboardInputProvider ─┐
(future) touch     ─► VirtualJoystickProvider ┼─► InputRouter ─► Player.input_provider
tests / AI         ─► ScriptedInputProvider ──┘                └► CameraRig.input_provider (zoom)
```
Movement code only ever sees a Vector2 of length ≤ 1, so analog sticks and a
virtual joystick give proportional speed for free. Actions: `move_left/right/up/down`,
`zoom_in/out`, `toggle_debug`.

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

World 4800×3600 px, deterministic (seed 7041) from `tools/build_world.gd`.
Zones: central clearing (2300,1850) with camp (1800,1650) and pond (2850,2050, radii 300×180);
graveyard ruins (3550,950); rocky outcrop (3950,2950); autumn grove (950,2850); pine woods in the
north. A dirt path (polyline) runs from the south edge through the camp to the ruins.
Markers in `Level/PointsOfInterest` name these places (used by the smoke-test tour).

## 7. Art pipeline

```
assets/source_models/<kit>/*.glb  ──tools/render/render_assets.gd──►  assets/sprites/env/<id>.png
                                                                      assets/sprites/env/manifest.json
                                  ──--character=kit/model──────────►  assets/sprites/characters/*_{idle,walk,sprint}.png + .json
manifest.json ──tools/build_world.gd──► data/props/<id>.tres (PropDefinition) ──► scenes/levels/forest_clearing.tscn
```
One orthographic camera for everything: 48° pitch, 140 px per unit, per-kit scale (`KIT_SCALE`) so the
packs agree. Key light from the camera side upper-left. Character sheets: rows = 8 directions
(0 = right, clockwise in 45° steps), columns = frames; height normalised to 118 px.
