extends SceneTree
## Isolated tests of the 3D world and the walking player (no main scene):
##   godot --headless --path . --script res://tools/tests/test_world3d.gd
## Exit code 0 = all passed. `-- --part=1` (2, 3, 4) runs a part of it, so the four can run side by side; `-- --only=cosmetics,quest_world` = single tests that take the world.

const PLAYER_SCENE: PackedScene = preload("res://scenes/player/player_3d.tscn")

var _passed: int = 0
var _failed: int = 0
var _faced: Array[float] = [0.0]


const LIGHT_RARE: Array[String] = ["shadow_scout_hood", "shadow_scout_tunic", "shadow_scout_pants", "shadow_scout_boots", "shadow_scout_gloves"]


func _initialize() -> void:
	_run.call_deferred()


## Free ground is found by the squares round it: it must be what a look at every obstacle finds, those added later too.
func _check_free_spots(qw: QuestWorld3D, world: ForestWorld) -> void:
	var all: Array[Vector3] = world.scatter.obstacles
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 5
	var wrong: int = 0
	for i: int in 40:
		var o: Vector3 = all[rng.randi() % all.size()]
		var p: Vector2 = Vector2(o.x, o.y) + Vector2(rng.randf_range(-3.0, 3.0), rng.randf_range(-3.0, 3.0))
		var room: float = [0.4, 0.6, 0.9, 1.4][i % 4]
		var free: bool = not all.any(func(b: Vector3) -> bool: return absf(b.x - p.x) < room + 4.0 and absf(b.y - p.y) < room + 4.0 and Vector2(b.x, b.y).distance_to(p) < b.z + room)
		if qw._is_free(p, room) != free:
			wrong += 1
	_check("free ground: the squares say what every obstacle says", wrong == 0, str(wrong))
	var spot: Vector2 = qw.free_spot(ForestTerrain.CLEARING_C, 0.9)
	all.append(Vector3(spot.x, spot.y, 0.5))
	_check("free ground: what was put there since is seen", not qw._is_free(spot, 0.9))
	all.pop_back()
	qw._squares.clear()
	qw._squared = 0
	qw._refresh_all()
	var t0: int = Time.get_ticks_usec()
	for i: int in 5:
		qw._refresh_all()
	var ms: float = (Time.get_ticks_usec() - t0) / 5000.0
	_check("what the quests do every half a second is no hitch", ms < 25.0, "%.1f ms" % ms)


func _run() -> void:
	print("WORLD 3D TEST")
	SaveGames.folder = "user://test_saves"  # never the player's own
	GameSettings.path = "user://test_settings.cfg"
	DirAccess.remove_absolute(GameSettings.path)
	for head: Dictionary in SaveGames.list():
		SaveGames.erase(head["slot"])
	var world: ForestWorld = ForestWorld.new()
	world.skip = "env,fx"
	root.add_child(world)
	var part: int = 0  # all
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--part="):
			part = a.get_slice("=", 1).to_int()
		if a.begins_with("--only="):  # --only=cosmetics,quest_world: just these
			part = -1
			for one: String in a.get_slice("=", 1).split(","):
				await call("_test_" + one, world)
	if part in [0, 1]:
		_test_world(world)
		_test_expansion(world)
		_test_wild_sites(world)
		await _test_player(world)
		await _test_moves(world)
		await _test_gathering(world)
		await _test_combat(world)
		await _test_stronghold(world)
		await _test_maps(world)
		await _test_foraging(world)
		await _test_treasure(world)
		await _test_backpack(world)
	if part in [0, 2]:
		await _test_progress(world)
		await _test_bow(world)
		await _test_skills(world)
		await _test_reserves(world)
		await _test_windows(world)
		await _test_crafting(world)
		await _test_waystone(world)
		_test_enemy_kit()
		await _test_tempers(world)
		await _test_wildlife(world)
	if part in [0, 3]:
		await _test_kept_world(world)
		await _test_waiting_enemies(world)
		await _test_white_stag(world)
		await _test_enchanting(world)
		_test_grove(world)
		await _test_guardian(world)
		_test_kit(world)
		_test_creature_kit()
		_test_location_kit()
		_test_resource_kit()
		_test_item_kit()
		_test_stations()
		_test_chests()
		_test_weapon_kit()
		_test_armor()
		_test_new_hero()
		await _test_loading_screen()
		await _test_title()
		await _test_saves(world)
	if part in [0, 4]:
		_test_pause()
		_test_settings()
		_test_tips()
		_test_announcer()
		_test_taught()
		_test_called_dawn()
		await _test_sounds(world)
		await _test_camp_music(world)
		await _test_night_voices(world)
		await _test_explored(world)
		await _test_carried_things(world)
		await _test_collections(world)
		await _test_cosmetics(world)
		await _test_building(world)
		await _test_regrowth(world)
		await _test_houses(world)
		_test_quests(world)
		await _test_quest_world(world)
		await _test_story(world)
		_test_levels(world)
		_test_gloamfields(world)
		await _test_gloam_life(world)
		await _test_reeve(world)
	print("WORLD 3D TEST: %d passed, %d failed" % [_passed, _failed])
	quit(1 if _failed > 0 else 0)


func _test_world(world: ForestWorld) -> void:
	var sp: Vector3 = world.spawn_point()
	_check("spawn is walkable", world.is_walkable(sp.x, sp.z))
	_check("spawn sits on the ground", is_equal_approx(sp.y, world.height_at(sp.x, sp.z)))
	var pond: Vector2 = ForestTerrain.POND_C
	_check("pond centre is not walkable", not world.is_walkable(pond.x, pond.y))
	_check("map edge is not walkable", not world.is_walkable(ForestTerrain.EAST - 0.5, 0.0) and not world.is_walkable(0.5 - ForestTerrain.WIDE, 0.0) and not world.is_walkable(0.0, ForestTerrain.BOTTOM - 0.5))
	var steep: int = 0
	for x: int in range(-70, 70, 2):
		for z: int in range(-70, 70, 2):
			if world.terrain.slope(x, z) > world.max_walk_slope:
				steep += 1
	_check("the cliffs block walking somewhere", steep > 0, "%d steep samples" % steep)
	_check("trees and rocks have collision", world.scatter.obstacles.size() > 300, str(world.scatter.obstacles.size()))
	_check("the forest has trees", world.scatter.trees.size() > 300, str(world.scatter.trees.size()))
	var caps: int = 0
	var caps_home: int = 0
	for g: Dictionary in world.harvest.targets:
		if (g["def"] as HarvestableDefinition).id == "mooncap":
			caps += 1
			caps_home += 1 if (g["pos"] as Vector2).distance_to(ForestTerrain.CLEARING_C) < 80.0 else 0
	_check("mooncaps grow in the woods and a few near home", caps >= 180 and caps_home >= 8, "%d, %d near home" % [caps, caps_home])


## The world read from its file is the one that was made, and only what is near the player is there (but nothing visible is missing).
func _test_kept_world(world: ForestWorld) -> void:
	ForestCache.folder = "user://test_world"  # never the player's own
	var path: String = ForestCache.path_for(world.seed_value)
	_check("kept world: another seed has another file, the same one the same", path != ForestCache.path_for(world.seed_value + 1) and path == ForestCache.path_for(world.seed_value))
	var sources: PackedStringArray = ForestCache.sources()
	_check("kept world: its file goes by all it is made from", sources.size() > 25 and Array(sources).all(func(f: String) -> bool: return FileAccess.file_exists(f)), str(sources.size()))
	var made: ForestCache = ForestCache.of(world.terrain, world.scatter, world.terrain.splat_images())
	_check("kept world: written", made.write(path) and ForestCache.read(path) != null)
	var bytes: PackedByteArray = FileAccess.get_file_as_bytes(path)
	var broken: PackedByteArray = bytes.duplicate()
	broken[broken.size() / 2] = broken[broken.size() / 2] ^ 255
	var bad: String = ForestCache.folder.path_join("bad.tmp")
	FileAccess.open(bad, FileAccess.WRITE).store_buffer(broken)
	var cut: String = ForestCache.folder.path_join("cut.tmp")
	FileAccess.open(cut, FileAccess.WRITE).store_buffer(bytes.slice(0, bytes.size() / 3))
	_check("kept world: a damaged, a cut and a missing file are not taken", ForestCache.read(bad) == null and ForestCache.read(cut) == null and ForestCache.read(path + "x") == null)
	DirAccess.remove_absolute(bad)
	DirAccess.remove_absolute(cut)

	var again: ForestWorld = ForestWorld.new()
	again.skip = "env,fx"
	again.kept = true
	again.streamed = true
	root.add_child(again)
	var differs: PackedStringArray = []
	for name: String in ForestCache.TERRAIN_BLOCKS + ForestCache.TERRAIN_LISTS + ["splat"]:
		if world.terrain.get(name) != again.terrain.get(name):
			differs.append(name)
	for name: String in ForestCache.SCATTER_LISTS + ["stock", "plants", "squares", "asked"]:
		if world.scatter.get(name) != again.scatter.get(name):
			differs.append(name)
	for name: String in ForestCache.SCATTER_STREAMS:
		if (world.scatter.get(name) as RandomNumberGenerator).state != (again.scatter.get(name) as RandomNumberGenerator).state:
			differs.append(name)
	for v: Variant in [world.terrain, world.scatter]:  # whatever was added since and is not kept must be missed here
		var other: Object = again.terrain if v is ForestTerrain else again.scatter
		for prop: Dictionary in (v as Object).get_property_list():
			var name: String = prop["name"]
			if (int(prop["usage"]) & PROPERTY_USAGE_SCRIPT_VARIABLE) and prop["type"] in [TYPE_BOOL, TYPE_INT, TYPE_FLOAT, TYPE_VECTOR2, TYPE_PACKED_FLOAT32_ARRAY, TYPE_PACKED_VECTOR2_ARRAY,
					TYPE_PACKED_VECTOR3_ARRAY, TYPE_PACKED_VECTOR4_ARRAY] and v.get(name) != other.get(name) and not name.begins_with("_cover"):
				differs.append("?" + name)
	for name: String in world.scatter.meshes:
		if again.scatter.is_gloam(name) and not again.scatter.meshes.has(name):  # brought by GloamLoader on the way there
			continue
		if not again.scatter.meshes.has(name) or _looks(world.scatter.meshes[name]) != _looks(again.scatter.meshes[name]):
			differs.append("look of " + name)
	_check("kept world: every hill, plant and look as it was made", differs.is_empty(), ", ".join(differs.slice(0, 12)))
	_check("kept world: the painted ground is the same", again.splat_textures.size() == 4 and again.splat_textures[2].get_image().get_data() == world.splat_textures[2].get_image().get_data() and again.splat_textures[0].get_image().get_data() == world.splat_textures[0].get_image().get_data()
		and again.splat_textures[1].get_image().get_data() == world.splat_textures[1].get_image().get_data())

	# only what the camera can see
	var cam: Camera3D = Camera3D.new()
	cam.fov = 34.0
	cam.far = 400.0
	root.add_child(cam)
	var missing: int = 0
	var most: int = 0
	var spots: Array[Vector2] = [Vector2(again.spawn_point().x, again.spawn_point().z), ForestTerrain.PLATEAU_C, WorldPlaces.centre("wolf_territory"), Vector2(-ForestTerrain.WIDE + 8.0, 0.0), ForestTerrain.POND_C]
	for at: Vector2 in spots:
		for distance: float in [12.0, 24.0, 42.0, 51.0]:
			var a: float = deg_to_rad(55.0)
			cam.global_position = Vector3(at.x, again.height_at(at.x, at.y) + distance * sin(a), at.y + distance * cos(a))
			cam.rotation = Vector3(-a, 0.0, 0.0)
			again.chunks.update(cam)
			most = maxi(most, again.chunks.live.size())
			var size: Vector2 = cam.get_viewport().get_visible_rect().size
			for i: int in 121:  # what a ray through the picture meets, and all that may throw its shadow there (sun 34 deg, 30 m trees)
				var from: Vector3 = cam.project_ray_origin(Vector2(i % 11, i / 11) * size / 10.0)
				var ray: Vector3 = cam.project_ray_normal(Vector2(i % 11, i / 11) * size / 10.0)
				var p: Vector3 = from
				while p.y > again.height_at(p.x, p.z) and p.distance_to(from) < 200.0:
					p += ray * 0.5
				var to_sun: Vector2 = Vector2.from_angle(PI / 2.0 - deg_to_rad(-140.0))
				for k: int in 4:
					var q: Vector2 = Vector2(p.x, p.z) + to_sun * k * 14.0
					var c: Vector2i = Vector2i(floori(q.x / ForestChunks.CHUNK), floori(q.y / ForestChunks.CHUNK))
					if again.scatter.squares.has(c) and not again.chunks.live.has(c):
						missing += 1
	_check("streamed: nothing the camera sees or what shades it is missing, the rest is not there", missing == 0 and most < again.scatter.squares.size() / 6, "%d missing, at most %d of %d squares" % [missing, most, again.scatter.squares.size()])

	# a tree felled stays felled when one comes back, its stump stays thin
	var walker: Node3D = Node3D.new()
	root.add_child(walker)
	var tree: Dictionary = {}
	for t: Dictionary in again.harvest.targets:
		if (t["def"] as HarvestableDefinition).kind == "tree" and int(t["obstacle"]) >= 0 and (t["pos"] as Vector2).distance_to(ForestTerrain.CLEARING_C) < 60.0:
			tree = t
			break
	var near: Vector2 = tree["pos"]
	var go: Callable = func(to: Vector2) -> void:
		walker.global_position = Vector3(to.x, 0.0, to.y)
		cam.global_position = Vector3(to.x, again.height_at(to.x, to.y) + 20.0, to.y + 14.0)
		again.chunks.update(cam)
		again.colliders.update()
	go.call(near)
	again.follow(walker)
	var key: String = ForestScatter.key_of(tree["name"], tree["chunk"])
	var there: bool = again.scatter.chunk_nodes.has(key) and again.colliders._shapes.has(tree["obstacle"])
	again.scatter.hide_instance(tree["name"], tree["chunk"], tree["index"])
	again.colliders.set_radius(tree["obstacle"], 0.3)
	var rock: int = -1
	for i: int in again.scatter.obstacles.size():
		if i != tree["obstacle"] and Vector2(again.scatter.obstacles[i].x, again.scatter.obstacles[i].y).distance_to(near) < 60.0:
			rock = i
			break
	again.colliders.set_radius(rock, 0.0)
	go.call(near + Vector2(330.0, 0.0))
	await process_frame
	var left: bool = not again.scatter.chunk_nodes.has(key) and not again.colliders._shapes.has(tree["obstacle"])
	go.call(near)
	var shown: bool = again.scatter.chunk_nodes.has(key)
	var shape: CollisionShape3D = again.colliders._shapes.get(tree["obstacle"], null)
	_check("streamed: the far trees are put away and come back, a felled one stays felled", there and left and shown and shape != null and is_equal_approx((shape.shape as CylinderShape3D).radius, 0.3)
		and is_zero_approx(again.scatter.instance(tree["name"], tree["chunk"], tree["index"]).basis.get_scale().x) and (again.colliders._shapes[rock] as CollisionShape3D).disabled,
		"%s %s %s" % [there, left, shown])
	var thin: PackedStringArray = []  # everything within reach of whatever is awake can be bumped into
	for i: int in again.scatter.obstacles.size():
		if Vector2(again.scatter.obstacles[i].x, again.scatter.obstacles[i].y).distance_to(near) < 116.0 and not again.colliders._shapes.has(i):
			thin.append(str(i))
	_check("streamed: every trunk and rock round the player is solid", thin.is_empty() and again.colliders.count() < again.scatter.obstacles.size() / 5, "%d missing, %d of %d there" % [thin.size(), again.colliders.count(), again.scatter.obstacles.size()])
	for n: Node in [walker, cam, again]:
		n.free()
	for file: String in DirAccess.get_files_at(ForestCache.folder):
		DirAccess.remove_absolute(ForestCache.folder.path_join(file))
	DirAccess.remove_absolute(ForestCache.folder)
	await process_frame


func _looks(mesh: Mesh) -> String:
	var out: String = ""
	for i: int in mesh.get_surface_count():
		var m: Material = mesh.surface_get_material(i)
		out += "|" + (m.resource_name if m != null else "-")
		if m is ShaderMaterial:
			out += (m as ShaderMaterial).shader.resource_path
			for u: Dictionary in (m as ShaderMaterial).shader.get_shader_uniform_list():
				var v: Variant = (m as ShaderMaterial).get_shader_parameter(u["name"])
				out += " %s=%s" % [u["name"], (v as Resource).resource_path if v is Resource else str(v)]
	return out


## Creatures far from the player are only written down: the same ones, at the same places, counted and saved alike.
func _test_waiting_enemies(world: ForestWorld) -> void:
	var player: Player3D = _add_player(world)
	var sp: Vector3 = world.spawn_point()
	player.global_position = sp
	var bands: Array[WildSpawns3D] = []
	for lazy: bool in [false, true]:
		var w: WildSpawns3D = WildSpawns3D.new()
		w.lazy = lazy
		w.process_mode = Node.PROCESS_MODE_DISABLED
		root.add_child(w)
		w.setup(world, player)
		bands.append(w)
	var all: WildSpawns3D = bands[0]
	var few: WildSpawns3D = bands[1]
	few.settle()
	var alike: bool = all.camps == few.camps and all.total() == few.total()
	for i: int in all.camps.size():
		alike = alike and all.alive_in(i) == few.alive_in(i)
	_check("waiting: all are counted, few are there", alike and few.present().size() < all.present().size() / 6, "%d of %d" % [few.present().size(), few.total()])
	var near: Callable = func(w: WildSpawns3D) -> Array:
		var out: Array = []
		for e: Enemy3D in w.present():
			if e.ground().distance_to(Vector2(player.global_position.x, player.global_position.z)) < EnemyBands3D.MAKE_DISTANCE - 1.0:
				out.append("%s %d %d %d %s %s" % [e.definition.id, e.camp, e.member, e.level, e.position, e.is_in_group(Enemy3D.AWAKE)])
		out.sort()
		return out
	_check("waiting: round the player the very same ones are there", near.call(all) == near.call(few) and not (near.call(few) as Array).is_empty(), str((near.call(few) as Array).size()))
	var me: Vector2 = Vector2(sp.x, sp.z)
	var far_kind: Vector2 = Vector2.INF
	for e: Enemy3D in all.present():
		if e.definition.id == "alpha_wolf" and (far_kind == Vector2.INF or e.ground().distance_to(me) < far_kind.distance_to(me)):
			far_kind = e.ground()
	_check("waiting: a quest finds the nearest far one", few.nearest_waiting("alpha_wolf", me).distance_to(far_kind) < 0.01)
	# a herd that wanders far off wanders on
	var band: int = -1
	for b: int in few.roamers:
		if few._waiting.has(b):
			band = b
	var was: Vector3 = (few._waiting[band][0] as EnemyBands3D.Waiting).home
	var centre: Vector2 = few.camps[band]
	for i: int in 6:
		few.drift(band, [], 1.0)
	var moved: Vector2 = few.camps[band] - centre
	var now: Vector3 = (few._waiting[band][0] as EnemyBands3D.Waiting).home
	_check("waiting: a wandering herd moves on with its members", moved.length() > 1.0 and Vector2(now.x - was.x, now.z - was.z).distance_to(moved) < 0.01, str(moved))
	# walking there they are made one after another, all before they would wake
	var c: Vector2 = WorldPlaces.centre("wolf_territory")
	var late: int = 0
	few.process_mode = Node.PROCESS_MODE_INHERIT
	player.process_mode = Node.PROCESS_MODE_DISABLED
	var from: Vector2 = c + Vector2(0.0, 140.0)
	for i: int in 500:  # 9 m/s
		var q: Vector2 = from + (c - from).normalized() * i * 9.0 / 60.0
		player.global_position = Vector3(q.x, world.height_at(q.x, q.y), q.y)
		await physics_frame
		if i > 40:  # (the first check comes within 0.4 s)
			for b: int in few._waiting:
				for w: EnemyBands3D.Waiting in few._waiting[b]:
					if not w.made and w.ground().distance_to(q) < EnemyBands3D.WAKE_DISTANCE - 4.0:
						late += 1
	var wolves: int = few.present().filter(func(e: Enemy3D) -> bool: return e.definition.id == "alpha_wolf" and e.ground().distance_to(c) < 60.0).size()
	_check("waiting: they are there before one gets to them", late == 0 and wolves > 0, "%d late, %d alphas" % [late, wolves])
	few.process_mode = Node.PROCESS_MODE_DISABLED
	# saves: one killed near, a journey put back on fresh bands of either sort
	var victim: Enemy3D = null
	for e: Enemy3D in few.present():
		if e.is_in_group(Enemy3D.AWAKE) and (few._members[e.camp] as Array).size() > 1 and not few._waiting.has(e.camp) and few.alive_in(e.camp) == (few._members[e.camp] as Array).size():
			victim = e
			break
	var hurt: int = victim.camp
	victim.health.apply_hit(HitInfo.new(9999))
	var saved: Dictionary = JSON.parse_string(JSON.stringify(few.save_state()))
	_check("waiting: only the band that lost somebody is saved", saved.size() == 1 and saved.has(SaveGames.spot(few.origins[hurt])), str(saved))
	player.global_position = sp
	var third: WildSpawns3D = WildSpawns3D.new()
	third.lazy = true
	third.process_mode = Node.PROCESS_MODE_DISABLED
	root.add_child(third)
	third.setup(world, player)
	third.load_state(saved)
	var back: Dictionary = JSON.parse_string(JSON.stringify(third.save_state()))
	_check("waiting: put back, the dead one is missing far off too", third.alive_in(hurt) == few.alive_in(hurt) and third.total() == all.total() - 1 and back == saved)
	_check("waiting: asked for, everybody comes", third.enemies().size() == third.total() and third._waiting.is_empty(), "%d" % third.total())
	for n: Node in [third, few, all, player]:
		n.free()
	for d: Node in get_nodes_in_group(ResourceDrop3D.GROUP):
		d.free()
	await process_frame


## The finds in the woods: all kinds stand, none on another, on a road, in water or among the trees.
## Circles (x, z, radius) by squares of 32 m, and those of the nine squares round `p`.
func _by_squares(all: Array) -> Dictionary[Vector2i, Array]:
	var out: Dictionary[Vector2i, Array] = {}
	for o: Vector3 in all:
		var c: Vector2i = Vector2i(floori(o.x / 32.0), floori(o.y / 32.0))
		if not out.has(c):
			out[c] = []
		out[c].append(o)
	return out


func _round(squares: Dictionary[Vector2i, Array], p: Vector2) -> Array:
	var out: Array = []
	for k: int in 9:
		out.append_array(squares.get(Vector2i(floori(p.x / 32.0) + k % 3 - 1, floori(p.y / 32.0) + k / 3 - 1), []))
	return out


func _test_wild_sites(world: ForestWorld) -> void:
	var sites: Array[Dictionary] = world.scatter.wild_sites
	var count: Dictionary = {}
	var wrong: PackedStringArray = []
	var trees: Dictionary[Vector2i, Array] = _by_squares(world.scatter.trees)
	var stones: Dictionary[Vector2i, Array] = _by_squares(world.scatter.obstacles)
	for i: int in sites.size():
		var site: Dictionary = sites[i]
		var p: Vector2 = site["at"]
		var r: float = site["radius"]
		count[site["id"]] = int(count.get(site["id"], 0)) + 1
		for k: int in i:
			if (sites[k]["at"] as Vector2).distance_to(p) < r + float(sites[k]["radius"]) + 4.0:
				wrong.append("%s on %s" % [site["id"], sites[k]["id"]])
		var by_road: bool = GloamSiteLayouts.SITES.has(site["id"]) and "verge" in GloamSiteLayouts.SITES[site["id"]]["where"]  # meant to stand on the verge
		if world.terrain.path_dist(p) < (2.0 if by_road else r + 1.0) or world.terrain.pond_dist(p) < 1.0 or WorldPlaces.at(p, r) != "":
			wrong.append("%s in the way" % site["id"])
		for tr: Vector3 in _round(trees, p):
			if Vector2(tr.x, tr.y).distance_to(p) < r * 0.75 and p.x < ForestTerrain.WIDE:  # (finds of the Gloamfields have trees of their own)
				wrong.append("a tree in %s" % site["id"])
		var way: bool = false  # somebody can walk up to it
		for a: int in 16:
			var q: Vector2 = p + Vector2.from_angle(TAU * a / 16.0) * (r + 1.5)
			way = way or (world.is_walkable(q.x, q.y) and not _round(stones, q).any(func(o: Vector3) -> bool: return Vector2(o.x, o.y).distance_to(q) < o.z + 0.4))
		if not way:
			wrong.append("%s can't be reached" % site["id"])
	for id: String in WildSiteLayouts.SITES:
		if int(count.get(id, 0)) < int(WildSiteLayouts.SITES[id]["count"]):
			wrong.append("%d of %d %s" % [count.get(id, 0), WildSiteLayouts.SITES[id]["count"], id])
		for model: String in WildSiteLayouts.models(id):
			if not (world.scatter.families.get(model.substr(0, model.rfind("_")), []) as Array).has(model):
				wrong.append("no model %s" % model)
	_check("250+ finds in the woods, each with room of its own", sites.size() >= 250 and wrong.is_empty(), "%d; %s" % [sites.size(), ", ".join(wrong)])
	var far: int = 0
	var points: int = 0
	for x: int in range(-306, 307, 18):
		for z: int in range(-306, 307, 18):
			var near: float = INF
			for site: Dictionary in sites:
				near = minf(near, (site["at"] as Vector2).distance_to(Vector2(x, z)) - float(site["radius"]))
			for key: String in world.scatter.sites:
				near = minf(near, (world.scatter.sites[key] as Vector2).distance_to(Vector2(x, z)) - 8.0)
			points += 1
			far += 1 if near > 25.0 else 0
	_check("hardly anywhere is the next one farther than 25 m", far < points / 12, "%d of %d points" % [far, points])
	var named: Dictionary = sites.filter(func(s: Dictionary) -> bool: return s["id"] == "rune_circle")[0]
	_check("a find has its name", world.place_name(named["at"].x, named["at"].y) == "Rune Circle")


## The bigger world: meadows and glades, the goblin encampment and its path.
func _test_expansion(world: ForestWorld) -> void:
	var t: ForestTerrain = world.terrain
	_check("the world is 1056 x 1152 m, twice the land it had", is_equal_approx(ForestTerrain.SIZE, 1056.0) and is_equal_approx(ForestTerrain.DEEP, 1152.0)
		and ForestTerrain.RES == int(ForestTerrain.SIZE / ForestTerrain.STEP) + 1 and ForestTerrain.ROWS == int(ForestTerrain.DEEP / ForestTerrain.STEP) + 1
		and t.heights.size() == ForestTerrain.RES * ForestTerrain.ROWS and ForestTerrain.SIZE * ForestTerrain.DEEP > 672.0 * 912.0 * 1.95)
	var outer: int = 0
	for tr: Vector3 in world.scatter.trees:
		if maxf(absf(tr.x), absf(tr.y)) > 85.0:
			outer += 1
	_check("forest grows in the new outer ring", outer > 500, "%d trees beyond 85 m" % outer)
	_check("meadows + glades", t.openings.size() == ForestTerrain.MEADOWS.size() + ForestTerrain.GLADES, str(t.openings.size()))
	var open_ok: bool = true
	for m: Vector3 in ForestTerrain.MEADOWS:
		var inside: int = 0
		for tr: Vector3 in world.scatter.trees:
			if Vector2(tr.x, tr.y).distance_to(Vector2(m.x, m.y)) < m.z * 0.6:
				inside += 1
		open_ok = open_ok and inside <= 4
	_check("meadows are open (a few lone trees at most)", open_ok)
	var c: Vector2 = ForestTerrain.ENCAMP_C
	var counts: Dictionary = world.scatter.counts
	_check("encampment built from the goblin kit", world.scatter.sites.has("encampment")
		and counts.get("gob_palisade", 0) >= 50 and counts.get("gob_gate", 0) == 1 and counts.get("gob_longhut", 0) == 1
		and counts.get("gob_tower", 0) >= 4 and counts.get("gob_tent", 0) >= 16 and counts.get("gob_totem", 0) >= 2,
		"%d palisade, %d tents" % [counts.get("gob_palisade", 0), counts.get("gob_tent", 0)])
	var no_trees: bool = true
	for tr: Vector3 in world.scatter.trees:
		no_trees = no_trees and Vector2(tr.x, tr.y).distance_to(c) > ForestTerrain.encamp_wall(Vector2(tr.x, tr.y)) - 1.0
	_check("no trees inside the palisade", no_trees)
	var fires: Array = world.scatter.fire_spots.filter(func(f: Vector2) -> bool: return f.distance_to(c) < ForestTerrain.ENCAMP_R)
	_check("a great fire and lesser fires burn in the encampment", fires.size() >= 4, str(fires.size()))
	var rs: Array[float] = []
	for k: int in 36:
		rs.append(ForestTerrain.encamp_r(k * TAU / 36.0))
	_check("the encampment is twice as wide as it was (19 m) and its wall is no ring drawn with compasses", rs.min() > 25.0 and rs.max() - rs.min() > 6.0, "%.1f-%.1f m" % [rs.min(), rs.max()])
	var gate: Vector2 = ForestTerrain.encamp_gate()
	var out: Vector2 = (gate - c).normalized()
	var clear: bool = true
	for k: int in 12:
		var q: Vector2 = gate + out * 5.0 - out * k
		for o: Vector3 in world.scatter.obstacles:
			if Vector2(o.x, o.y).distance_to(q) < o.z + 0.4:
				clear = false
	_check("the gate is open: a clear way in", clear)
	var walled: bool = true
	for k: int in 8:  # the palisade blocks everywhere else
		var a: float = out.angle() + PI * 0.25 + k * PI * 1.5 / 7.0
		var q: Vector2 = c + Vector2.from_angle(a) * ForestTerrain.encamp_r(a)
		var hit: bool = false
		for o: Vector3 in world.scatter.obstacles:
			if Vector2(o.x, o.y).distance_to(q) < o.z + 0.35:
				hit = true
		walled = walled and hit
	_check("the palisade blocks the way round the ring", walled)
	_check("the side path leads to the gate", world.terrain.path_dist(gate + out * 4.0) < 2.5)
	_check("encampment ground is level", absf(world.height_at(c.x, c.y) - world.height_at(gate.x, gate.y)) < 1.2)


func _test_player(world: ForestWorld) -> void:
	var router: InputRouter = InputRouter.new()
	var scripted: ScriptedInputProvider = ScriptedInputProvider.new()
	router.add_child(scripted)
	root.add_child(router)
	var player: Player3D = PLAYER_SCENE.instantiate() as Player3D
	player.input_provider = router
	player.world = world
	root.add_child(player)
	var start: Vector3 = world.spawn_point()
	player.global_position = start
	scripted.set_move_vector(Vector2(0, -1))  # up on screen = north (-z)
	for i: int in 60:
		await physics_frame
	var moved: Vector3 = player.global_position - start
	_check("walks north when told", moved.z < -2.0 and absf(moved.x) < 1.0, str(moved))
	_check("speed is about max_speed", moved.length() < player.max_speed * 1.05, "%.2f m in 1 s" % moved.length())
	_check("stays on the terrain", absf(player.global_position.y - world.height_at(player.global_position.x, player.global_position.z)) < 0.01)
	# Walk at the pond: it must stop on the shore.
	var pond: Vector2 = ForestTerrain.POND_C
	player.global_position = Vector3(pond.x + ForestTerrain.POND_R.x + 4.0, 0.0, pond.y)
	scripted.set_move_vector(Vector2(-1, 0))
	for i: int in 240:
		await physics_frame
	var p: Vector3 = player.global_position
	_check("stops at the pond shore", world.is_walkable(p.x, p.z), str(p))
	# Walk into a tree trunk: collision holds it back.
	var tree: Vector3 = world.scatter.trees[0]
	for t: Vector3 in world.scatter.trees:
		if world.is_walkable(t.x + 3.0, t.y) and world.is_walkable(t.x, t.y):
			tree = t
			break
	player.global_position = Vector3(tree.x + 3.0, world.height_at(tree.x + 3.0, tree.y), tree.y)
	scripted.set_move_vector(Vector2(-1, 0))
	for i: int in 120:
		await physics_frame
	_check("a trunk blocks the way", player.global_position.x > tree.x + 0.2, "x %.2f vs trunk %.2f" % [player.global_position.x, tree.x])
	scripted.set_move_vector(Vector2.ZERO)
	player.queue_free()


## Tools, felling, mining, drops, pickup.
func _test_gathering(world: ForestWorld) -> void:
	var h: ForestHarvest = world.harvest
	var spilled: Array[int] = [0]
	h.harvested.connect(func(_t: Dictionary, item: ItemDefinition, amount: int) -> void: spilled[0] += amount if item.id in ["wood", "stone"] else 0)
	_check("trees and rocks are harvestable", h.targets.size() > 400, str(h.targets.size()))
	var router: InputRouter = InputRouter.new()
	var scripted: ScriptedInputProvider = ScriptedInputProvider.new()
	router.add_child(scripted)
	root.add_child(router)
	var player: Player3D = PLAYER_SCENE.instantiate() as Player3D
	player.input_provider = router
	player.world = world
	root.add_child(player)
	await physics_frame
	_check("starts with a sword, a wand, an axe and a pickaxe", player.inventory.has("short_sword")
		and player.inventory.has("storm_wand") and player.inventory.has("stone_axe") and player.inventory.has("stone_pickaxe"))
	_check("sword in hand at the start", player.tools.selected_item().id == "short_sword" and player.held_tool() != null)
	scripted.press(InputProvider.hotbar_action(2))
	await physics_frame
	await physics_frame
	_check("3 selects the axe", player.tools.selected_item().id == "stone_axe" and player.held_tool() != null)
	# Fell a tree.
	var tree: Dictionary = _reachable(world, "tree")
	_check("found a tree to fell", not tree.is_empty())
	if tree.is_empty():
		return
	var swings: int = await _work(world, player, scripted, tree)
	_check("the swing turns the player to the tree", _faced[0] > 0.9, "dot %.2f" % _faced[0])
	_check("the axe fells a tree in 3-5 swings", not tree["alive"] and swings >= 3 and swings <= 5, "%d swings" % swings)
	var o: int = tree["obstacle"]
	_check("a felled tree leaves only a stump to bump into",
		world.colliders.radii[o] <= 0.41 and (world.colliders._shapes[o].shape as CylinderShape3D).radius <= 0.41)
	for i: int in 150:  # the fall
		await physics_frame
	var drops: int = spilled[0]
	_check("wood drops out of the tree", drops >= 3 and drops <= 5, str(drops))
	await _collect_all(player)
	var wood: int = player.inventory.get_amount("wood")
	_check("walking over the drops puts the wood in the inventory", wood == drops and get_nodes_in_group(ResourceDrop3D.GROUP).is_empty(),
		"%d wood of %d" % [wood, drops])
	# Mine a rock with the pickaxe.
	scripted.press(InputProvider.hotbar_action(3))
	await physics_frame
	await physics_frame
	_check("4 selects the pickaxe", player.tools.selected_item().id == "stone_pickaxe" and player.held_tool() != null)
	var rock: Dictionary = _reachable(world, "rock")
	_check("found a rock to mine", not rock.is_empty())
	if rock.is_empty():
		return
	swings = await _work(world, player, scripted, rock)
	var def: HarvestableDefinition = rock["def"]
	_check("the pickaxe breaks a rock", not rock["alive"], "%d swings for %d hp" % [swings, def.max_health])
	for i: int in 60:
		await physics_frame
	drops = spilled[0] - drops
	await _collect_all(player)
	_check("stone goes into the inventory", drops >= def.drop_min and player.inventory.get_amount("stone") == drops,
		"%d stone of %d" % [player.inventory.get_amount("stone"), drops])
	var axe: WeaponDefinition = (load("res://data/items/stone_axe.tres") as ItemDefinition).weapon
	_check("the axe is poor at mining", axe.damage_against("rock") < axe.damage_against("tree"))
	player.queue_free()
	router.queue_free()


const ENEMY_SCENE: PackedScene = preload("res://scenes/enemies/enemy_3d.tscn")


## Running, backing off while casting, and the dodge roll.
func _test_moves(world: ForestWorld) -> void:
	var router: InputRouter = InputRouter.new()
	var scripted: ScriptedInputProvider = ScriptedInputProvider.new()
	router.add_child(scripted)
	root.add_child(router)
	var player: Player3D = PLAYER_SCENE.instantiate() as Player3D
	player.input_provider = router
	player.world = world
	root.add_child(player)
	var m: Vector3 = ForestTerrain.MEADOWS[0]
	var at: Vector2 = Vector2(m.x, m.y)
	for k: int in 200:  # open ground there: nothing in the way of the run east and the roll south
		var q: Vector2 = Vector2(m.x, m.y) + Vector2.from_angle(k * 2.4) * (k * 0.12)
		var free: bool = true
		for o: Vector3 in world.scatter.obstacles:
			var r: Vector2 = Vector2(o.x, o.y) - q
			if r.x > -2.0 and r.x < 16.0 and r.y > -2.0 and r.y < 8.0:
				free = false
				break
		if free:
			at = q
			break
	var start: Vector3 = Vector3(at.x, world.height_at(at.x, at.y), at.y)
	player.global_position = start
	await physics_frame
	var clips: Array = [&"idle", &"walk", &"run", &"run_back", &"roll", &"slash", &"slash_back", &"zap", &"pick", &"hurt", &"die"]
	_check("the hero has all his moves", clips.all(func(c: StringName) -> bool: return player.animator.has_clip(c)))
	var steps: Array[int] = [0]
	player.animator.stepped.connect(func(_left: bool) -> void: steps[0] += 1)
	scripted.set_move_vector(Vector2(1.0, 0.0))
	await _ticks(60)
	_check("he runs", absf(Vector2(player.velocity.x, player.velocity.z).length() - player.max_speed) < 0.3 and steps[0] >= 2, "%d steps" % steps[0])
	# Casting on the run: the legs keep their pace and their way, the body faces the aim.
	var before: Vector3 = player.global_position
	steps[0] = 0
	for i: int in 60:
		player.face(Vector2(-1.0, 0.0))
		if i % 36 == 0:
			player.play_action(&"zap", 0.6)
		await physics_frame
	_check("he backs off on his feet while he casts", player.animator.backwards and player.facing().x < -0.95 and steps[0] >= 3
		and player.global_position.x - before.x > 3.0, "%d steps, %.1f m" % [steps[0], player.global_position.x - before.x])
	scripted.set_move_vector(Vector2.ZERO)
	await _ticks(60)
	# The roll.
	var evaded: Array[int] = [0]
	player.evaded.connect(func() -> void: evaded[0] += 1)
	before = player.global_position
	scripted.set_move_vector(Vector2(0.0, 1.0))
	scripted.press(InputProvider.DODGE)
	await _ticks(10)
	_check("the dodge rolls him", player.is_rolling() and player.animator.current() == &"roll")
	_check("nothing hits him in the roll", not player.receive_hit(_blow(5)) and not player.receive_hit(_blow(5))
		and evaded[0] == 1 and player.health.current == player.health.max_health)
	_check("he can't strike in the roll", not player.gatherer.swing())
	while player.is_rolling():
		await physics_frame
	var far: float = Vector2(player.global_position.x - before.x, player.global_position.z - before.z).length()
	_check("the roll carries him about 4 m", far > 3.4 and far < 4.9, "%.2f m" % far)
	_check("he needs a moment before the next one", not player.roll(Vector2(0.0, 1.0)))
	_check("after the roll he can be hit", player.receive_hit(_blow(1)))
	scripted.set_move_vector(Vector2.ZERO)
	await _ticks(60)
	player.gatherer.swing()
	await _ticks(4)
	player.roll(Vector2(1.0, 0.0))
	_check("the roll breaks a swing off", not player.gatherer.is_swinging() and is_equal_approx(player.move_scale, 1.0))
	await _ticks(80)
	# Rolling at the pond: he ends up on the shore.
	var pond: Vector2 = ForestTerrain.POND_C
	player.global_position = Vector3(pond.x + ForestTerrain.POND_R.x + 4.0, 0.0, pond.y)
	scripted.set_move_vector(Vector2(-1.0, 0.0))
	for i: int in 5:
		scripted.press(InputProvider.DODGE)
		await _ticks(70)
	_check("he doesn't roll into the water", world.is_walkable(player.global_position.x, player.global_position.z), str(player.global_position))
	player.queue_free()
	router.queue_free()
	await physics_frame


func _blow(damage: int) -> HitInfo:
	var hit: HitInfo = HitInfo.new()
	hit.damage = damage
	return hit


## Mana for spells, stamina for rolls: spent, refused, given back, grown and refilled.
func _test_reserves(world: ForestWorld) -> void:
	var player: Player3D = _add_player(world)
	var keys: ScriptedInputProvider = player.input_provider
	await _ticks(2)
	_check("he starts full of mana and stamina", player.mana.share() == 1.0 and player.stamina.share() == 1.0)
	var short: Array[int] = [0, 0]
	player.mana.short.connect(func() -> void: short[0] += 1)
	player.stamina.short.connect(func() -> void: short[1] += 1)
	var rolls: Array[int] = [0]
	player.rolled.connect(func(_d: Vector2) -> void: rolls[0] += 1)
	for i: int in 330:  # as fast as he can
		if i % 4 == 0:
			keys.press(InputProvider.DODGE)
		await physics_frame
	_check("four rolls one after another, then he is out of breath", rolls[0] in [4, 5] and short[1] > 0 and not player.stamina.has(player.roll_cost * 2.0), "%d rolls, %.0f left" % [rolls[0], player.stamina.current])
	await _ticks(290)
	_check("in under five seconds his breath is back", player.stamina.share() == 1.0, "%.0f" % player.stamina.current)
	player.stamina.current = 10.0
	player.gatherer.swing()
	_check("a roll he has no breath for breaks nothing off", not player.roll() and player.gatherer.is_swinging() and is_equal_approx(player.stamina.current, 10.0))
	await _ticks(60)
	# spells
	player.progression.refund(400)
	for pass_: int in 24:
		for t: TalentDefinition in player.talents.talents:
			while player.talents.learn(t.id):
				pass
	var most: float = Player3D.BASE_MANA + roundf(player.stats.total(Stats.INTELLIGENCE) * 3.0)
	_check("intelligence brings mana, vitality stamina", most > Player3D.BASE_MANA and is_equal_approx(player.mana.most, most)
		and is_equal_approx(player.stamina.most, Player3D.BASE_STAMINA + roundf(player.stats.total(Stats.VITALITY) * 3.0)), "%.0f mana, %.0f stamina" % [player.mana.most, player.stamina.most])
	var wrong: PackedStringArray = []
	for t: TalentDefinition in player.talents.talents:
		var one: SkillDefinition = SkillDefinition.of(t.id) if t.kind == TalentDefinition.Kind.SKILL else null
		if one != null and (one.mana > 0.0) != (t.calling == "mage"):
			wrong.append(t.id)
	_check("the mage's spells take mana, the arts of the others none", wrong.is_empty(), ", ".join(wrong))
	var belt: SkillBelt = player.skills
	belt.put(0, "storm_nova")
	belt.put(1, "war_cry")
	player.mana.refill()
	_check("a spell takes its mana", belt.use(0) and is_equal_approx(player.mana.current, most - 35.0), "%.1f" % player.mana.current)
	player.roll()
	_check("broken off, it gives it back", belt.rest_left("storm_nova") == 0.0 and is_equal_approx(player.mana.current, most), "%.1f" % player.mana.current)
	await _ticks(60)
	player.mana.current = 5.0
	short[0] = 0
	_check("without mana no spell and no rest, but a war cry", not belt.use(0) and short[0] == 1 and belt.rest_left("storm_nova") == 0.0 and belt.use(1))
	var before: float = player.mana.current
	await _ticks(60)
	_check("mana comes back slowly", absf(player.mana.current - before - most / 25.0) < 0.5, "%.1f in a second" % (player.mana.current - before))
	var frame: PlayerFrame = PlayerFrame.new()
	root.add_child(frame)
	frame.setup(player)
	await process_frame
	_check("the frame tells all three", frame.text() == "%d / %d" % [player.health.current, player.health.max_health]
		and frame.text(1).ends_with("/ %d" % roundi(most)) and frame.text(2).ends_with("/ %d" % roundi(player.stamina.most)), "%s, %s, %s" % [frame.text(), frame.text(1), frame.text(2)])
	frame.queue_free()
	player.health.apply_hit(_blow(9999))
	player.revive(world.spawn_point())
	_check("whoever gets up again is rested", player.mana.share() == 1.0 and player.stamina.share() == 1.0)
	player.queue_free()
	await physics_frame


## A felled tree's stump can be dug out and built over; the tree is back in two days unless something stands there.
## Houses (HouseView): whole from outside, open once the player is in, of the world's and of his own; the shapes of those
## who stand behind them.
func _test_houses(world: ForestWorld) -> void:
	var player: Player3D = _add_player(world)
	var base: BaseBuilder = BaseBuilder.new()
	root.add_child(base)
	base.setup(world, player)
	var view: HouseView = HouseView.new()
	root.add_child(view)
	view.setup(world, player, base, null)
	view.set_process(false)
	var stand: Callable = func(p: Vector2) -> void:
		player.global_position = Vector3(p.x, world.height_at(p.x, p.y), p.y)
		for i: int in 12:
			view._process(0.1)
	var shader_of: Callable = func(name: String) -> Array:
		var mesh: Mesh = world.scatter.kit_mesh(name)
		return range(mesh.get_surface_count()).map(func(i: int) -> Shader: return (mesh.surface_get_material(i) as ShaderMaterial).shader if mesh.surface_get_material(i) is ShaderMaterial else null)
	_check("houses: walls, roofs and huts have the shader of houses, trees, fences and ruins have not", ["hut_01", "gob_longhut_01", "build_wall_log_01", "build_roof_thatch_01"].all(
		func(n: String) -> bool: return ForestScatter.HOUSE_SHADER in shader_of.call(n) and not ForestScatter.SURFACE_SHADER in shader_of.call(n) and not ForestScatter.FOLIAGE_SHADER in shader_of.call(n))
		and ["ruin_wall_01", "build_fence_01", "old_cottage_01", "log_01"].all(func(n: String) -> bool: return not ForestScatter.HOUSE_SHADER in shader_of.call(n)))
	# one of the world
	var c: Vector2i = world.scatter.plants["gob_longhut_01"].keys()[0]
	var t: Transform3D = world.scatter.instance("gob_longhut_01", c, 0)
	var hall: Vector2 = Vector2(t.origin.x, t.origin.z)
	var out: Vector3 = t * Vector3(0.0, 0.0, 9.0)
	stand.call(Vector2(out.x, out.z))
	_check("houses: from outside the longhouse is whole, and it is near", view.house.is_empty() and view.open == 0.0 and view.see == 0.0 and view.near)
	stand.call(hall)
	_check("houses: inside its roof is away", str(view.house.get("key", "")).begins_with("world") and view.open == 1.0 and view.see == 1.0, str(view.house))
	stand.call(Vector2(out.x, out.z))
	_check("houses: outside it closes again", view.open == 0.0 and view.see == 0.0)
	# two of his own, a few metres apart
	var at: Vector2i = BaseBuilder.block_of(ForestTerrain.CLEARING_C)
	var put: Callable = func(id: String, p: Vector2, up: float, yaw: float = 0.0) -> Dictionary:
		var y: float = world.height_at(ForestTerrain.CLEARING_C.x, ForestTerrain.CLEARING_C.y)
		return base.add(BuildPieceDefinition.by_id(id), Vector3(p.x, y + up, p.y), BaseBuilder.GRID_YAW + yaw, "%s|%s" % [id, p])
	var here: Vector2 = BaseBuilder.block_middle(at)
	var there: Vector2 = BaseBuilder.block_middle(at + Vector2i(3, 0))
	put.call("floor_boards", here, 0.1)
	stand.call(here)
	_check("houses: one without a roof opens its walls only", view.house.get("roofed", true) == false and view.see == 1.0 and view.open == 0.0)
	var wall: Dictionary = put.call("wall_log", here + BaseBuilder.to_world(Vector2(0, 1.5)), 0.1)
	var gable: Dictionary = put.call("gable_log", here + BaseBuilder.to_world(Vector2(1.5, 0)), 3.1, PI / 2.0)
	var mine: Dictionary = put.call("roof_thatch", here, 3.1)
	var other: Dictionary = put.call("roof_thatch", there, 3.1)
	var seen: Callable = func(rec: Dictionary) -> bool: return (rec["mesh"] as MeshInstance3D).visible
	stand.call(here)
	_check("houses: in his own the roof and gable go, the wall stays, and so does the neighbour's roof", view.open == 1.0 and not seen.call(mine) and not seen.call(gable)
		and seen.call(wall) and seen.call(other), "%s %s" % [view.open, view.house])
	stand.call(here + Vector2(0, 14))
	_check("houses: when he leaves they are back", seen.call(mine) and seen.call(gable) and view.open == 0.0)
	put.call("floor_boards", BaseBuilder.block_middle(at + Vector2i(0, 1)), 0.1)
	stand.call(BaseBuilder.block_middle(at + Vector2i(0, 1)))
	_check("houses: on the terrace before it, it is whole", view.house.is_empty() and seen.call(mine), str(view.house))
	stand.call(here)
	base.remove(mine)
	stand.call(there)
	_check("houses: a roof taken down while hidden is no trouble", not seen.call(other) and seen.call(gable))
	# the shapes behind them
	var out3: StandOut3D = StandOut3D.new()
	root.add_child(out3)
	out3.setup(world, player)
	out3.houses = view
	out3.set_process(false)
	var parts: Callable = func() -> int:
		return player.get_node("Visual").find_children("*", "MeshInstance3D", true, false).filter(func(n: Node) -> bool: return (n as MeshInstance3D).material_overlay == out3.behind_hero).size()
	view.near = true
	out3._through()
	var on: int = parts.call()
	var red: bool = StandOut3D.edge().next_pass == out3.behind_foe
	view.near = false
	out3._through()
	_check("houses: he and his foes show through them, only while one is near", on > 0 and red and parts.call() == 0 and StandOut3D.edge().next_pass == null, "%d parts" % on)
	for n: Node in [out3, view, base, player]:
		n.queue_free()
	await _ticks(2)


func _test_regrowth(world: ForestWorld) -> void:
	var player: Player3D = _add_player(world)
	var base: BaseBuilder = BaseBuilder.new()
	root.add_child(base)
	base.setup(world, player)
	var snap: BuildSnap = BuildSnap.new(base)
	var h: ForestHarvest = world.harvest
	var axe: WeaponDefinition = load("res://data/weapons/stone_axe.tres")
	var day: Array[float] = [10.0]
	h.today = func() -> float: return day[0]
	h.watcher = player
	var floor_def: BuildPieceDefinition = BuildPieceDefinition.by_id("floor_boards")
	var fits: Callable = func(p: Vector2) -> Dictionary:
		return snap.fit(floor_def, Vector3(p.x, world.height_at(p.x, p.y), p.y), [], {}, 0, Vector3(p.x, 0, p.y))
	var fell: Callable = func(t: Dictionary) -> void:
		while t["alive"]:
			h.hit(t, axe, (t["pos"] as Vector2) + Vector2(2, 0))
	# Two trees of the wood, apart, each the only thing in the way of a floor.
	var trees: Array[Dictionary] = []
	for t: Dictionary in h.targets:
		var p: Vector2 = t["pos"]
		if trees.size() == 2:
			break
		if not t["alive"] or (t["def"] as HarvestableDefinition).id != "forest_tree" or p.x > ForestTerrain.WIDE - 20.0 or p.distance_to(ForestTerrain.CLEARING_C) < 60.0 \
				or (not trees.is_empty() and p.distance_to(trees[0]["pos"]) < 60.0):
			continue
		var c: Vector2 = BaseBuilder.block_middle(BaseBuilder.block_of(p))
		player.global_position = Vector3(p.x, world.height_at(p.x, p.y), p.y + 3.0)
		world.colliders.set_radius(t["obstacle"], 0.0)
		await _ticks(3)
		var free: bool = fits.call(c)["ok"]
		world.colliders.set_radius(t["obstacle"], t["radius"])
		await _ticks(3)
		if free and fits.call(c)["why"] == "Something is in the way":
			trees.append(t)
	_check("stumps: two trees to try it on", trees.size() == 2)
	var tree: Dictionary = trees[0]
	var at: Vector2 = tree["pos"]
	var cell: Vector2 = BaseBuilder.block_middle(BaseBuilder.block_of(at))
	player.global_position = Vector3(at.x, world.height_at(at.x, at.y), at.y + 3.0)
	fell.call(tree)
	await _ticks(100)
	var stump: Dictionary = h.find_target(at + Vector2(1.2, 0), Vector2.LEFT, 1.5, 120.0)
	_check("stumps: a felled tree leaves one that the axe finds", stump.get("tree", "") == ForestHarvest.key_of(tree) and is_instance_valid(stump["node"]))
	_check("stumps: nothing can be built over it, and it says why", fits.call(cell)["why"] == "Dig out the stump first", fits.call(cell)["why"])
	var wood: Array[int] = [0]
	var count: Callable = func(t: Dictionary, item: ItemDefinition, n: int) -> void: wood[0] += n if t.has("tree") and item.id == "wood" else 0
	h.harvested.connect(count)
	fell.call(stump)
	h.harvested.disconnect(count)
	await _ticks(40)
	_check("stumps: worked out it gives wood and is gone", wood[0] in [1, 2] and not is_instance_valid(stump["node"]) and not h.taken.has(ForestHarvest.key_of(stump)), str(wood[0]))
	_check("stumps: then the ground is free to build on", fits.call(cell)["ok"], fits.call(cell)["why"])
	var other: Dictionary = trees[1]
	fell.call(other)
	await _ticks(100)
	# the same after loading
	var state: Dictionary = JSON.parse_string(JSON.stringify(h.save_state()))
	var loaded: Dictionary = state["felled"]
	_check("stumps: the save knows when each fell and which stump is out", loaded[ForestHarvest.key_of(tree)][1] == true and loaded[ForestHarvest.key_of(other)][1] == false
		and is_equal_approx(loaded[ForestHarvest.key_of(other)][0], 10.0))
	for t: Dictionary in trees:
		h._grow(ForestHarvest.key_of(t))
	await _ticks(3)
	_check("regrowth: trunk, crown and health are back", tree["alive"] and other["alive"] and int(tree["health"]) == (tree["def"] as HarvestableDefinition).max_health
		and world.colliders.radii[tree["obstacle"]] == float(tree["radius"]) and fits.call(cell)["why"] == "Something is in the way"
		and world.scatter.instance(tree["name"], tree["chunk"], tree["index"]).basis.get_scale().x > 0.5)
	state["lying"] = []
	h.load_state(state)
	await _ticks(3)
	_check("stumps: loading brings back one stump and leaves the other place free", not tree["alive"] and not tree.has("stump") and other.has("stump")
		and world.colliders.radii[tree["obstacle"]] == 0.0 and world.colliders.radii[other["obstacle"]] > 0.0 and fits.call(cell)["ok"])
	# two days
	var far: Vector3 = Vector3(at.x + 200.0, 0, at.y)
	player.global_position = far
	day[0] = 11.9
	h.regrow()
	_check("regrowth: not before two days are over", not tree["alive"] and not other["alive"])
	var second: Vector2 = other["pos"]
	var hut: Dictionary = base.add(floor_def, Vector3(second.x + 3.0, world.height_at(second.x, second.y), second.y), BaseBuilder.GRID_YAW, "test")
	day[0] = 12.1
	player.global_position = Vector3(at.x + 10.0, 0, at.y)
	h.regrow()
	_check("regrowth: not before his eyes", not tree["alive"])
	player.global_position = far
	h.regrow()
	_check("regrowth: out of sight the tree is back", tree["alive"] and not h.taken.has(ForestHarvest.key_of(tree)))
	base.remove(hut)
	day[0] = 30.0
	h.regrow()
	_check("regrowth: where something was built, never", not other["alive"] and h.felled[ForestHarvest.key_of(other)]["day"] == ForestHarvest.NEVER)
	# a journey from before this was written down
	h._grow(ForestHarvest.key_of(other))
	h.load_state({"taken": [ForestHarvest.key_of(other)], "lying": []})
	h.regrow()
	_check("regrowth: an older journey's trees count from now", not other["alive"] and h.felled[ForestHarvest.key_of(other)]["day"] == 30.0 and other.has("stump"))
	h._grow(ForestHarvest.key_of(other))
	var logs: int = h.targets.filter(func(t: Dictionary) -> bool: return t["alive"] and not t.has("tree") and (t["def"] as HarvestableDefinition).kind == "stump").size()
	_check("old stumps and fallen logs of the wood can be cleared too", logs > 50, str(logs))
	h.today = Callable()
	h.watcher = null
	world.base = null
	base.queue_free()
	player.queue_free()
	await physics_frame


func _ticks(count: int) -> void:
	for i: int in count:
		await physics_frame


func _test_combat(world: ForestWorld) -> void:
	for d: Node in get_nodes_in_group(ResourceDrop3D.GROUP):
		d.queue_free()
	var router: InputRouter = InputRouter.new()
	var scripted: ScriptedInputProvider = ScriptedInputProvider.new()
	router.add_child(scripted)
	root.add_child(router)
	var player: Player3D = PLAYER_SCENE.instantiate() as Player3D
	player.input_provider = router
	player.world = world
	root.add_child(player)
	var sp: Vector3 = world.spawn_point()
	player.global_position = sp
	await physics_frame
	_check("the player has 20 health", player.health.current == 20 and player.health.max_health == 20)
	var warrior_def: EnemyDefinition = load("res://data/enemies/forest_goblin.tres")
	var shaman_def: EnemyDefinition = load("res://data/enemies/goblin_mage.tres")
	# A goblin warrior notices the player, runs up and hits.
	var w: Enemy3D = _spawn_enemy(world, warrior_def, player, sp + Vector3(7.0, 0.0, 0.0))
	await physics_frame
	_check("the goblin model and its animations load", w.find_child("AnimationPlayer", true, false) != null
		and (w.find_child("AnimationPlayer", true, false) as AnimationPlayer).has_animation("attack"))
	var t: int = 0
	while player.health.current == 20 and t < 600:
		await physics_frame
		t += 1
	_check("the warrior chases and hits the player", player.health.current == 20 - warrior_def.attack_damage_3d,
		"hp %d after %.1f s" % [player.health.current, t / 60.0])
	# The sword cuts it down; it drops coins.
	var coins: Array[int] = [0]
	w.died.connect(func(_e: Enemy3D) -> void: coins[0] = -1)
	var swings: int = 0
	while not w.is_dead() and swings < 10:
		scripted.press(InputProvider.ATTACK)
		swings += 1
		for i: int in 36:
			await physics_frame
	_check("the sword kills a warrior in 3 blows", w.is_dead() and swings == 3, "%d swings, hp %d" % [swings, w.health.current])
	for i: int in 50:
		await physics_frame
	var dropped: int = player.inventory.get_amount("coin")  # some fly straight in
	for d: Node in get_nodes_in_group(ResourceDrop3D.GROUP):
		if (d as ResourceDrop3D).item.id == "coin":
			dropped += (d as ResourceDrop3D).amount
	_check("a dead goblin drops coins", dropped >= warrior_def.loot_for("coin").min_amount and dropped <= warrior_def.loot_for("coin").max_amount, str(dropped))
	await _collect_all(player)
	_check("the coins go into the inventory", player.inventory.get_amount("coin") == dropped,
		"%d of %d" % [player.inventory.get_amount("coin"), dropped])
	_check("the dead goblin is no longer a target", Enemy3D.find_in_arc(self, Vector2(sp.x, sp.z), Vector2.ZERO, 30.0).is_empty())
	# A shaman keeps its distance and throws fireballs.
	player.global_position = sp
	player.health.reset()
	for i: int in 40:  # past the hit invulnerability
		await physics_frame
	var s: Enemy3D = _spawn_enemy(world, shaman_def, player, sp + Vector3(0.0, 0.0, -9.0))
	var booms: Array[int] = [0, 0]
	child_entered_tree_watch(booms)
	t = 0
	while player.health.current == 20 and t < 900:
		await physics_frame
		t += 1
	_check("the shaman casts a fireball", booms[0] > 0, "%d fireballs" % booms[0])
	_check("a fireball burns the player", player.health.current == 20 - shaman_def.attack_damage_3d,
		"hp %d after %.1f s" % [player.health.current, t / 60.0])
	var d2: float = Vector2(s.global_position.x, s.global_position.z).distance_to(Vector2(player.global_position.x, player.global_position.z))
	_check("the shaman fights from a distance", d2 >= shaman_def.keep_distance_3d - 1.0, "%.1f m" % d2)
	# Rush it: two cuts.
	swings = 0
	while not s.is_dead() and swings < 8:
		var sg: Vector2 = Vector2(s.global_position.x, s.global_position.z)
		var me: Vector2 = Vector2(player.global_position.x, player.global_position.z)
		var at: Vector2 = sg + sg.direction_to(me) * 1.1
		player.global_position = Vector3(at.x, world.height_at(at.x, at.y), at.y)
		scripted.press(InputProvider.ATTACK)
		swings += 1
		for i: int in 36:
			await physics_frame
	_check("the sword kills a shaman in 2 blows", s.is_dead() and swings == 2, "%d swings" % swings)
	# The storm wand: auto-targets the nearest goblin and throws lightning at it.
	player.global_position = sp
	player.health.reset()
	var far_w: Enemy3D = _spawn_enemy(world, warrior_def, player, sp + Vector3(-12.0, 0.0, 0.0))
	var near_w: Enemy3D = _spawn_enemy(world, warrior_def, player, sp + Vector3(9.0, 0.0, 0.0))
	await physics_frame
	await physics_frame
	_check("the sword marks no target", player.targeting.target == null and not near_w.is_targeted())
	scripted.press(InputProvider.hotbar_action(1))
	for i: int in 3:
		await physics_frame
	_check("2 selects the wand", player.tools.selected_item().id == "storm_wand" and player.held_tool() != null)
	_check("the wand marks the nearest goblin (outline, ring, health bar)", player.targeting.target == near_w
		and near_w.is_targeted() and not far_w.is_targeted() and (near_w.get_node("Marks/HealthBar") as Node3D).visible
		and (near_w.get_node("Marks/TargetRing") as Node3D).visible)
	var bolts: Array[int] = [0]
	player.gatherer.bolt_fired.connect(func(_b: LightningBolt3D) -> void: bolts[0] += 1)
	var hp0: int = near_w.health.current
	scripted.press(InputProvider.ATTACK)
	for i: int in 70:
		await physics_frame
	_check("a lightning bolt flies and hits the target", bolts[0] == 1 and near_w.health.current == hp0 - 3,
		"%d bolts, hp %d -> %d" % [bolts[0], hp0, near_w.health.current])
	var zaps: int = 1
	while not near_w.is_dead() and zaps < 8:
		scripted.press(InputProvider.ATTACK)
		zaps += 1
		for i: int in 45:
			await physics_frame
		player.health.reset()
	_check("the wand kills a warrior in 4 bolts", near_w.is_dead() and zaps == 4, "%d bolts" % zaps)
	for i: int in 3:
		await physics_frame
	_check("the dead one loses the mark, the next goblin is marked", not near_w.is_targeted()
		and player.targeting.target == far_w and far_w.is_targeted())
	scripted.press(InputProvider.hotbar_action(0))
	for i: int in 3:
		await physics_frame
	_check("back to the sword: the mark goes", player.targeting.target == null and not far_w.is_targeted())
	# Who stands out from the forest: whoever comes for the hero, and only as long as it does.
	var seen: Array = []
	for id: String in ["wolf", "deer", "wild_boar"]:
		var e: Enemy3D = _spawn_enemy(world, load("res://data/enemies/%s.tres" % id), player, sp + Vector3(0.0, 0.0, 40.0))
		e.set_physics_process(false)
		var mesh: MeshInstance3D = e.get_node("Visual").find_children("*", "MeshInstance3D", true, false)[0]
		var worn: Callable = func() -> bool: return mesh.material_overlay == StandOut3D.edge()
		var calm: bool = worn.call()
		e._set_state(Enemy3D.State.CHASE)
		var angry: bool = worn.call()
		e._set_state(Enemy3D.State.RETURN)
		seen.append([calm, angry, worn.call()])
		e.queue_free()
	_check("a red edge round a foe that comes for the hero, none before and after", seen.all(func(x: Array) -> bool: return x == [false, true, false]), str(seen))
	var foe: Enemy3D = _spawn_enemy(world, warrior_def, player, player.global_position + Vector3(0.0, 0.0, 9.0))  # near: farther away it would give up at once
	var no_bar: bool = not foe.marks.bar.visible
	foe._set_state(Enemy3D.State.CHASE)
	await physics_frame
	await physics_frame
	var bar_now: bool = foe.marks.bar.visible
	foe.set_targeted(true)
	_check("the bar comes when it has seen the hero; no name over a common foe, target or not", no_bar and bar_now and not foe.marks.bar.has_node("Name"), "%s %s, state %s" % [no_bar, bar_now, foe.state])
	foe.queue_free()
	far_w.queue_free()
	for d: Node in get_nodes_in_group(ResourceDrop3D.GROUP):
		d.queue_free()
	# Falling and getting up.
	player.health.reset()
	for i: int in 40:
		await physics_frame
	player.receive_hit(HitInfo.new(99, Vector2(sp.x + 1.0, sp.z), 0.0, null))
	_check("at 0 health the player falls", player.is_dead() and player.health.current == 0)
	scripted.set_move_vector(Vector2(1, 0))
	var before: Vector3 = player.global_position
	for i: int in 30:
		await physics_frame
	_check("a fallen player can't move", player.global_position.distance_to(before) < 0.3)
	scripted.set_move_vector(Vector2.ZERO)
	player.revive(sp)
	_check("revive restores full health", not player.is_dead() and player.health.current == 20)
	# Health comes back out of combat.
	player.health.apply_hit(HitInfo.new(5, Vector2.ZERO, 0.0, null))
	for i: int in int((player.regen_delay + player.regen_interval * 2.0 + 0.5) * 60.0):
		await physics_frame
	_check("health regenerates out of combat", player.health.current >= 17 and player.health.current < 20, str(player.health.current))
	# Camps.
	var camps: EnemyCamps3D = EnemyCamps3D.new()
	camps.members = [warrior_def, warrior_def, shaman_def]
	root.add_child(camps)
	camps.setup(world, player)
	var far: bool = true
	for c: Vector2 in camps.camps:
		far = far and c.distance_to(Vector2(sp.x, sp.z)) >= camps.min_spawn_distance
	var home: Vector2 = world.scatter.sites["homestead"]
	var across: bool = false
	for c: Vector2 in camps.camps:
		across = across or (world.terrain.pond_dist(c) < 2.2 and (c - ForestTerrain.POND_C).dot(ForestTerrain.POND_C - home) > 0.0)
	_check("a goblin camp across the pond from the homestead", across)
	var big: int = world.scatter.wild_sites.filter(func(s: Dictionary) -> bool: return s["band"] == WildSiteLayouts.GOBLINS and s.get("grown", false)).size()
	_check("goblin camps: 40+ camps away from the spawn, 3 goblins each, 6 in the grown ones", camps.camps.size() >= 40 and far and big >= 8
		and camps.enemies().size() == (camps.camps.size() + big) * 3, "%d camps (%d grown), %d goblins" % [camps.camps.size(), big, camps.enemies().size()])
	var in_mine: Array = []
	for mid: String in ["copper_mine", "iron_mine", "coal_mine"]:
		var mc: Vector2 = WorldPlaces.centre(mid)
		var reach: float = float(WorldPlaces.PLACES[mid]["radius"]) + 2.0
		for c: Vector2 in camps.camps:
			if c.distance_to(mc) < reach:
				in_mine.append("camp in " + mid)
		for site: Dictionary in world.scatter.wild_sites:
			if (site["at"] as Vector2).distance_to(mc) < reach + float(site["radius"]):
				in_mine.append("%s in %s" % [site["id"], mid])
	_check("the mines stand on free ground: no goblin camp or small find in them", in_mine.is_empty(), str(in_mine))
	var ruins: Vector2 = world.scatter.sites["ruins"]
	var at_ruins: int = camps.enemies().filter(func(e: Enemy3D) -> bool: return Vector2(e.global_position.x, e.global_position.z).distance_to(ruins) < 16.0).size()
	_check("the Plateau Ruins hold three bands", at_ruins >= 9, "%d goblins at the ruins" % at_ruins)
	await physics_frame
	var calm: bool = true
	for e: Enemy3D in camps.enemies():
		calm = calm and not e.is_hostile()
	_check("camp goblins leave a player at the spawn alone", calm)
	camps.queue_free()
	player.queue_free()
	router.queue_free()


## The encampment's bands and their chieftain.
func _test_stronghold(world: ForestWorld) -> void:
	var router: InputRouter = InputRouter.new()
	root.add_child(router)
	var player: Player3D = PLAYER_SCENE.instantiate() as Player3D
	player.input_provider = router
	player.world = world
	root.add_child(player)
	player.global_position = world.spawn_point()
	var camps: EnemyCamps3D = EnemyCamps3D.new()
	var gw: EnemyDefinition = load("res://data/enemies/forest_goblin.tres")
	var gs: EnemyDefinition = load("res://data/enemies/goblin_mage.tres")
	var chief_def: EnemyDefinition = load("res://data/enemies/goblin_chief.tres")
	camps.members = [gw, gw, gs]
	camps.stronghold_members = [gw, gw, gw, gs]
	camps.stronghold_elites = [chief_def, load("res://data/enemies/goblin_shaman.tres")]
	root.add_child(camps)
	camps.setup(world, player)
	var in_hold: int = 0
	var chief: Enemy3D = null
	for e: Enemy3D in camps.enemies():
		if camps.stronghold_camps.has(e.camp):
			in_hold += 1
			var p: Vector2 = Vector2(e.global_position.x, e.global_position.z)
			if p.distance_to(ForestTerrain.ENCAMP_C) > ForestTerrain.encamp_wall(p):
				in_hold -= 100
		if e.definition == chief_def:
			chief = e
	_check("encampment: 12 bands, 50 goblins inside the palisade", camps.stronghold_camps.size() == 12 and in_hold == 50, str(in_hold))
	_check("woodland camps spread over the bigger world", camps.camps.size() - camps.stronghold_camps.size() >= 22,
		str(camps.camps.size() - camps.stronghold_camps.size()))
	_check("the chieftain guards the encampment fire", chief != null and camps.stronghold_camps.has(chief.camp)
		and Vector2(chief.global_position.x, chief.global_position.z).distance_to(world.scatter.sites["encampment_fire"]) < 8.0)
	if chief != null:
		var model: Node3D = chief.get_node("Visual").get_child(0)
		_check("the chieftain is a big goblin", is_equal_approx(model.scale.x, 1.4) and chief.health.current == chief_def.max_health_3d)
		var before: Vector3 = chief.global_position
		chief.receive_hit(HitInfo.new(1, Vector2(before.x - 1.0, before.z), 4.0, null))
		for i: int in 10:
			await physics_frame
		var moved: float = Vector2(chief.global_position.x - before.x, chief.global_position.z - before.z).length()
		_check("the chieftain shrugs off most knockback", moved < 0.9, "%.2f m" % moved)
	camps.queue_free()
	player.queue_free()
	router.queue_free()
	await process_frame


## Minimap, full map (M) and the map data they draw from.
func _test_maps(world: ForestWorld) -> void:
	var data: ForestMapData = world.map_data()
	var canopy: Image = data.canopy.get_image()
	var crowns: int = 0
	var roofs: int = 0
	for y: int in range(0, canopy.get_height(), 4):
		for x: int in range(0, canopy.get_width(), 4):
			var px: Color = canopy.get_pixel(x, y)
			crowns += 1 if px.r > 0.5 else 0
			roofs += 1 if px.g > 0.5 else 0
	_check("map: canopy has tree crowns and buildings", crowns > 300 and roofs > 3, "%d crowns, %d roofs" % [crowns, roofs])
	var ec: Vector2 = ForestTerrain.ENCAMP_C
	_check("map: place names", world.place_name(ec.x, ec.y) == "Goblin Encampment"
		and world.place_name(ForestTerrain.POND_C.x, ForestTerrain.POND_C.y) == "Still Pond"
		and world.place_name(ForestTerrain.MEADOWS[0].x, ForestTerrain.MEADOWS[0].y) == "Meadow")
	var router: InputRouter = InputRouter.new()
	root.add_child(router)
	var player: Player3D = PLAYER_SCENE.instantiate() as Player3D
	player.input_provider = router
	player.world = world
	root.add_child(player)
	player.global_position = Vector3(ec.x, world.height_at(ec.x, ec.y), ec.y)
	var hud: CanvasLayer = CanvasLayer.new()
	root.add_child(hud)
	var mini: Minimap = Minimap.new()
	hud.add_child(mini)
	mini.setup(world, player, null)
	for i: int in 40:
		await process_frame
	_check("minimap follows the player", mini.view.view_center.distance_to(ec) < 0.5)
	_check("minimap names the place", mini.place_text() == "Goblin Encampment", mini.place_text())
	var v: MapView = mini.view
	var wp: Vector2 = ec + Vector2(7, -3)
	_check("map view: world <-> screen", v.local_to_world(v.world_to_local(wp)).distance_to(wp) < 0.01
		and v.world_to_local(ec).distance_to(v.size * 0.5) < 0.5)
	var wm: WorldMap = WorldMap.new()
	root.add_child(wm)
	wm.setup(world, player, null)
	wm.set_open(true)
	var whole: bool = wm.view.view_size == WorldMap.MOST
	wm.zoom_by(0.4)
	var chosen: float = wm.view.view_size
	wm.set_open(false)
	wm.show_at(Vector2(100, 100))  # the journal's look does not change what he chose
	wm.set_open(false)
	wm.set_open(true)
	var again: bool = is_equal_approx(wm.view.view_size, chosen)
	wm.set_open(false)
	var wm2: WorldMap = WorldMap.new()
	root.add_child(wm2)
	wm2.setup(world, player, null)
	wm2.load_state(JSON.parse_string(JSON.stringify(wm.save_state())))
	_check("the map opens as near as he last had it, also after loading", whole and again and is_equal_approx(wm2.kept_size, chosen), "%.0f m" % chosen)
	wm2.queue_free()
	wm.kept_size = WorldMap.MOST
	_check("M is bound to the map", InputMap.has_action(WorldMap.ACTION))
	var key: InputEventKey = InputEventKey.new()
	key.physical_keycode = KEY_M
	key.pressed = true
	_check("the M key toggles the map", key.is_action_pressed(WorldMap.ACTION))
	wm.toggle()
	await process_frame
	_check("map open: game paused, whole world shown", wm.is_open and paused and is_equal_approx(wm.view.view_size, WorldMap.MOST))
	wm.toggle()
	await process_frame
	_check("map closed: game runs again", not wm.is_open and not paused)
	wm.queue_free()
	hud.queue_free()
	player.queue_free()
	router.queue_free()
	await process_frame


func child_entered_tree_watch(booms: Array[int]) -> void:
	root.child_entered_tree.connect(func(n: Node) -> void:
		if n is Fireball3D:
			booms[0] += 1)


func _spawn_enemy(world: ForestWorld, def: EnemyDefinition, player: Player3D, at: Vector3) -> Enemy3D:
	var e: Enemy3D = ENEMY_SCENE.instantiate() as Enemy3D
	e.definition = def
	e.world = world
	e.target = player
	root.add_child(e)
	e.global_position = Vector3(at.x, world.height_at(at.x, at.z), at.z)
	e.home = e.global_position
	return e


## A living target of this kind with walkable ground beside it (near the spawn first).
func _reachable(world: ForestWorld, kind: String) -> Dictionary:
	var sp: Vector3 = world.spawn_point()
	var best: Dictionary = {}
	var bd: float = INF
	for t: Dictionary in world.harvest.targets:
		if not t["alive"] or (t["def"] as HarvestableDefinition).kind != kind:
			continue
		var p: Vector2 = t["pos"]
		var d: float = p.distance_to(Vector2(sp.x, sp.z))
		if d < bd and world.is_walkable(p.x + float(t["radius"]) + 1.0, p.y) and _open_stand(world, t):
			best = t
			bd = d
	return best


## Nothing but the target itself where _work() stands.
func _open_stand(world: ForestWorld, t: Dictionary) -> bool:
	var at: Vector2 = (t["pos"] as Vector2) + Vector2(float(t["radius"]) + 0.9, 0.0)
	for i: int in world.scatter.obstacles.size():
		var o: Vector3 = world.scatter.obstacles[i]
		if i != int(t["obstacle"]) and Vector2(o.x, o.y).distance_to(at) < o.z + 0.9:
			return false
	return true


## Stands beside the target and swings until it is gone. Returns the swings used.
func _work(world: ForestWorld, player: Player3D, scripted: ScriptedInputProvider, t: Dictionary) -> int:
	var p: Vector2 = t["pos"]
	var x: float = p.x + float(t["radius"]) + 0.9
	player.global_position = Vector3(x, world.height_at(x, p.y), p.y)
	var swings: int = 0
	while t["alive"] and swings < 12:
		scripted.press(InputProvider.ATTACK)
		swings += 1
		for i: int in 60:
			await physics_frame
			if i == 22 and swings == 1:
				var to: Vector2 = (p - Vector2(player.global_position.x, player.global_position.z)).normalized()
				_faced[0] = player.facing().dot(to)
	return swings


## Walks the player onto every drop lying around.
func _collect_all(player: Player3D) -> void:
	for k: int in 3:
		for d: Node in get_nodes_in_group(ResourceDrop3D.GROUP):
			if not is_instance_valid(d) or d.is_queued_for_deletion():
				continue
			var drop: Node3D = d as Node3D
			player.global_position = Vector3(drop.global_position.x, drop.global_position.y, drop.global_position.z)
			for i: int in 40:
				await physics_frame


## Plants and loose things are picked by hand with the interact action.
func _test_foraging(world: ForestWorld) -> void:
	var router: InputRouter = InputRouter.new()
	var scripted: ScriptedInputProvider = ScriptedInputProvider.new()
	router.add_child(scripted)
	root.add_child(router)
	var player: Player3D = PLAYER_SCENE.instantiate() as Player3D
	player.input_provider = router
	player.world = world
	root.add_child(player)
	var kinds: Dictionary = {}
	var plant: Dictionary = {}
	for t: Dictionary in world.harvest.targets:
		var def: HarvestableDefinition = t["def"]
		kinds[def.id] = int(kinds.get(def.id, 0)) + 1
		if plant.is_empty() and def.kind == "plant" and t["alive"] and world.is_walkable((t["pos"] as Vector2).x, (t["pos"] as Vector2).y + 0.5):
			plant = t
	var ores: int = 0
	var plants: int = 0
	for id: String in kinds:
		if not ResourceLoader.exists("res://data/harvestables/%s.tres" % id):  # the Gloamfields' own (_test_gloamfields)
			continue
		var def: HarvestableDefinition = load("res://data/harvestables/%s.tres" % id)
		ores += 1 if id.begins_with("ore_") else 0
		plants += 1 if def.kind == "plant" else 0
	_check("all 7 ores and 16 plants (with the fibre and dry tussocks) grow in the world", ores == 7 and plants == 16, "%d ores, %d plants" % [ores, plants])
	var at: Vector2 = plant["pos"]
	_check("tools don't see plants", world.harvest.find_target(at, Vector2.ZERO, 0.3).get("name", "") != plant["name"])
	player.global_position = Vector3(at.x, world.height_at(at.x, at.y + 0.5), at.y + 0.5)
	var forager: Forager3D = player.get_node("Forager")
	var got: Array[Dictionary] = []
	forager.picked.connect(func(t: Dictionary) -> void: got.append(t))
	for i: int in 5:
		await physics_frame
	_check("a plant at the feet is offered", not forager.offer.is_empty())
	scripted.press(InputProvider.INTERACT)
	for i: int in 60:
		await physics_frame
	_check("interact picks it", got.size() == 1 and not got[0]["alive"])
	if not got.is_empty():
		var item: ItemDefinition = (got[0]["def"] as HarvestableDefinition).drop_item
		await _collect_all(player)
		_check("and it lands in the inventory", player.inventory.get_amount(item.id) >= 1, item.id)
	_check("E is bound to interact", InputMap.has_action(InputProvider.INTERACT))
	player.queue_free()
	router.queue_free()
	await physics_frame


## Every enemy: model with the clips it uses, sane numbers, loot of real items.
func _add_player(world: ForestWorld) -> Player3D:
	var player: Player3D = PLAYER_SCENE.instantiate() as Player3D
	player.input_provider = ScriptedInputProvider.new()
	player.add_child(player.input_provider)
	player.world = world
	root.add_child(player)
	player.global_position = world.spawn_point()
	return player


func _slot_of(inventory: Inventory, id: String) -> int:
	for i: int in inventory.all_size():
		if inventory.get_slot(i) != null and inventory.get_slot(i).item.id == id:
			return i
	return -1


func _item(id: String) -> ItemDefinition:
	return load("res://data/items/%s.tres" % id) as ItemDefinition


## Every item, moving and sorting, wearing and taking off, the action bar, eating.
func _test_backpack(world: ForestWorld) -> void:
	var bad: PackedStringArray = []
	for file: String in ResourceLoader.list_directory("res://data/items"):
		var it: ItemDefinition = load("res://data/items/" + file) as ItemDefinition
		if it == null or it.icon == null or it.id + ".tres" != file or ResourceDrop3D.mesh_from(it.model_3d) == null and it.weapon == null and it.model_3d.begins_with("res"):
			bad.append(file)
		elif it.equipment != null and (it.max_stack != 1 or it.equipment.bonus.is_empty()):
			bad.append(file + " worn")
		elif it.equipment != null:
			for stat: StringName in it.equipment.bonus:
				if not Stats.LINES.has(stat):
					bad.append("%s: %s" % [file, stat])
	_check("every item has its icon, model and known bonuses", bad.is_empty(), ", ".join(bad))
	var player: Player3D = _add_player(world)
	var inv: Inventory = player.inventory
	await process_frame
	inv.add(_item("wood"), 30)
	var at: int = _slot_of(inv, "wood")
	inv.split(at)
	_check("half a stack goes to a free slot", inv.get_slot(at).amount == 15 and inv.get_amount("wood") == 30)
	inv.move(at, 50)
	_check("a stack moves to another slot", inv.get_slot(at) == null and inv.get_slot(50).amount == 15)
	var first: String = inv.get_slot(0).item.id
	inv.move(0, 50)
	_check("two different things trade places", inv.get_slot(0).item.id == "wood" and inv.get_slot(50).item.id == first)
	inv.sort()
	_check("sorting joins stacks, things to wear before wood", inv.get_slot(0).item.category == "equipment" and inv.get_slot(_slot_of(inv, "wood")).amount == 30)
	var skeleton: Skeleton3D = player.find_child("Skeleton3D", true, false) as Skeleton3D
	var speed: float = player.speed()
	for id: String in LIGHT_RARE:
		inv.add(_item(id))
	for id: String in LIGHT_RARE + ["wooden_shield"]:
		player.equipment.equip_from(_slot_of(inv, id))
	_check("worn armour leaves the backpack and shows on the hero", not inv.has("shadow_scout_hood") and skeleton.has_node("shadow_scout_hood")
		and skeleton.has_node("Shield") and not (skeleton.get_node("Boots") as MeshInstance3D).visible and not (skeleton.get_node("Hands") as MeshInstance3D).visible)
	_check("a full set gives its bonus", is_equal_approx(player.speed(), speed * 1.14) and player.stats.total(Stats.CRIT) > 0.12, "%.2f m/s" % player.speed())
	_check("the tunic raises the maximum health", player.health.max_health == 21 and player.health.current == 21)
	_check("a hood is no shield", not player.equipment.equip_from(_slot_of(inv, "hunters_pendant"), "head"))
	seed(7)
	var lost: int = 0
	for k: int in 40:
		player._invulnerable_left = 0.0
		player.health.reset()
		player.receive_hit(HitInfo.new(10))
		lost += player.health.max_health - player.health.current
	var want: float = 400.0 * (1.0 - player.stats.damage_reduction())
	_check("armour softens blows", absf(lost - want) < 25.0, "%d of 400, expected %.0f" % [lost, want])
	inv.add(_item("guardian_iron_helm"))
	var helmet: int = _slot_of(inv, "guardian_iron_helm")
	player.equipment.equip_from(helmet)
	_check("another helmet swaps with the hood", inv.get_slot(helmet).item.id == "shadow_scout_hood" and player.equipment.get_item("head").id == "guardian_iron_helm")
	for slot: String in Equipment.SLOTS:
		player.equipment.unequip(slot)
	_check("undressed he is as before", is_equal_approx(player.speed(), speed) and player.health.max_health == 20 and not skeleton.has_node("Shield"))
	var belt: ToolBelt = player.tools
	_check("the action bar has ten keys", belt.slots.size() == 10 and InputProvider.HOTBAR_SLOTS == 10)
	inv.add(_item("iron_sword"))
	_check("a new weapon takes a free key", belt.slots[6] == _item("iron_sword"))
	belt.bind(0, _item("iron_sword"))
	_check("things trade keys, the hand keeps its weapon", belt.slots[0].id == "iron_sword" and belt.slots[6].id == "short_sword" and belt.selected_item().id == "short_sword")
	player.gatherer.use_slot(0)
	_check("a key takes the new weapon in hand", belt.selected_item().id == "iron_sword" and player.held_tool() != null)
	belt.bind(0, null)
	_check("a cleared key: the sword lies in the backpack, the hand takes the next weapon", belt.slots[0] == null and not inv.is_on_bar(inv.slot_of("iron_sword"))
		and belt.selected_item() != null and belt.selected_item().id != "iron_sword", str(belt.selected))
	_bar_places(player)
	var berries: int = inv.get_amount("wild_berry")
	player.health.reset()
	player.gatherer.use_slot(4)
	_check("he does not eat when he is well", inv.get_amount("wild_berry") == berries)
	player.health.apply_hit(HitInfo.new(6))
	player.gatherer.use_slot(4)
	_check("berries on a key heal", inv.get_amount("wild_berry") == berries - 1 and player.health.current == 16)
	player.queue_free()
	await process_frame


## Experience, levels and all the talents: the tree makes sense and every one does something.
func _test_progress(world: ForestWorld) -> void:
	var player: Player3D = _add_player(world)
	await process_frame
	var p: Progression = player.progression
	var tree: TalentTree = player.talents
	_check("the great circle: 202 talents, six paths, three bridges and the middle", tree.talents.size() == 202 and tree.paths.size() == 10
		and tree.paths.filter(func(x: TalentPath) -> bool: return x.is_bridge()).size() == 3)
	var bad: PackedStringArray = []
	var code: String = ""
	for folder: String in ["player", "combat", "enemies", "progression", "items", "main", "ui", "skills"]:
		for file: String in DirAccess.get_files_at("res://scripts/" + folder):
			if file.ends_with(".gd") and file != "stats.gd":
				code += FileAccess.get_file_as_string("res://scripts/%s/%s" % [folder, file])
	var names: Dictionary = (load("res://scripts/progression/stats.gd") as Script).get_script_constant_map()
	for t: TalentDefinition in tree.talents:
		if t.kind >= TalentDefinition.Kind.PASSIVE and t.icon == null:
			bad.append("%s: picture" % t.id)
		if t.bonus.is_empty() != (t.sleeps or t.id == TalentTree.START or SkillDefinition.of(t.id) != null) or (t.kind == TalentDefinition.Kind.SKILL and not t.sleeps and SkillDefinition.of(t.id) == null):
			bad.append("%s: does nothing" % t.id)
		for id: String in t.links:
			if tree.get_talent(id) == null or not tree.get_talent(id).links.has(t.id):
				bad.append("%s: link to %s" % [t.id, id])
		for o: TalentDefinition in tree.talents:
			if o != t and o.at.distance_to(t.at) < TalentBoard.RADIUS[o.kind] + TalentBoard.RADIUS[t.kind]:
				bad.append("%s over %s" % [t.id, o.id])
		for stat: StringName in t.bonus:
			if not Stats.LINES.has(stat):
				bad.append("%s: %s" % [t.id, stat])
			elif not code.contains("Stats." + str(names.find_key(stat))):
				bad.append("%s: nobody asks for %s" % [t.id, stat])
	_check("talents have pictures, room, links both ways and bonuses that the game uses", bad.is_empty(), ", ".join(bad.slice(0, 8)))
	var ups: Array[int] = [0]
	p.level_up.connect(func(_l: int) -> void: ups[0] += 1)
	p.gain(p.needed() + 5)
	_check("enough experience makes a level and two points", p.level == 2 and ups[0] == 1 and p.points == 4 and p.experience == 5 and player.health.max_health == 21)
	_check("levels grow steeper: 100, 285, 520, 800 experience", p.needed_at(1) == 100 and p.needed_at(2) == 285 and p.needed_at(3) == 520 and p.needed_at(4) == 800,
		"%d %d %d %d" % [p.needed_at(1), p.needed_at(2), p.needed_at(3), p.needed_at(4)])
	_check("the way starts in the middle", not tree.learn("oathless_fury") and not tree.learn("heavy_hand") and tree.is_open(tree.get_talent("hardy")) and not tree.is_open(tree.get_talent("berserker_01")))
	_check("a sleeping talent can't be learned, the way leads through it", not tree.can_learn(tree.get_talent("call_the_wolf")) and not tree.way_to("split_shot").has("call_the_wolf"))
	var way: PackedStringArray = tree.way_to("heavy_hand")
	p.refund(20)
	for id: String in way:
		tree.learn(id)
	_check("the cheapest way leads there", tree.rank("heavy_hand") == 1 and way.size() == 5 and tree.spent() == way.size(), ", ".join(way))
	_check("what others hang on can't be taken back, the end can", not tree.forget(way[1]) and tree.forget("heavy_hand") and tree.rank("heavy_hand") == 0)
	tree.load_state({"heavy_hand": 3, "fleet_foot": 2})
	_check("talents of the tree before come back as points", tree.spent() == 0 and p.points == 4 + 20 - 4 + 5)
	var old: Dictionary = p.save_state()
	p.load_state({"level": 7, "experience": 3, "points": 2})
	_check("a journey from when a level gave one point gets the rest", p.points == 2 + 7)
	p.load_state(old)
	_check("... and only once", p.points == int(old["points"]))
	tree.load_state({"ring": {"hardy": 1, "unseen": 1}})
	_check("what hangs on nothing comes back as points", tree.spent() == 1 and tree.rank("unseen") == 0)
	tree.reset()
	p.points = 4
	p.refund(400)
	var points: int = p.points
	for pass_: int in 24:  # take whatever opens until nothing is left
		for t: TalentDefinition in tree.talents:
			while tree.learn(t.id):
				pass
	var full: int = 0
	for t: TalentDefinition in tree.talents:
		full += t.max_rank if not t.sleeps and t.id != TalentTree.START else 0
	_check("with enough points every talent can be learned", tree.spent() == full and p.points == points - full, "%d of %d" % [tree.spent(), full])
	_check("talents reach the numbers", is_equal_approx(player.stats.total(Stats.MELEE), 0.24) and player.stats.total(Stats.STRENGTH) >= 18.0
		and player.health.max_health == 21 + 18 + roundi(player.stats.total(Stats.VITALITY)) * 2, "%d health" % player.health.max_health)
	player.health.reset()
	for k: int in 60:  # some blows are dodged
		player._invulnerable_left = 0.0
		player.receive_hit(HitInfo.new(1000))
		if player._wind_rest > 0.0:
			break
	_check("the second wind saves him once", not player.is_dead() and player.health.current >= 15, str(player.health.current))
	tree.reset()
	player.health.reset()
	await _test_prowess(world, player)
	var world_player: Vector2 = Vector2(player.global_position.x, player.global_position.z)
	var goblin: EnemyDefinition = load("res://data/enemies/forest_goblin.tres")
	var a: Enemy3D = _spawn_enemy(world, goblin, player, world.spawn_point() + Vector3(4, 0, 0))
	var b: Enemy3D = _spawn_enemy(world, goblin, player, world.spawn_point() + Vector3(6, 0, 1))
	await physics_frame
	player.gatherer._weapon = _item("storm_wand").weapon
	player.targeting.target = a
	player.stats.set_bonus(&"test", {Stats.CHAIN: 0.6})
	var hp: int = b.health.current
	player.gatherer._fire_bolt()
	for k: int in 60:
		await physics_frame
	_check("forked lightning reaches the second goblin", b.health.current < hp and world_player != Vector2.INF, "hp %d" % b.health.current)
	player.stats.set_bonus(&"test", {})
	_check("all points can be taken back", tree.spent() == 0 and p.points == points and is_zero_approx(player.stats.total(Stats.MELEE)))
	var rewards: ExperienceRewards = ExperienceRewards.new()
	root.add_child(rewards)
	var none: Array[EnemyBands3D] = []
	rewards.setup(world, player, none)
	var found: PackedStringArray = []
	rewards.discovered.connect(func(place: String) -> void: found.append(place))
	var den: Vector2 = WorldPlaces.centre("wolf_territory")
	for k: int in 2:
		player.global_position = Vector3(den.x, world.height_at(den.x, den.y), den.y)
		for i: int in 40:
			await physics_frame
		player.global_position = world.spawn_point()
		for i: int in 40:
			await physics_frame
	_check("a place is discovered once", found == PackedStringArray(["Wolf Territory"]), ", ".join(found))
	for n: Node in [a, b, rewards, player]:
		n.queue_free()
	await process_frame


## The chests of the world: where they stand, what is in them, opening, guards, filling up again.
func _test_treasure(world: ForestWorld) -> void:
	var player: Player3D = _add_player(world)
	var chests: WorldChests3D = WorldChests3D.new()
	root.add_child(chests)
	chests.setup(world, player)
	await physics_frame
	var count: Dictionary = {}
	var bad: PackedStringArray = []
	for c: TreasureChest3D in chests.chests:
		count[c.definition.id] = int(count.get(c.definition.id, 0)) + 1
		var front: Vector3 = c.global_position + c.global_basis.z * (c.definition.half_size.y + 0.6)
		if not world.is_walkable(front.x, front.z) or c.global_basis.z.z < 0.7:
			bad.append("%s can't be reached" % c.name)
		for t: Dictionary in world.harvest.targets:
			if t["alive"] and (t["pos"] as Vector2).distance_to(c.ground()) < c.definition.half_size.x + float(t["radius"]) * 0.8:
				bad.append("%s stands in a %s" % [c.name, t["name"]])
	var at_sites: int = world.scatter.wild_sites.filter(func(s: Dictionary) -> bool: return s["chest"] != "" and s["at"].x < ForestTerrain.WIDE).size()
	var in_forest: int = chests.chests.filter(func(c: TreasureChest3D) -> bool: return c.ground().x < ForestTerrain.WIDE).size()
	var in_gloam: int = chests.chests.size() - in_forest
	_check("the Gloamfields have as many chests as the forest and more, the Reeve's only once", in_gloam > in_forest and count.get("reeve_chest", 0) == 1
		and ["farm_chest", "hexed_chest", "witch_chest", "kirk_chest"].all(func(id: String) -> bool: return count.get(id, 0) >= 20), "%d and %d" % [in_gloam, in_forest])
	var round_places: int = 0
	for id: String in world.scatter.outskirts:
		if GloamPlaces.is_ours(id):
			continue
		round_places += ceili((world.scatter.outskirts[id] as Array).size() / 2.0)
	_check("250+ chests of 4 kinds in the forest", in_forest == WorldChests3D.all_spots().size() + WorldChests3D.IN_THE_WOODS + at_sites + round_places and at_sites >= 80
		and in_forest >= 250
		and count.get("boss_chest", 0) == 1 and count.get("ancient_chest", 0) >= 3 and count.get("bandit_chest", 0) >= 5, "%s, %d at finds" % [count, at_sites])
	_check("all stand free and can be reached", bad.is_empty(), ", ".join(bad))
	bad.clear()
	for c: TreasureChest3D in chests.chests:
		var square: Vector2i = Vector2i(floori(c.ground().x / ForestScatter.CHUNK), floori(c.ground().y / ForestScatter.CHUNK))
		for name: String in world.scatter.plants:
			if name.begins_with("grass") or name.begins_with("foggrass"):
				for i: int in world.scatter.count_in(name, square):
					var tuft: Transform3D = world.scatter.instance(name, square, i)
					if Vector2(tuft.origin.x, tuft.origin.z).distance_to(c.ground()) < 0.6 and tuft.basis.get_scale().x > 0.01:
						bad.append("%s in %s" % [name, c.name])
	_check("no grass grows through a chest", bad.is_empty(), "%d, %s" % [bad.size(), ", ".join(bad.slice(0, 4))])
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 5
	bad.clear()
	var kinds: Dictionary[String, ChestDefinition] = ChestDefinition.load_all()
	for id: String in kinds:
		var def: ChestDefinition = kinds[id]
		var seen: Dictionary = {}
		for k: int in 400:
			var found: Dictionary[ItemDefinition, int] = def.roll(rng)
			var special: int = 0
			for item: ItemDefinition in found:
				seen[item.id] = true
				special += 1 if item.max_stack == 1 else 0
			if found.size() < 3 or special > def.treasure_count or (def.treasure_chance == 1.0 and special < def.treasure_count):
				bad.append("%s: %d finds, %d special" % [id, found.size(), special])
				break
		if seen.size() != def.loot.size() + def.treasures.size():
			bad.append("%s gave only %d kinds" % [id, seen.size()])
	_check("every chest gives what its table says", kinds.size() == 10 and bad.is_empty(), ", ".join(bad))
	var epics: int = 0
	for k: int in 60:
		var found: Dictionary[ItemDefinition, int] = kinds["wardens_chest"].roll(rng)
		var weapons: Array = found.keys().filter(func(item: ItemDefinition) -> bool: return item.weapon != null and item.rarity == 3)
		epics += 1 if weapons.size() == 1 else 0
	_check("the wardens' chest always holds one epic weapon", epics == 60, str(epics))
	var chest: TreasureChest3D = chests.chests[6]
	var at: Vector2 = chest.ground() + Vector2(0.0, chest.definition.half_size.y + 0.7)
	player.global_position = Vector3(at.x, world.height_at(at.x, at.y), at.y)
	var forager: Forager3D = player.get_node("Forager")
	var prompt: ForagePrompt = ForagePrompt.new()
	root.add_child(prompt)
	prompt.setup(forager)
	var scripted: ScriptedInputProvider = player.input_provider as ScriptedInputProvider
	var guard: Enemy3D = _spawn_enemy(world, load("res://data/enemies/forest_bandit.tres"), player, chest.global_position + Vector3(4, 0, 2))
	guard.process_mode = Node.PROCESS_MODE_DISABLED
	for i: int in 40:
		await physics_frame
	_check("a guarded chest says so and stays shut", forager.offer.get("guarded", false) and prompt.text().contains("guards") and not chest.open(), prompt.text())
	scripted.press(InputProvider.INTERACT)
	await physics_frame
	await physics_frame
	guard.free()
	for i: int in 5:
		await physics_frame
	_check("without guards it is offered", prompt.text() == "Open Bandit Chest" and not chest.is_open, prompt.text())
	var before: int = player.inventory.get_amount("coin")
	var rewards: ExperienceRewards = ExperienceRewards.new()
	root.add_child(rewards)
	var none: Array[EnemyBands3D] = []
	rewards.setup(world, player, none)
	chests.chest_opened.connect(rewards.on_chest_opened)
	scripted.press(InputProvider.INTERACT)
	for i: int in 90:
		await physics_frame
	var lid: Node3D = chest.find_child("Lid", true, false) as Node3D
	_check("interact opens it, for experience", chest.is_open and lid.rotation_degrees.x < -100.0 and player.progression.experience >= chest.definition.experience, "%.0f" % lid.rotation_degrees.x)
	await _collect_all(player)
	_check("the loot lands in the backpack", player.inventory.get_amount("coin") >= before + 18 and player.inventory.get_amount("leather") >= 1)
	_check("an empty one is offered no more", not forager.offer.has("chest"))
	_check("a chest he came near is on the map", chest.found and not chests.chests[0].found)
	chests._refill[chest] = 0.1
	for i: int in 40:
		await physics_frame
	var still_open: bool = chest.is_open
	player.global_position = world.spawn_point()
	for i: int in 40:
		await physics_frame
	_check("it fills up again once he is far away", still_open and not chest.is_open and is_zero_approx(lid.rotation_degrees.x))
	# The great chest in the Ancient Grove opens once, and stays empty in a saved journey too.
	var great: TreasureChest3D = chests.chests.filter(func(one: TreasureChest3D) -> bool: return one.definition.id == "wardens_chest")[0]
	_check("the wardens' chest stands in the middle of the grove", great.ground().distance_to(WorldPlaces.centre("ancient_grove")) < 5.0)
	great.open()
	for i: int in 70:
		await physics_frame
	var state: Dictionary = JSON.parse_string(JSON.stringify(chests.save_state()))
	var emptied: bool = great.is_emptied() and not chests._refill.has(great)
	great.refill()
	chests.load_state(state)
	_check("it opens once in a journey", emptied and great.is_emptied() and not chests._refill.has(great))
	for n: Node in [prompt, rewards, chests, player]:
		n.queue_free()
	await process_frame


## The bow: held in the left hand, shoots the best arrows he has, nothing without them; the clubs stun.
func _test_bow(world: ForestWorld) -> void:
	var player: Player3D = _add_player(world)
	var keys: ScriptedInputProvider = player.input_provider as ScriptedInputProvider
	for k: int in 3:
		await physics_frame
	player.equipment.equip_from(_slot_of(player.inventory, "wooden_shield"))
	player.inventory.add(_item("hunting_bow"))
	player.tools.select(player.tools.slots.find(_item("hunting_bow")))
	var skeleton: Skeleton3D = player.find_child("Skeleton3D", true, false) as Skeleton3D
	_check("a bow is in the left hand, the shield makes room", player.held_tool() != null and player.holds_bow()
		and (player.held_tool().get_parent() as BoneAttachment3D).bone_name == Player3D.BOW_BONE and not (skeleton.get_node("Shield") as Node3D).visible)
	var said: Array[int] = [0]
	player.gatherer.no_arrows.connect(func() -> void: said[0] += 1)
	keys.press(InputProvider.ATTACK)
	await _ticks(5)
	_check("no arrows, no shot", said[0] == 1 and not player.gatherer.is_swinging(), str(said[0]))
	player.inventory.add(_item("wooden_arrow"), 3)
	player.inventory.add(_item("iron_arrow"), 1)
	var deer: EnemyDefinition = (load("res://data/enemies/ancient_guardian.tres") as EnemyDefinition).duplicate()
	deer.max_health_3d = 400
	var foe: Enemy3D = _spawn_enemy(world, deer, player, player.global_position + Vector3(7, 0, 0))
	await physics_frame
	foe.set_physics_process(false)
	keys.press(InputProvider.ATTACK)
	await _ticks(90)
	var lost: int = foe.health.max_health - foe.health.current
	_check("an iron arrow goes first and hits", lost >= 9 and not player.inventory.has("iron_arrow") and player.inventory.get_amount("wooden_arrow") == 3, "%d lost" % lost)
	foe.health.current = foe.health.max_health
	player.stats.set_bonus(&"test", {Stats.FIRST_ARROW: 2.0, Stats.ARROW_BLEED: 2.0, Stats.CRIT: -5.0})
	keys.press(InputProvider.ATTACK)
	await _ticks(60)
	lost = foe.health.max_health - foe.health.current
	_check("one arrow, one life: three times as hard", lost >= 18, "%d lost" % lost)
	player.stats.set_bonus(&"test", {})
	var maul: WeaponDefinition = _item("guardian_maul").weapon
	var stunned: int = 0
	for k: int in 200:
		player.prowess.begin(maul)
		stunned += 1 if player.prowess.blow(maul, foe).stun > 0.0 else 0
	_check("a maul stuns now and then", stunned > 50 and stunned < 110, "%d of 200" % stunned)
	foe.queue_free()
	player.tools.select(0)
	_check("back to the sword, the shield is there again", not player.holds_bow() and (skeleton.get_node("Shield") as Node3D).visible)
	player.queue_free()
	await process_frame


## What the talents do in a fight, one after another (bonuses given directly).
## The active skills: keys, rest, places, and what each of them does.
func _test_skills(world: ForestWorld) -> void:
	var player: Player3D = _add_player(world)
	var keys: ScriptedInputProvider = player.input_provider as ScriptedInputProvider
	for k: int in 3:
		await physics_frame
	var belt: SkillBelt = player.skills
	var caster: SkillCaster = belt.caster
	var tree: TalentTree = player.talents
	var real: KeyboardInputProvider = KeyboardInputProvider.new()
	root.add_child(real)
	var mouse: InputEventMouseButton = InputEventMouseButton.new()
	mouse.button_index = MOUSE_BUTTON_RIGHT
	mouse.pressed = true
	real._unhandled_input(mouse)
	_check("the right mouse button is the second skill", real.consume_action(&"skill_2") and not real.consume_action(&"skill_1"))
	real.queue_free()
	player.progression.refund(400)
	for id: String in tree.way_to("whirlwind"):
		tree.learn(id)
	_check("a learned skill takes the first free key", tree.rank("whirlwind") == 1 and belt.slots[0] == "whirlwind", str(belt.slots))
	for pass_: int in 24:
		for t: TalentDefinition in tree.talents:
			while tree.learn(t.id):
				pass
	_check("only three are carried", not belt.slots.has("") and belt.slots[0] == "whirlwind", str(belt.slots))
	var wolf: EnemyDefinition = (load("res://data/enemies/ancient_guardian.tres") as EnemyDefinition).duplicate()
	wolf.poise_3d = 0.0
	wolf.elite = false
	wolf.max_health_3d = 400
	# Each skill on three enemies that stand still around him.
	var results: PackedStringArray = []
	for t: TalentDefinition in tree.talents:
		var skill: SkillDefinition = SkillDefinition.of(t.id)
		if skill == null:
			continue
		player.global_position = world.spawn_point()
		player.prowess.forget()
		player.health.reset()
		player.stats.set_bonus(&"test", {Stats.DODGE: -5.0})
		if not player.inventory.has("wooden_shield") and player.equipment.get_item("shield") == null:
			player.inventory.add(_item("wooden_shield"), 1)
		for i: int in player.inventory.size():
			if player.inventory.get_slot(i) != null and player.inventory.get_slot(i).item.id == "wooden_shield" and player.equipment.get_item("shield") == null:
				player.equipment.equip_from(i)
		if skill.needs == "bow":
			if not player.inventory.has("hunting_bow"):
				player.inventory.add(_item("hunting_bow"))
				player.inventory.add(_item("stone_arrow"), 20)
			player.tools.select(player.tools.slots.find(_item("hunting_bow")))
		else:
			player.tools.select(0)
		var foes: Array[Enemy3D] = []
		for at: Vector3 in [Vector3(1.6, 0, 0.4), Vector3(2.0, 0, -0.8), Vector3(1.8, 0, 1.4)]:
			var e: Enemy3D = _spawn_enemy(world, wolf, player, player.global_position + at)
			foes.append(e)
		await physics_frame
		for e: Enemy3D in foes:
			e.set_physics_process(false)
			e._visual.rotation.y = -PI * 0.5  # towards him, so that their backs are farther away
		player.face(Vector2.RIGHT)
		belt.forget_rest()
		player.mana.refill()
		belt.put(1, t.id)
		var before: Vector3 = player.global_position
		keys.press(&"skill_2")
		var most: int = 0
		for k: int in roundi(skill.time * 60.0) + 12:
			await physics_frame
			for e: Enemy3D in foes:
				most = maxi(most, 1 if e.status.speed_scale() < 0.1 else 0)
		if belt.rest_left(t.id) <= 0.0:
			results.append("%s: did not happen" % t.id)
		for k: int in 70 if t.id in ["rain_of_arrows", "falling_star", "ball_lightning", "chain_lightning"] else 25:
			await physics_frame
		var hurt: int = foes.filter(func(e: Enemy3D) -> bool: return e.health.current < e.health.max_health).size()
		var ok: bool = true
		match t.id:
			"bears_challenge": ok = is_equal_approx(player.prowess.shelter(), 0.3) and foes.all(func(e: Enemy3D) -> bool: return e.state in [Enemy3D.State.CHASE, Enemy3D.State.ATTACK])
			"stone_wall": ok = player.prowess.blocks()
			"war_cry": ok = player.prowess.lasts(&"war_cry") and foes.all(func(e: Enemy3D) -> bool: return e.state != Enemy3D.State.FLEE)
			"shadowstep": ok = player.global_position.distance_to(before) > 1.0 and player.prowess.lasts(&"shadowstep")
			"smoke": ok = player.is_hidden() and not foes[0]._target_ok()
			"healing_spring":
				player.health.current = 5
				for k: int in 120:
					await physics_frame
				ok = player.health.current >= 7
			"entangling_roots": ok = hurt == 3 and most == 1
			"lunge", "fan_of_knives", "split_shot": ok = hurt >= 1
			_: ok = hurt == 3
		if not ok:
			results.append("%s: %d hurt, %s" % [t.id, hurt, player.global_position - before])
		for e: Enemy3D in foes:
			e.queue_free()
		for n: Node in root.get_children():
			if n is BallLightning3D or n is HealingSpring3D or n is EntanglingRoots3D:
				n.queue_free()
		await physics_frame
	_check("each of the seventeen skills does its thing", results.is_empty(), "; ".join(results))
	_check("the skills of the bow took their arrows", player.inventory.get_amount("stone_arrow") in range(12, 20), str(player.inventory.get_amount("stone_arrow")))
	# rest
	belt.put(0, "war_cry")
	belt.forget_rest()
	var goblin: Enemy3D = _spawn_enemy(world, load("res://data/enemies/forest_goblin.tres"), player, player.global_position + Vector3(4, 0, 0))
	await physics_frame
	_check("a skill is used once, then rests", belt.use(0) and not belt.use(0))
	for k: int in 45:
		await physics_frame
	_check("the weak run from the war cry", goblin.state == Enemy3D.State.FLEE)
	var left: float = belt.rest_left("war_cry")
	_check("it rests on while on another key", left > 20.0 and not belt.use(0) and is_equal_approx(left, belt.rest_left("war_cry")))
	for k: int in 240:
		await physics_frame
	_check("... but not for long", goblin.state != Enemy3D.State.FLEE)
	goblin.queue_free()
	belt.put(1, "smoke")
	belt.put(0, "smoke")
	_check("a skill moved to a taken key changes places", belt.slots[0] == "smoke" and belt.slots[1] == "war_cry")
	belt.forget_rest()
	belt.put(2, "stone_wall")
	player.equipment.unequip("shield")
	_check("the wall needs a shield", not belt.use(2) and belt.rest_left("stone_wall") == 0.0)
	player.prowess.forget()
	belt.use(0)
	player.roll()
	_check("a roll breaks a skill off and it costs nothing", not caster.is_casting() and belt.rest_left("smoke") == 0.0)
	for k: int in 50:
		await physics_frame
	belt.put(2, "storm_nova")
	var kept: Dictionary = JSON.parse_string(JSON.stringify(belt.save_state()))
	belt.put(0, "")
	belt.load_state(kept)
	_check("the three are kept", belt.slots == PackedStringArray(["smoke", "war_cry", "storm_nova"]), str(belt.slots))
	belt.load_state({"slots": ["nonsense", "smoke", "smoke"]})
	_check("unknown and doubled ones are left out", belt.slots == PackedStringArray(["", "smoke", ""]), str(belt.slots))
	# the bar and the places in the tree
	var bar: SkillBar = SkillBar.new()
	root.add_child(bar)
	bar.setup(player)
	belt.use(1)
	await process_frame
	await process_frame
	_check("the bar shows the skill and its rest", bar.slots[1].talent.id == "smoke" and bar.slots[1].rest > 0.9 and bar.slots[0].talent == null)
	bar.queue_free()
	var window: TalentWindow = TalentWindow.new()
	root.add_child(window)
	window.setup(player)
	window.set_open(true)
	for k: int in 4:
		await process_frame
	var node: Control = Control.new()  # stands where the talent is drawn
	root.add_child(node)
	node.position = window.board.rect_of(tree.get_talent("lunge")).position
	node.size = window.board.rect_of(tree.get_talent("lunge")).size
	await _drag(node, window.places.slots[2])
	_check("a skill is dragged from the tree to a key", belt.slots[2] == "lunge", str(belt.slots))
	await _drag(window.places.slots[2], window.places.slots[0])
	_check("... and from key to key", belt.slots[0] == "lunge" and belt.slots[2] == "", str(belt.slots))
	await _drag(window.places.slots[0], node)
	_check("... and away", belt.slots[0] == "", str(belt.slots))
	tree.reset()
	_check("what is taken back leaves its key", belt.slots == PackedStringArray(["", "", ""]))
	window.set_open(false)
	window.queue_free()
	node.queue_free()
	player.queue_free()
	await process_frame


func _test_prowess(world: ForestWorld, player: Player3D) -> void:
	var s: PlayerStats = player.stats
	var skill: Prowess = player.prowess
	var sword: WeaponDefinition = _item("iron_sword").weapon
	var dagger: WeaponDefinition = _item("iron_dagger").weapon
	var staff: WeaponDefinition = _item("forest_staff").weapon
	var wand: WeaponDefinition = _item("storm_wand").weapon
	s.set_bonus(&"test", {Stats.STRENGTH: 10.0, Stats.INTELLIGENCE: 5.0})
	_check("strength is for swords, intelligence for magic", is_equal_approx(s.weapon_power(sword), 1.2) and is_equal_approx(s.weapon_power(dagger), 1.0) and is_equal_approx(s.weapon_power(wand), 1.1))
	s.set_bonus(&"test", {Stats.STRENGTH: 10.0, Stats.DEXTERITY: 5.0, Stats.STORM_OF_STEEL: 1.0})
	_check("Storm of Steel joins strength and dexterity", is_equal_approx(s.weapon_power(sword), 1.3) and is_equal_approx(s.weapon_power(dagger), 1.3))
	var guardian: EnemyDefinition = load("res://data/enemies/ancient_guardian.tres")
	var foe: Enemy3D = _spawn_enemy(world, guardian, player, world.spawn_point() + Vector3(3, 0, 0))
	await physics_frame
	foe.set_physics_process(false)  # stands where it is
	foe.global_position = player.global_position + Vector3(3, 0, 0)
	var plain: int = sword.damage_3d
	s.set_bonus(&"test", {Stats.THIRD_CUT: 1.0})
	var cuts: Array[int] = []
	skill._cuts = 0
	for k: int in 3:
		skill.begin(sword)
		cuts.append(skill.blow(sword, foe).damage)
	_check("every third cut hits twice as hard", cuts == [plain, plain, plain * 2], str(cuts))
	foe._visual.rotation.y = PI * 0.5  # looks away
	skill.begin(sword)
	s.set_bonus(&"test", {Stats.BACKSTAB: 1.0})
	var behind: int = skill.blow(sword, foe).damage
	foe._visual.rotation.y = -PI * 0.5
	_check("a stab in the back", behind == plain * 2 and skill.blow(sword, foe).damage == plain)
	s.set_bonus(&"test", {Stats.BLEED: 6.0, Stats.DAGGER_POISON: 4.0, Stats.FESTERING: 0.5})
	foe.receive_hit(skill.blow(dagger, foe))
	var hp: int = foe.health.current
	_check("a dagger leaves a wound and poison, another stab makes it worse", foe.status.bleed_left == 6 and foe.status.poison_left == 4
		and skill.blow(dagger, foe).poison == 6 and foe.is_weakened())
	for k: int in 120:
		await physics_frame
	_check("poison and wounds eat health", foe.health.current <= hp - 2, "%d of %d" % [foe.health.current, hp])
	s.set_bonus(&"test", {Stats.MAGIC_SLOW: 0.4, Stats.STATIC: 1.0})
	skill.begin(wand)
	var first: HitInfo = skill.blow(wand, foe)
	foe.receive_hit(first)
	_check("magic slows and charges for the next bolt", foe.status.speed_scale() < 0.7 and foe.is_charged() and skill.blow(wand, foe).damage == wand.damage_3d * 2)
	s.set_bonus(&"test", {Stats.OVERCHARGE: 1.0, Stats.WARD: 8.0})
	skill._bolts = 4
	skill.begin(wand)
	_check("the fifth bolt is twice as strong, a spell protects", skill.blow(wand, null).damage == wand.damage_3d * 2 and is_equal_approx(skill.defense(), 8.0))
	s.set_bonus(&"test", {Stats.BLADE_DANCE: 0.05, Stats.KILL_HASTE: 0.2, Stats.UNSEEN: 1.0})
	for k: int in 4:
		skill.swing_landed(sword, foe)
	_check("hits without a pause quicken him", is_equal_approx(skill.pace(sword), 1.2), str(skill.pace(sword)))
	player.on_kill(foe)
	_check("a kill hides him: nobody goes for him, the next blow is tripled", player.is_hidden() and not foe._target_ok() and is_equal_approx(skill.pace(sword), 1.4))
	skill.begin(sword)
	_check("... and shows him again", skill.blow(sword, foe).damage == plain * 3 and not player.is_hidden())
	var goblins: Array[Enemy3D] = []
	for k: int in 2:
		goblins.append(_spawn_enemy(world, guardian, player, player.global_position + Vector3(-4, 0, k * 1.5)))
	await physics_frame
	s.set_bonus(&"test", {Stats.WORLD_ROOT: 1.0})
	player.health.current = 10
	player.gatherer._weapon = staff
	skill.begin(staff)
	player.gatherer._loose(goblins[0], skill.blow(staff, goblins[0]), staff)
	for k: int in 40:
		await physics_frame
	var second: int = guardian.max_health_3d - goblins[1].health.current
	_check("the staff bursts: half to those beside, the World Root holds them and heals", second == 4 and player.health.current >= 12
		and goblins[0].health.current == guardian.max_health_3d - staff.damage_3d, "%d, hp %d" % [second, player.health.current])
	for g: Enemy3D in goblins:
		g.queue_free()
	foe.global_position = player.global_position + Vector3(2, 0, 0)
	s.set_bonus(&"test", {Stats.THORNS: 0.5, Stats.UNBROKEN: 1.0, Stats.IMMOVABLE: 1.0})
	hp = foe.health.current
	player._invulnerable_left = 0.0
	player._push = Vector2.ZERO
	player.receive_hit(HitInfo.new(4, foe.ground(), 9.0, foe))
	_check("thorns return a part, The Mountain is not pushed", foe.health.current == hp - 2 and player._push == Vector2.ZERO)
	s.set_bonus(&"test", {Stats.UNBROKEN: 1.0})
	player._invulnerable_left = 0.0
	player.receive_hit(HitInfo.new(900, foe.ground(), 0.0, foe))
	_check("Unbroken lives through the last blow once", not player.is_dead() and player._unbroken_rest > 0.0)
	s.set_bonus(&"test", {Stats.BLOCK: 1.0})
	player._invulnerable_left = 0.0
	var shield: bool = skill.blocks()
	player.equipment._worn["shield"] = _item("iron_shield")
	_check("only a shield blocks", not shield and skill.blocks() and player.equipment.wears("metal"))
	player.equipment._worn.clear()
	s.set_bonus(&"test", {Stats.STORM_EYE: 1.0})
	foe.state = Enemy3D.State.CHASE
	hp = foe.health.current
	skill._storm = Prowess.STORM_EVERY
	for k: int in 3:
		await physics_frame
	_check("the Eye of the Storm strikes by itself", foe.health.current == hp - 4, "%d of %d" % [foe.health.current, hp])
	s.set_bonus(&"gear", {Stats.MOVE: -0.2})
	var fx: ForestFx = world.fx
	world.fx = ForestFx.new()  # the tests build a world without fires
	world.fx.fires.append(player.ground() + Vector2(3, 0))
	s.set_bonus(&"test", {Stats.LIGHT_IRON: 1.0, Stats.FIRE_REGEN: 1.0})
	for k: int in 20:
		await physics_frame
	_check("light iron does not slow, a fire heals faster", is_equal_approx(s.total(Stats.MOVE), 0.0) and is_equal_approx(skill.regeneration(), 2.0), str(skill.regeneration()))
	world.fx = fx
	s.set_bonus(&"gear", {})
	s.set_bonus(&"test", {})
	foe.queue_free()
	skill.forget()
	player.health.reset()
	await physics_frame


## A thing lies on a key or in the backpack, never in both; what a key can't hold stays off it; old journeys move over.
func _bar_places(player: Player3D) -> void:
	var inv: Inventory = player.inventory
	var belt: ToolBelt = player.tools
	var in_bag: Callable = func(id: String) -> int:
		var n: int = 0
		for i: int in inv.size():
			n += inv.get_slot(i).amount if inv.get_slot(i) != null and inv.get_slot(i).item.id == id else 0
		return n
	_check("what is on a key is not in the backpack", in_bag.call("stone_axe") == 0 and inv.get_amount("stone_axe") == 1 and in_bag.call("wild_berry") == 0 and in_bag.call("iron_sword") == 1)
	var free: int = inv.free_slots()
	belt.bind(0, _item("iron_sword"))
	_check("... it frees a place there", inv.free_slots() == free + 1 and belt.slots[0] == _item("iron_sword") and inv.get_amount("iron_sword") == 1)
	var wood: int = _slot_of(inv, "wood")
	inv.move(wood, inv.bar_at(0))
	_check("wood can't lie on a key", inv.get_slot(wood).item.id == "wood" and belt.slots[0] == _item("iron_sword"))
	inv.move(inv.bar_at(0), wood)
	_check("a sword let go on wood goes beside it", inv.get_slot(wood).item.id == "wood" and belt.slots[0] == null and in_bag.call("iron_sword") == 1)
	inv.set_enchant(inv.slot_of("iron_sword"), 4)
	inv.add(_item("iron_sword"))
	belt.bind(0, null)
	belt.bind(0, _item("iron_sword"))
	belt.select(0)
	_check("the hand knows which of two swords it holds", belt.held_enchant() == 4 and inv.get_amount("iron_sword") == 2, "+%d" % belt.held_enchant())
	inv.remove("iron_sword")
	_check("of two swords the plain one is used up", inv.get_amount("iron_sword") == 1 and inv.enchant_of("iron_sword") == 4 and belt.held_enchant() == 4)
	var stew: ItemDefinition = _item("roasted_meat") if ResourceLoader.exists("res://data/items/roasted_meat.tres") else _item("herb_stew")
	inv.add(stew, stew.max_stack + 2)
	var key: int = belt.slots.find(stew)
	var full: bool = key >= 0 and belt.stack_at(key).amount == stew.max_stack and in_bag.call(stew.id) == 2
	inv.remove(stew.id, stew.max_stack)
	_check("food takes a key, the rest the backpack; an empty key fills up from there", full and belt.stack_at(key) != null and belt.stack_at(key).amount == 2 and in_bag.call(stew.id) == 0)
	inv.remove(stew.id, 2)
	var total: int = inv.get_amount("wood")
	var saved: Dictionary = JSON.parse_string(JSON.stringify({"inventory": inv.save_state(), "tools": belt.save_state()}))
	inv.load_state(saved["inventory"])
	belt.load_state(saved["tools"])
	_check("saved and loaded: the same keys, the same hand", belt.slots[0] == _item("iron_sword") and belt.held_enchant() == 4 and in_bag.call("iron_sword") == 0 and inv.get_amount("wood") == total)
	var old: Array = saved["inventory"]["slots"]  # as it was saved before: everything in the backpack, the keys only names
	for entry: Array in saved["inventory"]["bar"]:
		if not entry.is_empty():
			old[old.find([])] = entry
	inv.load_state({"slots": old})
	belt.load_state(saved["tools"])
	_check("an old journey: what the keys named moves onto them, nothing is lost or doubled", belt.slots[0] == _item("iron_sword") and belt.held_enchant() == 4 and in_bag.call("iron_sword") == 0
		and inv.get_amount("iron_sword") == 1 and inv.get_amount("stone_axe") == 1 and in_bag.call("stone_axe") == 0 and inv.get_amount("wood") == total)
	belt.bind(0, null)


## The backpack and the talents as the player uses them: keys, dragging with the mouse, right click, learning.
func _test_windows(world: ForestWorld) -> void:
	root.size = Vector2i(1920, 1080)
	var player: Player3D = _add_player(world)
	await process_frame
	var bag: CharacterWindow = CharacterWindow.new()
	root.add_child(bag)
	bag.setup(player)
	var talents: TalentWindow = TalentWindow.new()
	root.add_child(talents)
	talents.setup(player)
	var key: InputEventKey = InputEventKey.new()
	key.physical_keycode = KEY_I
	key.pressed = true
	root.push_input(key)
	await process_frame
	_check("I opens the backpack, the game waits", bag.is_open and paused)
	for i: int in 30:
		await process_frame
	var tunic: ItemSlot = bag.bag_slot(_slot_of(player.inventory, "scout_armor_tunic"))
	var chest: ItemSlot = bag.worn_slot("chest")
	await _drag(tunic, chest)
	_check("the tunic dragged onto the chest is worn", player.equipment.get_item("chest") == _item("scout_armor_tunic") and chest.item == _item("scout_armor_tunic") and tunic.item == null)
	await _drag(bag.bag_slot(_slot_of(player.inventory, "scout_armor_hood")), chest)
	_check("a hood dragged onto the chest is not", player.equipment.get_item("chest") == _item("scout_armor_tunic") and player.inventory.has("scout_armor_hood"))
	await _drag(bag.bar.slot_view(0), bag.bar.slot_view(7))
	_check("the sword dragged to key 8 sits there", player.tools.slots[7] == _item("short_sword") and player.tools.slots[0] == null)
	var empty: int = player.inventory.free_place()
	await _drag(bag.bar.slot_view(7), bag.bag_slot(empty))
	_check("... dragged into the backpack it lies there and not on the bar", player.tools.slots[7] == null and bag.bag_slot(empty).item == _item("short_sword") and bag.bar.slot_view(7).item == null)
	await _drag(bag.bag_slot(empty), bag.bar.slot_view(7))
	_check("... and back on the bar it is gone from the backpack", player.tools.slots[7] == _item("short_sword") and bag.bag_slot(empty).item == null and player.inventory.get_amount("short_sword") == 1)
	var hood: ItemSlot = bag.bag_slot(_slot_of(player.inventory, "scout_armor_hood"))
	bag._on_hovered(hood, true)
	_check("the card tells what the hood does", bag.tip.visible and bag.tip.text().contains("+4 Defense") and bag.tip.text().contains("Critical"))
	bag._on_right_clicked(hood)
	var offered: Array = bag.menu._list.get_children().map(func(c: Node) -> String: return (c as Button).text.strip_edges() if c is Button else "")
	_check("a right click opens the thing's menu", bag.menu.visible and offered.has("Wear") and offered.has("Discard"), str(offered))
	for i: int in 3:
		await process_frame
	await _click((bag.menu._list.get_child(0) as Control).get_global_rect().get_center())
	_check("Wear in it wears it", player.equipment.get_item("head") == _item("scout_armor_hood") and not bag.menu.visible)
	var junk: int = player.inventory.add(_item("raw_meat"), 5)
	var meat_at: int = _slot_of(player.inventory, "raw_meat")
	var had_meat: int = player.inventory.get_amount("raw_meat")
	bag.open_menu(meat_at, Vector2(400, 300))
	bag._on_menu("discard")
	var asked: bool = bag.menu.visible and player.inventory.get_amount("raw_meat") == had_meat
	bag._on_menu("gone")
	_check("Discard asks once more, then the whole stack is gone", junk == 0 and asked and player.inventory.get_slot(meat_at) == null and not bag.menu.visible,
		"%s %d" % [asked, player.inventory.get_amount("raw_meat")])
	talents.set_open(true)
	await process_frame
	_check("one window closes the other, the game still waits", talents.is_open and not bag.is_open and paused)
	var node: TalentDefinition = player.talents.get_talent("hardy")
	for i: int in 30:
		await process_frame
	await _click(talents.board.rect_of(node).get_center())
	_check("a click learns a talent", player.talents.rank("hardy") == 1 and player.progression.points == 1)
	_check("the card tells what it does", talents.tip.visible and talents.tip.text().contains("Hardy") and talents.tip.text().contains("+6 Health"), talents.tip.text())
	var before_zoom: float = talents.board.zoom
	talents.board._zoom_by(2.0, talents.board.size * 0.5)
	for i: int in 30:
		await process_frame
	_check("the wheel brings the circle closer", talents.board.zoom > before_zoom * 1.5)
	talents.board.whole()
	var sheet: Rect2 = (talents._sheet as Control).get_global_rect()
	var other: Rect2 = Rect2()
	bag.set_open(true)
	for i: int in 30:
		await process_frame
	other = (bag._sheet as Control).get_global_rect()
	_check("both windows fit the screen", Rect2(0, 0, 1920, 1080).encloses(sheet) and Rect2(0, 0, 1920, 1080).encloses(other), "%s %s" % [sheet, other])
	bag.set_open(false)
	_check("closing lets the game run", not paused)
	var map: WorldMap = WorldMap.new()
	root.add_child(map)
	var menu: MenuButtons = MenuButtons.new()
	root.add_child(menu)
	var journal: QuestJournal = QuestJournal.new()
	root.add_child(journal)
	menu.setup(player.progression, bag, talents, map, journal)
	await process_frame
	_check("the journal has its button and no key (J is for fighting)", menu.get_child_count() == 4 and menu.get_child(3).name == "Journal" and InputMap.action_get_events(QuestJournal.ACTION).is_empty())
	var opened: Array[bool] = []
	for k: int in 2:
		for i: int in 30:  # the window before fades out
			await process_frame
		await _click((menu.get_child(k) as Control).get_global_rect().get_center())
		var window: GameWindow = [bag, talents][k]
		opened.append(window.is_open)
		window.set_open(false)
	_check("the menu buttons open their windows", opened == [true, true] and menu.get_child_count() == 4, str(opened))
	menu.queue_free()
	map.queue_free()
	journal.queue_free()
	for n: Node in [bag, talents, player]:
		n.queue_free()
	await process_frame


## The Collections: their data, what counts, a set's reward, the save; and every page of the journal.
func _test_cosmetics(world: ForestWorld) -> void:
	var all: Dictionary[String, CosmeticDefinition] = CosmeticDefinition.load_all()
	var wrong: PackedStringArray = []
	var weapon_kinds: Dictionary = {}
	for f: String in ResourceLoader.list_directory("res://data/weapons"):
		weapon_kinds[(load("res://data/weapons/" + f) as WeaponDefinition).kind] = true
	for c: CosmeticDefinition in all.values():
		var ok: bool = c.how != "" and c.line != "" and ResourceLoader.exists(c.model) and ResourceLoader.exists(c.icon_path())
		for k: String in c.kinds:
			ok = ok and weapon_kinds.has(k)
		for what: String in c.of:
			match c.source:
				"fell": ok = ok and c.number > 0 and ResourceLoader.exists("res://data/enemies/%s.tres" % what)
				"pieces": ok = ok and all.has(what)
		if c.source == "shop":
			ok = ok and c.price() > 0
		if not ok:
			wrong.append(c.id)
	_check("53 looks and 6 companions: each has its model, picture, words and a real way to it", wrong.is_empty() and all.size() == 59, "%s %d" % [", ".join(wrong), all.size()])
	var player: Player3D = _add_player(world)
	await process_frame
	await process_frame
	var w: Wardrobe = player.wardrobe
	var bag: int = player.inventory.free_slots()
	var got: Array[String] = []
	w.gained.connect(func(c: CosmeticDefinition) -> void: got.append(c.id))
	_check("a look he has not can't be worn", not w.wear("stag_mask") and w.worn.is_empty())
	_check("a look comes once, and never into the backpack", w.give("stag_mask") and not w.give("stag_mask") and got == (["stag_mask"] as Array[String]) and player.inventory.free_slots() == bag)
	var skeleton: Skeleton3D = player.equipment.hero.find_child("Skeleton3D", true, false) as Skeleton3D
	var looks: Callable = func() -> int: return skeleton.get_children().filter(func(n: Node) -> bool: return n.has_meta(CosmeticLook.MARK)).size()
	var strength: String = str(player.stats.total(Stats.DEFENSE)) + str(player.health.max_health)
	w.wear("stag_mask")
	var one: int = looks.call()
	w.wear("stag_mask")
	_check("worn, it hangs on his bones once, with its light, and changes no number", one >= 2 and looks.call() == one and strength == str(player.stats.total(Stats.DEFENSE)) + str(player.health.max_health), "%d" % one)
	player.equipment.show_on(player.equipment.hero)
	w.give("heart_cloak")
	w.wear("heart_cloak")
	var cloak: MeshInstance3D = skeleton.get_node("Cloak") as MeshInstance3D
	var under: bool = cloak.visible
	w.take_off("stag_mask")
	w.take_off("heart_cloak")
	_check("a cloak hides his own; taken off, nothing is left of either", not under and cloak.visible and looks.call() == 0)
	# a whole outfit: over the armour too, the helm stays; taken off, everything is as it was
	var plate: ItemDefinition = _item("iron_armor_chestplate")
	var helm: ItemDefinition = _item("iron_armor_helm")
	for it: ItemDefinition in [plate, helm]:
		player.inventory.add(it, 1)
		for i: int in player.inventory.size():
			if player.inventory.get_slot(i) != null and player.inventory.get_slot(i).item == it:
				player.equipment.equip_from(i)
				break
	var there: Callable = func(name: String) -> bool:
		var m: Node3D = skeleton.get_node_or_null(name) as Node3D
		return m != null and m.visible
	w.give("wolf_suit")
	w.wear("wolf_suit")
	var suited: bool = not there.call(plate.id) and there.call(helm.id) and not there.call("Torso") and not there.call("Legs") and not there.call("Hands") and there.call("wolf_suit_torso")
	w.take_off("wolf_suit")
	var armoured: bool = there.call(plate.id) and there.call("Legs") and not there.call("Torso") and looks.call() == 0
	for it: ItemDefinition in [plate, helm]:
		player.equipment.unequip(it.equipment.slot)
		player.inventory.remove(it.id, 1)
	_check("a whole outfit covers his armour but the helm; taken off, all is back", suited and armoured and there.call("Torso") and there.call("Cloak"), "%s %s" % [suited, armoured])
	var hiding: CosmeticDefinition = null
	for c: CosmeticDefinition in all.values():
		if c.hides.has("Head"):
			hiding = c
	w.give(hiding.id)
	w.wear(hiding.id)
	var no_head: bool = not (skeleton.get_node("Head") as MeshInstance3D).visible
	w.take_off(hiding.id)
	_check("a hood that hides his head gives it back", no_head and (skeleton.get_node("Head") as MeshInstance3D).visible)
	var sword: ItemDefinition = _item("iron_sword")
	var blade: CosmeticDefinition = CosmeticDefinition.by_id("wyrd_sword")
	player.inventory.add(sword, 1)
	player.tools.bind(1, sword)
	player.tools.select(1)
	w.give(blade.id)
	w.wear(blade.id)
	await process_frame
	var held: Node = player.held_tool().get_child(0)
	_check("a weapon's look lies over the real weapon of its kind", held.scene_file_path == blade.model and w.look_of(sword.weapon) == blade and w.look_of(_item("hunting_bow").weapon) == null, held.scene_file_path)
	w.take_off(blade.id)
	_check("... and off again shows the weapon itself", player.held_tool().get_child(0).scene_file_path == sword.weapon.model_3d)
	# finds: so many foes felled bring the next look, a boss brings it at once
	var finds: CosmeticFinds = CosmeticFinds.new()
	root.add_child(finds)
	var known: Collections = Collections.new()
	root.add_child(known)
	finds.setup(w, [], known)
	var fell: Callable = func(id: String, n: int) -> void:
		for k: int in n:
			finds.on_felled(id)
	var pack: Array[CosmeticDefinition] = CosmeticFinds.in_turn(CosmeticDefinition.from("fell", "wolf"))
	fell.call("wolf", int(pack[0].number) - 2)
	fell.call("alpha_wolf", 1)
	var early: bool = w.has(pack[0].id)
	fell.call("wolf", 1)
	_check("the tenth wolf (the alpha counts) brings the first look of the pack", int(pack[0].number) == 10 and not early and w.has(pack[0].id) and not w.has(pack[1].id), "%d" % w.felled_for(pack[0]))
	fell.call("wolf", 200)
	_check("... and enough of them the whole of it, with its companion", pack.all(func(c: CosmeticDefinition) -> bool: return w.has(c.id)) and w.has("friend_wolf"))
	fell.call("white_stag", 6)
	_check("the White Stag brings a look each time, and its last calls the companion", CosmeticDefinition.from("fell", "white_stag").all(func(c: CosmeticDefinition) -> bool: return w.has(c.id)) and w.has("friend_stag"))
	var heart: Array[CosmeticDefinition] = CosmeticFinds.in_turn(CosmeticDefinition.from("fell", "corrupted_guardian"))
	var missing: int = heart.filter(func(c: CosmeticDefinition) -> bool: return not w.has(c.id)).size()
	fell.call("corrupted_guardian", 1)
	_check("the Corrupted Guardian brings the next look of the Forest Heart at once", missing > 1 and heart.filter(func(c: CosmeticDefinition) -> bool: return not w.has(c.id)).size() == missing - 1)
	fell.call("hare", 3)
	_check("what belongs to no theme is not counted", not w.felled.has("hare"))
	var old: Wardrobe = Wardrobe.new()
	known.counts["forest_bandit"] = 26
	finds.setup(old, [], known)
	finds.catch_up()
	var robbers: Array[CosmeticDefinition] = CosmeticFinds.in_turn(CosmeticDefinition.from("fell", "forest_bandit"))
	var twice: Wardrobe = Wardrobe.new()
	twice.load_state(JSON.parse_string(JSON.stringify(old.save_state())))
	_check("an old journey is given what its Collections count, and the count is saved", finds.caught == 2 and old.has(robbers[1].id) and not old.has(robbers[2].id) and twice.felled_for(robbers[2]) == 26 and twice.counted, "%d" % finds.caught)
	old.free()
	twice.free()
	finds.setup(w, [], known)
	# the merchant
	var stall: MerchantStall = MerchantStall.new()
	root.add_child(stall)
	stall.setup(w, player.inventory)
	stall.open_day(0)
	var first: Array[String] = stall.offers.duplicate()
	stall.open_day(1)
	_check("the merchant has two looks a day, something else the next day", first.size() == 2 and stall.offers.size() == 2 and first.any(func(id: String) -> bool: return not stall.offers.has(id)), str([first, stall.offers]))
	var ware: CosmeticDefinition = CosmeticDefinition.by_id(stall.offers[0])
	player.inventory.remove("coin", player.inventory.get_amount("coin"))
	var absent: String = first.filter(func(id: String) -> bool: return not stall.offers.has(id))[0]
	var poor: bool = stall.buy(ware.id)
	player.inventory.add(_item("coin"), ware.price() + 5)
	_check("he sells for coins, once, and only what lies on his table", not poor and not stall.buy(absent) and stall.buy(ware.id) and not stall.buy(ware.id) and w.has(ware.id) and player.inventory.get_amount("coin") == 5)
	for d: int in range(2, 40):
		stall.open_day(d)
		for id: String in stall.offers.duplicate():
			w.give(id)
	_check("everything he has can be had, then his table is empty", CosmeticDefinition.from("shop").all(func(c: CosmeticDefinition) -> bool: return w.has(c.id)) and stall.offers.is_empty())
	# saving
	w.wear("wolf_mask")
	w.wear("friend_stag")
	var state: Dictionary = JSON.parse_string(JSON.stringify(w.save_state()))
	state["owned"].append_array(["a_mask_long_gone", "dye_rose"])
	state["dyed"] = {"wolf_mask": "dye_rose"}
	state["worn"]["back"] = "a_mask_long_gone"
	var again: Wardrobe = Wardrobe.new()
	again.load_state(state)
	_check("a journey keeps the looks and what is worn; unknown ones (a dye of an old journey too) are left out", again.owned.size() == w.owned.size() and again.worn == w.worn and not again.has("dye_rose") and not again.has("a_mask_long_gone"))
	again.free()
	# the companion
	var friend: Companion3D = Companion3D.new()
	root.add_child(friend)
	friend.setup(player, world)
	player.global_position += Vector3(40, 0, 0)
	player.reset_physics_interpolation()
	for n: int in 5:
		await physics_frame
		await process_frame
	_check("the companion is at his side again when he is far", friend.model != null and friend.global_position.distance_to(player.global_position) < 6.0, "%.1f m" % friend.global_position.distance_to(player.global_position))
	for piece: String in CosmeticDefinition.by_id("friend_crow").of:
		w.give(piece)
	w.wear("friend_crow")
	friend._play("run")
	_check("all of the Raven Omen calls the crow, which flies instead of running", w.has("friend_crow") and friend._moves != null and friend._moves.current_animation == "fly", friend._moves.current_animation if friend._moves != null else "")
	w.take_off("friend_crow")
	_check("... and gone when it is sent away", friend.model == null)
	# the window
	var window: CharacterWindow = CharacterWindow.new()
	root.add_child(window)
	window.setup(player)
	window.set_open(true)
	window.open_tab(1)
	await process_frame
	window.wardrobe_page.pick(CosmeticDefinition.by_id("wolf_shoulders"))
	var on: bool = w.wears("wolf_shoulders")
	window.wardrobe_page.pick(CosmeticDefinition.by_id("wolf_shoulders"))
	window.wardrobe_page.pick(CosmeticDefinition.by_id("verdant_cloak"))
	_check("Cosmetics: a click wears his look and takes it off; one he has not stays a shadow", on and not w.wears("wolf_shoulders") and w.worn_at("back") == null)
	window.set_open(false)
	await _test_cosmetics_journal(player)
	for n: Node in [window, friend, stall, finds, known, player]:
		n.queue_free()
	await process_frame


## The journal's Cosmetics: every theme opens at every look, the ways from a look lead where it is earned, a whole theme is put on.
func _test_cosmetics_journal(player: Player3D) -> void:
	var themes: Array[CosmeticTheme] = CosmeticTheme.load_all()
	var sum: int = 0
	var wrong: PackedStringArray = []
	for t: CosmeticTheme in themes:
		sum += t.pieces().size()
		if t.line == "" or BookPage.place(t.place) == null or t.pieces().is_empty():
			wrong.append(t.id)
	var looks: int = CosmeticDefinition.load_all().values().filter(func(c: CosmeticDefinition) -> bool: return CosmeticTheme.SLOTS.has(c.slot)).size()
	_check("every look belongs to a theme with its place and line", wrong.is_empty() and sum == looks and themes.size() == 8, "%s %d of %d" % [", ".join(wrong), sum, looks])
	var log: QuestLog = QuestLog.new()
	var all: Collections = Collections.new()
	var journal: QuestJournal = QuestJournal.new()
	for n: Node in [log, all, journal]:
		root.add_child(n)
	var w: Wardrobe = Wardrobe.new()
	root.add_child(w)
	journal.setup(log, all, w)
	journal.looks.grip = player.grip
	journal.set_open(true)
	journal.open_half(2)
	await process_frame
	_check("the third part of the journal is the Cosmetics", journal.looks.visible and not journal.sets.visible and not journal.quests.visible and journal.looks.shown == themes[0])
	var lost: PackedStringArray = []
	for t: CosmeticTheme in themes:
		for c: CosmeticDefinition in t.pieces():
			journal.looks.open_theme(t, c)
			while journal.looks.is_processing():
				await process_frame
			if journal.looks._stage.figure.get_child_count() != 2 or c.source == "fell" and journal.looks.way_to(c).is_empty():
				lost.append(c.id)
	_check("every look is shown on him from both sides and leads to where it is earned", lost.is_empty(), ", ".join(lost))
	journal.looks.open_theme(CosmeticTheme.by_id("Wyrdstone"), CosmeticDefinition.by_id("wyrd_helm"))
	(journal.looks.way_to(journal.looks.chosen)[1] as Callable).call()
	_check("from a look to its creature in the Collections", journal.half == 1 and journal.sets.chosen != null and journal.sets.chosen.entries[journal.sets.entry]["id"] == "ancient_guardian" and journal.looks._stage.figure == null)
	journal.open_half(2)
	var stag: CosmeticTheme = CosmeticTheme.by_id("Ghost Stag")
	for id: String in ["stag_mask", "stag_cloak"]:
		w.give(id)
	journal.looks.open_theme(stag)
	for k: int in 3:
		await process_frame
	_check("a theme opens at the first look he has not", journal.looks.chosen == stag.pieces()[1] and stag.totals(w) == Vector2i(2, 6))
	var button: Vector2 = Vector2(QuestJournal.RX + QuestJournal.RW - 100, QuestJournal.H - 85)
	var pressed: bool = journal.looks.press(button)
	var on: bool = w.wears("stag_mask") and w.wears("stag_cloak") and journal.looks.wears_all(stag)
	for k: int in 3:
		await process_frame
	journal.looks.press(button)
	_check("Wear what I have puts on all that is his, once more takes it off", pressed and on and w.worn.is_empty(), "%s %s %s" % [pressed, on, w.worn])
	journal.set_open(false)
	_check("the closed journal lets the figures go", journal.looks._stage.figure == null)
	paused = false
	for n: Node in [journal, log, all, w]:
		n.queue_free()
	await process_frame


func _test_collections(world: ForestWorld) -> void:
	var sets: Array[CollectionSet] = CollectionSet.load_all()
	var wrong: PackedStringArray = []
	var ids: Dictionary = {}
	for s: CollectionSet in sets:
		if not CollectionSet.CATEGORIES.has(s.category) or ItemDefinition.by_id(s.item) == null or s.bonus.is_empty() or s.xp <= 0:
			wrong.append(s.id)
		for stat: String in s.bonus:
			if s.bonus_line() == "" or float(s.bonus[stat]) <= 0.0:
				wrong.append(s.id + " bonus")
		for e: Dictionary in s.entries:
			var id: String = e["id"]
			if ids.has(id):
				wrong.append(id + " twice")
			ids[id] = true
			var real: bool = ResourceLoader.exists("res://data/enemies/%s.tres" % id) if s.category == "beasts" else WorldPlaces.PLACES.has(id) if s.category == "places" else ItemDefinition.by_id(id) != null
			var shown: bool = BookPage.place(id) != null if s.category == "places" else BookPage.portrait(id) != null and BookPage.small(id) != null
			if not real or not shown or int(e["need"]) < 1:
				wrong.append("%s real %s shown %s" % [id, real, shown])
			for what: String in e["slots"]:
				if JournalCollections._slot_picture(what) == null:
					wrong.append("%s: %s" % [id, what])
	_check("the Collections: every set gives something, every entry exists and has its picture", wrong.is_empty() and sets.size() == 17 and ids.size() == 85, ", ".join(wrong))
	var player: Player3D = _add_player(world)
	var rewards: ExperienceRewards = ExperienceRewards.new()
	root.add_child(rewards)
	rewards.setup(world, player, [])
	var all: Collections = Collections.new()
	root.add_child(all)
	all.setup(player, world, rewards, [])
	var told: Array[String] = []
	all.found.connect(func(e: Dictionary, _s: CollectionSet, _w: bool) -> void: told.append("found " + e["id"]))
	all.entry_done.connect(func(e: Dictionary, _s: CollectionSet) -> void: told.append("done " + e["id"]))
	all.set_done.connect(func(s: CollectionSet) -> void: told.append("set " + s.id))
	var beasts: CollectionSet = CollectionSet.of("beasts")[0]
	var first: Dictionary = beasts.entries[0]
	for n: int in int(first["need"]) + 2:
		all._count("beasts", first["id"], 1)
	_check("a kind is told when first met and when there are enough of it, and counts no further", told == (["found " + first["id"], "done " + first["id"]] as Array[String]) and all.have(first["id"]) == int(first["need"]), str(told))
	var trove: Dictionary = CollectionSet.of("treasures")[0].entries[0]
	player.inventory.add(ItemDefinition.by_id(trove["id"]), 1)
	var place: Dictionary = CollectionSet.of("places")[0].entries[0]
	rewards.discovered.emit(place["name"])
	all._count("herbs", first["id"], 1)
	_check("treasures count when they come into the backpack, places when they are discovered", all.have(trove["id"]) == 1 and all.have(place["id"]) == 1)
	_check("a set not whole gives nothing", not all.claim(beasts) and all.waiting().is_empty())
	told.clear()
	for e: Dictionary in beasts.entries:
		all._count("beasts", e["id"], int(e["need"]))
	var stat: StringName = StringName((beasts.bonus.keys() as Array)[0])
	var before: float = player.stats.total(stat)
	var got: Array = []
	all.rewarded.connect(func(xp: int, coins: int, items: Dictionary) -> void: got.append([xp, coins, items]))
	_check("a whole set waits for the player", told.back() == "set " + beasts.id and all.waits(beasts) and all.waiting().size() == 1)
	var once: bool = all.claim(beasts)
	var lost: PackedStringArray = []
	for s: CollectionSet in sets:
		var piece: BuildPieceDefinition = BuildPieceDefinition.by_id(s.item)
		if piece == null or piece.tab != "Wonders" or piece.collection != s.id or piece.light_energy <= 0.0 or not ResourceLoader.exists(piece.scene) or not ResourceLoader.exists("res://assets/icons/%s.png" % s.item) or ResourceLoader.exists("res://data/recipes/%s.tres" % s.item):
			lost.append(s.id)
	_check("every collection gives its own shining thing for the house, made nowhere else", lost.is_empty() and sets.size() == 17, ", ".join(lost))
	_check("... and gives its reward once: experience, a thing for the home, a bonus for good", once and not all.claim(beasts) and got == [[beasts.xp, 0, {beasts.item: 1}]]
		and is_equal_approx(player.stats.total(stat) - before, float(beasts.bonus[String(stat)])), "%s %s" % [got, player.stats.total(stat) - before])
	var state: Dictionary = JSON.parse_string(JSON.stringify(all.save_state()))
	state["counts"]["a_beast_long_gone"] = 3
	state["taken"].append("a_set_long_gone")
	var next: Player3D = _add_player(world)
	var later: Collections = Collections.new()
	root.add_child(later)
	later.setup(next, world, rewards, [])
	var bare: float = next.stats.total(stat)
	later.load_state(state)
	_check("the Collections come back with the journey, the bonus too", later.counts == all.counts and later.taken == all.taken and is_equal_approx(next.stats.total(stat) - bare, float(beasts.bonus[String(stat)])))
	var owed: Array = []
	for journey: Dictionary in [{"counts": {}, "taken": [beasts.id]}, all.save_state()]:  # claimed before the wonders were made, and after
		var older: Collections = Collections.new()
		root.add_child(older)
		older.setup(next, world, rewards, [])
		older.rewarded.connect(func(_x: int, _c: int, things: Dictionary) -> void: owed.append(things))
		older.load_state(JSON.parse_string(JSON.stringify(journey)))
		older.catch_up()
		older.queue_free()
	_check("a journey that claimed a set long ago is given its wonder once", owed == [{beasts.item: 1}], str(owed))
	# a journey from before the Collections
	var old: Collections = Collections.new()
	root.add_child(old)
	old.setup(player, world, rewards, [])
	rewards.seen[place["name"]] = true
	var loud: Array[int] = [0]
	old.found.connect(func(_e: Dictionary, _s: CollectionSet, _w: bool) -> void: loud[0] += 1)
	old.catch_up()
	_check("an old journey gets what it has and has seen, quietly", old.have(trove["id"]) == 1 and old.have(place["id"]) == 1 and loud[0] == 0)
	# the journal
	var log: QuestLog = QuestLog.new()
	root.add_child(log)
	var n: int = 0
	for q: QuestDefinition in QuestDefinition.load_all().values():
		log.quests[q.id] = {"state": ["active", "ready", "done"][n % 3], "steps": q.objectives.map(func(_o: Dictionary) -> int: return 0), "choice": ""}
		n += 1
	var journal: QuestJournal = QuestJournal.new()
	root.add_child(journal)
	journal.setup(log, all)
	journal.set_open(true)
	await process_frame
	var bare_quests: PackedStringArray = []
	for t: int in 3:
		journal.quests._open_tab(t)
		for id: String in journal.quests.ids_in(t):
			var q: QuestDefinition = QuestDefinition.by_id(id)
			journal.quests.open_quest(q)
			await process_frame
			if BookPage.place(journal.quests._scene(q)[1]) == null or BookPage.small("npc_" + q.giver) == null:
				bare_quests.append(id)
			for o: Dictionary in q.objectives:
				if o["kind"] != "night" and JournalQuests._picture(o) == null:
					bare_quests.append("%s: %s %s" % [id, o["kind"], o.get("target", "")])
	var smelt: QuestDefinition = QuestDefinition.by_id("tale_edric")
	log.quests[smelt.id] = {"state": "active", "steps": [1, 0, 0, 0, 0, 0, 0], "choice": ""}
	journal.quests.open_quest(smelt)
	var now: int = journal.quests._shown(smelt)
	journal.quests.open_step(0)
	var asked: int = journal.quests._shown(smelt)
	journal.quests.open_quest(QuestDefinition.by_id("bram_letter"))
	journal.quests.open_quest(smelt)
	_check("a click on a step shows it, a quest opened anew its step of now", now == 1 and asked == 0 and journal.quests._shown(smelt) == 1, "%d %d" % [now, asked])
	_check("every quest's page has its pictures", bare_quests.is_empty(), ", ".join(bare_quests))
	var one: QuestDefinition = QuestDefinition.by_id(journal.quests.ids_in(0)[0])
	journal.quests._open_tab(0)
	journal.quests.open_quest(one)
	log.tracked.clear()
	for k: int in 3:
		await process_frame
	var track: Rect2 = Rect2(QuestJournal.RX + QuestJournal.RW - 306, QuestJournal.H - 107, 132, 44)
	var pressed: bool = journal.quests.press(track.get_center())
	_check("Track on a quest's page tracks it", pressed and log.tracked.has(one.id), str(track))
	journal.open_half(1)
	for s: CollectionSet in sets:
		for i: int in s.entries.size():
			journal.sets.open_set(s, i)
			await process_frame
	journal.open_half(1)
	await process_frame
	journal.sets.press(Vector2(QuestJournal.RX + 300, 560))
	_check("a kind's card opens its first set", journal.sets.chosen != null and journal.half == 1)
	journal.quests.chosen = null
	journal._claim(beasts)
	_check("a set is claimed only once", not journal.feast.visible)
	all.taken.clear()
	journal._claim(beasts)
	for k: int in 3:
		await process_frame
	var feast: bool = journal.feast.visible
	var esc: InputEventAction = InputEventAction.new()
	esc.action = &"ui_cancel"
	esc.pressed = true
	journal._unhandled_input(esc)
	_check("claiming shows the feast, Esc leaves it and the journal stays open", feast and not journal.feast.visible and journal.is_open)
	journal.set_open(false)
	paused = false
	for node: Node in [journal, log, old, later, all, rewards, next, player]:
		node.queue_free()
	await process_frame


## The yard, what the stations know, making things by hand and in the window, the well, a slow meal.
func _test_crafting(world: ForestWorld) -> void:
	var kinds: Dictionary[String, StationDefinition] = StationDefinition.load_all()
	var player: Player3D = _add_player(world)
	var base: BaseBuilder = BaseBuilder.new()
	root.add_child(base)
	base.setup(world, player)
	var yard: WorldStations3D = WorldStations3D.new()
	root.add_child(yard)
	yard.setup(world, base)
	yard.stand_in_yard()
	yard.stand_in_yard()  # twice puts none up twice
	var home: Vector2 = world.scatter.sites["homestead"]
	var lost: PackedStringArray = []
	for s: CraftingStation3D in yard.stations:
		var front: Vector3 = s.global_position + s.global_basis.z * (s.definition.half_size.y + 0.9)
		if s.ground().distance_to(home) > 18.0 or not world.is_walkable(front.x, front.z) or CraftingStation3D.nearest(root.get_tree(), Vector2(front.x, front.z), 1.5) != s:
			lost.append(s.definition.id)
	_check("without the story all 11 stations stand by the homestead, each used from its front", yard.stations.size() == 11 and kinds.size() == 11 and lost.is_empty(), ", ".join(lost))

	var crafting: Crafting = Crafting.new()
	root.add_child(crafting)
	crafting.setup(player.inventory)
	var epics: Array[RecipeDefinition] = crafting.at_station("arcane_station")
	_check("the altar makes epic gear and only that", epics.size() > 15 and epics.all(func(r: RecipeDefinition) -> bool: return r.result.rarity == 3))
	var sources: Dictionary[String, bool] = {"water": true}
	for def: HarvestableDefinition in HarvestableDefinition.load_all() + HarvestableDefinition.load_all(HarvestableDefinition.GLOAM):
		sources[def.drop_item.id] = true
		for entry: LootEntry in def.extra_drops:
			sources[entry.item.id] = true
	for file: String in DirAccess.get_files_at("res://data/enemies"):
		for entry: LootEntry in (load("res://data/enemies/" + file) as EnemyDefinition).loot:
			sources[entry.item.id] = true
	for r: RecipeDefinition in crafting.recipes:
		sources[r.result.id] = true
	var bad: PackedStringArray = []
	var ids: Dictionary[String, bool] = {}
	for r: RecipeDefinition in crafting.recipes:
		if ids.has(r.id) or r.result == null or r.result.icon == null or r.ingredients.is_empty() or r.stations.is_empty():
			bad.append(r.id)
		ids[r.id] = true
		for item: ItemDefinition in r.ingredients:
			if not sources.has(item.id) or r.ingredients[item] < 1:
				bad.append("%s wants %s" % [r.id, item.id])
		for id: String in r.stations:
			if not kinds.has(id) and id != "hand" and not (id.begins_with("npc_") and NpcDefinition.by_id(id.trim_prefix("npc_")).craft() != null):
				bad.append("%s at %s" % [r.id, id])
	for id: String in kinds:
		if crafting.at_station(id).size() < 2 and not id in ["enchanting_table"]:
			bad.append(id + " knows too little")
	_check("every recipe can be made from things the world gives", crafting.recipes.size() >= 110 and bad.is_empty(), ", ".join(bad))

	var ingot: RecipeDefinition = crafting.recipe("copper_ingot")
	_check("no materials, no ingot", not crafting.craft(ingot) and player.inventory.get_amount("copper_ingot") == 0)
	player.inventory.add(_item("copper_ore"), 7)
	player.inventory.add(_item("coal"), 5)
	_check("7 ores and 5 coals make 3 ingots", crafting.times(ingot) == 3 and not crafting.craft(ingot, 4) and crafting.craft(ingot, 3)
		and player.inventory.get_amount("copper_ingot") == 3 and player.inventory.get_amount("copper_ore") == 1 and player.inventory.get_amount("coal") == 2)
	var sword: RecipeDefinition = crafting.recipe("forged_copper_sword")
	player.inventory.add(_item("copper_sword"))
	player.inventory.add(_item("leather"), 2)
	player.tools.select(player.tools.slots.find(_item("copper_sword")))
	_check("the sword in hand can become another", player.tools.selected_item() == _item("copper_sword") and crafting.craft(sword) and not player.tools.slots.has(_item("copper_sword"))
		and player.tools.selected_item() != null and player.tools.slots.has(_item("forged_copper_sword")))
	crafting.equipment = player.equipment
	player.equipment.equip_from(_slot_of(player.inventory, "scout_armor_hood"))
	player.inventory.add(_item("leather"), 2)
	player.inventory.add(_item("spider_silk"), 2)
	_check("what he wears becomes better on him", crafting.craft(crafting.recipe("reinforced_scout_hood")) and player.equipment.get_item("head") == _item("reinforced_scout_hood")
		and not player.inventory.has("reinforced_scout_hood") and not player.inventory.has("leather") and crafting.have(_item("scout_armor_hood")) == 0)
	var line: PackedStringArray = []
	for id: String in HeroOutfit.SETS:
		for piece: String in HeroOutfit.SETS[id]:
			var r: RecipeDefinition = crafting.recipe("%s_%s" % [id, piece])
			var made: ItemDefinition = r.result if r != null else null
			if made == null or r.stations[0] != ("arcane_station" if made.rarity == 3 else "armor_station") or (made.rarity > 0) != r.ingredients.keys().any(func(i: ItemDefinition) -> bool: return i.equipment != null and i.rarity == made.rarity - 1):
				line.append("%s_%s" % [id, piece])
			elif (made.equipment.set_bonus != null) != (made.rarity > 0) or (made.rarity > 0 and made.equipment.set_bonus.pieces.size() != 5):
				line.append("set of " + made.id)
	_check("60 pieces of armour, each tier made from the one before, the epic at the altar", line.is_empty(), ", ".join(line))
	while player.inventory.free_slots() > 0:
		player.inventory.put(player.inventory.free_place(), ItemStack.new(_item("pine_cone"), 1))
	while player.tools.slots.has(null):
		player.inventory.put(player.inventory.bar_at(player.tools.slots.find(null)), ItemStack.new(_item("bear_claw_dagger"), 1))
	var cape: RecipeDefinition = crafting.recipe("copper_dagger")
	player.inventory.remove("pine_cone", 3)
	player.inventory.add(_item("copper_ingot"), 50 - player.inventory.get_amount("copper_ingot"))  # a full stack of 50
	player.inventory.add(_item("leather"), 2)
	player.inventory.add(_item("wood"), 5)
	player.inventory.put(player.inventory.free_place(), ItemStack.new(_item("pine_cone"), 1))
	_check("a full backpack makes nothing and loses nothing", crafting.times(cape) == 2 and not crafting.craft(cape) and player.inventory.get_amount("copper_ingot") == 50)
	player.inventory.remove("leather", 1)
	_check("... unless the materials leave a place", crafting.craft(cape) and player.inventory.has("copper_dagger"))
	player.inventory.remove("pine_cone", player.inventory.get_amount("pine_cone"))
	player.inventory.remove("bear_claw_dagger", player.inventory.get_amount("bear_claw_dagger"))
	player.inventory.remove("copper_dagger")
	player.inventory.add(_item("copper_dagger"))
	_check("... or a key is free for it", player.tools.slots.has(_item("copper_dagger")))

	var window: CraftingWindow = CraftingWindow.new()
	root.add_child(window)
	window.setup(crafting, player)
	var forager: Forager3D = player.get_node("Forager")
	forager.station_used.connect(func(s: CraftingStation3D) -> void: window.open_at(s.definition))
	var bench: CraftingStation3D = yard.station("workbench")
	var at: Vector3 = bench.global_position + bench.global_basis.z * 1.4
	player.global_position = Vector3(at.x, world.height_at(at.x, at.z), at.z)
	await _ticks(6)
	_check("the workbench is offered", forager.offer.get("station") == bench)
	(player.input_provider as ScriptedInputProvider).press(InputProvider.INTERACT)
	await _ticks(3)
	_check("E opens it, the game waits", window.is_open and window.station.id == "workbench" and paused)
	for i: int in 20:
		await process_frame
	var heights: Dictionary[int, bool] = {}
	for id: String in kinds:
		window.station = kinds[id]
		window._opened()
		for r: RecipeDefinition in crafting.at_station(id):
			window.choose(r)
			await process_frame
			heights[int(window._sheet.size.y)] = true
	_check("the window keeps its size over all recipes", heights.size() == 1 and heights.keys()[0] < 900, str(heights.keys()))
	window.station = kinds["workbench"]
	window._opened()
	player.inventory.remove("wood", player.inventory.get_amount("wood"))
	player.inventory.add(_item("wood"), 10)
	window.choose(crafting.recipe("wood_plank"))
	window._step(999)
	for i: int in 3:
		await process_frame
	_check("Max asks for all there is", window.count == 5 and not window._make.disabled)
	_click(window._make.get_global_rect().get_center())
	for i: int in 3:
		await process_frame
	_check("the button makes 5 planks", player.inventory.get_amount("wood_plank") == 5 and not player.inventory.has("wood") and window._make.disabled)
	_click(window._rows[1].get_global_rect().get_center())
	await process_frame
	_check("a click chooses another recipe", window.chosen == window._rows[1].recipe)
	var key: InputEventKey = InputEventKey.new()
	key.physical_keycode = KEY_E
	key.pressed = true
	root.push_input(key)
	await process_frame
	_check("E closes it, the game goes on", not window.is_open and not paused)

	key.physical_keycode = KEY_C
	root.push_input(key)
	await process_frame
	_check("C opens the Crafting page: the campfire and the workbench, made by hand", window.is_open and window.station.id == "hand"
		and window._rows.map(func(r: RecipeRow) -> String: return r.recipe.id) == ["campfire", "workbench"])
	root.push_input(key)
	await process_frame
	_check("... and closes it", not window.is_open and not paused)

	var well: Vector2 = world.scatter.wells[0]
	player.global_position = Vector3(well.x, world.height_at(well.x, well.y + 1.9), well.y + 1.9)
	await _ticks(6)
	_check("the well is offered", forager.offer.has("well"), str(forager.offer.get("name", "")))
	(player.input_provider as ScriptedInputProvider).press(InputProvider.INTERACT)
	await _ticks(50)
	_check("it gives water", player.inventory.has("water"))
	player.inventory.add(_item("herb_stew"))
	player.health.apply_hit(_blow(player.health.max_health - 1))
	_check("a stew warms slowly", player.eat(_item("herb_stew")) and player.health.current == 1)
	await _ticks(60 * 4)
	_check("... a third of it after 4 s", player.health.current in [6, 7, 8], str(player.health.current))
	for n: Node in [window, crafting, yard, base, player]:
		n.queue_free()
	await physics_frame


func _drag(from: Control, to: Control) -> void:
	var a: Vector2 = from.get_global_rect().get_center()
	var b: Vector2 = to.get_global_rect().get_center()
	_mouse(a, MOUSE_BUTTON_LEFT, true)
	for i: int in 9:
		var move: InputEventMouseMotion = InputEventMouseMotion.new()
		move.position = a.lerp(b, i / 8.0)
		move.global_position = move.position
		move.relative = (b - a) / 8.0
		move.button_mask = MOUSE_BUTTON_MASK_LEFT
		root.push_input(move, true)
		await process_frame
	_mouse(b, MOUSE_BUTTON_LEFT, false)
	await process_frame


func _click(at: Vector2) -> void:
	_mouse(at, MOUSE_BUTTON_LEFT, true)
	_mouse(at, MOUSE_BUTTON_LEFT, false)
	await process_frame


func _mouse(at: Vector2, button: MouseButton, down: bool) -> void:
	var e: InputEventMouseButton = InputEventMouseButton.new()
	e.position = at
	e.global_position = at
	e.button_index = button
	e.button_mask = MOUSE_BUTTON_MASK_LEFT if down else 0
	e.pressed = down
	root.push_input(e, true)


func _test_enemy_kit() -> void:
	var bad: PackedStringArray = []
	var n: int = 0
	for f: String in DirAccess.get_files_at("res://data/enemies"):
		if not f.ends_with(".tres"):
			continue
		n += 1
		var def: EnemyDefinition = load("res://data/enemies/" + f)
		var model: Node = (load(def.model_3d) as PackedScene).instantiate()
		var anim: AnimationPlayer = model.find_child("AnimationPlayer", true, false)
		var clips: Array[StringName] = [&"idle", &"walk", &"run", &"hurt", &"die"]
		if def.temper in ["aggressive", "neutral"]:
			clips.append(def.attack_anim_3d)
		if def.special != "none":
			clips.append(def.special_anim)
		if def.pastime != &"":
			clips.append(def.pastime)
		for clip: StringName in clips:
			if anim == null or not anim.has_animation(clip):
				bad.append("%s: no %s" % [def.id, clip])
		if def.id + ".tres" != f or def.loot.is_empty() or def.loot.any(func(l: LootEntry) -> bool: return l.item == null):
			bad.append("%s: id or loot" % f)
		model.free()
	_check("45 enemies with animated models and loot, 22 of them of the Gloamfields", n == 45 and bad.is_empty(), "%d; %s" % [n, ", ".join(bad)])


func _test_tempers(world: ForestWorld) -> void:
	var player: Player3D = PLAYER_SCENE.instantiate() as Player3D
	player.world = world
	root.add_child(player)
	var sp: Vector3 = world.spawn_point()
	player.global_position = sp
	await physics_frame
	# Timid: runs when someone is near. Skittish: only once hurt. Neutral: fights once hurt.
	var rabbit: Enemy3D = _spawn_enemy(world, load("res://data/enemies/rabbit.tres"), player, sp + Vector3(4.0, 0.0, 0.0))
	var deer: Enemy3D = _spawn_enemy(world, load("res://data/enemies/deer.tres"), player, sp + Vector3(0.0, 0.0, 7.0))
	var boar: Enemy3D = _spawn_enemy(world, load("res://data/enemies/wild_boar.tres"), player, sp + Vector3(0.0, 0.0, -7.0))
	for i: int in 50:
		await physics_frame
	_check("a rabbit runs from the player", rabbit.state == Enemy3D.State.FLEE and rabbit.global_position.distance_to(player.global_position) > 5.0)
	_check("deer and boar mind their own business", deer.state in [Enemy3D.State.IDLE, Enemy3D.State.WANDER]
		and boar.state in [Enemy3D.State.IDLE, Enemy3D.State.WANDER])
	deer.receive_hit(HitInfo.new(1, Vector2(sp.x, sp.z), 0.0, player))
	boar.receive_hit(HitInfo.new(1, Vector2(sp.x, sp.z), 0.0, player))
	for i: int in 40:
		await physics_frame
	_check("a hurt deer flees, a hurt boar charges", deer.state == Enemy3D.State.FLEE and boar.is_hostile())
	_check("the wand prefers who fights", Enemy3D.worst([deer, boar] as Array[Enemy3D]) == boar)
	for e: Enemy3D in [rabbit, deer, boar]:
		e.queue_free()
	# The venom of a spider, the roots of a treant, the stomp of a guardian.
	for spec: Array in [["giant_spider", 2.0], ["corrupted_treant", 6.0], ["ancient_guardian", 2.4], ["giant_bear", 2.4], ["forest_bandit", 7.0], ["alpha_wolf", 3.0], ["forest_slime", 2.0]]:
		player.revive(sp)
		for i: int in 40:
			await physics_frame
		var e: Enemy3D = _spawn_enemy(world, load("res://data/enemies/%s.tres" % spec[0]), player, sp + Vector3(spec[1], 0.0, 0.0))
		var poisoned: bool = false
		var slowed: bool = false
		var t: int = 0
		while t < 420 and not player.is_dead():
			await physics_frame
			t += 1
			poisoned = poisoned or player.status.poison_left > 0
			slowed = slowed or player.status.speed_scale() < 1.0
		var ok: bool = player.is_dead() or player.health.current < 20
		if spec[0] == "giant_spider":
			ok = ok and poisoned
		if spec[0] in ["corrupted_treant"]:
			ok = ok and slowed
		_check("%s hurts the player" % spec[0], ok, "hp %d, poison %s, slow %s" % [player.health.current, poisoned, slowed])
		e.queue_free()
	player.queue_free()
	await physics_frame


## The White Stag: one at a time, now and then near the player, runs, leaves the Enchanting Stone, melts away.
func _test_enchanting(world: ForestWorld) -> void:
	var player: Player3D = PLAYER_SCENE.instantiate() as Player3D
	player.world = world
	root.add_child(player)
	player.global_position = Vector3(0, world.height_at(0, 0), 0)
	await physics_frame
	await process_frame
	var inv: Inventory = player.inventory
	var stone: ItemDefinition = ItemDefinition.by_id("enchanting_stone")
	var sword: ItemDefinition = ItemDefinition.by_id("iron_sword")
	var had: Array[ItemDefinition] = player.tools.slots
	for i: int in inv.all_size():
		inv.put(i, null)
	inv.put(0, ItemStack.new(stone, 12))
	inv.put(5, ItemStack.new(sword, 1))
	inv.put(6, ItemStack.new(ItemDefinition.by_id("wood"), 3))
	var axe: ItemDefinition = null
	for item: ItemDefinition in had:
		if item != null and item.weapon != null and item.weapon.kind == "tool":
			axe = item
	inv.put(7, ItemStack.new(axe, 1) if axe != null else null)
	_check("the stone goes into a weapon", inv.enchant(0, 5) and inv.get_slot(5).enchant == 1 and inv.get_amount("enchanting_stone") == 11)
	_check("not into wood, a tool or another stone", not inv.can_enchant(0, 6) and (axe == null or not inv.can_enchant(0, 7)) and not inv.can_enchant(0, 0))
	for k: int in 12:
		inv.enchant(0, 5)
	_check("up to +9 and no further (the rest of the stones stay)", inv.get_slot(5).enchant == 9 and inv.get_amount("enchanting_stone") == 3,
		"+%d, %d stones" % [inv.get_slot(5).enchant, inv.get_amount("enchanting_stone")])
	inv.sort()
	var after: int = inv.slot_of("iron_sword")
	_check("sorting keeps the level", after >= 0 and inv.get_slot(after).enchant == 9)
	var later: Inventory = Inventory.new()
	root.add_child(later)
	later.load_state(JSON.parse_string(JSON.stringify(inv.save_state())))
	_check("the level is saved", later.enchant_of("iron_sword") == 9 and later.enchant_of("wood") == 0)
	later.queue_free()
	player.tools.bind(0, sword)
	player.tools.select(0)
	await process_frame
	await process_frame
	var lit: bool = false
	for n: Node in player.held_tool().find_children("*", "", true, false) if player.held_tool() != null else []:
		lit = lit or n is EnchantGlow3D and (n as EnchantGlow3D).level == 9
	_check("the weapon in hand shines with its level", lit)
	_check("its name shows it", sword.named(9) == "Iron Sword +9" and sword.named(0) == "Iron Sword", sword.named(9))
	player.queue_free()
	await process_frame


func _test_white_stag(world: ForestWorld) -> void:
	var player: Player3D = PLAYER_SCENE.instantiate() as Player3D
	player.world = world
	root.add_child(player)
	var at: Vector2 = Vector2(260, 330)  # somewhere in the new land
	player.global_position = Vector3(at.x, world.height_at(at.x, at.y), at.y)
	var s: SpiritStag3D = SpiritStag3D.new()
	root.add_child(s)
	s.setup(world, player)
	await physics_frame
	_check("the White Stag does not come at once", s.stag() == null and s.rest > 0.0)
	var meetings: float = SpiritStag3D.REST + SpiritStag3D.CHECK / SpiritStag3D.CHANCE
	_check("it comes now and then (for testing about every 5 minutes)", meetings > 200.0 and meetings < 1200.0, "%.0f s" % meetings)
	_check("it comes near the player", s.appear_now())
	var w: Enemy3D = s.stag()
	var d: float = w.ground().distance_to(at) if w else -1.0
	_check("... some way off, alone, pale and lit", w != null and d >= SpiritStag3D.APPEAR_NEAR - 1.0 and d <= SpiritStag3D.APPEAR_FAR + 1.0
		and not s.appear_now() and w.spirit_glow != null and w.definition.elite, "%.1f m" % d)
	var stone: LootEntry = w.definition.loot_for("enchanting_stone")
	_check("it runs from people and always leaves an Enchanting Stone", w.definition.temper == "timid" and stone != null and stone.chance >= 1.0)
	_check("a beginner on foot is faster than it", w.definition.chase_speed_3d <= player.max_speed * 0.85, "%.1f of %.1f m/s" % [w.definition.chase_speed_3d, player.max_speed])
	var hunt: float = await _hunt_stag(world, at)
	_check("... and with the first sword runs it down", hunt > 0.0 and hunt < 40.0, "%.0f s" % hunt)
	var hit: HitInfo = HitInfo.new()
	hit.damage = 999
	hit.source_position = at
	w.receive_hit(hit)
	await physics_frame
	var dropped: bool = s.get_children().any(func(n: Node) -> bool: return n is ResourceDrop3D and (n as ResourceDrop3D).item.id == "enchanting_stone")
	_check("felled, it leaves the stone and stays away a while", dropped and s.stag() == null and s.rest >= SpiritStag3D.REST - 1.0)
	s.rest = 0.0
	s.appear_now()
	var second: Enemy3D = s.stag()
	s._here = 0.0
	for i: int in 3:
		await physics_frame
	s.called = at + Vector2(20.0, 0.0)
	s._call_rest = 0.0
	s.rest = 999.0
	for i: int in 3:
		await physics_frame
	var by_call: Enemy3D = s.stag()
	_check("a quest calls it to a place: there it comes surely, whatever its rest", by_call != null and by_call.ground().distance_to(s.called) <= SpiritStag3D.CALL_ROUND + 1.0 and by_call.ground().distance_to(at) >= 20.0)
	s.called = Vector2.INF
	s._fade(by_call)
	_check("if nobody comes it melts away", second != null and s.stag() == null and s.rest >= SpiritStag3D.REST - 1.0)
	var later: SpiritStag3D = SpiritStag3D.new()
	root.add_child(later)
	later.setup(world, player)
	later.load_state(JSON.parse_string(JSON.stringify(s.save_state())))
	_check("a saved journey keeps how long it stays away", absf(later.rest - s.rest) < 1.0)
	later.queue_free()
	s.queue_free()
	player.queue_free()
	await physics_frame


## A beginner with the first sword and no talents runs after the stag; returns the seconds until it falls (-1 = it got away).
func _hunt_stag(world: ForestWorld, from: Vector2) -> float:
	var player: Player3D = _add_player(world)
	player.global_position = Vector3(from.x, world.height_at(from.x, from.y), from.y)
	player.reset_physics_interpolation()
	for i: int in 3:
		await physics_frame
	player.tools.select(player.tools.slots.find(_item("short_sword")))
	var keys: ScriptedInputProvider = player.input_provider as ScriptedInputProvider
	var s: SpiritStag3D = SpiritStag3D.new()
	root.add_child(s)
	s.setup(world, player)
	s.appear_now()
	var w: Enemy3D = s.stag()
	for k: int in 16:  # already in sight, not a long walk away
		var p: Vector2 = from + Vector2.from_angle(TAU * k / 16.0) * 12.0
		if world.is_walkable(p.x, p.y):
			w.global_position = Vector3(p.x, world.height_at(p.x, p.y), p.y)
			w.home = w.global_position
			break
	var time: float = -1.0
	var was: Vector2 = from
	var round_it: float = 0.0  # going round a tree he ran into
	for i: int in 60 * Engine.physics_ticks_per_second:
		if not is_instance_valid(w) or w.is_dead():
			time = float(i) / Engine.physics_ticks_per_second
			break
		var to: Vector2 = w.ground() - Vector2(player.global_position.x, player.global_position.z)
		var me: Vector2 = Vector2(player.global_position.x, player.global_position.z)
		if i % 20 == 19:
			if me.distance_to(was) < 0.6 and to.length() > 2.2:
				round_it = 1.2 if round_it <= 0.0 else -round_it
			else:
				round_it = 0.0
			was = me
		keys.set_move_vector(to.normalized().rotated(round_it))
		keys.hold(InputProvider.ATTACK, to.length() < 2.2)
		await physics_frame
	s.queue_free()
	player.queue_free()
	await physics_frame
	return time


## Animals and monsters live where they should, those far away sleep.
func _test_wildlife(world: ForestWorld) -> void:
	var player: Player3D = PLAYER_SCENE.instantiate() as Player3D
	player.world = world
	root.add_child(player)
	player.global_position = world.spawn_point()
	var wild: WildSpawns3D = WildSpawns3D.new()
	wild.lazy = true
	root.add_child(wild)
	wild.setup(world, player)
	for band: int in wild._waiting.keys():  # the forest's only: thousands more would take minutes to make (_test_gloam_life)
		if wild.camps[band].x > ForestTerrain.WIDE:
			wild._waiting.erase(band)
	wild.enemies()
	var wanted: int = 0
	var elites: Dictionary = {}
	var kinds: Dictionary = {}
	for g: SpawnGroup in wild.groups:
		wanted += 1 + (0 if g.alone else (world.scatter.outskirts.get(g.place, []) as Array).size()) if g.place != "" else g.bands
	for site: Dictionary in world.scatter.wild_sites:
		if site["at"].x > ForestTerrain.WIDE:
			continue
		wanted += 1 if not (site["band"] as Array).is_empty() and site["band"] != WildSiteLayouts.GOBLINS else 0
	var in_forest: int = wild.camps.filter(func(c: Vector2) -> bool: return c.x < ForestTerrain.WIDE).size()
	_check("every band of the forest found its place", in_forest == wanted, "%d of %d" % [in_forest, wanted])
	var small: PackedStringArray = []
	for g: SpawnGroup in wild.groups:
		if g.members.any(func(d: EnemyDefinition) -> bool: return d.id in ["forest_bandit", "forest_goblin"]) and g.members.size() < 4:
			small.append(g.id)
	_check("every camp of bandits or goblins has at least four", small.is_empty(), ", ".join(small))
	var hares: int = 0
	for i: int in wild.camps.size():
		if wild.camps[i].distance_to(Vector2(world.spawn_point().x, world.spawn_point().z)) < 80.0 and (wild._members[i] as Array).all(func(d: EnemyDefinition) -> bool: return d.id == "rabbit"):
			hares += 1
	_check("hares live close to home (the Prologue hunts two)", hares >= 6, str(hares))
	var near_danger: int = 0
	var in_rock: PackedStringArray = []
	var sp: Vector2 = Vector2(world.spawn_point().x, world.spawn_point().z)
	var awake: int = 0
	for e: Enemy3D in wild.enemies():
		if e.home.x > ForestTerrain.WIDE:  # _test_gloam_life
			continue
		kinds[e.definition.id] = true
		if e.definition.elite:
			elites[e.definition.id] = elites.get(e.definition.id, []) + [WorldPlaces.at(e.ground(), 2.0, true)]
		if e.definition.temper == "aggressive" and e.ground().distance_to(sp) < 35.0:
			near_danger += 1
		if not wild._open_ground(e.ground(), 0.1):
			in_rock.append("%s at %s" % [e.definition.id, e.ground()])
		awake += 1 if e.is_in_group(Enemy3D.AWAKE) else 0
	_check("19 kinds of creatures live in the wild (the goblin shaman since the copper mine, Garrick Vane since Chapter II)", kinds.size() == 19, str(kinds.size()))
	_check("elites rule their places", elites == {"alpha_wolf": ["wolf_territory", "moonfang_den"], "giant_bear": ["bear_territory", "grizzly_dell"], "ancient_guardian": ["ancient_ruins", "fallen_spires"],
		"elder_treant": ["bone_glade", "blight_gate", "hollow_giant", "thornheart", "weeping_pools", "withered_circle"], "goblin_shaman": ["copper_mine"], "bandit_captain": ["cutthroat_camp"]}, str(elites))
	var strangers: PackedStringArray = []
	var treants: int = 0
	for e: Enemy3D in wild.enemies():
		if world.terrain.taint(e.ground()) > 0.8:
			treants += 1
			if not e.definition.id in ["blighted_treant", "elder_treant"]:
				strangers.append("%s at %s" % [e.definition.id, e.ground()])
	_check("only blighted treants live in the Corrupted Forest", treants >= 50 and strangers.is_empty(), "%d; %s" % [treants, ", ".join(strangers)])
	var bark: LootEntry = (load("res://data/enemies/blighted_treant.tres") as EnemyDefinition).loot_for("ancient_bark")
	var elder: EnemyDefinition = load("res://data/enemies/elder_treant.tres")
	_check("treants always give bark, the elder ones primal essence too", bark.chance >= 1.0 and elder.loot_for("ancient_bark").chance >= 1.0 and elder.loot_for("primal_essence").chance >= 1.0)
	_check("no wild danger at the spawn", near_danger == 0, str(near_danger))
	_check("nobody stands in a rock", in_rock.is_empty(), ", ".join(in_rock))
	_check("creatures far away sleep", awake < wild.enemies().size() / 3, "%d of %d awake" % [awake, wild.enemies().size()])
	# The wolf pack comes to life when someone walks in, the alpha too.
	var c: Vector2 = WorldPlaces.centre("wolf_territory")
	player.global_position = Vector3(c.x, world.height_at(c.x, c.y + 8.0), c.y + 8.0)
	for i: int in 90:
		player.health.reset()
		await physics_frame
	var hunting: int = 0
	var alpha: bool = false
	for e: Enemy3D in wild.enemies():
		if e.definition.id in ["wolf", "alpha_wolf"] and e.is_hostile():
			hunting += 1
			alpha = alpha or e.definition.elite
	_check("the whole pack hunts with its alpha", hunting >= 5 and alpha, "%d wolves" % hunting)
	wild.queue_free()
	player.queue_free()
	await physics_frame


## Everything placed comes from the Wildwood kit.
## What grows far out, and the closed ring of rocks round the Ancient Grove.
func _test_grove(world: ForestWorld) -> void:
	var spawn: Vector2 = Vector2(world.spawn_point().x, world.spawn_point().z)
	var nearest: Dictionary[String, float] = {}
	var count: Dictionary[String, int] = {}
	var blooms: int = 0
	var in_grove: int = 0
	var elders: int = 0
	for t: Dictionary in world.harvest.targets:
		var id: String = (t["def"] as HarvestableDefinition).id
		count[id] = count.get(id, 0) + 1
		nearest[id] = minf(nearest.get(id, INF), spawn.distance_to(t["pos"]))
		blooms += 1 if id == "forest_bloom" and world.terrain.taint(t["pos"]) > 0.4 else 0
		in_grove += 1 if WorldPlaces.at(t["pos"]) == "ancient_grove" else 0
		elders += 1 if id == "elder_tree" and world.terrain.taint(t["pos"]) > 0.4 else 0
	_check("hardwood trees stand only far from the middle", count.get("old_ironwood", 0) >= 40 and nearest["old_ironwood"] > 180.0, "%d, the nearest %.0f m" % [count.get("old_ironwood", 0), nearest.get("old_ironwood", 0.0)])
	_check("mooncaps and forest blooms grow, the blooms most in the Corrupted Forest, none in the grove", count.get("mooncap", 0) >= 12 and count.get("forest_bloom", 0) > blooms and blooms >= 20 and in_grove == 0, "%d mooncaps, %d blooms, %d of them in the blight" % [count.get("mooncap", 0), count.get("forest_bloom", 0), blooms])
	_check("elder trees only in the Corrupted Forest", elders >= 8 and count.get("elder_tree", 0) == elders, "%d of %d" % [elders, count.get("elder_tree", 0)])
	var givers: PackedStringArray = []
	for def: HarvestableDefinition in HarvestableDefinition.load_all():
		if (def.drop_item != null and def.drop_item.id == "hardwood") or def.extra_drops.any(func(l: LootEntry) -> bool: return l.item.id == "hardwood"):
			givers.append(def.id)
	_check("only the old trees give hardwood", givers == PackedStringArray(["old_ironwood"]), ", ".join(givers))
	var hollow: Vector2 = WorldPlaces.centre("guardian_hollow")
	var grove: Vector2 = WorldPlaces.centre("ancient_grove")
	_check("the Guardian waits at the edge of the map", ForestTerrain.TOP + hollow.y < 70.0 and ForestTerrain.TOP + grove.y < 30.0)
	_check("the hollow can be walked into, the grove only through its gate", _flood(world, hollow, true) and not _flood(world, grove, true) and _flood(world, grove, false))


## Is there a way from `from` out into the forest? `sealed`: with the thorns in the gate.
func _flood(world: ForestWorld, from: Vector2, sealed: bool) -> bool:
	const STEP: float = 0.5
	const SIDE: float = 58.0
	var gate: Vector2 = WorldPlaces.centre("guardian_hollow") + GuardianLayouts.SEAL_AT
	var blocked: Dictionary[Vector2i, bool] = {}
	for o: Vector3 in world.scatter.obstacles:
		if Vector2(o.x, o.y).distance_to(gate) < SIDE * 1.6:
			var r: float = o.z + 0.3
			for x: int in range(floori((o.x - r) / STEP), ceili((o.x + r) / STEP) + 1):
				for z: int in range(floori((o.y - r) / STEP), ceili((o.y + r) / STEP) + 1):
					if Vector2(x, z).distance_to(Vector2(o.x, o.y) / STEP) * STEP < r:
						blocked[Vector2i(x, z)] = true
	var seen: Dictionary[Vector2i, bool] = {}
	var open: Array[Vector2i] = []
	for x: int in range(-8, 9):  # somewhere free near the middle
		for z: int in range(-8, 9):
			var c: Vector2i = Vector2i((from / STEP).round()) + Vector2i(x, z)
			if not blocked.has(c):
				open.append(c)
				seen[c] = true
	while not open.is_empty():
		var c: Vector2i = open.pop_back()
		for d: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
			var n: Vector2i = c + d
			var p: Vector2 = Vector2(n) * STEP
			if seen.has(n) or blocked.has(n) or not world.is_walkable(p.x, p.y):
				continue
			if sealed and absf(p.x - gate.x) < GuardianHollow3D.SEAL_SIZE.x * 0.5 + 0.3 and absf(p.y - gate.y) < GuardianHollow3D.SEAL_SIZE.z * 0.5 + 0.3:
				continue
			if maxf(absf(p.x - gate.x), absf(p.y - gate.y)) > SIDE:
				return true
			seen[n] = true
			open.append(n)
	return false


## The boss: sleeps, wakes, hurts, calls for help, gives up, falls for good, and the gate opens.
func _test_guardian(world: ForestWorld) -> void:
	var player: Player3D = _add_player(world)
	var hollow: GuardianHollow3D = GuardianHollow3D.new()
	root.add_child(hollow)
	hollow.setup(world, player)
	var boss: Guardian3D = hollow.guardian
	var c: Vector2 = WorldPlaces.centre("guardian_hollow")
	var rim: Vector3 = Vector3(c.x, world.height_at(c.x, c.y + 16.0), c.y + 16.0)
	var away: Vector3 = Vector3(c.x, world.height_at(c.x, c.y + 34.0), c.y + 34.0)
	player.global_position = rim
	for i: int in 90:
		await physics_frame
	_check("the Guardian sleeps until somebody comes near", boss.state == Enemy3D.State.IDLE and not hollow.is_open() and not hollow.fallen)
	var seen: Dictionary[StringName, bool] = {}
	var least: int = player.health.max_health
	boss.attacked.connect(func(_e: Enemy3D) -> void: seen[boss._move_now] = true)
	player.global_position = Vector3(c.x, world.height_at(c.x, c.y + 3.0), c.y + 3.0)
	for i: int in 1700:
		if i == 900:  # a little farther off
			player.global_position = Vector3(c.x, world.height_at(c.x, c.y + 12.0), c.y + 12.0)
		least = mini(least, player.health.current)
		player.health.reset()
		await physics_frame
	_check("it wakes with a roar, strikes, stamps and calls roots", seen.size() == 4 and least < player.health.max_health, "%s, hp %d" % [seen.keys(), least])
	_check("nothing scares or staggers it", boss.is_hostile() and boss.phase == 0)
	# The blows have pushed him outwards all the time; past the leash (23 m) it would give up and be whole again.
	player.global_position = Vector3(c.x, world.height_at(c.x, c.y + 12.0), c.y + 12.0)
	boss.receive_hit(_blow(110))
	for i: int in 400:
		player.health.reset()
		await physics_frame
	_check("at two thirds of its health it calls for help", boss.phase == 1 and hollow.enemies().size() == 3, "phase %d, %d alive, lv %d, hp %d/%d" % [boss.phase, hollow.enemies().size(), boss.level, boss.health.current, boss.health.max_health])
	player.global_position = away
	for i: int in 240:
		player.global_position = away
		await physics_frame
	_check("who runs away finds it whole and alone", boss.health.current == boss.health.max_health and boss.phase == 0 and hollow.enemies().size() == 1)
	player.global_position = rim
	boss.receive_hit(_blow(1000))
	await physics_frame
	var loot: PackedStringArray = []
	for n: Node in hollow.get_children():
		if n is ResourceDrop3D and not loot.has((n as ResourceDrop3D).item.id):
			loot.append((n as ResourceDrop3D).item.id)
	_check("it leaves the Forest Heart and its other treasures", ["forest_heart", "ancient_bark", "spirit_essence", "ancient_fragment", "guardian_seed", "forest_guardian_trophy"].all(func(id: String) -> bool: return loot.has(id)) and loot.size() <= 7, ", ".join(loot))  # a 7th may be a find of his level (LevelFinds)
	_check("the gate opens when it falls", hollow.is_open() and hollow.fallen)
	for i: int in 420:
		await physics_frame
	_check("the thorns are gone", hollow.get_node_or_null("Seal") == null)
	var state: Dictionary = JSON.parse_string(JSON.stringify(hollow.save_state()))
	hollow.queue_free()
	var later: GuardianHollow3D = GuardianHollow3D.new()
	root.add_child(later)
	later.setup(world, player)
	later.load_state(state)
	await physics_frame
	_check("in a saved journey it stays fallen and the gate open", later.enemies().is_empty() and later.is_open() and later.fallen)
	later.queue_free()
	player.queue_free()
	await physics_frame


func _test_kit(wild: ForestWorld) -> void:
	var wc: Dictionary = wild.scatter.counts
	_check("homesteads and ruins built", wc.get("hut", 0) >= 6 and wc.get("ruin_wall", 0) >= 4
		and wc.get("standing_stone", 0) >= 6, "%d huts, %d walls" % [wc.get("hut", 0), wc.get("ruin_wall", 0)])
	var wild_ok: bool = true
	for fam: String in wc:
		if not wild.scatter.families.has(fam) and not fam.begins_with("item:"):
			wild_ok = false
			print("    not in the kit: ", fam)
	_check("every placed family exists in the kit", wild_ok)


## The creature models (not in the world yet): all there, light, real size, standing on the ground.
## 7 minerals and 12 plants to gather, 3 variants each.
func _test_resource_kit() -> void:
	var ores: PackedStringArray = ["ore_stone", "ore_flint", "ore_coal", "ore_copper", "ore_iron", "ore_crystal", "ore_ancient"]
	var herbs: PackedStringArray = ["greenleaf", "bloodroot", "moonflower", "glowcap", "sunpetal", "thornweed", "frost_fern",
		"wild_berry", "white_blossom", "nightshade", "spirit_bloom", "ancient_flower"]
	var catalog: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/source_models/wildwood/catalog.json"))
	var paths: Dictionary = {}  # path -> [min size, max size]
	var bad: PackedStringArray = []
	for family: String in ores + herbs:
		for v: int in 3:
			var id: String = "%s_%02d" % [family, v + 1]
			paths["wildwood/" + id] = [0.9, 3.2] if ores.has(family) else [0.2, 1.8]
			if catalog.get(id, "") != ("ore" if ores.has(family) else "herb"):
				bad.append(id + " not in the catalog")
	for path: String in paths:
		var scene: PackedScene = load("res://assets/source_models/%s.gltf" % path) as PackedScene
		if scene == null:
			bad.append(path + " missing")
			continue
		var model: Node = scene.instantiate()
		var mi: MeshInstance3D = model.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
		var size: float = mi.mesh.get_aabb().get_longest_axis_size()
		var triangles: int = floori(mi.mesh.get_faces().size() / 3.0)
		if size < paths[path][0] or size > paths[path][1] or triangles > 8000:
			bad.append("%s (%.2f m, %d tris)" % [path, size, triangles])
		model.free()
	_check("resource kit: %d minerals and plants" % paths.size(), bad.is_empty(), ", ".join(bad))


## The 30 raw materials (Content Bible, chapter 2): a light model for the ground and an icon each.
func _test_item_kit() -> void:
	var ids: PackedStringArray = ["wood", "wooden_log", "branch", "bark", "resin", "plant_fiber", "dry_grass", "pine_cone",
		"stone", "flint", "coal", "copper_ore", "iron_ore", "crystal_shard", "ancient_stone",
		"raw_meat", "animal_hide", "small_hide", "wolf_pelt", "bear_hide", "animal_bone", "feather", "spider_silk", "venom_sac",
		"monster_essence", "ancient_fragment", "slime_gel", "ancient_bark", "treant_core", "guardian_core",
		"leather", "copper_ingot", "iron_ingot", "wood_plank", "monster_glue",
		"ring_of_vitality", "hunters_pendant", "forest_amulet", "ancient_ring", "goblins_lucky_coin", "guardians_heart", "explorers_map"]
	var bad: PackedStringArray = []
	for id: String in ids:
		var scene: PackedScene = load("res://assets/source_models/items/%s.gltf" % id) as PackedScene
		var icon: Texture2D = load("res://assets/icons/%s.png" % id) as Texture2D
		if scene == null or icon == null or icon.get_size() != Vector2(128, 128):
			bad.append(id + " has no model or icon")
			continue
		var model: Node = scene.instantiate()
		var mesh: Mesh = (model.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh
		var size: float = mesh.get_aabb().get_longest_axis_size()
		if size < 0.1 or size > 1.5 or mesh.get_faces().size() > 3 * 6000:
			bad.append("%s (%.2f m)" % [id, size])
		model.free()
	_check("item kit: %d materials and finds with icons" % ids.size(), bad.is_empty(), ", ".join(bad))


## The crafting stations: all there, standing on the ground, life-sized and light.
func _test_stations() -> void:
	var ids: PackedStringArray = ["workbench", "campfire", "furnace", "tanning_rack", "alchemy_table", "enchanting_table", "cooking_station", "weapon_station", "armor_station", "arcane_station", "builder_bench"]
	var bad: PackedStringArray = []
	for id: String in ids:
		var scene: PackedScene = load("res://assets/source_models/stations/%s.gltf" % id) as PackedScene
		if scene == null:
			bad.append(id + " has no model")
			continue
		var model: Node = scene.instantiate()
		var mesh: Mesh = (model.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh
		var box: AABB = mesh.get_aabb()
		if box.position.y < -0.2 or box.position.y > 0.01 or box.end.y < 0.8 or box.end.y > 2.3 or box.get_longest_axis_size() > (4.0 if id == "builder_bench" else 3.0) or mesh.get_faces().size() > 3 * 11000:
			bad.append("%s %s" % [id, box])
		model.free()
	_check("%d crafting stations" % ids.size(), bad.is_empty(), ", ".join(bad))


## Chests: a body on the ground and a lid that turns on its back edge.
func _test_chests() -> void:
	var bad: PackedStringArray = []
	for id: String in ["wooden_chest", "bandit_chest", "ancient_chest", "boss_chest"]:
		var chest: Node = (load("res://assets/source_models/chests/%s.gltf" % id) as PackedScene).instantiate()
		var body: MeshInstance3D = chest.find_child("Body", true, false) as MeshInstance3D
		var lid: MeshInstance3D = chest.find_child("Lid", true, false) as MeshInstance3D
		if body == null or lid == null or lid.position.y < 0.3 or lid.position.z > -0.2:
			bad.append(id + " has no hinged lid")
		elif body.mesh.get_faces().size() + lid.mesh.get_faces().size() > 3 * 18000:
			bad.append(id + " is too heavy")
		chest.free()
	_check("4 chests with hinged lids", bad.is_empty(), ", ".join(bad))


## Weapons, arrows and shields: a model and an icon for each, true size, held at the origin.
func _test_weapon_kit() -> void:
	var lengths: Dictionary[String, Vector2] = {"sword": Vector2(0.8, 1.2), "forestblade": Vector2(0.9, 1.3), "dagger": Vector2(0.35, 0.65), "spear": Vector2(1.6, 2.3), "bow": Vector2(1.2, 1.7),
		"staff": Vector2(1.5, 2.3), "wand": Vector2(0.4, 0.8), "arrow": Vector2(0.65, 0.85), "shield": Vector2(0.6, 1.1),
		"club": Vector2(0.7, 1.2), "bonecrusher": Vector2(0.8, 1.3), "maul": Vector2(0.9, 1.5), "blade": Vector2(0.9, 1.3), "fang": Vector2(0.4, 0.7)}
	var ids: PackedStringArray = ["wooden_sword", "stone_sword", "copper_sword", "iron_sword", "forestblade", "copper_dagger", "iron_dagger", "bone_dagger", "bone_spear", "bear_claw_dagger",
		"wooden_bow", "hunter_bow", "wooden_staff", "forest_staff", "shaman_wand", "wooden_arrow", "stone_arrow", "iron_arrow", "poison_arrow", "wooden_shield", "reinforced_shield", "iron_shield",
		"wooden_club", "reinforced_club", "bonecrusher", "guardian_maul", "forged_copper_sword", "ironbark_sword", "guardian_blade", "forged_copper_dagger", "ironbark_dagger", "guardian_fang",
		"hunting_bow", "reinforced_bow", "stalker_bow", "forestheart_bow", "wooden_wand", "reinforced_wand", "wildwood_wand", "forestheart_wand", "runed_staff", "ancient_staff", "forestheart_staff",
		"bone_shield", "reinforced_bone_shield", "ironwood_shield", "guardian_shield"]
	var bad: PackedStringArray = []
	for id: String in ids:
		var scene: PackedScene = load("res://assets/source_models/weapons/%s.gltf" % id) as PackedScene
		var icon: Texture2D = load("res://assets/icons/%s.png" % id) as Texture2D
		if scene == null or icon == null or icon.get_size() != Vector2(128, 128):
			bad.append(id + " has no model or icon")
			continue
		var model: Node = scene.instantiate()
		var mesh: Mesh = (model.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh
		var box: AABB = mesh.get_aabb()
		var span: Vector2 = lengths[id.get_slice("_", id.get_slice_count("_") - 1)]
		var size: float = box.get_longest_axis_size()
		if size < span.x or size > span.y or not box.grow(0.08).has_point(Vector3.ZERO) or mesh.get_faces().size() > 3 * 11100:
			bad.append("%s %s" % [id, box])
		model.free()
	_check("weapon kit: %d weapons, arrows and shields with icons" % ids.size(), bad.is_empty(), ", ".join(bad))


## Each armour piece goes onto the hero's bones, hides the clothes it covers and comes off again.
func _test_armor() -> void:
	var hero: Node3D = (load("res://assets/source_models/hero/wanderer.gltf") as PackedScene).instantiate()
	var skeleton: Skeleton3D = hero.find_child("Skeleton3D", true, false) as Skeleton3D
	var bad: PackedStringArray = []
	var triangles: int = 0
	for id: String in HeroOutfit.PIECES:
		HeroOutfit.dress(hero, [id])
		var worn: MeshInstance3D = skeleton.get_node_or_null(id) as MeshInstance3D
		if worn == null or worn.skin == null or load("res://assets/icons/%s.png" % id) == null:
			bad.append(id + " has no skinned mesh or icon")
			continue
		triangles = maxi(triangles, floori(worn.mesh.get_faces().size() / 3.0))
		for i: int in worn.skin.get_bind_count():
			var bone: int = skeleton.find_bone(worn.skin.get_bind_name(i))
			if bone < 0 or not (skeleton.get_bone_global_rest(bone) * worn.skin.get_bind_pose(i)).is_equal_approx(Transform3D.IDENTITY):
				bad.append("%s does not fit bone %s" % [id, worn.skin.get_bind_name(i)])
				break
		for covered: String in HeroOutfit.covers(id):
			if (skeleton.get_node(covered) as MeshInstance3D).visible:
				bad.append("%s leaves %s visible" % [id, covered])
	_check("60 armour pieces fit the hero", bad.is_empty() and HeroOutfit.PIECES.size() == 60, ", ".join(bad))
	_check("armour pieces are light", triangles > 0 and triangles < 26000, "%d triangles at most" % triangles)
	HeroOutfit.undress(hero)
	var clothed: bool = true
	for piece: String in ["Torso", "Belt", "Arms", "Cloak", "Legs", "Boots"]:
		clothed = clothed and (skeleton.get_node(piece) as MeshInstance3D).visible
	_check("taking the armour off brings the clothes back", clothed)
	hero.free()


## The sculpted hero can stand in for the first one: same bones and motions, clothes in separate pieces.
func _test_new_hero() -> void:
	var old: Node = (load("res://assets/source_models/hero/hero.glb") as PackedScene).instantiate()
	var hero: Node = (load("res://assets/source_models/hero/wanderer.gltf") as PackedScene).instantiate()
	var missing: PackedStringArray = []
	var a: Skeleton3D = old.find_child("Skeleton3D", true, false) as Skeleton3D
	var b: Skeleton3D = hero.find_child("Skeleton3D", true, false) as Skeleton3D
	for i: int in a.get_bone_count():
		if b.find_bone(a.get_bone_name(i)) < 0:
			missing.append(a.get_bone_name(i))
	for anim: String in (old.find_child("AnimationPlayer", true, false) as AnimationPlayer).get_animation_list():
		if not (hero.find_child("AnimationPlayer", true, false) as AnimationPlayer).has_animation(anim):
			missing.append(anim)
	for piece: String in ["Head", "Torso", "Belt", "Arms", "Hands", "Legs", "Boots", "Cloak"]:
		if hero.find_child(piece, true, false) == null:
			missing.append(piece)
	_check("sculpted hero has all bones, motions and pieces", missing.is_empty(), ", ".join(missing))
	old.free()
	hero.free()


func _test_location_kit() -> void:
	var sets: Dictionary = {"wolf_": 13, "anc_": 16, "cave_": 19, "shrine_": 16, "rune_": 15, "old_": 22, "camp_": 24, "giant_": 10,
		"lore_": 17, "folk_": 19, "war_": 14, "hex_": 10, "dell_": 11}
	var catalog: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/source_models/wildwood/catalog.json"))
	var wrong: PackedStringArray = []
	for prefix: String in sets:
		var found: int = 0
		for id: String in catalog:
			if not id.begins_with(prefix):
				continue
			found += 1
			var path: String = "res://assets/source_models/wildwood/%s.gltf" % id
			var model: Node3D = (load(path) as PackedScene).instantiate() if ResourceLoader.exists(path) else Node3D.new()
			var triangles: int = 0
			for mi: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
				triangles += floori(mi.mesh.get_faces().size() / 3.0)
				if mi.get_aabb().position.y > 0.05 or mi.get_aabb().end.y < 0.08:
					wrong.append("%s does not stand on the ground" % id)
			if triangles == 0 or triangles > 15000:
				wrong.append("%s (%d tris)" % [id, triangles])
			model.free()
		if found != int(sets[prefix]):
			wrong.append("%s: %d models" % [prefix, found])
	_check("location kit: 8 sets, 135 light models", wrong.is_empty(), ", ".join(wrong))


func _test_creature_kit() -> void:
	var sizes: Dictionary = {"deer": 2.4, "wild_boar": 1.3, "wolf": 1.15, "rabbit": 0.41, "bear": 1.5, "forest_goblin": 1.4, "goblin_mage": 1.39,
		"forest_skeleton": 1.85, "giant_spider": 1.3, "corrupted_treant": 3.8, "forest_slime": 1.13, "forest_bandit": 1.85,
		"alpha_wolf": 1.84, "giant_bear": 2.57, "goblin_shaman": 1.73, "ancient_guardian": 2.65, "bandit_captain": 2.44}
	var wrong: PackedStringArray = []
	for id: String in sizes:
		var scene: PackedScene = load("res://assets/source_models/creatures/%s.gltf" % id) as PackedScene
		if scene == null:
			wrong.append(id + " missing")
			continue
		var model: Node3D = scene.instantiate()
		var box: AABB = AABB()
		var triangles: int = 0
		for node: Node in model.find_children("*", "MeshInstance3D", true, false):
			var mesh: Mesh = (node as MeshInstance3D).mesh
			box = box.merge(mesh.get_aabb())
			for i: int in mesh.get_surface_count():
				triangles += floori((mesh.surface_get_arrays(i)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3.0)
				if mesh.surface_get_material(i) == null:
					wrong.append(id + " material")
		if triangles == 0 or triangles > 28000 or absf(box.end.y - float(sizes[id])) > 0.12 or box.position.y > 0.03 or box.position.y < -0.12: # roots may reach into the ground
			wrong.append("%s (%d tris, %s)" % [id, triangles, box])
		model.free()
	_check("creature kit: %d light models at real size" % sizes.size(), wrong.is_empty(), ", ".join(wrong))


## The Waystone by the homestead and the journey home from far away; a blow on the way breaks it.
func _test_waystone(world: ForestWorld) -> void:
	var sites: Dictionary = world.scatter.sites
	var bad: Array[String] = []
	for a: float in ForestTerrain.RAMPS:  # the plateau can be walked onto: no cliff, rock or tree up the middle of its ramps
		var dir: Vector2 = Vector2.from_angle(a)
		for k: int in 31:
			var q: Vector2 = ForestTerrain.PLATEAU_C + dir * (ForestTerrain.PLATEAU_R + 16.0 - k)
			if not world.is_walkable(q.x, q.y):
				bad.append("%.0f° %d m steep" % [rad_to_deg(a), k])
			for o: Vector3 in world.scatter.obstacles:
				if Vector2(o.x, o.y).distance_to(q) < o.z + 0.5:
					bad.append("%.0f° %d m blocked" % [rad_to_deg(a), k])
					break
	var rise: float = world.height_at(ForestTerrain.PLATEAU_C.x, ForestTerrain.PLATEAU_C.y) - world.height_at(-6.0, -12.0)
	_check("two ramps lead up onto the plateau", bad.is_empty() and rise > 4.0, ", ".join(bad.slice(0, 6)) + " rise %.1f m" % rise)
	_check("the Waystone stands by the homestead", sites.has("waystone") and (sites["waystone"] as Vector2).distance_to(sites["homestead"]) < 40.0)
	var player: Player3D = _add_player(world)
	var travel: WaystoneTravel = WaystoneTravel.new()
	root.add_child(travel)
	travel.setup(player, world, null)
	var far: Vector2 = Vector2(sites["waystone"]) + Vector2(-150.0, -150.0)
	player.global_position = Vector3(far.x, world.height_at(far.x, far.y), far.y)
	await travel.travel()
	var home: Vector2 = sites["waystone"]
	var d: float = Vector2(player.global_position.x, player.global_position.z).distance_to(home)
	_check("the Waystone takes you home", d < 5.0 and not travel.busy and player.move_scale == 1.0, "%.1f m" % d)
	player.global_position = Vector3(far.x, world.height_at(far.x, far.y), far.y)
	travel.travel()
	await process_frame
	var hit: HitInfo = HitInfo.new()
	hit.damage = 1
	player.health.damaged.emit(hit)
	for i: int in 10:
		await process_frame
	d = Vector2(player.global_position.x, player.global_position.z).distance_to(far)
	_check("a blow breaks the journey home", d < 1.0 and not travel.busy and player.move_scale == 1.0, "%.1f m" % d)
	travel.queue_free()
	player.queue_free()
	await process_frame


func _check(label: String, ok: bool, detail: String = "") -> void:
	if ok:
		_passed += 1
	else:
		_failed += 1
	print("  [%s] %s%s" % ["PASS" if ok else "FAIL", label, ("  (" + detail + ")") if detail != "" else ""])


# ---------------------------------------------------------------- loading

func _test_loading_screen() -> void:
	var screen: LoadingScreen = LoadingScreen.new()
	root.add_child(screen)
	await screen.step(0.4, "Growing the forest")
	_check("loading: the line and the words follow the builder", is_equal_approx(screen.done, 0.4) and screen.words() == "Growing the forest")
	await screen.step(0.2)
	_check("loading: the line never goes back", is_equal_approx(screen.done, 0.4) and screen.words() == "Growing the forest")
	screen.free()
	# A bit of forest work in steps tells its progress and does every row.
	var told: Array[float] = []
	var rows: PackedInt32Array = []
	rows.resize(40)
	var scatter: ForestScatter = ForestScatter.new(ForestTerrain.new(1), 1, ForestWorld.MODELS_DIR)
	scatter.progress = func(part: float, _words: String) -> void:
		told.append(part)
		await process_frame
	await scatter._on_all_cores(func(i: int) -> void:
		OS.delay_msec(3)
		rows[i] = 1, 40, 0.2, 0.6)
	_check("loading: work on all cores reports as it goes", told.size() > 0 and told[0] >= 0.2 and told[-1] <= 0.6 and rows.count(1) == 40)


# ---------------------------------------------------------------- title

func _test_title() -> void:
	WorldAhead.start(ForestWorld.SEED)
	for i: int in 1200:
		await process_frame
		WorldAhead.tick()
		if WorldAhead.is_done():
			break
	_check("title: creatures and people are fetched ahead, nothing of the kit", WorldAhead.is_done() and WorldAhead._held.size() == WorldAhead._wanted.size()
		and not Array(WorldAhead._wanted).any(func(f: String) -> bool: return f.contains("/wildwood/")), "%d of %d" % [WorldAhead._held.size(), WorldAhead._wanted.size()])
	WorldAhead.release()
	ForestCache.take(ForestWorld.SEED)
	_check("title: let go of again", WorldAhead._held.is_empty() and ForestCache.is_fetched())
	_check("title: it is the first scene", ProjectSettings.get_setting("application/run/main_scene") == "res://scenes/title/title.tscn"
		and ResourceLoader.exists(TitleScreen.GAME))
	var menu: TitleMenu = TitleMenu.new()
	menu.size = Vector2(1920, 1080)
	root.add_child(menu)
	var picked: Array[StringName] = []
	menu.chosen.connect(func(id: StringName) -> void: picked.append(id))
	menu._choose(0)
	_check("title: nothing can be chosen before the menu has come up", picked.is_empty())
	menu._open = true
	menu._choose(1)
	menu._choose(2)
	_check("title: Continue and Load Game wait for saved games", picked.is_empty() and menu.selected == 0)
	menu._step(1)
	_check("title: the arrows go only to what can be chosen", menu.selected == 3 and menu.buttons[3].lit and not menu.buttons[1].lit)
	menu._step(1)
	menu._choose(0)
	_check("title: New Game is chosen", picked == ([&"new"] as Array[StringName]))
	menu.free()
	var backdrop: TitleBackdrop = TitleBackdrop.new()
	root.add_child(backdrop)
	var anim: AnimationPlayer = backdrop._anim
	_check("title: the bear breathes on and on", anim.is_playing() and anim.get_animation("idle").loop_mode == Animation.LOOP_LINEAR)
	var flies: Fireflies3D = backdrop.fireflies
	var far: float = 0.0
	var bright: Vector2 = Vector2(1.0, 0.0)
	for s: int in 60:
		for i: int in flies.count:
			far = maxf(far, (flies.place(i, s) - flies._homes[i]).length())
			bright = Vector2(minf(bright.x, flies.glow(i, s)), maxf(bright.y, flies.glow(i, s)))
	_check("title: fireflies wander near their homes and go dark and bright", far > 0.5 and far < 2.0 and bright.x == 0.0 and bright.y > 0.95, "%.2f %s" % [far, bright])
	for i: int in 20:
		await process_frame
	_check("title: the bear looks about", backdrop.look.turn.length() > 0.001)
	_check("title: New Game wakes the bear", backdrop.roar() > 0.5 and anim.current_animation == "attack")
	backdrop.free()


# ---------------------------------------------------------------- saved games

## `chests`: those standing already (a second set would find other places in the same world).
func _saver_for(world: ForestWorld, chests: WorldChests3D = null) -> Array:
	var player: Player3D = _add_player(world)
	if chests == null:
		chests = WorldChests3D.new()
		root.add_child(chests)
		chests.setup(world, player)
	chests._player = player
	var wild: WildSpawns3D = WildSpawns3D.new()
	wild.lazy = true  # as in the game
	root.add_child(wild)
	wild.setup(world, player)
	var rewards: ExperienceRewards = ExperienceRewards.new()
	root.add_child(rewards)
	var bands: Array[EnemyBands3D] = [wild]
	rewards.setup(world, player, bands)
	var saver: GameSaver = GameSaver.new()
	root.add_child(saver)
	var parts: Dictionary[String, Object] = {"inventory": player.inventory, "tools": player.tools, "equipment": player.equipment, "progression": player.progression,
		"talents": player.talents, "rewards": rewards, "chests": chests, "harvest": world.harvest, "wild": wild, "player": player}
	saver.setup(world, player, parts)
	return [saver, player, chests, wild, rewards]


func _test_saves(world: ForestWorld) -> void:
	var a: Array = _saver_for(world)
	var saver: GameSaver = a[0]
	var player: Player3D = a[1]
	var wild: WildSpawns3D = a[3]
	await physics_frame
	# play a little
	player.progression.gain(1300)
	player.talents.learn(player.talents.talents.filter(func(t: TalentDefinition) -> bool: return player.talents.can_learn(t))[0].id)
	player.inventory.add(ItemDefinition.by_id("coal"), 130)
	player.inventory.add(ItemDefinition.by_id("scout_armor_tunic"), 1)
	for i: int in player.inventory.size():
		if player.inventory.get_slot(i) != null and player.inventory.get_slot(i).item.id == "scout_armor_tunic":
			player.equipment.equip_from(i)
	player.tools.select(1)
	var tree: Dictionary = {}
	for t: Dictionary in world.harvest.targets:
		if t["alive"] and (t["def"] as HarvestableDefinition).kind == "rock" and int(t["obstacle"]) >= 0:
			tree = t
			break
	while tree["alive"]:
		world.harvest.hit(tree, player.tools.selected_item().weapon, (tree["pos"] as Vector2) + Vector2.RIGHT * 2.0)
	var chest: TreasureChest3D = (a[2] as WorldChests3D).chests[0]
	chest.is_open = true
	chest.set_emptied()
	(a[2] as WorldChests3D)._refill[chest] = 300.0
	var whole: int = -1
	for i: int in wild.camps.size():
		if (wild._members[i] as Array).size() == 2 and whole < 0:
			whole = i
	var big: int = range(wild.camps.size()).filter(func(i: int) -> bool: return wild._waiting.has(i) and (wild._members[i] as Array).size() > 2 and i != whole)[0]
	for band: int in [whole, big]:  # the hero has come to these two
		for w: EnemyBands3D.Waiting in wild._waiting.get(band, []):
			if not w.made:
				wild._make(band, w)
		wild._waiting.erase(band)
	for e: Enemy3D in wild.present():
		if e.camp == whole:
			e.health.apply_hit(HitInfo.new(9999))
	var other: Enemy3D = wild.present().filter(func(e: Enemy3D) -> bool: return e.camp == big)[0]
	other.health.apply_hit(HitInfo.new(9999))
	(a[4] as ExperienceRewards).seen["Somewhere"] = true
	world.scatter.wild_sites[3]["found"] = true
	var at: Vector3 = player.global_position
	player.health.current = player.health.max_health - 5
	var lying: int = ResourceDrop3D.save_all(self).size()
	saver.played = 3700.0
	_check("save: without a journey nothing is written", SaveGames.slot == "" and (func() -> bool:
		saver.save(true)
		return SaveGames.list().is_empty()).call())
	SaveGames.begin()
	saver.save()
	var held: int = saver.cost
	while saver._task >= 0:
		await process_frame
	var heads: Array[Dictionary] = SaveGames.list()
	var size_kb: int = FileAccess.get_file_as_bytes(SaveGames.folder.path_join(SaveGames.slot + ".save")).size() / 1024
	_check("save: written on another thread, the game is held up for under 3 ms", heads.size() == 1 and held < 3000, "%.2f ms, %d kB" % [held / 1000.0, size_kb])
	var was: Dictionary = JSON.parse_string(JSON.stringify(saver.snapshot()))
	var slot: String = SaveGames.slot
	for n: Node in [saver, a[4], wild, player]:
		n.free()
	chest.refill()
	(a[2] as WorldChests3D)._refill.clear()
	for c: TreasureChest3D in (a[2] as WorldChests3D).chests:
		c.found = false
	# the world as it grows anew
	for d: Node in get_nodes_in_group(ResourceDrop3D.GROUP):
		d.free()
	for t: Dictionary in world.harvest.targets:
		if world.harvest.taken.has(ForestHarvest.key_of(t)):
			t["alive"] = true
	world.harvest.taken.clear()
	world.scatter.wild_sites[3]["found"] = false
	_check("save: the journey opens", SaveGames.open(slot) and SaveGames.header["level"] == float(was["progression"]["level"]))
	var b: Array = _saver_for(world, a[2])
	(b[0] as GameSaver).restore(SaveGames.header, SaveGames.state)
	var again: Player3D = b[1]
	_check("load: level, points and talents", again.progression.level == int(was["progression"]["level"]) and again.progression.level > 3 and again.talents.spent() == 1
		and again.progression.points == int(was["progression"]["points"]))
	_check("load: backpack, clothes and the tool in hand", again.inventory.get_amount("coal") == 130 and again.equipment.get_item("chest").id == "scout_armor_tunic" and again.tools.selected == 1)
	_check("load: place and health", again.global_position.distance_to(at) < 0.2 and again.health.current == again.health.max_health - 5)
	_check("load: the broken rock is gone, the things on the ground lie there", not tree["alive"] and lying > 0 and ResourceDrop3D.save_all(self).size() == lying, str(lying))
	_check("load: the emptied chest is empty", (b[2] as WorldChests3D).chests[0].is_emptied() and is_equal_approx((b[2] as WorldChests3D)._refill[(b[2] as WorldChests3D).chests[0]], 300.0))
	_check("load: the dead are dead", (b[3] as WildSpawns3D).alive_in(whole) == 0 and (b[3] as WildSpawns3D)._wait.has(whole)
		and (b[3] as WildSpawns3D).alive_in(other.camp if is_instance_valid(other) else 0) >= 0)
	_check("load: places and finds he knows, time played", (b[4] as ExperienceRewards).seen.has("Somewhere") and world.scatter.wild_sites[3]["found"] and (b[0] as GameSaver).played == 3700.0)
	var now: Dictionary = JSON.parse_string(JSON.stringify((b[0] as GameSaver).snapshot()))
	var differs: PackedStringArray = []
	for part: String in was:
		if part == "harvest":
			var x: Array = was[part]["taken"]
			var y: Array = now[part]["taken"]
			if not x.all(func(k: String) -> bool: return y.has(k)):
				differs.append("%s %d / %d" % [part, x.size(), y.size()])
		elif part != "player" and JSON.stringify(was[part], "", true) != JSON.stringify(now[part], "", true):
			differs.append(part)
	_check("load: saved again it is the same", differs.is_empty(), ", ".join(differs))
	# the files
	var path: String = SaveGames.folder.path_join(slot + ".save")
	SaveGames.write(slot, SaveGames.header.duplicate(), was)
	var f: FileAccess = FileAccess.open(path, FileAccess.WRITE)
	f.store_string("{\"version\": 1, \"level\"")
	f.close()
	_check("save: a damaged file falls back to the one before", SaveGames.list().size() == 1 and SaveGames.open(slot))
	SaveGames.begin()
	SaveGames.write(SaveGames.slot, {"saved_at": Time.get_unix_time_from_system() + 60.0, "level": 9}, {"x": 1})
	_check("save: a new journey has its own file, the newest comes first", SaveGames.list().size() == 2 and SaveGames.list()[0]["level"] == 9.0)
	var menu: TitleMenu = TitleMenu.new()
	menu.size = Vector2(1920, 1080)
	root.add_child(menu)
	_check("title: with a saved journey Continue shines", menu.selected == 1 and menu.buttons[1].lit and not menu.buttons[0].lit and menu.buttons[2].available)
	var table: LoadTable = LoadTable.new()
	root.add_child(table)
	table.open()
	var got: Array[String] = []
	table.picked.connect(func(s: String) -> void: got.append(s))
	table._select(1)
	table._pick(table.rows[1])
	_check("title: the table shows both and gives the chosen one", table.rows.size() == 2 and got == ([slot] as Array[String]))
	table._erase(table.rows[1])
	table._erase(table.rows[0])
	menu.refresh()
	_check("title: deleted ones are gone, New Game shines again", SaveGames.list().is_empty() and menu.selected == 0 and not table.is_open)
	_check("title: dates and times", SaveRow.when(1000.0, 1000.0).begins_with("Today") and SaveRow.when(0.0, 86400.0).begins_with("Yesterday")
		and SaveRow.time_played(3700.0) == "1 h 01 min played")
	table.free()
	menu.free()
	SaveGames.close()
	DirAccess.remove_absolute(SaveGames.folder)
	for n: Node in [b[0], b[4], b[3], b[2], b[1]]:
		n.free()


func _press(to: Node, code: Key) -> void:
	var e: InputEventKey = InputEventKey.new()
	e.keycode = code
	e.physical_keycode = code
	e.pressed = true
	to.call("_unhandled_input", e)


func _test_pause() -> void:
	var menu: PauseMenu = PauseMenu.new()
	root.add_child(menu)
	var got: Array[StringName] = []
	menu.chosen.connect(func(id: StringName) -> void: got.append(id))
	_press(menu, KEY_ESCAPE)
	_check("pause: Esc stops the game", menu.is_open and paused and menu.selected == 0)
	_press(menu, KEY_ESCAPE)
	_check("pause: Esc again goes on", not menu.is_open and not paused)
	_press(menu, KEY_ESCAPE)
	_press(menu, KEY_S)
	_press(menu, KEY_S)
	_press(menu, KEY_ENTER)
	_press(menu, KEY_ENTER)
	_check("pause: Main Menu is chosen, only once", got == ([&"title"] as Array[StringName]))
	paused = false
	menu.free()


## Four whole nights in quick time: one speaks at a time, wolves are rare, there is silence between, and by day nobody calls.
func _test_night_voices(world: ForestWorld) -> void:
	var hero: Node3D = Node3D.new()
	root.add_child(hero)
	hero.global_position = world.spawn_point()
	var p: SoundPlayer = SoundPlayer.new()
	root.add_child(p)
	p.setup(hero)
	var clock: WorldClock = WorldClock.new()
	clock.running = false
	var air: WorldAmbience = WorldAmbience.new()
	air._sounds = p
	air.world = world
	air.clock = clock
	var n: NightVoices = NightVoices.new()
	root.add_child(n)
	n.setup(p, air, world, hero, clock)
	n.set_process(false)
	var log: Array[Array] = []
	var now: Array[float] = [0.0]
	n.called.connect(func(id: String, at: Vector3) -> void: log.append([now[0], id, at.distance_to(hero.global_position)]))
	var fewest: int = 999
	var most: int = 0
	var howls: Array[int] = []
	var closest: float = 999.0
	var longest: float = 0.0
	var kinds: Dictionary[String, int] = {}
	for night: int in 4:
		log.clear()
		clock.time = WorldClock.DUSK - 0.02
		while clock.time < 1.0 - 0.005:
			clock.time += 0.2 / (WorldClock.DAY_MINUTES * 60.0)
			now[0] += 0.2
			n._process(0.2)
		fewest = mini(fewest, log.size())
		most = maxi(most, log.size())
		var packs: int = 0
		for i: int in log.size():
			kinds[log[i][1]] = kinds.get(log[i][1], 0) + 1
			if log[i][1] == NightVoices.WOLVES and (i == 0 or log[i - 1][1] != NightVoices.WOLVES):
				packs += 1
			if i > 0:
				closest = minf(closest, log[i][0] - log[i - 1][0])
				longest = maxf(longest, log[i][0] - log[i - 1][0])
		howls.append(packs)
	_check("night: enough calls to live, not a zoo", fewest >= 15 and most <= 60, "%d to %d calls a night %s" % [fewest, most, kinds])
	_check("night: everybody is heard some night", kinds.size() == NightVoices.CALLS.size() + 1 or not kinds.has("night_creak"), str(kinds.keys()))
	_check("night: the wolves howl one to four times", howls.min() >= 1 and howls.max() <= 4, str(howls))
	_check("night: nobody talks over another, nor is it dead for long", closest >= 3.5 and longest < 60.0, "%.1f to %.1f s apart" % [closest, longest])
	log.clear()
	clock.time = 0.3
	for i: int in 600:
		n._process(0.5)
	_check("night: by day nobody calls", log.is_empty())
	clock.time = 0.85
	var sick: Vector2 = WorldPlaces.centre("thornheart")
	hero.global_position = Vector3(sick.x, 0, sick.y)
	for i: int in 600:
		n._process(0.5)
	_check("night: nor in the Corrupted Forest", log.is_empty())
	air.free()
	clock.free()
	for x: Node in [n, p, hero]:
		x.queue_free()
	await process_frame


## The song plays at the homestead only, waits for the world to be shown, and gives way to talks and fights.
func _test_camp_music(_world: ForestWorld) -> void:
	var c: Vector2 = ForestTerrain.CLEARING_C
	_check("music: whole at the homestead, fainter on the way out, none in the wood", CampMusic.share_at(c + Vector2(12, 0)) == 1.0
		and CampMusic.share_at(c + Vector2(33, 0)) > 0.2 and CampMusic.share_at(c + Vector2(33, 0)) < 0.8 and CampMusic.share_at(c + Vector2(50, 0)) == 0.0)
	var hero: Node3D = Node3D.new()
	root.add_child(hero)
	hero.global_position = Vector3(c.x, 0, c.y)
	var m: CampMusic = CampMusic.new()
	root.add_child(m)
	m.setup(hero)
	m.set_process(false)
	var talk: Array = [false]
	m.talking = func() -> bool: return talk[0]
	var on: Callable = func(seconds: float) -> void:
		for i: int in int(seconds * 10.0):
			m._process(0.1)
	on.call(3.0)
	_check("music: silent until the world is shown", not m._day.player.playing and m.share == 0.0)
	m.begin()
	on.call(1.0)
	var soft: float = m.share
	on.call(5.0)
	_check("music: then it swells", m._day.player.playing and soft > 0.05 and soft < 0.5 and m.share == 1.0 and CampMusic.is_heard())
	talk[0] = true
	on.call(5.0)
	_check("music: it steps back for a talk", m._day.player.playing and is_equal_approx(m.share, CampMusic.UNDER_TALK))
	talk[0] = false
	m._day.player.play(60.0)
	hero.global_position.x = c.x + 60.0
	on.call(6.0)
	_check("music: out in the wood it holds its place", m.share == 0.0 and m._day.player.stream_paused)
	hero.global_position.x = c.x
	on.call(6.0)
	_check("music: ... and goes on when he soon returns", m.share == 1.0 and m._day.player.playing and m._day.player.get_playback_position() >= 59.0, "%.0f s" % m._day.player.get_playback_position())
	m._calm = 0.0
	on.call(2.0)
	_check("music: a fight silences it at once", m.share == 0.0)
	on.call(10.0)
	_check("music: ... and it comes back after", m.share == 1.0 and not m._day.player.stream_paused)
	m._day.player.stop()
	m._day.player.finished.emit()
	on.call(CampMusic.PAUSE - 5.0)
	var still: bool = not m._day.player.playing
	on.call(6.0)
	_check("music: when it is over the wood is heard alone for a while", still and m._day.player.playing)
	m._day.player.stop()
	m._day.player.finished.emit()
	hero.global_position.x = c.x + 60.0
	on.call(CampMusic.FORGET + 1.0)
	hero.global_position.x = c.x
	on.call(1.0)
	_check("music: after a long way it greets him from the beginning", m._day.player.playing and m._day.player.get_playback_position() < 30.0)
	var clock: WorldClock = WorldClock.new()
	clock.running = false
	m.clock = clock
	var both: float = 0.0
	var steepest: float = 0.0
	var before: Vector2 = Vector2(m._day.part, m._night.part)
	clock.time = WorldClock.DUSK - 0.01
	while clock.time < WorldClock.DEEP + 0.01:
		clock.time += 0.1 / (WorldClock.DAY_MINUTES * 60.0)
		m._process(0.1)
		both = maxf(both, minf(m._day.part, m._night.part))
		steepest = maxf(steepest, maxf(absf(m._day.part - before.x), absf(m._night.part - before.y)))
		before = Vector2(m._day.part, m._night.part)
	_check("music: at dusk the day's song dies away slowly, then the night's rises", not m._day.player.playing and m._night.player.playing
		and m._night.part == 1.0 and both < 0.05 and steepest < 0.01, "together %.2f, step %.3f" % [both, steepest])
	hero.global_position.x = c.x + 60.0
	on.call(6.0)
	_check("music: the night's song stays at the homestead too", m._night.player.stream_paused and m.share == 0.0)
	hero.global_position.x = c.x
	on.call(6.0)
	clock.time = 0.99
	on.call(10.0)
	_check("music: in the morning the day's song is back alone", m._day.player.playing and m._day.part == 1.0 and not m._night.player.playing and m._night.part == 0.0)
	clock.free()
	for n: Node in [m, hero]:
		n.queue_free()
	await process_frame


## Every sound the scripts ask for is there, everybody has theirs, and the player of sounds keeps its rules.
func _test_sounds(world: ForestWorld) -> void:
	var bank: SoundBank = load(SoundBank.PATH) as SoundBank
	var missing: PackedStringArray = []
	for id: String in bank.sounds:
		for n: int in int(bank.sounds[id]["count"]):
			if not ResourceLoader.exists(SoundBank.file(id, n + 1)):
				missing.append("%s_%d" % [id, n + 1])
	_check("sounds: every recording of the bank is there", missing.is_empty() and bank.sounds.size() > 150, "%d sounds %s" % [bank.sounds.size(), missing])
	var asked: PackedStringArray = []
	var said: RegEx = RegEx.create_from_string("SoundPlayer\\.(?:at|tell)\\(([^\n]*)")
	var word: RegEx = RegEx.create_from_string("\"([a-z]+_[a-z_]+|coins|pickup|heal|talent|discover|fireball)\"(?! *[+])")
	for dir: String in ["audio", "combat", "enemies", "items", "quests", "skills", "world"]:
		for f: String in DirAccess.get_files_at("res://scripts/" + dir):
			if f.ends_with(".gd"):
				for line: RegExMatch in said.search_all(FileAccess.get_file_as_string("res://scripts/%s/%s" % [dir, f])):
					for w: RegExMatch in word.search_all(line.get_string(1)):
						if not w.get_string(1).ends_with("_") and not bank.sounds.has(w.get_string(1)):
							asked.append("%s in %s" % [w.get_string(1), f])
	_check("sounds: no script asks for one that is not there", asked.is_empty(), str(asked))
	var mute: PackedStringArray = []
	for f: String in DirAccess.get_files_at("res://data/enemies"):
		var def: EnemyDefinition = load("res://data/enemies/" + f) as EnemyDefinition if f.ends_with(".tres") else null
		if def != null and not bank.creatures.has(def.id):
			mute.append(def.id)
	for id: String in StationDefinition.load_all():
		if not bank.stations.has(id):
			mute.append(id)
	for f: String in DirAccess.get_files_at("res://data/skills"):
		var skill: SkillDefinition = load("res://data/skills/" + f) as SkillDefinition if f.ends_with(".tres") else null
		if skill != null and not bank.sounds.has("skill_" + skill.id):
			mute.append(skill.id)
	_check("sounds: every creature, station and skill has its own", mute.is_empty(), str(mute))
	var dumb: PackedStringArray = []
	for id: String in NpcDefinition.load_all():
		var who: NpcDefinition = NpcDefinition.by_id(id)
		for words: String in [who.greeting] + Array(who.idle_lines):
			if bank.spoken(id, words) == null:
				dumb.append(id)
				break
	_check("voices: everybody greets and speaks in passing in a voice of their own, only little Tansy and Joan the builder have none yet", dumb == PackedStringArray(["joan", "tansy"]), str(dumb))
	SoundPlayer.at("axe_tree", Vector3.ZERO)
	SoundPlayer.speak("bram", NpcDefinition.by_id("bram").greeting)
	_check("sounds: nothing happens where nobody plays them", SoundPlayer.now == null and not SoundPlayer.is_speaking())
	var hero: Node3D = Node3D.new()
	root.add_child(hero)
	hero.global_position = world.spawn_point()
	var p: SoundPlayer = SoundPlayer.new()
	root.add_child(p)
	p.setup(hero)
	var made: PackedStringArray = []
	p.made.connect(func(id: String) -> void: made.append(id))
	SoundPlayer.at("axe_tree", hero.global_position)
	SoundPlayer.at("axe_tree", hero.global_position)
	SoundPlayer.at("tree_fall", hero.global_position + Vector3(500, 0, 0))
	SoundPlayer.at("no_such_thing", hero.global_position)
	SoundPlayer.tell("level_up")
	_check("sounds: the same twice at once is one, too far is none", made == PackedStringArray(["axe_tree", "level_up"]), str(made))
	var twice: bool = false
	var last: AudioStream = null
	for i: int in 40:
		var s: AudioStream = p._pick("axe_tree")
		twice = twice or s == last
		last = s
	_check("sounds: never the same recording twice running", not twice)
	paused = true
	p._clock += 10.0
	SoundPlayer.at("equip_metal", hero.global_position)
	_check("sounds: what is done in a window is heard though the world stands", p._signs.any(func(v: AudioStreamPlayer) -> bool: return v.playing and v.bus == GameSettings.EFFECTS))
	paused = false
	var bram: NpcDefinition = NpcDefinition.by_id("bram")
	SoundPlayer.speak("bram", bram.idle_lines[0], hero)
	var first: AudioStream = p._passer.stream
	SoundPlayer.speak("maud", NpcDefinition.by_id("maud").idle_lines[0], hero)
	_check("voices: in passing one speaks at a time", p._passer.playing and p._passer.stream == first)
	SoundPlayer.speak("bram", bram.greeting)
	_check("voices: a talk silences who speaks in passing", p._talker.playing and not p._passer.playing)
	SoundPlayer.hush()
	_check("voices: ... and stops with the talk", not SoundPlayer.is_speaking())
	var clock: WorldClock = WorldClock.new()
	root.add_child(clock)
	clock.running = false
	clock.time = 0.85
	var air: WorldAmbience = WorldAmbience.new()
	air._sounds = p
	air.world = world
	air.clock = clock
	var home: Dictionary[String, float] = air.shares(Vector2(world.spawn_point().x, world.spawn_point().z))
	var mine: Dictionary[String, float] = air.shares(WorldPlaces.centre("forest_cave"))
	var deep: Dictionary[String, float] = air.shares(WorldPlaces.centre("thornheart"))
	_check("sounds: the night at home, the hollow cave, the breath of the blight", home["amb_night"] > 0.9 and home["amb_blight"] < 0.1 and home["amb_cave"] == 0.0
		and mine["amb_cave"] > 0.9 and deep["amb_blight"] > 0.8 and deep["amb_night"] < 0.2, "%s %s %s" % [home, mine, deep])
	air.free()
	for n: Node in [clock, p, hero]:
		n.queue_free()
	await process_frame
	_check("sounds: the player of sounds leaves with the game", SoundPlayer.now == null)


## The tip cards: what is in them, and the rules by which they come and go.
func _test_tips(_world: ForestWorld = null) -> void:
	var all: Array[TipDefinition] = TipDefinition.load_all()
	var poor: Array = all.filter(func(t: TipDefinition) -> bool: return t.title == "" or t.words == "" or t.keys.is_empty() or BookPage.icon(t.picture) == null)
	_check("tips: every card has its words, keys and picture", all.size() == 17 and poor.is_empty(), str(poor.map(func(t: TipDefinition) -> String: return t.id)))
	var strange: Array = []
	for t: TipDefinition in all:
		for line: Array in t.keys:
			for k: String in line[0]:
				if (k.contains("_") or k in ["attack", "dodge", "interact"]) and not GameSettings.KEYS.any(func(row: Array) -> bool: return str(row[0]) == k):
					strange.append(k)
	_check("tips: their keys are keys of the game", strange.is_empty(), str(strange))
	var before: bool = GameSettings.on(&"tips")
	GameSettings.put(&"tips", true, false)
	var tips: Tips = Tips.new()
	tips.set_process(false)
	root.add_child(tips)
	var state: Dictionary = {"busy": false, "fight": false, "knows": false}
	tips.busy = func() -> bool: return state["busy"]
	tips.fighting = func() -> bool: return state["fight"]
	for id: String in ["move", "fight", "talents", "map"]:
		tips.calls[id] = func() -> bool: return true
	tips.calls["fight"] = func() -> bool: return state["fight"]
	tips.knows["talents"] = func() -> bool: return state["knows"]
	var pass_by: Callable = func(seconds: float) -> void:
		for i: int in int(seconds / 0.1):
			tips.step(0.1)
	state["busy"] = true
	pass_by.call(5.0)
	_check("tips: none under a great announcement or a window", tips.now == null)
	state["busy"] = false
	pass_by.call(0.6)
	_check("tips: the first one comes, alone", tips.now != null and tips.now.id == "move" and tips.is_seen())
	state["busy"] = true
	_check("tips: it stands back while something greater speaks", not tips.is_seen())
	state["busy"] = false
	tips.know("move")
	_check("tips: done, it is marked and stays a moment", tips.well and tips.now.id == "move")
	state["fight"] = true
	pass_by.call(4.0)
	_check("tips: in a fight only the one about fighting", tips.now != null and tips.now.id == "fight" and tips.over.has("move"))
	tips.over.erase("fight")
	tips.now = TipDefinition.by_id("map")
	tips.well = false
	pass_by.call(1.0)
	_check("tips: the one about fighting takes the place of another, which is not lost", tips.now.id == "fight" and not tips.over.has("map"))
	tips.know("fight")
	pass_by.call(5.0)
	_check("tips: the others wait till the fight is over", tips.now == null)
	state["fight"] = false
	state["knows"] = true
	pass_by.call(3.0)
	_check("tips: who has done it already never sees it", tips.over.has("talents") and tips.now != null and tips.now.id == "map")
	GameSettings.put(&"tips", false, false)
	_check("tips: switched off in the settings", not tips.is_seen())
	GameSettings.put(&"tips", true, false)
	pass_by.call(tips.now.stay + 1.0)
	_check("tips: nobody did it: it goes by itself and does not come back", tips.now == null and tips.over.has("map"))
	pass_by.call(5.0)
	_check("tips: each comes once", tips.now == null)
	var kept: Dictionary = JSON.parse_string(JSON.stringify(tips.save_state()))
	kept["over"].append("no_such_tip")
	var again: Tips = Tips.new()
	again.set_process(false)
	root.add_child(again)
	again.load_state(kept)
	_check("tips: saved with the journey", again.over == tips.over and again.told().size() == 4, str(again.over))
	again.load_state({})
	_check("tips: a journey from before them loads", again.over.is_empty())
	tips.free()
	again.free()
	GameSettings.put(&"tips", before, false)


## The great announcements: they wait for a talk to end, and a pile of them loses its small ones.
func _test_announcer(_world: ForestWorld = null) -> void:
	var says: Announcer = Announcer.new()
	root.add_child(says)
	var said: Array[String] = []
	says.shown.connect(func(title: String) -> void: said.append(title))
	var pass_by: Callable = func() -> void:  # the one on the screen is over
		says._tween.kill()
		says._next()
	says.hush(true)
	says.announce("Level 2")
	says.announce("Quest Complete", "", false, true)
	says.announce("The story goes on", "", false, true)
	says.announce("Quest Accepted")
	_check("announcer: silent while somebody talks", said.is_empty() and says.is_speaking())
	says.hush(false)
	for i: int in 4:
		if says._busy:
			pass_by.call()
	_check("announcer: of a pile only what matters is said, in its order", said == ["Level 2", "Quest Accepted"] and not says.is_speaking(), str(said))
	said.clear()
	says.announce("Quest Complete", "", false, true)
	pass_by.call()
	_check("announcer: a small one alone is said", said == ["Quest Complete"], str(said))
	said.clear()
	for w: String in ["a", "b", "c", "d"]:
		says.announce(w)
	for i: int in 4:
		pass_by.call()
	_check("announcer: nothing important is ever left out", said == ["a", "b", "c", "d"], str(said))
	said.clear()
	says.announce("Night falls")
	says.hush(true)
	says.hush(false)
	_check("announcer: cut off by a talk at once, it is said again after it", said == ["Night falls", "Night falls"], str(said))
	says.free()


## Whoever swears teaches their stations, and that is said once.
func _test_taught(_world: ForestWorld = null) -> void:
	var story: Story = Story.new()
	story.enabled = true
	var heard: Array = []
	story.taught.connect(func(ids: PackedStringArray) -> void: heard.append(Array(ids)))
	story.swear("tor")
	story.swear("tor")
	story.swear("bram")
	_check("story: who swears tells what can be made with them, once", heard == [["furnace", "weapon_station"]] and story.is_known("furnace"), str(heard))
	_check("story: ... and in words", Story.made_with("furnace", true) == "Tor Ashby can make them with you", Story.made_with("furnace", true))
	story.free()


## The night he wakes up in gives way to the day once the wolves are gone; places found are not told of till then.
func _test_called_dawn(_world: ForestWorld = null) -> void:
	var clock: WorldClock = WorldClock.new()
	var breaks: Array[int] = [0]
	clock.daybreak.connect(func() -> void: breaks[0] += 1)
	for from: float in [WorldClock.DEEP, 0.85, WorldClock.DUSK + 0.02]:
		clock.time = from
		clock._apply()
		breaks[0] = 0
		var dark: float = clock.darkness()
		clock.break_day()
		var jump: float = absf(clock.darkness() - dark)
		var steepest: float = 0.0
		var secs: float = 0.0
		while clock.darkness() > 0.0 and secs < 120.0:
			var was: float = clock.darkness()
			clock._process(0.1)
			secs += 0.1
			steepest = maxf(steepest, absf(clock.darkness() - was))
		_check("clock: a called dawn comes smoothly (from %.2f)" % from, jump < 0.01 and steepest < 0.01 and secs <= WorldClock.CALLED_DAWN + 1.0, "%.1f s, jump %.3f, step %.4f" % [secs, jump, steepest])
	var at: float = clock.time
	clock._process(1.0)
	_check("clock: ... then the day goes at its own pace", is_equal_approx(clock.time - at, 1.0 / (WorldClock.DAY_MINUTES * 60.0)))
	clock.time = 0.3
	clock.break_day()
	_check("clock: by day nothing happens", clock.time == 0.3)
	clock.free()
	var says: Announcer = Announcer.new()
	root.add_child(says)
	var who: Player3D = (load("res://scenes/player/player_3d.tscn") as PackedScene).instantiate()
	root.add_child(who)
	var rewards: ExperienceRewards = ExperienceRewards.new()
	says.setup(who, rewards)
	var early: Array[bool] = [true]
	says.no_places = func() -> bool: return early[0]
	rewards.discovered.emit("Still Pond")
	var quiet: bool = not says.is_speaking()
	early[0] = false
	rewards.discovered.emit("Stone Spring")
	_check("announcer: no places at the very beginning, then as ever", quiet and says._title == "Stone Spring", says._title)
	says.free()
	rewards.free()
	who.free()


func _test_settings(_world: ForestWorld = null) -> void:
	var said: Array[StringName] = []
	var hear: Callable = func(id: StringName) -> void: said.append(id)
	GameSettings.news().changed.connect(hear)
	var all: Array = GameSettings.PARTS.values().reduce(func(a: Array, b: Array) -> Array: return a + b, [])
	_check("settings: everything starts at its default, within its limits", all.all(func(r: Dictionary) -> bool:
		return GameSettings.is_same_value(GameSettings.value(r["id"]), r["default"]) and (r["id"] == &"quality" or GameSettings.is_same_value(GameSettings._fit(r["id"], r["default"]), r["default"]))))
	GameSettings.put(&"volume_weather", 0.5)
	GameSettings.put(&"volume_weather", 0.5)
	var bus: int = AudioServer.get_bus_index(GameSettings.bus(GameSettings.WEATHER))
	_check("settings: a quieter storm, said once, on its own bus", said == ([&"volume_weather"] as Array[StringName]) and is_equal_approx(AudioServer.get_bus_volume_db(bus), linear_to_db(0.25)))
	GameSettings.put(&"volume_weather", 0.0)
	_check("settings: at nothing it is silent", AudioServer.is_bus_mute(bus))
	GameSettings.put(&"brightness", 99.0)
	GameSettings.put(&"minimap", "yes")
	_check("settings: no nonsense", GameSettings.value(&"brightness") == 1.5 and GameSettings.on(&"minimap"))
	GameSettings.put(&"quality", 0)
	var light: bool = GameSettings.value(&"quality") == 0 and not GameSettings.on(&"mist") and is_equal_approx(GameSettings.value(&"sharpness"), 0.7)
	GameSettings.put(&"mist", true)
	_check("settings: a quality sets the rest; changed by hand it is none of the three", light and GameSettings.value(&"quality") == -1)
	InputProvider.ensure_action(&"toggle_map", [KEY_M] as Array[Key])
	InputProvider.ensure_action(&"toggle_talents", [KEY_K, KEY_N] as Array[Key])
	GameSettings.set_key(&"toggle_map", KEY_K)
	var k: InputEvent = GameSettings._event(KEY_K)
	k.pressed = true
	k.device = InputEventKey.new().device
	var n: InputEventKey = InputEventKey.new()  # as a keyboard sends it
	n.physical_keycode = KEY_N
	_check("settings: a second key works from the start", InputMap.event_is_action(n, &"toggle_talents"))
	_check("settings: a key that was another's changes places", GameSettings.key_of(&"toggle_talents") == KEY_M and InputMap.event_is_action(k, &"toggle_map") and not InputMap.event_is_action(k, &"toggle_talents"))
	GameSettings.set_key(&"toggle_map", KEY_N)
	_check("settings: a second key goes to who asks for it", not InputMap.event_is_action(n, &"toggle_talents"))
	_check("settings: Esc and the action bar are never given away", not GameSettings.set_key(&"toggle_map", KEY_ESCAPE) and not GameSettings.set_key(&"toggle_map", KEY_1) and GameSettings.key_of(&"toggle_map") == KEY_N)
	GameSettings.load_file()
	_check("settings: kept in their file", GameSettings.value(&"brightness") == 1.5 and GameSettings.key_of(&"toggle_map") == KEY_N and GameSettings.on(&"mist") and GameSettings.value(&"volume_weather") == 0.0)
	var window: SettingsWindow = SettingsWindow.new()
	root.add_child(window)
	window.set_open(true)
	var page: SettingsPage = window.page
	_press(window, KEY_D)
	_check("settings: right turns the chosen slider up", window.is_open and paused and page.part() == "Sound" and GameSettings.value(&"volume") == 1.0)
	_press(window, KEY_A)
	_check("... and left down", is_equal_approx(GameSettings.value(&"volume"), 0.95))
	page.open_tab(3)
	page.listen(&"toggle_journal")
	var esc: InputEvent = GameSettings._event(KEY_ESCAPE)
	esc.pressed = true
	window._input(esc)
	_check("settings: Esc while it waits for a key only stops the waiting", window.is_open and page.listening == &"" and GameSettings.key_of(&"toggle_journal") == 0)
	page.listen(&"toggle_journal")
	var l: InputEvent = GameSettings._event(KEY_L)
	l.pressed = true
	window._input(l)
	_check("settings: the journal gets a key", GameSettings.key_of(&"toggle_journal") == KEY_L)
	_press(window, KEY_ESCAPE)
	_check("settings: Esc closes them", not window.is_open and not paused)
	for part: String in SettingsPage.TABS:
		GameSettings.reset(part)
	_check("settings: back to defaults", GameSettings.key_of(&"toggle_map") == KEY_M and InputMap.event_is_action(k, &"toggle_talents") and InputMap.event_is_action(n, &"toggle_talents")
		and all.all(func(r: Dictionary) -> bool: return GameSettings.is_same_value(GameSettings.value(r["id"]), r["default"])))
	GameSettings.news().changed.disconnect(hear)
	window.free()
	DirAccess.remove_absolute(GameSettings.path)


func _test_explored(world: ForestWorld) -> void:
	var player: Player3D = _add_player(world)
	var seen: ExploredMap = ExploredMap.new()
	root.add_child(seen)
	var away: Vector2 = WorldPlaces.centre("wolf_territory")
	_check("mist: at first he knows nothing", not seen.knows(away) and seen.share() == 0.0)
	seen.setup(player)
	await physics_frame
	await physics_frame
	var here: Vector2 = Vector2(player.global_position.x, player.global_position.z)
	_check("mist: he knows what is round him, not what is far", seen.knows(here) and seen.knows(here + Vector2(30, 0)) and not seen.knows(here + Vector2(60, 0)) and not seen.knows(away))
	var t0: int = Time.get_ticks_usec()
	for i: int in 20:
		seen.see(away + Vector2(i * 2.0, 0))
	var one: float = (Time.get_ticks_usec() - t0) / 20000.0
	_check("mist: a step of it takes under 2 ms", one < 2.0, "%.2f ms" % one)
	_check("mist: where he has been stays known", seen.knows(away) and seen.knows(here))
	var view: MapView = MapView.new()
	view.size = Vector2(800, 800)
	root.add_child(view)
	view.setup(world, player, null, seen)
	_check("mist: the map shows marks only there", view._visible(view.world_to_local(away), 5.0) and not view._visible(view.world_to_local(WorldPlaces.centre("serpent_stones")), 5.0))
	view.view_size = ForestTerrain.SIZE
	_check("mist: a quest's goal is shown in it all the same", view._in_view(view.world_to_local(world.scatter.sites["trapper_cabin"]), 10.0) and not view._visible(view.world_to_local(world.scatter.sites["trapper_cabin"]), 10.0))
	var state: Dictionary = JSON.parse_string(JSON.stringify(seen.save_state()))
	var other: ExploredMap = ExploredMap.new()
	other.load_state(state)
	_check("mist: saved and loaded it is the same", other._near == seen._near, "%d B" % JSON.stringify(state).length())
	other.load_state({"cells": ExploredMap.CELLS, "near": "nonsense"})
	_check("mist: a damaged record changes nothing", other._near == seen._near)
	for n: Node in [view, other, seen, player]:
		n.free()


## Stations and chests carried in the backpack: from the bar and the menu into placing without the hammer, any angle,
## working where they stand, back with the hammer; a chest that keeps things and is taken only empty; saving, old saves.
func _test_carried_things(world: ForestWorld) -> void:
	var player: Player3D = _add_player(world)
	var base: BaseBuilder = BaseBuilder.new()
	root.add_child(base)
	base.setup(world, player)
	var mode: BuildMode = BuildMode.new()
	root.add_child(mode)
	mode.setup(base, player, null)
	player.gatherer.build_wanted.connect(mode.start)
	var inv: Inventory = player.inventory
	var home: Vector2 = world.scatter.sites["homestead"]
	var spot: Vector2 = home + StationYard.SPOTS[2][1]
	player.global_position = Vector3(spot.x, world.height_at(spot.x, spot.y), spot.y + 3.5)
	await physics_frame
	var furnace: ItemDefinition = _item("furnace")
	inv.add(furnace, 1)
	_check("a station takes no key by itself, but can be put on one", not player.tools.slots.has(furnace) and ToolBelt.accepts(furnace))
	if mode.active:
		mode.set_active(false)
	player.tools.bind(9, furnace)
	player.gatherer.use_slot(9)
	mode.aim = Vector3(spot.x, 0, spot.y)
	mode._refresh()
	_check("its key starts putting it up, no hammer in hand, its front to the camera", mode.single and mode.chosen.id == "furnace" and mode.angle() == 0 and mode.fit["ok"], str(mode.fit))
	var r: InputEventKey = InputEventKey.new()
	r.physical_keycode = KEY_R
	r.pressed = true
	mode._unhandled_input(r)
	for i: int in 10:
		var wheel: InputEventMouseButton = InputEventMouseButton.new()
		wheel.button_index = MOUSE_BUTTON_WHEEL_UP
		wheel.shift_pressed = true
		wheel.pressed = true
		mode._unhandled_input(wheel)
	mode._refresh()
	_check("R and ten times Shift + wheel: 25 degrees", mode.angle() == 25, str(mode.angle()))
	var up: bool = mode.place()
	await physics_frame
	var front: Vector2 = spot + Vector2(sin(deg_to_rad(25.0)), cos(deg_to_rad(25.0))) * 1.6
	var there: CraftingStation3D = CraftingStation3D.nearest(root.get_tree(), front, 1.5)
	_check("up it stands, works and blocks the way; the key is free again", up and not mode.active and there != null and there.definition.id == "furnace"
		and not inv.has("furnace") and not player.tools.slots.has(furnace) and base.pieces[0]["body"].collision_layer & 1 == 1)
	var chest_item: ItemDefinition = _item("storage_chest")
	inv.add(chest_item, 1)
	mode.start(chest_item)
	mode._refresh()
	_check("nothing stands in anything else", not mode.fit["ok"] and not mode.place(), str(mode.fit))
	mode.aim = Vector3(spot.x - 3.3, 0, spot.y)
	mode._refresh()
	_check("the chest beside it", mode.place() and base.pieces.size() == 2, str(mode.fit))
	var chest: Dictionary = base.pieces[1]
	var store: Inventory = chest["store"]
	var window: StorageWindow = StorageWindow.new()
	root.add_child(window)
	window.setup(player)
	world.base = base
	var forager: Forager3D = player.get_node("Forager")
	forager.store_used.connect(func(rec: Dictionary) -> void: window.open_at(rec["def"], rec["store"], rec))
	player.global_position = Vector3(spot.x - 3.3, world.height_at(spot.x - 3.3, spot.y + 1.5), spot.y + 1.5)
	await _ticks(6)
	_check("E at the chest is offered", forager.offer.has("store"), str(forager.offer.get("name", "")))
	(player.input_provider as ScriptedInputProvider).press(InputProvider.INTERACT)
	await _ticks(3)
	_check("... and opens it beside the backpack", window.is_open and window.store == store and store.size() == 24 and paused)
	inv.add(_item("stone"), 40)
	var sword: int = inv.slot_of("iron_sword")
	if sword < 0:
		inv.add(_item("iron_sword"), 1)
		sword = inv.slot_of("iron_sword")
	player.tools.bind(player.tools.slots.find(_item("iron_sword")), null)  # off the bar: a chest takes what is in the backpack
	sword = inv.slot_of("iron_sword")
	inv.set_enchant(sword, 3)
	var stones: int = inv.get_amount("stone")
	for i: int in 20:
		await process_frame
	await _drag(window.bag_slot(inv.slot_of("stone")), window.chest_slot(5))
	await process_frame
	_check("a stack dragged into the chest lies there, not in the backpack", store.get_slot(5) != null and store.get_slot(5).item.id == "stone" and store.get_amount("stone") + inv.get_amount("stone") == stones)
	window.send(window.bag_slot(sword))
	var kept: int = store.slot_of("iron_sword")
	var overlap: bool = false
	for a: ItemSlot in window._bag:
		overlap = overlap or not Rect2(StorageWindow.BAG_X - 1, 120, StorageWindow.BAG_W + 2, 710).encloses(Rect2(a.position, a.size)) \
			or window._bag.any(func(b: ItemSlot) -> bool: return b != a and Rect2(b.position, b.size).intersects(Rect2(a.position, a.size).grow(-1)))
	_check("the backpack lies by kind, every slot in its own place", not overlap)
	inv.add(_item("stone"), 3)
	_check("what the chest holds already is marked and counted", window.belongs(inv.get_slot(inv.slot_of("stone"))) and window._bag[inv.slot_of("stone")]._marked)
	inv.remove("stone", 3)
	window.rename("  Ores & hides ")
	_check("the chest has the name the player gave it", window.title() == "Ores & hides" and chest["title"] == "Ores & hides")
	_check("a sword goes with its enchantment and leaves the bar", kept >= 0 and store.get_slot(kept).enchant == 3 and not inv.has("iron_sword") and not player.tools.slots.has(_item("iron_sword")))
	window.set_open(false)
	var saved: Dictionary = JSON.parse_string(JSON.stringify(base.save_state()))
	var laid: int = store.get_amount("stone")
	player.tools.select(player.tools.slots.find(_item(BuildMode.HAMMER)))
	mode.set_dismantling(true)
	mode.hover = chest
	_check("a chest with things in it stays", mode.active and not mode.take_down() and base.pieces.size() == 2)
	window.store = store
	window._take_all()
	mode.hover = chest
	_check("emptied it goes back to the backpack, the sword still +3", mode.take_down() and inv.has("storage_chest") and base.pieces.size() == 1 and inv.enchant_of("iron_sword") == 3 and inv.get_amount("stone") == stones)
	mode.hover = base.pieces[0]
	_check("the station too, as any wall does", mode.take_down() and inv.has("furnace") and base.pieces.is_empty())
	base.load_state(saved)
	var again: Inventory = base.pieces[1]["store"]
	_check("saved: the name of the chest", base.pieces[1].get("title", "") == "Ores & hides")
	_check("saved: the station as it stood and what is in the chest", base.knows_stations and base.pieces[0].has("station") and is_equal_approx(wrapf(base.pieces[0]["yaw"], -PI, PI), snappedf(deg_to_rad(25.0), 0.0001))
		and laid > 0 and again.get_amount("stone") == laid and again.get_slot(again.slot_of("iron_sword")).enchant == 3)
	base.load_state({"pieces": []})
	var yard: WorldStations3D = WorldStations3D.new()
	root.add_child(yard)
	yard.setup(world, base)
	var old: bool = not base.knows_stations
	yard.stand_in_yard(["campfire", "workbench"])
	mode.hover = base.pieces[0]
	mode.set_dismantling(true)
	mode.hover = base.pieces[0]
	_check("an old journey's stations stand in the yard and can be carried off", old and base.pieces.size() == 2 and mode.take_down() and base.pieces.size() == 1)
	world.base = null
	for n: Node in [window, yard, mode, base, player]:
		n.queue_free()
	await physics_frame


## The shelf of the build menu: every tab's shapes and materials fit on it, pointing shows a shape great and on the card, a click takes it.
func _build_shelf(mode: BuildMode, player: Player3D) -> void:
	var menu: BuildMenu = BuildMenu.new()
	root.add_child(menu)
	menu.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	menu.setup(mode, player)
	menu._on_toggled(true)
	var bad: PackedStringArray = []
	for t: String in BuildPieceDefinition.TABS:
		menu.show_tab(t)
		await process_frame
		await process_frame
		var spots: Array[Dictionary] = menu._page._spots
		var tiles: int = spots.filter(func(s: Dictionary) -> bool: return (s["tell"] as Callable).is_valid()).size()
		if tiles != menu.shown().size() or tiles == 0:
			bad.append("%s: %d of %d" % [t, tiles, menu.shown().size()])
		for s: Dictionary in spots:
			var r: Rect2 = s["rect"]
			if not Rect2(Vector2.ZERO, menu._page.size).encloses(r) or r.size.x < 80.0 or spots.any(func(o: Dictionary) -> bool: return o != s and (o["rect"] as Rect2).grow(-1).intersects(r)):
				bad.append("%s: %s" % [t, r])
	_check("the build shelf shows every shape of every tab, none over another", bad.is_empty(), ", ".join(bad.slice(0, 4)))
	menu.show_tab("Walls")
	await process_frame
	await process_frame
	var third: BuildPieceDefinition = menu.shown()[2]
	var at: Vector2 = Vector2.ZERO
	for s: Dictionary in menu._page._spots:
		if (s["tell"] as Callable).is_valid() and (s["tell"] as Callable).get_bound_arguments()[0] == third:
			at = (s["rect"] as Rect2).get_center()
	menu._page._point(at)
	await process_frame
	await process_frame
	_check("pointing at a shape shows it great and on its card", menu._on_stage == third and menu._card.visible and menu._card.text().begins_with(third.item.display_name), menu._card.text().left(40))
	menu._page.press(at)
	_check("... and a click takes it in hand", mode.chosen == third)
	mode.choose(null)
	menu.queue_free()


## Building: the pieces and their recipes, the grid (floors level, walls on edges and on each other, roofs on walls,
## doors in doorways), standing on a floor, placing and taking down with the hammer, saving.
func _test_building(world: ForestWorld) -> void:
	var defs: Dictionary[String, BuildPieceDefinition] = BuildPieceDefinition.load_all()
	var bad: PackedStringArray = []
	for id: String in defs:
		var d: BuildPieceDefinition = defs[id]
		var made: String = d.material.id if d.material != null else id  # a shape is made of its material, the rest one by one
		if d.collection != "":  # given, never made: _test_collections
			continue
		if d.npc != "":  # an oath, given too: _test_oaths
			continue
		var maker: String = "builder_bench"
		if id in Story.BY_HAND:
			maker = "hand"
		elif d.station != "" or d.storage > 0:
			maker = "workbench"
			for n: NpcDefinition in NpcDefinition.of_camp():
				if n.teaches.has(id) or (d.storage > 0 and n.id == "bram"):
					maker = "npc_" + n.id
		if d.item == null or d.item.icon == null or not ResourceLoader.exists("res://data/recipes/%s.tres" % made) \
				or not (load("res://data/recipes/%s.tres" % made) as RecipeDefinition).stations[0] == maker or not d.tab in BuildPieceDefinition.TABS \
				or (d.station == "" and not ResourceLoader.exists("res://assets/source_models/wildwood/%s.gltf" % d.model)) or (d.material != null and (d.cost <= 0 or d.material.icon == null)):
			bad.append(id)
	_check("150 building pieces, each with an icon and a model, made at the Builder's Bench (shapes of their material; stations and chests with the people who teach them)", defs.size() >= 150 and bad.is_empty(), ", ".join(bad))
	var shapes_ok: bool = true
	for t: String in ["Foundations", "Walls", "Roofs"]:
		for d: BuildPieceDefinition in BuildPieceDefinition.of_tab(t):
			shapes_ok = shapes_ok and (d.material != null or d.snap == "door")
	var block_recipe: RecipeDefinition = load("res://data/recipes/block_wood.tres")
	_check("walls, floors and roofs are built of materials the bench makes by the ten", shapes_ok and block_recipe.amount == 10 and BuildPieceDefinition.materials_of("Walls").size() >= 8)
	var player: Player3D = _add_player(world)
	await physics_frame
	_check("the hammer is in the starting kit, on the bar", player.tools.slots.has(ItemDefinition.by_id(BuildMode.HAMMER)) and player.inventory.has(BuildMode.HAMMER))
	var base: BaseBuilder = BaseBuilder.new()
	root.add_child(base)
	base.setup(world, player)
	var cam: Camera3D = Camera3D.new()
	root.add_child(cam)
	var mode: BuildMode = BuildMode.new()
	root.add_child(mode)
	mode.setup(base, player, cam)
	var snap: BuildSnap = BuildSnap.new(base)
	var floor_def: BuildPieceDefinition = defs["floor_boards"]
	# A free flat cell near the start, with room round it (a floor would fit on every cell next to it too, so walls and storeys have room).
	var c: Vector2i = Vector2i.ZERO
	var start: Vector3 = world.spawn_point()
	for n: int in 1500:
		var q: Vector2 = Vector2(start.x, start.z) + Vector2.from_angle(n * 2.4) * (10.0 + n * 0.2)
		c = BaseBuilder.block_of(q)
		var good: bool = true
		for k: Vector2i in [Vector2i.ZERO, Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1), Vector2i(1, 1), Vector2i(1, -1), Vector2i(2, 0)]:
			var m: Vector2 = BaseBuilder.block_middle(c + k)
			good = good and snap.fit(floor_def, Vector3(m.x, world.height_at(m.x, m.y), m.y), [], {}, 0, Vector3(m.x, 0, m.y))["ok"]
		if good:
			break
	var mid: Vector2 = BaseBuilder.block_middle(c)
	player.global_position = Vector3(mid.x, world.height_at(mid.x, mid.y), mid.y + 5.0)
	var tile: ItemDefinition = floor_def.material
	player.inventory.remove(tile.id, player.inventory.get_amount(tile.id))
	var got: int = 0
	player.tools.select(player.tools.slots.find(ItemDefinition.by_id(BuildMode.HAMMER)))
	_check("the hammer in hand opens building", mode.active)
	await _build_shelf(mode, player)
	mode.choose(floor_def)
	mode.aim = Vector3(mid.x, 0, mid.y)
	mode._refresh()
	_check("without its material in the backpack it can't be placed", not mode.place() and base.pieces.is_empty())
	player.inventory.add(tile, floor_def.cost * 2 + 3)
	mode._refresh()
	_check("the material is enough for so many pieces", mode.owned(floor_def) == 2)
	var placed: bool = mode.place()
	_check("placing a floor spends its material", placed and base.floors.has(BaseBuilder.cell_of(mid)) and player.inventory.get_amount(tile.id) == got + floor_def.cost + 3)
	var fy: float = base.floor_at(mid.x, mid.y)
	_check("the player stands on the floor, not in it", is_equal_approx(world.stand_height(mid.x, mid.y), maxf(fy, world.height_at(mid.x, mid.y))) and fy >= world.height_at(mid.x, mid.y) - 0.01)
	var m2: Vector2 = BaseBuilder.block_middle(c + Vector2i(1, 0))
	mode.aim = Vector3(m2.x, 0, m2.y)
	mode._refresh()
	_check("the next floor joins it, level where it can", mode.place() and base.floors.has(BaseBuilder.cell_of(m2)))
	_check("…and then the material is spent", not mode.place() and mode.owned(floor_def) == 0)
	# Walls round the first cell, one on another, a roof on top.
	var me: Vector3 = player.global_position
	# The grid of 1.5 m: a half floor goes beside the floor, half a piece deep, over two cells of the grid.
	var hm: Vector2 = mid + BaseBuilder.to_world(Vector2(0.2, -2.2))
	var hf: Dictionary = snap.fit(defs["floor_boards_half"], Vector3(hm.x, 0, hm.y), [], {}, 0, me)
	var hf_turned: Dictionary = snap.fit(defs["floor_boards_half"], Vector3(hm.x, 0, hm.y), [], {}, 1, me)
	_check("a half floor lies half a piece from the floor's middle, 3 x 1.5 m, and R turns it", hf["ok"] and is_equal_approx(Vector2((hf["pos"] as Vector3).x, (hf["pos"] as Vector3).z).distance_to(mid), 2.25)
			and BaseBuilder.cells_under(defs["floor_boards_half"], hf["pos"], hf["yaw"]).size() == 2 and BaseBuilder.turned_size(defs["floor_boards_half"], hf_turned["yaw"]) == Vector2(1.5, 3.0),
			"%s %s" % [hf, hf_turned])
	var on_floor: Dictionary = snap.fit(floor_def, Vector3(mid.x, 0, mid.y), [], {}, 0, me)
	var half_over: Dictionary = snap.fit(floor_def, Vector3(mid.x, 0, mid.y) + Vector3(BaseBuilder.to_world(Vector2(1.0, 0)).x, 0, BaseBuilder.to_world(Vector2(1.0, 0)).y), [], {}, 0, me)
	_check("no floor over a floor, not even half a piece over", not on_floor["ok"] and not half_over["ok"])

	var wall: BuildPieceDefinition = defs["wall_log"]
	var edge_points: Array[Vector2] = []  # the four sides of the cell, in the turned grid
	for side: Vector2 in [Vector2(0.3, -1.4), Vector2(0.3, 1.4), Vector2(-1.4, 0.3), Vector2(1.4, 0.3)]:
		edge_points.append(mid + BaseBuilder.to_world(side))
	var walls_ok: bool = true
	for p: Vector2 in edge_points:
		var f: Dictionary = snap.fit(wall if p != edge_points[1] else defs["wall_log_door"], Vector3(p.x, 0, p.y), [], {}, 0, me)
		walls_ok = walls_ok and f["ok"] and is_equal_approx((f["pos"] as Vector3).y, maxf(fy, base.floor_at(m2.x, m2.y)) if p == edge_points[3] else fy)
		if f["ok"]:
			base.add(wall if p != edge_points[1] else defs["wall_log_door"], f["pos"], f["yaw"], f["key"])
	_check("walls stand on the edges of the floor (a whole wall on two edges of the 1.5 m grid)", walls_ok and base.edges.size() == 8)
	var across_p: Vector2 = mid + BaseBuilder.to_world(Vector2(0.02, 0.8))
	var across: Dictionary = snap.fit(defs["wall_log_half"], Vector3(across_p.x, 0, across_p.y), [], {}, 0, me)
	var across_g: Vector2 = BaseBuilder.to_grid(Vector2((across["pos"] as Vector3).x, (across["pos"] as Vector3).z)) - BaseBuilder.to_grid(mid)
	_check("a half wall goes across the middle of a floor where the cursor is on that line: rooms of 1.5 m", across["ok"] and across_g.is_equal_approx(Vector2(0, 0.75)) and is_equal_approx((across["pos"] as Vector3).y, fy), "%s %s" % [across, across_g])
	var upper: Dictionary = snap.fit(wall, Vector3(edge_points[0].x, 0, edge_points[0].y), [], {}, 0, me)
	_check("a wall on a wall goes one storey up", upper["ok"] and is_equal_approx((upper["pos"] as Vector3).y, fy + BuildPieceDefinition.WALL_H))
	var roof: Dictionary = snap.fit(defs["roof_thatch"], Vector3(mid.x, 0, mid.y), [], {}, 0, me)
	_check("a roof sits on the tops of the walls", roof["ok"] and is_equal_approx((roof["pos"] as Vector3).y, fy + BuildPieceDefinition.WALL_H))
	var corner: Dictionary = snap.fit(defs["roof_slate_corner"], Vector3(mid.x, 0, mid.y), [], {}, 1, me)
	var pyramid: Dictionary = snap.fit(defs["roof_thatch_pyramid"], Vector3(mid.x, 0, mid.y), [], {}, 0, me)
	_check("roof corners and pyramids sit there too", corner["ok"] and pyramid["ok"] and is_equal_approx((corner["pos"] as Vector3).y, fy + BuildPieceDefinition.WALL_H))
	var narrow: Dictionary = snap.fit(defs["roof_thatch_narrow"], Vector3(mid.x, 0, mid.y) + Vector3(BaseBuilder.to_world(Vector2(0.5, 0)).x, 0, BaseBuilder.to_world(Vector2(0.5, 0)).y), [], {}, 0, me)
	var nridge: Dictionary = snap.fit(defs["ridge_slate_narrow"], Vector3(mid.x, 0, mid.y), [], {}, 0, me)
	_check("a narrow roof and a narrow ridge cover half the cell on the walls' tops", narrow["ok"] and nridge["ok"] and is_equal_approx((narrow["pos"] as Vector3).y, fy + BuildPieceDefinition.WALL_H)
			and BaseBuilder.cells_under(defs["roof_thatch_narrow"], narrow["pos"], narrow["yaw"]).size() == 2, "%s %s" % [narrow, nridge])
	var lean: Dictionary = snap.fit(defs["roof_turf_small"], Vector3(edge_points[1].x, 0, edge_points[1].y) + Vector3(0, 0, 0), [], {}, 0, me)
	_check("a small roof hangs just under the top of a wall", lean["ok"] and is_equal_approx((lean["pos"] as Vector3).y, fy + BuildPieceDefinition.WALL_H - BuildPieceDefinition.RISE / 2.0))
	# Half walls: two on the upper storey of one edge, a whole wall on them goes up again; a half-height wall is half as tall.
	var up_edge: Vector2 = edge_points[0]
	var along_w: Vector2 = BaseBuilder.to_world(Vector2(1, 0))
	var h1: Dictionary = snap.fit(defs["wall_wattle_half"], Vector3(up_edge.x + along_w.x * 0.7, 0, up_edge.y + along_w.y * 0.7), [], {}, 0, me)
	var hb: Dictionary = base.add(defs["wall_wattle_half"], h1["pos"], h1["yaw"], h1["key"])
	var h2: Dictionary = snap.fit(defs["wall_wattle_half"], Vector3(up_edge.x - along_w.x * 0.7, 0, up_edge.y - along_w.y * 0.7), [], {}, 0, me)
	_check("two half walls stand side by side on one edge", h1["ok"] and h2["ok"] and is_equal_approx((h1["pos"] as Vector3).y, (h2["pos"] as Vector3).y)
			and (Vector2((h1["pos"] as Vector3).x, (h1["pos"] as Vector3).z)).distance_to(Vector2((h2["pos"] as Vector3).x, (h2["pos"] as Vector3).z)) > 1.4)
	base.remove(hb)
	await physics_frame  # its body goes at the end of the frame
	await physics_frame
	var sh: Dictionary = snap.fit(defs["wall_field_short"], Vector3(up_edge.x, 0, up_edge.y), [], {}, 0, me)
	var sb: Dictionary = base.add(defs["wall_field_short"], sh["pos"], sh["yaw"], sh["key"])
	var sh2: Dictionary = snap.fit(defs["wall_field_short"], Vector3(up_edge.x, 0, up_edge.y), [], {}, 0, me)
	_check("a wall of half height takes another on top, half a storey up", sh2["ok"] and is_equal_approx((sh2["pos"] as Vector3).y - (sh["pos"] as Vector3).y, 1.5),
			"%s %s → %s %s %s" % [sh["ok"], sh["pos"], sh2["ok"], sh2["pos"], sh2.get("why", "")])
	base.remove(sb)
	await physics_frame  # the half-height wall's body goes at the end of the frame
	await physics_frame
	var gb: Dictionary = snap.fit(defs["gable_willow"], Vector3(up_edge.x, 0, up_edge.y), [], {}, 0, me)
	var hg: Dictionary = snap.fit(defs["gable_field_half"], Vector3(up_edge.x + along_w.x * 0.7, 0, up_edge.y + along_w.y * 0.7), [], {}, 0, me)
	_check("every wall material has its gables in the Walls tab; a half gable stands on half an edge", gb["ok"] and hg["ok"] and is_equal_approx((gb["pos"] as Vector3).y, fy + BuildPieceDefinition.WALL_H)
			and BuildPieceDefinition.of_tab("Walls").filter(func(d: BuildPieceDefinition) -> bool: return d.snap == "gable").size() == 24
			and BuildPieceDefinition.of_tab("Roofs").filter(func(d: BuildPieceDefinition) -> bool: return d.snap == "gable").is_empty()
			and BaseBuilder.edges_under(defs["gable_field_half"], hg["pos"], hg["yaw"]).size() == 1, "%s %s %d" % [gb, hg, BuildPieceDefinition.of_tab("Walls").filter(func(d: BuildPieceDefinition) -> bool: return d.snap == "gable").size()])
	var door: Dictionary = snap.fit(defs["door_plank"], Vector3(edge_points[1].x, 0, edge_points[1].y), [], {}, 0, me)
	_check("a door hangs in the doorway", door["ok"] and door["on"] != "")
	var leaf: Dictionary = base.add(defs["door_plank"], door["pos"], door["yaw"], door["key"])
	leaf["on"] = door["on"]
	var away: Dictionary = snap.fit(defs["door_plank"], Vector3(mid.x + 30.0, 0, mid.y), [], {}, 0, me)
	_check("…and nowhere else", not away["ok"])
	base.toggle(leaf)
	_check("E opens the door", leaf["open"] and not base.nearest_door(base.door_middle(leaf), 2.0).is_empty())
	var cut: int = base.pieces.size()
	# Saved and put back.
	var state: Dictionary = JSON.parse_string(JSON.stringify(base.save_state()))
	base.load_state(state)
	_check("what is built is saved and comes back", base.pieces.size() == cut and base.floors.has(BaseBuilder.cell_of(mid)) and base.edges.size() == 8 and base.nearest_door(base.door_middle(leaf), 3.0).get("open", false))
	# Taken down with the hammer: what leans on it comes with it, back into the backpack.
	var door_wall: Dictionary = {}
	for p: Dictionary in base.pieces:
		if (p["def"] as BuildPieceDefinition).doorway:
			door_wall = p
	var had: int = player.inventory.get_amount("block_wood")
	var had_door: int = player.inventory.get_amount("door_plank")
	mode.set_dismantling(true)
	mode.hover = door_wall
	_check("taking down a doorway takes its door too: its material and the door back to the backpack", mode.take_down() and base.pieces.size() == cut - 2
			and player.inventory.get_amount("block_wood") == had + defs["wall_log_door"].cost and player.inventory.get_amount("door_plank") == had_door + 1)
	mode.set_dismantling(false)
	player.tools.select(0)
	_check("another tool in hand leaves building", not mode.active)
	var wall_yaw: float = 0.0
	for p: Dictionary in base.pieces:
		if (p["def"] as BuildPieceDefinition).snap == "wall":
			wall_yaw = p["yaw"]
	_check("the grid stands at 45° to the camera: a house shows its corner", is_equal_approx(fposmod(wall_yaw, PI / 2.0), PI / 4.0))
	world.base = null
	for n: Node in [mode, cam, base, player]:
		n.queue_free()
	await process_frame


## Side quests (not in the game yet): their data, every step's target, and a quest taken, done and handed in.
func _test_quests(world: ForestWorld) -> void:
	var npcs: Dictionary[String, NpcDefinition] = NpcDefinition.load_all()
	var quests: Dictionary[String, QuestDefinition] = QuestDefinition.load_all()
	_check("quest givers and quests are there", npcs.size() >= 16 and quests.size() >= 60, "%d / %d" % [npcs.size(), quests.size()])
	var bad: PackedStringArray = []
	for id: String in quests:
		var q: QuestDefinition = quests[id]
		if not npcs.has(q.giver) or Array(q.befores()).any(func(b: String) -> bool: return not quests.has(b)):
			bad.append(id)
		for o: Dictionary in q.objectives:
			var t: String = o["target"]
			var ok: bool = true
			match o["kind"]:
				"kill":
					ok = ResourceLoader.exists("res://data/enemies/%s.tres" % t)
				"gather", "craft":
					ok = ItemDefinition.by_id(QuestDefinition.CLASSES.get(t, t)) != null
				"talk", "follow":
					ok = npcs.has(t)
			if o.get("place", "") != "" and QuestDefinition.spot(world, o["place"]) == world.scatter.sites.get("homestead", Vector2.ZERO) + Vector2(0, -60):
				ok = false
			if QuestDefinition.line(o) == "":
				ok = false
			if not ok:
				bad.append("%s:%s" % [id, t])
		for item: String in q.items:
			if ItemDefinition.by_id(item) == null:
				bad.append("%s reward %s" % [id, item])
	_check("every quest step and reward points at something real", bad.is_empty(), ", ".join(bad))
	var homeless: PackedStringArray = []
	for id: String in npcs:
		var n: NpcDefinition = npcs[id]
		if not world.scatter.sites.has(n.home) and not WorldPlaces.PLACES.has(n.home) and QuestDefinition.spot(world, n.home) == world.scatter.sites.get("homestead", Vector2.ZERO) + Vector2(0, -60):
			homeless.append(id)
		if not ResourceLoader.exists(n.model_path()):
			homeless.append(id + " (model)")
	_check("every quest giver has a home and a model", homeless.is_empty(), ", ".join(homeless))
	var faceless: PackedStringArray = []
	for id: String in npcs:
		if not npcs[id].model.begins_with("npc_"):
			continue
		var person: Node3D = (load(npcs[id].model_path()) as PackedScene).instantiate()
		var face: MeshInstance3D = person.find_child("Body", true, false)  # one mesh, head and all
		var clips: AnimationPlayer = person.find_child("AnimationPlayer", true, false)
		if face == null or clips == null or not ["idle", "walk", "talk", "wave"].all(func(c: String) -> bool: return clips.has_animation(c)):
			faceless.append(id)
		elif npcs[id].ghost:
			NpcActor3D.make_ghostly(person)
			for i: int in face.mesh.get_surface_count():
				var own: BaseMaterial3D = face.mesh.surface_get_material(i)
				if (face.get_active_material(i) as BaseMaterial3D).albedo_texture != own.albedo_texture:
					faceless.append(id + " (ghost)")
		person.free()
	_check("every person has a face and their moves, a ghost all its pictures", faceless.is_empty(), ", ".join(faceless))
	var log: QuestLog = QuestLog.new()
	var bag: Dictionary = {}
	log.count_items = func(item: String) -> int: return bag.get(item, 0)
	var q1: QuestDefinition = quests["maud_sheep"]
	var later: QuestDefinition = quests[npcs["bram"].quests[1]]
	_check("a quest that follows another waits for it", not log.can_take(later))
	log.take(q1)
	_check("a taken quest is tracked", log.state(q1.id) == "active" and log.tracked.has(q1.id))
	var o0: Dictionary = q1.objectives[0]
	log.near_place = func(place: String, at: Vector2) -> bool: return place == "" or at == QuestDefinition.spot(world, place)
	var there: Vector2 = QuestDefinition.spot(world, o0["place"]) if o0["place"] != "" else Vector2.ZERO
	log.killed(o0["target"], there + Vector2(500, 0) if o0["place"] != "" else there)
	for n: int in int(o0["count"]):
		log.killed(o0["target"], there)
	log.killed(o0["target"], there)
	_check("kills count up to the step and no further", log.have(q1, 0) == int(o0["count"]) and log.current_step(q1) == 1)
	bag[q1.objectives[1]["target"]] = 99
	log.refresh()
	_check("a quest with all steps done waits to be handed in", log.state(q1.id) == "ready")
	var list_q: QuestDefinition = quests["tor_ore"]
	var list_before: Dictionary = log.quests.duplicate(true)
	if list_q.after != "":
		log.quests[list_q.after] = {"state": "done", "steps": [], "choice": ""}
	log.take(list_q)
	bag["iron_ore"] = 2
	bag["coal"] = 99
	log.refresh()
	var whole: bool = log.step_span(list_q) == Vector2i(0, 3) and log.have(list_q, 0) == 0 and log.have(list_q, 1) == 2 and log.have(list_q, 2) == int(list_q.objectives[2]["count"])
	var to_mines: bool = list_q.objectives.all(func(o: Dictionary) -> bool: return o["place"] == {"copper_ore": "copper_mine", "iron_ore": "iron_mine", "coal": "coal_mine"}[o["target"]])
	_check("a list of things to gather shows and counts whole at once; ore asked for points to its mine", whole and to_mines and log.state(list_q.id) == "active",
		"span %s have %d %d %d" % [log.step_span(list_q), log.have(list_q, 0), log.have(list_q, 1), log.have(list_q, 2)])
	log.quests = list_before
	log.tracked.erase(list_q.id)
	var got: Array = []
	log.rewarded.connect(func(xp: int, _c: int, _i: Dictionary) -> void: got.append(xp))
	log.hand_in(q1)
	_check("handing in gives the rewards once", log.state(q1.id) == "done" and got == [q1.xp] and not log.tracked.has(q1.id))
	var back: QuestLog = QuestLog.new()
	back.load_state(JSON.parse_string(JSON.stringify(log.save_state())))
	_check("quests survive saving", back.state(q1.id) == "done")
	var rook: QuestDefinition = quests["rook_choice"]
	back.quests[rook.id] = {"state": "ready", "steps": [], "choice": ""}
	back.hand_in(rook, "rook_atones")
	var after: Array = quests.values().filter(func(q: QuestDefinition) -> bool: return q.needs == "rook_atones")
	_check("a choice opens the quests that need it", after.is_empty() or back.can_take(after[0]))
	log.free()
	back.free()


## The quests in the world: givers at home, night, a talk to take a quest, a thing to use, handing in, saving.
func _test_quest_world(world: ForestWorld) -> void:
	var player: Player3D = _add_player(world)
	var clock: WorldClock = WorldClock.new()
	root.add_child(clock)
	clock.setup(world)
	clock.running = false
	var qw: QuestWorld3D = QuestWorld3D.new()
	root.add_child(qw)
	qw.setup(world, player, clock, null)
	var far: PackedStringArray = []
	for id: String in qw.actors:
		var a: NpcActor3D = qw.actors[id]
		var at: Vector2 = Vector2(a.global_position.x, a.global_position.z)
		if not world.is_walkable(at.x, at.y) or at.distance_to(QuestDefinition.spot(world, a.npc.home) + a.npc.offset) > 30.0:
			far.append(id)
	var trader: NpcDefinition = NpcDefinition.by_id("silas")
	var rounds: MerchantRounds = MerchantRounds.new()
	root.add_child(rounds)
	rounds.setup(qw, player, trader)
	_check("the wandering merchant is nowhere at first, not at home either", not rounds.actor.visible and not qw.pins().any(func(p: Array) -> bool: return p[1] == "trade"))
	var was_at: Vector3 = player.global_position
	var came: Array[int] = [0, 0]
	var wrong: PackedStringArray = []
	var on_roads: Array[Vector2] = []
	for road: PackedVector2Array in world.terrain.paths + world.terrain.east.paths:
		for k: int in [road.size() / 4, road.size() / 2]:
			on_roads.append(road[k])
	for me: Vector2 in on_roads:
		player.global_position = Vector3(me.x, 0, me.y)
		came[1] += 1
		if not rounds.appear_now():
			continue
		came[0] += 1
		var him: Vector2 = Vector2(rounds.actor.global_position.x, rounds.actor.global_position.z)
		var off_road: float = INF
		for road: PackedVector2Array in world.terrain.paths + world.terrain.east.paths:
			for k: int in range(1, road.size()):
				off_road = minf(off_road, Geometry2D.get_closest_point_to_segment(him, road[k - 1], road[k]).distance_to(him))
		if off_road > 0.5 or him.distance_to(me) < 44.0 or him.distance_to(me) > 81.0 or not rounds.fits(him) or him.distance_to(ForestTerrain.CLEARING_C) < 45.0:
			wrong.append(str(him))
		for k: int in 600:  # a minute of his way
			rounds._process(0.1)
			him = Vector2(rounds.actor.global_position.x, rounds.actor.global_position.z)
			if rounds.about and (WorldPlaces.at(him, 0.0, true) != "" or him.distance_to(ForestTerrain.CLEARING_C) < 38.0):
				wrong.append("walks into %s" % him)
				break
		rounds._go_away()
	_check("the merchant comes along the roads, never into a place or the camp", came[0] > came[1] / 2 and wrong.is_empty(), "%d of %d, %s" % [came[0], came[1], ", ".join(wrong)])
	for me: Vector2 in on_roads:
		player.global_position = Vector3(me.x, 0, me.y)
		if rounds.appear_now():
			break
	qw._refresh_all()
	var signed: bool = rounds.actor.visible and qw.mark_of(trader) == "trade" and qw.pins().any(func(p: Array) -> bool: return p[1] == "trade")
	player.global_position = rounds.actor.global_position + Vector3(5, 0, 0)
	rounds._here = 0.0
	var stands: Vector3 = rounds.actor.global_position
	rounds._process(0.5)
	var waits: bool = rounds.about and rounds.actor.global_position == stands
	player.global_position = stands + Vector3(70, 0, 0)
	rounds._process(0.5)
	qw._refresh_all()
	_check("... he waits for who comes to him and is gone once nobody sees him, for a good while", signed and waits and not rounds.about and not rounds.actor.visible and rounds.rest == MerchantRounds.REST, "%s %s" % [signed, waits])
	rounds.allowed = func() -> bool: return false
	rounds._process(100.0)
	_check("... and not before he may", rounds.rest == MerchantRounds.REST)
	player.global_position = was_at
	rounds.queue_free()
	_check("quest givers stand on free ground at home", qw.actors.size() >= 16 and far.is_empty(), ", ".join(far))
	var ghosts: Array = qw.actors.values().filter(func(a: NpcActor3D) -> bool: return a.npc.ghost)
	clock.time = 0.3
	clock._apply()
	qw._refresh_all()
	var by_day: bool = ghosts.all(func(a: NpcActor3D) -> bool: return not a.visible)
	clock.time = 0.8
	clock._apply()
	qw._refresh_all()
	_check("night falls and the ghost walks only then", by_day and clock.is_night() and ghosts.all(func(a: NpcActor3D) -> bool: return a.visible) and (world.air == null or world.air.night > 0.9), "%d ghosts" % ghosts.size())
	clock.time = 0.3
	clock._apply()
	var aldous: NpcActor3D = qw.actors["aldous"]
	var q: QuestDefinition = QuestDefinition.by_id("aldous_oil")
	_check("a giver with a quest shows !", qw.mark_of(aldous.npc) == "offer", qw.mark_of(aldous.npc))
	player.global_position = aldous.global_position + Vector3(1.5, 0, 0)
	var me: Vector2 = Vector2(player.global_position.x, player.global_position.z)
	var offer: Dictionary = qw._offer(me, 1.5)
	_check("E near a giver offers a talk", offer.get("npc", "") == "aldous", str(offer.get("label", "")))
	var told: Array = []
	qw.told.connect(func(what: String, tq: QuestDefinition) -> void: told.append(what + ":" + tq.id))
	qw._use(offer)
	var opened: bool = qw.talk.is_open
	_check("the one who talks stands before the panel", qw.talk._stage.figure != null and qw.talk._name == aldous.npc.display_name and qw.talk._typing())
	qw.talk.pick(0)
	_check("the first key only shows the words whole", not qw.talk._typing() and qw.talk.is_open and qw._page == "greet")
	var spoken: PackedStringArray = []
	for any: QuestDefinition in QuestDefinition.load_all().values():
		for l: String in Array(any.offer) + Array(any.done) + [any.waiting]:
			var said: Array = qw.talk._read(l)
			if l != "" and (said[0] == "" or said[1] == null or said[2] == ""):
				spoken.append(l)
	_check("every line of every quest has someone who says it", spoken.is_empty(), ", ".join(spoken.slice(0, 3)))
	_check("(Maud) in a line = Maud stands there", (qw.talk._read("(Maud) Hm.")[1] as NpcDefinition).id == "maud" and qw.talk._read("(Maud) Hm.")[2] == "Hm.")
	qw._on_answered(q.id)
	qw._on_answered("accept")
	_check("talking, a quest is taken", opened and qw.log.state(q.id) == "active" and told == ["accepted:aldous_oil"] and not paused, str(told))
	for o: Dictionary in q.objectives:
		if o["kind"] == "gather":
			player.inventory.add(ItemDefinition.by_id(o["target"]), int(o["count"]) + 1)
	qw._refresh_all()
	var key: String = "%s|%d" % [q.id, q.objectives.size() - 1]
	var thing_ok: bool = qw.things.has(key) and world.is_walkable((qw.things[key]["pos"] as Vector2).x, (qw.things[key]["pos"] as Vector2).y)
	_check("things gathered, the beacon waits to be lit", qw.log.current_step(q) == q.objectives.size() - 1 and thing_ok, str(qw.log.current_step(q)))
	if thing_ok:
		var tp: Vector2 = qw.things[key]["pos"]
		player.global_position = Vector3(tp.x + 1.0, world.height_at(tp.x, tp.y), tp.y)
		var t_offer: Dictionary = qw._offer(Vector2(tp.x + 1.0, tp.y), 1.5)
		qw._use(t_offer)
	_check("using the thing finishes the steps", qw.log.state(q.id) == "ready" and qw.mark_of(aldous.npc) == "ready" and not qw.things.has(key))
	var wood0: int = player.inventory.get_amount("wood")
	qw.begin_talk(aldous)
	qw._on_answered(q.id)
	qw._on_answered("complete")
	_check("handing in takes the things and gives the rewards", qw.log.state(q.id) == "done" and player.inventory.get_amount("wood") == wood0 - 15 and told.has("completed:aldous_oil") and qw.talk.is_open == false and not paused,
		"wood %d -> %d" % [wood0, player.inventory.get_amount("wood")])
	var hobb: NpcDefinition = NpcDefinition.by_id("hobb")
	var first_offers: Array = qw.quests_of(hobb).filter(func(e: Array) -> bool: return e[1] == "")
	qw.log.take(QuestDefinition.by_id("hobb_wagon"))
	var while_busy: Array = qw.quests_of(hobb).filter(func(e: Array) -> bool: return e[1] == "")
	_check("a giver offers one side quest at a time", first_offers.size() == 1 and while_busy.is_empty() and qw.mark_of(hobb) == "waiting", "%d, %d" % [first_offers.size(), while_busy.size()])
	var bandit: Enemy3D = _spawn_enemy(world, load("res://data/enemies/forest_bandit.tres"), player, player.global_position + Vector3(30.0, 0.0, 0.0))
	var aim: Vector2 = qw.where(QuestDefinition.by_id("hobb_wagon"))
	_check("a kill step anywhere points at the nearest such foe, not at the giver", aim.distance_to(Vector2(bandit.global_position.x, bandit.global_position.z)) < 1.0, str(aim))
	bandit.queue_free()
	qw.log.quests.erase("hobb_wagon")
	qw.log.tracked.erase("hobb_wagon")
	var maud: QuestDefinition = QuestDefinition.by_id("maud_sheep")
	qw.log.take(maud)
	var spot: Vector2 = QuestDefinition.spot(world, maud.objectives[0]["place"]) if maud.objectives[0]["place"] != "" else Vector2.ZERO
	qw.log.killed(maud.objectives[0]["target"], spot)
	var data: Dictionary = JSON.parse_string(JSON.stringify(qw.save_state()))
	var qw2: QuestWorld3D = QuestWorld3D.new()
	root.add_child(qw2)
	qw2.setup(world, player, clock, null)
	qw2.load_state(data)
	_check("quests in the world survive saving", qw2.log.state("aldous_oil") == "done" and qw2.log.have(maud, 0) == 1 and qw2.log.tracked.has(maud.id))
	var clock2: WorldClock = WorldClock.new()
	root.add_child(clock2)
	clock2.load_state(JSON.parse_string(JSON.stringify({"time": 0.81})))
	_check("the time of day survives saving", is_equal_approx(clock2.time, 0.81))
	for n: Node in [qw, qw2, clock, clock2, player]:
		n.queue_free()
	if world.air != null:
		world.air.night = 0.0
	await process_frame


## The main story (Story): off = every station stands; a new journey = an empty backpack, no stations; a step that asks
## for a station shows its blue outline, E builds it from what it costs; blue signs; Bram before his door; saving.
func _test_story(world: ForestWorld) -> void:
	var player: Player3D = _add_player(world)
	var clock: WorldClock = WorldClock.new()
	root.add_child(clock)
	clock.setup(world)
	clock.running = false
	var base: BaseBuilder = BaseBuilder.new()
	root.add_child(base)
	base.setup(world, player)
	var stations: WorldStations3D = WorldStations3D.new()
	root.add_child(stations)
	stations.setup(world, base)
	var crafting: Crafting = Crafting.new()
	root.add_child(crafting)
	crafting.setup(player.inventory)
	var story: Story = Story.new()
	root.add_child(story)
	story.setup(world, player, null)
	crafting.offers = story.offers
	story.base = base
	var qw: QuestWorld3D = QuestWorld3D.new()
	qw.story = story
	root.add_child(qw)
	qw.setup(world, player, clock, null)
	await process_frame
	var made_at_bench: Callable = func(id: String) -> bool: return crafting.at_station("workbench").has(crafting.recipe(id))
	_check("without the story every station's recipe is known", story.is_built("furnace") and made_at_bench.call("furnace") and made_at_bench.call("arcane_station"))
	story.begin()
	var only_berries: bool = true
	for i: int in player.inventory.all_size():
		var st: ItemStack = player.inventory.get_slot(i)
		only_berries = only_berries and (st == null or st.item.id == "wild_berry")
	_check("a new journey: nothing but berries, no station; only fire and bench are known, made by hand", only_berries and stations.stations.is_empty()
		and crafting.at_station("hand").size() == 2 and not made_at_bench.call("furnace") and not made_at_bench.call("arcane_station") and crafting.at_station("npc_bram").has(crafting.recipe("storage_chest")) and not made_at_bench.call("storage_chest"))
	var near: Dictionary = {}
	if world.harvest != null:
		for t: Dictionary in world.harvest.targets:
			var hid: String = (t["def"] as HarvestableDefinition).id
			if hid in ["loose_branch", "loose_stone", "loose_plant_fiber", "loose_dry_grass"] and (t["pos"] as Vector2).distance_to(ForestTerrain.CLEARING_C) < ForestScatter.HOME_TO + 3.0:
				near[hid] = near.get(hid, 0) + 1
	var tussocks: Dictionary = {"fiber_bush": [0, 0, "plant_fiber"], "dry_bush": [0, 0, "dry_grass"]}
	for t: Dictionary in world.harvest.targets:
		var hd: HarvestableDefinition = t["def"]
		if tussocks.has(hd.id):
			tussocks[hd.id][0] += 1
			if (t["pos"] as Vector2).distance_to(ForestTerrain.CLEARING_C) < 60.0:
				tussocks[hd.id][1] += 1
	var tussock_ok: bool = true
	for id: String in tussocks:
		var hd: HarvestableDefinition = load("res://data/harvestables/%s.tres" % id)
		tussock_ok = tussock_ok and tussocks[id][0] > 1500 and tussocks[id][1] >= 10 and hd.drop_item.id == tussocks[id][2] and hd.kind == "plant"
	_check("fibre and dry tussocks grow all over, by the homestead too, and give fibre and dry grass", tussock_ok, str(tussocks))
	_check("enough lies about the homestead for the Prologue", near.get("loose_branch", 0) >= 14 and near.get("loose_stone", 0) >= 14
		and near.get("loose_plant_fiber", 0) >= 6 and near.get("loose_dry_grass", 0) >= 3, str(near))
	var ores: Dictionary = {}
	for t: Dictionary in world.harvest.targets:
		var oid: String = (t["def"] as HarvestableDefinition).id
		if oid in ["ore_copper", "ore_iron", "ore_coal"] and (t["pos"] as Vector2).distance_to(ForestTerrain.CLEARING_C) < ForestScatter.HOME_ORE_TO + 4.0:
			ores[oid] = ores.get(oid, 0) + 1
	_check("copper, iron and coal to mine within a walk of home (Chapter I)", ores.get("ore_copper", 0) >= 24 and ores.get("ore_iron", 0) >= 20 and ores.get("ore_coal", 0) >= 8, str(ores))
	var mines_ok: bool = true
	var mines_said: String = ""
	var home_at: Vector2 = world.scatter.sites.get("homestead", ForestTerrain.CLEARING_C)
	for kind: String in ["copper", "iron", "coal"]:
		var mid: String = kind + "_mine"
		var mc: Vector2 = WorldPlaces.centre(mid)
		var own: int = 0
		var other: int = 0
		for t: Dictionary in world.harvest.targets:
			if (t["pos"] as Vector2).distance_to(mc) < 18.0 and (t["def"] as HarvestableDefinition).kind == "rock":
				var hid: String = (t["def"] as HarvestableDefinition).id
				if hid == "ore_" + kind:
					own += 1
				elif hid.begins_with("ore_"):
					other += 1
		var lv: int = world.levels.level_at(mc)
		var d: float = mc.distance_to(home_at)
		mines_said += "%s own %d other %d lv %d at %.0f m; " % [mid, own, other, lv, d]
		mines_ok = mines_ok and own >= 12 and other <= 1 and lv >= 5 and lv <= 7 and d > 180.0 and d < 260.0 and world.scatter.sites.has(mid) and world.place_name(mc.x, mc.y) == WorldPlaces.PLACES[mid]["name"]
	var ore_q: QuestDefinition = QuestDefinition.by_id("tor_ore")
	_check("three mines round home (copper, iron, coal), each full of its own ore, guarded at level 5-7; Tor's quest points to them",
		mines_ok and [ore_q.objectives[0]["place"], ore_q.objectives[1]["place"], ore_q.objectives[2]["place"]] == ["copper_mine", "iron_mine", "coal_mine"], mines_said)
	var dig: Vector2 = WorldPlaces.centre("iron_mine")
	var glints: LooseGlints = LooseGlints.new()
	root.add_child(glints)
	glints.setup(world.harvest, player)
	player.global_position = Vector3(ForestTerrain.CLEARING_C.x, world.height_at(ForestTerrain.CLEARING_C.x, ForestTerrain.CLEARING_C.y), ForestTerrain.CLEARING_C.y)
	glints.refresh()
	_check("things lying about near you twinkle", glints.multimesh.visible_instance_count >= 10, str(glints.multimesh.visible_instance_count))
	player.global_position = Vector3(dig.x, world.height_at(dig.x, dig.y), dig.y)
	glints.refresh()
	var ore_glints: int = 0  # (a headless run keeps no multimesh transforms: count the ore round the mine, which twinkles over its rock at ORE_LIFT)
	for t: Dictionary in world.harvest.targets_near(dig, LooseGlints.REACH):
		ore_glints += 1 if t["alive"] and LooseGlints.ORES.has((t["def"] as HarvestableDefinition).id) else 0
	ore_glints = mini(ore_glints, glints.multimesh.visible_instance_count) if LooseGlints.ORE_LIFT > LooseGlints.LIFT + 0.5 else 0
	_check("ore twinkles too, over its rock", ore_glints >= 10, "%d of %d near %s" % [ore_glints, glints.multimesh.visible_instance_count, dig])
	glints.queue_free()
	var log: QuestLog = qw.log
	var wake: QuestDefinition = QuestDefinition.by_id("tale_stone")
	log.take(wake)
	qw._refresh_all()
	var bram: NpcActor3D = qw.actors["bram"]
	var home: Vector2 = world.scatter.sites["homestead"]
	var hidden: Array = NpcDefinition.of_camp().filter(func(n: NpcDefinition) -> bool: return n.id != "bram" and qw.actors[n.id].visible)
	_check("a new journey: Bram alone is about, by his fire; the others are nowhere yet", bram.visible and Vector2(bram.global_position.x, bram.global_position.z).distance_to(home) < 10.0 and hidden.is_empty(), str(hidden.size()))
	qw._use({"thing": "tale_stone|0"})
	_check("the sword he wakes beside goes straight into the hand", log.current_step(wake) == 1 and player.tools.selected_item() != null and player.tools.selected_item().id == "short_sword")
	player.inventory.remove("short_sword", 1)
	var pack: Array = qw._raids()
	_check("the wolves are at Bram before the player is there, all five", log.current_step(wake) == 1 and pack.size() == 1 and pack[0][2] == 5 and pack[0][4]["beset"] == "bram")
	log.quests["tale_stone"] = {"state": "ready", "steps": [1, 1, 5], "choice": ""}
	qw._refresh_all()
	var stood: Vector3 = bram.global_position
	qw.begin_talk(bram)
	qw._on_answered("tale_stone")
	var thanks: bool = qw._page == "done"
	qw._on_answered("bye")
	var bench: QuestDefinition = QuestDefinition.by_id("tale_bench")
	_check("the wolves gone, it is handed in to Bram, who gives something and at once asks for a bench", thanks and log.state("tale_stone") == "done" and qw._page == "offer" and qw._quest == bench and player.inventory.has("minor_health_potion"))
	qw._on_answered("accept")
	_check("Bram swears and simply stays where he stands; next the workbench", story.sworn.has("bram") and not player.inventory.has("oath_bram") and not story.place_of("bram").is_empty()
		and bram.visible and bram.global_position.distance_to(stood) < 0.1 and QuestDefinition.in_camp.has("bram") and log.state("tale_bench") == "active" and bench.objectives[0]["target"] == "workbench")
	log.station_built("workbench")
	var bench_waits: bool = log.state("tale_bench") == "ready" and log.state("tale_joan") == ""
	qw.begin_talk(bram)
	qw._on_answered("tale_bench")
	qw._on_answered("bye")
	_check("the bench made, he is told of it before he goes on to Joan", bench_waits and log.state("tale_bench") == "done" and qw._page == "offer" and qw._quest.id == "tale_joan")
	qw._on_answered("decline")
	base.remove(story.place_of("bram"))
	story.sworn.erase("bram")
	log.quests.erase("tale_bench")
	log.quests["tale_stone"] = {"state": "active", "steps": [1, 0, 0], "choice": ""}
	qw._refresh_all()
	var mode: BuildMode = BuildMode.new()
	root.add_child(mode)
	mode.setup(base, player, null)
	mode.placed.connect(story.on_placed)
	mode.placed.connect(func(_r: Dictionary) -> void: qw._refresh_all())
	var fire_r: RecipeDefinition = crafting.recipe("campfire")
	var early: bool = crafting.craft(fire_r)
	for item: ItemDefinition in fire_r.ingredients:
		player.inventory.add(item, fire_r.ingredients[item])
	_check("the campfire is made by hand from what it costs", not early and crafting.craft(fire_r) and player.inventory.has("campfire") and not player.inventory.has("dry_grass"))
	var fp: Vector2 = ForestTerrain.CLEARING_C + Vector2(1.5, 1.0)
	player.global_position = Vector3(fp.x, world.height_at(fp.x, fp.y), fp.y + 3.0)
	await physics_frame
	var began: bool = mode.start(ItemDefinition.by_id("campfire")) and mode.active and mode.single
	mode.aim = Vector3(fp.x, 0, fp.y)
	mode._refresh()
	_check("put up in the clearing without the hammer", began and mode.place() and not mode.active and not player.inventory.has("campfire")
		and stations.station("campfire") != null and world.is_by_fire(Vector3(fp.x, 0, fp.y), 0.5) == (world.fx != null) and story.is_built("campfire"), str(mode.fit))
	await _test_oaths(world, story, base, qw, mode, crafting)
	log.quests["tale_maud"] = {"state": "active", "steps": [0, 0, 0, 0, 0, 0, 0, 0, 0], "choice": ""}
	log.tracked.append("tale_maud")
	var pins: Array = qw.pins()
	log.quests.erase("tale_maud")
	log.tracked.erase("tale_maud")
	var kinds: Array = []
	var was_tracked: Array[String] = log.tracked.duplicate()
	var were: Dictionary = log.quests.duplicate(true)
	log.tracked.clear()
	for id: String in ["bram_letter", "aldous_banners", "hobb_delivery", "tale_aldous"]:
		var steps: Array = []
		steps.resize(QuestDefinition.by_id(id).objectives.size())
		steps.fill(0)
		log.quests[id] = {"state": "active", "steps": steps, "choice": ""}
		log.tracked.append(id)
		kinds.append(qw.pins().filter(func(p: Array) -> bool: return p[4] == log.tracked.size()).map(func(p: Array) -> String: return "%s %s" % [p[1], p[5]]))
	log.quests["aldous_banners"]["state"] = "ready"
	kinds.append(qw.pins().filter(func(p: Array) -> bool: return p[4] == 2).map(func(p: Array) -> String: return p[1]))
	var maud_at: Vector2 = Vector2(qw.actors["maud"].global_position.x, qw.actors["maud"].global_position.z)
	var on_maud: Array = qw.pins().filter(func(p: Array) -> bool: return p[0] == maud_at and p[1] not in ["person", "offer"])
	_check("a quest that leads to a person marks the person, one that leads to a place its land, a finished one whom to return to",
		kinds[0] == ["person false"] and kinds[1] == ["goal false"] and kinds[2].size() > 0 and kinds[2].all(func(w: String) -> bool: return w == "person false") and kinds[3] == ["person true"] and kinds[4] == ["person"] and on_maud.is_empty(), "%s %s" % [kinds, on_maud])
	log.quests = were
	log.tracked = was_tracked
	_check("its signs on the map are blue", pins.any(func(p: Array) -> bool: return p.size() > 5 and p[5]))
	var data: Dictionary = JSON.parse_string(JSON.stringify(story.save_state()))
	var story2: Story = Story.new()
	root.add_child(story2)
	story2.load_state(data)
	var old: Story = Story.new()
	root.add_child(old)
	old.load_state({})
	_check("the story survives saving; old journeys keep every station", story2.enabled and story2.is_built("campfire") and not story2.is_built("workbench") and story2.is_known("tanning_rack") and not story2.is_known("furnace") and story2.sworn.has("edric") and old.is_built("workbench"))
	var waves: WaveStory = WaveStory.new()
	root.add_child(waves)
	var sizes: Array = []
	for killed: int in [0, 1, 2, 4]:
		sizes.append(waves._wave({"waves": [2, 3], "leader": "alpha_wolf"}, "wolf", 5 - killed, Vector2.ZERO).size())
	_check("raids come in waves, ever more, a leader with the last", sizes == [2, 1, 4, 2], str(sizes))
	waves.free()
	var older: QuestLog = QuestLog.new()
	older.load_state({"quests": {"maud_sheep": {"state": "active", "steps": [3, 0]}, "hobb_wagon": {"state": "active", "steps": [0, 0, 0]}}, "tracked": ["hobb_wagon"]})
	_check("an older journey's quests under way are all followed on screen", older.tracked.has("maud_sheep") and older.tracked.has("hobb_wagon"), str(older.tracked))
	older.free()
	var forged: RecipeDefinition = load("res://data/recipes/forged_copper_sword.tres")
	_check("the weapon station forges the first uncommon blade; there is no anvil any more", forged.stations.has("weapon_station") and not ResourceLoader.exists("res://data/stations/anvil.tres"))
	var rising: String = ""
	for q: QuestDefinition in QuestDefinition.load_all().values():
		for b: String in q.befores():
			if QuestDefinition.by_id(b).level > q.level:
				rising += q.id + " "
	_check("no quest has a lower level than the one it follows", rising == "", rising)
	_test_story_line(log)
	_test_one_trip(log, qw)
	qw._refresh_all()
	await _test_chapter2(log, qw)
	var back_in: Vector2 = world.scatter.sites["encampment_backway"]
	var back_out: Vector2 = world.scatter.sites["encampment_back_out"]
	var way_open: bool = true
	for k: int in 11:
		var q: Vector2 = back_in.lerp(back_out, k / 10.0)
		for o: Vector3 in world.scatter.obstacles:
			if Vector2(o.x, o.y).distance_to(q) < o.z + 0.3:
				way_open = false
	_check("the back way: a gap in the palisade behind the encampment", way_open
		and back_out.distance_to(ForestTerrain.ENCAMP_C) > ForestTerrain.encamp_wall(back_out) + 8.0)
	var gate_log: QuestLog = QuestLog.new()
	gate_log.has_station = func(id: String) -> bool: return id != "furnace"
	var shiny: QuestDefinition = QuestDefinition.by_id("grimble_shiny")
	var waits: bool = not gate_log.can_take(shiny)
	gate_log.has_station = func(_id: String) -> bool: return true
	_check("a side quest whose things are made at a station waits until it stands, and its level follows it", waits and gate_log.can_take(shiny)
		and shiny.stations == PackedStringArray(["furnace"])
		and QuestDefinition.by_id("wren_brother_fever").stations.has("alchemy_table"))
	gate_log.free()
	var gate: BuildPieceDefinition = load("res://data/build/gate_rail.tres")
	var fence_q: QuestDefinition = QuestDefinition.by_id("maud_fence")
	_check("Good Fences: fence, gateway and gate all of wooden blocks, as many as it asks for", gate.material != null and gate.material.id == "block_wood"
		and fence_q.objectives[0]["count"] == 7 * (load("res://data/build/fence_rail.tres") as BuildPieceDefinition).cost + gate.cost and (fence_q.objectives[1]["label"] as String).ends_with("by Maud"))
	var way: WaystoneTravel = WaystoneTravel.new()
	var refused: Array[bool] = [false]
	way.allowed = func() -> bool: return false
	way.refused.connect(func() -> void: refused[0] = true)
	way.travel()
	_check("the Waystone does not take you home before Bram tunes it", refused[0] and not way.busy)
	way.free()
	story.enabled = false
	for n: Node in [mode, crafting, qw, story, story2, old, stations, base, clock, player]:
		n.queue_free()


## The main story as a whole (the quest rework): who follows whom, nobody left without a way on, no errands in it, every
## one of the camp's people won, every station taught by somebody.
func _test_story_line(log: QuestLog) -> void:
	var kept: Dictionary = log.quests.duplicate(true)
	log.quests.clear()
	var main: Array = QuestDefinition.load_all().values().filter(func(q: QuestDefinition) -> bool: return q.main)
	var errands: PackedStringArray = []
	var made: Array[String] = []
	var won: Array[String] = []
	for q: QuestDefinition in main:
		if q.stays != "":
			won.append(q.stays)
		for o: Dictionary in q.objectives:
			if o["kind"] == "station":
				made.append(o["target"])
				if o["target"] != "workbench" and not NpcDefinition.by_id(o["with"]).teaches.has(o["target"]):
					errands.append(q.id)
			if o["kind"] in ["craft", "build"] or (o["kind"] == "gather" and o["target"] != "enchanting_stone"):
				errands.append(q.id)
			for id: String in o.get("gives", {}):
				if id.begins_with("oath_"):
					won.append(id.trim_prefix("oath_"))
		for opt: Array in q.choice.get("options", []):
			for id: String in opt[2].get("items", {}):
				if id.begins_with("oath_"):
					won.append(id.trim_prefix("oath_"))
	_check("the main story asks nobody to gather, build or make things but the stations", main.size() == 15 and errands.is_empty(), "%d %s" % [main.size(), ", ".join(errands)])
	made.sort()
	var placeless: Array = won.filter(func(id: String) -> bool: return not main.any(func(q: QuestDefinition) -> bool: return q.objectives.any(func(o: Dictionary) -> bool: return o["kind"] == "settle" and o["target"] == id)))
	_check("... and wants a place in the camp for everybody who is won, but Bram, who stays where he stands, and Rook, who comes only if he is asked to", placeless.size() == 2 and placeless.has("bram") and placeless.has("rook") and won.size() == 11, str(placeless))
	_check("... each station once, with the one who teaches it", made == ["alchemy_table", "armor_station", "builder_bench", "cooking_station", "enchanting_table", "furnace", "tanning_rack", "workbench"], str(made))
	var people: Array = NpcDefinition.of_camp().map(func(n: NpcDefinition) -> String: return n.id)
	var taught: Array = []
	for n: NpcDefinition in NpcDefinition.of_camp():
		taught.append_array(Array(n.teaches))
	won.sort()
	people.sort()
	var untaught: Array = StationDefinition.load_all().keys().filter(func(id: String) -> bool: return not taught.has(id) and not Story.BY_HAND.has(id))
	_check("each of the camp's people is won once, and they teach every station but the arcane one", won == people and people.size() == 11 and untaught == ["arcane_station"], "%s %s %s" % [won, people, untaught])
	var stops: String = ""
	var about: Callable = log.is_about
	log.is_about = func(_n: String) -> bool: return true
	for n: int in main.size():
		var next: Array = main.filter(func(q: QuestDefinition) -> bool: return log.can_take(q))
		if next.is_empty():
			stops = "after %d" % n
			break
		if n > 0 and not (next[0] as QuestDefinition).auto and not log.leads().has(next[0]):
			stops += " %s does not lead on" % next[0].id
		log.quests[next[0].id] = {"state": "done", "steps": [], "choice": ""}
		if next[0].id == "tale_joan" and log.leads().size() != 3:
			stops += " %d ways once the builder is in the camp" % log.leads().size()
	_check("the story always leads on, first to the builder, then three ways at once in Chapter I", stops == "" and log.quests.size() == 15, stops)
	log.is_about = about
	log.quests = kept


## The people's oaths: a talk gives a token, put up like a piece it is their place in the camp, there they talk and make
## their stations with him; the token can't be lost; they move; an old journey's helpers have sworn too.
func _test_oaths(world: ForestWorld, story: Story, base: BaseBuilder, qw: QuestWorld3D, mode: BuildMode, crafting: Crafting) -> void:
	var log: QuestLog = qw.log
	var bag: Inventory = qw.player.inventory
	var edric: NpcActor3D = qw.actors["edric"]
	log.quests["tale_stone"] = {"state": "done", "steps": [], "choice": ""}
	log.quests["tale_edric"] = {"state": "active", "steps": [1, 1, 1, 1, 6, 0, 0, 0, 0], "choice": ""}
	qw._refresh_all()
	# The builder waits up on her half-built house, and comes down once she has her ladder back.
	log.quests["tale_joan"] = {"state": "active", "steps": [1, 0, 0, 0, 0, 0], "choice": ""}
	qw._refresh_all()
	var joan: NpcActor3D = qw.actors["joan"]
	var up: float = joan.global_position.y - world.height_at(joan.global_position.x, joan.global_position.z)
	var ladder: bool = qw.things.has("tale_joan|2|early|still")
	log.quests["tale_joan"]["steps"] = [1, 3, 1, 0, 0, 0]
	var goes_to: Array = qw.stand_of(joan.npc)
	var low: float = absf((goes_to[0] as Vector3).y - world.height_at((goes_to[0] as Vector3).x, (goes_to[0] as Vector3).z))
	_check("Joan sits on her house without a ladder till the boars are gone, then she comes down", joan.visible and up > 2.0 and ladder and low < 0.6, "%.1f %.1f %s" % [up, low, ladder])
	_check("the hammer and the Builder's Bench are made with her, the chest with Bram", crafting.recipe("building_hammer").stations[0] == "npc_joan" and crafting.recipe("builder_bench").stations[0] == "npc_joan" and crafting.recipe("storage_chest").stations[0] == "npc_bram")
	log.quests["tale_joan"] = {"state": "done", "steps": [1, 3, 1, 1, 1, 1], "choice": ""}
	var trap: Vector2 = QuestDefinition.spot(world, "edric_trap")
	var at_trap: bool = edric.visible and Vector2(edric.global_position.x, edric.global_position.z).distance_to(trap) < 6.0
	_check("Edric waits by his trap, with nothing but this to talk of", at_trap and edric.marker.kind == "ready" and edric.marker.main and qw.quests_of(edric.npc).filter(func(e: Array) -> bool: return not e[0].main).is_empty())
	qw.begin_talk(edric)
	var told: bool = qw._page == "told"
	qw._on_answered("bye")
	_check("the talk done, his oath is in the backpack and what he teaches is known", told and not qw.talk.is_open and bag.has("oath_edric") and story.sworn.has("edric") and story.is_known("armor_station") and not story.is_known("furnace"))
	bag.remove("oath_edric", 1)
	story._keep_tokens()
	story._keep_tokens()
	_check("an oath can't be lost: thrown away, it is there again, once", bag.get_amount("oath_edric") == 1)
	_check_free_spots(qw, world)
	var at: Vector2 = qw.free_spot(ForestTerrain.CLEARING_C + Vector2(-3.0, -2.0), 0.9)
	qw.player.global_position = Vector3(at.x, world.height_at(at.x, at.y), at.y + 3.0)
	await physics_frame
	mode.start(ItemDefinition.by_id("oath_edric"))
	mode.aim = Vector3(at.x, 0, at.y)
	mode._refresh()
	var put: bool = mode.place()
	qw._refresh_all()
	log.refresh()
	qw._refresh_all()
	var steps_left: Array[int] = log.open_steps(QuestDefinition.by_id("tale_edric"))
	_check("put up like any piece, he stands there at once, and his two stations are asked for, with him", put and edric.visible and Vector2(edric.global_position.x, edric.global_position.z).distance_to(at) < 0.6
		and log.state("tale_edric") == "active" and steps_left == [7, 8] and edric.marker.kind == "ready" and qw._aim(QuestDefinition.by_id("tale_edric"), 7)[1] and qw.where_step(QuestDefinition.by_id("tale_edric"), 7).distance_to(at) < 0.6, "%s %s" % [steps_left, edric.marker.kind])
	var asked: String = QuestDefinition.line(QuestDefinition.by_id("tale_edric").objectives[8])
	bag.add(ItemDefinition.by_id("armor_station"), 1)
	var made: String = QuestDefinition.line(QuestDefinition.by_id("tale_edric").objectives[8])
	bag.remove("armor_station", 1)
	_check("the step says to make it, and once it is made, to put it up", asked == "Make the Armor Station with Edric" and made == "Put up the Armor Station", made)
	log.station_built("armor_station")
	var half: bool = log.state("tale_edric") == "active" and log.open_steps(QuestDefinition.by_id("tale_edric")) == [7]
	log.station_built("tanning_rack")
	qw._refresh_all()
	_check("both put up, in any order, the quest ends by itself", half and log.state("tale_edric") == "done" and log.unsaid.has("tale_edric"), "%s %s %s" % [put, log.state("tale_edric"), mode.fit.get("why", "")])
	qw.begin_talk(edric)
	var ways: Array = qw.talk.options.map(func(o: Array) -> String: return o[1])
	_check("in the camp: Talk and Craft, nothing about moving", qw._page == "greet" and ways.has("talk") and ways.has("craft") and not ways.has("move"), str(ways))
	var wants: Array[NpcDefinition] = []
	qw.craft_wanted.connect(func(n: NpcDefinition) -> void: wants.append(n))
	qw._on_answered("talk")
	var chats: bool = qw._page == "story"
	qw._on_answered("bye")
	qw._on_answered("craft")
	var his: Array[RecipeDefinition] = crafting.at_station("npc_edric")
	_check("Craft opens what is made with him: the tanning rack and the armor station, which the Workbench does not make", chats and wants == [edric.npc] and his.has(crafting.recipe("armor_station")) and his.has(crafting.recipe("tanning_rack"))
		and not crafting.at_station("workbench").has(crafting.recipe("armor_station")) and not qw.talk.is_open, str(his.map(func(r: RecipeDefinition) -> String: return r.id)))
	mode.taken_down.connect(qw.on_taken_down)
	mode.set_active(true)
	mode.set_dismantling(true)
	mode.aim = edric.global_position
	for k: int in 3:
		await physics_frame
	mode._refresh()
	var lit: bool = mode.hover.get("def") == BuildPieceDefinition.of_item(ItemDefinition.by_id("oath_edric")) and (mode.hover["mesh"] as MeshInstance3D).layers == 1
	var down: bool = mode.take_down()
	mode.set_active(false)
	_check("the hammer takes him down like any piece: his token is in the backpack, nobody stands there", lit and down and bag.has("oath_edric") and story.place_of("edric").is_empty() and not edric.visible)
	mode.start(ItemDefinition.by_id("oath_edric"))
	mode.aim = Vector3(at.x, 0, at.y)
	mode._refresh()
	mode.place()
	qw._refresh_all()
	# Who follows runs out of time: from the talk again. A riddle in the wrong order: from the first stone.
	log.quests["tale_wren"] = {"state": "active", "steps": [1, 0, 0, 0, 0], "choice": ""}
	qw._refresh_all()
	qw._follow(200.0)
	_check("too slow with the poisoned Wren: the way out begins anew", log.current_step(QuestDefinition.by_id("tale_wren")) == 0)
	log.quests["tale_cuthbert"] = {"state": "active", "steps": [1, 0, 0, 0, 0, 0], "choice": ""}
	var riddle: QuestDefinition = QuestDefinition.by_id("tale_cuthbert")
	qw._refresh_all()
	qw._use({"thing": "tale_cuthbert|1"})
	var one_right: bool = log.have(riddle, 1) == 1
	qw._use({"thing": "tale_cuthbert|3"})
	var reset: bool = one_right and log.current_step(riddle) == 1 and log.have(riddle, 1) == 0
	for k: int in [1, 2, 3]:
		qw._use({"thing": "tale_cuthbert|%d" % k})
	_check("the stones answer only in the order of the rhyme", reset and log.current_step(riddle) == 4)
	log.quests.erase("tale_wren")
	log.quests.erase("tale_cuthbert")
	# A journey from before.
	var story_was: Dictionary = story.save_state()
	var log_was: Dictionary = log.save_state()
	log.load_state({"quests": {"story_wake_up": {"state": "done", "steps": [1]}, "story_furnace": {"state": "done", "steps": [1, 5, 7]}, "story_hides": {"state": "done", "steps": [1, 3]}, "story_weapons": {"state": "active", "steps": [0, 0]}}, "tracked": ["story_weapons"]})
	story.load_state({"enabled": true, "built": ["furnace"], "known": ["furnace"]})
	var before: bool = story.from_before_oaths
	qw.adopt()
	_check("an old journey: whom he helped then has sworn, the rest is still to come", before and story.sworn.has("bram") and story.sworn.has("joan") and log.state("tale_joan") == "done" and story.sworn.has("tor") and story.sworn.has("edric") and not story.sworn.has("maud") and log.state("tale_stone") == "done" and not story.place_of("bram").is_empty()
		and log.state("tale_tor") == "done" and log.state("tale_maud") == "" and story.is_known("furnace"), str(story.sworn.keys()))
	base.remove(story.place_of("bram"))
	log.load_state({"quests": {"tale_stone": {"state": "active", "steps": [1, 1, 5, 1, 1, 0]}}, "tracked": ["tale_stone"]})
	_check("a journey with Bram's token put down by hand goes on at the workbench", log.state("tale_stone") == "done" and log.state("tale_bench") == "active" and log.tracked == ["tale_bench"])
	for id: String in ["oath_bram", "oath_joan", "oath_tor", "oath_edric"]:
		bag.remove(id, bag.get_amount(id))
	log.load_state(log_was)
	story.load_state(story_was)
	log.quests["tale_maud"] = {"state": "active", "steps": [1, 0, 0, 0, 0, 0, 0, 0, 0], "choice": ""}
	qw._refresh_all()
	var raids: Array = qw._raids()
	var burning: int = qw.things.keys().filter(func(k: String) -> bool: return k.begins_with("tale_maud|")).size()
	_check("Maud's field: four stacks burn at once, and the goblins come while they do", raids.size() == 1 and raids[0][1] == "forest_goblin" and raids[0][2] == 7 and burning == 4, "%s %d" % [raids.size(), burning])
	log.quests.erase("tale_maud")
	qw._refresh_all()
	var bad: PackedStringArray = []
	for n: NpcDefinition in NpcDefinition.of_camp():
		var token: ItemDefinition = ItemDefinition.by_id(n.oath_id())
		if token == null or token.icon == null or token.model_3d == null or not BuildPieceDefinition.load_all().values().any(func(d: BuildPieceDefinition) -> bool: return d.npc == n.id):
			bad.append(n.id)
	_check("everybody's oath has its token, picture and piece", bad.is_empty(), ", ".join(bad))


## Chapter II, The Broken Oath: its new steps, the fire that brings the night, the ghost who does not wait for the dark,
## the past seen in the old camp, what stays in the world. And every step of the whole main story stands in reach.
func _test_chapter2(log: QuestLog, qw: QuestWorld3D) -> void:
	var kept: Dictionary = log.quests.duplicate(true)
	log.quests.clear()
	var tales: Array[String] = []
	var bad: PackedStringArray = []
	for q: QuestDefinition in QuestDefinition.load_all().values():
		if not q.main:
			continue
		tales.append(q.id)
		for i: int in q.objectives.size():
			var o: Dictionary = q.objectives[i]
			if o.get("model", "-") not in ["-", ""] and not ResourceLoader.exists(QuestWorld3D.THINGS_DIR % o["model"]):
				bad.append("%s: no model %s" % [q.id, o["model"]])
			if o["kind"] != "night" and JournalQuests._picture(o) == null:
				bad.append("%s: no picture of step %d" % [q.id, i])
		for d: Array in q.dressing:
			if not ResourceLoader.exists(QuestWorld3D.THINGS_DIR % d[0]):
				bad.append("%s: no model %s" % [q.id, d[0]])
	_check("... every thing, item and picture it needs is there", bad.is_empty(), ", ".join(bad))
	# Its things stand where they can be reached, the graves and pages apart from each other.
	bad.clear()
	for id: String in tales:
		var q: QuestDefinition = QuestDefinition.by_id(id)
		log.quests.clear()
		var steps: Array = []
		steps.resize(q.objectives.size())
		steps.fill(0)
		log.quests[id] = {"state": "active", "steps": steps, "choice": ""}
		var seen: Array[Vector2] = []
		for i: int in q.objectives.size():
			var o: Dictionary = q.objectives[i]
			if o["kind"] in ["find", "use"]:
				qw._refresh_all()
				var t: Dictionary = qw.things.get("%s|%d" % [id, i], {})
				if t.is_empty():
					bad.append("%s step %d is not there" % [id, i])
				else:
					var p: Vector2 = t["pos"]
					if not qw.world.is_walkable(p.x, p.y) or p.distance_to(QuestDefinition.spot(qw.world, o["place"])) > 26.0 or seen.any(func(s: Vector2) -> bool: return s.distance_to(p) < 3.0):
						bad.append("%s step %d stands badly at %s" % [id, i, p])
					seen.append(p)
			steps[i] = int(o.get("count", 1))
	_check("... what it asks for stands in reach, each thing on its own", bad.is_empty(), ", ".join(bad))
	var in_way: int = 0
	var old_camp: Vector2 = QuestDefinition.spot(qw.world, "company_camp")
	for o: Vector3 in qw.world.scatter.obstacles:
		in_way += 1 if o.z > 0.0 and Vector2(o.x, o.y).distance_to(old_camp) < 11.0 else 0
	_check("the Company's old camp lies in a clearing of its own", in_way == 0, "%d in the way" % in_way)
	# The White Stag is called while its stone is wanted.
	var stag_q: QuestDefinition = QuestDefinition.by_id("tale_stag")
	var bag: Inventory = qw.player.inventory
	bag.remove("enchanting_stone", bag.get_amount("enchanting_stone"))
	log.quests.clear()
	log.quests[stag_q.id] = {"state": "active", "steps": [1, 1, 1, 1, 1, 0, 0, 0, 0], "choice": ""}
	var called: bool = qw._stag_wanted().distance_to(QuestDefinition.spot(qw.world, "green_hollow")) < 1.0
	bag.add(ItemDefinition.by_id("enchanting_stone"), 1)
	log.refresh(stag_q)
	_check("the White Stag is called to Green Hollow for its stone", called and qw._stag_wanted() == Vector2.INF and log.current_step(stag_q) == 6)
	bag.remove("enchanting_stone", 1)
	var item: Callable = func(id: String) -> ItemDefinition: return ItemDefinition.by_id(id)
	_check("steps that ask for a class of things: any armour, any rare piece", QuestDefinition.wants_made("any_armor", item.call("scout_armor_hood")) and not QuestDefinition.wants_made("any_armor", item.call("ironbark_sword"))
		and QuestDefinition.wants_made("any_rare", item.call("ironbark_sword")) and QuestDefinition.wants_made("any_rare", item.call("guardian_iron_gloves")) and not QuestDefinition.wants_made("any_rare", item.call("forged_copper_sword"))
		and QuestDefinition.wants_made("wooden_club", item.call("wooden_club")))
	# The fire brings the night; the ghost is there by day too when it is his turn.
	var lantern: NpcActor3D = qw.actors["lantern_man"]
	log.quests.clear()
	qw.clock.time = 0.3
	qw.clock._apply()
	qw._refresh_all()
	var hidden: bool = not lantern.visible
	log.quests["tale_lantern"] = {"state": "active", "steps": [0, 0, 0, 0, 0, 0], "choice": ""}
	qw._refresh_all()
	hidden = hidden and not lantern.visible
	qw._use({"thing": "tale_lantern|0"})
	await create_timer(NightRest.DARK + 0.4).timeout
	_check("the watch fire at the field's edge brings the night, and the Lantern Man", hidden and qw.clock.is_night() and log.have(QuestDefinition.by_id("tale_lantern"), 0) == 1)
	qw.clock.time = 0.3
	qw.clock._apply()
	qw._refresh_all()
	_check("... who waits by day too while the story needs him", lantern.visible)
	# He leads to the old camp; the past speaks there, the camp stays.
	log.quests.clear()
	log.quests["tale_lantern"] = {"state": "active", "steps": [1, 1, 0, 0, 0, 0], "choice": ""}
	qw._refresh_all()
	var camp: Vector2 = QuestDefinition.spot(qw.world, "company_camp")
	var here: Vector2 = Vector2(lantern.global_position.x, lantern.global_position.z)
	for k: int in 900:
		qw.player.global_position = lantern.global_position + Vector3(2.0, 0.0, 0.0)
		qw._follow(0.1)
		if log.have(QuestDefinition.by_id("tale_lantern"), 2) == 1:
			break
	_check("the Lantern Man leads the way to the Company's camp", log.have(QuestDefinition.by_id("tale_lantern"), 2) == 1, "from %s, now %.0f m off" % [here, Vector2(lantern.global_position.x, lantern.global_position.z).distance_to(camp)])
	qw._refresh_all()
	qw._use({"thing": "tale_lantern|3"})
	var ghosts: bool = qw.vision != null and qw.vision.people.size() == 3 and qw.vision.people.all(func(a: NpcActor3D) -> bool: return a.model != null)
	qw.vision._left = 0.0
	qw.vision._process(0.1)
	_check("the ashes show the past: three of the Company, and one speaks", ghosts and qw.vision.line == 0 and qw.vision.people[0]._say.visible and log.have(QuestDefinition.by_id("tale_lantern"), 3) == 1)
	log.quests["tale_lantern"] = {"state": "done", "steps": [1, 1, 1, 1, 1, 1], "choice": ""}
	qw._refresh_all()
	var still: Dictionary = qw.things.get("tale_lantern|4|still", {})
	_check("the camp stays afterwards, with nothing more to do there", not still.is_empty() and qw.dressings.size() >= 5 and qw._offer(still["pos"], 2.0).get("thing", "") == "")
	qw.player.global_position = Vector3(0.0, 0.0, 0.0)
	qw._send_home(Vector2.ZERO)
	_check("... and he is back on his field once nobody needs him", Vector2(lantern.global_position.x, lantern.global_position.z).distance_to(qw.home_of(lantern.npc)) < 1.0)
	log.quests.clear()
	log.quests["tale_rook"] = {"state": "active", "steps": [1, 0], "choice": ""}
	qw._refresh_all()
	qw._use({"thing": "tale_rook|1"})
	_check("the Oath can be taken with Vane alive; Rook waits to hear what becomes of him", log.state("tale_rook") == "ready" and qw.mark_of(qw.actors["rook"].npc) == "ready")
	log.hand_in(QuestDefinition.by_id("tale_rook"), "rook_sworn")
	_check("taken along, Rook swears too", qw.story.sworn.has("rook") and bag.has("oath_rook"))
	bag.remove("oath_rook", 1)
	qw.story.sworn.erase("rook")
	var irons: int = 0
	for t: Dictionary in qw.world.harvest.targets:
		if (t["def"] as HarvestableDefinition).id == "old_ironwood" and (t["pos"] as Vector2).distance_to(QuestDefinition.spot(qw.world, "crooked_wood")) < 60.0:
			irons += 1
	_check("ironwoods enough for eight pieces of hardwood stand in the Crooked Wood", irons >= 4, str(irons))
	var stone: RecipeDefinition = load("res://data/recipes/enchanting_stone.tres")
	_check("the Enchanting Table makes more of the stag's stones", stone.stations == PackedStringArray(["enchanting_table"]) and stone.result.id == "enchanting_stone")
	log.quests = kept
	qw._refresh_all()


## The encampment is visited once: totems, chief and banner in any order, Grimble's own quest along with them, the coin.
func _test_one_trip(log: QuestLog, qw: QuestWorld3D) -> void:
	var kept: Dictionary = log.quests.duplicate(true)
	var chief: QuestDefinition = QuestDefinition.by_id("tale_chief")
	var hat: QuestDefinition = QuestDefinition.by_id("grimble_revenge")
	var grimble: NpcDefinition = qw.actors["grimble"].npc
	var done: Dictionary = {"state": "done", "steps": [], "choice": ""}
	log.quests = {"tale_back_way": done.duplicate(true), "grimble_shiny": done.duplicate(true)}
	log.tracked.clear()
	var stands: Callable = log.has_station
	var about: Callable = log.is_about
	log.has_station = func(_id: String) -> bool: return true  # the furnace, for Shiny!
	log.is_about = func(_n: String) -> bool: return true
	log.take(chief)
	var zone: Array = qw.pins().filter(func(p: Array) -> bool: return p[2] == chief.display_name and p[1] in ["goal", "step", "person"])
	qw._refresh_all()
	var at_once: bool = ["tale_chief|0", "tale_chief|1", "tale_chief|2", "tale_chief|4"].all(func(k: String) -> bool: return qw.things.has(k))
	_check("one trip to the encampment: all three totems and the banner are there at once, by the watchtowers", at_once and (qw.things["tale_chief|0"]["pos"] as Vector2).distance_to(qw.world.scatter.sites["encampment_tower_1"]) < 16.0)
	log.touched("company_banner")
	log.killed("goblin_chief", ForestTerrain.ENCAMP_C)
	log.touched("war_totem_3")
	log.touched("war_totem_1")
	var not_yet: bool = log.current_step(chief) < 5
	log.touched("war_totem_2")
	_check("totems, chief and banner in any order",
		not_yet and log.current_step(chief) == 5 and zone.size() == 6, "%s zone %d" % [str(log.quests), zone.size()])
	log.quests[chief.id] = {"state": "done", "steps": [1, 1, 1, 1, 1, 1, 1, 1], "choice": ""}
	_check("Grimble's own quests wait till he lives in the camp", not qw.offers(grimble, hat) and log.can_take(hat))
	log.take(hat)
	var older: QuestLog = QuestLog.new()
	var wrong: String = ""
	older.load_state({"quests": {"story_totems": {"state": "done", "steps": [1, 1, 1]}, "story_chief": {"state": "done", "steps": [1, 1]}}})
	wrong += "" if older.state("tale_chief") == "done" else "chief done %s" % older.quests
	older.load_state({"quests": {"story_back_way": {"state": "done", "steps": [1]}, "story_totems": {"state": "active", "steps": [1, 0, 0]}}, "tracked": ["story_totems"]})
	wrong += "" if older.state("tale_back_way") == "done" and older.state("tale_chief") == "" and older.tracked.is_empty() else "on the way %s" % older.quests
	older.load_state({"quests": {"grimble_revenge": {"state": "active", "steps": [1, 1, 0]}, "hobb_lucky_coin": {"state": "active", "steps": [1, 0, 0]}}})
	_check("journeys from when the encampment had more quests go on where they were", wrong == "" and older.quests["grimble_revenge"]["steps"] == [1, 0] and older.quests["hobb_lucky_coin"]["steps"] == [0, 0], wrong)
	older.free()
	var coins: int = 0
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	for entry: LootEntry in (load("res://data/enemies/goblin_chief.tres") as EnemyDefinition).loot:
		if entry.item.id == "goblins_lucky_coin":
			for n: int in 50:
				coins += entry.roll(rng)
	log.has_station = stands
	log.is_about = about
	log.quests = {"hobb_wagon": done.duplicate(true)}
	log.take(QuestDefinition.by_id("hobb_lucky_coin"))
	_check("the chief always carries the lucky coin, and the map leads to the encampment for it",
		coins == 50 and qw.where(QuestDefinition.by_id("hobb_lucky_coin")).distance_to(ForestTerrain.ENCAMP_C) < 20.0, "%d %s" % [coins, qw.where(QuestDefinition.by_id("hobb_lucky_coin"))])
	log.quests = kept


## Enemies' levels: the forest grows stronger away from home, the copies far out are harder, foes grow with their level.
func _test_levels(world: ForestWorld) -> void:
	var lv: WorldLevels = world.levels
	_check("levels: the world knows its levels", lv != null)
	if lv == null:
		return
	var home: Vector2 = world.scatter.sites["homestead"]
	var near: int = lv.level_at(home + Vector2(20, 0))
	var mid: int = lv.level_at(home + Vector2(0, 200))
	var far: int = lv.level_at(home + Vector2(-480, 300))
	_check("levels: weak by home, stronger further out", near <= 2 and mid > near and far > mid, "%d %d %d" % [near, mid, far])
	var wolves: int = lv.level_at(WorldPlaces.centre("wolf_territory"))
	var moonfang: int = lv.level_at(WorldPlaces.centre("moonfang_den"))
	_check("levels: a great place has its own level, its copy is harder", wolves == 5 and moonfang > wolves, "%d %d" % [wolves, moonfang])
	_check("levels: the Corrupted Forest is never easy", lv.level_at(WorldPlaces.centre("bone_glade")) >= 14)
	_check("levels: colours by the player's level", WorldLevels.tier(3, 8) == "grey" and WorldLevels.tier(8, 8) == "even" and WorldLevels.tier(17, 8) == "skull")
	var e: Enemy3D = (load("res://scenes/enemies/enemy_3d.tscn") as PackedScene).instantiate() as Enemy3D
	e.definition = load("res://data/enemies/wolf.tres")
	e.world = world
	e.level = 2
	root.add_child(e)
	var base_hp: int = e.health.max_health
	var base_hit: int = e.hit_damage(e.definition.attack_damage_3d)
	e.set_level(12)
	_check("levels: a stronger wolf has more health and bites harder", e.health.max_health > base_hp and e.hit_damage(e.definition.attack_damage_3d) > base_hit,
		"%d→%d" % [base_hp, e.health.max_health])
	_check("levels: little experience for a foe far below", e.experience_for(20) < e.experience_for(12))
	_check("levels: the level shows by the bar", e.marks.find_child("Level", true, false) != null)
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 7
	var low_pelts: int = 0
	var high_pelts: int = 0
	var finds_low: int = 0
	var finds_high: int = 0
	var pelt: ItemDefinition = load("res://data/items/wolf_pelt.tres")
	for k: int in 300:
		e.level = 2
		var a: Dictionary[ItemDefinition, int] = e.loot_roll(rng)
		low_pelts += a.get(pelt, 0)
		finds_low += a.size() - (1 if a.has(pelt) else 0)
		e.level = 20
		var b: Dictionary[ItemDefinition, int] = e.loot_roll(rng)
		high_pelts += b.get(pelt, 0)
		for item: ItemDefinition in b:
			if item.rarity >= 2 or item.id in ["primal_essence", "forest_bloom", "ancient_fragment"]:
				finds_high += 1
	_check("levels: a strong wolf leaves more and sometimes a rare find", high_pelts > low_pelts and finds_high > 10, "pelts %d→%d, finds %d" % [low_pelts, high_pelts, finds_high])
	_check("levels: finds by tier", WorldLevels.loot_tier(5) == 0 and WorldLevels.loot_tier(7) == 1 and WorldLevels.loot_tier(13) == 2 and WorldLevels.loot_tier(22) == 3
		and LevelFinds.get_default() != null and LevelFinds.get_default().roll(3, 1.0, rng).is_empty() and not LevelFinds.get_default().roll(15, 1.0, rng).is_empty())
	var hood: ItemDefinition = load("res://data/items/shadow_scout_hood.tres")
	var primal: ItemDefinition = load("res://data/items/primal_essence.tres")
	var stone: ItemDefinition = load("res://data/items/enchanting_stone.tres")
	var meat_low: int = 0
	var rare_low: int = 0
	for k: int in 200:
		e.level = 2
		var c: Dictionary[ItemDefinition, int] = e.loot_roll(rng)
		meat_low += c.get(load("res://data/items/raw_meat.tres") as ItemDefinition, 0)
		for item: ItemDefinition in c:
			if not Enemy3D.may_drop(item, 9):
				rare_low += 1
	_check("drops: rare gear and primal essence only from foes of level 10 and above, epic from 15; the Stag's stone always; a wolf leaves one piece of meat",
		not Enemy3D.may_drop(hood, 9) and Enemy3D.may_drop(hood, 10) and not Enemy3D.may_drop(primal, 6) and Enemy3D.may_drop(stone, 3)
		and rare_low == 0 and meat_low == 200, "%d meat, %d rare" % [meat_low, rare_low])
	e.queue_free()



## Story that only counts the beasts a wave would send (for the test of the waves).
class WaveStory extends Story:
	func _raid(_enemy: String, count: int, _at: Vector2, _step: Dictionary) -> Array:
		var out: Array = []
		out.resize(count)
		return out


# ---------------------------------------------------------------- the Gloamfields, east of the forest

func _test_gloamfields(world: ForestWorld) -> void:
	var east: GloamTerrain = world.terrain.east
	var ids: PackedStringArray = GloamPlaces.ids()
	var lost: PackedStringArray = []
	var levels: PackedInt32Array = []
	for id: String in ids:
		var c: Vector2 = WorldPlaces.centre(id)
		if world.place_name(c.x, c.y) != WorldPlaces.PLACES[id]["name"] or c.x < GloamPlaces.MIST_ALL or world.terrain.pond_dist(c) < 1.2:
			lost.append(id)
		if (world.scatter.outskirts.get(id, []) as Array).size() < 7 and id != "threshing_floor":
			lost.append("%s: %d scenes" % [id, (world.scatter.outskirts.get(id, []) as Array).size()])
		levels.append(world.levels.level_at(c))
	_check("gloam: 27 great places, each with its scenes round it", ids.size() == 27 and lost.is_empty(), ", ".join(lost))
	_check("gloam: levels rise eastwards from 16 to the Reeve's 28", levels[0] >= 15 and world.levels.level_at(WorldPlaces.centre("threshing_floor")) == 28
		and world.levels.level_at(Vector2(700, 100)) < world.levels.level_at(Vector2(1500, 100)), str(levels))
	var sites: int = world.scatter.wild_sites.filter(func(q: Dictionary) -> bool: return q["at"].x > ForestTerrain.WIDE).size()
	_check("gloam: as many small finds as in the forest", sites >= world.scatter.wild_sites.size() - sites, "%d of %d" % [sites, world.scatter.wild_sites.size()])
	var count: Dictionary[String, int] = {}
	for t: Dictionary in world.harvest.targets:
		if (t["pos"] as Vector2).x > ForestTerrain.WIDE:
			var id: String = (t["def"] as HarvestableDefinition).id
			count[id] = count.get(id, 0) + 1
	var rare: PackedStringArray = []
	for def: HarvestableDefinition in HarvestableDefinition.load_all(HarvestableDefinition.GLOAM):
		if count.get(def.id, 0) < 20:
			rare.append("%s %d" % [def.id, count.get(def.id, 0)])
	_check("gloam: every ore, herb, crop and tree of its own grows there", rare.is_empty(), ", ".join(rare))
	# The rocks of the border let through at three places only.
	var gates: Array[Vector2i] = _ways_through(world, east)
	var right: bool = gates.size() == 3
	for i: int in mini(3, gates.size()):
		right = right and absf((gates[i].x + gates[i].y) * 0.5 - GloamPlaces.GATES[i]) < 12.0
	_check("gloam: exactly three ways through the Boundary Rocks", right, str(gates))


## Walked from the forest on squares of a metre: where (z from, to) the line of the ridge can be stood on.
func _ways_through(world: ForestWorld, east: GloamTerrain) -> Array[Vector2i]:
	const X: int = 500
	const W: int = 170
	var h: int = int(ForestTerrain.DEEP) - 2
	var top: float = 0.5 - ForestTerrain.TOP
	var free: PackedByteArray = []
	free.resize(W * h)
	for z: int in h:
		for x: int in W:
			free[z * W + x] = 1 if world.is_walkable(X + 0.5 + x, top + z) else 0
	for o: Vector3 in world.scatter.obstacles:
		if o.z <= 0.0 or o.x < X - 5 or o.x > X + W + 5:
			continue
		var r: float = o.z + 0.4
		for z: int in range(int(o.y - r - top), int(o.y + r - top) + 2):
			for x: int in range(int(o.x - r - X), int(o.x + r - X) + 2):
				if x >= 0 and x < W and z >= 0 and z < h and Vector2(X + 0.5 + x, top + z).distance_to(Vector2(o.x, o.y)) < r:
					free[z * W + x] = 0
	var open: Array[int] = []
	for z: int in h:
		if free[z * W] == 1:
			open.append(z * W)
			free[z * W] = 2
	while not open.is_empty():
		var i: int = open.pop_back()
		var x: int = i % W
		for d: int in [1, -1, W, -W]:
			var j: int = i + d
			if j < 0 or j >= W * h or (d == 1 and x == W - 1) or (d == -1 and x == 0) or free[j] != 1:
				continue
			free[j] = 2
			open.append(j)
	var out: Array[Vector2i] = []
	for z: int in h:
		var x: int = int(east.ridge_x(top + z) - X)
		if free[z * W + x] == 2:
			if out.is_empty() or z - int(ForestTerrain.TOP) - out[-1].y > 2:
				out.append(Vector2i(z - int(ForestTerrain.TOP), z - int(ForestTerrain.TOP)))
			else:
				out[-1].y = z - int(ForestTerrain.TOP)
	return out


func _test_gloam_life(world: ForestWorld) -> void:
	var player: Player3D = _add_player(world)
	var wild: WildSpawns3D = WildSpawns3D.new()
	wild.lazy = true
	root.add_child(wild)
	wild.setup(world, player)
	var bands: Array[int] = [0, 0]
	var kinds: Dictionary[String, bool] = {}
	var strays: PackedStringArray = []
	for i: int in wild.camps.size():
		var there: bool = wild.camps[i].x > ForestTerrain.WIDE
		bands[1 if there else 0] += 1
		for d: EnemyDefinition in wild._members[i]:
			if there:
				kinds[d.id] = true
			if there != _is_gloam(d.id):
				strays.append("%s at %s" % [d.id, wild.camps[i]])
	_check("gloam: its bands are more than the forest's, and nobody lives on the wrong side", bands[1] > bands[0] and strays.is_empty() and kinds.size() == 21, "%s, %d kinds; %s" % [bands, kinds.size(), ", ".join(strays.slice(0, 5))])
	var few: PackedStringArray = []
	for id: String in GloamPlaces.ids():
		var c: Vector2 = WorldPlaces.centre(id)
		var n: int = 0
		for i: int in wild.camps.size():
			if wild.camps[i].distance_to(c) < float(WorldPlaces.PLACES[id]["radius"]) + 4.0:
				n += (wild._members[i] as Array).size()
		if n < 40 and id != "threshing_floor":
			few.append("%s %d" % [id, n])
	_check("gloam: great camps are full of them (40 and more)", few.is_empty(), ", ".join(few))
	# He walks into one, and far away again: those left behind are written down, not lost.
	var c: Vector2 = WorldPlaces.centre("sackcloth_camp")
	var before: int = wild.total()
	player.health.invulnerable = true
	player.global_position = Vector3(c.x, world.height_at(c.x, c.y), c.y)
	wild.settle()
	for i: int in 60:
		await physics_frame
	var near: int = wild.present().size()
	var hostile: int = wild.present().filter(func(e: Enemy3D) -> bool: return e.is_hostile()).size()
	var sp: Vector3 = world.spawn_point()
	player.global_position = sp
	for i: int in 900:
		await physics_frame
	var stayed: int = wild.present().filter(func(e: Enemy3D) -> bool: return e.home.x > ForestTerrain.WIDE).size()
	_check("gloam: they come at him, and once left far behind they are only written down", near > 60 and hostile > 5 and stayed <= 2 and wild.total() == before, "%d near, %d hostile, %d stayed, %d of %d" % [near, hostile, stayed, wild.total(), before])
	wild.queue_free()
	player.queue_free()
	await physics_frame


func _is_gloam(id: String) -> bool:
	return id in ["hexed_farmer", "hexed_reaper", "hexed_miller", "hedge_witch", "witch_matron", "shroud_walker", "field_scarecrow", "harvest_effigy", "pumpkin_head", "gourd_crawler", "mandrake", "gaunt_hound", "black_shuck",
		"bramble_bull", "field_hog", "black_goat", "fallow_deer", "stray_sheep", "black_hare", "fog_fox", "gallows_raven"]


## The boss of the Gloamfields.
func _test_reeve(world: ForestWorld) -> void:
	var player: Player3D = _add_player(world)
	var floor: ReeveFloor3D = ReeveFloor3D.new()
	root.add_child(floor)
	floor.setup(world, player)
	var boss: Guardian3D = floor.guardian
	var c: Vector2 = WorldPlaces.centre("threshing_floor")
	var seen: Dictionary[StringName, bool] = {}
	player.health.max_health = 400  # one blow of his would fell a beginner
	player.health.reset()
	var least: int = 400
	boss.attacked.connect(func(_e: Enemy3D) -> void: seen[boss._move_now] = true)
	player.global_position = Vector3(c.x, world.height_at(c.x, c.y), c.y)
	for i: int in 1900:
		if i % 600 == 300:
			player.global_position = Vector3(c.x, world.height_at(c.x, c.y + 6.0), c.y + 6.0)
		least = mini(least, player.health.current)
		player.health.reset()
		await physics_frame
	_check("the Hollow Reeve wakes, cuts, whirls, stamps and calls roots", boss is HollowReeve3D and seen.size() >= 4 and least < player.health.max_health, "%s, hp %d" % [seen.keys(), least])
	boss.receive_hit(_blow(int(boss.health.max_health * 0.4)))
	for i: int in 400:
		player.health.reset()
		await physics_frame
	_check("he calls his people", boss.phase == 1 and floor.enemies().size() == 4, "phase %d, %d alive" % [boss.phase, floor.enemies().size()])
	boss.receive_hit(_blow(5000))
	await physics_frame
	var loot: PackedStringArray = []
	for n: Node in floor.get_children():
		if n is ResourceDrop3D:
			loot.append((n as ResourceDrop3D).item.id)
	_check("he leaves the Last Sheaf and stays fallen", loot.has("last_sheaf") and floor.fallen and floor.save_state() == {"fallen": true}, ", ".join(loot))
	floor.queue_free()
	player.queue_free()
	await physics_frame
