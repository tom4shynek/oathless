# OATHLESS – Development Log

## Sprint 01.5 – Visual upgrade (2026-12-14)

### What changed
- **Art pipeline 3D → 2D**: `tools/render/` is an offscreen "photo studio" in Godot. It renders the
  Kenney CC0 models (copied subset in `assets/source_models/`) with one fixed camera (orthographic,
  48° pitch, 140 px/unit) and light rig into sprites plus `assets/sprites/env/manifest.json`
  (ground-contact pivot, footprint, height). 119 sprites from 6 kits.
- **Player**: the Mini Forest archer, pre-rendered in **8 directions** with idle (8 frames) and
  walk (10 frames); sprint sheet is rendered too, not used yet. Walk frames advance with distance
  travelled (no foot sliding). Old procedural doll removed.
- **2D cast shadows** for props and the player (`CastShadow` + flat-colour shader): silhouette flipped
  and slanted down-right, always under characters.
- **World doubled** to 4800×3600: central clearing with pond and a camp (tents, campfire with flickering
  light and flame particles, workbench, crates, archery targets), graveyard ruins with brazier and lantern
  (NE), autumn grove (SW), pine woods (N), rocky outcrop (SE), joined by a winding dirt path.
  ~1700 objects: 330+ trees of 16 types, ~120 bushes, rocks, stumps, logs, ~1100 grass/flowers/mushrooms.
- Ground shader supports several sunlit clearings and a polyline path; recoloured to match the models.
- `PropDefinition` gained `pivot` and `cast_shadow`. Prop data is generated from the manifest.
- Smoke test: with `--shots` it also tours `Level/PointsOfInterest` and saves an overview.

### Verified
Smoke test 19/19 after every change; screenshots of spawn, camp, pond, ruins, outcrop, grove and
overview checked by eye. 8 walk directions checked on the sheet.

### Known limitations / notes
- Style is now clean **low-poly** (Kenney), not the hand-painted target. Fine for a work-in-progress;
  final art direction is still open.
- The 3D shadow-catcher approach did not produce shadows in the Mobile renderer, hence 2D shadows.
- Rendering needs a visible window; macOS throttles background windows, use `--always-on-top`.
- Rebuilding the level overwrites manual edits to `forest_clearing.tscn`.
- No performance budget measured yet with ~1700 props (smooth on an M1 in testing).

## Sprint 01 – World Foundation (2026-12-14)

### Implemented
- Godot 4.8 project, folder structure (`assets scenes scripts data systems docs tools`), launchable main scene.
- **Player**: top-down 8-directional movement, acceleration/deceleration, normalised diagonals, collision (circle at the feet), 8-way facing, procedural idle↔walk animation with down/up/side views.
- **Input abstraction**: `InputProvider` → `KeyboardInputProvider` / `ScriptedInputProvider`, merged by `InputRouter`. Gamepad left stick works through the same actions.
- **Camera**: `CameraRig` – smooth frame-rate independent follow, look-ahead, max-lag cap, world limits, wheel / +/- zoom (0.6–1.6), API ready for pinch.
- **Test environment**: forest clearing with procedural painted ground, dirt path, pond (shader water, ripples, muddy shore, lily pads, reeds), trees, bushes, rocks, log, grass, flowers, pebbles.
- **Rendering**: y-sorted entities, soft contact shadows, wind sway on foliage, trees fade when the player walks behind them, ambient + warm sun-patch lights, vignette, physics interpolation.
- **Data-driven props**: one `prop.tscn` + `PropDefinition` resources in `data/props/`.
- **Tooling**: deterministic placeholder-art generator and level builder (`tools/`), automated smoke test (`-- --autotest`), F3 debug overlay.

### Verified (actually run)
Smoke test, headless and windowed, **19/19 passed**:
gradual acceleration, max speed, normalised 45° diagonal (280 px/s, not 396), facing,
gradual deceleration and full stop, zoom in/out through the input abstraction,
pond collision (player walks to the water's edge and stops), tree fade behind / opaque in front,
y-sort order, world boundary, camera lag ≤ 160 px, player never off-screen.
Screenshots were checked by eye: painted look, correct draw order, water, lighting.
No parse or runtime errors in the output.

### Known limitations
- All art is generated placeholder art (blobby, simple character). Final art is a separate task.
- Animation is procedural (no frame animation, no AnimationTree yet).
- Camera smoothness was verified numerically at 60 FPS only; please eyeball it on a 120 Hz display.
- Tree collision is a small trunk capsule; the canopy has no collision (by design).
- The level `.tscn` is generated: re-running `tools/build_world.gd` overwrites manual edits.
- Ground shader is procedural fBm per pixel – fine on desktop; may need baking for low-end iOS.
- Textures have no mipmaps; strong zoom-out (< 0.6) could shimmer.
- No audio, UI framework, save system or gameplay systems (out of scope).

### Recommended next sprint (02 – Interaction & Gathering foundation)
1. Interaction system (interactable component, prompt UI, interact action in InputProvider).
2. Resource nodes: choppable trees, mineable rocks, pickable bushes (health, drops, respawn).
3. Item & inventory data model (`ItemDefinition` resources, inventory container, simple HUD bar).
4. Basic hit/feedback juice (shake, particles, hit flash) to define the game feel.
5. Optional in parallel: replace placeholder art for the player (frame animation via AnimationTree), virtual joystick provider for iOS.
