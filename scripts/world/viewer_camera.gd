extends Node3D
## Free look-around camera for the forest viewer (not the game camera): a pivot on the
## ground with a camera above it at a fixed pitch, like the game view.
## WASD / arrows pan, Q/E turn, mouse wheel zooms, right drag turns and tilts.

@export var pitch_deg: float = 52.0
@export var distance: float = 38.0
@export var yaw_deg: float = 0.0

var terrain: ForestTerrain
var camera: Camera3D
var _dragging: bool = false
var _ground_y: float = 0.0


func _ready() -> void:
	camera = Camera3D.new()
	camera.fov = 34.0
	camera.near = 0.3
	camera.far = 400.0
	add_child(camera)
	_apply()


func setup(t: ForestTerrain) -> void:
	terrain = t
	_ground_y = terrain.height(position.x, position.z)


func look_at_spot(spot: Vector3, yaw: float, pitch: float, dist: float) -> void:
	position = Vector3(spot.x, 0.0, spot.z)
	yaw_deg = yaw
	pitch_deg = pitch
	distance = dist
	if terrain:
		_ground_y = terrain.height(spot.x, spot.z)
	_apply()


func _process(delta: float) -> void:
	var move: Vector2 = Vector2.ZERO
	if Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP):
		move.y -= 1.0
	if Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN):
		move.y += 1.0
	if Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT):
		move.x -= 1.0
	if Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT):
		move.x += 1.0
	if Input.is_physical_key_pressed(KEY_Q):
		yaw_deg += 70.0 * delta
	if Input.is_physical_key_pressed(KEY_E):
		yaw_deg -= 70.0 * delta
	if move != Vector2.ZERO:
		var speed: float = distance * 0.9 * (2.5 if Input.is_physical_key_pressed(KEY_SHIFT) else 1.0)
		var v: Vector2 = move.normalized().rotated(-deg_to_rad(yaw_deg)) * speed * delta
		position.x = clampf(position.x + v.x, -ForestTerrain.WIDE, ForestTerrain.WIDE)
		position.z = clampf(position.z + v.y, -ForestTerrain.TOP, ForestTerrain.BOTTOM)
	if terrain:
		_ground_y = lerpf(_ground_y, terrain.height(position.x, position.z), minf(1.0, delta * 3.0))
	_apply()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var mb: InputEventMouseButton = event
		if mb.button_index == MOUSE_BUTTON_WHEEL_UP:
			distance = maxf(8.0, distance * 0.9)
		elif mb.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			distance = minf(140.0, distance * 1.1)
		elif mb.button_index == MOUSE_BUTTON_RIGHT:
			_dragging = mb.pressed
	elif event is InputEventMouseMotion and _dragging:
		var mm: InputEventMouseMotion = event
		yaw_deg -= mm.relative.x * 0.3
		pitch_deg = clampf(pitch_deg + mm.relative.y * 0.2, 20.0, 85.0)


func _apply() -> void:
	if camera == null:
		return
	var yaw: float = deg_to_rad(yaw_deg)
	var pitch: float = deg_to_rad(pitch_deg)
	var target: Vector3 = Vector3(position.x, _ground_y + 1.0, position.z)
	var offset: Vector3 = Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch)) * distance
	camera.global_position = target + offset
	camera.look_at(target, Vector3.UP)
