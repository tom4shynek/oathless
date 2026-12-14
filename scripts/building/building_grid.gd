class_name BuildingGrid
extends Node2D
## The player's base: a grid of cells (projected tiles) and their edges, the
## pieces placed on them, and the rules for what may go where. Lives under
## Level/Entities (y-sorted with the player, trees …). Created by Level.
##
## Coordinates: cells, edges, cell_center() and piece positions are in the
## grid's own (local) space, so the level may sit anywhere in the scene.
## snap(), validate() and piece_at() take *global* positions (mouse, player).
##
## Cells hold a "ground" piece (floor or stairs) and a "roof"; edges hold a
## "wall" and a "door". Connection rules are per BuildPieceDefinition.Placement,
## not per piece, so a stone wall or a fence reuse them.

signal piece_placed(piece: BuildPiece)
signal piece_removed(piece: BuildPiece)

const PIECE_SCENE: PackedScene = preload("res://scenes/building/build_piece.tscn")
## Physics: world props (1), player (2), enemies (3).
const MASK_WORLD: int = 1
const MASK_CREATURES: int = 2 | 4
## Direction of rotation r (east, north, west, south) in cells.
const DIRECTIONS: Array[Vector2i] = [Vector2i(1, 0), Vector2i(0, -1), Vector2i(-1, 0), Vector2i(0, 1)]

## Size of a cell in world pixels; defaults to the rendered art's tile.
var cell_size: Vector2 = Vector2.ZERO
## Building is allowed only inside this rect (the level sets it).
var bounds: Rect2 = Rect2(-1e6, -1e6, 2e6, 2e6)

var _cells: Dictionary = {}  # Vector2i -> {slot: BuildPiece}
var _edges: Dictionary = {}  # Vector3i -> {slot: BuildPiece}


func _init() -> void:
	y_sort_enabled = true
	cell_size = BuildArt.cell_size()


# ------------------------------------------------------------------ grid maths

func world_to_cell(world: Vector2) -> Vector2i:
	return Vector2i(floori(world.x / cell_size.x), floori(world.y / cell_size.y))


func cell_center(c: Vector2i) -> Vector2:
	return (Vector2(c) + Vector2(0.5, 0.5)) * cell_size


func cell_rect(c: Vector2i) -> Rect2:
	return Rect2(Vector2(c) * cell_size, cell_size)


## The edge on side `rotation` (0 E, 1 N, 2 W, 3 S) of a cell.
static func edge_of(c: Vector2i, rotation: int) -> Vector3i:
	match posmod(rotation, 4):
		0:
			return Vector3i(c.x + 1, c.y, 0)
		1:
			return Vector3i(c.x, c.y, 1)
		2:
			return Vector3i(c.x, c.y, 0)
	return Vector3i(c.x, c.y + 1, 1)


## The two cells an edge separates.
static func edge_cells(e: Vector3i) -> Array[Vector2i]:
	if e.z == 0:
		return [Vector2i(e.x - 1, e.y), Vector2i(e.x, e.y)]
	return [Vector2i(e.x, e.y - 1), Vector2i(e.x, e.y)]


# ------------------------------------------------------------------ queries

func piece_in_cell(c: Vector2i, slot: String) -> BuildPiece:
	return _cells.get(c, {}).get(slot, null)


func piece_on_edge(e: Vector3i, slot: String) -> BuildPiece:
	return _edges.get(e, {}).get(slot, null)


func has_floor(c: Vector2i) -> bool:
	var ground: BuildPiece = piece_in_cell(c, "ground")
	return ground != null and ground.definition.placement == BuildPieceDefinition.Placement.FLOOR


func pieces() -> Array[BuildPiece]:
	var out: Array[BuildPiece] = []
	for child: Node in get_children():
		if child is BuildPiece and not (child as BuildPiece).ghost:
			out.append(child as BuildPiece)
	return out


# ------------------------------------------------------------------ placement

## Snap a world point (the mouse) to a placement for `def` at `rotation`.
## Cell pieces take the cell under the point. Edge pieces take the nearest
## grid line of the orientation the rotation gives (east/west = vertical
## lines, north/south = horizontal), so R turns a wall by 90°.
func snap(def: BuildPieceDefinition, global_point: Vector2, rotation: int) -> BuildPlacement:
	var world: Vector2 = to_local(global_point)
	var p: BuildPlacement = BuildPlacement.new()
	p.definition = def
	p.rotation = posmod(rotation, maxi(BuildArt.rotation_count(def.art_id), 1))
	if def.is_edge_piece():
		var r: int = posmod(rotation, 4)
		if r % 2 == 0:
			var line_x: int = roundi(world.x / cell_size.x)
			var cy: int = floori(world.y / cell_size.y)
			p.cell = Vector2i(line_x - 1 if r == 0 else line_x, cy)
		else:
			var line_y: int = roundi(world.y / cell_size.y)
			var cx: int = floori(world.x / cell_size.x)
			p.cell = Vector2i(cx, line_y if r == 1 else line_y - 1)
		p.rotation = r
		p.edge = edge_of(p.cell, r)
		if def.placement == BuildPieceDefinition.Placement.DOOR:
			# Sit exactly where the wall is drawn (walls can face either side).
			var wall: BuildPiece = piece_on_edge(p.edge, "wall")
			if wall != null:
				p.cell = wall.cell
				p.rotation = wall.rotation_index
	else:
		p.cell = world_to_cell(world)
	p.position = cell_center(p.cell) + BuildArt.offset(def.art_id, p.rotation)
	return p


## Fills `valid` / `reason`. `builder_position` + `max_range` limit the reach.
func validate(p: BuildPlacement, builder_position: Vector2, max_range: float) -> BuildPlacement:
	p.reason = _check(p, to_local(builder_position), max_range)
	p.valid = p.reason == ""
	return p


func _check(p: BuildPlacement, builder_position: Vector2, max_range: float) -> String:
	var def: BuildPieceDefinition = p.definition
	if builder_position.distance_to(cell_center(p.cell)) > max_range:
		return "Too far away"
	if not bounds.encloses(cell_rect(p.cell)):
		return "Can't build here"
	var rule: String = _rule(p)
	if rule != "":
		return rule
	if _blocked(p):
		return "Something is in the way"
	return ""


## Connection rules by placement type.
func _rule(p: BuildPlacement) -> String:
	var def: BuildPieceDefinition = p.definition
	match def.placement:
		BuildPieceDefinition.Placement.FLOOR:
			if piece_in_cell(p.cell, "ground") != null:
				return "Already built here"
		BuildPieceDefinition.Placement.WALL:
			if piece_on_edge(p.edge, "wall") != null:
				return "There is already a wall here"
			var cells: Array[Vector2i] = edge_cells(p.edge)
			if not has_floor(cells[0]) and not has_floor(cells[1]):
				return "Walls go on the edge of a floor"
		BuildPieceDefinition.Placement.DOOR:
			var wall: BuildPiece = piece_on_edge(p.edge, "wall")
			if wall == null or not wall.definition.accepts_door:
				return "Doors go into a wall with a door opening"
			if piece_on_edge(p.edge, "door") != null:
				return "There is already a door here"
		BuildPieceDefinition.Placement.ROOF:
			if piece_in_cell(p.cell, "roof") != null:
				return "There is already a roof here"
			if not has_floor(p.cell):
				return "Roofs need a floor below"
			if not _roof_supported(p.cell):
				return "Roofs need a wall or another roof next to them"
		BuildPieceDefinition.Placement.STAIRS:
			if piece_in_cell(p.cell, "ground") != null:
				return "Already built here"
			var target: Vector2i = p.cell + DIRECTIONS[p.rotation]
			if not has_floor(target):
				return "Stairs must lead onto a floor (R to turn)"
			var wall: BuildPiece = piece_on_edge(edge_of(p.cell, p.rotation), "wall")
			if wall != null and not wall.definition.accepts_door:
				return "A wall blocks these stairs"
	return ""


## A roof needs a wall on one of its cell's edges or a roofed neighbour
## (`ignore`: pretend this piece is gone – used when removing).
func _roof_supported(c: Vector2i, ignore: BuildPiece = null) -> bool:
	for r: int in 4:
		var wall: BuildPiece = piece_on_edge(edge_of(c, r), "wall")
		var roof: BuildPiece = piece_in_cell(c + DIRECTIONS[r], "roof")
		if (wall != null and wall != ignore) or (roof != null and roof != ignore):
			return true
	return false


## Physics check against trees, rocks, the player and enemies (never against
## other building pieces – the grid rules handle those).
func _blocked(p: BuildPlacement) -> bool:
	var def: BuildPieceDefinition = p.definition
	var rects: Array[Rect2] = []
	var mask: int = MASK_WORLD
	match def.placement:
		BuildPieceDefinition.Placement.FLOOR, BuildPieceDefinition.Placement.STAIRS:
			rects.append(Rect2(-cell_size * 0.4, cell_size * 0.8))  # walkable: only props block
		BuildPieceDefinition.Placement.ROOF:
			return false  # up in the air
		_:
			rects = BuildPiece.collision_rects(def, p.rotation, cell_size, false)
			mask = MASK_WORLD | MASK_CREATURES
	var origin: Vector2 = cell_center(p.cell) if not def.is_edge_piece() else p.position
	var space: PhysicsDirectSpaceState2D = get_world_2d().direct_space_state
	for rect: Rect2 in rects:
		var shape: RectangleShape2D = RectangleShape2D.new()
		shape.size = rect.size
		var params: PhysicsShapeQueryParameters2D = PhysicsShapeQueryParameters2D.new()
		params.shape = shape
		params.transform = global_transform * Transform2D(0.0, origin + rect.get_center())
		params.collision_mask = mask
		params.collide_with_areas = false
		for hit: Dictionary in space.intersect_shape(params, 16):
			var collider: Node = hit["collider"] as Node
			if collider != null and not collider.is_in_group("building"):
				return true
	return false


## Builds the piece (no validation – call validate() first). Returns it.
func place(p: BuildPlacement) -> BuildPiece:
	var piece: BuildPiece = PIECE_SCENE.instantiate() as BuildPiece
	piece.configure(p.definition, p, cell_size, false)
	add_child(piece)
	var slot: String = p.definition.slot()
	if p.definition.is_edge_piece():
		if not _edges.has(p.edge):
			_edges[p.edge] = {}
		_edges[p.edge][slot] = piece
	else:
		if not _cells.has(p.cell):
			_cells[p.cell] = {}
		_cells[p.cell][slot] = piece
	if p.definition.placement == BuildPieceDefinition.Placement.FLOOR \
			or p.definition.placement == BuildPieceDefinition.Placement.STAIRS:
		piece.cleared_decor = _clear_decor(cell_rect(p.cell))
	piece_placed.emit(piece)
	return piece


# ------------------------------------------------------------------ picking / removal

## The topmost placed piece whose visible sprite is under `world` (null if none).
func piece_at(world: Vector2) -> BuildPiece:
	var best: BuildPiece = null
	for piece: BuildPiece in pieces():
		if piece.is_queued_for_deletion() or not piece.covers(world):
			continue
		if best == null or _drawn_above(piece, best):
			best = piece
	return best


func _drawn_above(a: BuildPiece, b: BuildPiece) -> bool:
	if a.z_index != b.z_index:
		return a.z_index > b.z_index
	if not is_equal_approx(a.global_position.y, b.global_position.y):
		return a.global_position.y > b.global_position.y
	return a.definition.placement == BuildPieceDefinition.Placement.DOOR  # door in front of its wall


## "" if the piece can be taken away, else why not (something rests on it).
func removal_blocker(piece: BuildPiece) -> String:
	var def: BuildPieceDefinition = piece.definition
	match def.placement:
		BuildPieceDefinition.Placement.FLOOR:
			if piece_in_cell(piece.cell, "roof") != null:
				return "Take the roof off first"
			for r: int in 4:
				var e: Vector3i = edge_of(piece.cell, r)
				var other: Vector2i = piece.cell + DIRECTIONS[r]
				if piece_on_edge(e, "wall") != null and not has_floor(other):
					return "Take the walls off this floor first"
				var stairs: BuildPiece = piece_in_cell(other, "ground")
				if stairs != null and stairs.definition.placement == BuildPieceDefinition.Placement.STAIRS \
						and other + DIRECTIONS[stairs.rotation_index] == piece.cell:
					return "Take the stairs off first"
		BuildPieceDefinition.Placement.WALL:
			if piece_on_edge(piece.edge, "door") != null:
				return "Take the door out first"
			for c: Vector2i in edge_cells(piece.edge):
				if piece_in_cell(c, "roof") != null and not _roof_supported(c, piece):
					return "The roof rests on this wall"
		BuildPieceDefinition.Placement.ROOF:
			for r: int in 4:
				var n: Vector2i = piece.cell + DIRECTIONS[r]
				if piece_in_cell(n, "roof") != null and not _roof_supported(n, piece):
					return "Another roof rests on this one"
	return ""


## Takes a placed piece off the grid and frees it. Hidden decor comes back.
func remove(piece: BuildPiece) -> void:
	var slot: String = piece.definition.slot()
	if piece.definition.is_edge_piece():
		_edges.get(piece.edge, {}).erase(slot)
	else:
		_cells.get(piece.cell, {}).erase(slot)
	for decor: Node2D in piece.cleared_decor:
		if is_instance_valid(decor):
			decor.visible = true
	piece_removed.emit(piece)
	DebrisBurst.spawn(self, piece.global_position, Color(0.85, 0.7, 0.5), 8, 120.0)
	piece.queue_free()


## Hides walk-through decor (ferns, flowers, grass props) on a cell so the
## floor isn't buried under plants. Returns what was hidden.
func _clear_decor(rect: Rect2) -> Array[Node2D]:
	var hidden: Array[Node2D] = []
	var area: Rect2 = rect.grow(6.0)
	var parent: Node = get_parent()
	if parent == null:
		return hidden
	var candidates: Array[Node] = parent.get_children()
	for child: Node in parent.get_children():
		if not (child is Prop) and not (child is BuildingGrid):
			candidates.append_array(child.get_children())
	for node: Node in candidates:
		var prop: Prop = node as Prop
		if prop == null or not prop.visible or prop.definition == null:
			continue
		if prop.definition.footprint != Vector2.ZERO or prop.is_harvestable():
			continue
		if area.has_point(to_local(prop.global_position)):
			prop.visible = false
			hidden.append(prop)
	return hidden


## A ghost piece for previews (not registered, no collision).
func make_ghost(p: BuildPlacement) -> BuildPiece:
	var piece: BuildPiece = PIECE_SCENE.instantiate() as BuildPiece
	piece.configure(p.definition, p, cell_size, true)
	return piece
