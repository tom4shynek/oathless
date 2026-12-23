class_name Companion3D
extends Node3D
## The spirit companion he has chosen in the wardrobe: a small creature of light that trots (a bird: flies) after him, stands when he stands
## and is back at his side when it falls too far behind. Nothing in the wood sees it, fights it or is lit by it much.

const SPIRIT: Shader = preload("res://assets/shaders/fx/spirit.gdshader")
## It goes after him when he is farther than GO, stops at STAY (m), and appears by him beyond LOST.
const GO: float = 2.6
const STAY: float = 1.7
const LOST: float = 22.0
## Faster than this it runs (m/s).
const TROT: float = 2.6
## It shines weaker in the wood than in its picture (the wood's own light bleaches it).
const IN_WOOD: float = 0.85

var player: Player3D
var world: ForestWorld
var piece: CosmeticDefinition
var model: Node3D
var _moves: AnimationPlayer
var _speed: float = 0.0
var _side: float = 1.0
var _rest: float = 0.0


func setup(p_player: Player3D, p_world: ForestWorld) -> void:
	player = p_player
	world = p_world
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	player.wardrobe.changed.connect(refresh)
	refresh()


## Another one was chosen, or its colour.
func refresh() -> void:
	var now: CosmeticDefinition = player.wardrobe.worn_at("companion")
	if model != null:
		remove_child(model)
		model.queue_free()
		model = null
		_moves = null
	var other: bool = now != piece
	piece = now
	set_process(piece != null)
	if piece == null:
		return
	model = figure(piece)
	add_child(model)
	for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		(mesh.material_override as ShaderMaterial).set_shader_parameter("energy", IN_WOOD)
		(mesh.material_override as ShaderMaterial).set_shader_parameter("rich", CosmeticLook.RICH)
	_moves = model.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if other:
		_side = 1.0 if randf() < 0.5 else -1.0
		beside()
	_play("idle")


## The creature itself, made of light (also for its picture and the wardrobe).
static func figure(who: CosmeticDefinition) -> Node3D:
	var out: Node3D = (load(who.model) as PackedScene).instantiate()
	out.scale = Vector3.ONE * who.size
	var light: ShaderMaterial = ShaderMaterial.new()
	light.shader = SPIRIT
	light.set_shader_parameter("tint", who.light)
	light.set_shader_parameter("plain", 1.0)
	light.set_shader_parameter("energy", 1.5)
	for mesh: MeshInstance3D in out.find_children("*", "MeshInstance3D", true, false):
		mesh.material_override = light
		mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var lamp: OmniLight3D = OmniLight3D.new()
	lamp.light_color = who.light
	lamp.light_energy = 0.5
	lamp.omni_range = 2.6
	lamp.position.y = 0.9
	out.add_child(lamp)
	return out


func _play(clip: String) -> void:
	var blend: float = 0.25
	if _moves != null and _moves.has_animation("fly"):  # a bird flies after him, and needs a moment to rise and to land
		if clip == "run":
			clip = "fly"
		blend = 0.45 if clip == "fly" or _moves.current_animation == "fly" else 0.12
	if _moves == null or not _moves.has_animation(clip) or _moves.current_animation == clip:
		return
	_moves.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
	_moves.play(clip, blend)


## At his side at once.
func beside() -> void:
	var at: Vector3 = _his()
	var p: Vector2 = Vector2(at.x, at.z)
	for turn: float in [0.0, 1.0, 2.0, 3.0, 4.0, 5.0]:
		var q: Vector2 = p + Vector2(_side * STAY, 0.4).rotated(turn)
		if world.is_walkable(q.x, q.y):
			p = q
			break
	_stand(p)


func _his() -> Vector3:
	return player.get_global_transform_interpolated().origin if player.is_inside_tree() else player.global_position


func _stand(p: Vector2) -> void:
	global_position = Vector3(p.x, world.stand_height(p.x, p.y), p.y)


func _process(delta: float) -> void:
	var him: Vector3 = _his()
	var here: Vector2 = Vector2(global_position.x, global_position.z)
	var to: Vector2 = Vector2(him.x, him.z) - here
	var far: float = to.length()
	if far > LOST:
		beside()
		return
	var going: bool = far > (STAY if _speed > 0.1 else GO)
	var want: float = clampf((far - STAY) * 2.4, 1.2, player.max_speed * 1.6) if going else 0.0
	_speed = move_toward(_speed, want, 14.0 * delta)
	if _speed > 0.05 and far > 0.05:
		var ahead: Vector2 = to / far
		for turn: float in [0.0, 0.6, -0.6, 1.2, -1.2]:  # round water and cliffs
			var next: Vector2 = here + ahead.rotated(turn) * _speed * delta
			if world.is_walkable(next.x, next.y):
				_stand(next)
				ahead = ahead.rotated(turn)
				break
		rotation.y = lerp_angle(rotation.y, atan2(ahead.x, ahead.y), minf(1.0, delta * 9.0))
		_play("run" if _speed > TROT else "walk")
		_rest = 0.0
		return
	_rest += delta
	_stand(here)
	_play("graze" if _rest > 6.0 and fmod(_rest, 14.0) > 8.0 and _moves != null and _moves.has_animation("graze") else "idle")
