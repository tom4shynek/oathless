class_name Player3D
extends CharacterBody3D
## The player in the 3D world: walks where the InputProvider says (camera-
## relative: up on screen = north), follows the terrain height, stops at
## cliffs, the pond and the map edge, and slides round trunks and rocks
## (collision layer 1). The hero model (tools/blender/hero.py) turns to the walking direction and plays
## idle / walk. Mechanics (combat, harvesting, building) come later.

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

## Ground speed (m/s) at which the walk animation's feet don't slide.
const WALK_ANIM_SPEED: float = 2.7

@onready var _visual: Node3D = $Visual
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
		_planar = _planar.move_toward(move * max_speed, acceleration * delta)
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


func _update_visual(delta: float) -> void:
	var speed: float = _planar.length()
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
