extends SceneTree
## Renders the Kenney source models (assets/source_models, CC0) into 2D sprites.
##
## Needs a window (uses the GPU), so do NOT pass --headless:
##   godot --path . --script res://tools/render/render_assets.gd                 # props
##   godot --path . --script res://tools/render/render_assets.gd -- --characters-preview
##   godot --path . --script res://tools/render/render_assets.gd -- --character=<kit>/<model>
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
}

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
	if args.has("--characters-preview"):
		await _characters_preview()
	elif character != "":
		await _render_character(character)
	else:
		await _render_props()
	quit()


# ------------------------------------------------------------------ props

func _render_props() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	for entry: Array in CATALOG:
		var id: String = entry[0]
		var scene: PackedScene = load(SRC + "%s/%s.glb" % [entry[1], entry[2]]) as PackedScene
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
	var model: Node3D = studio.place(scene, scale_factor, yaw)
	var box: AABB = U.world_aabb(model)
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
	var ground_center: Vector3 = Vector3(box.get_center().x, 0.0, box.get_center().z)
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
func _characters_preview() -> void:
	var cell: int = 200
	var sheet: Image = Image.create_empty(cell * 7, cell * 3, false, Image.FORMAT_RGBA8)
	sheet.fill(Color(0.32, 0.45, 0.25))
	for i: int in CHARACTER_CANDIDATES.size():
		var model: Node3D = studio.place(load(SRC + CHARACTER_CANDIDATES[i] + ".glb") as PackedScene, 1.0, 20.0)
		var anim: AnimationPlayer = U.find_animation_player(model)
		if anim != null and anim.has_animation(&"idle"):
			anim.play(&"idle")
			anim.seek(0.0, true)
		studio.aim(Vector3(0, 0.4, 0))
		var img: Image = await studio.capture(model, false)
		var used: Rect2i = img.get_used_rect()
		print("%-34s height %d px at scale 1" % [CHARACTER_CANDIDATES[i], used.size.y])
		var region: Image = img.get_region(Rect2i(Vector2i(512 - cell / 2, 512 - cell + 40), Vector2i(cell, cell)))
		sheet.blend_rect(region, Rect2i(Vector2i.ZERO, region.get_size()), Vector2i((i % 7) * cell, (i / 7) * cell))
	sheet.save_png("user://characters_preview.png")
	print("Preview: ", ProjectSettings.globalize_path("user://characters_preview.png"))


const CHAR_TARGET_HEIGHT: float = 118.0
const CHAR_ANIMS: Dictionary = {"idle": 8, "walk": 10, "sprint": 10}


## 8-direction sprite sheets: rows = directions (0 = right, clockwise in
## 45° steps, matching Vector2.angle()), columns = animation frames.
func _render_character(path: String) -> void:
	var scene: PackedScene = load(SRC + path + ".glb") as PackedScene
	# Normalise height from an idle frame.
	var probe: Node3D = studio.place(scene, 1.0, 0.0)
	var probe_anim: AnimationPlayer = U.find_animation_player(probe)
	probe_anim.play(&"idle")
	probe_anim.seek(0.0, true)
	studio.aim(Vector3(0, 0.5, 0))
	var probe_img: Image = await studio.capture(probe, false)
	var scale_factor: float = CHAR_TARGET_HEIGHT / float(studio.opaque_rect(probe_img).size.y)
	print("Character scale: ", scale_factor)

	var frames: Dictionary = {}
	var union: Rect2i = Rect2i()
	var have_union: bool = false
	for anim_name: String in CHAR_ANIMS:
		var count: int = CHAR_ANIMS[anim_name]
		var rows: Array = []
		for dir: int in 8:
			var facing: Vector2 = Vector2.from_angle(dir * PI / 4.0)
			var yaw: float = rad_to_deg(atan2(facing.x, facing.y))
			var model: Node3D = studio.place(scene, scale_factor, yaw)
			var anim: AnimationPlayer = U.find_animation_player(model)
			var length: float = anim.get_animation(anim_name).length
			anim.play(StringName(anim_name))
			studio.aim(Vector3(0, 0.5 * scale_factor, 0))
			var row: Array[Image] = []
			for f: int in count:
				anim.seek(length * float(f) / float(count), true)
				var img: Image = await studio.capture(model, false)
				var used: Rect2i = studio.opaque_rect(img)
				union = used if not have_union else union.merge(used)
				have_union = true
				row.append(img)
			rows.append(row)
		frames[anim_name] = rows
	union = union.grow(2)
	var pivot: Vector2 = studio.project(Vector3.ZERO) - Vector2(union.position)
	var char_id: String = path.get_file().replace("-", "_")
	var info: Dictionary = {"model": path, "frame_size": [union.size.x, union.size.y],
		"pivot": [pivot.x, pivot.y], "anims": {}}
	for anim_name: String in frames:
		var rows: Array = frames[anim_name]
		var count: int = CHAR_ANIMS[anim_name]
		var sheet: Image = Image.create_empty(union.size.x * count, union.size.y * 8, false, Image.FORMAT_RGBA8)
		for dir: int in 8:
			for f: int in count:
				var img: Image = rows[dir][f]
				sheet.blit_rect(img, union, Vector2i(f * union.size.x, dir * union.size.y))
		var file_path: String = CHAR_OUT + "%s_%s.png" % [char_id, anim_name]
		sheet.save_png(file_path)
		var length: float = (U.find_animation_player(studio.place(scene, 1.0, 0.0)) as AnimationPlayer).get_animation(anim_name).length
		info["anims"][anim_name] = {"sheet": file_path, "frames": count, "length": length}
		print("  wrote ", file_path)
	var f2: FileAccess = FileAccess.open(CHAR_OUT + char_id + ".json", FileAccess.WRITE)
	f2.store_string(JSON.stringify(info, "\t"))
	f2.close()
	studio.clear_stage()
