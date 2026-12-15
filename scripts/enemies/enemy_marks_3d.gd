class_name EnemyMarks3D
extends Node3D
## What floats round an enemy: its health bar (elites: a wide one with their
## name) and the ring at its feet while it is the player's auto-target.

const SHOW_TIME: float = 4.0

var bar: Node3D
var ring: MeshInstance3D
var _health: HealthComponent
var _fill: MeshInstance3D
var _width: float = 0.7
var _time: float = 0.0
var _held: bool = false


func setup(def: EnemyDefinition, health: HealthComponent) -> void:
	_health = health
	health.health_changed.connect(func(_c: int, _m: int) -> void: _refresh())
	_width = 1.5 if def.elite else 0.7
	bar = Node3D.new()
	bar.name = "HealthBar"
	bar.position.y = def.height_3d + 0.2
	bar.visible = false
	add_child(bar)
	_quad(Color(0.62, 0.48, 0.22) if def.elite else Color(0.06, 0.05, 0.04), Vector2(_width + 0.05, 0.12), 0)
	if def.elite:
		_quad(Color(0.06, 0.05, 0.04), Vector2(_width + 0.01, 0.09), 1)
		var label: Label3D = Label3D.new()
		label.text = def.display_name
		label.font_size = 44
		label.pixel_size = 0.005
		label.outline_size = 12
		label.modulate = Color(0.96, 0.84, 0.58)
		label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		label.no_depth_test = true
		label.position.y = 0.26
		bar.add_child(label)
	_fill = _quad(Color(0.84, 0.2, 0.17), Vector2(_width, 0.07), 2)
	_build_ring(def.body_radius_3d)


func show_bar() -> void:
	bar.visible = true
	_time = SHOW_TIME
	_refresh()


func hide_bar() -> void:
	bar.visible = false


## Marked as the target: the ring shows and the bar stays.
func set_targeted(on: bool) -> void:
	_held = on
	ring.visible = on
	if on:
		show_bar()
	elif _time <= 0.0:
		bar.visible = false


func tick(delta: float) -> void:
	if bar.visible and not _held:
		_time -= delta
		if _time <= 0.0:
			bar.visible = false
	if ring.visible:
		ring.rotate_y(delta * 1.2)


func _quad(color: Color, size: Vector2, priority: int) -> MeshInstance3D:
	var mi: MeshInstance3D = MeshInstance3D.new()
	var q: QuadMesh = QuadMesh.new()
	q.size = size
	mi.mesh = q
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	m.no_depth_test = true
	m.albedo_color = color
	m.render_priority = priority
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	bar.add_child(mi)
	return mi


func _build_ring(body: float) -> void:
	ring = MeshInstance3D.new()
	ring.name = "TargetRing"
	var t: TorusMesh = TorusMesh.new()
	t.inner_radius = body + 0.22
	t.outer_radius = body + 0.3
	t.rings = 32
	t.ring_segments = 4
	ring.mesh = t
	ring.scale = Vector3(1.0, 0.15, 1.0)
	ring.position.y = 0.06
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.albedo_color = Color(1.0, 0.82, 0.38, 0.85)
	ring.material_override = m
	ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ring.visible = false
	add_child(ring)


func _refresh() -> void:
	if _fill == null:
		return
	var f: float = float(_health.current) / float(maxi(_health.max_health, 1))
	# Billboards ignore node scale: resize the quad, shifted so it shrinks to the left.
	var q: QuadMesh = _fill.mesh as QuadMesh
	q.size.x = _width * maxf(f, 0.001)
	q.center_offset = Vector3(-_width * 0.5 * (1.0 - f), 0.0, 0.0)
