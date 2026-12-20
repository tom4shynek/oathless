class_name BuildSnap
extends RefCounted
## Where a piece goes when the hammer points at a spot, and whether it may: floors fill the cell under
## the cursor, walls take its nearest edge (standing on a floor beside it, or on the wall already there),
## pillars a corner, roofs a cell at the top of the walls round it (a slope over the next slope goes one
## rise higher), doors hang in a doorway, gates in a gateway, wall things on the wall the cursor is on,
## the rest stands where it points. fit() answers {ok, why, pos, yaw, key, on}.

const CELL: float = BuildPieceDefinition.CELL
## How far from the player the hammer reaches (m).
const REACH: float = 16.0

var base: BaseBuilder
var world: ForestWorld


func _init(builder: BaseBuilder) -> void:
	base = builder
	world = builder.world


## `ground` = where the cursor's ray meets the ground; `ray` = [from, dir] for pieces high up; `hit` = what the ray hit
## among the built pieces ({collider, position} or {}); `turn` = how many times R was pressed; `me` = the player.
func fit(def: BuildPieceDefinition, ground: Vector3, ray: Array, hit: Dictionary, turn: int, me: Vector3) -> Dictionary:
	var out: Dictionary
	match def.snap:
		"floor":
			out = _floor(ground)
		"wall", "gable", "fence":
			out = _edge(def, ground, turn, me)
		"pillar":
			out = _pillar(ground)
		"roof", "ridge":
			out = _roof(def, ground, ray, turn)
		"small":
			out = _small(def, ground, turn)
		"door", "gate":
			out = _leaf(def, ground, turn)
		"wall_mount":
			out = _mount(hit)
		_:
			out = _free(def, ground, turn)
	if not out.get("ok", false):
		return out
	var p: Vector3 = out["pos"]
	var why: String = _land(Vector2(p.x, p.z), def)
	if why == "" and Vector2(p.x - me.x, p.z - me.z).length() > REACH:
		why = "Too far away"
	if why == "" and def.solid and _blocked(def, p, out["yaw"]):
		why = "Something is in the way"
	if why != "":
		out["ok"] = false
		out["why"] = why
	return out


func _fail(why: String, pos: Vector3, yaw: float = 0.0) -> Dictionary:
	return {"ok": false, "why": why, "pos": pos, "yaw": yaw, "key": "", "on": ""}


func _good(pos: Vector3, yaw: float, key: String, on: String = "") -> Dictionary:
	if key != "" and base.keys.has(key):
		return _fail("There is one here already", pos, yaw)
	return {"ok": true, "why": "", "pos": pos, "yaw": yaw, "key": key, "on": on}


# ---------------------------------------------------------------- the grid

func _floor(ground: Vector3) -> Dictionary:
	var c: Vector2i = BaseBuilder.cell_of(Vector2(ground.x, ground.z))
	var mid: Vector2 = BaseBuilder.cell_middle(c)
	var lo: float = INF
	var hi: float = -INF
	for k: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(0, 1), Vector2(1, 1), Vector2(0.5, 0.5), Vector2(0.5, 0), Vector2(0, 0.5), Vector2(1, 0.5), Vector2(0.5, 1)]:
		var q: Vector2 = BaseBuilder.to_world((Vector2(c) + k) * CELL)
		var h: float = world.height_at(q.x, q.y)
		lo = minf(lo, h)
		hi = maxf(hi, h)
	var y: float = hi + 0.06
	for n: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:  # level with the floors beside it
		if base.floors.has(c + n):
			var ny: float = (base.floors[c + n]["pos"] as Vector3).y
			if ny >= hi - 0.02 and ny - lo < 0.9:
				y = ny
				break
	var pos: Vector3 = Vector3(mid.x, y, mid.y)
	if y - lo > 0.9:
		return _fail("Too steep here", pos)
	return _good(pos, BaseBuilder.GRID_YAW, "f|%d|%d" % [c.x, c.y])


## The edge nearest the cursor (a point of the world): "h|i|j" runs along the grid's x at its y = j·CELL, "v|i|j" along its y at x = i·CELL.
static func nearest_edge(world_p: Vector2) -> String:
	var p: Vector2 = BaseBuilder.to_grid(world_p)
	var i: int = floori(p.x / CELL)
	var j: int = floori(p.y / CELL)
	var fx: float = p.x / CELL - i
	var fz: float = p.y / CELL - j
	var best: float = minf(minf(fx, 1.0 - fx), minf(fz, 1.0 - fz))
	if best == fz:
		return "h|%d|%d" % [i, j]
	if best == 1.0 - fz:
		return "h|%d|%d" % [i, j + 1]
	if best == fx:
		return "v|%d|%d" % [i, j]
	return "v|%d|%d" % [i + 1, j]


func _edge(def: BuildPieceDefinition, ground: Vector3, turn: int, me: Vector3) -> Dictionary:
	var edge: String = nearest_edge(Vector2(ground.x, ground.z))
	var mid: Vector2 = BaseBuilder.edge_middle(edge)
	# The front looks at the player; R turns it round. Worked out in the grid's frame, then turned with it.
	var gm: Vector2 = BaseBuilder.to_grid(Vector2(me.x, me.z))
	var gmid: Vector2 = BaseBuilder.to_grid(mid)
	var yaw: float
	if edge.begins_with("h"):
		yaw = 0.0 if gm.y >= gmid.y else PI
	else:
		yaw = PI / 2.0 if gm.x >= gmid.x else -PI / 2.0
	if turn % 2 == 1:
		yaw += PI
	yaw += BaseBuilder.GRID_YAW
	var y: float = -INF
	for c: Vector2i in BaseBuilder.edge_cells(edge):
		if base.floors.has(c):
			y = maxf(y, (base.floors[c]["pos"] as Vector3).y)
	var along: Vector2 = BaseBuilder.to_world(Vector2(1, 0) if edge.begins_with("h") else Vector2(0, 1))
	if y == -INF:
		y = INF
		for k: int in 5:
			var q: Vector2 = mid + along * (k / 4.0 - 0.5) * CELL * 0.9
			y = minf(y, world.height_at(q.x, q.y))
		y -= 0.05
	var side: int = 0
	if def.half:  # the half of the edge the cursor is nearer
		side = 1 if (Vector2(ground.x, ground.z) - mid).dot(along) >= 0.0 else -1
		mid += along * side * CELL / 4.0
	var top: float = base.edge_top(edge, side)
	if def.snap == "fence":
		if top > -INF:
			return _fail("Something stands here already", Vector3(mid.x, y, mid.y), yaw)
	elif top > -INF:
		y = top  # on the wall already standing there
	elif def.snap == "gable":
		return _fail("A gable stands on top of a wall", Vector3(mid.x, y, mid.y), yaw)
	var pos: Vector3 = Vector3(mid.x, y, mid.y)
	if def.half:
		return _good(pos, yaw, "w|%s|%d|%d" % [edge, roundi(y * 4.0), side])
	return _good(pos, yaw, "w|%s|%d" % [edge, roundi(y * 4.0)])


func _pillar(ground: Vector3) -> Dictionary:
	var g: Vector2 = BaseBuilder.to_grid(Vector2(ground.x, ground.z))
	var c: Vector2i = Vector2i(roundi(g.x / CELL), roundi(g.y / CELL))
	var at: Vector2 = BaseBuilder.to_world(Vector2(c) * CELL)
	var y: float = -INF
	for n: Vector2i in [Vector2i(0, 0), Vector2i(-1, 0), Vector2i(0, -1), Vector2i(-1, -1)]:
		if base.floors.has(c + n):
			y = maxf(y, (base.floors[c + n]["pos"] as Vector3).y)
	if y == -INF:
		y = world.height_at(at.x, at.y) - 0.05
	return _good(Vector3(at.x, y, at.y), BaseBuilder.GRID_YAW, "p|%d|%d|%d" % [c.x, c.y, roundi(y * 4.0)])


## Top of what holds a roof over this cell: the walls on its edges, the posts at its corners (-INF = nothing).
func roof_support(c: Vector2i) -> float:
	var top: float = -INF
	for e: String in BaseBuilder.cell_edges(c):
		for p: Dictionary in base.edge_pieces(e):
			if (p["def"] as BuildPieceDefinition).snap == "wall":
				top = maxf(top, (p["pos"] as Vector3).y + (p["def"] as BuildPieceDefinition).height())
	for k: Vector2i in [c, c + Vector2i(1, 0), c + Vector2i(0, 1), c + Vector2i(1, 1)]:
		for key: String in base.keys:
			if key.begins_with("p|%d|%d|" % [k.x, k.y]):
				var p: Dictionary = base.keys[key]
				top = maxf(top, (p["pos"] as Vector3).y + BuildPieceDefinition.WALL_H)
	return top


func _roof(def: BuildPieceDefinition, ground: Vector3, ray: Array, turn: int) -> Dictionary:
	var turned: float = (turn % 4) * PI / 2.0  # in the grid's frame
	var eave: Vector3 = Basis(Vector3.UP, turned) * Vector3(0, 0, 1)
	var down: Vector2i = Vector2i(roundi(eave.x), roundi(eave.z))
	var yaw: float = turned + BaseBuilder.GRID_YAW
	var c: Vector2i = BaseBuilder.cell_of(Vector2(ground.x, ground.z))
	var y: float = -INF
	# Roofs are high: look for the cell where the ray crosses the height a roof there would have.
	for pass_: int in 3:
		y = _roof_height(def, c, down, yaw)
		if y == -INF or ray.size() < 2:
			break
		var from: Vector3 = ray[0]
		var dir: Vector3 = ray[1]
		if absf(dir.y) < 0.01:
			break
		var t: float = (y + 0.6 - from.y) / dir.y
		var at: Vector3 = from + dir * t
		var next: Vector2i = BaseBuilder.cell_of(Vector2(at.x, at.z))
		if next == c:
			break
		c = next
	var mid: Vector2 = BaseBuilder.cell_middle(c)
	if y == -INF:
		return _fail("A roof needs walls or posts under it", Vector3(mid.x, ground.y + BuildPieceDefinition.WALL_H, mid.y), yaw)
	return _good(Vector3(mid.x, y, mid.y), yaw, "r|%d|%d|%d" % [c.x, c.y, roundi(y * 4.0)])


func _roof_height(def: BuildPieceDefinition, c: Vector2i, down: Vector2i, yaw: float) -> float:
	if def.snap == "roof":  # on the slope below it, one rise higher
		for r: Dictionary in base.roofs.get(c + down, []):
			if (r["def"] as BuildPieceDefinition).snap == "roof" and absf(angle_difference(r["yaw"], yaw)) < 0.1:
				return (r["pos"] as Vector3).y + BuildPieceDefinition.RISE
	var top: float = roof_support(c)
	if top == -INF and base.floors.has(c):
		top = (base.floors[c]["pos"] as Vector3).y + BuildPieceDefinition.WALL_H
	return top


## The small roofs: a lean on the half of the cell under the cursor (R turns which way it falls), a corner on its
## quarter; they hang just under the top of the walls near them.
func _small(def: BuildPieceDefinition, ground: Vector3, turn: int) -> Dictionary:
	var turned: float = (turn % 4) * PI / 2.0
	var yaw: float = turned + BaseBuilder.GRID_YAW
	var g: Vector2 = BaseBuilder.to_grid(Vector2(ground.x, ground.z))
	var c: Vector2i = Vector2i(floori(g.x / CELL), floori(g.y / CELL))
	var f: Vector2 = g / CELL - Vector2(c) - Vector2(0.5, 0.5)
	var off: Vector2i
	if def.small == "lean":
		var eave: Vector3 = Basis(Vector3.UP, turned) * Vector3(0, 0, 1)
		var d: Vector2i = Vector2i(roundi(eave.x), roundi(eave.z))
		off = d if f.dot(Vector2(d)) >= 0.0 else -d
	else:
		off = Vector2i(1 if f.x >= 0.0 else -1, 1 if f.y >= 0.0 else -1)
	var at: Vector2 = BaseBuilder.to_world((Vector2(c) + Vector2(0.5, 0.5)) * CELL + Vector2(off) * CELL / 4.0)
	var top: float = roof_support(c)
	for n: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1), Vector2i(1, 1), Vector2i(-1, 1), Vector2i(1, -1), Vector2i(-1, -1)]:
		if top == -INF:
			top = roof_support(c + n)
	if top == -INF and base.floors.has(c):
		top = (base.floors[c]["pos"] as Vector3).y + BuildPieceDefinition.WALL_H
	if top == -INF:
		return _fail("A small roof hangs by a wall", Vector3(at.x, ground.y + 2.0, at.y), yaw)
	var y: float = top - BuildPieceDefinition.RISE / 2.0
	return _good(Vector3(at.x, y, at.y), yaw, "s|%d|%d|%d|%d|%d" % [c.x, c.y, off.x, off.y, roundi(y * 4.0)])


func _leaf(def: BuildPieceDefinition, ground: Vector3, turn: int) -> Dictionary:
	var door: bool = def.snap == "door"
	var best: Dictionary = {}
	var near: float = 2.6
	for rec: Dictionary in base.pieces:
		var d: BuildPieceDefinition = rec["def"]
		if (door and not d.doorway) or (not door and not d.gateway):
			continue
		var dist: float = Vector2((rec["pos"] as Vector3).x - ground.x, (rec["pos"] as Vector3).z - ground.z).length()
		if dist < near:
			near = dist
			best = rec
	if best.is_empty():
		return _fail("Hangs in a doorway" if door else "Hangs in a fence gateway", ground)
	var yaw: float = best["yaw"] + (PI if turn % 2 == 1 else 0.0)
	var half: float = 0.66 if door else 1.42
	var pos: Vector3 = (best["pos"] as Vector3) + Basis(Vector3.UP, yaw) * Vector3(-half, 0.0, 0.0)
	return _good(pos, yaw, "d|" + str(best["key"]), best["key"])


func _mount(hit: Dictionary) -> Dictionary:
	var wall: Dictionary = base.piece_of(hit.get("collider", null))
	var at: Vector3 = hit.get("position", Vector3.ZERO)
	if wall.is_empty() or (wall["def"] as BuildPieceDefinition).snap != "wall":
		return _fail("Hangs on a wall: point at one", at)
	var wpos: Vector3 = wall["pos"]
	var basis: Basis = Basis(Vector3.UP, wall["yaw"])
	var front: Vector3 = basis * Vector3(0, 0, 1)
	var right: Vector3 = basis * Vector3(1, 0, 0)
	var side: float = 1.0 if (at - wpos).dot(front) >= 0.0 else -1.0
	var half: float = (wall["mesh"] as MeshInstance3D).mesh.get_aabb().size.z / 2.0
	var reach: float = maxf(0.0, (wall["mesh"] as MeshInstance3D).mesh.get_aabb().size.x / 2.0 - 0.4)
	var along: float = clampf(snappedf((at - wpos).dot(right), 0.25), -minf(1.1, reach), minf(1.1, reach))
	var pos: Vector3 = wpos + right * along + front * side * (half - 0.02)
	pos.y = wpos.y
	for rec: Dictionary in base.pieces:  # not two things on one spot of a wall
		if rec.get("on", "") == wall["key"] and (rec["pos"] as Vector3).distance_to(pos) < 0.7 and (rec["def"] as BuildPieceDefinition).snap == "wall_mount":
			return _fail("There is something hung here", pos, wall["yaw"])
	return {"ok": true, "why": "", "pos": pos, "yaw": wall["yaw"] + (0.0 if side > 0.0 else PI), "key": "", "on": wall["key"]}


func _free(def: BuildPieceDefinition, ground: Vector3, turn: int) -> Dictionary:
	var y: float = base.floor_at(ground.x, ground.z)
	if y == -INF:
		y = world.height_at(ground.x, ground.z)
	var pos: Vector3 = Vector3(snappedf(ground.x, 0.1), y, snappedf(ground.z, 0.1))
	return {"ok": true, "why": "", "pos": pos, "yaw": BaseBuilder.GRID_YAW + deg_to_rad(def.turn_step) * turn, "key": "", "on": ""}


# ---------------------------------------------------------------- the land

func _land(p: Vector2, def: BuildPieceDefinition) -> String:
	var t: ForestTerrain = world.terrain
	if absf(p.x) > ForestTerrain.WIDE - 6.0 or p.y > ForestTerrain.BOTTOM - 6.0 or p.y < 6.0 - ForestTerrain.TOP:
		return "The edge of the world"
	if t.taint(p) > 0.02:
		return "The blight would eat it"
	if t.place_mask(p) > 0.15:
		return "Too close to an old place"
	if t.brook_dist(p) < 2.6 or t.pond_dist(p) < 1.25:
		return "Too near the water"
	if def.is_structure() and not def.is_roof() and t.path_dist(p) < 1.2:
		return "Not on the path"
	return ""


## Do trees, rocks, stations or other furniture stand where it would? (Walls and floors may touch each other.)
func _blocked(def: BuildPieceDefinition, pos: Vector3, yaw: float) -> bool:
	var size: Vector3
	var mid: Vector3
	match def.snap:
		"floor":
			size = Vector3(2.7, 1.4, 2.7)
			mid = Vector3(0, 0.8, 0)
		"wall", "fence", "gable":
			size = Vector3(2.6, 1.6, 0.25)
			mid = Vector3(0, 1.0, 0)
		"pillar":
			size = Vector3(0.36, 1.6, 0.36)
			mid = Vector3(0, 1.0, 0)
		"free":
			var box: AABB = world.scatter.kit_mesh(def.model).get_aabb()
			size = Vector3(box.size.x * 0.7, minf(box.size.y, 1.6), box.size.z * 0.7)
			mid = Vector3(box.get_center().x, 0.15 + size.y / 2.0, box.get_center().z)
		_:
			return false
	var shape: BoxShape3D = BoxShape3D.new()
	shape.size = size.max(Vector3.ONE * 0.1)
	var q: PhysicsShapeQueryParameters3D = PhysicsShapeQueryParameters3D.new()
	q.shape = shape
	q.collision_mask = 1
	var basis: Basis = Basis(Vector3.UP, yaw)
	q.transform = Transform3D(basis, pos + basis * mid)
	var space: PhysicsDirectSpaceState3D = base.get_world_3d().direct_space_state
	for r: Dictionary in space.intersect_shape(q, 12):
		var built: Dictionary = base.piece_of(r["collider"])
		if built.is_empty() or def.snap == "free":
			return true
	return false
