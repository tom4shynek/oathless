class_name ShowcaseOaths
extends RefCounted
## The main story played through in the real world, step by step, with pictures: everybody is met where they wait, helped,
## sworn and given a place in the camp. Part `oaths` of the Showcase; `--story=tale_edric,tale_maud` = pictures of these
## alone (the others are still played, so that the story gets there). Prints how each step went; "STUCK" = it did not.

## Where in the camp everybody is put, metres from the spawn point.
const CAMP: Dictionary[String, Vector2] = {"bram": Vector2(-3.5, -3.5), "joan": Vector2(1.5, 8), "edric": Vector2(4.5, -4), "maud": Vector2(-6.5, 1.5), "tor": Vector2(7.5, 0), "grimble": Vector2(-8, 5.5),
	"aldous": Vector2(0.5, -7.5), "wren": Vector2(9, 5), "ingrith": Vector2(6, 9), "cuthbert": Vector2(-5, 9.5), "rook": Vector2(1, 12)}

static var _shown: PackedStringArray = []
static var _night: bool = false


static func run(s: Showcase) -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--story="):
			_shown = a.trim_prefix("--story=").split(",")
	s.main.wild.process_mode = Node.PROCESS_MODE_DISABLED
	s.player.health.invulnerable = true
	var story: Story = s.main.story
	var qw: QuestWorld3D = s.main.quests
	story.begin()
	for rec: Dictionary in s.main.base.pieces.duplicate():  # the yard of a journey without the story
		s.main.base.remove(rec)
	s.main._wake_up()
	await s._physics(60)
	var order: Array[QuestDefinition] = []
	for q: QuestDefinition in QuestDefinition.load_all().values():
		if q.main:
			order.append(q)
	order.sort_custom(func(a: QuestDefinition, b: QuestDefinition) -> bool: return _depth(a) < _depth(b))
	for q: QuestDefinition in order:
		if not await _play(s, qw, q):
			print("STUCK in %s" % q.id)
			await s._save("stuck_" + q.id)
			return
	print("oaths: the whole story played, %d live in the camp" % QuestDefinition.in_camp.size())
	await _camp(s, qw)


static func _depth(q: QuestDefinition) -> int:
	var d: int = q.level * 10
	for b: String in q.befores():
		d = maxi(d, _depth(QuestDefinition.by_id(b)) + 1)
	return d


static func _shot(s: Showcase, q: QuestDefinition, name: String) -> void:
	if _shown.is_empty() or _shown.has(q.id):
		await s._save("%s_%s" % [q.id.trim_prefix("tale_"), name])


static func _by(s: Showcase, at: Vector2, off: float = 1.7, far: float = 13.0) -> void:
	var p: Vector2 = s.main.quests.free_spot(at + Vector2(0.4, off), 0.45)
	await s._go(p, far)
	s.player.face(at - p)


## Answers a talk to its end: always the first answer that goes on.
static func _talk(s: Showcase, qw: QuestWorld3D, who: String, want: String) -> void:
	var a: NpcActor3D = qw.actors[who]
	await _by(s, Vector2(a.global_position.x, a.global_position.z))
	qw.begin_talk(a)
	await s._frames(25)
	for k: int in 4:
		if not qw.talk.is_open or qw._page in ["told", "offer", "done"] or (want == "" and qw._page == "greet"):
			break
		qw._on_answered("bye" if qw._page == "thanks" else want)
		await s._frames(20)


static func _play(s: Showcase, qw: QuestWorld3D, q: QuestDefinition) -> bool:
	var log: QuestLog = qw.log
	if log.state(q.id) == "":
		if q.auto:
			await s._physics(60)
		else:
			await _talk(s, qw, q.giver, q.id)
			await _shot(s, q, "offer")
			if qw._page == "offer":
				qw._on_answered("accept")
	if log.state(q.id) != "active":
		print("%s could not be taken (%s)" % [q.id, log.state(q.id)])
		return false
	for guard: int in 60:
		if log.state(q.id) != "active":
			break
		var i: int = log.current_step(q)
		var had: String = str(log.quests[q.id]["steps"])
		if not await _step(s, qw, q, i):
			print("  %s step %d (%s) did not happen" % [q.id, i, QuestDefinition.line(q.objectives[i])])
			return false
		await s._physics(20)
		if str(log.quests[q.id]["steps"]) == had:
			print("  %s step %d (%s) changed nothing" % [q.id, i, QuestDefinition.line(q.objectives[i])])
			return false
	if log.state(q.id) == "ready":
		await _talk(s, qw, q.handed_to(), q.id)
		await _shot(s, q, "choice")
		qw._on_answered(q.choice["options"][0][1] if not q.choice.is_empty() else "bye")
		await s._physics(10)
	if qw.talk.is_open:
		qw.talk.close()
	print("%s: %s, level %d, sworn %s" % [q.id, log.state(q.id), s.player.progression.level, str(s.main.story.sworn.keys())])
	if q.choice.get("options", []).size() > 0 and s.player.inventory.has("oath_rook"):
		await _settle(s, qw, q, "rook")
	return log.state(q.id) == "done"


static func _step(s: Showcase, qw: QuestWorld3D, q: QuestDefinition, i: int) -> bool:
	var log: QuestLog = qw.log
	var o: Dictionary = q.objectives[i]
	var name: String = "%d_%s" % [i, o["kind"]]
	if q.id != "tale_stone" and not o.get("gathers", false) and q.id not in ["tale_stag", "tale_lantern"]:
		s.main.clock.time = 0.3  # by day it can be seen
	match o["kind"]:
		"use", "find":
			var key: String = "%s|%d" % [q.id, i]
			if not qw.things.has(key):
				qw._refresh_all()
			if not qw.things.has(key):
				return false
			await _by(s, qw.things[key]["pos"], 1.4)
			var offer: Dictionary = qw._offer(Vector2(s.player.global_position.x, s.player.global_position.z), 0.0)
			if offer.get("thing", "") != key:
				print("  %s: E here offers %s instead" % [key, str(offer.get("label", "nothing"))])
			await _shot(s, q, name)
			qw._use({"thing": key})
			await s._physics(30)
			if o.get("till_night", false):
				await s._physics(400)
			await _shot(s, q, name + "_after")
			return true
		"go", "night":
			if o["kind"] == "night":
				s.main.clock.time = WorldClock.DEEP
			else:
				await _by(s, QuestDefinition.spot(s.world, o["target"]), 9.0, 20.0)
			await s._physics(60)
			await _shot(s, q, name)
			return true
		"kill":
			return await _fight(s, qw, q, i)
		"gather":
			s.player.inventory.add(ItemDefinition.by_id(o["target"]), int(o["count"]))
			return true
		"talk":
			await _talk(s, qw, o["target"], "")
			await _shot(s, q, name)
			if qw._page == "told":
				qw._on_answered("bye")
			await s._physics(10)
			return true
		"follow":
			var a: NpcActor3D = qw.actors[o["target"]]
			for t: int in 1500:
				if log.current_step(q) != i:
					return true
				var h: Vector2 = Vector2(a.global_position.x, a.global_position.z)
				if t % 10 == 0:
					s.player.global_position = s._ground3(qw.free_spot(h + Vector2(1.5, 2.0), 0.4), 0.0)
				if t == 60:
					await _shot(s, q, name)
				qw._follow(0.1)
				await s._physics(1)
			print("  follow: still %.0f m to go" % Vector2(a.global_position.x, a.global_position.z).distance_to(QuestDefinition.spot(s.world, o["place"])))
			return false
		"settle":
			return await _settle(s, qw, q, o["target"])
		"station":
			return await _station(s, qw, q, i)
	return false


## A station made (with the one who teaches it, or by hand) out of what it costs, and put up near them.
static func _station(s: Showcase, qw: QuestWorld3D, q: QuestDefinition, i: int) -> bool:
	var id: String = q.objectives[i]["target"]
	var who: String = q.objectives[i].get("with", "")
	var r: RecipeDefinition = s.main.crafting.recipe(id)
	if not s.main.story.knows_recipe(r) or (who != "" and not s.main.crafting.at_station("npc_" + who).has(r)):
		print("  %s can't be made" % id)
		return false
	for item: ItemDefinition in r.ingredients:
		s.player.inventory.add(item, maxi(0, int(r.ingredients[item]) - s.player.inventory.get_amount(item.id)))
	if who != "":
		await _talk(s, qw, who, "")
		await _shot(s, q, "%d_station_talk" % i)
		qw._on_answered("craft")
		await s._frames(20)
		await _shot(s, q, "%d_station_craft" % i)
		s.main.crafting_window.set_open(false)
		await s._frames(5)
	if not s.main.crafting.craft(r):
		print("  %s was not made" % id)
		return false
	var by: Vector2 = Vector2(s.world.spawn_point().x, s.world.spawn_point().z) + CAMP[who if who != "" else "bram"]
	await s._go(by + Vector2(0, 3.2), 13.0)
	await _shot(s, q, "%d_station_made" % i)
	var mode: BuildMode = s.main.build_mode
	mode.start(ItemDefinition.by_id(id))
	for k: int in 200:
		var p: Vector2 = by + Vector2.from_angle(k * 2.4) * (1.6 + k * 0.04)
		mode.aim = Vector3(p.x, 0, p.y)
		await s._frames(2)
		if mode.fit.get("ok", false):
			break
	var put: bool = mode.place()
	if not put:
		print("  %s could not be put up: %s" % [id, mode.fit])
	mode.aim = null
	mode.set_active(false)
	await s._physics(30)
	await _shot(s, q, "%d_station_after" % i)
	return put


## The foes of a step, wave by wave: they come, a picture, they fall.
static func _fight(s: Showcase, qw: QuestWorld3D, q: QuestDefinition, i: int) -> bool:
	var o: Dictionary = q.objectives[i]
	var at: Vector2 = QuestDefinition.spot(s.world, o["place"]) if o.get("place", "") != "" else qw.nearest_foe(o["target"])
	await _by(s, at, 3.0, 16.0)
	var wave: int = 0
	s.main.wild.process_mode = Node.PROCESS_MODE_DISABLED if o.get("raid", false) else Node.PROCESS_MODE_INHERIT
	for t: int in 160:
		if qw.log.have(q, i) >= int(o["count"]):
			s.main.wild.process_mode = Node.PROCESS_MODE_DISABLED
			return true
		await s._physics(15)
		var near: Array = s.get_tree().get_nodes_in_group(Enemy3D.GROUP).filter(func(e: Node) -> bool:
			return e is Enemy3D and not (e as Enemy3D).is_dead() and (e as Enemy3D).definition.id == o["target"] and (e as Node3D).global_position.distance_to(s.player.global_position) < 45.0)
		if near.is_empty():
			continue
		if o.get("raid", false):
			await s._physics(150)
		wave += 1
		print("  %s wave %d: %s" % [q.id, wave, ", ".join(near.map(func(e: Enemy3D) -> String: return "%s lv%d hp%d %.0fm" % [e.definition.id, e.level, e.health.max_health, e.global_position.distance_to(s.player.global_position)]))])
		await _shot(s, q, "%d_wave_%d" % [i, wave])
		for e: Enemy3D in near:
			if is_instance_valid(e) and not e.is_dead():
				e.receive_hit(HitInfo.new(9999, Vector2(e.global_position.x, e.global_position.z), 0.0, s.player))
		if not o.get("raid", false):  # those that live there: enough of them fell
			qw.log.killed(o["target"], at)
	s.main.wild.process_mode = Node.PROCESS_MODE_DISABLED
	return qw.log.have(q, i) >= int(o["count"])


## The token put up in the camp, as the player does it.
static func _settle(s: Showcase, qw: QuestWorld3D, q: QuestDefinition, who: String) -> bool:
	var token: String = "oath_" + who
	if not s.player.inventory.has(token):
		print("  no token of " + who)
		return false
	var home: Vector2 = Vector2(s.world.spawn_point().x, s.world.spawn_point().z)
	await s._go(home + CAMP[who] + Vector2(0, 3.2), 13.0)
	var mode: BuildMode = s.main.build_mode
	mode.start(ItemDefinition.by_id(token))
	for k: int in 80:
		var p: Vector2 = home + CAMP[who] + Vector2.from_angle(k * 2.4) * (k * 0.12)
		mode.aim = Vector3(p.x, 0, p.y)
		await s._frames(3)
		if mode.fit.get("ok", false):
			break
	await s._frames(8)
	await _shot(s, q, "settle_before")
	var put: bool = mode.place()
	if not put:
		print("  %s could not be put up: %s" % [who, mode.fit])
	mode.aim = null
	mode.set_active(false)
	await s._physics(60)
	var stands: bool = qw.actors[who].visible and QuestDefinition.in_camp.has(who)
	await _shot(s, q, "settle_after")
	if not stands:
		print("  %s does not stand in the camp" % who)
	return put and stands


## The camp with everybody in it, the talk with one of them, and what is made with each.
static func _camp(s: Showcase, qw: QuestWorld3D) -> void:
	var home: Vector2 = Vector2(s.world.spawn_point().x, s.world.spawn_point().z)
	s.main.clock.time = 0.2
	await s._go(home + Vector2(0, 3), 24.0)
	await s._frames(40)
	await s._save("camp_all")
	var mode: BuildMode = s.main.build_mode
	mode.set_active(true)
	mode.set_dismantling(true)
	mode.aim = qw.actors["edric"].global_position
	await s._go(Vector2(qw.actors["edric"].global_position.x, qw.actors["edric"].global_position.z) + Vector2(0, 3), 13.0)
	await s._frames(20)
	await s._save("camp_take_down")
	mode.aim = null
	mode.set_active(false)
	for who: String in ["joan", "edric", "tor"]:
		await _talk(s, qw, who, "")
		await s._save("camp_talk_" + who)
		qw._on_answered("craft")
		await s._frames(25)
		await s._save("camp_craft_" + who)
		s.main.crafting_window.set_open(false)
		await s._frames(10)
