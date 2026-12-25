class_name GroundStrike3D
extends Node3D
## A blow through the ground: a ring shows where it comes, after `delay` it
## strikes whoever still stands inside `radius`. Style "roots" (a treant's
## roots break out and hold the feet) or "shock" (a stomp throws up earth).

const STYLES: Dictionary = {
	"roots": {"ring": Color(0.55, 0.3, 0.9), "dust": Color(0.2, 0.14, 0.1)},
	"shock": {"ring": Color(1.0, 0.62, 0.25), "dust": Color(0.42, 0.36, 0.28)},
}

signal struck(hit_player: bool)

var style: String = "roots"
var radius: float = 1.7
var delay: float = 0.8
## Its own colour of the ring (transparent = that of the style).
var tint: Color = Color.TRANSPARENT
var hit: HitInfo
var target: Player3D

var _age: float = 0.0
var _done: bool = false
var _ring: MeshInstance3D
var _ring_mat: StandardMaterial3D
var _roots: Array[MeshInstance3D] = []


func _ready() -> void:
	_ring = MeshInstance3D.new()
	var torus: TorusMesh = TorusMesh.new()
	torus.inner_radius = radius - 0.09
	torus.outer_radius = radius
	torus.rings = 40
	torus.ring_segments = 4
	_ring.mesh = torus
	_ring.scale = Vector3(0.2, 0.3, 0.2)
	_ring.position.y = 0.1
	_ring_mat = StandardMaterial3D.new()
	_ring_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_ring_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_ring_mat.albedo_color = tint if tint.a > 0.0 else STYLES[style]["ring"]
	_ring.material_override = _ring_mat
	_ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_ring)


func _physics_process(delta: float) -> void:
	_age += delta
	if _done:
		return
	var f: float = clampf(_age / maxf(delay, 0.01), 0.0, 1.0)
	_ring.scale = Vector3(lerpf(0.2, 1.0, f), 0.3, lerpf(0.2, 1.0, f))
	_ring_mat.albedo_color.a = 0.35 + 0.5 * f
	if _age >= delay:
		_strike()


func _strike() -> void:
	_done = true
	var got: bool = false
	if target != null and is_instance_valid(target) and not target.is_dead():
		var d: Vector3 = target.global_position - global_position
		if Vector2(d.x, d.z).length() <= radius + 0.2 and absf(d.y) < 2.0:
			got = target.receive_hit(hit)
	struck.emit(got)
	SoundPlayer.at("roots_burst" if style == "roots" else "ground_shock", global_position)
	add_child(_dust())
	var tw: Tween = create_tween()
	tw.tween_property(_ring_mat, "albedo_color:a", 0.0, 0.25)
	if style == "roots":
		_grow_roots(tw)
	else:
		tw.tween_interval(1.0)
	tw.tween_callback(queue_free)


## Bent wooden thorns shoot up, stay a while and sink back.
func _grow_roots(tw: Tween) -> void:
	var bark: StandardMaterial3D = StandardMaterial3D.new()
	bark.albedo_color = Color(0.16, 0.11, 0.08)
	bark.roughness = 0.95
	for i: int in 11:
		var root: MeshInstance3D = MeshInstance3D.new()
		var cone: CylinderMesh = CylinderMesh.new()
		cone.top_radius = 0.01
		cone.bottom_radius = randf_range(0.07, 0.13)
		cone.height = randf_range(0.8, 1.5)
		cone.radial_segments = 7
		root.mesh = cone
		root.material_override = bark
		var a: float = TAU * i / 11.0 + randf() * 0.4
		var r: float = radius * randf_range(0.3, 0.9)
		root.position = Vector3(cos(a) * r, -0.9, sin(a) * r)
		root.rotation = Vector3(sin(a) * -0.5, randf() * TAU, cos(a) * 0.5)
		add_child(root)
		_roots.append(root)
		var up: Tween = create_tween()
		up.tween_property(root, "position:y", cone.height * 0.4, 0.12).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		up.tween_interval(1.1)
		up.tween_property(root, "position:y", -1.2, 0.5)
	tw.tween_interval(1.8)


func _dust() -> CPUParticles3D:
	var p: CPUParticles3D = CPUParticles3D.new()
	var box: BoxMesh = BoxMesh.new()
	box.size = Vector3(0.09, 0.07, 0.08)
	p.mesh = box
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = STYLES[style]["dust"]
	m.roughness = 1.0
	p.material_override = m
	p.amount = 46
	p.lifetime = 0.9
	p.one_shot = true
	p.explosiveness = 0.95
	p.direction = Vector3.UP
	p.spread = 50.0
	p.initial_velocity_min = 2.0
	p.initial_velocity_max = 5.0
	p.gravity = Vector3(0.0, -12.0, 0.0)
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_RING
	p.emission_ring_axis = Vector3.UP
	p.emission_ring_height = 0.1
	p.emission_ring_radius = radius
	p.emission_ring_inner_radius = radius * 0.2
	p.emitting = true
	return p
