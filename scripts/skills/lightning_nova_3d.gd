class_name LightningNova3D
extends Node3D
## Lightning running out over the ground in all directions (the Storm Nova). Looks only.

const LIFE: float = 0.42
const RAYS: int = 13

var _radius: float = 5.0
var _time: float = 0.0
var _since: float = 1.0
var _arcs: MeshInstance3D
var _flash: MeshInstance3D
var _light: OmniLight3D
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()


static func burst(parent: Node, at: Vector3, radius: float) -> void:
	var nova: LightningNova3D = LightningNova3D.new()
	nova._radius = radius
	parent.add_child(nova)
	nova.global_position = at + Vector3.UP * 0.9


func _ready() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_rng.randomize()
	_arcs = LightningArc.canvas(self)
	_flash = LightningArc.ball(self, 3.0, 1.6)
	_light = OmniLight3D.new()
	_light.light_color = Color(0.55, 0.75, 1.0)
	_light.omni_range = _radius * 2.0
	add_child(_light)


func _process(delta: float) -> void:
	_time += delta
	_since += delta
	var t: float = _time / LIFE
	if t >= 1.0:
		queue_free()
		return
	_light.light_energy = 9.0 * (1.0 - t)
	(_flash.material_override as ShaderMaterial).set_shader_parameter("strength", 1.6 * pow(1.0 - t, 2.0))
	if _since < 0.035:
		return
	_since = 0.0
	var mesh: ImmediateMesh = _arcs.mesh as ImmediateMesh
	mesh.clear_surfaces()
	var eye: Vector3 = LightningArc.eye(self)
	var out: float = _radius * minf(1.0, 0.35 + t * 2.2)
	for k: int in RAYS:
		var a: float = TAU * (k + _rng.randf_range(-0.25, 0.25)) / RAYS
		var d: Vector3 = Vector3(cos(a), 0.0, sin(a))
		var end: Vector3 = global_position + d * out * _rng.randf_range(0.8, 1.0) + Vector3.DOWN * 0.6
		var line: PackedVector3Array = LightningArc.jagged(global_position + d * 0.5, end, 0.12, _rng, 4)
		LightningArc.ribbon(mesh, line, eye, 0.17, 1.0 - t, 0.5 * (1.0 - t))
		var fork: Vector3 = line[line.size() / 2]
		LightningArc.ribbon(mesh, LightningArc.jagged(fork, fork + d.rotated(Vector3.UP, _rng.randf_range(-1.0, 1.0)) * 1.4, 0.2, _rng, 3), eye, 0.08, 1.0 - t, 0.0)
