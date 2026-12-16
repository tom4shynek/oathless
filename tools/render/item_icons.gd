extends "res://tools/render/model_sheet.gd"
## Inventory icons photographed from the item models: assets/icons/<item id>.png (128 px, transparent),
## and all of them in inventory-like slots: docs/wildwood/item_icons.png. Needs a window and Forward+:
##   Godot --path . --always-on-top --script res://tools/render/item_icons.gd [-- --only=feather,wood]

## The first tools and weapons in hand: icon name -> [label, yaw, pitch, roll, model].
const HAND: Dictionary = {
	"sword": ["Short Sword", 12.0, 6.0, -52.0, "gear/sword.glb"], "wand": ["Storm Wand", 12.0, 6.0, -42.0, "gear/wand.glb"],
	"axe": ["Stone Axe", 12.0, 6.0, -38.0, "tools/stone_axe.gltf"], "pickaxe": ["Stone Pickaxe", 12.0, 6.0, -38.0, "tools/stone_pickaxe.gltf"],
	"coin": ["Coins", 20.0, 38.0, 0.0, "gear/coins.glb"],
}
## Pictures of the menu buttons; the third one is the explorer's map: name -> [label, yaw, pitch, roll].
const MENU: Dictionary = {"backpack": ["Backpack", -24.0, 13.0, 0.0], "talent_book": ["Talent Book", -24.0, 10.0, -9.0]}
const SIZE: int = 128
const SUPER: int = 4
const SLOT: int = 148

var only: PackedStringArray = []


func _run() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			only = a.trim_prefix("--only=").split(",")
	sheet_name = "icons"
	var shown: Dictionary = {}
	for kit: Dictionary in [HAND, ITEMS, MATERIALS, PROVISIONS, WEAPONS, ARMOR, FINDS, CHESTS, PLANTS, STATIONS, MENU]:
		shown.merge(kit)
	models = shown
	cell = Vector2i.ONE * SIZE * SUPER
	var sheet: Image = Image.create(SLOT * 10, SLOT * ceili(shown.size() / 10.0), false, Image.FORMAT_RGBA8)
	sheet.fill(Color("#15181a"))
	var i: int = 0
	for id: String in shown:
		var path: String = ProjectSettings.globalize_path("res://assets/icons/%s.png" % id)
		if only.is_empty() or only.has(id):
			(await _icon(id)).save_png(path)
		var corner: Vector2i = Vector2i(i % 10, floori(i / 10.0)) * SLOT
		sheet.fill_rect(Rect2i(corner + Vector2i(4, 4), Vector2i.ONE * (SLOT - 8)), Color("#2a2e2e"))
		sheet.blend_rect(Image.load_from_file(path), Rect2i(0, 0, SIZE, SIZE), corner + Vector2i.ONE * 10)
		i += 1
	sheet.save_png(ProjectSettings.globalize_path("res://docs/wildwood/item_icons.png"))
	print("Icons done")
	quit()


func _model(id: String) -> Node3D:
	if MENU.has(id):
		return (load(MODELS + "items/%s.gltf" % id) as PackedScene).instantiate()
	return (load(MODELS + HAND[id][4]) as PackedScene).instantiate() if HAND.has(id) else super(id)


func turned(id: String) -> Basis:
	if MENU.has(id):
		return Basis(Vector3.BACK, deg_to_rad(MENU[id][3]))
	if id == "coin" or not HAND.has(id):
		return super(id)
	# Broader and shorter than they are: in a small slot the head must read, not the haft.
	var build: Vector3 = {"sword": Vector3(1.7, 0.9, 1.7), "wand": Vector3(1.4, 0.85, 1.4)}.get(id, Vector3(1.45, 0.72, 1.45))
	return Basis(Vector3.BACK, deg_to_rad(HAND[id][3])) * Basis(Vector3.UP, PI / 2) * Basis.from_scale(build)


func _icon(id: String, size: int = SIZE) -> Image:
	var vp: SubViewport = SubViewport.new()
	vp.size = cell
	vp.msaa_3d = Viewport.MSAA_4X
	vp.own_world_3d = true
	vp.transparent_bg = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var model: Node3D = _model(id)
	vp.add_child(model)
	model.basis = turned(id)
	var points: PackedVector3Array = []
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mi: MeshInstance3D = node as MeshInstance3D
		for s: int in mi.mesh.get_surface_count():
			points.append_array(mi.global_transform * (mi.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX] as PackedVector3Array))
			if mi.mesh.surface_get_material(s) is ShaderMaterial:  # jelly bends the picture behind it: there is none here
				var jelly: StandardMaterial3D = StandardMaterial3D.new()
				jelly.vertex_color_use_as_albedo = true
				jelly.albedo_color = Color(0.75, 0.9, 0.6, 0.72)
				jelly.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
				jelly.roughness = 0.12
				mi.set_surface_override_material(s, jelly)
	var box: AABB = AABB(points[0], Vector3.ZERO)
	for p: Vector3 in points:
		box = box.expand(p)
	var env: Environment = Environment.new()
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.75, 0.8, 0.86)
	env.ambient_light_energy = 0.75
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = env
	vp.add_child(we)
	for l: Array in [[Vector3(-42, -38, 0), Color("#ffe6c6"), 2.3], [Vector3(-25, 150, 0), Color("#9cc4ff"), 1.5]]:
		var sun: DirectionalLight3D = DirectionalLight3D.new()
		sun.rotation_degrees = l[0]
		sun.light_color = l[1]
		sun.light_energy = l[2]
		sun.shadow_enabled = l[2] > 2.0
		sun.directional_shadow_max_distance = box.size.length() * 8.0
		vp.add_child(sun)
	_frame(vp, points, box.get_center(), models[id][1], models[id][2])
	for f: int in 6:
		await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = vp.get_texture().get_image()
	vp.queue_free()
	image.convert(Image.FORMAT_RGBA8)
	var used: Rect2i = image.get_used_rect()
	var side: int = ceili(maxi(used.size.x, used.size.y) * 1.06)
	var square: Image = Image.create(side, side, false, Image.FORMAT_RGBA8)
	square.blit_rect(image, used, Vector2i((side - used.size.x) / 2.0, (side - used.size.y) / 2.0))
	square.fix_alpha_edges()
	if HAND.has(id):
		square.adjust_bcs(1.35, 1.1, 1.1)
	square.resize(size, size, Image.INTERPOLATE_LANCZOS)
	return square
