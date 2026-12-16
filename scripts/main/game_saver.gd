class_name GameSaver
extends Node
## Saves the journey by itself: every minute, soon after anything that matters
## (a level, a chest, something made, a new place ...) and when the game is
## closed. Everybody keeps their own state (save_state / load_state); this only
## collects it, which takes two or three milliseconds, and leaves the writing
## to another thread. The picture for the Load Game table is read back from the
## graphics card without waiting for it.

signal saved

const EVERY: float = 60.0
## After something that matters: wait this long for the rest of it, and keep this far from the last save (s).
const SETTLE: float = 2.5
const APART: float = 12.0
const FIRST_PICTURE: float = 4.0
const PICTURE: Vector2i = Vector2i(352, 198)
## Share of the screen that is in the picture: the middle, clear of the HUD.
const CROP: float = 0.42

## Seconds played on this journey.
var played: float = 0.0
## How long the last collecting held up the game (µs).
var cost: int = 0

var _parts: Dictionary[String, Object] = {}
var _world: ForestWorld
var _player: Player3D
var _since: float = 0.0
var _wish: float = -1.0  # seconds since somebody asked, < 0 = nobody
var _task: int = -1
var _picture_in: float = FIRST_PICTURE
var _born: float = 0.0


## `parts`: name in the file -> who keeps it, in the order they are put back.
func setup(world: ForestWorld, player: Player3D, parts: Dictionary[String, Object]) -> void:
	_world = world
	_player = player
	_parts = parts
	_born = Time.get_unix_time_from_system()


## Puts back what SaveGames has opened.
func restore(head: Dictionary, state: Dictionary) -> void:
	played = float(head.get("played", 0.0))
	_born = float(head.get("born", _born))
	for part: String in _parts:
		if state.get(part) is Dictionary:
			_parts[part].call("load_state", state[part])


## Something worth keeping has happened.
func want() -> void:
	if _wish < 0.0:
		_wish = 0.0


func snapshot() -> Dictionary:
	var out: Dictionary = {}
	for part: String in _parts:
		out[part] = _parts[part].call("save_state")
	return out


func header() -> Dictionary:
	var place: String = _world.place_name(_player.global_position.x, _player.global_position.z)
	return {"saved_at": Time.get_unix_time_from_system(), "born": _born, "played": played,
		"level": _player.progression.level, "place": place if place != "" else "Wildwood"}


## `wait` = until it is on the disk (the game is about to end).
func save(wait: bool = false) -> void:
	if SaveGames.slot == "":
		return
	_settle_task()
	var t0: int = Time.get_ticks_usec()
	var head: Dictionary = header()
	var state: Dictionary = snapshot()
	cost = Time.get_ticks_usec() - t0
	_since = 0.0
	_wish = -1.0
	if wait:
		SaveGames.write(SaveGames.slot, head, state)
		return
	_task = WorkerThreadPool.add_task(_write.bind(SaveGames.slot, head, state), false, "Saving")
	take_picture()


func _process(delta: float) -> void:
	played += delta
	_since += delta
	_wish += delta if _wish >= 0.0 else 0.0
	_picture_in -= delta
	if _picture_in <= 0.0:
		_picture_in = INF
		take_picture()
	if _task >= 0 and WorkerThreadPool.is_task_completed(_task):
		_settle_task()
	if _task >= 0 or _player.is_dead():
		return
	if _since >= EVERY or (_wish >= SETTLE and _since >= APART):
		save()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST or what == NOTIFICATION_APPLICATION_PAUSED:
		save(true)


func _exit_tree() -> void:
	_settle_task()


func _settle_task() -> void:
	if _task >= 0:
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1


func _write(slot: String, head: Dictionary, state: Dictionary) -> void:
	if SaveGames.write(slot, head, state):
		_tell.call_deferred()


func _tell() -> void:
	saved.emit()


# ---------------------------------------------------------------- the picture

## Of what is on the screen now.
func take_picture() -> void:
	var gpu: RenderingDevice = RenderingServer.get_rendering_device()
	if gpu == null or SaveGames.slot == "" or _player.is_dead():
		return
	var screen: RID = RenderingServer.texture_get_rd_texture(get_viewport().get_texture().get_rid())
	var format: RDTextureFormat = gpu.texture_get_format(screen)  # the real pixels, not the stretched size
	var size: Vector2i = Vector2i(format.width, format.height)
	var path: String = SaveGames.picture_path(SaveGames.slot)
	gpu.texture_get_data_async(screen, 0, func(data: PackedByteArray) -> void:
		if data.size() == size.x * size.y * 4:
			WorkerThreadPool.add_task(_store_picture.bind(data, size, path), false, "Picture of the save"))


static func _store_picture(data: PackedByteArray, size: Vector2i, path: String) -> void:
	var image: Image = Image.create_from_data(size.x, size.y, false, Image.FORMAT_RGBA8, data)
	var part: Vector2i = Vector2i(Vector2(PICTURE) * minf(float(size.x) / PICTURE.x, float(size.y) / PICTURE.y) * CROP)
	image = image.get_region(Rect2i((size - part) / 2, part))
	image.resize(PICTURE.x, PICTURE.y, Image.INTERPOLATE_LANCZOS)
	image.convert(Image.FORMAT_RGB8)
	image.adjust_bcs(1.2, 1.05, 1.08)  # the wood is dark for so small a picture
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	image.save_jpg(path, 0.88)
