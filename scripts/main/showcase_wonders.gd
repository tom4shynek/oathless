class_name ShowcaseWonders
extends RefCounted
## The showcase's parts "wonders" and "wonders_near" (each thing from near): the seventeen glowing things of the finished collections (BuildPieceDefinition.collection) put up
## in a long house, by night and by day, and the tab of the build menu.

const WIDE: int = 5
const DEEP: int = 2
## What stands where in the house (metres from its corner), and turned how (steps of 15°; 0 = looks south).
const HOUSE: Array[Array] = [
	["wonder_antler_lights", 1.3, 0.95, 0], ["wonder_heart_tree", 3.2, 0.95, 0], ["wonder_other_wood", 5.4, 0.75, 0], ["wonder_howling_moon", 7.5, 0.9, 0],
	["wonder_dreaming_geode", 9.5, 0.95, 0], ["wonder_owl_of_the_hunt", 11.4, 0.85, 0], ["wonder_quiet_ember", 13.4, 0.95, 0],
	["wonder_warband_skull", 1.3, 4.75, 12], ["wonder_bottled_wisps", 3.2, 4.75, 12], ["wonder_promise_orrery", 5.2, 4.75, 12],
	["wonder_star_stones", 9.6, 4.75, 12], ["wonder_unnamed_sword", 11.6, 4.75, 12], ["wonder_whisper_bells", 13.6, 4.75, 12],
	["wonder_hollow_house", 0.8, 3.0, 6], ["wonder_healing_spring", 14.1, 3.0, 18], ["wonder_night_garden", 7.4, 2.9, 0]]


static func run(s: Showcase, near: bool) -> void:
	var mode: BuildMode = s.main.build_mode
	var c: Vector2i = s._build_spot(mode, WIDE, DEEP)
	var mid: Vector2 = s._gw(c, Vector2(WIDE, DEEP) * 1.5)
	await s._go(mid + Vector2(0, 4.0), 22.0)
	s.player.tools.select(s.player.tools.slots.find(ItemDefinition.by_id(BuildMode.HAMMER)))
	await s._frames(6)
	for i: int in WIDE:
		for j: int in DEEP:
			await s._put(mode, "floor_boards", BaseBuilder.block_middle(c + Vector2i(i, j)))
	for i: int in WIDE:
		await s._put(mode, "wall_timber_door" if i == 2 else "wall_timber_window", s._gw(c, Vector2(i * 3.0 + 1.5, 5.8)))
		await s._put(mode, "wall_timber", s._gw(c, Vector2(i * 3.0 + 1.5, 0.2)))
	for j: int in DEEP:
		await s._put(mode, "wall_timber", s._gw(c, Vector2(0.2, j * 3.0 + 1.5)))
		await s._put(mode, "wall_timber", s._gw(c, Vector2(WIDE * 3.0 - 0.2, j * 3.0 + 1.5)))
	await s._put(mode, "wonder_dream_web", s._gw(c, Vector2(0.06, 1.5)))  # aimed at from above: before the roof
	for i: int in WIDE:
		await s._put(mode, "roof_shingle", BaseBuilder.block_middle(c + Vector2i(i, 1)), 0)
		await s._put(mode, "roof_shingle", BaseBuilder.block_middle(c + Vector2i(i, 0)), 2)
	for x: float in [2.6, 11.6]:
		await s._put(mode, "rug_woven", s._gw(c, Vector2(x, 3.0)))
	mode.choose(null)
	_night(s, true)
	var before: Vector2 = await _cost(s, mid)
	for thing: Array in HOUSE:
		await _at(s, s._gw(c, Vector2(thing[1], 9.0)), 2)
		await s._put(mode, thing[0], s._gw(c, Vector2(thing[1], thing[2])), thing[3])
	mode.choose(null)
	mode.aim = null
	var after: Vector2 = await _cost(s, mid)
	print("Frame, CPU and GPU ms: house %.2f %.2f, with the seventeen %.2f %.2f; %d pieces" % [before.x, before.y, after.x, after.y, s.main.base.pieces.size()])
	s.player.tools.select(0)
	await _at(s, mid + Vector2(0, 14.0))
	if near:
		for rec: Dictionary in s.main.base.pieces.duplicate():
			var def: BuildPieceDefinition = rec["def"]
			if def.collection != "":
				for other: Dictionary in s.main.base.pieces:  # alone in the picture
					(other["node"] as Node3D).visible = other == rec or (other["def"] as BuildPieceDefinition).collection == ""
				await _near(s, rec)
		return
	await _inside(s, c, "wonders_west", Vector2(7.6, 5.5), Vector2(2.6, 1.2))
	await _inside(s, c, "wonders_east", Vector2(7.2, 5.5), Vector2(12.4, 1.2))
	await _inside(s, c, "wonders_south_west", Vector2(7.2, 0.5), Vector2(2.6, 4.8))
	await _inside(s, c, "wonders_south_east", Vector2(7.8, 0.5), Vector2(12.4, 4.8))
	var front: Vector2 = s._gw(c, Vector2(7.5, 16.0))
	await s._view("wonders_outside", front, 3.4, s._ground3(mid, 1.4))
	_night(s, false)
	await s._frames(30)
	await _inside(s, c, "wonders_day_west", Vector2(7.6, 5.5), Vector2(2.6, 1.2))
	await _inside(s, c, "wonders_day_east", Vector2(7.2, 5.5), Vector2(12.4, 1.2))
	s.player.tools.select(s.player.tools.slots.find(ItemDefinition.by_id(BuildMode.HAMMER)))
	await s._go(mid + Vector2(0, 0.5), 9.0)
	for id: String in ["wonder_owl_of_the_hunt", "wonder_heart_tree", "wonder_other_wood"]:
		s.player.inventory.add(ItemDefinition.by_id(id), 1)
	s.main.build_menu.show_tab("Wonders")
	mode.choose(BuildPieceDefinition.by_id("wonder_owl_of_the_hunt"))
	await s._frames(20)
	await s._save("wonders_menu")
	mode.choose(null)


static func _night(s: Showcase, on: bool) -> void:
	s.main.clock.running = false
	s.main.clock.time = 0.86 if on else 0.35
	s.main.clock._apply()


## He stands outside, so that the roof stays on.
static func _at(s: Showcase, p: Vector2, ticks: int = 20) -> void:
	s.player.global_position = s._ground3(p, 0.0)
	await s._physics(ticks)


static func _inside(s: Showcase, c: Vector2i, name: String, from: Vector2, to: Vector2) -> void:
	await s._view(name, s._gw(c, from), 2.2, s._ground3(s._gw(c, to), 1.05))


static func _near(s: Showcase, rec: Dictionary) -> void:
	var box: AABB = (rec["mesh"] as MeshInstance3D).mesh.get_aabb()
	var at: Transform3D = (rec["node"] as Node3D).global_transform
	var eye: Vector3 = at * (box.get_center() + Vector3(0.45, 0.28, 1.0).normalized() * maxf(box.size.y, box.size.x * 0.9) * 1.3)
	await s._view("near_" + (rec["def"] as BuildPieceDefinition).id, Vector2(eye.x, eye.z), eye.y - s._ground3(Vector2(eye.x, eye.z), 0.0).y, at * box.get_center())


## What a frame costs as he stands in the middle of the house and the game's own camera looks in.
static func _cost(s: Showcase, mid: Vector2) -> Vector2:
	await s._go(mid + Vector2(0.0, 1.0), 11.0)
	return await ShowcaseCosmetics._cost(s)
