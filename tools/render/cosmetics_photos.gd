extends SceneTree
## Photographs of the bonus cosmetics (tools/blender/cosmetics.py) on the hero in a wood at night (needs a window):
##   godot --path . --script res://tools/render/cosmetics_photos.gd -- --out=/abs/dir [--do=cards,looks,friends] [--only=stag_mask,stag_]
## cards = every piece from two sides, looks = a whole theme worn at once (front and back), friends = spirit animals.
## What is not imported yet (a proposal) is read straight from its folder.

const MODELS: String = "res://assets/source_models/cosmetics"
const HERO: String = "res://assets/source_models/hero/wanderer.gltf"
const SPIRIT: Shader = preload("res://assets/shaders/fx/spirit.gdshader")
const FOLIAGE: Shader = preload("res://assets/shaders/world/foliage_static.gdshader")
const SURFACE: Shader = preload("res://assets/shaders/world/surface.gdshader")
const PHOTO: Vector2i = Vector2i(760, 940)
const LOOK: Vector2i = Vector2i(1700, 1180)
## Slot -> two views: [turn of the hero, height of the middle, metres seen, sideways]
const VIEWS: Dictionary = {
	"body": [[-24.0, 1.02, 2.35, 0.0], [156.0, 1.02, 2.35, 0.0]],
	"head": [[-24.0, 1.8, 1.12, 0.0], [-112.0, 1.8, 1.12, 0.0]],
	"shoulders": [[-14.0, 1.56, 1.35, 0.0], [150.0, 1.56, 1.35, 0.0]],
	"back": [[158.0, 1.14, 2.55, 0.0], [-30.0, 1.14, 2.55, 0.0]],
}
const SLOTS: Dictionary = {"body": "Outfit", "head": "Head", "shoulders": "Shoulders", "back": "Back", "weapon": "Weapon", "bow": "Bow", "shield": "Shield"}

var out: String = ""
var only: PackedStringArray = []
var catalog: Dictionary = {}
var stage: SubViewport
var camera: Camera3D
var dim: float = 1.0  # a whole theme worn at once has many lights
var _materials: Dictionary = {}


func _init() -> void:
	var todo: PackedStringArray = ["cards", "looks", "friends"]
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out = a.trim_prefix("--out=")
		if a.begins_with("--only="):
			only = a.trim_prefix("--only=").split(",")
		if a.begins_with("--do="):
			todo = a.trim_prefix("--do=").split(",")
	await process_frame
	var recs: Array[Dictionary] = []
	for f: String in DirAccess.get_files_at(MODELS):
		if f.ends_with(".json"):
			recs.append(JSON.parse_string(FileAccess.get_file_as_string(MODELS.path_join(f))) as Dictionary)
	recs.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a["order"] < b["order"])
	for r: Dictionary in recs:
		catalog[r["id"]] = r
	_build_stage()
	for f: int in 4:
		await process_frame
	if todo.has("cards"):
		for id: String in catalog:
			if _wanted(id):
				await _card(catalog[id])
	if todo.has("looks"):
		var themes: Dictionary = {}
		for id: String in catalog:
			var t: String = catalog[id]["theme"]
			if id.begins_with("widow_"):
				themes.get_or_add("The Widow", []).append(catalog[id])
			elif t != "Curiosities":
				themes.get_or_add(t, []).append(catalog[id])
		for t: String in themes:
			if only.is_empty() or themes[t].any(func(r: Dictionary) -> bool: return _wanted(r["id"])):
				await _look(t, themes[t])
	if todo.has("friends"):
		await _friends()
	quit()


func _wanted(id: String) -> bool:
	if only.is_empty():
		return true
	for o: String in only:
		if id == o or (o.ends_with("_") and id.begins_with(o)):
			return true
	return false


# ---------------------------------------------------------------- the wood

func _build_stage() -> void:
	stage = SubViewport.new()
	stage.size = PHOTO
	stage.msaa_3d = Viewport.MSAA_4X
	stage.own_world_3d = true
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(stage)
	var env: Environment = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("#0d1719")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.55, 0.72, 0.8)
	env.ambient_light_energy = 0.42
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.1
	env.ssao_enabled = true
	env.glow_enabled = true
	env.glow_intensity = 0.9
	env.glow_bloom = 0.02
	env.glow_hdr_threshold = 1.0
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_DEPTH
	env.fog_light_color = Color("#14262a")
	env.fog_depth_begin = 8.0
	env.fog_depth_end = 30.0
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = env
	stage.add_child(we)
	for l: Array in [[Vector3(-34, -38, 0), Color("#ffe6c4"), 1.35, true], [Vector3(-28, 145, 0), Color("#86c2e8"), 1.25, false], [Vector3(-10, 50, 0), Color("#bcd8e8"), 0.35, false]]:
		var sun: DirectionalLight3D = DirectionalLight3D.new()
		sun.rotation_degrees = l[0]
		sun.light_color = l[1]
		sun.light_energy = l[2]
		sun.shadow_enabled = l[3]
		sun.directional_shadow_max_distance = 25.0
		stage.add_child(sun)
	var ground: MeshInstance3D = MeshInstance3D.new()
	var plane: PlaneMesh = PlaneMesh.new()
	plane.size = Vector2(80, 80)
	ground.mesh = plane
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.albedo_texture = load("res://assets/textures/ground/forest_floor.png")
	mat.albedo_color = Color(0.5, 0.56, 0.5)
	mat.uv1_scale = Vector3(32, 32, 32)
	mat.roughness = 0.95
	ground.mesh.surface_set_material(0, mat)
	stage.add_child(ground)
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 5
	for t: Array in [["oak_01", -4.6, -7.5], ["pine_02", 3.6, -8.5], ["spruce_01", -1.4, -13.0], ["spruce_03", 7.4, -12.0], ["pine_01", -9.0, -12.5], ["beech_01", 1.6, -17.0], ["spruce_02", -6.0, -18.0], ["pine_03", 11.0, -17.0], ["mossy_stone_01", 2.3, -4.2], ["fern_01", -2.1, -3.0], ["fern_02", 1.5, -3.4], ["fern_03", 3.4, -2.4], ["fern_01", -3.6, -4.0], ["fern_02", -0.8, -4.6], ["giant_cap_01", -7.6, -9.0], ["stump_01", -2.9, -5.4]]:
		_plant(t[0], Vector3(t[1], 0, t[2]), rng)
	for i: int in 46:
		var p: Vector3 = Vector3(rng.randf_range(-7, 7), 0, rng.randf_range(-9, -1.5))
		_plant(["grass_01", "grass_02", "grass_tall_01", "fern_03"][i % 4], p, rng)
	camera = Camera3D.new()
	camera.fov = 24.0
	stage.add_child(camera)
	camera.make_current()


func _plant(model: String, at: Vector3, rng: RandomNumberGenerator) -> void:
	var path: String = "res://assets/source_models/wildwood/%s.gltf" % model
	if not ResourceLoader.exists(path):
		return
	var n: Node3D = (load(path) as PackedScene).instantiate()
	stage.add_child(n)
	n.position = at
	n.rotation.y = rng.randf() * TAU
	for m: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		for i: int in m.mesh.get_surface_count():
			var src: Material = m.mesh.surface_get_material(i)
			var key: String = src.resource_name if src else "none"
			if key.contains("glow") or key.contains("gloss"):
				continue
			if not _materials.has(key):
				var sm: ShaderMaterial = ShaderMaterial.new()
				sm.shader = FOLIAGE if key.contains("foliage") else SURFACE
				sm.set_shader_parameter("albedo_tex", (src as BaseMaterial3D).albedo_texture if src is BaseMaterial3D else null)
				if not key.contains("foliage"):
					sm.set_shader_parameter("roughness", 0.85)
				_materials[key] = sm
			m.set_surface_override_material(i, _materials[key])


func _aim(middle: Vector3, height: float, pitch: float = 3.0) -> void:
	var far: float = height * 0.5 / tan(deg_to_rad(camera.fov * 0.5))
	camera.look_at_from_position(middle + Vector3(0, sin(deg_to_rad(pitch)), cos(deg_to_rad(pitch))) * far, middle)


# ---------------------------------------------------------------- the pieces

func _model(id: String) -> Node3D:
	var made: String = MODELS.path_join(id + ".gltf")
	if ResourceLoader.exists(made):  # as the game has it: bones go by their names (read raw, they go by number)
		return (load(made) as PackedScene).instantiate() as Node3D
	var doc: GLTFDocument = GLTFDocument.new()
	var state: GLTFState = GLTFState.new()
	state.use_named_skin_binds = true
	doc.append_from_file(ProjectSettings.globalize_path(MODELS.path_join(id + ".gltf")), state)
	return doc.generate_scene(state) as Node3D


static func _ghosts(node: Node, tint: Color = Color.WHITE) -> void:
	for m: Node in ([node] if node is MeshInstance3D else []) + node.find_children("*", "MeshInstance3D", true, false):
		var mesh: MeshInstance3D = m as MeshInstance3D
		for i: int in mesh.mesh.get_surface_count():
			var src: Material = mesh.mesh.surface_get_material(i)
			if src != null and src.resource_name == "ghost":
				var sm: ShaderMaterial = ShaderMaterial.new()
				sm.shader = SPIRIT
				sm.set_shader_parameter("tint", tint)
				mesh.set_surface_override_material(i, sm)


func _hero(yaw: float) -> Node3D:
	var hero: Node3D = (load(HERO) as PackedScene).instantiate()
	stage.add_child(hero)
	hero.rotation_degrees.y = yaw
	(hero.find_child("Cloak", true, false) as MeshInstance3D).visible = false
	var player: AnimationPlayer = hero.find_child("AnimationPlayer", true, false) as AnimationPlayer
	player.play("idle")
	player.seek(0.4, true)
	player.pause()
	return hero


## Blender's (x, y, z) -> Godot's.
static func _there(p: Array) -> Vector3:
	return Vector3(p[0], p[2], -float(p[1]))


func _light(parent: Node3D, r: Dictionary) -> void:
	var c: Color = Color(r["light"][0], r["light"][1], r["light"][2]).linear_to_srgb()
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = hash(r["id"])
	for p: Array in r["at"]:
		var l: OmniLight3D = OmniLight3D.new()
		l.light_color = c
		l.light_energy = 0.55 * float(r["power"]) * dim
		l.omni_range = 2.2
		l.omni_attenuation = 1.3
		l.position = _there(p)
		parent.add_child(l)
		if not r["motes"]:
			continue
		for k: int in 9:
			var dot: MeshInstance3D = MeshInstance3D.new()
			var q: SphereMesh = SphereMesh.new()
			q.radius = rng.randf_range(0.0022, 0.0055)
			q.height = q.radius * 2.0
			q.radial_segments = 8
			q.rings = 4
			var m: StandardMaterial3D = StandardMaterial3D.new()
			m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			m.albedo_color = Color(c.r * 2.6, c.g * 2.6, c.b * 2.6)
			q.material = m
			dot.mesh = q
			dot.position = l.position + Vector3(rng.randfn(0, 0.22), rng.randfn(0.06, 0.2), rng.randfn(0, 0.22))
			dot.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			parent.add_child(dot)


func _wear(hero: Node3D, r: Dictionary) -> void:
	var skeleton: Skeleton3D = hero.find_child("Skeleton3D", true, false) as Skeleton3D
	for own: String in r["hides"]:
		var hidden: MeshInstance3D = skeleton.get_node_or_null(own) as MeshInstance3D
		if hidden:
			hidden.visible = false
	var source: Node3D = _model(r["id"])
	for node: Node in source.find_children("*", "MeshInstance3D", true, false):
		var mesh: MeshInstance3D = node as MeshInstance3D
		mesh.get_parent().remove_child(mesh)
		mesh.owner = null
		skeleton.add_child(mesh)
		mesh.skeleton = NodePath("..")
		_ghosts(mesh)
	source.free()
	_light(hero, r)


func _hold(hero: Node3D, r: Dictionary, left: bool = false) -> void:
	var skeleton: Skeleton3D = hero.find_child("Skeleton3D", true, false) as Skeleton3D
	left = left or r["slot"] != "weapon"
	var hand: String = "hand.L" if left else "hand.R"
	var bone: BoneAttachment3D = BoneAttachment3D.new()
	skeleton.add_child(bone)
	bone.bone_name = hand
	var model: Node3D = _model(r["id"])
	bone.add_child(model)
	_ghosts(model)
	_light(model, r)
	var turn: float = {"weapon": 70.0, "bow": -75.0, "shield": 38.0}[r["slot"]]
	var pose: Transform3D = hero.global_transform * skeleton.transform * skeleton.get_bone_global_pose(skeleton.find_bone(hand))
	var lean: Basis = Basis(Vector3.RIGHT, deg_to_rad(0.0 if r["slot"] != "weapon" or _long(model) else 38.0))
	model.transform = Transform3D(pose.basis.orthonormalized().inverse() * hero.global_basis * lean * Basis(Vector3.UP, deg_to_rad(turn)), Vector3(-0.016 if left else 0.016, 0.09, 0.0))


func _box(node: Node3D) -> AABB:
	var box: AABB = AABB()
	var first: bool = true
	for m: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		box = m.mesh.get_aabb() if first else box.merge(m.mesh.get_aabb())
		first = false
	return box


## A staff or polearm: it stands on the ground beside him.
func _long(model: Node3D) -> bool:
	return _box(model).position.y < -0.6


# ---------------------------------------------------------------- pictures

func _snap(size: Vector2i) -> Image:
	stage.size = size
	for f: int in 4:
		await process_frame
	await RenderingServer.frame_post_draw
	return stage.get_texture().get_image()


## Photos side by side with their words under them.
func _paper(photos: Array[Image], title: String, small: String, file: String, tint: Color) -> void:
	var w: int = 0
	var tall: int = photos[0].get_height()
	for p: Image in photos:
		w += p.get_width() + 6
	var vp: SubViewport = SubViewport.new()
	vp.size = Vector2i(w - 6, tall + 84)
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var bg: ColorRect = ColorRect.new()
	bg.color = Color("#0b1112")
	bg.size = Vector2(vp.size)
	vp.add_child(bg)
	var x: int = 0
	for p: Image in photos:
		var t: TextureRect = TextureRect.new()
		t.texture = ImageTexture.create_from_image(p)
		t.position = Vector2(x, 0)
		vp.add_child(t)
		x += p.get_width() + 6
	for l: Array in [[title, 34, Color("#e2d7ba"), 8.0], [small, 18, tint.lerp(Color("#a9a48f"), 0.45), 52.0]]:
		var label: Label = Label.new()
		label.text = l[0]
		var f: SystemFont = SystemFont.new()
		f.font_names = PackedStringArray(["Palatino", "Georgia", "serif"])
		label.add_theme_font_override("font", f)
		label.add_theme_font_size_override("font_size", l[1])
		label.add_theme_color_override("font_color", l[2])
		label.position = Vector2(20, tall + l[3])
		vp.add_child(label)
	for f: int in 3:
		await process_frame
	await RenderingServer.frame_post_draw
	vp.get_texture().get_image().save_jpg(out.path_join(file + ".jpg"), 0.92)
	print("Picture: ", file)
	vp.queue_free()


func _tint(r: Dictionary) -> Color:
	return Color(r["light"][0], r["light"][1], r["light"][2]).linear_to_srgb()


func _card(r: Dictionary) -> void:
	var photos: Array[Image] = []
	if VIEWS.has(r["slot"]):
		for v: Array in VIEWS[r["slot"]]:
			var hero: Node3D = _hero(v[0])
			_wear(hero, r)
			_aim(Vector3(v[3], v[1], 0), v[2])
			photos.append(await _snap(PHOTO))
			hero.free()
	else:
		var model: Node3D = _model(r["id"])
		stage.add_child(model)
		_ghosts(model)
		_light(model, r)
		model.rotation_degrees.y = -16.0 if r["slot"] == "shield" else 66.0
		var box: AABB = _box(model)
		var wide: float = maxf(box.size.x, box.size.z)
		var tall: float = maxf(box.size.y * 1.1, wide * 1.3)
		model.position.y = 0.5 - box.position.y
		_aim(Vector3(0, 0.5 + box.size.y * 0.5, 0), tall)
		photos.append(await _snap(PHOTO))
		if box.size.y > 1.0:  # a closer look at its head
			var near: float = maxf(wide * 1.35, 0.62)
			_aim(Vector3(0, model.position.y + box.end.y - near * 0.46, 0), near)
			photos.append(await _snap(PHOTO))
		model.free()
		var hero: Node3D = _hero(-28.0 if r["slot"] == "weapon" else 24.0)
		_hold(hero, r)
		_aim(Vector3(0, 1.12, 0), 2.6)
		photos.append(await _snap(PHOTO))
		hero.free()
	await _paper(photos, r["title"], "%s  ·  %s  ·  %d triangles" % [r["theme"], SLOTS[r["slot"]], r["triangles"]], "%s_%s" % [r["slot"], r["id"]], _tint(r))


func _look(theme: String, recs: Array) -> void:
	var people: Array[Node3D] = []
	dim = 0.4
	for i: int in 2:
		var hero: Node3D = _hero(-20.0 if i == 0 else 156.0)
		hero.position.x = -0.92 if i == 0 else 0.92
		people.append(hero)
		var weapons: Array = []
		for r: Dictionary in recs:
			if VIEWS.has(r["slot"]):
				_wear(hero, r)
			else:
				weapons.append(r)
		if not weapons.is_empty():
			_hold(hero, weapons[mini(i, weapons.size() - 1)])
	dim = 1.0
	_aim(Vector3(0, 1.22, 0), 2.75)
	var photos: Array[Image] = [await _snap(LOOK)]
	for p: Node3D in people:
		p.free()
	var names: PackedStringArray = []
	for r: Dictionary in recs:
		names.append(r["title"])
	await _paper(photos, theme, "  ·  ".join(names), "look_" + theme.to_snake_case(), _tint(recs[0]))


## Spirit companions: the creatures the game already has, small and made of light.
func _friends() -> void:
	const FRIENDS: Array = [["deer", "Little White Stag", 0.5, Color("#8ff5dc")], ["wolf", "Moon Cub", 0.55, Color("#8dbfff")], ["rabbit", "Foxfire Hare", 1.0, Color("#ff9a4a")], ["bear", "Verdant Bear Cub", 0.38, Color("#7af08a")], ["wild_boar", "Blight Piglet", 0.42, Color("#b4f03a")], ["giant_spider", "Dream Weaver", 0.3, Color("#b48aff")]]
	for i: int in FRIENDS.size():
		var hero: Node3D = _hero(-20.0)
		hero.position.x = -0.42
		var pet: Node3D = (load("res://assets/source_models/creatures/%s.gltf" % FRIENDS[i][0]) as PackedScene).instantiate()
		stage.add_child(pet)
		pet.scale = Vector3.ONE * float(FRIENDS[i][2])
		pet.position = Vector3(0.55, 0, 0.25)
		pet.rotation_degrees.y = -42.0
		var c: Color = FRIENDS[i][3]
		var player: AnimationPlayer = pet.find_child("AnimationPlayer", true, false) as AnimationPlayer
		if player != null and player.has_animation("idle"):
			player.play("idle")
			player.seek(0.3, true)
			player.pause()
		var sm: ShaderMaterial = ShaderMaterial.new()
		sm.shader = SPIRIT
		sm.set_shader_parameter("tint", c)
		sm.set_shader_parameter("body", 0.3)
		sm.set_shader_parameter("plain", 1.0)
		sm.set_shader_parameter("energy", 1.5)
		for m: MeshInstance3D in pet.find_children("*", "MeshInstance3D", true, false):
			m.material_override = sm
		var lin: Color = c.srgb_to_linear()
		var r: Dictionary = {"id": FRIENDS[i][0], "light": [lin.r, lin.g, lin.b], "power": 1.6, "motes": true, "at": [[0.0, 0.0, 0.5], [0.0, 0.0, 0.9]]}
		var lamp: Node3D = Node3D.new()
		stage.add_child(lamp)
		lamp.position = pet.position
		_light(lamp, r)
		_aim(Vector3(0.05, 0.98, 0), 2.3)
		var photos: Array[Image] = [await _snap(Vector2i(940, 940))]
		hero.free()
		pet.free()
		lamp.free()
		await _paper(photos, FRIENDS[i][1], "Curiosities  ·  Companion", "friend_%d_%s" % [i + 1, FRIENDS[i][0]], c)
