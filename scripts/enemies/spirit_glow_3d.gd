class_name SpiritGlow3D
extends Node3D
## The look of a spirit (EnemyDefinition.spirit): its model pale and lit from within, a soft light and
## sparks drifting round it. Enemy3D adds it; fade() lets it melt away when the spirit falls.

const PALE: Color = Color(0.93, 0.95, 0.92)
const GLOW: Color = Color(0.62, 0.95, 0.88)
const SPARKS: int = 22

var _body: StandardMaterial3D
var _light: OmniLight3D
var _sparks: Array[MeshInstance3D] = []
var _time: float = 0.0


## Dresses `model` (height = how tall the creature is).
func dress(model: Node3D, height: float) -> void:
	_body = StandardMaterial3D.new()
	_body.albedo_color = PALE
	_body.emission_enabled = true
	_body.emission = GLOW
	_body.emission_energy_multiplier = 0.55
	_body.rim_enabled = true
	_body.rim = 1.0
	_body.rim_tint = 0.2
	_body.roughness = 0.6
	_body.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_DEPTH_PRE_PASS
	for m: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		m.material_override = _body
	_light = OmniLight3D.new()
	_light.light_color = Color(0.6, 1.0, 0.9)
	_light.light_energy = 2.0
	_light.omni_range = 7.0
	_light.position = Vector3(0, height * 0.7, 0)
	add_child(_light)
	var spark: StandardMaterial3D = StandardMaterial3D.new()
	spark.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	spark.albedo_color = Color(0.75, 1.0, 0.92)
	var mesh: SphereMesh = SphereMesh.new()
	mesh.radius = 0.035
	mesh.height = 0.07
	mesh.radial_segments = 6
	mesh.rings = 3
	mesh.material = spark
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.randomize()
	for k: int in SPARKS:
		var s: MeshInstance3D = MeshInstance3D.new()
		s.mesh = mesh
		s.scale = Vector3.ONE * rng.randf_range(0.6, 1.4)
		s.position = Vector3(rng.randf_range(-1.4, 1.4), rng.randf_range(0.2, height * 1.4), rng.randf_range(-1.6, 1.4))
		s.set_meta("seed", rng.randf() * TAU)
		s.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(s)
		_sparks.append(s)


func _process(delta: float) -> void:
	_time += delta
	for s: MeshInstance3D in _sparks:
		var a: float = float(s.get_meta("seed"))
		s.position.y += sin(_time * 0.9 + a) * delta * 0.25
		s.position.x += cos(_time * 0.6 + a * 2.0) * delta * 0.18
	if _light:
		_light.light_energy = 1.8 + 0.4 * sin(_time * 1.7)


## Melts away over `time` seconds (it leaves no body).
func fade(time: float) -> void:
	var tw: Tween = create_tween().set_parallel()
	tw.tween_property(_body, "albedo_color:a", 0.0, time)
	tw.tween_property(_body, "emission_energy_multiplier", 2.5, time * 0.4)
	tw.tween_property(_light, "light_energy", 0.0, time)
	for s: MeshInstance3D in _sparks:
		tw.tween_property(s, "position:y", s.position.y + 2.5, time)
