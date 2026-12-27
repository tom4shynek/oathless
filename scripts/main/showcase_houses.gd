class_name ShowcaseHouses
extends RefCounted
## Houses: whole from outside, open once he is in, who stands behind one shows through (HouseView, StandOut3D): one he
## built, the goblins' longhouse, a hut, a barn and a house of the Gloamfields. Part `houses` of the Showcase.


static func run(s: Showcase) -> void:
	s.main.announcer.visible = false
	s.player.health.invulnerable = true
	s.main.clock.time = 0.2
	await _built(s)
	await _of_world(s, "gob_longhut_01")
	await _of_world(s, "hut_02")
	await _cost(s)
	await _of_world(s, "croft_barn_01")
	await _of_world(s, "thorpe_house_01")
	if s.world.scatter.plants.has("croft_barn_01"):
		await _corner(s)


static func _built(s: Showcase) -> void:
	var mode: BuildMode = s.main.build_mode
	var corner: Vector2i = s._build_spot(mode)
	var mid: Vector2 = s._gw(corner, Vector2(4.5, 3.0))
	await s._go(mid + Vector2(0, 4.0), 22.0)
	s.player.tools.select(s.player.tools.slots.find(ItemDefinition.by_id(BuildMode.HAMMER)))
	await s._frames(5)
	for i: int in 3:
		for j: int in 2:
			await s._put(mode, "floor_boards", BaseBuilder.block_middle(corner + Vector2i(i, j)))
	for i: int in 3:
		await s._put(mode, "wall_timber_door" if i == 1 else "wall_timber_window", s._gw(corner, Vector2(i * 3.0 + 1.5, 5.8)))
		await s._put(mode, "wall_log", s._gw(corner, Vector2(i * 3.0 + 1.5, 0.2)))
	for j: int in 2:
		await s._put(mode, "wall_log", s._gw(corner, Vector2(0.2, j * 3.0 + 1.5)))
		await s._put(mode, "wall_log", s._gw(corner, Vector2(8.8, j * 3.0 + 1.5)))
	for thing: Array in [["fireplace", Vector2(1.6, 1.25), 0], ["long_table", Vector2(4.6, 2.6), 0], ["bed", Vector2(7.6, 1.6), 0]]:
		await s._put(mode, thing[0], s._gw(corner, thing[1]), thing[2])
	for hip: Array in [[Vector2i(0, 1), 0], [Vector2i(2, 1), 1], [Vector2i(2, 0), 2], [Vector2i(0, 0), 3]]:
		await s._put(mode, "roof_slate_corner", BaseBuilder.block_middle(corner + hip[0]), hip[1])
	await s._put(mode, "roof_slate", BaseBuilder.block_middle(corner + Vector2i(1, 1)), 0)
	await s._put(mode, "roof_slate", BaseBuilder.block_middle(corner + Vector2i(1, 0)), 2)
	mode.choose(null)
	mode.aim = null
	s.player.tools.select(0)
	await _round(s, "built", mid, 5.6, s._gw(corner, Vector2(4.5, 4.4)))


static func _of_world(s: Showcase, model: String) -> void:
	var scatter: ForestScatter = s.world.scatter
	if not scatter.plants.has(model):
		print("NONE of ", model)
		return
	var c: Vector2i = scatter.plants[model].keys()[0]
	var t: Transform3D = scatter.instance(model, c, 0)
	var at: Vector2 = Vector2(t.origin.x, t.origin.z)
	var box: AABB = Transform3D(t.basis, Vector3.ZERO) * scatter.kit_mesh(model).get_aabb() if scatter.meshes.has(model) else AABB(Vector3.ONE * -5.0, Vector3.ONE * 10.0)
	var inside: Vector2 = Vector2.INF
	if HouseView.INSIDE.has(model):
		var room: Vector2 = (HouseView.INSIDE[model][0] as Rect2).get_center()
		var p: Vector3 = t * Vector3(room.x, 0.0, room.y)
		inside = Vector2(p.x, p.z)
	await _round(s, model, at, box.size.z / 2.0 + 0.8, inside)


## In the corner between the hall and the porch of a barn: still outside.
static func _corner(s: Showcase) -> void:
	var scatter: ForestScatter = s.world.scatter
	var t: Transform3D = scatter.instance("croft_barn_01", scatter.plants["croft_barn_01"].keys()[0], 0)
	var p: Vector3 = t * Vector3(4.0, 0.0, 5.6)
	await s._go(Vector2(p.x, p.z), 24.0)
	await s._frames(40)
	print("corner: %s, open %.1f" % [s.main.house_view.house, s.main.house_view.open])
	await s._save("barn_corner")


## In front of it, behind it with a foe, and in it.
static func _round(s: Showcase, tag: String, at: Vector2, half: float, inside: Vector2) -> void:
	await s._go(at + Vector2(0.0, half + 1.2), 24.0)
	await s._frames(60)
	await s._save(tag + "_front")
	await s._go(at + Vector2(-0.6, -half), 24.0)
	var foe: Enemy3D = (load("res://scenes/enemies/enemy_3d.tscn") as PackedScene).instantiate() as Enemy3D
	foe.definition = load("res://data/enemies/forest_goblin.tres")
	foe.world = s.world
	foe.position = s._ground3(at + Vector2(2.2, -half - 0.6), 0.0)
	s.main.add_child(foe)
	await s._physics(70)
	await s._frames(10)
	print("%s behind: near %s, see %.1f, open %.1f" % [tag, s.main.house_view.near, s.main.house_view.see, s.main.house_view.open])
	await s._save(tag + "_behind")
	foe.queue_free()
	if inside == Vector2.INF:
		return
	await s._go(inside, 18.0)
	await s._frames(3)
	await s._save(tag + "_opening")
	await s._frames(50)
	print("%s inside: %s, see %.1f, open %.1f" % [tag, s.main.house_view.house.get("key", "-"), s.main.house_view.see, s.main.house_view.open])
	await s._save(tag + "_inside")


## What the shapes behind houses cost a frame where he stands, turn by turn with and without them.
static func _cost(s: Showcase) -> void:
	var rid: RID = s.get_viewport().get_viewport_rid()
	var view: HouseView = s.main.house_view
	RenderingServer.viewport_set_measure_render_time(rid, true)
	view.set_process(false)
	var sums: Array[Vector2] = [Vector2.ZERO, Vector2.ZERO]
	for turn: int in 8:
		view.near = turn % 2 == 1
		s.main.stand_out._through()
		await s._frames(8)
		for i: int in 25:
			await s.get_tree().process_frame
			sums[turn % 2] += Vector2(RenderingServer.viewport_get_measured_render_time_gpu(rid), RenderingServer.viewport_get_measured_render_time_cpu(rid)) / 100.0
	view.set_process(true)
	print("COST: without GPU %.2f CPU %.2f ms, with GPU %.2f CPU %.2f ms" % [sums[0].x, sums[0].y, sums[1].x, sums[1].y])
