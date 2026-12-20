class_name MapLook
extends RefCounted
## How the maps look: the painted ground's colours and touches (world_map.gdshader's
## uniforms), how the marks are drawn (`icons`), when the small things show (`minor_at`,
## `finds_at`) and the label inks. `LOOKS` are the choices; `apply()` puts one on a MapView.

## Icon kinds: seal = a coloured disc with a pale sign (the first look), glyph = an ink sign on a
## paper halo, pin = a dark map pin with a pale sign, light = a pale sign on a dark halo (night maps).
const LOOKS: Dictionary = {
	"painted": {
		"name": "Painted (as it was)",
		"icons": "seal", "minor_at": 99999.0, "finds_at": 99999.0, "small_names_at": 288.0, "legend": "full",
		"shader": {},
	},
	"painted_tidy": {
		"name": "Painted, small things only when zoomed in",
		"icons": "seal", "minor_at": 620.0, "finds_at": 300.0, "small_names_at": 260.0, "legend": "full", "tidy": true,
		"shader": {},
	},
	"painted_calm": {
		"name": "Painted, calmer",
		"icons": "glyph", "minor_at": 620.0, "finds_at": 300.0, "small_names_at": 260.0, "legend": "short", "tidy": true,
		"shader": {"grid_amt": 0.0, "contour_amt": 0.55, "shade": 0.26},
	},
	"parchment": {
		"name": "Old parchment",
		"icons": "glyph", "minor_at": 620.0, "finds_at": 300.0, "small_names_at": 260.0, "legend": "short", "tidy": true,
		"ink": Color(0.24, 0.16, 0.09), "halo": Color(0.9, 0.84, 0.7, 0.8), "danger": Color(0.55, 0.12, 0.06),
		"label": Color(0.24, 0.16, 0.09), "label_place": Color(0.42, 0.12, 0.05), "brook": Color(0.3, 0.33, 0.3, 0.9),
		"shader": {"paper": Color(0.89, 0.83, 0.69), "ink": Color(0.27, 0.19, 0.11),
			"c_grass": Color(0.84, 0.79, 0.64), "c_meadow": Color(0.88, 0.82, 0.64), "c_floor": Color(0.8, 0.75, 0.6),
			"c_moss": Color(0.82, 0.78, 0.62), "c_rock": Color(0.78, 0.74, 0.65), "c_mud": Color(0.72, 0.64, 0.5),
			"c_path": Color(0.66, 0.52, 0.36), "c_water": Color(0.72, 0.74, 0.66), "c_deep": Color(0.56, 0.6, 0.55),
			"c_leaf": Color(0.42, 0.4, 0.28), "c_leaf2": Color(0.48, 0.45, 0.3), "c_leaf_lit": Color(0.66, 0.62, 0.45),
			"c_roof": Color(0.52, 0.36, 0.24), "tree_mode": 1, "tree_amt": 0.9, "sign_px": 20.0, "sign_density": 0.75, "contour_amt": 0.35, "grid_amt": 0.0,
			"shade": 0.2, "sepia": 0.0, "saturation": 0.75, "grain_amt": 0.2, "vignette": 0.3, "veins": 0.25, "cliff_amt": 0.6},
		"mist": [Color(0.62, 0.57, 0.47), Color(0.9, 0.85, 0.72)],
	},
	"watercolour": {
		"name": "Soft watercolour",
		"icons": "pin", "minor_at": 620.0, "finds_at": 260.0, "small_names_at": 240.0, "legend": "short", "tidy": true,
		"ink": Color(0.2, 0.22, 0.2), "halo": Color(0.96, 0.95, 0.9, 0.85), "danger": Color(0.6, 0.2, 0.14),
		"label": Color(0.2, 0.24, 0.22), "label_place": Color(0.22, 0.2, 0.18), "brook": Color(0.38, 0.55, 0.62, 0.9),
		"shader": {"paper": Color(0.95, 0.93, 0.87), "ink": Color(0.3, 0.33, 0.3),
			"c_grass": Color(0.8, 0.84, 0.68), "c_meadow": Color(0.91, 0.88, 0.7), "c_floor": Color(0.7, 0.76, 0.6),
			"c_moss": Color(0.74, 0.8, 0.62), "c_rock": Color(0.82, 0.81, 0.76), "c_mud": Color(0.74, 0.69, 0.58),
			"c_path": Color(0.86, 0.76, 0.6), "c_water": Color(0.66, 0.8, 0.84), "c_deep": Color(0.48, 0.66, 0.74),
			"c_leaf": Color(0.42, 0.55, 0.42), "c_leaf2": Color(0.5, 0.62, 0.46), "c_leaf_lit": Color(0.62, 0.72, 0.52),
			"c_roof": Color(0.7, 0.5, 0.4), "tree_mode": 2, "tree_amt": 0.75, "contour_amt": 0.0, "grid_amt": 0.0,
			"shade": 0.22, "sepia": 0.0, "saturation": 0.9, "grain_amt": 0.1, "vignette": 0.12, "veins": 0.3, "cliff_amt": 0.4},
		"mist": [Color(0.78, 0.8, 0.78), Color(0.97, 0.97, 0.94)],
	},
	"night": {
		"name": "Night slate",
		"icons": "light", "minor_at": 620.0, "finds_at": 300.0, "small_names_at": 260.0, "legend": "short", "tidy": true,
		"ink": Color(0.86, 0.84, 0.76), "halo": Color(0.07, 0.09, 0.1, 0.8), "danger": Color(0.92, 0.36, 0.26),
		"label": Color(0.86, 0.84, 0.76), "label_place": Color(0.97, 0.83, 0.52), "label_halo": Color(0.06, 0.08, 0.09, 0.9),
		"brook": Color(0.38, 0.55, 0.62, 0.95),
		"shader": {"paper": Color(0.11, 0.13, 0.14), "ink": Color(0.68, 0.72, 0.66),
			"c_grass": Color(0.2, 0.24, 0.22), "c_meadow": Color(0.27, 0.29, 0.25), "c_floor": Color(0.16, 0.2, 0.18),
			"c_moss": Color(0.18, 0.22, 0.19), "c_rock": Color(0.28, 0.29, 0.29), "c_mud": Color(0.2, 0.2, 0.18),
			"c_path": Color(0.42, 0.4, 0.34), "c_water": Color(0.16, 0.27, 0.32), "c_deep": Color(0.1, 0.18, 0.24),
			"c_leaf": Color(0.11, 0.16, 0.14), "c_leaf2": Color(0.13, 0.19, 0.16), "c_leaf_lit": Color(0.2, 0.27, 0.22),
			"c_roof": Color(0.48, 0.38, 0.28), "tree_mode": 0, "tree_amt": 0.95, "contour_amt": 0.35, "grid_amt": 0.0,
			"shade": 0.35, "sepia": 0.0, "saturation": 0.8, "grain_amt": 0.08, "vignette": 0.3, "veins": 0.6, "cliff_amt": 0.6},
		"mist": [Color(0.06, 0.07, 0.08), Color(0.17, 0.19, 0.2)],
	},
	"woodcut": {
		"name": "Woodcut",
		"icons": "seal_small", "minor_at": 620.0, "finds_at": 300.0, "small_names_at": 260.0, "legend": "short", "tidy": true,
		"ink": Color(0.1, 0.09, 0.07), "halo": Color(0.93, 0.89, 0.78, 0.85), "danger": Color(0.6, 0.12, 0.06),
		"label": Color(0.1, 0.09, 0.07), "label_place": Color(0.5, 0.1, 0.05), "brook": Color(0.16, 0.3, 0.34, 0.95),
		"shader": {"paper": Color(0.93, 0.89, 0.78), "ink": Color(0.1, 0.09, 0.07),
			"c_grass": Color(0.86, 0.84, 0.7), "c_meadow": Color(0.92, 0.86, 0.66), "c_floor": Color(0.8, 0.8, 0.66),
			"c_moss": Color(0.82, 0.82, 0.68), "c_rock": Color(0.76, 0.74, 0.68), "c_mud": Color(0.74, 0.68, 0.56),
			"c_path": Color(0.74, 0.6, 0.42), "c_water": Color(0.6, 0.72, 0.72), "c_deep": Color(0.36, 0.52, 0.56),
			"c_leaf": Color(0.24, 0.36, 0.24), "c_leaf2": Color(0.3, 0.42, 0.27), "c_leaf_lit": Color(0.46, 0.56, 0.36),
			"c_roof": Color(0.6, 0.3, 0.2), "tree_mode": 1, "tree_amt": 1.0, "sign_px": 24.0, "sign_density": 0.85, "contour_amt": 0.0, "grid_amt": 0.0,
			"shade": 0.0, "hatch_hills": 1.0, "sepia": 0.0, "saturation": 1.0, "grain_amt": 0.06, "vignette": 0.18, "veins": 0.5, "cliff_amt": 0.9},
		"mist": [Color(0.74, 0.71, 0.62), Color(0.95, 0.92, 0.83)],
	},
	"survey": {
		"name": "Ranger's survey",
		"icons": "dot", "minor_at": 620.0, "finds_at": 260.0, "small_names_at": 240.0, "legend": "short", "tidy": true,
		"ink": Color(0.24, 0.2, 0.15), "halo": Color(0.96, 0.95, 0.9, 0.9), "danger": Color(0.72, 0.22, 0.12),
		"label": Color(0.22, 0.2, 0.16), "label_place": Color(0.22, 0.2, 0.16), "brook": Color(0.22, 0.45, 0.6, 0.95),
		"shader": {"paper": Color(0.96, 0.95, 0.91), "ink": Color(0.55, 0.38, 0.22),
			"c_grass": Color(0.93, 0.93, 0.86), "c_meadow": Color(0.96, 0.94, 0.84), "c_floor": Color(0.9, 0.92, 0.84),
			"c_moss": Color(0.92, 0.93, 0.85), "c_rock": Color(0.86, 0.85, 0.82), "c_mud": Color(0.88, 0.85, 0.78),
			"c_path": Color(0.86, 0.7, 0.54), "c_water": Color(0.68, 0.84, 0.92), "c_deep": Color(0.5, 0.72, 0.86),
			"c_leaf": Color(0.62, 0.78, 0.6), "c_leaf2": Color(0.66, 0.8, 0.62), "c_leaf_lit": Color(0.7, 0.82, 0.64),
			"c_roof": Color(0.3, 0.28, 0.26), "tree_mode": 2, "tree_amt": 0.9, "contour_amt": 1.6, "grid_amt": 0.12,
			"shade": 0.1, "sepia": 0.0, "saturation": 1.0, "grain_amt": 0.0, "vignette": 0.0, "veins": 0.4, "cliff_amt": 0.5},
		"mist": [Color(0.84, 0.85, 0.83), Color(0.98, 0.98, 0.96)],
	},
}

## The look the maps start with.
static var current: String = "painted_tidy"
## The game's own look (the others stay for trying out).
const DEFAULT: String = "painted_tidy"


## Puts look `id` on the map: shader uniforms (the rest back to their defaults), mist, icon kind and inks.
static func apply(view: MapView, id: String) -> void:
	var look: Dictionary = LOOKS.get(id, LOOKS["painted"])
	current = id
	view.look = look
	view.reset_paint()
	var sh: Dictionary = look.get("shader", {})
	for key: String in sh:
		view.paint(key, sh[key])
	MapView.icons = look["icons"]
	MapView.ink = look.get("ink", MapView.INK)
	MapView.halo = look.get("halo", Color(0.93, 0.88, 0.74, 0.85))
	MapView.danger = look.get("danger", MapView.BLOOD)
	view.mist_colours(look.get("mist", [Color(0.42, 0.49, 0.47), Color(0.79, 0.81, 0.76)]))
