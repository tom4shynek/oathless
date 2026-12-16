class_name SaveGames
extends RefCounted
## The saved games on the disk: one journey = one file that is always written
## over. Knows nothing of what is in them. A file has two lines of JSON: a short
## header (what the Load Game table shows, read alone) and the whole state.
##
## A new file is written beside the old one and only then takes its place; the
## old one stays as .bak, so a crash or a full disk in the middle never costs a
## journey. write() touches only the disk and may run on another thread.

const VERSION: int = 1
const EXT: String = ".save"

static var folder: String = "user://saves"
## The journey being played ("" = none: nothing is saved).
static var slot: String = ""
## What to put back once the world stands (empty = a new journey).
static var state: Dictionary = {}
## The header that belongs to it.
static var header: Dictionary = {}


## Starts a new journey with a file of its own.
static func begin() -> void:
	var base: String = "journey_%d" % int(Time.get_unix_time_from_system())
	slot = base
	var n: int = 2
	while _exists(slot):
		slot = "%s_%d" % [base, n]
		n += 1
	state = {}
	header = {}


## Takes up a saved journey. False = it can't be read.
static func open(which: String) -> bool:
	var got: Array[Dictionary] = read(which)
	if got.is_empty():
		return false
	slot = which
	header = got[0]
	state = got[1]
	return true


## Plays without saving.
static func close() -> void:
	slot = ""
	state = {}
	header = {}


## Headers of all journeys, the last played first; each with its "slot".
static func list() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var names: Dictionary[String, bool] = {}
	for file: String in DirAccess.get_files_at(folder) if DirAccess.dir_exists_absolute(folder) else PackedStringArray():
		if file.ends_with(EXT) or file.ends_with(EXT + ".bak"):
			names[file.get_slice(EXT, 0)] = true
	for name: String in names:
		for ending: String in [EXT, EXT + ".bak"]:
			var file: FileAccess = FileAccess.open(_path(name, ending), FileAccess.READ)
			var head: Dictionary = _parse(file.get_line()) if file != null else {}
			if not head.is_empty():
				head["slot"] = name
				out.append(head)
				break
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a.get("saved_at", 0)) > float(b.get("saved_at", 0)))
	return out


## [header, state], from the copy before if the last one is damaged; empty = nothing readable.
static func read(which: String) -> Array[Dictionary]:
	for ending: String in [EXT, EXT + ".bak"]:
		var file: FileAccess = FileAccess.open(_path(which, ending), FileAccess.READ)
		if file == null:
			continue
		var head: Dictionary = _parse(file.get_line())
		var body: Dictionary = _parse(file.get_line())
		if not head.is_empty() and not body.is_empty():
			return [head, body]
	return []


static func write(which: String, head: Dictionary, body: Dictionary) -> bool:
	DirAccess.make_dir_recursive_absolute(folder)
	head["version"] = VERSION
	body["version"] = VERSION
	var fresh: String = _path(which, ".tmp")
	var file: FileAccess = FileAccess.open(fresh, FileAccess.WRITE)
	if file == null:
		push_warning("The game can't be saved: %s" % error_string(FileAccess.get_open_error()))
		return false
	file.store_line(JSON.stringify(head))
	file.store_line(JSON.stringify(body))
	file.flush()
	var bad: Error = file.get_error()
	file.close()
	if bad != OK:
		push_warning("The game can't be saved: %s" % error_string(bad))
		return false
	if FileAccess.file_exists(_path(which, EXT)):
		DirAccess.rename_absolute(_path(which, EXT), _path(which, EXT + ".bak"))
	return DirAccess.rename_absolute(fresh, _path(which, EXT)) == OK


static func erase(which: String) -> void:
	for ending: String in [EXT, EXT + ".bak", ".tmp", ".jpg"]:
		if FileAccess.file_exists(_path(which, ending)):
			DirAccess.remove_absolute(_path(which, ending))


static func picture_path(which: String) -> String:
	return _path(which, ".jpg")


## The picture of the place where it was saved, null = none.
static func picture(which: String) -> Texture2D:
	if not FileAccess.file_exists(picture_path(which)):
		return null
	var image: Image = Image.new()
	if image.load_jpg_from_buffer(FileAccess.get_file_as_bytes(picture_path(which))) != OK:
		return null
	return ImageTexture.create_from_image(image)


## A stable name for something that stands at `p` (decimetres).
static func spot(p: Vector2) -> String:
	return "%d,%d" % [roundi(p.x * 10.0), roundi(p.y * 10.0)]


static func _exists(which: String) -> bool:
	return FileAccess.file_exists(_path(which, EXT)) or FileAccess.file_exists(_path(which, EXT + ".bak"))


static func _path(which: String, ending: String) -> String:
	return folder.path_join(which + ending)


## Empty for anything damaged or made by a newer game.
static func _parse(line: String) -> Dictionary:
	var json: JSON = JSON.new()
	if line == "" or json.parse(line) != OK or not json.data is Dictionary:
		return {}
	return json.data if int((json.data as Dictionary).get("version", 0)) in range(1, VERSION + 1) else {}
