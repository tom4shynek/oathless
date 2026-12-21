extends SceneTree
## Contact sheets of the Wildwood 3D kit (glTF models as the 3D world shows them,
## with the world's foliage / surface shaders, sunny light): docs/wildwood/wildwood_<group>.png.
## One row per family, up to 8 variants, labelled. Needs a window and Forward+:
##   Godot --path . --always-on-top --script res://tools/render/kit_sheet_3d.gd [-- --groups=built,wood]

const FOLIAGE_SHADER: Shader = preload("res://assets/shaders/world/foliage_static.gdshader")
const SURFACE_SHADER: Shader = preload("res://assets/shaders/world/surface.gdshader")
const BG: Color = Color(0.16, 0.19, 0.17)
## group -> [categories, thumbnail px, title]
const GROUPS: Dictionary = {
	"trees": [["tree"], 260, "Trees"],
	"undergrowth": [["bush", "plant"], 170, "Saplings, bushes, ferns, grass, plants, flowers, reeds"],
	"rocks": [["rock", "ground_rock"], 170, "Rocks, stones, paving, standing stones"],
	"wood": [["structure", "ground_wood", "decor"], 190, "Logs, stumps, roots, branches, mushrooms, lily pads"],
	"built": [["built"], 260, "Huts, yard props, fences, ruins, standing stones"],
	"goblin": [["goblin"], 300, "Goblin encampment: palisade, gate, tents, long hut, tower, totems, fire pit, spikes, racks, banners, bones"],
	"wolf": [["wolf"], 300, "Wolf Territory"],
	"ancient": [["anc"], 300, "Ancient Ruins"],
	"cave": [["cave"], 300, "Forest Cave"],
	"mine": [["mine"], 360, "The mines: copper, iron, coal"],
	"shrine": [["shrine"], 300, "Ancient Forest Shrine"],
	"rune": [["rune"], 360, "Finds in the woods: what the old people left"],
	"old": [["old"], 360, "Finds in the woods: abandoned things"],
	"camp": [["camp"], 360, "Finds in the woods: camps"],
	"giant": [["giant"], 360, "Finds in the woods: the old forest"],
	"lore": [["lore"], 360, "More finds: monuments of the old people"],
	"folk": [["folk"], 360, "More finds: buildings and things left behind"],
	"war": [["war"], 360, "More finds: traces of a war"],
	"hex": [["hex"], 360, "More finds: witches"],
	"boss": [["boss"], 620, "The Guardian's Hollow"],
	"blight": [["blightwood", "blight", "bramble", "hollow"], 460, "The Corrupted Forest"],
	"grove": [["ironwood", "elder"], 420, "Old trees"], "rare": [["mooncap", "forest"], 300, "Mooncap and Forest Bloom"],
	"dell": [["dell"], 360, "More finds: wonders of the forest"],
	"lost": [["lost"], 420, "More finds: the bigger world"],
	"build": [["build_structure"], 300, "Building: floors, walls, gables, roofs, doors, steps, fences"],
	"furnish": [["build_furniture", "build_light"], 260, "Building: furniture and lights"],
	"decor": [["build_decor"], 260, "Building: decorations"],
	"shapes": [["build_shapes"], 300, "Building: new shapes (half walls, half-height walls, roof corners, small roofs, ridge ends, pyramids)"],
	"materials": [["build_materials"], 300, "Building: new materials (wattle and daub, fieldstone, boards, blackstone, living willow; slate, turf, board roofs)"],
}
## Families of built things: their own sheet.
const BUILT: Array[String] = ["hut", "well", "log_pile", "crates", "haystack", "signpost", "fence", "ruin_wall",
	"ruin_arch", "ruin_pillar", "standing_stone"]
## First word of the location sets (tools/blender/locations.py) and of the finds (forest_finds.py, forest_finds2.py, forest_finds3.py).
const LOCATIONS: Array[String] = ["wolf", "anc", "cave", "shrine", "rune", "old", "camp", "giant", "lore", "folk", "war", "hex", "dell", "lost", "mine", "boss", "ironwood", "elder", "mooncap", "forest", "blightwood", "blight", "bramble", "hollow"]
const ROCKY: Array[String] = ["slab", "stones", "mossy_stone", "paving"]
const PAD: int = 14
const LABEL_H: int = 20
const ROW_LABEL_W: int = 150
const MAX_VARIANTS: int = 8

var kit: String = "wildwood"
var only_groups: PackedStringArray = []
var kit_dir: String
var _materials: Dictionary = {}


func _init() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--groups="):
			only_groups = a.substr(9).split(",")
	kit_dir = "res://assets/source_models/wildwood/"
	_run.call_deferred()


func _run() -> void:
	var out_dir: String = "res://docs/wildwood/"
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(out_dir))
	var catalog: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(kit_dir + "catalog.json"))
	var studio: SubViewport = _studio()
	var made: Array[String] = []
	for group: String in GROUPS:
		if not only_groups.is_empty() and not only_groups.has(group):
			continue
		var spec: Array = GROUPS[group]
		var families: Dictionary = {}
		var models: Array = catalog.keys()
		models.sort()
		for model: String in models:
			if not (spec[0] as Array).has(_group_category(model, catalog[model])):
				continue
			var family: String = model.left(model.rfind("_"))
			if not families.has(family):
				families[family] = []
			if (families[family] as Array).size() < MAX_VARIANTS:
				(families[family] as Array).append(model)
		if families.is_empty():
			continue
		var thumbs: Dictionary = {}
		for family: String in families:
			for model: String in families[family]:
				thumbs[model] = await _thumb(studio, model, int(spec[1]), spec[0].has("tree"))
		var image: Image = await _sheet(families, thumbs, int(spec[1]), spec[2])
		var path: String = out_dir + kit + "_" + group + ".png"
		image.save_png(ProjectSettings.globalize_path(path))
		made.append(path)
	print("Kit sheets: ", made)
	quit()


func _group_category(model: String, category: String) -> String:
	if model.begins_with("gob_"):
		return "goblin"
	if LOCATIONS.has(model.get_slice("_", 0)):
		return model.get_slice("_", 0)
	if BUILT.has(model.left(model.rfind("_"))):
		return "built"
	if category == "ground" or category == "decor":
		for r: String in ROCKY:
			if model.begins_with(r):
				return "ground_rock"
		return "ground_wood" if category == "ground" else "decor"
	return category


func _studio() -> SubViewport:
	var vp: SubViewport = SubViewport.new()
	vp.size = Vector2i(512, 512)
	vp.msaa_3d = Viewport.MSAA_4X
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	vp.own_world_3d = true
	root.add_child(vp)
	var env: Environment = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = BG
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.62, 0.7, 0.78)
	env.ambient_light_energy = 0.7
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = env
	vp.add_child(we)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, -35, 0)
	sun.light_color = Color("#fff0d8")
	sun.light_energy = 2.2
	sun.shadow_enabled = true
	vp.add_child(sun)
	var cam: Camera3D = Camera3D.new()
	cam.name = "Cam"
	cam.fov = 30.0
	vp.add_child(cam)
	cam.make_current()
	var holder: Node3D = Node3D.new()
	holder.name = "Holder"
	vp.add_child(holder)
	return vp


func _thumb(vp: SubViewport, model: String, px: int, tall: bool) -> ImageTexture:
	vp.size = Vector2i(px, int(px * (1.35 if tall else 1.0)))
	var holder: Node3D = vp.get_node("Holder")
	for c: Node in holder.get_children():
		c.free()
	var scene: Node3D = (load(kit_dir + model + ".gltf") as PackedScene).instantiate()
	holder.add_child(scene)
	var aabb: AABB = AABB()
	var first: bool = true
	for mi: Node in scene.find_children("*", "MeshInstance3D", true, false):
		var m: MeshInstance3D = mi as MeshInstance3D
		for i: int in m.mesh.get_surface_count():
			m.set_surface_override_material(i, _material(m.mesh.surface_get_material(i)))
		var b: AABB = m.global_transform * m.get_aabb()
		aabb = b if first else aabb.merge(b)
		first = false
	var cam: Camera3D = vp.get_node("Cam")
	var centre: Vector3 = aabb.get_center()
	var radius: float = maxf(aabb.size.length() * 0.5, 0.3)
	var dir: Vector3 = Vector3(sin(deg_to_rad(30)) * cos(deg_to_rad(22)), sin(deg_to_rad(22)), cos(deg_to_rad(30)) * cos(deg_to_rad(22)))
	cam.global_position = centre + dir * radius / tan(deg_to_rad(cam.fov * 0.5)) * 1.02
	cam.look_at(centre, Vector3.UP)
	for i: int in 3:
		await process_frame
	await RenderingServer.frame_post_draw
	return ImageTexture.create_from_image(vp.get_texture().get_image())


func _material(src: Material) -> Material:
	var key: String = src.resource_name if src else "none"
	if key.contains("glow") or key.contains("metal") or key.contains("gloss"):
		return src  # keeps its own shading, as in the game
	if _materials.has(key):
		return _materials[key]
	var m: ShaderMaterial = ShaderMaterial.new()
	var tex: Texture2D = (src as BaseMaterial3D).albedo_texture if src is BaseMaterial3D else null
	m.shader = FOLIAGE_SHADER if key.contains("foliage") else SURFACE_SHADER
	if not key.contains("foliage"):
		m.set_shader_parameter("roughness", 0.85)
		m.set_shader_parameter("wind_strength", 0.0)
	m.set_shader_parameter("albedo_tex", tex)
	_materials[key] = m
	return m


func _sheet(families: Dictionary, thumbs: Dictionary, px: int, title: String) -> Image:
	var width: int = 0
	var height: int = 70
	var rows: Array = []
	for family: String in families:
		var row_h: int = 0
		var row_w: int = ROW_LABEL_W
		for model: String in families[family]:
			var t: ImageTexture = thumbs[model]
			row_h = maxi(row_h, t.get_height())
			row_w += t.get_width() + PAD
		rows.append([family, row_h + LABEL_H + PAD])
		width = maxi(width, row_w + PAD)
		height += row_h + LABEL_H + PAD
	var vp: SubViewport = SubViewport.new()
	vp.size = Vector2i(width, height)
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var bg: ColorRect = ColorRect.new()
	bg.color = BG
	bg.size = Vector2(width, height)
	vp.add_child(bg)
	_label(vp, kit.to_upper() + " – " + title, Vector2(PAD, 14), 26, Color(0.9, 0.92, 0.84))
	var y: float = 64.0
	for row: Array in rows:
		var family: String = row[0]
		_label(vp, family.replace("_", " "), Vector2(PAD, y + float(row[1]) * 0.45), 17, Color(0.78, 0.84, 0.72))
		var x: float = ROW_LABEL_W
		for model: String in families[family]:
			var t: ImageTexture = thumbs[model]
			var r: TextureRect = TextureRect.new()
			r.texture = t
			r.position = Vector2(x, y)
			vp.add_child(r)
			_label(vp, model.get_slice("_", model.get_slice_count("_") - 1), Vector2(x + t.get_width() * 0.5 - 8, y + t.get_height() + 1), 13, Color(0.62, 0.66, 0.6))
			x += t.get_width() + PAD
		y += float(row[1])
	for i: int in 4:
		await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = vp.get_texture().get_image()
	vp.queue_free()
	return image


func _label(parent: Node, text: String, pos: Vector2, size: int, color: Color) -> void:
	var label: Label = Label.new()
	label.text = text
	label.position = pos
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", color)
	parent.add_child(label)
