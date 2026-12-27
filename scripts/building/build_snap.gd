class_name BuildSnap
extends RefCounted
## Where a piece goes when the hammer points at a spot, and whether it may, on the grid of 1.5 m (half a piece): floors
## cover the cells round the cursor, walls take the nearest line (standing on a floor beside it, or on the wall already there),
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
## among the built pieces ({collider, position} or {}); `turn` = how many times R was pressed; `me` = the player;
## `fine` = degrees more for what stands freely (Shift + wheel).
func fit(def: BuildPieceDefinition, ground: Vector3, ray: Array, hit: Dictionary, turn: int, me: Vector3, fine: float = 0.0) -> Dictionary:
	var out: Dictionary
	match def.snap:
		"floor":
			out = _floor(def, ground, turn)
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
			out = _free(def, ground, turn, fine)
	if not out.get("ok", false):
		return out
	var p: Vector3 = out["pos"]
	var why: String = _land(Vector2(p.x, p.z), def)
	if why == "" and Vector2(p.x - me.x, p.z - me.z).length() > REACH:
		why = "Too far away"
	if why == "" and def.solid and _blocked(def, p, out["yaw"]):
		why = "Dig out the stump first" if world.harvest.stump_near(Vector2(p.x, p.z), def.footprint().length() / 2.0 + 0.2) else "Something is in the way"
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

const STEP: float = BuildPieceDefinition.STEP


## Where a piece of this outline (turned, in the grid's frame) goes round the cursor, in the grid's frame: along a side
## of an even number of steps its middle is on a line of the grid, along an odd one between two.
static func snap_middle(g: Vector2, s: Vector2) -> Vector2:
	var p: Vector2 = g / STEP
	var out: Vector2
	out.x = roundf(p.x) if maxi(1, roundi(s.x / STEP)) % 2 == 0 else floorf(p.x) + 0.5
	out.y = roundf(p.y) if maxi(1, roundi(s.y / STEP)) % 2 == 0 else floorf(p.y) + 0.5
	return out * STEP


## Key part for a middle (in half steps, so every middle has its own).
static func _at(g: Vector2) -> String:
	return "%d|%d" % [roundi(g.x / STEP * 2.0), roundi(g.y / STEP * 2.0)]


func _floor(def: BuildPieceDefinition, ground: Vector3, turn: int) -> Dictionary:
	var fp: Vector2 = def.footprint()
	var yaw: float = BaseBuilder.GRID_YAW + (PI / 2.0 if turn % 2 == 1 and not is_equal_approx(fp.x, fp.y) else 0.0)
	var s: Vector2 = BaseBuilder.turned_size(def, yaw)
	var g: Vector2 = snap_middle(BaseBuilder.to_grid(Vector2(ground.x, ground.z)), s)
	var mid: Vector2 = BaseBuilder.to_world(g)
	var cells: Array[Vector2i] = BaseBuilder.cells_under(def, Vector3(mid.x, 0.0, mid.y), yaw)
	var lo: float = INF
	var hi: float = -INF
	for kx: float in [0.0, 0.5, 1.0]:
		for ky: float in [0.0, 0.5, 1.0]:
			var q: Vector2 = BaseBuilder.to_world(g + Vector2((kx - 0.5) * s.x, (ky - 0.5) * s.y))
			var h: float = world.height_at(q.x, q.y)
			lo = minf(lo, h)
			hi = maxf(hi, h)
	var y: float = hi + 0.06
	var level: bool = false
	for c: Vector2i in cells:  # level with the floors beside it
		for n: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			if level or cells.has(c + n) or not base.floors.has(c + n):
				continue
			var ny: float = (base.floors[c + n]["pos"] as Vector3).y
			if ny >= hi - 0.02 and ny - lo < 0.9:
				y = ny
				level = true
	var pos: Vector3 = Vector3(mid.x, y, mid.y)
	for c: Vector2i in cells:
		if base.floors.has(c):
			return _fail("There is a floor here already", pos, yaw)
	if y - lo > 0.9:
		return _fail("Too steep here", pos, yaw)
	return _good(pos, yaw, "F|" + _at(g))


## The line of the grid an edge piece of n steps goes on near the cursor: [horizontal?, middle in the grid's frame (m)].
## A line that would run (even partly) through the inside of one floor counts a little farther than the floor's outer
## edges, so a wall goes round a floor (aiming at a wall's middle is aiming at the crossing of two lines) unless the
## cursor is plainly on a line across it.
func edge_line(world_p: Vector2, n: int) -> Array:
	var p: Vector2 = BaseBuilder.to_grid(world_p) / STEP
	var best: Array = []
	var score: float = INF
	for horizontal: bool in [true, false]:
		var along: float = p.x if horizontal else p.y
		var across: float = roundf(p.y if horizontal else p.x)
		var m: float = roundf(along) if n % 2 == 0 else floorf(along) + 0.5
		var g: Vector2 = (Vector2(m, across) if horizontal else Vector2(across, m)) * STEP
		var d: float = absf((p.y if horizontal else p.x) - across)
		var inner: bool = false
		for k: int in n:
			var i: int = roundi(m - n / 2.0) + k
			var e: String = ("h|%d|%d" % [i, roundi(across)]) if horizontal else ("v|%d|%d" % [roundi(across), i])
			var cs: Array[Vector2i] = BaseBuilder.edge_cells(e)
			inner = inner or (base.floors.has(cs[0]) and is_same(base.floors[cs[0]], base.floors.get(cs[1], {})))
		if inner:
			d += 0.3
		if d < score:
			score = d
			best = [horizontal, g]
	return best


func _edge(def: BuildPieceDefinition, ground: Vector3, turn: int, me: Vector3) -> Dictionary:
	var n: int = maxi(1, roundi(def.footprint().x / STEP))
	var line: Array = edge_line(Vector2(ground.x, ground.z), n)
	var horizontal: bool = line[0]
	var gmid: Vector2 = line[1]
	var mid: Vector2 = BaseBuilder.to_world(gmid)
	# The front looks at the player; R turns it round. Worked out in the grid's frame, then turned with it.
	var gm: Vector2 = BaseBuilder.to_grid(Vector2(me.x, me.z))
	var yaw: float
	if horizontal:
		yaw = 0.0 if gm.y >= gmid.y else PI
	else:
		yaw = PI / 2.0 if gm.x >= gmid.x else -PI / 2.0
	if turn % 2 == 1:
		yaw += PI
	yaw += BaseBuilder.GRID_YAW
	var edges: PackedStringArray = BaseBuilder.edges_under(def, Vector3(mid.x, 0.0, mid.y), yaw)
	var y: float = -INF
	var top: float = -INF
	for e: String in edges:
		top = maxf(top, base.edge_top(e))
		for c: Vector2i in BaseBuilder.edge_cells(e):
			if base.floors.has(c):
				y = maxf(y, (base.floors[c]["pos"] as Vector3).y)
	var along: Vector2 = BaseBuilder.to_world(Vector2(1, 0) if horizontal else Vector2(0, 1))
	if y == -INF:
		y = INF
		for k: int in 5:
			var q: Vector2 = mid + along * (k / 4.0 - 0.5) * n * STEP * 0.9
			y = minf(y, world.height_at(q.x, q.y))
		y -= 0.05
	if def.snap == "fence":
		if top > -INF:
			return _fail("Something stands here already", Vector3(mid.x, y, mid.y), yaw)
	elif top > -INF:
		y = top  # on the wall already standing there
	elif def.snap == "gable":
		return _fail("A gable stands on top of a wall", Vector3(mid.x, y, mid.y), yaw)
	return _good(Vector3(mid.x, y, mid.y), yaw, "W|%s|%d|%d" % [edges[0], n, roundi(y * 4.0)])


func _pillar(ground: Vector3) -> Dictionary:
	var g: Vector2 = BaseBuilder.to_grid(Vector2(ground.x, ground.z))
	var c: Vector2i = Vector2i(roundi(g.x / STEP), roundi(g.y / STEP))
	var at: Vector2 = BaseBuilder.to_world(Vector2(c) * STEP)
	var y: float = -INF
	for n: Vector2i in [Vector2i(0, 0), Vector2i(-1, 0), Vector2i(0, -1), Vector2i(-1, -1)]:
		if base.floors.has(c + n):
			y = maxf(y, (base.floors[c + n]["pos"] as Vector3).y)
	if y == -INF:
		y = world.height_at(at.x, at.y) - 0.05
	return _good(Vector3(at.x, y, at.y), BaseBuilder.GRID_YAW, "P|%d|%d|%d" % [c.x, c.y, roundi(y * 4.0)])


## Top of what holds a roof over these cells: the walls on their edges, the posts at their corners (-INF = nothing).
func roof_support(cells: Array[Vector2i]) -> float:
	var top: float = -INF
	for c: Vector2i in cells:
		for e: String in BaseBuilder.cell_edges(c):
			for p: Dictionary in base.edge_pieces(e):
				if (p["def"] as BuildPieceDefinition).snap == "wall":
					top = maxf(top, (p["pos"] as Vector3).y + (p["def"] as BuildPieceDefinition).height())
		for k: Vector2i in [c, c + Vector2i(1, 0), c + Vector2i(0, 1), c + Vector2i(1, 1)]:
			for p: Dictionary in base.posts.get(k, []):
				top = maxf(top, (p["pos"] as Vector3).y + BuildPieceDefinition.WALL_H)
	return top


func _floor_under(cells: Array[Vector2i]) -> float:
	var y: float = -INF
	for c: Vector2i in cells:
		if base.floors.has(c):
			y = maxf(y, (base.floors[c]["pos"] as Vector3).y)
	return y


func _roof(def: BuildPieceDefinition, ground: Vector3, ray: Array, turn: int) -> Dictionary:
	var turned: float = (turn % 4) * PI / 2.0  # in the grid's frame
	var eave: Vector3 = Basis(Vector3.UP, turned) * Vector3(0, 0, 1)
	var down: Vector2 = Vector2(roundf(eave.x), roundf(eave.z))
	var yaw: float = turned + BaseBuilder.GRID_YAW
	var s: Vector2 = BaseBuilder.turned_size(def, yaw)
	var g: Vector2 = snap_middle(BaseBuilder.to_grid(Vector2(ground.x, ground.z)), s)
	var y: float = -INF
	# Roofs are high: look for the place where the ray crosses the height a roof there would have.
	for pass_: int in 3:
		y = _roof_height(def, g, s, down, yaw)
		if y == -INF or ray.size() < 2:
			break
		var from: Vector3 = ray[0]
		var dir: Vector3 = ray[1]
		if absf(dir.y) < 0.01:
			break
		var t: float = (y + 0.6 - from.y) / dir.y
		var at: Vector3 = from + dir * t
		var next: Vector2 = snap_middle(BaseBuilder.to_grid(Vector2(at.x, at.z)), s)
		if next.is_equal_approx(g):
			break
		g = next
	var mid: Vector2 = BaseBuilder.to_world(g)
	if y == -INF:
		return _fail("A roof needs walls or posts under it", Vector3(mid.x, ground.y + BuildPieceDefinition.WALL_H, mid.y), yaw)
	var pos: Vector3 = Vector3(mid.x, y, mid.y)
	for c: Vector2i in BaseBuilder.cells_under(def, pos, yaw):
		for r: Dictionary in base.roofs.get(c, []):
			if absf((r["pos"] as Vector3).y - y) < 0.2:
				return _fail("There is a roof here already", pos, yaw)
	return _good(pos, yaw, "R|%s|%d" % [_at(g), roundi(y * 4.0)])


func _roof_height(def: BuildPieceDefinition, g: Vector2, s: Vector2, down: Vector2, yaw: float) -> float:
	var mid: Vector2 = BaseBuilder.to_world(g)
	var cells: Array[Vector2i] = BaseBuilder.cells_under(def, Vector3(mid.x, 0.0, mid.y), yaw)
	if def.snap == "roof":  # on the slope below it, one rise higher
		var deep: float = absf(down.dot(s))
		var below: Vector2i = BaseBuilder.cell_of(BaseBuilder.to_world(g + down * (deep + STEP) / 2.0))
		for r: Dictionary in base.roofs.get(below, []):
			var rd: BuildPieceDefinition = r["def"]
			if rd.snap == "roof" and absf(angle_difference(r["yaw"], yaw)) < 0.1:
				return (r["pos"] as Vector3).y + rd.footprint().y * BuildPieceDefinition.RISE / BuildPieceDefinition.CELL
	var top: float = roof_support(cells)
	if top == -INF and _floor_under(cells) > -INF:
		top = _floor_under(cells) + BuildPieceDefinition.WALL_H
	return top


## The small roofs: a lean (3 x 1.5 m) or a corner (1.5 x 1.5 m) where the cursor is (R turns which way it falls);
## they hang just under the top of the walls near them.
func _small(def: BuildPieceDefinition, ground: Vector3, turn: int) -> Dictionary:
	var turned: float = (turn % 4) * PI / 2.0
	var yaw: float = turned + BaseBuilder.GRID_YAW
	var s: Vector2 = BaseBuilder.turned_size(def, yaw)
	var g: Vector2 = snap_middle(BaseBuilder.to_grid(Vector2(ground.x, ground.z)), s)
	var at: Vector2 = BaseBuilder.to_world(g)
	var cells: Array[Vector2i] = BaseBuilder.cells_under(def, Vector3(at.x, 0.0, at.y), yaw)
	var round_it: Array[Vector2i] = []
	for c: Vector2i in cells:
		for n: Vector2i in [Vector2i(0, 0), Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1), Vector2i(1, 1), Vector2i(-1, 1), Vector2i(1, -1), Vector2i(-1, -1)]:
			if not round_it.has(c + n):
				round_it.append(c + n)
	var top: float = roof_support(cells)
	if top == -INF:
		top = roof_support(round_it)
	if top == -INF and _floor_under(round_it) > -INF:
		top = _floor_under(round_it) + BuildPieceDefinition.WALL_H
	if top == -INF:
		return _fail("A small roof hangs by a wall", Vector3(at.x, ground.y + 2.0, at.y), yaw)
	var y: float = top - BuildPieceDefinition.RISE / 2.0
	return _good(Vector3(at.x, y, at.y), yaw, "S|%s|%d|%d" % [_at(g), turn % 4, roundi(y * 4.0)])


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


func _free(def: BuildPieceDefinition, ground: Vector3, turn: int, fine: float) -> Dictionary:
	var y: float = base.floor_at(ground.x, ground.z)
	if y == -INF:
		y = world.height_at(ground.x, ground.z)
	var pos: Vector3 = Vector3(snappedf(ground.x, 0.1), y, snappedf(ground.z, 0.1))
	return {"ok": true, "why": "", "pos": pos, "yaw": BaseBuilder.GRID_YAW + deg_to_rad(def.turn_step * turn + fine), "key": "", "on": ""}


# ---------------------------------------------------------------- the land

func _land(p: Vector2, def: BuildPieceDefinition) -> String:
	var t: ForestTerrain = world.terrain
	if p.x < 6.0 - ForestTerrain.WIDE or p.x > ForestTerrain.EAST - 6.0 or p.y > ForestTerrain.BOTTOM - 6.0 or p.y < 6.0 - ForestTerrain.TOP:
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
			var fp: Vector2 = def.footprint()
			size = Vector3(fp.x - 0.3, 1.4, fp.y - 0.3)
			mid = Vector3(0, 0.8, 0)
		"wall", "fence", "gable":
			size = Vector3(def.footprint().x - 0.4, 1.6, 0.25)
			mid = Vector3(0, 1.0, 0)
		"pillar":
			size = Vector3(0.36, 1.6, 0.36)
			mid = Vector3(0, 1.0, 0)
		"free":
			var box: AABB = base.mesh_of(def).get_aabb()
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
