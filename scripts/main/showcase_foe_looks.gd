class_name ShowcaseFoeLooks
extends RefCounted
## The foes in play as they stand out from the forest (StandOut3D: the red edge and the bar of who has seen the hero, the
## gold outline of the target), before they notice him and after, by day and at night, and what it costs: the same places with and without it. Part `foe_looks` of the Showcase.


static func run(s: Showcase) -> void:
	var world: ForestWorld = s.world
	s.player.health.invulnerable = true
	s.main.announcer.visible = false
	var spots: Dictionary = {"wolves": WorldPlaces.centre("wolf_territory") + Vector2(0, 9), "encampment": ForestTerrain.ENCAMP_C + Vector2(0, 6),
		"bandits": WorldPlaces.centre("bandit_hideout") + Vector2(0, 8), "bears": WorldPlaces.centre("bear_territory") + Vector2(0, 8)}
	for night: bool in [false, true]:
		s.main.clock.time = s.main.clock.DEEP + 0.01 if night else 0.2
		for spot: String in (["wolves", "encampment"] if night else spots.keys()):
			await s._go(spots[spot], 24.0)
			await s._frames(100 if night else 12)
			var tag: String = "%s_%s" % [spot, "night" if night else "day"]
			await s._save(tag + "_1_seen")
			await s._physics(40)
			s.scripted.press(InputProvider.hotbar_action(1))  # the wand marks a target
			await s._physics(12)
			await s._save(tag + "_2_fight")
			if not night:
				await _cost(s, spot)
			s.scripted.press(InputProvider.hotbar_action(0))
			await s._physics(4)
	var at: Vector2 = Vector2(world.spawn_point().x, world.spawn_point().z)
	s.main.clock.time = 0.2
	await s._go(at, 12.0)
	await s._frames(90)
	await s._save("hero_near")


## Frame costs with the looks and without, turn by turn, so that whatever else goes on falls on both.
static func _cost(s: Showcase, spot: String) -> void:
	var rid: RID = s.get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(rid, true)
	var sums: Array[Vector2] = [Vector2.ZERO, Vector2.ZERO]
	var foes: Array = s.get_tree().get_nodes_in_group(Enemy3D.AWAKE).filter(func(n: Node) -> bool: return (n as Enemy3D).stands_out())
	for turn: int in 6:
		var on: bool = turn % 2 == 1
		for e: Variant in foes:
			if is_instance_valid(e) and not (e as Enemy3D).is_dead():
				(e as Enemy3D)._show_overlay((e as Enemy3D)._look() if on else null)
		await s._frames(6)
		for i: int in 20:
			await s.get_tree().process_frame
			sums[int(on)] += Vector2(RenderingServer.viewport_get_measured_render_time_gpu(rid), RenderingServer.viewport_get_measured_render_time_cpu(rid)) / 60.0
	print("COST %s, %d foes: without GPU %.1f CPU %.1f ms, with GPU %.1f CPU %.1f ms" % [spot, foes.size(), sums[0].x, sums[0].y, sums[1].x, sums[1].y])
