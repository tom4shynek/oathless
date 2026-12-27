extends SceneTree
## Photographs of the Gloamfields as they stand in the world (no player, no creatures).
##   tools/blender/blend.sh tools/render/gloam_world.gd --out=/abs/dir [--only=tithe_hold,gate_1] [--view=x,z,yaw,pitch,distance,name;...]
## Every great place by its id (from the game's camera, zoomed out), the three gates gate_0 .. 2. --world=/abs/dir = where the made world is kept.

const PITCH: float = 50.0

var out: String = ""
var only: PackedStringArray = []
var views: Array[Array] = []


func _initialize() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out = a.substr(6)
		elif a.begins_with("--only="):
			only = a.substr(7).split(",")
		elif a.begins_with("--world="):
			ForestCache.folder = a.substr(8)
		elif a.begins_with("--view="):
			for v: String in a.substr(7).split(";"):
				var p: PackedStringArray = v.split(",")
				views.append([p[5], Vector2(float(p[0]), float(p[1])), float(p[2]), float(p[3]), float(p[4])])
	DirAccess.make_dir_recursive_absolute(out)
	_run.call_deferred()


func _run() -> void:
	ForestWorld.apply_render_settings(root, true)
	var world: ForestWorld = ForestWorld.new()
	world.kept = true
	world.streamed = true
	root.add_child(world)
	if not world.is_built:
		await world.built
	var cam: Camera3D = Camera3D.new()
	cam.fov = 34.0
	cam.near = 0.3
	cam.far = 500.0
	root.add_child(cam)
	cam.current = true
	if views.is_empty() or not only.is_empty():
		for i: int in GloamPlaces.GATES.size():
			views.append(["gate_%d" % i, Vector2(world.terrain.east.ridge_x(GloamPlaces.GATES[i]), GloamPlaces.GATES[i]), -60.0, 46.0, 46.0])
		for id: String in GloamPlaces.ids():
			views.append([id, WorldPlaces.centre(id), 0.0, PITCH, 66.0 if WorldPlaces.PLACES[id]["radius"] > 45.0 else 60.0])
	for v: Array in views:
		if not only.is_empty() and not only.has(v[0]):
			continue
		var at: Vector2 = v[1]
		var focus: Vector3 = Vector3(at.x, world.height_at(at.x, at.y) + 1.0, at.y)
		var dir: Vector3 = Basis.from_euler(Vector3(-deg_to_rad(v[3]), deg_to_rad(v[2]), 0.0)) * Vector3.BACK
		cam.global_position = focus + dir * float(v[4])
		cam.look_at(focus)
		var loader: Node = world.get_node_or_null("GloamLoader")
		while loader != null and loader.is_processing() and at.x > ForestTerrain.WIDE - 100.0:
			await process_frame
		world.air.set_process(true)
		world.air._now = -1.0  # the air of this place at once
		for i: int in 50:
			await process_frame
		if float(v[4]) > 44.0:  # farther than the game ever looks from: the air as thick as from there
			world.air.set_process(false)
			world.environment.fog_density *= 40.0 / float(v[4])
			world.environment.volumetric_fog_density *= 0.5
			for i: int in 12:
				await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_jpg(out.path_join("%s.jpg" % v[0]), 0.9)
		print(v[0], " fps ", Engine.get_frames_per_second())
	quit()
