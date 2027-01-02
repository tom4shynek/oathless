class_name ExploredMap
extends Node
## How much of the world the player has seen. A coarse grid keeps, for every
## spot, how near he has ever come to it; the maps draw mist over what is far
## (assets/shaders/ui/map_mist.gdshader) and hide the marks in it.

## The player came far enough for the mist to move.
signal grown

const CELL: float = 4.0
const CELLS: int = int((ForestTerrain.EAST + ForestTerrain.WIDE) / CELL)
const ROWS: int = int(ForestTerrain.DEEP / CELL)
const CORNER: Vector2 = Vector2(-ForestTerrain.WIDE, -ForestTerrain.TOP)
## He knows the land this far round him (m); marks and names appear a little nearer.
const SEES: float = 48.0
const MARKS: float = 36.0
## The mist moves on after every so many metres.
const STEP: float = 2.0
## Distances are kept in half metres, up to this (m).
const MOST: float = 127.0
## Beyond this it makes no difference to the mist.
const REACH: float = SEES + 48.0

var texture: ImageTexture
var _near: PackedByteArray = []
var _image: Image
var _player: Player3D
var _last: Vector2 = Vector2.INF


func _init() -> void:
	_near.resize(ROWS * CELLS)
	_near.fill(255)
	_image = Image.create_from_data(CELLS, ROWS, false, Image.FORMAT_R8, _near)
	texture = ImageTexture.create_from_image(_image)


func setup(player: Player3D) -> void:
	_player = player


func _physics_process(_delta: float) -> void:
	if _player == null:
		return
	var at: Vector2 = Vector2(_player.global_position.x, _player.global_position.z)
	if at.distance_squared_to(_last) >= STEP * STEP:
		_last = at
		see(at)


## Somebody stood at `at`.
func see(at: Vector2) -> void:
	var c: Vector2 = (at - CORNER) / CELL - Vector2(0.5, 0.5)
	var r: float = REACH / CELL
	var changed: bool = false
	for y: int in range(maxi(0, ceili(c.y - r)), mini(ROWS - 1, floori(c.y + r)) + 1):
		var wide: float = sqrt(maxf(r * r - (y - c.y) * (y - c.y), 0.0))
		for x: int in range(maxi(0, ceili(c.x - wide)), mini(CELLS - 1, floori(c.x + wide)) + 1):
			var d: int = int(sqrt((x - c.x) * (x - c.x) + (y - c.y) * (y - c.y)) * CELL * 2.0)
			if d < _near[y * CELLS + x]:
				_near[y * CELLS + x] = d
				changed = true
	if changed:
		_show()


## Does he know what is at `at`?
func knows(at: Vector2) -> bool:
	var c: Vector2i = Vector2i(((at - CORNER) / CELL).floor())
	return Rect2i(0, 0, CELLS, ROWS).has_point(c) and _near[c.y * CELLS + c.x] * 0.5 < MARKS


func reveal_all() -> void:
	_near.fill(0)
	_show()


## Share of the world he knows, 0..1.
func share() -> float:
	var n: int = 0
	for d: int in _near:
		n += 1 if d * 0.5 < SEES else 0
	return float(n) / _near.size()


func _show() -> void:
	_image.set_data(CELLS, ROWS, false, Image.FORMAT_R8, _near)
	texture.update(_image)
	grown.emit()


func save_state() -> Dictionary:
	return {"cells": CELLS, "rows": ROWS, "near": Marshalls.raw_to_base64(_near.compress(FileAccess.COMPRESSION_ZSTD))}


## The world has grown to the north since the first journeys, and then to the east: their map belongs in the south-west.
func load_state(state: Dictionary) -> void:
	var rows: int = int(state.get("rows", state.get("cells", 0)))
	var cells: int = int(state.get("cells", 0))
	if cells <= 0 or cells > CELLS or rows > ROWS or rows <= 0:
		return
	var got: PackedByteArray = Marshalls.base64_to_raw(str(state.get("near", ""))).decompress(rows * cells, FileAccess.COMPRESSION_ZSTD)
	if got.size() != rows * cells:
		return
	_near.resize((ROWS - rows) * CELLS)
	_near.fill(255)
	var unseen: PackedByteArray = []
	unseen.resize(CELLS - cells)
	unseen.fill(255)
	for z: int in rows:
		_near.append_array(got.slice(z * cells, (z + 1) * cells))
		_near.append_array(unseen)
	_show()
