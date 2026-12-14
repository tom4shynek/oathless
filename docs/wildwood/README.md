# Wildwood – the own procedural forest kit

Original procedural assets aiming at a realistic, moody forest look (dark blue-green
woods, big mossy granite boulders, ferns, roots and stones on dirt paths – the mood of
games like V Rising, no assets copied).

- `tools/blender/wildwood_tex.py` – all textures (numpy, tileable): bark ×4, wood end,
  granite, detail, foliage atlas (4×4 cells), ground ×7 (`assets/textures/ground`).
- `tools/blender/wildwood.py` – 178 models in 29 families → `assets/source_models/wildwood`
  (glTF + shared `textures/`, `catalog.json` = model → prop category). `wildwood.blend` is the
  laid-out scene for browsing.
- Sprites: `render_assets.gd` (`tree_ww_*`, `rock_ww_*`, `ww_*`, two yaw variants each).
- Sheets here: `wildwood_trees.png`, `wildwood_undergrowth.png`, `wildwood_rocks.png`,
  `wildwood_wood.png` (`tools/render/kit_sheet.gd`).

New family = a `gen_*` function + an entry in `catalogue()`; rebuild with `only=<name>`,
re-import, render with `--only=ww_<name>`.
