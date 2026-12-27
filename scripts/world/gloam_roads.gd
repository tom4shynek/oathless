class_name GloamRoads
extends RefCounted
## Lays the roads of the Gloamfields: from the three gates to the places and between them (GloamPlaces.ROADS), round the
## waters and rocks, over ground already trodden where that is no detour, winding a little.

const CELL: float = 8.0

var t: GloamTerrain
var _grid: AStarGrid2D = AStarGrid2D.new()
var _wind: FastNoiseLite


func _init(terrain: GloamTerrain, seed_value: int) -> void:
	t = terrain
	_wind = ForestTerrain._noise(seed_value + 850, 0.02, 2)


func _point(c: Vector2i) -> Vector2:
	return Vector2(GloamPlaces.FROM + (c.x + 0.5) * CELL, -ForestTerrain.TOP + (c.y + 0.5) * CELL)


func _cell(p: Vector2) -> Vector2i:
	return Vector2i(int((p.x - GloamPlaces.FROM) / CELL), int((p.y + ForestTerrain.TOP) / CELL)).clamp(Vector2i.ZERO, _grid.region.size - Vector2i.ONE)


func lay() -> Array[PackedVector2Array]:
	_grid.region = Rect2i(0, 0, int(ForestTerrain.SIZE / CELL), int(ForestTerrain.DEEP / CELL))
	_grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	_grid.update()
	for y: int in _grid.region.size.y:
		for x: int in _grid.region.size.x:
			var c: Vector2i = Vector2i(x, y)
			var p: Vector2 = _point(c)
			var solid: bool = x < 9 or x > _grid.region.size.x - 3 or y < 2 or y > _grid.region.size.y - 3
			for pond: Dictionary in GloamPlaces.PONDS:
				solid = solid or ((p - pond["at"]) / (pond["size"] as Vector2)).length() < 1.75
			_grid.set_point_solid(c, solid)
			_grid.set_point_weight_scale(c, 1.6 + _wind.get_noise_2d(p.x, p.y) * 1.6)
	var out: Array[PackedVector2Array] = []
	for line: Array in GloamPlaces.GATE_ROADS:
		out.append(PackedVector2Array(line))
	for pair: Array in GloamPlaces.ROADS:
		var from: Vector2 = _start(pair[0])
		var to: Vector2 = WorldPlaces.centre(pair[1])
		out.append(_road(from, to, pair[0], pair[1]))
	return out


func _start(id: String) -> Vector2:
	return (GloamPlaces.GATE_ROADS[int(id)][-1] as Vector2) if id.is_valid_int() else WorldPlaces.centre(id)


func _road(from: Vector2, to: Vector2, a: String, b: String) -> PackedVector2Array:
	var others: Array[Vector2i] = []  # round the places it does not go to
	for id: String in GloamPlaces.ids():
		if id == a or id == b:
			continue
		var c: Vector2 = WorldPlaces.centre(id)
		var r: float = float(WorldPlaces.PLACES[id]["radius"]) + 8.0
		for y: int in range(_cell(c - Vector2(0, r)).y, _cell(c + Vector2(0, r)).y + 1):
			for x: int in range(_cell(c - Vector2(r, 0)).x, _cell(c + Vector2(r, 0)).x + 1):
				if _point(Vector2i(x, y)).distance_to(c) < r and not _grid.is_point_solid(Vector2i(x, y)):
					_grid.set_point_solid(Vector2i(x, y), true)
					others.append(Vector2i(x, y))
	var cells: Array[Vector2i] = _grid.get_id_path(_cell(from), _cell(to), true)
	for c: Vector2i in others:
		_grid.set_point_solid(c, false)
	var line: PackedVector2Array = [from]
	for i: int in range(1, cells.size() - 1):
		_grid.set_point_weight_scale(cells[i], 0.45)
		if i % 3 == 0:
			var p: Vector2 = _point(cells[i])
			var q: Vector2 = p + Vector2(_wind.get_noise_2d(p.x * 3.0, p.y), _wind.get_noise_2d(p.y * 3.0, p.x)) * 5.0
			line.append(q)
	line.append(to)
	line = GloamTerrain._smooth(line)
	# It ends in the yard, not in the middle of what stands there.
	var end: PackedVector2Array = []
	for p: Vector2 in line:
		if (a.is_valid_int() or p.distance_to(from) > float(WorldPlaces.PLACES[a]["radius"]) * 0.42) and p.distance_to(to) > float(WorldPlaces.PLACES[b]["radius"]) * 0.42:
			end.append(p)
	return end
