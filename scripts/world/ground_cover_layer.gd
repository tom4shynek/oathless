@tool
class_name GroundCoverLayer
extends MultiMeshInstance2D
## Many copies of one small sprite (grass, flowers …) drawn as a single
## MultiMesh: one draw call and no per-tuft nodes. The level stores only the
## placement data; the MultiMesh is rebuilt on load (also in the editor).

const COVER_SHADER: Shader = preload("res://assets/shaders/ground_cover.gdshader")

static var _shared_material: ShaderMaterial

@export var definition: PropDefinition:
	set(value):
		definition = value
		_rebuild()
## Ground positions (sprite pivots), world space.
@export var positions: PackedVector2Array = []:
	set(value):
		positions = value
		_rebuild()
## Uniform scale per instance; negative = mirrored.
@export var scales: PackedFloat32Array = []:
	set(value):
		scales = value
		_rebuild()


func _ready() -> void:
	_rebuild()


func _rebuild() -> void:
	if not is_inside_tree() or definition == null or definition.texture == null:
		return
	if positions.size() != scales.size():
		return
	texture = definition.texture
	if _shared_material == null:
		_shared_material = ShaderMaterial.new()
		_shared_material.shader = COVER_SHADER
	material = _shared_material
	var size: Vector2 = definition.texture.get_size()
	var pivot: Vector2 = definition.pivot
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = PackedVector2Array([-pivot, Vector2(size.x, 0.0) - pivot, size - pivot, Vector2(0.0, size.y) - pivot])
	arrays[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)])
	arrays[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3])
	var mesh: ArrayMesh = ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var mm: MultiMesh = MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_2D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = positions.size()
	for i: int in positions.size():
		var pos: Vector2 = positions[i]
		var s: float = scales[i]
		mm.set_instance_transform_2d(i, Transform2D(0.0, Vector2(s, absf(s)), 0.0, pos))
		# Deterministic per-tuft tint and wind phase from the position.
		var h: float = fposmod(sin(pos.x * 12.9898 + pos.y * 78.233) * 43758.5453, 1.0)
		var tint: float = lerpf(0.9, 1.05, h)
		mm.set_instance_color(i, Color(tint, tint, tint * lerpf(0.95, 1.0, h), 1.0))
		mm.set_instance_custom_data(i, Color(pos.x * 0.004 + pos.y * 0.002, definition.sway_strength, 0.0, 0.0))
	multimesh = mm
