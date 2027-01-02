extends "res://tools/render/model_sheet.gd"
## Inventory icons photographed from the item models: assets/icons/<item id>.png (128 px, transparent),
## and all of them in inventory-like slots: docs/wildwood/item_icons.png. Needs a window and Forward+:
##   Godot --path . --always-on-top --script res://tools/render/item_icons.gd [-- --only=feather,wood]

## The first tools and weapons in hand: icon name -> [label, yaw, pitch, roll, model].
const HAND: Dictionary = {
	"sword": ["Short Sword", 12.0, 6.0, -52.0, "gear/sword.glb"], "wand": ["Storm Wand", 12.0, 6.0, -42.0, "gear/wand.glb"],
	"axe": ["Stone Axe", 12.0, 6.0, -38.0, "tools/stone_axe.gltf"], "pickaxe": ["Stone Pickaxe", 12.0, 6.0, -38.0, "tools/stone_pickaxe.gltf"],
	"building_hammer": ["Building Hammer", 12.0, 6.0, -38.0, "tools/building_hammer.gltf"],
	"coin": ["Coins", 20.0, 38.0, 0.0, "gear/coins.glb"],
}
## Pictures of the menu buttons; the third one is the explorer's map: name -> [label, yaw, pitch, roll].
const MENU: Dictionary = {"backpack": ["Backpack", -24.0, 13.0, 0.0], "talent_book": ["Talent Book", -24.0, 10.0, -9.0], "quest_journal": ["Journal", -24.0, 10.0, -9.0],
	"crafting": ["Crafting", 0.0, 6.0, 0.0]}
## Long thin things are drawn stouter than they are: in a small slot the head must read, not the shaft.
const BUILD: Dictionary[String, Vector3] = {
	"arrow": Vector3(2.5, 0.7, 2.5), "bow": Vector3(2.4, 0.72, 1.7), "staff": Vector3(1.65, 0.75, 1.65), "wand": Vector3(1.5, 0.8, 1.5),
	"spear": Vector3(2.2, 0.6, 2.2), "dagger": Vector3(1.2, 0.9, 1.2), "fang": Vector3(1.1, 0.9, 1.1), "maul": Vector3(1.35, 0.8, 1.35),
}
const SIZE: int = 128
const SUPER: int = 4
const SLOT: int = 148


func _run() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			only = a.trim_prefix("--only=").split(",")
	sheet_name = "icons"
	var shown: Dictionary = {}
	for kit: Dictionary in [HAND, ITEMS, MATERIALS, GLOAM, PROVISIONS, WEAPONS, ARMOR, FINDS, CHESTS, PLANTS, STATIONS, MENU]:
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
	if id == "crafting":  # a hammer and an axe crossed
		var both: Node3D = Node3D.new()
		for tool: Array in [["tools/building_hammer.gltf", 42.0, 0.09, PI / 2], ["tools/stone_axe.gltf", -42.0, -0.09, -PI / 2]]:
			var one: Node3D = (load(MODELS + tool[0]) as PackedScene).instantiate()
			var box: AABB = (one.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh.get_aabb()
			one.basis = Basis(Vector3.BACK, deg_to_rad(tool[1])) * Basis(Vector3.UP, tool[3]) * Basis.from_scale(Vector3(1.6, 1.0, 1.6) * (0.8 / box.size.y))
			one.position = Vector3(0, 0, tool[2]) - one.basis * box.get_center()
			both.add_child(one)
		return both
	if MENU.has(id):
		return (load(MODELS + "items/%s.gltf" % id) as PackedScene).instantiate()
	return (load(MODELS + HAND[id][4]) as PackedScene).instantiate() if HAND.has(id) else super(id)


func turned(id: String) -> Basis:
	if MENU.has(id):
		return Basis(Vector3.BACK, deg_to_rad(MENU[id][3]))
	if WEAPONS.has(id) and (WEAPONS[id] as Array).size() > 3:
		var last: String = id.get_slice("_", id.get_slice_count("_") - 1)
		return super(id) * Basis.from_scale(BUILD.get(last, Vector3(1.4, 0.8, 1.4)))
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
		if id.ends_with("_gloves"):  # one of the pair: both are an arm's span apart
			mi.mesh = _one_side(mi.mesh)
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
	var path: String = "res://data/items/%s.tres" % id
	if ResourceLoader.exists(path) and (load(path) as ItemDefinition).glow.a > 0.0:
		square = _halo(square, (load(path) as ItemDefinition).glow)
	square.resize(size, size, Image.INTERPOLATE_LANCZOS)
	return square


## A thing that shines by itself: small in the middle of its own light.
func _halo(thing: Image, glow: Color) -> Image:
	var side: int = thing.get_width() * 2
	var out: Image = Image.create(side, side, false, Image.FORMAT_RGBA8)
	var c: Vector2 = Vector2.ONE * side * 0.5
	for y: int in side:
		for x: int in side:
			var d: float = Vector2(x, y).distance_to(c) / (side * 0.5)
			var a: float = clampf(1.0 - d, 0.0, 1.0)
			a = 0.95 * pow(a, 1.5) + 0.3 * pow(clampf(1.0 - d * 2.0, 0.0, 1.0), 1.2)
			var tint: Color = glow.lerp(Color.WHITE, clampf(1.0 - d * 3.0, 0.0, 1.0) * 0.4)
			out.set_pixel(x, y, Color(tint, clampf(a, 0.0, 1.0)))
	var w: int = thing.get_width()
	out.blend_rect(thing, Rect2i(0, 0, w, w), Vector2i(side / 4, side / 4))
	for ray: int in 4:  # four soft rays, the sparkle of a star
		var dir: Vector2 = Vector2.from_angle(ray * PI / 2.0)
		for t: int in int(side * 0.48):
			var p: Vector2 = c + dir * t
			var fade: float = 1.0 - float(t) / (side * 0.48)
			for k: int in range(-2, 3):
				var q: Vector2i = Vector2i(p + dir.orthogonal() * k)
				var was: Color = out.get_pixelv(q)
				var add: float = fade * fade * (1.0 - absf(k) / 3.0) * 0.8
				out.set_pixelv(q, Color(was.lerp(Color.WHITE, add), maxf(was.a, add)))
	return out


## The half of a mesh at x > 0.
func _one_side(mesh: Mesh) -> Mesh:
	var out: ArrayMesh = ArrayMesh.new()
	for s: int in mesh.get_surface_count():
		var a: Array = mesh.surface_get_arrays(s)
		a[Mesh.ARRAY_BONES] = null
		a[Mesh.ARRAY_WEIGHTS] = null
		var at: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var all: PackedInt32Array = a[Mesh.ARRAY_INDEX]
		var kept: PackedInt32Array = []
		for i: int in range(0, all.size(), 3):
			if at[all[i]].x > 0.0:
				kept.append_array([all[i], all[i + 1], all[i + 2]])
		if kept.is_empty():
			continue
		var used: Dictionary = {}  # the box of the icon is measured over the points: only those that are left
		for i: int in kept:
			used[i] = true
		for i: int in at.size():
			if not used.has(i):
				at[i] = at[kept[0]]
		a[Mesh.ARRAY_VERTEX] = at
		a[Mesh.ARRAY_INDEX] = kept
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		out.surface_set_material(out.get_surface_count() - 1, mesh.surface_get_material(s))
	return out
