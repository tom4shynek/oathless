class_name ForestCache
extends RefCounted
## The finished world kept in a file, so that it is worked out once and not at every start: the land, its fields and
## painted ground, and where every plant, rock and hut stands. The file belongs to one state of the game: its name is a
## fingerprint of everything the world is made from (sources()), so whatever changes there makes the world anew by
## itself; a file that is missing or damaged does the same. Nothing of the player's journey is in it.

const FORMAT: int = 1
static var folder: String = "user://world"
## What the world is made from. test_world3d.gd compares a kept world with one made anew.
const SOURCE_DIRS: Array[String] = ["res://scripts/world/", "res://data/harvestables/", "res://data/harvestables_gloam/", "res://data/stations/"]
const SOURCES: Array[String] = ["res://scripts/crafting/station_yard.gd", "res://scripts/crafting/station_definition.gd",
	"res://scripts/treasure/world_chests_3d.gd", "res://scripts/enemies/guardian_hollow_3d.gd",
	"res://assets/source_models/wildwood/catalog.json", "res://assets/source_models/wildwood/footprints.json",
	"res://assets/source_models/gloam/catalog.json", "res://assets/source_models/gloam/footprints.json"]
## In scripts/world/, but only at work in the finished world.
const NOT_SOURCES: Array[String] = ["ambient_life.gd", "blight_air.gd", "blight_healing.gd", "explored_map.gd", "forest_chunks.gd",
	"forest_colliders.gd", "forest_fx.gd", "forest_harvest.gd", "forest_map_data.gd", "forest_viewer.gd", "loose_glints.gd",
	"viewer_camera.gd", "waystone_travel.gd", "world_clock.gd", "world_events.gd", "world_levels.gd"]

const TERRAIN_BLOCKS: Array[String] = ["heights", "_taint", "_path_field", "_open_field", "_pond_field", "_place_field", "_brook_field"]
const TERRAIN_LISTS: Array[String] = ["streams", "stream_levels", "fords", "openings", "pond_levels", "paths"]
## The same of the land in the east (GloamTerrain).
const EAST_BLOCKS: Array[String] = ["heights", "_path", "_pond", "_brook", "_place", "_mist", "_farm", "_kind"]
const EAST_LISTS: Array[String] = ["paths", "streams", "stream_levels", "pond_levels", "fords", "fields"]
const SCATTER_LISTS: Array[String] = ["sites", "wild_sites", "outskirts", "trees", "built", "obstacles", "wells", "stations", "lamps",
	"fire_spots", "small_fires", "glow_spots", "counts", "harvest_refs", "grid", "_top", "_east"]
const SCATTER_STREAMS: Array[String] = ["rng", "srng", "grng"]

## The parts by name: PackedByteArray each.
var parts: Dictionary[String, PackedByteArray] = {}

static var _task: int = -1
static var _fetched: ForestCache


# ---------------------------------------------------------------- which file

static func path_for(seed_value: int) -> String:
	var ctx: HashingContext = HashingContext.new()
	ctx.start(HashingContext.HASH_SHA256)
	ctx.update(("%d %d %s" % [FORMAT, seed_value, Engine.get_version_info()["string"]]).to_utf8_buffer())
	for file: String in sources():
		ctx.update(file.to_utf8_buffer())
		var bytes: PackedByteArray = FileAccess.get_file_as_bytes(file)
		if not bytes.is_empty():
			ctx.update(bytes)
	return folder.path_join("%s.world" % ctx.finish().hex_encode().left(24))


## Every file the world depends on, in a fixed order (in an exported game the files as they are packed there).
static func sources() -> PackedStringArray:
	var out: PackedStringArray = []
	for dir: String in SOURCE_DIRS:
		for file: String in DirAccess.get_files_at(dir):
			if file.ends_with(".uid") or NOT_SOURCES.has(file.trim_suffix(".remap").replace(".gdc", ".gd")):
				continue
			out.append(_packed(dir + file))
	for file: String in SOURCES:
		out.append(_packed(file))
	out.sort()
	return out


## An export turns a script or a resource into another file and leaves a note of where it is.
static func _packed(file: String) -> String:
	if file.ends_with(".gd") and not FileAccess.file_exists(file) and FileAccess.file_exists(file + "c"):
		return file + "c"
	var note: String = file if file.ends_with(".remap") else file + ".remap"
	if FileAccess.file_exists(note):
		var cfg: ConfigFile = ConfigFile.new()
		if cfg.load(note) == OK:
			return cfg.get_value("remap", "path", file)
	return file


# ---------------------------------------------------------------- reading

## Starts reading the kept world on another thread (the title screen), for open() to pick up.
static func fetch(seed_value: int) -> void:
	if _task >= 0:
		return
	_fetched = null
	_task = WorkerThreadPool.add_task(func() -> void: _fetched = read(path_for(seed_value)), false, "Reading the world")


static func is_fetched() -> bool:
	return _task < 0 or WorkerThreadPool.is_task_completed(_task)


## What fetch() read; null if there is no such world yet. Forgets it here: it is big.
static func take(seed_value: int) -> ForestCache:
	fetch(seed_value)
	WorkerThreadPool.wait_for_task_completion(_task)
	_task = -1
	var got: ForestCache = _fetched
	_fetched = null
	return got


static func read(path: String) -> ForestCache:
	if not FileAccess.file_exists(path):
		return null
	var file: FileAccess = FileAccess.open(path, FileAccess.READ)
	if file == null or file.get_32() != FORMAT:
		return null
	var head: Variant = file.get_var()
	if not head is Array:
		return null
	var out: ForestCache = ForestCache.new()
	var packed: Array[PackedByteArray] = []
	for entry: Array in head:
		packed.append(file.get_buffer(entry[2]))
	for i: int in (head as Array).size():
		var entry: Array = head[i]
		if packed[i].size() != entry[2] or hash(packed[i]) != entry[3]:
			push_warning("The kept world is damaged, it is made anew")
			return null
		out.parts[entry[0]] = packed[i].decompress(entry[1], FileAccess.COMPRESSION_ZSTD) if entry[1] > 0 else PackedByteArray()
		packed[i] = PackedByteArray()
	return out


# ---------------------------------------------------------------- writing

## Everything of a world just made. Quick; write() is the slow part.
static func of(terrain: ForestTerrain, scatter: ForestScatter, splats: Array[Image]) -> ForestCache:
	var out: ForestCache = ForestCache.new()
	for name: String in TERRAIN_BLOCKS:
		out.parts[name] = (terrain.get(name) as PackedFloat32Array).to_byte_array()
	for i: int in terrain.splat.size():
		out.parts["paint_%d" % i] = terrain.splat[i].to_byte_array()
	if terrain.east != null:
		for name: String in EAST_BLOCKS:
			out.parts["east_" + name] = (terrain.east.get(name) as PackedFloat32Array).to_byte_array()
		for i: int in terrain.east.splat.size():
			out.parts["east_paint_%d" % i] = terrain.east.splat[i].to_byte_array()
		for name: String in EAST_LISTS:
			out.parts["list_east_" + name] = var_to_bytes(terrain.east.get(name))
	for i: int in splats.size():
		out.parts["splat_%d" % i] = splats[i].get_data()
	out.parts["stock"] = scatter.stock.to_byte_array()
	var lists: Dictionary = {"plants": scatter.plants, "asked": scatter.asked}
	for name: String in TERRAIN_LISTS:
		lists[name] = terrain.get(name)
	for name: String in SCATTER_LISTS:
		lists[name] = scatter.get(name)
	for name: String in SCATTER_STREAMS:
		var r: RandomNumberGenerator = scatter.get(name)
		lists[name] = [r.seed, r.state]
	for name: String in lists:
		out.parts["list_" + name] = var_to_bytes(lists[name])
	return out


## Under another name first, so that a half-written file is never taken for a world. Older worlds are cleared away.
func write(path: String) -> bool:
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	var head: Array = []
	var packed: Array[PackedByteArray] = []
	for name: String in parts:
		var small: PackedByteArray = parts[name].compress(FileAccess.COMPRESSION_ZSTD) if not parts[name].is_empty() else PackedByteArray()
		packed.append(small)
		head.append([name, parts[name].size(), small.size(), hash(small)])
	var fresh: String = "%s.%d.tmp" % [path, OS.get_process_id()]
	var file: FileAccess = FileAccess.open(fresh, FileAccess.WRITE)
	if file == null:
		push_warning("The world can't be kept in %s" % path)
		return false
	file.store_32(FORMAT)
	file.store_var(head)
	for small: PackedByteArray in packed:
		file.store_buffer(small)
	var good: bool = file.get_error() == OK
	file.close()
	if not good or DirAccess.rename_absolute(fresh, path) != OK:
		DirAccess.remove_absolute(fresh)
		return false
	for old: String in DirAccess.get_files_at(path.get_base_dir()):
		if old.ends_with(".world") and old != path.get_file():
			DirAccess.remove_absolute(path.get_base_dir().path_join(old))
	return true


# ---------------------------------------------------------------- putting it back

func fill_terrain(terrain: ForestTerrain) -> void:
	for name: String in TERRAIN_BLOCKS:
		terrain.set(name, parts[name].to_float32_array())
	terrain.splat.clear()
	for i: int in 6:
		terrain.splat.append(parts["paint_%d" % i].to_float32_array())
	for name: String in TERRAIN_LISTS:
		_give(terrain, name)
	if not parts.has("east_heights"):
		return
	terrain.east = GloamTerrain.new(terrain, terrain.n_base.seed, true)
	for name: String in EAST_BLOCKS:
		terrain.east.set(name, parts["east_" + name].to_float32_array())
	for i: int in GloamTerrain.CHANNELS:
		terrain.east.splat.append(parts["east_paint_%d" % i].to_float32_array())
	for name: String in EAST_LISTS:
		_give(terrain.east, name, "list_east_")


func fill_scatter(scatter: ForestScatter) -> void:
	scatter.stock = parts["stock"].to_float32_array()
	scatter.plants = bytes_to_var(parts["list_plants"])
	for name: String in SCATTER_LISTS:
		_give(scatter, name)
	for name: String in SCATTER_STREAMS:
		var was: Array = bytes_to_var(parts["list_" + name])
		var r: RandomNumberGenerator = scatter.get(name)
		r.seed = was[0]
		r.state = was[1]
	scatter._make_squares()
	for call: Array in bytes_to_var(parts["list_asked"]):
		scatter._mesh(call[0], call[1], call[2])


func splats() -> Array[Image]:
	var out: Array[Image] = []
	for i: int in 2:
		out.append(Image.create_from_data(ForestTerrain.SPLAT_RES * 2, ForestTerrain.SPLAT_ROWS * 2, false, Image.FORMAT_RGBA8, parts["splat_%d" % i]))
	for i: int in [2, 3]:
		if parts.has("splat_%d" % i):
			out.append(Image.create_from_data(GloamTerrain.RES, GloamTerrain.DEEP, false, Image.FORMAT_RGBA8, parts["splat_%d" % i]))
	return out


func _give(to: Object, name: String, under: String = "list_") -> void:
	var value: Variant = bytes_to_var(parts[under + name])
	if value is Array:
		var typed: Array = to.get(name)  # keeps the kind of list it is
		typed.assign(value)
	else:
		to.set(name, value)
