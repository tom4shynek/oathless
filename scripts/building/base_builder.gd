class_name BaseBuilder
extends Node3D
## What the player has built: every placed piece with its model, the bodies it blocks by, its light,
## its door that swings. Knows the grid (BuildPieceDefinition.STEP, 1.5 m: half a piece): which of its cells have a floor
## and how high, which pieces stand on each of its edges, one on another (a whole wall stands on two edges, a floor on
## four cells). Where a piece lies on the grid comes from where it stands and how it is turned, so old journeys' houses
## (built on a grid of 3 m, every line of which is a line of this one) find their places too. The player stands on the floors
## (ForestWorld.stand_height asks floor_at); the roofs of the house he is in hide (HouseView tells when). Saved as a list of pieces.
## Where a piece may go is BuildSnap's business; placing and taking down from the hammer is BuildMode's.

signal changed
signal door_moved(rec: Dictionary)

## Physics: pieces that block stand in the world's layer (1); every piece is in layer 4 so a ray can pick it.
const PICK_LAYER: int = 8
const DOOR_OPEN: float = deg_to_rad(-100.0)
## The light of the fires shows within this distance of the player (m).
const LIGHT_REACH: float = 45.0

var world: ForestWorld
var player: Node3D
## Stations are pieces in this journey's save (false after loading one from when they had their places by the homestead).
var knows_stations: bool = true
## Every placed piece: {def, pos (Vector3: base, the hinge of a door), yaw, key, cell, edge, node, mesh, body, light, open}.
var pieces: Array[Dictionary] = []
## Cell of the grid -> the floor over it.
var floors: Dictionary[Vector2i, Dictionary] = {}
## Edge key ("h|i|j" along x at z = j·STEP, "v|i|j" along z at x = i·STEP) -> the pieces on it, lowest first.
var edges: Dictionary[String, Array] = {}
## Cell -> roofs over it.
var roofs: Dictionary[Vector2i, Array] = {}
## Point of the grid -> the posts standing on it.
var posts: Dictionary[Vector2i, Array] = {}
var keys: Dictionary[String, Dictionary] = {}
## Piece id -> its mesh, where that is not of the kit.
var _own_meshes: Dictionary[String, Mesh] = {}
var _hidden: Array[Dictionary] = []
var _time: float = 0.0


func setup(forest: ForestWorld, who: Node3D) -> void:
	world = forest
	player = who
	world.base = self


# ---------------------------------------------------------------- the grid

## The grid stands turned by this much (a yaw) to the world, and so to the camera that always looks north:
## a house shows its corner and two outer walls, never one flat front.
const GRID_YAW: float = PI / 4.0


## A point of the world in the grid's own frame (x along a row of cells, y along a column), and back.
static func to_grid(p: Vector2) -> Vector2:
	var c: float = cos(GRID_YAW)
	var s: float = sin(GRID_YAW)
	return Vector2(c * p.x - s * p.y, s * p.x + c * p.y)


static func to_world(g: Vector2) -> Vector2:
	var c: float = cos(GRID_YAW)
	var s: float = sin(GRID_YAW)
	return Vector2(c * g.x + s * g.y, -s * g.x + c * g.y)


static func cell_of(p: Vector2) -> Vector2i:
	var g: Vector2 = to_grid(p)
	return Vector2i(floori(g.x / BuildPieceDefinition.STEP), floori(g.y / BuildPieceDefinition.STEP))


## Middle of a cell, in the world.
static func cell_middle(c: Vector2i) -> Vector2:
	return to_world((Vector2(c) + Vector2(0.5, 0.5)) * BuildPieceDefinition.STEP)


## A block of a whole piece (3 x 3 m, two cells each way) under a point, and its middle: for tools and tests.
static func block_of(p: Vector2) -> Vector2i:
	var g: Vector2 = to_grid(p)
	return Vector2i(floori(g.x / BuildPieceDefinition.CELL), floori(g.y / BuildPieceDefinition.CELL))


static func block_middle(c: Vector2i) -> Vector2:
	return to_world((Vector2(c) + Vector2(0.5, 0.5)) * BuildPieceDefinition.CELL)


## Middle of an edge, in the world.
static func edge_middle(edge: String) -> Vector2:
	var parts: PackedStringArray = edge.split("|")
	var i: int = parts[1].to_int()
	var j: int = parts[2].to_int()
	if parts[0] == "h":
		return to_world(Vector2((i + 0.5) * BuildPieceDefinition.STEP, j * BuildPieceDefinition.STEP))
	return to_world(Vector2(i * BuildPieceDefinition.STEP, (j + 0.5) * BuildPieceDefinition.STEP))


## The two cells an edge lies between.
static func edge_cells(edge: String) -> Array[Vector2i]:
	var parts: PackedStringArray = edge.split("|")
	var c: Vector2i = Vector2i(parts[1].to_int(), parts[2].to_int())
	return [c, c - (Vector2i(0, 1) if parts[0] == "h" else Vector2i(1, 0))]


static func cell_edges(c: Vector2i) -> PackedStringArray:
	return ["h|%d|%d" % [c.x, c.y], "h|%d|%d" % [c.x, c.y + 1], "v|%d|%d" % [c.x, c.y], "v|%d|%d" % [c.x + 1, c.y]]


## A piece's outline turned as it stands, in the grid's frame (x, y in m; an edge piece's other side is 0).
static func turned_size(def: BuildPieceDefinition, yaw: float) -> Vector2:
	var fp: Vector2 = def.footprint()
	return fp if posmod(roundi((yaw - GRID_YAW) / (PI / 2.0)), 2) == 0 else Vector2(fp.y, fp.x)


## The cells a floor or a roof standing at pos covers.
static func cells_under(def: BuildPieceDefinition, pos: Vector3, yaw: float) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	var s: Vector2 = turned_size(def, yaw)
	if s.x <= 0.0 or s.y <= 0.0:
		return out
	var g: Vector2 = to_grid(Vector2(pos.x, pos.z)) / BuildPieceDefinition.STEP
	var nx: int = maxi(1, roundi(s.x / BuildPieceDefinition.STEP))
	var ny: int = maxi(1, roundi(s.y / BuildPieceDefinition.STEP))
	var x0: int = roundi(g.x - nx / 2.0)
	var y0: int = roundi(g.y - ny / 2.0)
	for i: int in nx:
		for j: int in ny:
			out.append(Vector2i(x0 + i, y0 + j))
	return out


## The edges a wall, gable or fence standing at pos covers (one for a half, two for a whole one).
static func edges_under(def: BuildPieceDefinition, pos: Vector3, yaw: float) -> PackedStringArray:
	var out: PackedStringArray = []
	var s: Vector2 = turned_size(def, yaw)
	var g: Vector2 = to_grid(Vector2(pos.x, pos.z)) / BuildPieceDefinition.STEP
	var n: int = maxi(1, roundi(maxf(s.x, s.y) / BuildPieceDefinition.STEP))
	if s.x >= s.y:
		var i0: int = roundi(g.x - n / 2.0)
		for k: int in n:
			out.append("h|%d|%d" % [i0 + k, roundi(g.y)])
	else:
		var j0: int = roundi(g.y - n / 2.0)
		for k: int in n:
			out.append("v|%d|%d" % [roundi(g.x), j0 + k])
	return out


## The point of the grid a post stands on.
static func point_of(pos: Vector3) -> Vector2i:
	var g: Vector2 = to_grid(Vector2(pos.x, pos.z)) / BuildPieceDefinition.STEP
	return Vector2i(roundi(g.x), roundi(g.y))


## Height of the floor under a point, or -INF where there is none.
func floor_at(x: float, z: float) -> float:
	var f: Dictionary = floors.get(cell_of(Vector2(x, z)), {})
	return -INF if f.is_empty() else (f["pos"] as Vector3).y


## Top of the highest piece standing on an edge (-INF = none).
func edge_top(edge: String) -> float:
	var top: float = -INF
	for p: Dictionary in edges.get(edge, []):
		top = maxf(top, (p["pos"] as Vector3).y + (p["def"] as BuildPieceDefinition).height())
	return top


func edge_pieces(edge: String) -> Array:
	return edges.get(edge, [])


# ---------------------------------------------------------------- placing and taking down

## Puts a piece up (BuildSnap said where). Spends nothing: the caller pays.
func add(def: BuildPieceDefinition, pos: Vector3, yaw: float, key: String, open: bool = false) -> Dictionary:
	var rec: Dictionary = {"def": def, "pos": pos, "yaw": yaw, "key": key, "open": open}
	if def.snap == "floor":
		rec["cells"] = cells_under(def, pos, yaw)
		for c: Vector2i in rec["cells"]:
			floors[c] = rec
	elif def.on_edge():
		rec["edges"] = edges_under(def, pos, yaw)
		for e: String in rec["edges"]:
			var list: Array = edges.get(e, [])
			list.append(rec)
			list.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return (a["pos"] as Vector3).y < (b["pos"] as Vector3).y)
			edges[e] = list
	elif def.snap == "roof" or def.snap == "ridge" or def.snap == "small":
		rec["cells"] = cells_under(def, pos, yaw)
		for c: Vector2i in rec["cells"]:
			var over: Array = roofs.get(c, [])
			over.append(rec)
			roofs[c] = over
	elif def.snap == "pillar":
		rec["point"] = point_of(pos)
		var here: Array = posts.get(rec["point"], [])
		here.append(rec)
		posts[rec["point"]] = here
	if key != "":
		keys[key] = rec
	_make(rec)
	pieces.append(rec)
	if def.snap == "floor" or def.station != "" or def.storage > 0:
		_clear_ground(rec)
	changed.emit()
	return rec


## The model of a piece: of the kit, or a station's or a wonder's own.
func mesh_of(def: BuildPieceDefinition) -> Mesh:
	if def.npc != "":
		if not _own_meshes.has(def.id):
			_own_meshes[def.id] = NpcActor3D.still(NpcDefinition.by_id(def.npc), self)
		return _own_meshes[def.id]
	if def.station == "" and def.scene == "":
		return world.scatter.kit_mesh(def.model)
	if not _own_meshes.has(def.id):
		var model: Node = (load(def.scene if def.scene != "" else StationDefinition.load_all()[def.station].model_3d) as PackedScene).instantiate()
		var mesh: Mesh = (model.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh
		if def.scene != "":
			CosmeticLook.enchant(mesh)
		_own_meshes[def.id] = mesh
		model.free()
	return _own_meshes[def.id]


## Is anything built within `reach` of a point (m, to the middle of its piece)?
func is_near(p: Vector2, reach: float) -> bool:
	return pieces.any(func(rec: Dictionary) -> bool: return Vector2((rec["pos"] as Vector3).x, (rec["pos"] as Vector3).z).distance_squared_to(p) < reach * reach)


## The storage chest in reach ({} = none), from its edge.
func nearest_store(p: Vector2, reach: float) -> Dictionary:
	var best: Dictionary = {}
	var near: float = reach
	for rec: Dictionary in pieces:
		if not rec.has("store"):
			continue
		var d: float = store_distance(rec, p)
		if d < near:
			near = d
			best = rec
	return best


func store_distance(rec: Dictionary, p: Vector2) -> float:
	var pos: Vector3 = rec["pos"]
	var local: Vector3 = Basis(Vector3.UP, rec["yaw"]).inverse() * Vector3(p.x - pos.x, 0.0, p.y - pos.z)
	var half: Vector3 = mesh_of(rec["def"]).get_aabb().size / 2.0
	return Vector2(maxf(absf(local.x) - half.x, 0.0), maxf(absf(local.z) - half.z, 0.0)).length()


## A chest with something in it has to be emptied before it is taken down.
static func is_full(rec: Dictionary) -> bool:
	return rec.has("store") and (rec["store"] as Inventory).free_slots() < (rec["store"] as Inventory).size()


func remove(rec: Dictionary) -> void:
	var def: BuildPieceDefinition = rec["def"]
	pieces.erase(rec)
	keys.erase(rec["key"])
	if def.snap == "floor":
		for c: Vector2i in rec.get("cells", []):
			if is_same(floors.get(c, {}), rec):
				floors.erase(c)
	_restore_ground(rec)
	if rec.has("station"):  # gone at once for whoever looks for one
		(rec["station"] as Node).remove_from_group(CraftingStation3D.GROUP)
	for e: String in rec.get("edges", []):
		(edges.get(e, []) as Array).erase(rec)
	if def.snap != "floor":
		for c: Vector2i in rec.get("cells", []):
			(roofs.get(c, []) as Array).erase(rec)
	if rec.has("point"):
		(posts.get(rec["point"], []) as Array).erase(rec)
	(rec["node"] as Node3D).queue_free()
	changed.emit()


## What leans on this piece and must come down first (doors in a doorway, what hangs on a wall, pieces above it).
func depends_on(rec: Dictionary) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var def: BuildPieceDefinition = rec["def"]
	for p: Dictionary in pieces:
		if p == rec:
			continue
		if p.get("on", "") == rec["key"] and rec["key"] != "":
			out.append(p)
		elif def.on_edge() and p.has("edges") and (p["pos"] as Vector3).y > (rec["pos"] as Vector3).y + 0.1:
			for e: String in p["edges"]:
				if (rec["edges"] as PackedStringArray).has(e):
					out.append(p)
					break
	return out


func piece_of(collider: Object) -> Dictionary:
	if collider is Node and (collider as Node).has_meta("piece"):
		var at: int = pieces.find((collider as Node).get_meta("piece"))
		return pieces[at] if at >= 0 else {}
	return {}


func nearest_door(p: Vector2, reach: float) -> Dictionary:
	var best: Dictionary = {}
	var near: float = reach
	for rec: Dictionary in pieces:
		var def: BuildPieceDefinition = rec["def"]
		if def.snap != "door" and def.snap != "gate":
			continue
		var d: float = door_middle(rec).distance_to(p)
		if d < near:
			near = d
			best = rec
	return best


## Middle of a door's leaf on the ground, shut.
func door_middle(rec: Dictionary) -> Vector2:
	var half: float = 0.64 if (rec["def"] as BuildPieceDefinition).snap == "door" else 1.4
	var hinge: Vector3 = rec["pos"]
	var along: Vector3 = Basis(Vector3.UP, rec["yaw"]) * Vector3(half, 0.0, 0.0)
	return Vector2(hinge.x + along.x, hinge.z + along.z)


func toggle(rec: Dictionary) -> void:
	rec["open"] = not rec["open"]
	var pivot: Node3D = rec["pivot"]
	var tw: Tween = create_tween().set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	tw.tween_property(pivot, "rotation:y", DOOR_OPEN if rec["open"] else 0.0, 0.45)
	door_moved.emit(rec)
	changed.emit()


# ---------------------------------------------------------------- what a piece is in the world

func _make(rec: Dictionary) -> void:
	var def: BuildPieceDefinition = rec["def"]
	var root: Node3D = Node3D.new()
	root.name = def.id
	add_child(root)
	root.position = rec["pos"]
	root.rotation.y = rec["yaw"]
	rec["node"] = root
	var holder: Node3D = root
	if def.snap == "door" or def.snap == "gate":  # the leaf swings round its hinge
		var pivot: Node3D = Node3D.new()
		root.add_child(pivot)
		pivot.rotation.y = DOOR_OPEN if rec["open"] else 0.0
		rec["pivot"] = pivot
		holder = pivot
	var mi: MeshInstance3D
	if def.station != "":
		var kind: StationDefinition = StationDefinition.load_all()[def.station]
		var st: CraftingStation3D = CraftingStation3D.new()
		st.setup(kind)
		root.add_child(st)
		mi = st.mesh
		rec["station"] = st
		if kind.flame_size > 0.0 and world.fx != null:
			world.fx.light_fire(root, kind.flame_at, kind.flame_size)
	else:
		mi = MeshInstance3D.new()
		mi.mesh = mesh_of(def)
		if def.npc != "":
			mi.layers = 0  # he stands there himself (QuestWorld3D)
		holder.add_child(mi)
	rec["mesh"] = mi
	if def.storage > 0:
		var store: Inventory = Inventory.new()
		store.name = "Store"
		store.slot_count = def.storage
		root.add_child(store)
		store.slot_changed.connect(func(_i: int) -> void: changed.emit())
		rec["store"] = store
	_body(rec, holder, mi.mesh.get_aabb())
	if def.light_energy > 0.0:
		var light: OmniLight3D = OmniLight3D.new()
		light.position = def.light_at
		light.light_color = def.light_color
		light.light_energy = def.light_energy
		light.omni_range = def.light_range
		light.omni_attenuation = 1.4
		light.shadow_enabled = false
		root.add_child(light)
		rec["light"] = light
	if def.scene != "":
		root.add_child(CosmeticLook.motes(PackedVector3Array([def.light_at, def.light_at + Vector3(0, 0.3, 0)]), def.light_color, def.id.hash(), 0.3))


func _body(rec: Dictionary, holder: Node3D, box: AABB) -> void:
	var def: BuildPieceDefinition = rec["def"]
	var body: StaticBody3D = StaticBody3D.new()
	body.collision_mask = 0
	var blocks: bool = def.solid and def.snap not in ["floor", "roof", "ridge", "small", "gable", "wall_mount"]
	body.collision_layer = PICK_LAYER | (1 if blocks else 0)
	body.set_meta("piece", rec)
	holder.add_child(body)
	rec["body"] = body
	var h: float = def.height()
	if def.snap == "wall" and def.doorway:  # both sides of the doorway and the lintel
		_box(body, Vector3(-1.13, h / 2, 0), Vector3(0.74, h, box.size.z))
		_box(body, Vector3(1.13, h / 2, 0), Vector3(0.74, h, box.size.z))
		_box(body, Vector3(0, 2.65, 0), Vector3(1.6, 0.7, box.size.z))
	elif def.snap == "fence" and def.gateway:  # only the posts
		_box(body, Vector3(-1.5, 1.2, 0), Vector3(0.35, 2.4, 0.35))
		_box(body, Vector3(1.5, 1.2, 0), Vector3(0.35, 2.4, 0.35))
	elif def.snap == "floor":
		var fp: Vector2 = def.footprint()
		_box(body, Vector3(0, -0.1, 0), Vector3(fp.x - 0.1, 0.2, fp.y - 0.1))
	elif def.station != "":  # what one bumps into, not what sticks out of it
		var half_size: Vector2 = StationDefinition.load_all()[def.station].half_size
		_box(body, Vector3(0, box.size.y / 2.0, 0), Vector3(half_size.x * 2.0, box.size.y, half_size.y * 2.0))
	else:
		var size: Vector3 = box.size
		if def.snap == "free":  # furniture is a little smaller than the box round it
			size = Vector3(size.x * 0.85, size.y, size.z * 0.85)
		_box(body, box.get_center(), size.max(Vector3.ONE * 0.08))


static func _box(body: StaticBody3D, at: Vector3, size: Vector3) -> void:
	var shape: BoxShape3D = BoxShape3D.new()
	shape.size = size
	var cs: CollisionShape3D = CollisionShape3D.new()
	cs.shape = shape
	cs.position = at
	body.add_child(cs)


## Grass and stones under a floor, a station or a chest go under it, not through it.
func _clear_ground(rec: Dictionary) -> void:
	var lo: Vector2 = Vector2.INF  # in the grid's frame, or in the piece's own where it stands freely
	var hi: Vector2 = -Vector2.INF
	var frame: Transform3D = Transform3D(Basis(Vector3.UP, GRID_YAW), Vector3.ZERO)
	for c: Vector2i in rec.get("cells", []):
		lo = lo.min(Vector2(c) * BuildPieceDefinition.STEP - Vector2.ONE * 0.1)
		hi = hi.max(Vector2(c + Vector2i.ONE) * BuildPieceDefinition.STEP + Vector2.ONE * 0.1)
	if not rec.has("cells"):
		frame = Transform3D(Basis(Vector3.UP, rec["yaw"]), rec["pos"])
		var box: AABB = mesh_of(rec["def"]).get_aabb()
		lo = Vector2(box.position.x, box.position.z)
		hi = Vector2(box.end.x, box.end.z)
	var back: Transform3D = frame.affine_inverse()
	var hidden: Array = []
	var chunks: Dictionary = {}
	for g: Vector2 in [lo, hi, Vector2(lo.x, hi.y), Vector2(hi.x, lo.y)]:
		var corner: Vector3 = frame * Vector3(g.x, 0.0, g.y)
		chunks[Vector2i(floori(corner.x / 32.0), floori(corner.z / 32.0))] = true
	for c: Vector2i in chunks:
		for entry: Array in world.scatter.squares.get(c, []):
			for i: int in int(entry[2]):
				var t: Transform3D = world.scatter.instance(entry[0], c, i)
				var at: Vector3 = back * t.origin
				if at.x > lo.x and at.x < hi.x and at.z > lo.y and at.z < hi.y and t.basis.get_scale().x > 0.0:
					hidden.append([entry[0], c, i, t])
					world.scatter.hide_instance(entry[0], c, i)
	rec["hidden"] = hidden


func _restore_ground(rec: Dictionary) -> void:
	for h: Array in rec.get("hidden", []):
		world.scatter.set_instance(h[0], h[1], h[2], h[3])


# ---------------------------------------------------------------- every frame

func _process(delta: float) -> void:
	_time += delta
	if player == null:
		return
	var me: Vector3 = player.global_position
	for rec: Dictionary in pieces:
		if not rec.has("light"):
			continue
		var light: OmniLight3D = rec["light"]
		var near: bool = (rec["pos"] as Vector3).distance_squared_to(me) < LIGHT_REACH * LIGHT_REACH
		light.visible = near
		if near:
			var s: float = float(rec["key"].hash() % 97)
			light.light_energy = (rec["def"] as BuildPieceDefinition).light_energy * (0.86 + 0.09 * sin(_time * 7.3 + s) + 0.05 * sin(_time * 17.1 + s * 2.0))


## The house of the player's a point is in ({} = none): `cells` under roofs that touch one another, `box` round them in the
## grid's frame, `roofed`. One without any roof yet (floors only) counts too, so that its walls are no trouble while it grows.
func house_at(me: Vector3) -> Dictionary:
	var start: Vector2i = cell_of(Vector2(me.x, me.z))
	var over: Callable = func(c: Vector2i) -> bool:
		return (roofs.get(c, []) as Array).any(func(rec: Dictionary) -> bool: return (rec["pos"] as Vector3).y > me.y + 1.0)
	var roofed: bool = over.call(start)
	if not roofed and not floors.has(start):
		return {}
	var cells: Dictionary[Vector2i, bool] = {start: true}
	var open: Array[Vector2i] = [start]
	var box: Rect2 = Rect2(Vector2(start), Vector2.ONE)
	while not open.is_empty():
		var c: Vector2i = open.pop_back()
		box = box.merge(Rect2(Vector2(c), Vector2.ONE))
		for by: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
			var n: Vector2i = c + by
			if cells.has(n):
				continue
			if roofed and over.call(n) or not roofed and floors.has(n):
				cells[n] = true
				open.append(n)
	if not roofed and cells.keys().any(func(c: Vector2i) -> bool: return over.call(c)):
		return {}  # a terrace before a house
	return {"cells": cells, "box": Rect2(box.position * BuildPieceDefinition.STEP, box.size * BuildPieceDefinition.STEP), "roofed": roofed}


## Takes away the roofs over these cells and what stands above `height` on them; what was hidden before and is not now
## comes back.
func hide_over(cells: Dictionary, height: float) -> void:
	var now: Array[Dictionary] = []
	if not cells.is_empty():
		for rec: Dictionary in pieces:
			var pos: Vector3 = rec["pos"]
			if ((rec["def"] as BuildPieceDefinition).is_roof() or pos.y > height) and _stands_on(cells, Vector2(pos.x, pos.z)):
				now.append(rec)
	for rec: Dictionary in _hidden:
		if is_instance_valid(rec["mesh"]):
			(rec["mesh"] as MeshInstance3D).visible = true
	for rec: Dictionary in now:
		(rec["mesh"] as MeshInstance3D).visible = false
	_hidden = now


func _stands_on(cells: Dictionary, p: Vector2) -> bool:
	var g: Vector2 = to_grid(p)
	for off: Vector2 in [Vector2(0.4, 0.4), Vector2(-0.4, 0.4), Vector2(0.4, -0.4), Vector2(-0.4, -0.4)]:
		if cells.has(Vector2i(((g + off) / BuildPieceDefinition.STEP).floor())):
			return true
	return false


# ---------------------------------------------------------------- saving

func save_state() -> Dictionary:
	var list: Array = []
	for rec: Dictionary in pieces:
		var p: Vector3 = rec["pos"]
		list.append([(rec["def"] as BuildPieceDefinition).id, snappedf(p.x, 0.001), snappedf(p.y, 0.001), snappedf(p.z, 0.001), snappedf(rec["yaw"], 0.0001), rec["key"], rec["open"], rec.get("on", "")])
		if rec.has("store"):  # what is in the chest
			(list[-1] as Array).append((rec["store"] as Inventory).save_state())
			(list[-1] as Array).append(rec.get("title", ""))
	return {"pieces": list, "stations": true}


func load_state(state: Dictionary) -> void:
	for rec: Dictionary in pieces.duplicate():
		remove(rec)
	knows_stations = bool(state.get("stations", false))
	for entry: Variant in state.get("pieces", []):
		if not entry is Array or (entry as Array).size() < 7:
			continue
		var e: Array = entry
		var def: BuildPieceDefinition = BuildPieceDefinition.by_id(str(e[0]))
		if def == null:
			continue
		var rec: Dictionary = add(def, Vector3(float(e[1]), float(e[2]), float(e[3])), float(e[4]), str(e[5]), bool(e[6]))
		if e.size() > 7 and str(e[7]) != "":
			rec["on"] = str(e[7])
		if e.size() > 8 and rec.has("store") and e[8] is Dictionary:
			(rec["store"] as Inventory).load_state(e[8])
			if e.size() > 9 and str(e[9]) != "":  # the name the player gave it
				rec["title"] = str(e[9])
