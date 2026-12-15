class_name Player3D
extends CharacterBody3D
## The player in the 3D world: walks where the InputProvider says (camera-
## relative: up on screen = north), follows the terrain height, stops at
## cliffs, the pond and the map edge, and slides round trunks and rocks
## (collision layer 1). The hero model (tools/blender/hero.py) turns to the walking direction and plays
## idle / walk, and one-shot actions (the tool swing) for its Gatherer3D.
## Holds the selected tool in the right hand.

## Where movement intent comes from (an InputRouter).
@export var input_provider: InputProvider
## The world it walks on (height and walkability).
@export var world: ForestWorld
@export var max_speed: float = 4.2
@export var acceleration: float = 30.0
@export var friction: float = 26.0
## Radians per second the model turns towards the walking direction.
@export var turn_speed: float = 12.0
## Camera yaw in degrees: input is turned by it so "up" always means "away from the camera".
@export var view_yaw: float = 0.0

## Where a held tool sits in the right hand (bone "hand.R" space). Tools have
## the grip at their origin, the haft up +Y, the edge towards +Z.
@export var grip: Transform3D = Transform3D(Basis.from_euler(Vector3(deg_to_rad(-90.0), 0.0, 0.0)),
	Vector3(0.0, 0.09, 0.0))

## Ground speed (m/s) at which the walk animation's feet don't slide.
const WALK_ANIM_SPEED: float = 2.7
const HAND_BONE: String = "hand.R"

## Movement speed multiplier (lowered while swinging).
var move_scale: float = 1.0
var _action_left: float = 0.0
var _face_dir: Vector2 = Vector2.ZERO
var _hand: BoneAttachment3D
var _held: Node3D

@onready var _visual: Node3D = $Visual
@onready var inventory: Inventory = $Inventory
@onready var tools: ToolBelt = $Tools
@onready var gatherer: Gatherer3D = $Gatherer
@onready var pickup: PickupCollector3D = $Pickup
var _anim: AnimationPlayer
var _planar: Vector2 = Vector2.ZERO


func _ready() -> void:
	_anim = _visual.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if _anim:
		for a: String in ["idle", "walk"]:
			if _anim.has_animation(a):
				_anim.get_animation(a).loop_mode = Animation.LOOP_LINEAR
		_anim.play("idle")


func _physics_process(delta: float) -> void:
	var move: Vector2 = input_provider.get_move_vector() if input_provider else Vector2.ZERO
	move = move.rotated(-deg_to_rad(view_yaw))
	if move.length() > 0.01:
		_planar = _planar.move_toward(move * max_speed * move_scale, acceleration * delta)
	else:
		_planar = _planar.move_toward(Vector2.ZERO, friction * delta)
	# Stop at ground a walker can't stand on, axis by axis so it slides along edges.
	if world:
		var p: Vector2 = Vector2(global_position.x, global_position.z)
		var look: float = 0.45
		if _planar.x != 0.0 and not world.is_walkable(p.x + signf(_planar.x) * look + _planar.x * delta, p.y):
			_planar.x = 0.0
		if _planar.y != 0.0 and not world.is_walkable(p.x, p.y + signf(_planar.y) * look + _planar.y * delta):
			_planar.y = 0.0
	velocity = Vector3(_planar.x, 0.0, _planar.y)
	move_and_slide()
	_planar = Vector2(velocity.x, velocity.z)
	if world:
		global_position.y = world.height_at(global_position.x, global_position.z)
	_update_visual(delta)
	RenderingServer.global_shader_parameter_set(&"player_world", global_position)


## Plays a one-shot animation (e.g. "chop") stretched to `duration` seconds;
## walking animations wait until it ends.
func play_action(anim_name: StringName, duration: float) -> void:
	_action_left = duration
	if _anim and _anim.has_animation(anim_name):
		_anim.play(anim_name, 0.06)
		_anim.seek(0.0, true)
		_anim.speed_scale = _anim.get_animation(anim_name).length / maxf(duration, 0.05)


func is_acting() -> bool:
	return _action_left > 0.0


## Turn the body towards a ground direction (and keep it there during an action).
func face(dir: Vector2) -> void:
	if dir.length() > 0.01:
		_face_dir = dir.normalized()


## Where the body points on the ground plane (x, z).
func facing() -> Vector2:
	return Vector2(sin(_visual.rotation.y), cos(_visual.rotation.y))


## Puts a tool model (glTF / glb path) in the right hand; "" = empty hand.
func hold(model_path: String) -> void:
	if _held != null:
		_held.queue_free()
		_held = null
	if model_path == "" or not ResourceLoader.exists(model_path):
		return
	if _hand == null:
		var skel: Skeleton3D = _visual.find_child("Skeleton3D", true, false) as Skeleton3D
		if skel == null or skel.find_bone(HAND_BONE) < 0:
			return
		_hand = BoneAttachment3D.new()
		_hand.name = "HandR"
		_hand.bone_name = HAND_BONE
		skel.add_child(_hand)
	var scene: PackedScene = load(model_path)
	_held = Node3D.new()
	_held.name = "Held"
	_held.transform = grip
	_held.add_child(scene.instantiate())
	_hand.add_child(_held)


func held_tool() -> Node3D:
	return _held


func _update_visual(delta: float) -> void:
	var speed: float = _planar.length()
	if _action_left > 0.0:
		_action_left -= delta
		if _face_dir != Vector2.ZERO:
			var aim: float = atan2(_face_dir.x, _face_dir.y)
			_visual.rotation.y = lerp_angle(_visual.rotation.y, aim, 1.0 - exp(-turn_speed * 1.5 * delta))
		if _action_left > 0.0:
			return
		_face_dir = Vector2.ZERO
	if speed > 0.3:
		var target: float = atan2(_planar.x, _planar.y)
		_visual.rotation.y = lerp_angle(_visual.rotation.y, target, 1.0 - exp(-turn_speed * delta))
	if _anim:
		var want: StringName = &"walk" if speed > 0.6 else &"idle"
		if _anim.current_animation != want:
			_anim.play(want, 0.15)
		_anim.speed_scale = clampf(speed / WALK_ANIM_SPEED, 0.6, 1.8) if want == &"walk" else 1.0


func _exit_tree() -> void:
	RenderingServer.global_shader_parameter_set(&"player_world", Vector3(0.0, -1000.0, 0.0))
