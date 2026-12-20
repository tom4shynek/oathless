extends "res://tools/render/item_icons.gd"
## Icons of the building pieces, photographed from their kit models: assets/icons/<piece id>.png, and all of them
## on one sheet: docs/building/build_icons.png. Then run tools/build/build_pieces.py again (the items take the
## icons) and re-import. Needs a window:
##   Godot --path . --always-on-top --script res://tools/render/build_icons.gd [-- --only=build_wall_log_01]

## The building materials in the order of tools/build/build_pieces.py BLOCKS (= their models build_block_01 ...).
const BLOCKS: Array[String] = ["block_wood", "block_stone", "block_timber", "block_thatch", "block_shingle", "block_wattle",
	"block_fieldstone", "block_boards", "block_blackstone", "block_willow", "block_slate", "block_turf"]

var _kit: Dictionary = {}


func _run() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			only = a.trim_prefix("--only=").split(",")
	var shown: Dictionary = {}
	for def: BuildPieceDefinition in BuildPieceDefinition.load_all().values():
		_kit[def.id] = def.model
		# Walls and fences a little from the side, furniture from above and in front, floors from high up.
		var pitch: float = {"floor": 42.0, "roof": 26.0, "ridge": 22.0, "wall_mount": 4.0}.get(def.snap, 16.0)
		shown[def.id] = [def.id, -28.0, pitch]
	for k: int in BLOCKS.size():  # the building materials: little piles (build_block_NN)
		_kit[BLOCKS[k]] = "build_block_%02d" % (k + 1)
		shown[BLOCKS[k]] = [BLOCKS[k], -28.0, 30.0]
	models = shown
	cell = Vector2i.ONE * SIZE * SUPER
	var ids: Array = shown.keys()
	ids.sort()
	var sheet: Image = Image.create(SLOT * 10, SLOT * ceili(ids.size() / 10.0), false, Image.FORMAT_RGBA8)
	sheet.fill(Color("#15181a"))
	var i: int = 0
	for id: String in ids:
		var path: String = ProjectSettings.globalize_path("res://assets/icons/%s.png" % id)
		if only.is_empty() or only.has(id):
			(await _icon(id)).save_png(path)
		var corner: Vector2i = Vector2i(i % 10, floori(i / 10.0)) * SLOT
		sheet.fill_rect(Rect2i(corner + Vector2i(4, 4), Vector2i.ONE * (SLOT - 8)), Color("#2a2e2e"))
		sheet.blend_rect(Image.load_from_file(path), Rect2i(0, 0, SIZE, SIZE), corner + Vector2i.ONE * 10)
		i += 1
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://docs/building"))
	sheet.save_png(ProjectSettings.globalize_path("res://docs/building/build_icons.png"))
	print("Build icons done")
	quit()


func _model(id: String) -> Node3D:
	if _kit.has(id):
		return (load(MODELS + "wildwood/%s.gltf" % _kit[id]) as PackedScene).instantiate()
	return super(id)


func turned(id: String) -> Basis:
	return Basis.IDENTITY if _kit.has(id) else super(id)
