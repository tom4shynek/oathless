extends SceneTree
## Contact sheets of the Wildwood kit, made from the rendered sprites (so they
## show exactly what the game shows): docs/wildwood/wildwood_<group>.png.
## One row per model family, every model's first variant, labelled.
## Needs a window (no --headless):
##   Godot --path . --always-on-top --script res://tools/render/kit_sheet.gd

const ENV: String = "res://assets/sprites/env/"
const CATALOG: String = "res://assets/source_models/wildwood/catalog.json"
const OUT_DIR: String = "res://docs/wildwood/"
const BG: Color = Color(0.13, 0.15, 0.13)
## group -> [categories, display scale, title]
const GROUPS: Dictionary = {
	"trees": [["tree"], 0.42, "Trees"],
	"undergrowth": [["bush", "plant"], 0.9, "Saplings, bushes, ferns, grass, plants, flowers"],
	"rocks": [["rock", "ground_rock"], 0.8, "Rocks and stones"],
	"wood": [["structure", "ground_wood", "decor"], 0.8, "Logs, stumps, roots, branches, mushrooms, mossy stones"],
}
const PAD: int = 18
const LABEL_H: int = 22
const ROW_LABEL_W: int = 170


func _init() -> void:
	_run.call_deferred()


func _run() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT_DIR))
	var catalog: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(CATALOG))
	var manifest: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ENV + "manifest.json"))
	var made: Array[String] = []
	for group: String in GROUPS:
		var spec: Array = GROUPS[group]
		var families: Dictionary = {}  # family -> Array of [model, sprite id]
		var models: Array = catalog.keys()
		models.sort()
		for model: String in models:
			if not (spec[0] as Array).has(_group_category(model, catalog[model])):
				continue
			var id: String = _sprite_id(model, manifest)
			if id == "":
				continue
			var family: String = model.left(model.rfind("_"))
			if not families.has(family):
				families[family] = []
			(families[family] as Array).append([model, id])
		if families.is_empty():
			continue
		var image: Image = await _sheet(families, float(spec[1]), spec[2])
		var path: String = OUT_DIR + "wildwood_" + group + ".png"
		image.save_png(ProjectSettings.globalize_path(path))
		made.append(path)
	print("Kit sheets: ", made)
	quit()


## Splits the "ground" and "decor" categories between the rock and wood sheets.
func _group_category(model: String, category: String) -> String:
	if category == "ground" or category == "decor":
		var rocky: bool = model.begins_with("slab") or model.begins_with("stones") or model.begins_with("mossy")
		return "ground_rock" if rocky else ("ground_wood" if category == "ground" else "decor")
	return category


func _sprite_id(model: String, manifest: Dictionary) -> String:
	for prefix: String in ["tree_ww_", "rock_ww_", "ww_"]:
		for suffix: String in ["_1", ""]:
			if manifest.has(prefix + model + suffix):
				return prefix + model + suffix
	return ""


func _sheet(families: Dictionary, scale: float, title: String) -> Image:
	# Measure rows.
	var rows: Array = []
	var width: int = 0
	for family: String in families:
		var row_w: int = ROW_LABEL_W
		var row_h: int = 0
		var items: Array = []
		for entry: Array in families[family]:
			# Straight from the PNG, so the sheet works before the editor imported new sprites.
			var tex: Texture2D = ImageTexture.create_from_image(
				Image.load_from_file(ProjectSettings.globalize_path(ENV + entry[1] + ".png")))
			var size: Vector2i = Vector2i((Vector2(tex.get_size()) * scale).round())
			items.append([entry[0], tex, size])
			row_w += maxi(size.x, 90) + PAD
			row_h = maxi(row_h, size.y)
		rows.append([family, items, row_h + LABEL_H + PAD])
		width = maxi(width, row_w + PAD)
	var height: int = 70
	for row: Array in rows:
		height += int(row[2])

	var viewport: SubViewport = SubViewport.new()
	viewport.size = Vector2i(width, height)
	viewport.transparent_bg = false
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(viewport)
	var bg: ColorRect = ColorRect.new()
	bg.color = BG
	bg.size = Vector2(width, height)
	viewport.add_child(bg)
	_label(viewport, "WILDWOOD – " + title, Vector2(PAD, 14), 28, Color(0.86, 0.88, 0.8))
	var y: float = 70.0
	for row: Array in rows:
		var row_h: float = float(row[2])
		var base: float = y + row_h - LABEL_H - PAD * 0.5
		_label(viewport, String(row[0]).replace("_", " "), Vector2(PAD, base - 30), 18, Color(0.75, 0.8, 0.7))
		var x: float = ROW_LABEL_W
		for item: Array in row[1]:
			var size: Vector2 = Vector2(item[2])
			var sprite: TextureRect = TextureRect.new()
			sprite.texture = item[1]
			sprite.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			sprite.stretch_mode = TextureRect.STRETCH_SCALE
			sprite.size = size
			var slot: float = maxf(size.x, 90.0)
			sprite.position = Vector2(x + (slot - size.x) * 0.5, base - size.y)
			viewport.add_child(sprite)
			var number: String = String(item[0]).get_slice("_", String(item[0]).get_slice_count("_") - 1)
			_label(viewport, number, Vector2(x + slot * 0.5 - 8, base + 2), 14, Color(0.6, 0.64, 0.58))
			x += slot + PAD
		y += row_h
	for i: int in 4:
		await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = viewport.get_texture().get_image()
	viewport.queue_free()
	return image


func _label(parent: Node, text: String, pos: Vector2, size: int, color: Color) -> void:
	var label: Label = Label.new()
	label.text = text
	label.position = pos
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", color)
	parent.add_child(label)
