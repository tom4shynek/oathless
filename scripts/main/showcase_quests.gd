class_name ShowcaseQuests
extends RefCounted
## Pictures of the side quests for the proposal (`--only=quests`), before they are part of the game:
## every quest giver standing at home (close and with their place round them), the marks over their heads,
## a talk with Maud (greeting, offer with its card, a question, done with rewards), Rook's choice, the
## tracker and the minimap pins in play, the journal's three tabs, the world map with pins, the banners.

var s: Showcase
var actors: Dictionary = {}  # npc id -> NpcActor3D
var log: QuestLog
var talk: DialogueWindow
var tracker: QuestTracker
var journal: QuestJournal


func run(p_s: Showcase) -> void:
	s = p_s
	if s.main.quests != null:  # the proposal's pictures stand on their own: the game's own people step aside
		s.main.quests.visible = false
		s.main.quests.process_mode = Node.PROCESS_MODE_DISABLED
		(s.player.get_node("Forager") as Forager3D).extra_offer = Callable()
		s.main.quest_tracker.visible = false
	_setup()
	await _place_everyone()
	await _portraits()
	await _in_play()
	await _talks()
	await _journal()
	await _maps()
	await _banners()


func _setup() -> void:
	log = QuestLog.new()
	log.name = "QuestLog"
	log.count_items = func(id: String) -> int: return s.player.inventory.get_amount(id)
	s.main.add_child(log)
	talk = DialogueWindow.new()
	s.main.add_child(talk)
	tracker = QuestTracker.new()
	var hud: Node = s.main.get_node("HUD")
	hud.add_child(tracker)
	tracker.anchor_left = 1.0
	tracker.anchor_right = 1.0
	tracker.offset_left = -QuestTracker.WIDTH - 34.0
	tracker.offset_right = -34.0
	tracker.offset_top = s.main.minimap.offset_bottom + 64.0
	tracker.setup(log)
	journal = QuestJournal.new()
	s.main.add_child(journal)
	journal.setup(log)
	var pins: Callable = func() -> Array:
		var out: Array = []
		for id: String in actors:
			var a: NpcActor3D = actors[id]
			if a.marker.kind != "":
				out.append([Vector2(a.global_position.x, a.global_position.z), a.marker.kind])
		for qid: String in log.tracked:  # where the tracked steps are to be done
			var q: QuestDefinition = QuestDefinition.by_id(qid)
			var i: int = log.current_step(q)
			if i < q.objectives.size():
				var o: Dictionary = q.objectives[i]
				var where: String = o.get("place", "") if o.get("place", "") != "" else (o["target"] if o["kind"] == "go" else "")
				if where != "":
					out.append([QuestDefinition.spot(s.world, where), "goal"])
		return out
	s.main.minimap.view.quest_pins = pins
	s.main.world_map.view.quest_pins = pins


## Each giver on free ground near their home, the mark over them by what they would have for a new player.
func _place_everyone() -> void:
	var kinds: Dictionary = {"maud": "ready", "edric": "waiting", "aldous": "ready", "nan": "waiting"}
	for id: String in NpcDefinition.load_all():
		var n: NpcDefinition = NpcDefinition.by_id(id)
		if not ResourceLoader.exists(n.model_path()):
			print("quests: no model yet for ", id)
			continue
		var home: Vector2 = QuestDefinition.spot(s.world, n.home) + n.offset
		var at: Vector2 = s._clear_eye(home, 2.2)
		var a: NpcActor3D = NpcActor3D.make(n)
		s.main.add_child(a)
		a.global_position = s._ground3(at, 0.0)
		a.set_player(s.player)
		a.marker.kind = kinds.get(id, "offer")
		actors[id] = a
	await s._frames(10)


## A close picture of each (face and clothes) and one with their place round them.
func _portraits() -> void:
	for id: String in actors:
		var a: NpcActor3D = actors[id]
		var at: Vector2 = Vector2(a.global_position.x, a.global_position.z)
		await s._go(s._open_side(at, 14.0), 10.0)  # wakes the place round them
		var front: Vector2 = s._open_side(at, 2.9)
		a.set_player(null)
		a.rotation.y = atan2(front.x - at.x, front.y - at.y)
		a.marker.visible = false
		var h: float = a.npc.scale
		front = at + (front - at).normalized() * 2.2
		var fill: OmniLight3D = OmniLight3D.new()  # a soft light from the camera's side, as a portrait would have
		fill.light_energy = 1.4
		fill.omni_range = 7.0
		fill.light_color = Color(1.0, 0.9, 0.78)
		s.add_child(fill)
		fill.global_position = s._ground3(at + (front - at).normalized().rotated(0.6) * 2.0, 2.2)
		await s._view("npc_%s" % id, front, 1.4 * h, a.global_position + Vector3(0, 1.2 * h, 0))
		fill.queue_free()
		a.play("talk")
		var wide: Vector2 = s._open_side(at, 7.5)
		await s._frames(20)
		await s._view("npc_%s_home" % id, wide, 2.4, a.global_position + Vector3(0, 1.1, 0))
		a.play("idle")
		a.marker.visible = true
		a.set_player(s.player)


## In play near Maud's farm: the ! and ? over heads, the tracker with three quests partly done, the pins on the minimap.
func _in_play() -> void:
	for qid: String in ["maud_sheep", "tor_ore", "wren_moonflower"]:
		if QuestDefinition.by_id(qid) != null:
			log.take(QuestDefinition.by_id(qid))
	var sheep: QuestDefinition = QuestDefinition.by_id("maud_sheep")
	if sheep != null and sheep.objectives[0]["kind"] == "kill":
		for n: int in maxi(1, int(sheep.objectives[0]["count"]) - 2):
			log.killed(sheep.objectives[0]["target"], Vector2.ZERO)
	log.refresh()
	for id: String in ["maud", "bram", "aldous", "ysolde", "hobb"]:
		if not actors.has(id):
			continue
		var a: NpcActor3D = actors[id]
		var at: Vector2 = Vector2(a.global_position.x, a.global_position.z)
		await s._go(s._open_side(at, 4.5), 12.0)
		s.player.look_at(Vector3(at.x, s.player.global_position.y, at.y))
		await s._physics(230)  # the "discovered" banner goes
		s.player.health.heal(1000)
		await s._frames(3)
		await s._save("play_%s" % id)
	var maud: NpcActor3D = actors.get("maud")
	if maud != null:
		var at: Vector2 = Vector2(maud.global_position.x, maud.global_position.z)
		await s._go(s._open_side(at, 6.0), 9.0)
		maud.say("Wolves took three of my ewes this week.")
		await s._physics(30)
		await s._save("play_maud_says")


func _close_camera(a: NpcActor3D) -> Camera3D:
	var at: Vector2 = Vector2(a.global_position.x, a.global_position.z)
	var stand: Vector2 = s._open_side(at, 2.0)
	a.talking = true
	s.player.global_position = s._ground3(stand, 0.0)
	s.player.look_at(Vector3(at.x, s.player.global_position.y, at.y))
	a.rotation.y = atan2(stand.x - at.x, stand.y - at.y)
	var back: Vector2 = stand + (stand - at).normalized() * 0.6 + (stand - at).normalized().orthogonal() * 0.55
	var cam: Camera3D = Camera3D.new()
	cam.fov = 42.0
	s.add_child(cam)
	cam.look_at_from_position(s._ground3(back, 1.85), a.global_position + Vector3(0, 1.45 * a.npc.scale, 0) + (Vector3(stand.x, 0, stand.y) - Vector3(at.x, 0, at.y)).normalized().cross(Vector3.UP) * 0.5)
	cam.make_current()
	a.rotation.y = atan2(back.x - at.x, back.y - at.y)  # they look at the camera (the player stands just in front of it)
	s.player.visible = false
	s.main.get_node("HUD").visible = false
	return cam


## Talking: Maud's greeting, her offer with the card, a question answered, the hand-in with rewards; Rook's choice.
func _talks() -> void:
	var maud: NpcActor3D = actors.get("maud")
	if maud != null:
		var cam: Camera3D = _close_camera(maud)
		maud.play("talk")
		var mine: Array = []
		for qid: String in maud.npc.quests:
			var q: QuestDefinition = QuestDefinition.by_id(qid)
			mine.append([q, log.state(qid) if log.state(qid) != "done" else ""])
		talk.greet(maud.npc, mine.slice(0, 3))
		await _shot("talk_greeting", 1)
		var offer: QuestDefinition = QuestDefinition.by_id(maud.npc.quests[1])
		talk.offer(maud.npc, offer)
		await _shot("talk_offer", 0)
		talk.finish_line(true)
		await _shot("talk_offer_answers", 0)
		if offer.questions.size() > 0:
			talk.answer(offer, 0)
			await _shot("talk_question", 0)
		var sheep: QuestDefinition = QuestDefinition.by_id("maud_sheep")
		talk.done(maud.npc, sheep)
		talk.finish_line(true)
		await _shot("talk_done", 0)
		talk.close()
		cam.queue_free()
		maud.play("idle")
		maud.talking = false
	var rook: NpcActor3D = actors.get("rook")
	var choice: QuestDefinition = QuestDefinition.by_id("rook_choice")
	if rook != null and choice != null:
		await s._go(s._open_side(Vector2(rook.global_position.x, rook.global_position.z), 10.0), 10.0)
		var cam2: Camera3D = _close_camera(rook)
		talk.offer(rook.npc, choice)
		await _shot("talk_rook_offer", 0)
		talk.done(rook.npc, choice)
		talk.finish_line(true)
		await _shot("talk_rook_choice", 1)
		talk.close()
		cam2.queue_free()
		rook.talking = false
	var ghost: NpcActor3D = actors.get("lantern_man")
	if ghost != null:
		await s._go(s._open_side(Vector2(ghost.global_position.x, ghost.global_position.z), 10.0), 10.0)
		var cam3: Camera3D = _close_camera(ghost)
		talk.greet(ghost.npc, [[QuestDefinition.by_id(ghost.npc.quests[0]), ""]])
		await _shot("talk_lantern_man", 0)
		talk.close()
		cam3.queue_free()
		ghost.talking = false
	s.main.get_node("HUD").visible = true
	s.player.visible = true
	s.camera.make_current()
	get_tree_unpause()


func _shot(name: String, hover: int) -> void:
	s.get_tree().paused = false  # the world goes on behind the pictures
	await s._frames(4)
	talk.finish_line()
	talk.hover(hover)
	await s._frames(16)
	await s._save(name)


func get_tree_unpause() -> void:
	s.get_tree().paused = false


## The journal: active (with a quest chosen), ready to hand in, done (with Rook's choice made).
func _journal() -> void:
	var more: Array[String] = ["bram_firewood", "edric_traps", "aldous_oil", "ysolde_candles", "hobb_wagon", "nan_toads", "cuthbert_bell_tower"]
	for qid: String in more:
		if QuestDefinition.by_id(qid) != null:
			log.take(QuestDefinition.by_id(qid))
	for qid: String in ["maud_sheep"]:
		var q: QuestDefinition = QuestDefinition.by_id(qid)
		for o: Dictionary in q.objectives:
			match o["kind"]:
				"kill":
					for n: int in int(o["count"]):
						log.killed(o["target"], Vector2.ZERO)
				"talk":
					log.talked(o["target"])
				"go":
					log.reached(o["target"])
				"find", "use":
					log.touched(o["target"])
	var done_ids: Array[String] = []
	for id: String in QuestDefinition.load_all():  # a few done, as if played a while
		var q: QuestDefinition = QuestDefinition.by_id(id)
		if q.after == "" and q.needs == "" and not log.quests.has(id) and done_ids.size() < 5:
			done_ids.append(id)
			log.quests[id] = {"state": "done", "steps": q.objectives.map(func(o: Dictionary) -> int: return int(o.get("count", 1))), "choice": ""}
	if QuestDefinition.by_id("rook_choice") != null:
		var rq: QuestDefinition = QuestDefinition.by_id("rook_choice")
		log.quests["rook_choice"] = {"state": "done", "steps": rq.objectives.map(func(o: Dictionary) -> int: return int(o.get("count", 1))), "choice": "rook_atones"}
	log.tracking_changed.emit()
	await s._physics(10)
	s.player.health.heal(1000)
	await s._save("play_tracker")
	journal.set_open(true)
	journal.tab = 0
	journal.chosen = QuestDefinition.by_id("edric_traps")
	journal._refresh()
	await s._frames(30)
	await s._save("journal_active")
	journal.tab = 1
	journal.chosen = null
	journal._refresh()
	await s._frames(20)
	await s._save("journal_ready")
	journal.tab = 2
	journal.chosen = QuestDefinition.by_id("rook_choice")
	journal._refresh()
	await s._frames(20)
	await s._save("journal_done")
	journal.set_open(false)
	await s._frames(10)


func _maps() -> void:
	s.main.explored.reveal_all()
	s.main.world_map.set_open(true)
	await s._frames(40)
	await s._save("map_quests_all")
	var view: MapView = s.main.world_map.view
	view.view_size = 300.0
	view.view_center = s.world.scatter.sites["homestead"] + Vector2(10, 20)
	await s._frames(30)
	await s._save("map_quests")
	s.main.world_map.set_open(false)
	await s._frames(10)


func _banners() -> void:
	var q: QuestDefinition = QuestDefinition.by_id("tor_ore")
	s.main.announcer.announce("Quest Accepted", q.display_name if q != null else "")
	await s._frames(50)
	await s._save("banner_accepted")
	await s._physics(240)
	s.main.announcer.announce("Quest Complete", "The Lost Ewes  ·  +90 XP")
	await s._frames(50)
	await s._save("banner_complete")
	await s._physics(240)


## The quests as the game has them now (`--only=quests_live`): Aldous's beacon from the first word to the reward,
## the thing to use with its light, the tracker and the pins, night falling and the Lantern Man, the journal and the map.
static func live(sc: Showcase) -> void:
	var qw: QuestWorld3D = sc.main.quests
	sc.player.health.invulnerable = true
	sc.player.health.heal(1000)
	sc.player.status.clear() if sc.player.status.has_method("clear") else null
	var q: QuestDefinition = QuestDefinition.by_id("aldous_oil")
	var aldous: NpcActor3D = qw.actors["aldous"]
	var at: Vector2 = Vector2(aldous.global_position.x, aldous.global_position.z)
	await sc._go(sc._open_side(at, 2.0), 12.0)
	sc.player.look_at(Vector3(at.x, sc.player.global_position.y, at.y))
	await sc._physics(230)
	await sc._save("live_1_offer")
	var me: Vector2 = Vector2(sc.player.global_position.x, sc.player.global_position.z)
	qw._use(qw._offer(me, 1.5))
	await sc._frames(90)
	await sc._save("live_2_greet")
	qw._on_answered(q.id)
	await sc._frames(120)
	qw.talk.finish_line(true)
	await sc._frames(10)
	await sc._save("live_3_offer")
	qw._on_answered("accept")
	await sc._physics(40)
	await sc._save("live_4_accepted")
	for o: Dictionary in q.objectives:
		if o["kind"] == "gather":
			sc.player.inventory.add(ItemDefinition.by_id(o["target"]), int(o["count"]))
	qw._refresh_all()
	var key: String = "%s|%d" % [q.id, q.objectives.size() - 1]
	if qw.things.has(key):
		var tp: Vector2 = qw.things[key]["pos"]
		await sc._go(sc._open_side(tp, 2.0), 12.0)
		sc.player.look_at(Vector3(tp.x, sc.player.global_position.y, tp.y))
		await sc._physics(230)
		await sc._save("live_5_thing")
		qw._use(qw._offer(Vector2(sc.player.global_position.x, sc.player.global_position.z), 1.5))
		await sc._physics(30)
		await sc._save("live_6_step_done")
	await sc._go(sc._open_side(at, 6.0), 12.0)
	sc.player.look_at(Vector3(at.x, sc.player.global_position.y, at.y))
	await sc._physics(60)
	await sc._save("live_7_ready")
	await sc._go(sc._open_side(at, 2.0), 6.0)
	qw.begin_talk(aldous)
	qw._on_answered(q.id)
	await sc._frames(150)
	qw.talk.finish_line(true)
	await sc._frames(10)
	await sc._save("live_8_done")
	qw._on_answered("complete")
	await sc._physics(40)
	await sc._save("live_9_complete")
	for qid: String in ["maud_sheep", "tor_ore"]:
		qw.log.take(QuestDefinition.by_id(qid))
	qw._refresh_all()
	await sc._frames(5)
	sc.main.journal.set_open(true)
	await sc._frames(20)
	await sc._save("live_10_journal")
	sc.main.journal.set_open(false)
	sc.main.world_map.show_at(qw.where(QuestDefinition.by_id("maud_sheep")))
	await sc._frames(20)
	await sc._save("live_11_map")
	sc.main.world_map.set_open(false)
	sc.main.clock.time = WorldClock.DEEP + 0.01
	var home: Vector2 = QuestDefinition.spot(sc.world, "homestead")
	await sc._go(sc._open_side(home, 10.0), 12.0)
	await sc._physics(400)
	await sc._save("live_12_night_homestead")
	for id: String in qw.actors:
		var g: NpcActor3D = qw.actors[id]
		if g.npc.ghost:
			var gp: Vector2 = Vector2(g.global_position.x, g.global_position.z)
			await sc._go(sc._open_side(gp, 5.0), 12.0)
			sc.player.look_at(Vector3(gp.x, sc.player.global_position.y, gp.y))
			await sc._physics(230)
			await sc._save("live_13_night_" + id)
	sc.main.clock.time = 0.3
