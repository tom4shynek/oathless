# OATHLESS – notes for Claude / AI collaborators

Premium-feeling 2D top-down survival RPG (open world, base building, crafting,
action RPG combat, progression, gathering). Modern **hand-painted illustration**
look – never pixel art. PC first, iOS later.

- Engine: **Godot 4.8**, typed GDScript, Mobile renderer (Metal on macOS/iOS).
- Godot binary on this machine: `/Applications/Godot.app/Contents/MacOS/Godot`
- Read `docs/TECHNICAL_SPEC.md` (architecture) and `docs/DEVELOPMENT_LOG.md`
  (what was done, known issues) before changing anything.

## Commands (run from the project folder)

```bash
# Open the editor
/Applications/Godot.app/Contents/MacOS/Godot --path . -e
# Play
/Applications/Godot.app/Contents/MacOS/Godot --path .
# Re-import after adding/changing assets (also refreshes class_name cache)
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . --import
# Automated smoke test (exit code 0 = all checks passed)
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . -- --autotest
# Same, windowed, saving screenshots
/Applications/Godot.app/Contents/MacOS/Godot --path . -- --autotest --shots=/abs/dir
# Regenerate placeholder sprites (deterministic)
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . --script res://tools/art/generate_placeholder_art.gd
# Rebuild the test level – OVERWRITES manual edits to forest_clearing.tscn
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . --script res://tools/build_world.gd
```

## Folder layout

| Folder | Contents |
|---|---|
| `assets/` | Sprites (`sprites/characters|props|decor|fx`) and shaders (`shaders/`, shared code in `shaders/include/`) |
| `scenes/` | `.tscn` files: `main/`, `player/`, `world/` (reusable pieces), `levels/` |
| `scripts/` | Behaviour attached to scenes: `main/`, `player/`, `camera/`, `world/`, `ui/`, `debug/` |
| `systems/` | Cross-cutting game systems independent of any scene (today: `input/`) |
| `data/` | Content as resources (`props/*.tres` = PropDefinition) |
| `tools/` | Editor/CLI-only scripts (art generator, level builder). Not used at runtime |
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
- Sprite convention: ground contact point at `(width/2, height-8)` → `base_margin = 8`.
- Physics layers: 1 `world` (static obstacles), 2 `player`.
- Keep the smoke test green; extend it when adding systems it can check.
- Do not implement systems outside the current sprint's scope.
- Update `docs/DEVELOPMENT_LOG.md` at the end of every sprint.
