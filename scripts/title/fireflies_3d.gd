class_name Fireflies3D
extends Node3D
## Fireflies that wander, each on its own slow loop, and light up in long soft
## pulses. A few of them are near enough to throw real light on what is round them.

## Strength of the light thrown on things round them: a hint, never a flash.
const LAMP: float = 0.22

@export var count: int = 34
@export var area: Vector3 = Vector3(5.2, 1.5, 2.6)
@export var lights: int = 4
@export var color: Color = Color(0.9, 1.0, 0.36)

var _time: float = 0.0
var _mesh: MultiMesh
var _lamps: Array[OmniLight3D] = []
var _homes: PackedVector3Array = []
var _moods: Array[PackedFloat32Array] = []  # per firefly: speeds and phases


func _ready() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 21
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	mat.billboard_keep_scale = true
	mat.vertex_color_use_as_albedo = true
	mat.albedo_texture = soft_dot(true)
	mat.disable_fog = true
	var quad: QuadMesh = QuadMesh.new()
	quad.size = Vector2.ONE * 0.15
	quad.material = mat
	_mesh = MultiMesh.new()
	_mesh.transform_format = MultiMesh.TRANSFORM_3D
	_mesh.use_colors = true
	_mesh.mesh = quad
	_mesh.instance_count = count
	var node: MultiMeshInstance3D = MultiMeshInstance3D.new()
	node.multimesh = _mesh
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.custom_aabb = AABB(-area * 1.5, area * 3.0)
	add_child(node)
	for i: int in count:
		_homes.append(Vector3(rng.randf_range(-1, 1) * area.x, 0.25 + pow(rng.randf(), 1.4) * area.y, rng.randf_range(-1, 1) * area.z))
		var mood: PackedFloat32Array = []
		for k: int in 8:
			mood.append(rng.randf())
		_moods.append(mood)
	for i: int in mini(lights, count):
		# These keep close to the bear and the path.
		_homes[i] = [Vector3(0.15, 0.95, 0.2), Vector3(2.3, 0.6, 0.4), Vector3(-1.5, 0.55, 0.5), Vector3(0.7, 2.1, -1.9), Vector3(3.2, 1.2, -0.9)][i % 5]
		var lamp: OmniLight3D = OmniLight3D.new()
		lamp.light_color = Color(1.0, 0.86, 0.42)
		lamp.omni_range = 2.3
		lamp.omni_attenuation = 1.6
		lamp.light_volumetric_fog_energy = 0.5
		add_child(lamp)
		_lamps.append(lamp)
	_process(0.0)


func _process(delta: float) -> void:
	_time += delta
	for i: int in count:
		var bright: float = glow(i, _time)
		var size: float = lerpf(0.7, 1.15, bright) * (1.25 if i < _lamps.size() else 0.8 + _moods[i][7] * 0.3)
		_mesh.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * size), place(i, _time)))
		_mesh.set_instance_color(i, Color(color * (0.06 + bright * 2.0), 1.0))
		if i < _lamps.size():
			_lamps[i].position = place(i, _time)
			_lamps[i].light_energy = LAMP * (0.65 + 0.35 * bright)  # what they light hardly changes


## Where firefly `i` is at `time`: two loops of different pace laid over each other.
func place(i: int, time: float) -> Vector3:
	var m: PackedFloat32Array = _moods[i]
	var a: float = time * lerpf(0.16, 0.34, m[0]) + m[1] * TAU
	var b: float = time * lerpf(0.5, 0.95, m[2]) + m[3] * TAU
	return _homes[i] + Vector3(sin(a) * 0.75 + sin(b) * 0.16, sin(a * 1.31 + m[4] * TAU) * 0.2 + cos(b * 1.17) * 0.08, cos(a * 0.87) * 0.5 + cos(b) * 0.14)


## How brightly it shines, 0 .. 1: long pulses with a dark pause.
func glow(i: int, time: float) -> float:
	var m: PackedFloat32Array = _moods[i]
	var wave: float = sin(time * lerpf(0.35, 0.65, m[5]) + m[6] * TAU)
	return smoothstep(-0.35, 0.85, wave)


static var _dots: Dictionary = {}


## A round spot that fades out; with `core` a hot point in the middle of a wide weak halo.
static func soft_dot(core: bool = false) -> Texture2D:
	if not _dots.has(core):
		var n: int = 64
		var im: Image = Image.create(n, n, true, Image.FORMAT_RGBA8)
		for y: int in n:
			for x: int in n:
				var r: float = Vector2(x + 0.5 - n * 0.5, y + 0.5 - n * 0.5).length() / (n * 0.5)
				var a: float = pow(clampf(1.0 - r, 0.0, 1.0), 2.0)
				if core:
					a = a * a * 0.28 + (1.0 - smoothstep(0.08, 0.2, r))
				im.set_pixel(x, y, Color(1, 1, 1, clampf(a, 0.0, 1.0)))
		im.generate_mipmaps()
		_dots[core] = ImageTexture.create_from_image(im)
	return _dots[core]
