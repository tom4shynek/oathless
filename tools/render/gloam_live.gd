extends SceneTree
## The Gloamfields in the real game: the hero and the game camera in the great places, with those who live there, and the full map.
##   blend.sh tools/render/gloam_live.gd --out=/abs/dir [--only=fallow_croft,map] [--at=x,z,name;...] [--dist=30] [--wait=1.5] [--hud]

var out: String = ""
var only: PackedStringArray = []
var extra: PackedStringArray = []
var dist: float = 32.0
var wait: float = 1.2
var hud: bool = false


func _initialize() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out = a.substr(6)
		elif a.begins_with("--only="):
			only = a.substr(7).split(",")
		elif a.begins_with("--at="):
			extra = a.substr(5).split(";")
		elif a.begins_with("--dist="):
			dist = float(a.substr(7))
		elif a.begins_with("--wait="):
			wait = float(a.substr(7))
		elif a == "--hud":
			hud = true
	DirAccess.make_dir_recursive_absolute(out)
	_run.call_deferred()


func _run() -> void:
	var t0: int = Time.get_ticks_msec()
	root.size = Vector2i(1600, 900)
	var main: Node = (load("res://scenes/main/main_3d.tscn") as PackedScene).instantiate()
	root.add_child(main)
	while main.get("hint") == null or main.get("camera") == null or not main.hint.visible:
		await process_frame
	var world: ForestWorld = main.world
	var player: Player3D = main.player
	print("loaded in %d ms, static %d MB, video %d MB, nodes %d" % [Time.get_ticks_msec() - t0, OS.get_static_memory_usage() / 1048576, int(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0), get_node_count()])
	_tell(main)
	for i: int in 90:
		await process_frame
	if not hud:
		main.get_node("HUD").visible = false
	var spots: Dictionary = {}
	for id: String in GloamPlaces.ids():
		if only.is_empty() and extra.is_empty() or only.has(id):
			var c: Vector2 = WorldPlaces.centre(id)
			spots[id] = c + Vector2(0.0, 8.0)
	for e: String in extra:
		var p: PackedStringArray = e.split(",")
		spots[p[2]] = Vector2(float(p[0]), float(p[1]))
	player.process_mode = Node.PROCESS_MODE_DISABLED  # nobody can hurt him, he just stands there
	for id: String in spots:
		var at: Vector2 = main.wild._nearest_open(spots[id], 0.6)
		player.global_position = Vector3(at.x, world.height_at(at.x, at.y), at.y)
		player.reset_physics_interpolation()
		RenderingServer.global_shader_parameter_set(&"player_world", player.global_position)
		main.camera.distance = dist
		main.camera.snap()
		await create_timer(wait).timeout
		var fps: float = Engine.get_frames_per_second()
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_jpg(out.path_join(id + ".jpg"), 0.9)
		print("%s at %s: level %d, %d creatures near, %.0f fps" % [id, at, world.levels.level_at(at), main.wild.present().filter(func(e: Enemy3D) -> bool: return e.ground().distance_to(at) < 45.0).size(), fps])
	if only.has("map") or only.is_empty() and extra.is_empty():
		main.get_node("HUD").visible = true
		main.explored.reveal_all()
		main.world_map.set_open(true)
		for zoom: float in [ForestTerrain.DEEP, 420.0]:
			main.world_map.view.view_size = zoom
			main.world_map.view.view_center = main.world_map._clamp_center(Vector2(960, 20))
			await create_timer(0.7, true).timeout
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_jpg(out.path_join("map_%d.jpg" % int(zoom)), 0.92)
	print("DONE")
	quit()


func _tell(main: Node) -> void:
	for east: bool in [false, true]:
		var bands: int = 0
		var all: int = 0
		var kinds: Dictionary[String, int] = {}
		for i: int in main.wild.camps.size():
			if (main.wild.camps[i].x > ForestTerrain.WIDE) == east:
				bands += 1
				for d: EnemyDefinition in main.wild._members[i]:
					all += 1
					kinds[d.id] = kinds.get(d.id, 0) + 1
		var chests: Dictionary[String, int] = {}
		for c: TreasureChest3D in main.chests.chests:
			if (c.ground().x > ForestTerrain.WIDE) == east:
				chests[c.definition.id] = chests.get(c.definition.id, 0) + 1
		print("%s: %d bands, %d creatures %s, chests %s" % ["Gloamfields" if east else "Forest", bands, all, kinds, chests])
