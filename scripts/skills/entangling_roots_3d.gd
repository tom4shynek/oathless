class_name EntanglingRoots3D
extends Node3D
## Roots break out of a circle of ground and hold everyone in it, also those who step in later.

var _caster: SkillCaster
var _skill: SkillDefinition
var _weapon: WeaponDefinition
var _radius: float = 3.5
var _left: float = 3.0
var _look: float = 0.0
var _held: Array[Enemy3D] = []


func setup(caster: SkillCaster, skill: SkillDefinition, weapon: WeaponDefinition, radius: float, lasts: float) -> void:
	_caster = caster
	_skill = skill
	_weapon = weapon
	_radius = radius
	_left = lasts


func _ready() -> void:
	_grow.call_deferred()


func _physics_process(delta: float) -> void:
	_left -= delta
	_look -= delta
	if _left <= 0.0 or _look > 0.0:
		return
	_look = 0.15
	var here: Vector2 = Vector2(global_position.x, global_position.z)
	for e: Enemy3D in Enemy3D.find_in_arc(get_tree(), here, Vector2.ZERO, _radius):
		if not _held.has(e):
			_held.append(e)
			_caster.deal(e, _weapon, _skill.power, here, 0.0, 0.0, _left)


## Bent roots shoot up one after another from the middle outwards, stay and sink back.
func _grow() -> void:
	SkillFx.wave(get_parent(), global_position, _radius, Color(0.45, 0.75, 0.2), 0.45)
	SkillFx.dust(get_parent(), global_position, _radius * 0.8, 34)
	var world: ForestWorld = _caster.player.world
	var bark: StandardMaterial3D = StandardMaterial3D.new()
	bark.albedo_color = Color(0.2, 0.14, 0.09)
	bark.roughness = 0.95
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.randomize()
	var count: int = roundi(_radius * 6.0)
	for k: int in count:
		var d: float = sqrt((k + 0.5) / count) * _radius
		var a: float = k * 2.399963
		var at: Vector3 = global_position + Vector3(cos(a) * d, 0.0, sin(a) * d)
		at.y = world.height_at(at.x, at.z)
		var root: MeshInstance3D = MeshInstance3D.new()
		root.mesh = _root(rng)
		root.material_override = bark
		add_child(root)
		root.global_position = at + Vector3.DOWN * 0.05
		root.rotation.y = rng.randf() * TAU
		var full: Vector3 = Vector3.ONE * rng.randf_range(0.7, 1.15)
		root.scale = Vector3(full.x, 0.01, full.z)
		var tw: Tween = root.create_tween()
		tw.tween_interval(d / _radius * 0.18)
		tw.tween_property(root, "scale", full, 0.22).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		tw.tween_interval(maxf(_left - 0.45, 0.1))
		tw.tween_property(root, "scale", Vector3(full.x * 0.6, 0.01, full.z * 0.6), 0.45).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
	var end: Tween = create_tween()
	end.tween_interval(_left + 0.7)
	end.tween_callback(queue_free)


## One curling root: a tube along an arch that thins to a point, with a thorn or two.
static func _root(rng: RandomNumberGenerator) -> ArrayMesh:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var lean: float = rng.randf_range(0.5, 1.0)
	var high: float = rng.randf_range(0.7, 1.3)
	var twist: float = rng.randf_range(-0.35, 0.35)
	var line: PackedVector3Array = []
	for i: int in 8:
		var t: float = i / 7.0
		line.append(Vector3(lean * t * t * 1.1, high * sin(t * 2.2) * 0.95, twist * sin(t * 4.0)))
	_tube(st, line, 0.1)
	for k: int in 2:
		var from: Vector3 = line[3 + k * 2]
		_tube(st, [from, from + Vector3(rng.randf_range(-0.12, 0.05), 0.16, rng.randf_range(-0.14, 0.14))], 0.035)
	st.generate_normals()
	return st.commit()


static func _tube(st: SurfaceTool, line: PackedVector3Array, thick: float) -> void:
	const SIDES: int = 6
	for i: int in line.size() - 1:
		for s: int in SIDES:
			var ring: Array[Vector3] = []
			for c: Vector2i in [Vector2i(i, s), Vector2i(i + 1, s), Vector2i(i + 1, s + 1), Vector2i(i, s + 1)]:
				var along: Vector3 = (line[mini(c.x + 1, line.size() - 1)] - line[maxi(c.x - 1, 0)]).normalized()
				var side: Vector3 = along.cross(Vector3.BACK).normalized()
				var r: float = thick * (1.0 - float(c.x) / (line.size() - 1)) + 0.004
				ring.append(line[c.x] + side.rotated(along, TAU * c.y / SIDES) * r)
			for q: int in [0, 1, 2, 0, 2, 3]:
				st.add_vertex(ring[q])
