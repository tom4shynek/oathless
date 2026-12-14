extends SceneTree
## Renders the Kenney source models (assets/source_models, CC0) into 2D sprites.
##
## Needs a window (uses the GPU), so do NOT pass --headless:
##   godot --path . --script res://tools/render/render_assets.gd                 # props
##   godot --path . --script res://tools/render/render_assets.gd -- --characters-preview
##   godot --path . --script res://tools/render/render_assets.gd -- --character=<id from CHARACTERS> [--preview]
##   godot --path . --script res://tools/render/render_assets.gd -- --icons   # item icons
##   godot --path . --script res://tools/render/render_assets.gd -- --building   # building pieces
##
## Output: assets/sprites/env/<id>.png and manifest.json
## (pivot = ground contact pixel, footprint, height) consumed by build_world.gd.

const Studio: GDScript = preload("res://tools/render/sprite_studio.gd")
const U: GDScript = preload("res://tools/render/model_utils.gd")
const SRC: String = "res://assets/source_models/"
const OUT: String = "res://assets/sprites/env/"
const CHAR_OUT: String = "res://assets/sprites/characters/"

## Per-kit scale so the different packs agree with each other and the player.
const KIT_SCALE: Dictionary = {
	"survival": 2.6, "mini_forest": 1.35, "platformer": 1.5, "graveyard": 1.4,
	"fantasy_town": 1.3, "mini_dungeon": 1.0,
	# Own procedural kit (tools/blender/wildwood.py), modelled in metres:
	# 0.48 -> ~67 px per metre, the archer (118 px) is ~1.75 m tall.
	"wildwood": 0.48,
}
const WW_KIT: String = "wildwood"

## [id, kit, model, scale multiplier, yaw variants, category]
## category: tree | rock | bush | plant | decor | structure | ground
const CATALOG: Array = [
	["tree_round", "survival", "tree", 1.0, [0, 120], "tree"],
	["tree_round_tall", "survival", "tree-tall", 1.0, [30, 210], "tree"],
	["tree_autumn", "survival", "tree-autumn", 1.0, [0, 200], "tree"],
	["tree_autumn_tall", "survival", "tree-autumn-tall", 1.0, [60], "tree"],
	["tree_leafy", "mini_forest", "tree", 1.0, [0, 90], "tree"],
	["tree_leafy_high", "mini_forest", "tree-high", 1.0, [0, 180], "tree"],
	["tree_oak", "platformer", "tree", 1.0, [0, 140], "tree"],
	["tree_pine", "platformer", "tree-pine", 1.0, [0, 45], "tree"],
	["tree_pine_small", "platformer", "tree-pine-small", 1.0, [0], "tree"],
	["tree_fir", "graveyard", "pine", 1.0, [0, 100], "tree"],
	["tree_fir_crooked", "graveyard", "pine-crooked", 1.0, [0], "tree"],
	["tree_fir_autumn", "graveyard", "pine-fall", 1.0, [0, 70], "tree"],
	["tree_fir_autumn_crooked", "graveyard", "pine-fall-crooked", 1.0, [60], "tree"],
	["tree_crooked", "fantasy_town", "tree-crooked", 1.0, [0], "tree"],
	["tree_crooked_high", "fantasy_town", "tree-high-crooked", 1.0, [90], "tree"],
	["tree_poplar", "fantasy_town", "tree-high-round", 1.0, [0], "tree"],
	["stump", "survival", "tree-trunk", 1.0, [0, 90], "structure"],
	["stump_autumn", "survival", "tree-autumn-trunk", 1.0, [45], "structure"],
	["stump_big", "graveyard", "trunk", 1.0, [0], "structure"],
	["stump_tall", "graveyard", "trunk-long", 1.0, [30], "structure"],
	["log", "survival", "tree-log", 0.75, [70, 110], "structure"],
	["log_small", "survival", "tree-log-small", 0.8, [20, 150], "structure"],
	["rock_a", "survival", "rock-a", 1.0, [0, 140], "rock"],
	["rock_b", "survival", "rock-b", 1.0, [0, 200], "rock"],
	["rock_c", "survival", "rock-c", 1.0, [30], "rock"],
	["rock_slab", "survival", "rock-flat", 0.7, [0], "rock"],
	["rock_slab_grass", "survival", "rock-flat-grass", 0.7, [90], "rock"],
	["rock_pillar", "mini_forest", "rocks-high", 1.0, [0, 90], "rock"],
	["rock_ledge", "mini_forest", "rocks-low", 1.0, [0], "rock"],
	["rock_pile", "graveyard", "rocks", 1.0, [0], "rock"],
	["rock_pile_tall", "graveyard", "rocks-tall", 1.0, [0, 120], "rock"],
	["boulder_large", "fantasy_town", "rock-large", 1.0, [0, 160], "rock"],
	["boulder_small", "fantasy_town", "rock-small", 1.0, [40], "rock"],
	["boulder_wide", "fantasy_town", "rock-wide", 1.0, [90], "rock"],
	["rock_cluster", "platformer", "rocks", 1.0, [0], "rock"],
	["stones", "mini_forest", "stones", 1.0, [0, 120], "decor"],
	["bush_leafy", "mini_forest", "plant", 1.7, [0, 130, 250], "bush"],
	["bush_round", "platformer", "plant", 1.35, [0, 160], "bush"],
	["grass", "platformer", "grass", 0.5, [0, 90, 200], "plant"],
	["grass_small", "survival", "grass", 0.6, [0, 120], "plant"],
	["grass_large", "survival", "grass-large", 0.5, [0, 200], "plant"],
	["flowers", "platformer", "flowers", 0.42, [0, 120], "plant"],
	["flowers_tall", "platformer", "flowers-tall", 0.5, [0, 150], "plant"],
	["sprout", "platformer", "plant", 0.6, [0], "plant"],
	["mushrooms", "platformer", "mushrooms", 0.6, [0, 100], "decor"],
	["pumpkin", "graveyard", "pumpkin", 1.0, [20], "decor"],
	["pebbles", "platformer", "stones", 1.0, [0, 90], "ground"],
	["grass_patch", "survival", "patch-grass", 1.0, [0, 60], "ground"],
	["grass_patch_large", "survival", "patch-grass-large", 1.0, [0], "ground"],
	["tent_canvas", "survival", "tent-canvas", 1.0, [-25], "structure"],
	["tent_blue", "mini_forest", "tent", 1.0, [10], "structure"],
	["campfire", "survival", "campfire-pit", 1.0, [0], "ground"],
	["campfire_stand", "survival", "campfire-stand", 1.0, [0], "decor"],
	["bedroll", "survival", "bedroll", 0.8, [70], "ground"],
	["bedroll_packed", "survival", "bedroll-packed", 0.8, [30], "decor"],
	["barrel", "survival", "barrel", 0.7, [0], "structure"],
	["crate", "survival", "box", 0.7, [15], "structure"],
	["crate_long", "survival", "box-large", 0.7, [80], "structure"],
	["chest", "survival", "chest", 0.7, [80], "structure"],
	["workbench", "survival", "workbench", 0.8, [10], "structure"],
	["signpost", "survival", "signpost", 0.85, [10], "structure"],
	["fence", "survival", "fence", 1.0, [0, 90], "structure"],
	["bucket", "survival", "bucket", 0.7, [0], "decor"],
	["firewood", "survival", "resource-wood", 0.8, [20], "decor"],
	["stone_chunk", "survival", "resource-stone", 1.0, [0], "decor"],
	["flag", "mini_forest", "flag", 1.0, [0], "structure"],
	["target", "mini_forest", "target", 1.0, [10], "structure"],
	["cart", "fantasy_town", "cart", 1.0, [60], "structure"],
	["lantern", "fantasy_town", "lantern", 1.0, [0], "structure"],
	["pot", "mini_dungeon", "pot", 1.0, [0], "structure"],
	["barrel_old", "mini_dungeon", "barrel", 1.0, [0], "structure"],
	["gravestone_broken", "graveyard", "gravestone-broken", 1.0, [0], "structure"],
	["gravestone_round", "graveyard", "gravestone-round", 1.0, [0, 15], "structure"],
	["gravestone_cross", "graveyard", "gravestone-cross", 1.0, [-10], "structure"],
	["cross_wood", "graveyard", "cross-wood", 1.0, [10], "structure"],
	["pillar_small", "graveyard", "pillar-small", 1.0, [0], "structure"],
	["pillar_large", "graveyard", "pillar-large", 1.0, [0], "structure"],
	["ruin_wall", "graveyard", "stone-wall", 1.0, [0, 90], "structure"],
	["ruin_wall_broken", "graveyard", "stone-wall-damaged", 1.0, [0, 90], "structure"],
	["ruin_wall_column", "graveyard", "stone-wall-column", 1.0, [0], "structure"],
	["fence_broken", "graveyard", "fence-damaged", 1.0, [0, 90], "structure"],
	["fire_basket", "graveyard", "fire-basket", 1.0, [0], "decor"],
	["hay_bale", "graveyard", "hay-bale", 1.0, [30], "structure"],
	["debris", "graveyard", "debris-wood", 1.0, [0], "ground"],
]

var studio: Node
var manifest: Dictionary = {}


func _initialize() -> void:
	studio = Studio.new()
	root.add_child(studio)
	_run.call_deferred()


func _run() -> void:
	await process_frame
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var character: String = ""
	for arg: String in args:
		if arg.begins_with("--character="):
			character = arg.trim_prefix("--character=")
	var only: PackedStringArray = []
	for arg: String in args:
		if arg.begins_with("--only="):
			only = arg.trim_prefix("--only=").split(",")
	if args.has("--building"):
		await _render_building()
	elif args.has("--icons"):
		await _render_icons()
	elif args.has("--characters-preview"):
		await _characters_preview(only)
	elif character != "":
		await _render_character(character, args.has("--preview"))
	else:
		await _render_props(only)
	quit()


# ------------------------------------------------------------------ props

## CATALOG entries for every model of the own Wildwood kit (tools/blender/wildwood.py),
## from its catalog.json (model -> category). Ids: trees "tree_ww_*", big rocks
## "rock_ww_*" (harvestable), everything else "ww_*".
func _ww_catalog() -> Array:
	var out: Array = []
	var path: String = SRC + WW_KIT + "/catalog.json"
	if not FileAccess.file_exists(path):
		return out
	var cat: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
	var models: Array = cat.keys()
	models.sort()
	for model: String in models:
		var category: String = cat[model]
		var id: String = "ww_" + model
		var yaws: Array = [0, 150]
		match category:
			"tree":
				id = "tree_ww_" + model
			"rock":
				id = "rock_ww_" + model
				yaws = [0, 120]
			"ground", "decor":
				yaws = [0, 140]
		out.append([id, WW_KIT, model, 1.0, yaws, category])
	return out


## only: id substrings; when given, just those props are rendered and merged
## into the existing manifest (fast iteration on a few models).
func _render_props(only: PackedStringArray = []) -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	if not only.is_empty() and FileAccess.file_exists(OUT + "manifest.json"):
		manifest = JSON.parse_string(FileAccess.get_file_as_string(OUT + "manifest.json"))
	for entry: Array in CATALOG + _ww_catalog():
		var id: String = entry[0]
		if not only.is_empty() and not Array(only).any(func(o: String) -> bool: return id.contains(o)):
			continue
		var file: String = SRC + "%s/%s.glb" % [entry[1], entry[2]]
		if not ResourceLoader.exists(file):
			file = file.get_basename() + ".gltf"
		var scene: PackedScene = load(file) as PackedScene
		var scale_factor: float = float(KIT_SCALE[entry[1]]) * float(entry[3])
		var yaws: Array = entry[4]
		for v: int in yaws.size():
			var variant_id: String = id if yaws.size() == 1 else "%s_%d" % [id, v + 1]
			await _render_prop(variant_id, scene, scale_factor, float(yaws[v]), entry[5])
	var file: FileAccess = FileAccess.open(OUT + "manifest.json", FileAccess.WRITE)
	file.store_string(JSON.stringify(manifest, "\t"))
	file.close()
	studio.clear_stage()
	print("Rendered %d sprites -> %smanifest.json" % [manifest.size(), OUT])


func _render_prop(id: String, scene: PackedScene, scale_factor: float, yaw: float, category: String) -> void:
	var own_kit: bool = id.contains("ww_")
	studio.set_shadow_bias(own_kit)
	var model: Node3D = studio.place(scene, scale_factor, yaw)
	var box: AABB = U.world_aabb(model)
	if own_kit:
		studio.smooth_foliage(model)  # alpha-to-coverage on leaf cards
	else:
		model.position.y -= box.position.y  # sit exactly on the ground
	box = U.world_aabb(model)
	studio.aim(Vector3(box.get_center().x, box.size.y * 0.45, box.get_center().z))
	var color: Image = await studio.capture(model, false)
	var color_rect: Rect2i = studio.opaque_rect(color)
	var rect: Rect2i = color_rect.grow(2).intersection(
		Rect2i(Vector2i.ZERO, color.get_size()))
	if not rect.has_area():
		push_warning("Empty render: " + id)
		return
	# Own kit: the model origin is the ground contact (trunk foot); others: box centre.
	var ground_center: Vector3 = Vector3(box.get_center().x, 0.0, box.get_center().z) if not own_kit \
		else Vector3(model.global_position.x, 0.0, model.global_position.z)
	var pivot: Vector2 = studio.project(ground_center) - Vector2(rect.position)
	color.get_region(rect).save_png(OUT + id + ".png")
	manifest[id] = {
		"category": category,
		"pivot": [snappedf(pivot.x, 0.5), snappedf(pivot.y, 0.5)],
		"size": [rect.size.x, rect.size.y],
		"footprint": _arr(studio.ground_to_pixels(Vector2(box.size.x, box.size.z))),
		"height": snappedf(pivot.y - float(color_rect.position.y - rect.position.y), 1.0),
		"half_width": snappedf(float(color_rect.size.x) * 0.5, 1.0),
	}
	print("  %-28s %s" % [id, rect.size])


func _arr(v: Vector2) -> Array:
	return [snappedf(v.x, 1.0), snappedf(v.y, 1.0)]


# ------------------------------------------------------------------ item icons

const ICON_OUT: String = "res://assets/sprites/items/"
const ICON_SIZE: int = 128
## Inventory / toolbar icons: [id, model, tilt in the picture (degrees)].
const ICONS: Array = [
	["sword", "mini_dungeon/weapon-sword", -45.0],
	["axe", "survival/tool-axe", -40.0],
	["pickaxe", "survival/tool-pickaxe", -40.0],
	["hammer", "survival/tool-hammer", -40.0],
]
## Icons seen from the game camera (3/4 view): [id, BUILD_ART id, yaw].
const VIEW_ICONS: Array = [
	["floor_wood", "floor_wood", 20.0], ["wall_wood", "wall_wood", 70.0],
	["wall_wood_doorway", "wall_wood_doorway", 70.0], ["wall_wood_window", "wall_wood_window", 70.0],
	["door_wood", "door_wood", 70.0], ["roof_wood", "roof_wood", 20.0], ["stairs_wood", "stairs_wood", 200.0],
	["crafting_table", "crafting_table", 20.0],
]


## Tools laid flat in the picture plane, diagonally, cropped to a square.
func _render_icons() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(ICON_OUT))
	var pitch: float = deg_to_rad(studio.PITCH_DEGREES)
	var view_axis: Vector3 = Vector3(0.0, sin(pitch), cos(pitch))
	for entry: Array in ICONS:
		var scene: PackedScene = load(SRC + String(entry[1]) + ".glb") as PackedScene
		var model: Node3D = studio.place(scene, 1.0, 0.0)
		var basis: Basis = Basis(view_axis, deg_to_rad(float(entry[2]))) * Basis(Vector3.RIGHT, -pitch)
		var box: AABB = U.world_aabb(model)
		model.transform.basis = basis.scaled(Vector3.ONE * (2.6 / maxf(box.size.y, 0.01)))
		box = U.world_aabb(model)
		studio.aim(box.get_center())
		var img: Image = await studio.capture(model, false)
		var rect: Rect2i = studio.opaque_rect(img)
		var side: int = maxi(rect.size.x, rect.size.y) + 8
		var square: Image = Image.create_empty(side, side, false, Image.FORMAT_RGBA8)
		square.blit_rect(img, rect, Vector2i((side - rect.size.x) / 2, (side - rect.size.y) / 2))
		square.resize(ICON_SIZE, ICON_SIZE, Image.INTERPOLATE_LANCZOS)
		square.save_png(ICON_OUT + String(entry[0]) + ".png")
		print("  icon ", entry[0])
	for entry: Array in VIEW_ICONS:
		var art: Array = _build_art(String(entry[1]))
		var model: Node3D = _place_build_model(art, float(entry[2]))
		studio.aim(U.world_aabb(model).get_center())
		var img: Image = await studio.capture(model, false)
		_save_icon(img, String(entry[0]))
	studio.clear_stage()


func _save_icon(img: Image, id: String) -> void:
	var rect: Rect2i = studio.opaque_rect(img)
	var side: int = maxi(rect.size.x, rect.size.y) + 8
	var square: Image = Image.create_empty(side, side, false, Image.FORMAT_RGBA8)
	square.blit_rect(img, rect, Vector2i((side - rect.size.x) / 2, (side - rect.size.y) / 2))
	square.resize(ICON_SIZE, ICON_SIZE, Image.INTERPOLATE_LANCZOS)
	square.save_png(ICON_OUT + id + ".png")
	print("  icon ", id)


# ------------------------------------------------------------------ building pieces

const BUILD_OUT: String = "res://assets/sprites/building/"
## One building tile = one Fantasy Town kit unit × this scale (= its KIT_SCALE),
## so pieces match props and the player. The game's BuildingGrid cell is the
## projection of that square (written to the manifest as "cell").
const BUILD_SCALE: float = 1.3
## [art id, model, options]. Every piece is rendered in 4 rotations (yaw 0, 90,
## 180, 270 = anchor east, north, west, south). Options:
##   anchor: Vector3   point (tile space, rotation 0) the sprite's origin sits on –
##                     edge pieces use the edge midpoint so they y-sort correctly
##   only_child: name  render just that child mesh (the door without its wall)
##   child_yaw: deg    rotate that child (an open door)
##   lift: units       raise the model (roof sits on top of the walls)
##   scale_y, scale    squash / resize
##   rotations: n      render only the first n rotations
const BUILD_ART: Array = [
	["floor_wood", "fantasy_town/planks", {}],
	["wall_wood", "fantasy_town/wall-wood", {"anchor": Vector3(0.45, 0, 0)}],
	["wall_wood_doorway", "fantasy_town/wall-wood-doorway-square", {"anchor": Vector3(0.45, 0, 0)}],
	["wall_wood_window", "fantasy_town/wall-wood-window-shutters", {"anchor": Vector3(0.45, 0, 0)}],
	["door_wood", "fantasy_town/wall-wood-door", {"anchor": Vector3(0.45, 0, 0), "only_child": "door"}],
	["door_wood_open", "fantasy_town/wall-wood-door",
		{"anchor": Vector3(0.45, 0, 0), "only_child": "door", "child_yaw": 100.0}],
	["roof_wood", "fantasy_town/roof", {"lift": 1.0}],
	["stairs_wood", "fantasy_town/stairs-wood", {"scale_y": 0.4}],
	["crafting_table", "survival/workbench", {"scale": 2.0, "rotations": 1}],
]


func _build_art(id: String) -> Array:
	for entry: Array in BUILD_ART:
		if entry[0] == id:
			return entry
	return []


func _place_build_model(art: Array, yaw: float) -> Node3D:
	var opts: Dictionary = art[2]
	var scale_factor: float = BUILD_SCALE * float(opts.get("scale", 1.0))
	var model: Node3D = studio.place(load(SRC + String(art[1]) + ".glb") as PackedScene, scale_factor, yaw)
	model.scale.y *= float(opts.get("scale_y", 1.0))
	model.position.y += float(opts.get("lift", 0.0)) * BUILD_SCALE
	if opts.has("only_child"):
		for mesh: Node in model.find_children("*", "MeshInstance3D", true, false):
			if mesh.name != String(opts["only_child"]) and mesh.find_child(String(opts["only_child"]), true, false) != null:
				(mesh as MeshInstance3D).mesh = null  # hide the wall, keep the door child
		var child: Node3D = model.find_child(String(opts["only_child"]), true, false) as Node3D
		if child != null:
			child.rotation_degrees.y += float(opts.get("child_yaw", 0.0))
	return model


func _render_building() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(BUILD_OUT))
	var cell: Vector2 = studio.ground_to_pixels(Vector2(BUILD_SCALE, BUILD_SCALE))
	var manifest_out: Dictionary = {"cell": [cell.x, cell.y], "pieces": {}}
	for art: Array in BUILD_ART:
		var opts: Dictionary = art[2]
		var anchor: Vector3 = opts.get("anchor", Vector3.ZERO) * BUILD_SCALE
		var rotations: Array = []
		for r: int in int(opts.get("rotations", 4)):
			var yaw: float = 90.0 * r
			var model: Node3D = _place_build_model(art, yaw)
			studio.aim(Vector3(0.0, 0.5 * BUILD_SCALE, 0.0))
			var img: Image = await studio.capture(model, false)
			var rect: Rect2i = studio.opaque_rect(img).grow(2).intersection(Rect2i(Vector2i.ZERO, img.get_size()))
			var anchor_world: Vector3 = Basis(Vector3.UP, deg_to_rad(yaw)) * anchor
			var anchor_px: Vector2 = studio.project(anchor_world)
			var file_path: String = BUILD_OUT + "%s_%d.png" % [art[0], r]
			img.get_region(rect).save_png(file_path)
			var pivot: Vector2 = anchor_px - Vector2(rect.position)
			var offset: Vector2 = anchor_px - studio.project(Vector3.ZERO)
			rotations.append({"texture": file_path, "pivot": [snappedf(pivot.x, 0.5), snappedf(pivot.y, 0.5)],
				"offset": [snappedf(offset.x, 0.01), snappedf(offset.y, 0.01)]})
		manifest_out["pieces"][art[0]] = rotations
		print("  building ", art[0])
	var file: FileAccess = FileAccess.open(BUILD_OUT + "manifest.json", FileAccess.WRITE)
	file.store_string(JSON.stringify(manifest_out, "\t"))
	file.close()
	print("  cell ", cell)
	studio.clear_stage()


# ------------------------------------------------------------------ characters

const CHARACTER_CANDIDATES: Array[String] = [
	"mini_forest/character-archer", "graveyard/character-keeper", "mini_dungeon/character-human",
	"blocky/character-a", "blocky/character-b", "blocky/character-c", "blocky/character-d",
	"blocky/character-e", "blocky/character-f", "blocky/character-g", "blocky/character-h",
	"blocky/character-i", "blocky/character-j", "blocky/character-k", "blocky/character-l",
	"blocky/character-m", "blocky/character-n", "blocky/character-o", "blocky/character-p",
	"blocky/character-q", "blocky/character-r",
]


## One idle frame of every candidate side by side, to choose the hero.
func _characters_preview(only: PackedStringArray) -> void:
	var candidates: Array = Array(only) if only.size() > 0 else CHARACTER_CANDIDATES
	var cell: int = 200
	var sheet: Image = Image.create_empty(cell * 7, cell * 3, false, Image.FORMAT_RGBA8)
	sheet.fill(Color(0.32, 0.45, 0.25))
	for i: int in candidates.size():
		var model: Node3D = studio.place(load(SRC + String(candidates[i]) + ".glb") as PackedScene, 1.0, 20.0)
		var anim: AnimationPlayer = U.find_animation_player(model)
		if anim != null and anim.has_animation(&"idle"):
			anim.play(&"idle")
			anim.seek(0.0, true)
		studio.aim(Vector3(0, 0.4, 0))
		var img: Image = await studio.capture(model, false)
		var used: Rect2i = img.get_used_rect()
		print("%-34s height %d px at scale 1" % [candidates[i], used.size.y])
		var region: Image = img.get_region(Rect2i(Vector2i(512 - cell / 2, 512 - cell + 40), Vector2i(cell, cell)))
		sheet.blend_rect(region, Rect2i(Vector2i.ZERO, region.get_size()), Vector2i((i % 7) * cell, (i / 7) * cell))
	sheet.save_png("user://characters_preview.png")
	print("Preview: ", ProjectSettings.globalize_path("user://characters_preview.png"))


## Character sprite sets. Key = output id (sheets: <id>_<anim>.png + <id>.json).
## anims: output name -> [source animation, frame count, start (0..1), end (0..1)].
## weapon (optional): model attached to a bone, offset in bone space.
const ARCHER_ANIMS: Dictionary = {
	"idle": ["idle", 8, 0.0, 1.0], "walk": ["walk", 10, 0.0, 1.0],
	"sprint": ["sprint", 10, 0.0, 1.0], "attack": ["attack-melee-right", 8, 0.0, 1.0],
}
## The player is rendered once per tool held (data/characters/archer_<tool>.tres).
const CHARACTERS: Dictionary = {
	"character_archer": {
		"model": "mini_forest/character-archer", "height": 118.0,
		"weapon": {"model": "mini_dungeon/weapon-sword", "bone": "arm-right",
			"position": Vector3(0.0, -0.13, 0.03), "rotation": Vector3(115, 0, 0), "scale": 1.35},
		"anims": ARCHER_ANIMS,
	},
	"character_archer_axe": {
		"model": "mini_forest/character-archer", "height": 118.0,
		"weapon": {"model": "survival/tool-axe", "bone": "arm-right",
			"position": Vector3(0.0, -0.12, 0.04), "rotation": Vector3(115, 0, 0), "scale": 1.75},
		"anims": ARCHER_ANIMS,
	},
	"character_archer_hammer": {
		"model": "mini_forest/character-archer", "height": 118.0,
		"weapon": {"model": "survival/tool-hammer", "bone": "arm-right",
			"position": Vector3(0.0, -0.1, 0.04), "rotation": Vector3(115, 0, 0), "scale": 2.6},
		"anims": ARCHER_ANIMS,
	},
	"character_archer_pickaxe": {
		"model": "mini_forest/character-archer", "height": 118.0,
		"weapon": {"model": "survival/tool-pickaxe", "bone": "arm-right",
			"position": Vector3(0.0, -0.12, 0.04), "rotation": Vector3(115, 0, 0), "scale": 1.75},
		"anims": ARCHER_ANIMS,
	},
	"minion_goblin": {
		"model": "mini_dungeon/character-orc", "height": 92.0,
		"anims": {
			"idle": ["idle", 8, 0.0, 1.0], "walk": ["walk", 8, 0.0, 1.0],
			"die": ["die", 6, 0.0, 1.0],
		},
	},
}


## 8-direction sprite sheets: rows = directions (0 = right, clockwise in
## 45° steps, matching Vector2.angle()), columns = animation frames.
## With preview = true only a strip (all frames, facing down and right) of
## every animation is written to user://, for tuning weapon placement.
func _render_character(id: String, preview: bool) -> void:
	var spec: Dictionary = CHARACTERS[id]
	var scene: PackedScene = load(SRC + String(spec["model"]) + ".glb") as PackedScene
	# Normalise height from an idle frame.
	var probe: Node3D = studio.place(scene, 1.0, 0.0)
	var probe_anim: AnimationPlayer = U.find_animation_player(probe)
	probe_anim.play(&"idle")
	probe_anim.seek(0.0, true)
	studio.aim(Vector3(0, 0.5, 0))
	var probe_img: Image = await studio.capture(probe, false)
	var scale_factor: float = float(spec["height"]) / float(studio.opaque_rect(probe_img).size.y)
	print("Character scale: ", scale_factor)

	var anims: Dictionary = spec["anims"]
	var directions: Array = [2, 0] if preview else [0, 1, 2, 3, 4, 5, 6, 7]
	var frames: Dictionary = {}
	var lengths: Dictionary = {}
	var union: Rect2i = Rect2i()
	var have_union: bool = false
	for anim_name: String in anims:
		var def: Array = anims[anim_name]
		var source: StringName = StringName(def[0])
		var count: int = def[1]
		var rows: Array = []
		for dir: int in directions:
			var facing: Vector2 = Vector2.from_angle(dir * PI / 4.0)
			var yaw: float = rad_to_deg(atan2(facing.x, facing.y))
			var model: Node3D = studio.place(scene, scale_factor, yaw)
			if spec.has("weapon"):
				_attach_weapon(model, spec["weapon"])
			var anim: AnimationPlayer = U.find_animation_player(model)
			var length: float = anim.get_animation(source).length
			lengths[anim_name] = length * (float(def[3]) - float(def[2]))
			anim.play(source)
			studio.aim(Vector3(0, 0.5 * scale_factor, 0))
			var row: Array[Image] = []
			for f: int in count:
				var t: float = lerpf(float(def[2]), float(def[3]), float(f) / float(count))
				anim.seek(length * t, true)
				var img: Image = await studio.capture(model, false)
				var used: Rect2i = studio.opaque_rect(img)
				if used.has_area():
					union = used if not have_union else union.merge(used)
					have_union = true
				row.append(img)
			rows.append(row)
		frames[anim_name] = rows
	union = union.grow(2)
	var pivot: Vector2 = studio.project(Vector3.ZERO) - Vector2(union.position)
	if preview:
		_save_preview(id, frames, union)
		studio.clear_stage()
		return
	var info: Dictionary = {"model": spec["model"], "frame_size": [union.size.x, union.size.y],
		"pivot": [snappedf(pivot.x, 0.5), snappedf(pivot.y, 0.5)], "anims": {}}
	for anim_name: String in frames:
		var rows: Array = frames[anim_name]
		var count: int = anims[anim_name][1]
		var sheet: Image = Image.create_empty(union.size.x * count, union.size.y * 8, false, Image.FORMAT_RGBA8)
		for dir: int in 8:
			for f: int in count:
				var img: Image = rows[dir][f]
				sheet.blit_rect(img, union, Vector2i(f * union.size.x, dir * union.size.y))
		var file_path: String = CHAR_OUT + "%s_%s.png" % [id, anim_name]
		sheet.save_png(file_path)
		info["anims"][anim_name] = {"sheet": file_path, "frames": count, "length": snappedf(lengths[anim_name], 0.001)}
		print("  wrote ", file_path)
	var f2: FileAccess = FileAccess.open(CHAR_OUT + id + ".json", FileAccess.WRITE)
	f2.store_string(JSON.stringify(info, "\t"))
	f2.close()
	print("  frame ", union.size, " pivot ", pivot)
	studio.clear_stage()


func _attach_weapon(model: Node3D, weapon: Dictionary) -> void:
	var skeleton: Skeleton3D = model.find_child("Skeleton3D", true, false) as Skeleton3D
	var attachment: BoneAttachment3D = BoneAttachment3D.new()
	attachment.bone_name = weapon["bone"]
	skeleton.add_child(attachment)
	var item: Node3D = (load(SRC + String(weapon["model"]) + ".glb") as PackedScene).instantiate() as Node3D
	attachment.add_child(item)
	var rot: Vector3 = weapon["rotation"]
	item.position = weapon["position"]
	item.rotation_degrees = rot
	item.scale = Vector3.ONE * float(weapon["scale"])


func _save_preview(id: String, frames: Dictionary, union: Rect2i) -> void:
	var cols: int = 0
	for anim_name: String in frames:
		cols = maxi(cols, (frames[anim_name][0] as Array).size())
	var rows_total: int = frames.size() * 2
	var sheet: Image = Image.create_empty(union.size.x * cols, union.size.y * rows_total, false, Image.FORMAT_RGBA8)
	sheet.fill(Color(0.35, 0.5, 0.3))
	var r: int = 0
	for anim_name: String in frames:
		for row: Array in frames[anim_name]:
			for f: int in row.size():
				var img: Image = row[f]
				sheet.blend_rect(img, union, Vector2i(f * union.size.x, r * union.size.y))
			r += 1
	var out: String = "user://%s_preview.png" % id
	sheet.save_png(out)
	print("Preview: ", ProjectSettings.globalize_path(out))
