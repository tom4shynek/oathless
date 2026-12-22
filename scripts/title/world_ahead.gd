class_name WorldAhead
extends RefCounted
## While the title screen stands, what the world needs is fetched on other threads: the kept world (ForestCache) and
## the models of its creatures and people, one after another. Whoever starts a journey sooner just waits for the rest
## behind the loading screen, as if there were no WorldAhead. The kit's models (trees, huts ...) are left out: ForestScatter gives them
## other materials, so they must not outlive a world. So is what the title screen itself shows: it changes its clips.

const PEOPLE: String = "res://data/npcs/"
const CREATURES: String = "res://data/enemies/"

static var _held: Dictionary[String, Resource] = {}
static var _wanted: PackedStringArray = []
static var _at: int = 0
static var _listing: int = -1  # the task that finds out what is wanted


static func start(seed_value: int) -> void:
	ForestCache.fetch(seed_value)
	_wanted = []
	_at = 0
	if _listing < 0:
		_listing = WorkerThreadPool.add_task(func() -> void: _wanted = models(), false, "What the world needs")


## Every frame of the title screen: takes over what has come and asks for the next one.
static func tick() -> void:
	if _listing >= 0:
		if not WorkerThreadPool.is_task_completed(_listing):
			return
		WorkerThreadPool.wait_for_task_completion(_listing)
		_listing = -1
	if _at >= _wanted.size():
		return
	var path: String = _wanted[_at]
	match ResourceLoader.load_threaded_get_status(path):
		ResourceLoader.THREAD_LOAD_INVALID_RESOURCE:
			if ResourceLoader.load_threaded_request(path) != OK:
				_at += 1
		ResourceLoader.THREAD_LOAD_LOADED:
			_held[path] = ResourceLoader.load_threaded_get(path)
			_at += 1
		ResourceLoader.THREAD_LOAD_FAILED:
			_at += 1


## The world holds what it uses by now.
static func release() -> void:
	if _listing >= 0:
		WorkerThreadPool.wait_for_task_completion(_listing)
		_listing = -1
	_held.clear()
	_wanted = []
	_at = 0


static func is_done() -> bool:
	return _listing < 0 and _at >= _wanted.size() and ForestCache.is_fetched()


static func models() -> PackedStringArray:
	var out: PackedStringArray = []
	for dir: String in [PEOPLE, CREATURES]:
		for file: String in DirAccess.get_files_at(dir):
			var def: Resource = load(dir + file.trim_suffix(".remap")) if file.trim_suffix(".remap").ends_with(".tres") else null
			for path: String in [(def as NpcDefinition).model_path()] if def is NpcDefinition else [(def as EnemyDefinition).model_3d, (def as EnemyDefinition).scene_3d] if def is EnemyDefinition else []:
				if path != "" and not out.has(path) and ResourceLoader.exists(path) and not ResourceLoader.has_cached(path):
					out.append(path)
	return out
