extends SceneTree
## Pictures of one line of gear in its four tiers, for approval (needs a window):
##   godot --path . --always-on-top --script res://tools/render/gear_tiers.gd -- --out=/abs/dir [--lines=staves,wands,clubs,swords,daggers,bows,shields,magic,heavy,light] [--views=front,back,close,moves]
## It knows the models only, not the items, so a line can be judged before it is in the game.

const TIERS: Array[String] = ["Common", "Uncommon", "Rare", "Epic"]
const TIER_COLORS: Array[Color] = [Color("#b9b4a6"), Color("#7fa35a"), Color("#5f8fc0"), Color("#a274c8")]
## line -> [its four weapons, metres seen, height of the middle, yaw]
const WEAPONS: Dictionary = {
	"staves": [[["wooden_staff", "Wooden Staff"], ["runed_staff", "Runed Staff"], ["ancient_staff", "Ancient Staff"], ["forestheart_staff", "Forestheart Staff"]], 2.35, 0.08, 68.0],
	"staves_close": [[["wooden_staff", "Wooden Staff"], ["runed_staff", "Runed Staff"], ["ancient_staff", "Ancient Staff"], ["forestheart_staff", "Forestheart Staff"]], 1.12, 0.8, 68.0],
	"wands": [[["wooden_wand", "Wooden Wand"], ["reinforced_wand", "Reinforced Wand"], ["wildwood_wand", "Wildwood Wand"], ["forestheart_wand", "Forestheart Wand"]], 0.98, 0.1, 68.0],
	"clubs": [[["wooden_club", "Wooden Club"], ["reinforced_club", "Reinforced Club"], ["bonecrusher", "Bonecrusher"], ["guardian_maul", "Guardian Maul"]], 1.6, 0.26, 68.0],
	"swords": [[["copper_sword", "Copper Sword"], ["forged_copper_sword", "Forged Copper Sword"], ["ironbark_sword", "Ironbark Sword"], ["guardian_blade", "Guardian Blade"]], 1.5, 0.45, 68.0],
	"daggers": [[["copper_dagger", "Copper Dagger"], ["forged_copper_dagger", "Forged Copper Dagger"], ["ironbark_dagger", "Ironbark Dagger"], ["guardian_fang", "Guardian Fang"]], 0.76, 0.16, 68.0],
	"bows": [[["hunting_bow", "Hunting Bow"], ["reinforced_bow", "Reinforced Bow"], ["stalker_bow", "Stalker Bow"], ["forestheart_bow", "Forestheart Bow"]], 2.05, 0.0, 62.0],
	"shields": [[["bone_shield", "Bone Shield"], ["reinforced_bone_shield", "Reinforced Bone Shield"], ["ironwood_shield", "Ironwood Shield"], ["guardian_shield", "Guardian Shield"]], 1.68, 0.12, -16.0]}
## line -> [its four sets, what they hold in the right hand, in the left hand, for a portrait, clips of the moving picture]
const SETS: Dictionary = {
	"magic": [[["druid_armor", "Druid Armor"], ["wildwood_druid", "Wildwood Druid"], ["ancient_druid", "Ancient Druid"], ["forestheart_druid", "Forestheart Druid"]], "staves", "", "wands", ["walk", "run", "zap", "run"]],
	"heavy": [[["iron_armor", "Iron Armor"], ["reinforced_iron", "Reinforced Iron"], ["guardian_iron", "Guardian Iron"], ["forest_guardian", "Forest Guardian"]], "swords", "shields", "clubs", ["walk", "run", "slash", "run"]],
	"light": [[["scout_armor", "Scout Armor"], ["reinforced_scout", "Reinforced Scout"], ["shadow_scout", "Shadow Scout"], ["forest_stalker", "Forest Stalker"]], "", "bows", "daggers", ["walk", "run", "slash", "run"]]}
const HERO: String = "res://assets/source_models/hero/wanderer.gltf"
const SIZE: Vector2i = Vector2i(2400, 1350)

var out: String = ""


func _init() -> void:
	var lines: PackedStringArray = PackedStringArray(WEAPONS.keys() + SETS.keys())
	var views: PackedStringArray = ["front", "back", "close", "moves"]
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out = a.trim_prefix("--out=")
		if a.begins_with("--lines="):
			lines = a.trim_prefix("--lines=").split(",")
		if a.begins_with("--views="):
			views = a.trim_prefix("--views=").split(",")
	await process_frame
	for line: String in lines:
		if WEAPONS.has(line):
			await _weapons(line)
			continue
		var s: Array = SETS[line]
		var still: Array = [0.4, 0.4, 0.4, 0.4]
		if views.has("front"):
			await _heroes(line + "_sets", s[0], 0.0, "idle", still, 1.14, 2.75, s[1], s[2])
		if views.has("back"):
			await _heroes(line + "_sets_back", s[0], 158.0, "idle", still, 1.14, 2.75, "", "")
		if views.has("close"):
			for i: int in 4:
				await _heroes("%s_close_%d" % [line, i + 1], s[0], -22.0, "idle", [0.4], 1.62, 1.25, s[3], "", [i])
		if views.has("moves"):
			await _heroes(line + "_moves", s[0], 35.0, "", [0.25, 0.3, 0.2 if s[4][2] == "slash" else 0.35, 0.45], 1.35, 3.6, s[1], s[2], [0, 1, 2, 3], s[4])
	quit()


func _stage(size: Vector2i, radius: float) -> SubViewport:
	var vp: SubViewport = SubViewport.new()
	vp.size = size
	vp.msaa_3d = Viewport.MSAA_8X
	vp.own_world_3d = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var env: Environment = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("#0e1316")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.62, 0.72, 0.82)
	env.ambient_light_energy = 0.4
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.ssao_enabled = true
	env.glow_enabled = true
	env.glow_intensity = 0.7
	env.glow_bloom = 0.04
	env.fog_enabled = true
	env.fog_light_color = Color("#0e1316")
	env.fog_mode = Environment.FOG_MODE_DEPTH
	env.fog_depth_begin = radius * 3.2
	env.fog_depth_end = radius * 8.0
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = env
	vp.add_child(we)
	for l: Array in [[Vector3(-38, -42, 0), Color("#ffe2bb"), 2.0, true], [Vector3(-32, 140, 0), Color("#8fbcff"), 1.3, false], [Vector3(-12, 48, 0), Color("#cfe0ff"), 0.5, false]]:
		var sun: DirectionalLight3D = DirectionalLight3D.new()
		sun.rotation_degrees = l[0]
		sun.light_color = l[1]
		sun.light_energy = l[2]
		sun.shadow_enabled = l[3]
		sun.directional_shadow_max_distance = radius * 8.0
		vp.add_child(sun)
	return vp


func _ground(vp: SubViewport) -> void:
	var ground: MeshInstance3D = MeshInstance3D.new()
	var plane: PlaneMesh = PlaneMesh.new()
	plane.size = Vector2(60, 60)
	ground.mesh = plane
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.albedo_texture = load("res://assets/textures/ground/forest_floor.png")
	mat.albedo_color = Color(0.6, 0.6, 0.6)
	mat.uv1_scale = Vector3(24, 24, 24)
	mat.roughness = 0.95
	ground.mesh.surface_set_material(0, mat)
	vp.add_child(ground)


## A camera that sees `height` metres round `middle`.
func _camera(vp: SubViewport, middle: Vector3, height: float, pitch: float = 4.0) -> void:
	var cam: Camera3D = Camera3D.new()
	cam.fov = 22.0
	vp.add_child(cam)
	cam.make_current()
	var far: float = height * 0.5 / tan(deg_to_rad(11.0))
	cam.look_at_from_position(middle + Vector3(0, sin(deg_to_rad(pitch)), cos(deg_to_rad(pitch))) * far, middle)


func _caption(vp: SubViewport, index: int, text: String, x: float, width: float, triangles: int) -> void:
	var y: float = vp.size.y - 118.0
	for s: Array in [[TIERS[index], 24, TIER_COLORS[index]], [text, 38, Color("#d8ccb0")], ["%d triangles" % triangles, 19, Color("#8d8672")]]:
		var label: Label = Label.new()
		label.text = s[0]
		label.add_theme_font_size_override("font_size", s[1])
		label.add_theme_color_override("font_color", s[2])
		label.add_theme_constant_override("outline_size", 8)
		label.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.6))
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		label.position = Vector2(x - width * 0.5, y)
		label.size = Vector2(width, 40)
		vp.add_child(label)
		y += s[1] * 1.25


func _save(vp: SubViewport, file: String) -> void:
	for f: int in 10:
		await process_frame
	await RenderingServer.frame_post_draw
	vp.get_texture().get_image().save_png(out.path_join(file + ".png"))
	print("Picture: ", out.path_join(file + ".png"))
	vp.queue_free()


func _triangles(node: Node) -> int:
	var total: int = 0
	for m: Node in node.find_children("*", "MeshInstance3D", true, false):
		total += floori((m as MeshInstance3D).mesh.get_faces().size() / 3.0)
	return total


## Four weapons upright side by side, their flat side to the camera.
func _weapons(file: String) -> void:
	var line: Array = WEAPONS[file][0]
	var height: float = WEAPONS[file][1]
	var middle: float = WEAPONS[file][2]
	var vp: SubViewport = _stage(SIZE, 4.0)
	for i: int in line.size():
		var model: Node3D = (load("res://assets/source_models/weapons/%s.gltf" % line[i][0]) as PackedScene).instantiate()
		vp.add_child(model)
		var gap: float = height * SIZE.x / SIZE.y / line.size()
		model.position.x = (i - (line.size() - 1) * 0.5) * gap
		model.rotation_degrees.y = WEAPONS[file][3]
		_caption(vp, i, line[i][1], SIZE.x * (i + 0.5) / line.size(), 560, _triangles(model))
	_camera(vp, Vector3(0, middle - height * 0.045, 0), height)
	await _save(vp, file)


func _heroes(file: String, sets: Array, yaw: float, anim: String, at: Array, middle: float, height: float, right: String, left: String, who: Array = [0, 1, 2, 3], clips: Array = []) -> void:
	var size: Vector2i = SIZE if who.size() > 1 else Vector2i(1200, 1200)
	var vp: SubViewport = _stage(size, 5.0)
	_ground(vp)
	var gap: float = height * size.x / size.y / who.size()
	for i: int in who.size():
		var set_id: String = sets[who[i]][0]
		var hero: Node3D = (load(HERO) as PackedScene).instantiate()
		vp.add_child(hero)
		hero.position.x = (i - (who.size() - 1) * 0.5) * gap
		hero.rotation_degrees.y = yaw + (0.0 if yaw != 0.0 else -10.0)
		var triangles: int = dress(hero, set_id)
		var player: AnimationPlayer = hero.find_child("AnimationPlayer", true, false) as AnimationPlayer
		var clip: String = anim if clips.is_empty() else clips[i]
		if player.has_animation(clip):
			player.play(clip)
			player.seek(at[i], true)
			player.pause()
		else:
			print("No clip ", clip, " in ", player.get_animation_list())
		if right != "":
			_hold(hero, WEAPONS[right][0][who[i]][0], right == "staves" and clips.is_empty())
		if left != "":
			_hold(hero, WEAPONS[left][0][who[i]][0], true, "hand.L", 38.0 if left == "shields" else -75.0)
		_caption(vp, who[i], sets[who[i]][1], size.x * (i + 0.5) / who.size(), 600, triangles)
	_camera(vp, Vector3(0, middle, 0), height, 5.0)
	await _save(vp, file)


## Puts all five pieces of a set on; returns their triangles.
static func dress(hero: Node3D, set_id: String) -> int:
	var skeleton: Skeleton3D = hero.find_child("Skeleton3D", true, false) as Skeleton3D
	for own: String in ["Torso", "Belt", "Arms", "Cloak", "Legs", "Boots", "Hands"]:
		(skeleton.get_node(own) as MeshInstance3D).visible = false
	var total: int = 0
	var source: Node = (load("res://assets/source_models/armor/%s.gltf" % set_id) as PackedScene).instantiate()
	for node: Node in source.find_children("*", "MeshInstance3D", true, false):
		var mesh: MeshInstance3D = node as MeshInstance3D
		mesh.get_parent().remove_child(mesh)
		mesh.owner = null
		skeleton.add_child(mesh)
		mesh.skeleton = NodePath("..")
		total += floori(mesh.mesh.get_faces().size() / 3.0)
	source.free()
	return total


## Into a hand as Player3D does; `upright` = stands beside him whatever the hand does, turned by `turn`.
func _hold(hero: Node3D, id: String, upright: bool, hand: String = "hand.R", turn: float = 70.0) -> void:
	var skeleton: Skeleton3D = hero.find_child("Skeleton3D", true, false) as Skeleton3D
	var bone: BoneAttachment3D = BoneAttachment3D.new()
	skeleton.add_child(bone)
	bone.bone_name = hand
	var model: Node3D = (load("res://assets/source_models/weapons/%s.gltf" % id) as PackedScene).instantiate()
	bone.add_child(model)
	var grip: Transform3D = Transform3D(Basis.from_euler(Vector3(deg_to_rad(-90.0), 0.0, 0.0)), Vector3(0.016 if hand == "hand.R" else -0.016, 0.09, 0.0))
	model.transform = grip
	if upright:
		var pose: Transform3D = hero.global_transform * skeleton.transform * skeleton.get_bone_global_pose(skeleton.find_bone(hand))
		model.transform = Transform3D(pose.basis.orthonormalized().inverse() * hero.global_basis * Basis(Vector3.UP, deg_to_rad(turn)), grip.origin)
