extends SceneTree
## Is the world still the same, and how fast is it? For optimisations that must not change the picture.
##   godot --path . --always-on-top --resolution 1600x900 --script res://tools/perf/world_look.gd -- --out=/abs/dir [--do=shots,data,cost,walk]
## shots = fixed places with time standing still (wind, grain and water at the same moment in every run; creatures, particles and
##         birds away, they are never twice the same), data = fingerprints of everything placed, cost = frame costs at eight places,
##         walk = frame times along a run through the world. Two folders are compared by look_compare.gd.

const DISTANCES: Array[float] = [24.0, 42.0]

var out: String = ""
var parts: PackedStringArray = ["shots", "data", "cost", "walk"]
var main: Node
var world: ForestWorld
var player: Player3D
var cam: FollowCamera3D
var report: Dictionary = {}


func _initialize() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out = a.substr(6)
		if a.begins_with("--do="):
			parts = a.substr(5).split(",")
	DirAccess.make_dir_recursive_absolute(out)
	if parts.has("shots"):
		Engine.time_scale = 0.0  # TIME of the shaders stays at its start
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	_run.call_deferred()


func _run() -> void:
	var t0: int = Time.get_ticks_msec()
	main = (load("res://scenes/main/main_3d.tscn") as PackedScene).instantiate()
	root.add_child(main)
	while main.get("hint") == null or main.get("camera") == null or not main.hint.visible:
		await process_frame
	report["loading_s"] = (Time.get_ticks_msec() - t0) / 1000.0
	report["nodes"] = get_node_count()
	report["static_mb"] = OS.get_static_memory_usage() / 1048576
	world = main.world
	player = main.player
	cam = main.camera
	for i: int in 30:
		await process_frame
	report["video_mb"] = int(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0)
	print(report)
	if parts.has("data"):
		_data()
	if parts.has("shots"):
		await _shots()
		Engine.time_scale = 1.0
	if parts.has("cost"):
		await _cost()
	if parts.has("walk"):
		await _walk()
	var name: String = "report.json" if not parts.has("cost") else "cost.json"
	FileAccess.open(out.path_join(name), FileAccess.WRITE).store_string(JSON.stringify(report, "  "))
	print("DONE")
	quit()


func spots() -> Dictionary:
	var s: Dictionary = {}
	var sp: Vector3 = world.spawn_point()
	s["spawn"] = Vector2(sp.x, sp.z)
	s["homestead"] = world.scatter.sites["homestead"] + Vector2(3, 6)
	s["encampment"] = ForestTerrain.ENCAMP_C + Vector2(0, 5)
	s["plateau"] = ForestTerrain.PLATEAU_C + Vector2(5, 28)
	s["ruins"] = world.scatter.sites["ruins"] + Vector2(0, 6)
	s["pond"] = ForestTerrain.POND_C + Vector2(0, ForestTerrain.POND_R.y * 1.2)
	s["guardian"] = WorldPlaces.centre("guardian_hollow") + Vector2(0, 6)
	s["corrupted"] = WorldPlaces.BLIGHT_PATHS[2][4]
	for id: String in ["wolf_territory", "forest_cave", "ancient_forest_shrine", "ancient_grove", "thornheart", "witch_hollow", "forsaken_hamlet", "copper_mine"]:
		if WorldPlaces.PLACES.has(id):
			s[id] = WorldPlaces.centre(id) + Vector2(0, 6)
	for i: int in WorldPlaces.WOODS.size():
		s["wood_%d" % i] = WorldPlaces.WOODS[i]["at"]
	s["meadow"] = Vector2(ForestTerrain.MEADOWS[0].x, ForestTerrain.MEADOWS[0].y)
	var bed: PackedVector2Array = world.terrain.streams[0]
	s["brook"] = bed[bed.size() / 2] + Vector2(2, 3)
	s["edge"] = Vector2(ForestTerrain.WIDE - 6.0, ForestTerrain.BOTTOM - 6.0)
	return s


func _put(at: Vector2, distance: float) -> void:
	player.global_position = Vector3(at.x, world.height_at(at.x, at.y), at.y)
	player.velocity = Vector3.ZERO
	player.reset_physics_interpolation()
	RenderingServer.global_shader_parameter_set(&"player_world", player.global_position)
	cam.distance = distance
	cam.snap()


func _shots() -> void:
	for n: String in ["Enemies", "Wildlife", "AmbientLife", "LooseGlints", "WhiteStag", "HUD", "Quests"]:
		var node: Node = main.get_node_or_null(n)
		if node != null:
			node.set("visible", false)
			node.process_mode = Node.PROCESS_MODE_DISABLED
	main.hollow.guardian.visible = false
	player.process_mode = Node.PROCESS_MODE_DISABLED  # put into a rock he would be pushed out of it, never twice the same way
	for n: Node in root.find_children("*", "GPUParticles3D", true, false):
		(n as Node3D).visible = false
	main.get_node("Loading").visible = false
	var all: Dictionary = spots()
	for key: String in all:
		for d: float in DISTANCES:
			_put(all[key], d)
			for i: int in 24:
				await process_frame
			while Engine.get_frames_drawn() % 16 != 0:  # the fog's jitter at the same step
				await process_frame
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png(out.path_join("%s_%d.png" % [key, int(d)]))
	print("%d shots" % (all.size() * DISTANCES.size()))


func _data() -> void:
	var s: ForestScatter = world.scatter
	var t: ForestTerrain = world.terrain
	var lines: PackedStringArray = []
	var add: Callable = func(name: String, bytes: PackedByteArray) -> void:
		var h: HashingContext = HashingContext.new()
		h.start(HashingContext.HASH_SHA256)
		if not bytes.is_empty():
			h.update(bytes)
		lines.append("%s %d %s" % [name, bytes.size(), h.finish().hex_encode()])
	add.call("heights", t.heights.to_byte_array())
	add.call("taint", t._taint.to_byte_array())
	for f: String in ["_path_field", "_open_field", "_pond_field", "_place_field", "_brook_field"]:
		add.call(f, (t.get(f) as PackedFloat32Array).to_byte_array())
	for i: int in world.splat_textures.size():
		add.call("splat_%d" % i, world.splat_textures[i].get_image().get_data())
	for p: String in ["sites", "wild_sites", "outskirts", "trees", "built", "obstacles", "wells", "stations", "lamps", "fire_spots", "small_fires", "glow_spots", "counts", "harvest_refs", "grid"]:
		add.call(p, var_to_bytes(s.get(p)))
	add.call("streams", var_to_bytes([t.streams, t.stream_levels, t.fords, t.paths, t.openings, t.pond_levels]))
	var looks: Array = s.meshes.keys()
	looks.sort()
	for name: String in looks:
		var text: String = ""
		for i: int in (s.meshes[name] as Mesh).get_surface_count():
			var m: Material = (s.meshes[name] as Mesh).surface_get_material(i)
			if m is ShaderMaterial:
				text += (m as ShaderMaterial).shader.resource_path
				for u: Dictionary in (m as ShaderMaterial).shader.get_shader_uniform_list():
					var v: Variant = (m as ShaderMaterial).get_shader_parameter(u["name"])
					text += " %s=%s" % [u["name"], (v as Resource).resource_path if v is Resource else str(v)]
			elif m != null:
				text += m.resource_name
		add.call("look " + name, text.to_utf8_buffer())
	var stand: Dictionary = s.get("plants") if "plants" in s else s.buckets
	var names: Array = stand.keys()
	names.sort()
	for name: String in names:
		var all: PackedByteArray = []
		var chunks: Array = stand[name].keys()
		chunks.sort()
		for c: Vector2i in chunks:
			all.append_array(var_to_bytes(c))
			if s.has_method("buffer"):
				all.append_array(s.call("buffer", name, c).to_byte_array())
			else:
				all.append_array((s.chunk_nodes["%s|%d|%d" % [name, c.x, c.y]] as MultiMeshInstance3D).multimesh.buffer.to_byte_array())
		add.call("model " + name, all)
	for b: EnemyBands3D in [main.enemies, main.wild, main.hollow]:
		var who: Array = []
		for band: int in b._waiting:  # those far away stay records: making thousands of them takes 10 GB
			for w: EnemyBands3D.Waiting in b._waiting[band]:
				if not w.made:
					who.append("%s %d %d lv%d %.2f %.2f %.2f" % [w.definition.id, band, w.member, w.level, w.home.x, w.home.y, w.home.z])
		for e: Enemy3D in b.present():
			who.append("%s %d %d lv%d %.2f %.2f %.2f" % [e.definition.id, e.camp, e.member, e.level, e.home.x, e.home.y, e.home.z])
		who.sort()
		add.call("creatures %s %d" % [b.name, who.size()], "\n".join(who).to_utf8_buffer())
	var ch: Array = []
	for c: TreasureChest3D in main.chests.chests:
		ch.append([c.definition.id, c.transform])
	add.call("chests", var_to_bytes(ch))
	FileAccess.open(out.path_join("data.txt"), FileAccess.WRITE).store_string("\n".join(lines))
	print("%d fingerprints" % lines.size())


func _cost() -> void:
	var rid: RID = root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(rid, true)
	var all: Dictionary = spots()
	var rows: Dictionary = {}
	for key: String in ["spawn", "homestead", "encampment", "wolf_territory", "corrupted", "wood_0", "meadow", "guardian"]:
		_put(all[key], 24.0)
		for i: int in 60:
			player.health.heal(100)
			await process_frame
		var gpu: Array[float] = []
		var cpu: Array[float] = []
		var frame: Array[float] = []
		var script: Array[float] = []
		var last: int = Time.get_ticks_usec()
		for i: int in 90:
			player.health.heal(100)
			await process_frame
			var now: int = Time.get_ticks_usec()
			frame.append((now - last) / 1000.0)
			last = now
			gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(rid))
			cpu.append(RenderingServer.viewport_get_measured_render_time_cpu(rid))
			script.append((Performance.get_monitor(Performance.TIME_PROCESS)) * 1000.0)
		rows[key] = {"gpu": _mid(gpu), "render_cpu": _mid(cpu), "frame": _mid(frame), "process": _mid(script),
			"draws": Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), "objects": Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME)}
		print(key, " ", rows[key])
	report["cost"] = rows


## A straight run of 45 s at 9 m/s (faster than he can), over 400 m of the world.
func _walk() -> void:
	var from: Vector2 = Vector2(-300, 60)
	var to: Vector2 = Vector2(105, 60)
	_put(from, 24.0)
	for i: int in 90:
		await process_frame
	var times: Array[float] = []
	var gone: float = 0.0
	var last: int = Time.get_ticks_usec()
	while gone < from.distance_to(to):
		player.health.heal(100)
		await process_frame
		var now: int = Time.get_ticks_usec()
		var dt: float = (now - last) / 1000000.0
		last = now
		times.append(dt * 1000.0)
		gone += 9.0 * minf(dt, 0.1)
		var p: Vector2 = from.move_toward(to, gone)
		player.global_position = Vector3(p.x, world.height_at(p.x, p.y), p.y)
	times.sort()
	var n: int = times.size()
	report["walk"] = {"frames": n, "p50": times[n / 2], "p95": times[int(n * 0.95)], "p99": times[int(n * 0.99)], "worst": times[n - 1],
		"over_60ms": times.filter(func(x: float) -> bool: return x > 60.0).size()}
	print("walk ", report["walk"])


func _mid(a: Array[float]) -> float:
	a.sort()
	return snappedf(a[a.size() / 2], 0.01)
