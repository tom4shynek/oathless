class_name NpcActor3D
extends Node3D
## A quest giver standing in the world: their model (idle, talk, wave clips), the mark over their head,
## their name close by, and a word in passing. Turns toward the player who comes near; waves once
## at a player who has a quest from them waiting. E talks (the game opens the DialogueWindow).

signal talk_requested(npc: NpcDefinition)

const NEAR: float = 9.0
const TALK: float = 3.2
## Whoever comes this near (m) hears a word in passing, but not again before PASS_REST seconds.
const PASS: float = 13.0
const PASS_REST: float = 60.0

var npc: NpcDefinition
var marker: QuestMarker3D
var model: Node3D
var _anim: AnimationPlayer
var _name: Label3D
var _say: Label3D
var _say_left: float = 0.0
var _waved: bool = false
var _pass_rest: float = 0.0
var _was_far: bool = false
var _player: Node3D
## In a talk: no name, mark or words over the head (the DialogueWindow says it all).
var talking: bool = false:
	set(v):
		talking = v
		if marker != null:
			marker.visible = not v
			_say.visible = false
			_name.visible = false


## Beasts that are all over them (Story): they turn from one to the next, fend them off and shout.
var beset_by: Array = []
const FENDS: PackedStringArray = ["Get off! OFF!", "Back! Get back!", "Not the coat!", "You there! Help an old man!"]
var _fend: float = 0.0
var _shout: int = 0

## Which way they look while nobody is near (NAN = as they were left).
var looks: float = NAN


## Walking along with the player (a quest's "follow" step): the walk clip, no turning toward them.
var walking: bool = false:
	set(v):
		if v != walking:
			walking = v
			play("walk" if v else "idle")


static func make(def: NpcDefinition) -> NpcActor3D:
	var a: NpcActor3D = NpcActor3D.new()
	a.npc = def
	a.name = "Npc_" + def.id
	return a


func _ready() -> void:
	var scene: PackedScene = load(npc.model_path()) if ResourceLoader.exists(npc.model_path()) else null
	if scene != null:
		model = scene.instantiate()
		model.scale = Vector3.ONE * npc.scale
		add_child(model)
		CapeCloth.on(model)
		_anim = model.find_child("AnimationPlayer", true, false)
		play("idle")
		if npc.ghost:
			make_ghostly(model)
	marker = QuestMarker3D.new()
	marker.position.y = 2.35 * npc.scale
	add_child(marker)
	_name = _label(npc.display_name + "\n" + npc.title, 44, Color(0.96, 0.9, 0.74))
	_name.position.y = 2.1 * npc.scale
	_say = _label("", 40, Color(0.95, 0.93, 0.86))
	_say.position.y = 2.45 * npc.scale
	add_child(_name)
	add_child(_say)


func _label(text: String, fs: int, col: Color) -> Label3D:
	var l: Label3D = Label3D.new()
	l.text = text
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.font = MapView.map_font()
	l.font_size = fs
	l.outline_size = 12
	l.outline_modulate = Color(0, 0, 0, 0.85)
	l.modulate = col
	l.pixel_size = 0.004
	l.visible = false
	return l


func play(clip: String) -> void:
	if _anim != null and _anim.has_animation(clip):
		_anim.play(clip, 0.3)


## Says a line over their head for a few seconds.
func say(text: String, seconds: float = 4.0) -> void:
	_say.text = text
	_say.visible = true
	_say_left = seconds


func set_player(p: Node3D) -> void:
	_player = p


func _process(delta: float) -> void:
	if _say_left > 0.0:
		_say_left -= delta
		if _say_left <= 0.0:
			_say.visible = false
	if _player == null or talking or walking:
		return
	if not beset_by.is_empty():
		beset_by = beset_by.filter(func(e: Variant) -> bool: return is_instance_valid(e) and not (e as Enemy3D).is_dead())
		_fend_off(delta)
		return
	var to: Vector3 = _player.global_position - global_position
	to.y = 0.0
	var d: float = to.length()
	_word_in_passing(d, delta)
	_name.visible = d < NEAR and not _say.visible
	marker.position.y = (2.8 if _name.visible or _say.visible else 2.35) * npc.scale
	if d < NEAR and d > 0.3:  # turn toward them
		var want: float = atan2(to.x, to.z)
		rotation.y = lerp_angle(rotation.y, want, minf(1.0, delta * 3.0))
		if marker.kind == "ready" and not _waved:
			_waved = true
			play("wave")
			_anim.animation_finished.connect(func(_c: StringName) -> void: play("idle"), CONNECT_ONE_SHOT)
	elif d > NEAR * 2.0:
		_waved = false
	if d >= NEAR and not is_nan(looks):
		rotation.y = lerp_angle(rotation.y, looks, minf(1.0, delta * 2.0))


func _fend_off(delta: float) -> void:
	_name.visible = false
	if beset_by.is_empty():
		play("idle")
		_fend = 0.0
		return
	_fend -= delta
	if _fend <= 0.0:
		_fend = 1.6
		_shout += 1
		play("wave" if _shout % 2 == 0 else "talk")
		if _shout % 3 == 1 and global_position.distance_to(_player.global_position) < 40.0:
			say(FENDS[_shout / 3 % FENDS.size()], 2.6)
	var near: Enemy3D = beset_by[_shout % beset_by.size()]
	var to: Vector3 = near.global_position - global_position
	rotation.y = lerp_angle(rotation.y, atan2(to.x, to.z), minf(1.0, delta * 7.0))


## Now and then a line to himself, and one to whoever walks up.
func _word_in_passing(d: float, delta: float) -> void:
	_pass_rest -= delta
	var comes: bool = d < PASS and _was_far and _pass_rest <= 0.0
	if d > PASS * 1.4:
		_was_far = true
	if comes:
		_was_far = false  # (while somebody else speaks he lets it be, or they would all have their say one after another)
	if npc.idle_lines.is_empty() or not is_visible_in_tree() or SoundPlayer.is_speaking():
		return
	if comes or (d > NEAR * 2.0 and d < 25.0 and randf() < delta * 0.02):
		_pass_rest = PASS_REST
		var words: String = npc.idle_lines[randi() % npc.idle_lines.size()]
		say(words)
		SoundPlayer.speak(npc.id, words, self)


## Their figure as one mesh, standing at ease (what BuildMode carries about when a place for them is chosen).
static func still(def: NpcDefinition, holder: Node) -> Mesh:
	var out: ArrayMesh = ArrayMesh.new()
	var root: Node3D = (load(def.model_path()) as PackedScene).instantiate()
	root.scale = Vector3.ONE * def.scale
	holder.add_child(root)
	root.global_transform = Transform3D(Basis.from_scale(Vector3.ONE * def.scale), Vector3.ZERO)
	var anim: AnimationPlayer = root.find_child("AnimationPlayer", true, false)
	if anim != null and anim.has_animation("idle"):
		anim.play("idle")
		anim.advance(0.0)
	for s: Node in root.find_children("*", "Skeleton3D", true, false):
		(s as Skeleton3D).force_update_all_bone_transforms()
	for n: Node in root.find_children("*", "MeshInstance3D", true, false):
		var mi: MeshInstance3D = n as MeshInstance3D
		var baked: Mesh = mi.bake_mesh_from_current_skeleton_pose() if DisplayServer.get_name() != "headless" else null
		if baked == null:
			baked = mi.mesh
		for i: int in baked.get_surface_count():
			var st: SurfaceTool = SurfaceTool.new()
			st.append_from(baked, i, mi.global_transform)
			st.commit(out)
	root.queue_free()
	return out


func can_talk() -> bool:
	return _player != null and _player.global_position.distance_to(global_position) < TALK


static func make_ghostly(root: Node) -> void:
	for n: Node in root.find_children("*", "MeshInstance3D", true, false):
		var mesh: MeshInstance3D = n as MeshInstance3D
		for i: int in mesh.mesh.get_surface_count():  # skin, hair and clothes have pictures of their own
			var m: StandardMaterial3D = StandardMaterial3D.new()
			m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			var src: BaseMaterial3D = mesh.mesh.surface_get_material(i) as BaseMaterial3D
			m.albedo_texture = src.albedo_texture if src != null else null
			m.albedo_color = Color(0.55, 0.8, 1.0, 0.62)
			m.emission_enabled = true
			m.emission = Color(0.3, 0.6, 0.9)
			m.emission_texture = m.albedo_texture  # so that the features of the face are seen in the dark
			m.emission_operator = BaseMaterial3D.EMISSION_OP_ADD
			m.emission_energy_multiplier = 0.9
			m.rim_enabled = true
			m.rim = 1.0
			m.rim_tint = 0.2
			m.cull_mode = BaseMaterial3D.CULL_BACK
			var near: StandardMaterial3D = StandardMaterial3D.new()  # unseen, drawn first: only what is nearest shows, not every layer of clothes through the other
			near.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			near.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			near.albedo_texture = m.albedo_texture
			near.albedo_color = Color(1, 1, 1, 0)
			near.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_ALWAYS
			near.render_priority = -1
			near.next_pass = m
			mesh.set_surface_override_material(i, near)
