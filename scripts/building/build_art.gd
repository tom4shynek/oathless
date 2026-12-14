class_name BuildArt
extends RefCounted
## Sprites of building pieces, rendered by tools/render (`-- --building`) in
## 4 rotations: 0 = east, 1 = north, 2 = west, 3 = south (anchor side).
## Each rotation has the texture, the pivot (sprite pixel on the anchor) and
## the anchor's offset from the cell centre. Read from the render manifest.

const MANIFEST: String = "res://assets/sprites/building/manifest.json"

static var _data: Dictionary = {}
static var _textures: Dictionary = {}


static func _manifest() -> Dictionary:
	if _data.is_empty():
		var file: FileAccess = FileAccess.open(MANIFEST, FileAccess.READ)
		if file != null:
			_data = JSON.parse_string(file.get_as_text())
	return _data


## Size of one building cell in world pixels (projection of one tile).
static func cell_size() -> Vector2:
	var cell: Array = _manifest().get("cell", [182.0, 135.25])
	return Vector2(cell[0], cell[1])


static func rotation_count(art_id: String) -> int:
	return (_manifest()["pieces"].get(art_id, []) as Array).size()


static func _frame(art_id: String, rotation: int) -> Dictionary:
	var frames: Array = _manifest()["pieces"][art_id]
	return frames[posmod(rotation, frames.size())]


static func texture(art_id: String, rotation: int) -> Texture2D:
	var path: String = _frame(art_id, rotation)["texture"]
	if not _textures.has(path):
		_textures[path] = load(path)
	return _textures[path]


static func pivot(art_id: String, rotation: int) -> Vector2:
	var p: Array = _frame(art_id, rotation)["pivot"]
	return Vector2(p[0], p[1])


## Where the piece's origin sits relative to its cell centre, world pixels.
static func offset(art_id: String, rotation: int) -> Vector2:
	var o: Array = _frame(art_id, rotation)["offset"]
	return Vector2(o[0], o[1])
