class_name EnemyMarks3D
extends Node3D
## What floats round an enemy: its health bar while it fights, was hurt or is the target (elites: a wide one with
## their name; the others' name only while they are the target), its level by the bar (coloured by how it stands to the player's level, a skull when far above:
## WorldLevels.tier) and the ring at its feet while it is the player's auto-target.

const SHOW_TIME: float = 4.0
static var _skull_tex: ImageTexture

var bar: Node3D
var name_label: Label3D
var ring: MeshInstance3D
var _health: HealthComponent
var _fill: MeshInstance3D
var _width: float = 0.7
var _time: float = 0.0
var _held: bool = false
var _enemy: Enemy3D
var _def: EnemyDefinition
var _level_label: Label3D
var _skull: Sprite3D
var _coin: MeshInstance3D
var _coin_rim: MeshInstance3D


func setup(def: EnemyDefinition, health: HealthComponent, enemy: Enemy3D = null) -> void:
	_health = health
	_enemy = enemy
	_def = def
	health.health_changed.connect(func(_c: int, _m: int) -> void: _refresh())
	_width = 1.5 if def.elite else 0.7
	bar = Node3D.new()
	bar.name = "HealthBar"
	bar.position.y = def.height_3d + 0.2 + maxf(0.0, def.body_radius_3d - 0.4) * 0.5  # the camera looks from above: over the back of a wide one
	bar.visible = false
	add_child(bar)
	_quad(Color(0.62, 0.48, 0.22) if def.elite else Color(0.06, 0.05, 0.04), Vector2(_width + 0.05, 0.12), 0)
	if def.elite:
		_quad(Color(0.06, 0.05, 0.04), Vector2(_width + 0.01, 0.09), 1)
		_name(def.display_name, 0.005, Color(0.96, 0.84, 0.58), 0.26)
	else:
		name_label = _name(def.display_name, 0.006, Color(0.95, 0.86, 0.72), 0.33)
		name_label.visible = false
	_fill = _quad(Color(0.84, 0.2, 0.17), Vector2(_width, 0.07), 2)
	if enemy != null:
		_build_level()
	_build_ring(def.body_radius_3d)


func _name(words: String, px: float, color: Color, up: float) -> Label3D:
	var label: Label3D = Label3D.new()
	label.name = "Name"
	label.text = words
	label.font = MapView.map_font()
	label.font_size = 44
	label.pixel_size = px
	label.outline_size = 12
	label.modulate = color
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.no_depth_test = true
	label.render_priority = 6
	label.outline_render_priority = 5
	label.position.y = up
	bar.add_child(label)
	return label


func _build_level() -> void:
	var font: Font = MapView.map_font()
	_level_label = Label3D.new()
	_level_label.name = "Level"
	_level_label.font = font
	_level_label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_level_label.no_depth_test = true
	_level_label.render_priority = 5
	_level_label.outline_render_priority = 4
	_level_label.outline_modulate = Color(0.04, 0.03, 0.02, 0.95)
	_level_label.pixel_size = 0.0045
	_skull = Sprite3D.new()
	_skull.texture = _skull_texture()
	_skull.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_skull.no_depth_test = true
	_skull.render_priority = 5
	_skull.pixel_size = 0.0028
	# a dark coin with a fine rim (gold for elites), left of the bar
	var x: float = -_width * 0.5 - 0.13
	_coin_rim = _disc(0.125, x, 3)
	_coin = _disc(0.105, x, 4)
	_coin.material_override.set("albedo_color", Color(0.07, 0.055, 0.045))
	_level_label.font_size = 40
	_level_label.outline_size = 8
	_level_label.offset = Vector2(x / _level_label.pixel_size, 0.0)
	_skull.offset = Vector2(x / _skull.pixel_size, 0.0)
	bar.add_child(_level_label)
	bar.add_child(_skull)
	refresh_level()


## The level's words and colour, against the player's level now.
func refresh_level() -> void:
	if _level_label == null or _enemy == null:
		return
	var you: int = 1
	if _enemy.target != null and is_instance_valid(_enemy.target) and _enemy.target.progression != null:
		you = _enemy.target.progression.level
	var lv: int = maxi(_enemy.level, 1)
	var tier: String = WorldLevels.tier(lv, you)
	var col: Color = WorldLevels.tier_color(tier)
	var skull: bool = tier == "skull"
	_skull.visible = skull
	_skull.modulate = col
	_level_label.text = "" if skull else str(lv)
	_level_label.modulate = col
	_coin_rim.material_override.set("albedo_color", Color(0.86, 0.68, 0.34) if _def.elite else col.darkened(0.35))

func _disc(r: float, x: float, priority: int) -> MeshInstance3D:
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = _circle(r, x)
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	m.no_depth_test = true
	m.render_priority = priority
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	bar.add_child(mi)
	return mi


## A flat round face in the billboard's plane, centred `x` to the side.
static func _circle(r: float, x: float) -> ArrayMesh:
	var v: PackedVector3Array = []
	var n: int = 28
	for i: int in n:
		var a0: float = i * TAU / n
		var a1: float = (i + 1) * TAU / n
		v.append(Vector3(x, 0, 0))
		v.append(Vector3(x + cos(a1) * r, sin(a1) * r, 0))
		v.append(Vector3(x + cos(a0) * r, sin(a0) * r, 0))
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = v
	var mesh: ArrayMesh = ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


## A small skull drawn once: rounded crown, cheeks, two deep eyes, a nose, teeth.
static func _skull_texture() -> ImageTexture:
	if _skull_tex != null:
		return _skull_tex
	var n: int = 64
	var img: Image = Image.create(n, n, false, Image.FORMAT_RGBA8)
	img.fill(Color(0, 0, 0, 0))
	var ink: Color = Color(0.05, 0.03, 0.02, 1.0)
	for y: int in n:
		for x: int in n:
			var p: Vector2 = Vector2(x + 0.5, y + 0.5)
			var head: bool = p.distance_to(Vector2(32, 27)) < 21.0
			var jaw: bool = absf(p.x - 32) < 12.5 and p.y > 36 and p.y < 55
			var inside: bool = head or jaw
			var edge: bool = p.distance_to(Vector2(32, 27)) < 24.0 or (absf(p.x - 32) < 15.5 and p.y > 34 and p.y < 58)
			if not edge:
				continue
			var c: Color = ink
			if inside:
				c = Color(1, 1, 1, 1)
				var eye: bool = p.distance_to(Vector2(23.5, 30)) < 6.2 or p.distance_to(Vector2(40.5, 30)) < 6.2
				var nose: bool = p.y > 37 and p.y < 44 and absf(p.x - 32) < (p.y - 36) * 0.45
				var tooth_gap: bool = p.y > 47 and p.y < 55 and int(p.x - 20.0) % 6 == 0 and absf(p.x - 32) < 11
				if eye or nose or tooth_gap:
					c = ink
			img.set_pixel(x, y, c)
	_skull_tex = ImageTexture.create_from_image(img)
	return _skull_tex


func show_bar() -> void:
	bar.visible = true
	_time = SHOW_TIME
	_refresh()
	refresh_level()


## It fights: the bar stays as long as this is called, and SHOW_TIME after.
func keep_bar() -> void:
	if bar.visible:
		_time = SHOW_TIME
	else:
		show_bar()


func hide_bar() -> void:
	bar.visible = false


## Marked as the target: the ring shows and the bar stays.
func set_targeted(on: bool) -> void:
	_held = on
	ring.visible = on
	if name_label != null:
		name_label.visible = on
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
