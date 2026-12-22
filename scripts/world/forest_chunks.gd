class_name ForestChunks
extends Node3D
## Everything the scatter placed, drawn as one MultiMesh per model and 32 m square. The places themselves lie in the
## scatter (ForestScatter.stock); here are only the nodes that show them.
##
## Without `streamed` every square is there from the start (tools that look at the whole world). With it only the
## squares that can matter to the camera's picture are: all that its view reaches on the ground, and MARGIN round it
## for what is tall or throws its shadow in. What comes next is made a little ahead (AHEAD), a few nodes a frame.
## A square that would be seen is never left for later: after a jump (travel, loading) it is made at once.

## Round what the camera sees: tall trees, big ruins, and long shadows of the low sun falling into the view (m).
const MARGIN: float = 56.0
## Made beforehand this much farther out; taken away only beyond this much more.
const AHEAD: float = 26.0
const KEEP: float = 64.0
## Time a frame for what is not needed yet (microseconds).
const BUDGET: int = 700
const CHUNK: float = 32.0

var scatter: ForestScatter
var streamed: bool = false
## Vector2i -> Array of the nodes' keys (what stands in a square now).
var live: Dictionary[Vector2i, Array] = {}
var _squares: Array[Vector2i] = []
var _reach: float = 0.0
var _queue: Array[Vector2i] = []
var _part: int = 0  # how much of the first square in the queue is made
var _was: Vector2 = Vector2.INF
var _was_reach: float = 0.0


func setup(p_scatter: ForestScatter, p_streamed: bool) -> void:
	scatter = p_scatter
	streamed = p_streamed
	process_priority = 1000  # after the camera has moved
	_squares.assign(scatter.squares.keys())
	set_process(streamed)
	if not streamed:
		for c: Vector2i in _squares:
			_make(c)


func _process(_delta: float) -> void:
	var camera: Camera3D = get_viewport().get_camera_3d()
	if camera != null:
		update(camera)


## Brings the squares up to date with what `camera` sees.
func update(camera: Camera3D) -> void:
	var at: Vector2 = Vector2(camera.global_position.x, camera.global_position.z)
	_reach = reach_of(camera) + MARGIN
	if at.distance_squared_to(_was) > 1.0 or absf(_reach - _was_reach) > 0.5:
		_was = at
		_was_reach = _reach
		_queue.clear()
		var half: Vector2i = Vector2i.ONE * ceili((_reach + AHEAD) / CHUNK)
		var middle: Vector2i = Vector2i(floori(at.x / CHUNK), floori(at.y / CHUNK))
		var unfinished: Vector2i = Vector2i.MAX
		for z: int in range(middle.y - half.y, middle.y + half.y + 1):
			for x: int in range(middle.x - half.x, middle.x + half.x + 1):
				var c: Vector2i = Vector2i(x, z)
				if live.has(c) or not scatter.squares.has(c):
					continue
				var d: float = distance_to(c, at)
				if d <= _reach:
					_make(c)
				elif d <= _reach + AHEAD:
					_queue.append(c)
		_queue.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return distance_to(a, at) < distance_to(b, at))
		for c: Vector2i in live.keys():
			if distance_to(c, at) > _reach + KEEP:
				_drop(c)
	var until: int = Time.get_ticks_usec() + BUDGET
	while not _queue.is_empty() and Time.get_ticks_usec() < until:
		_make(_queue.pop_front())


## How far from the camera, along the ground, its picture reaches: where the rays through its corners meet the land.
func reach_of(camera: Camera3D) -> float:
	var size: Vector2 = camera.get_viewport().get_visible_rect().size
	var far: float = 0.0
	# The deepest ground about: valleys and ponds lie a few metres under where one stands.
	var low: float = camera.global_position.y - scatter.terrain.height(camera.global_position.x, camera.global_position.z) + 12.0
	for corner: Vector2 in [Vector2.ZERO, Vector2(size.x, 0.0), Vector2(0.0, size.y), size]:
		var ray: Vector3 = camera.project_ray_normal(corner)
		var flat: float = Vector2(ray.x, ray.z).length()
		far = maxf(far, camera.far if ray.y > -0.02 else minf(camera.far, low * flat / -ray.y))
	return far


## From a point to the nearest edge of a square.
static func distance_to(c: Vector2i, at: Vector2) -> float:
	var lo: Vector2 = Vector2(c) * CHUNK
	return at.distance_to(at.clamp(lo, lo + Vector2.ONE * CHUNK))


func _make(c: Vector2i) -> void:
	var keys: Array = []
	for entry: Array in scatter.squares[c]:
		keys.append(entry[0])
		add_child(_node(entry[0], c, entry[1], entry[2]))
	live[c] = keys


func _drop(c: Vector2i) -> void:
	for name: String in live[c]:
		var key: String = ForestScatter.key_of(name, c)
		var node: MultiMeshInstance3D = scatter.chunk_nodes[key]
		scatter.chunk_nodes.erase(key)
		node.queue_free()
	live.erase(c)


func _node(name: String, c: Vector2i, first: int, count: int) -> MultiMeshInstance3D:
	var fam: String = name.substr(0, name.rfind("_"))
	var small: bool = scatter.is_small(fam)
	var mm: MultiMesh = MultiMesh.new()
	RenderingServer.multimesh_set_physics_interpolated(mm.get_rid(), false)
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = scatter._mesh(name, small, fam in ForestScatter.STILL)
	mm.instance_count = count
	mm.buffer = scatter.stock.slice(first * 12, (first + count) * 12)
	var node: MultiMeshInstance3D = MultiMeshInstance3D.new()
	node.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	node.multimesh = mm
	scatter.chunk_nodes[ForestScatter.key_of(name, c)] = node
	if small:
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.visibility_range_end = 70.0
		node.visibility_range_end_margin = 8.0
		node.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
	elif fam in ForestScatter.NO_SHADOW:
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return node
