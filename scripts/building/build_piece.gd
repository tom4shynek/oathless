class_name BuildPiece
extends Node2D
## A placed building piece (or, with `ghost`, its placement preview). Draws
## the rendered sprite for its rotation, builds its collision from the
## definition, fades when the player is behind it, and – for doors – opens
## and closes with E. Same scene and same numbers for ghost and real piece.

signal toggled(open: bool)

## Ghost: the piece's own colours, see-through (the outline says valid/invalid).
const GHOST_VALID: Color = Color(1.15, 1.15, 1.15, 0.72)
const GHOST_INVALID: Color = Color(1.0, 0.35, 0.3, 0.6)
## Tint of the piece under the cursor in building mode (RMB picks it up).
const HOVER_TINT: Color = Color(1.35, 1.25, 0.8, 1.0)
## Edge collision thickness, pixels.
const WALL_THICKNESS: float = 16.0
## Width of a door opening (fraction of the edge), matches the model.
const DOOR_GAP: float = 0.4

var definition: BuildPieceDefinition
var rotation_index: int = 0
var cell: Vector2i = Vector2i.ZERO
var edge: Vector3i = BuildPlacement.NO_EDGE
var is_open: bool = false
var ghost: bool = false
## Inventory item this piece came from (given back when picked up).
var source_item: ItemDefinition
## Walk-through decor (ferns, flowers) hidden under this floor; shown again on removal.
var cleared_decor: Array[Node2D] = []
var hovered: bool = false

var _cell_size: Vector2 = Vector2(182.0, 135.25)
var _occluders: int = 0
var _alpha_tween: Tween
var _interactable: Interactable

@onready var _sprite: Sprite2D = $Sprite
@onready var _body: StaticBody2D = $Body
@onready var _occlusion: Area2D = $Occlusion


## Set what to show; call before adding to the tree (or again any time).
func configure(def: BuildPieceDefinition, placement: BuildPlacement, cell_size: Vector2, as_ghost: bool) -> void:
	definition = def
	rotation_index = placement.rotation
	cell = placement.cell
	edge = placement.edge
	_cell_size = cell_size
	ghost = as_ghost
	position = placement.position + Vector2(0.0, def.y_sort_offset)
	if is_node_ready():
		_apply()


func _ready() -> void:
	_occlusion.body_entered.connect(func(_b: Node2D) -> void: _set_occluders(_occluders + 1))
	_occlusion.body_exited.connect(func(_b: Node2D) -> void: _set_occluders(_occluders - 1))
	if definition != null:
		_apply()


func set_valid(valid: bool) -> void:
	_sprite.modulate = GHOST_VALID if valid else GHOST_INVALID


## Highlight while the cursor is over it in building mode.
func set_hovered(on: bool) -> void:
	if on == hovered or ghost:
		return
	hovered = on
	self_modulate = Color.WHITE
	modulate = HOVER_TINT if on else Color.WHITE


## Short "just built" flash + bounce so you see where it went.
func play_placed() -> void:
	modulate = Color(2.2, 2.2, 1.8, 1.0)
	_sprite.scale = Vector2(1.08, 0.9)
	var tween: Tween = create_tween().set_parallel(true)
	tween.tween_property(self, "modulate", Color.WHITE, 0.45).set_ease(Tween.EASE_OUT)
	tween.tween_property(_sprite, "scale", Vector2.ONE, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	DebrisBurst.spawn(get_parent(), global_position, Color(0.85, 0.7, 0.5), 10, 140.0)


## Does the visible sprite cover this world point? (picking with the mouse)
func covers(world: Vector2) -> bool:
	if definition == null:
		return false
	var art: String = definition.open_art_id if is_open and definition.open_art_id != "" else definition.art_id
	return BuildArt.is_opaque_at(art, rotation_index, world - global_position - _sprite.position)


## Doors only: open (walk through) or close.
func toggle() -> void:
	if definition == null or definition.open_art_id == "":
		return
	is_open = not is_open
	_apply()
	toggled.emit(is_open)


func _apply() -> void:
	var art: String = definition.open_art_id if is_open and definition.open_art_id != "" else definition.art_id
	_sprite.texture = BuildArt.texture(art, rotation_index)
	_sprite.centered = false
	_sprite.offset = -BuildArt.pivot(art, rotation_index)
	_sprite.position = Vector2(0.0, -definition.y_sort_offset)
	z_index = definition.z_layer
	if ghost:
		_body.collision_layer = 0
		_occlusion.monitoring = false
		z_index = 60  # above everything in the world
		return
	add_to_group("building")
	_body.add_to_group("building")
	_build_collision()
	_build_occlusion()
	if definition.open_art_id != "" and _interactable == null:
		_interactable = Interactable.new()
		_interactable.name = "Door"
		var shape: CollisionShape2D = CollisionShape2D.new()
		var circle: CircleShape2D = CircleShape2D.new()
		circle.radius = 30.0
		shape.shape = circle
		_interactable.add_child(shape)
		add_child(_interactable)
		_interactable.used.connect(func(_by: Node) -> void: toggle())
	if _interactable != null:
		_interactable.prompt = "Close door" if is_open else "Open door"


func _build_collision() -> void:
	for child: Node in _body.get_children():
		child.queue_free()
	var rects: Array[Rect2] = collision_rects(definition, rotation_index, _cell_size, is_open)
	for rect: Rect2 in rects:
		var shape: RectangleShape2D = RectangleShape2D.new()
		shape.size = rect.size
		var collision: CollisionShape2D = CollisionShape2D.new()
		collision.shape = shape
		collision.position = rect.get_center() - Vector2(0.0, definition.y_sort_offset)
		_body.add_child(collision)
	_body.collision_layer = 1 if not rects.is_empty() else 0


func _build_occlusion() -> void:
	var shape_node: CollisionShape2D = _occlusion.get_node("Shape") as CollisionShape2D
	_occlusion.monitoring = definition.fades_when_occluding
	if not definition.fades_when_occluding or _sprite.texture == null:
		return
	var size: Vector2 = _sprite.texture.get_size()
	var top_left: Vector2 = _sprite.position + _sprite.offset
	# The lower part of a wall is in front of the player only when the player
	# is behind it; trim it so standing in front never fades the wall.
	var rect: Rect2 = Rect2(top_left, Vector2(size.x, maxf(size.y - 30.0, 10.0)))
	var shape: RectangleShape2D = RectangleShape2D.new()
	shape.size = rect.size
	shape_node.shape = shape
	shape_node.position = rect.get_center()


func _set_occluders(count: int) -> void:
	_occluders = maxi(count, 0)
	var target: float = definition.occluded_alpha if _occluders > 0 else 1.0
	if _alpha_tween != null:
		_alpha_tween.kill()
	_alpha_tween = create_tween()
	_alpha_tween.tween_property(_sprite, "modulate:a", target, 0.25)


## Solid parts of a piece, relative to its anchor (world pixels).
static func collision_rects(def: BuildPieceDefinition, rotation: int, cell_size: Vector2, open: bool) -> Array[Rect2]:
	var rects: Array[Rect2] = []
	var vertical: bool = rotation % 2 == 0  # east / west side: runs north-south on screen
	var length: float = (cell_size.y if vertical else cell_size.x) * 0.96
	var t: float = WALL_THICKNESS
	match def.collision:
		BuildPieceDefinition.Collision.EDGE:
			rects.append(_edge_rect(vertical, -length * 0.5, length * 0.5, t))
		BuildPieceDefinition.Collision.EDGE_DOORWAY:
			var side: float = length * (1.0 - DOOR_GAP) * 0.5
			rects.append(_edge_rect(vertical, -length * 0.5, -length * 0.5 + side, t))
			rects.append(_edge_rect(vertical, length * 0.5 - side, length * 0.5, t))
		BuildPieceDefinition.Collision.DOOR_PANEL:
			if not open:
				rects.append(_edge_rect(vertical, -length * DOOR_GAP * 0.5, length * DOOR_GAP * 0.5, t))
		BuildPieceDefinition.Collision.CELL:
			rects.append(Rect2(-cell_size * 0.4, cell_size * 0.8))
	return rects


static func _edge_rect(vertical: bool, from: float, to: float, thickness: float) -> Rect2:
	if vertical:
		return Rect2(-thickness * 0.5, from, thickness, to - from)
	return Rect2(from, -thickness * 0.5, to - from, thickness)
