class_name QuestWorld3D
extends Node3D
## The side quests in the world: every quest giver standing at home (`NpcActor3D` with its mark), the things that
## quests ask to find or use (a kit model with a soft gold light, only while that step is the current one), E on
## them (through `Forager3D.extra_offer`), the talks (`DialogueWindow`, the camera over the shoulder), people who
## walk with the player, places reached, and the rewards. The game's events come in through the `on_*` functions;
## the state lives in `log` (QuestLog). Saved as "quests".

signal changed()
## A quest accepted or completed (for the banners): what = "accepted" / "completed".
signal told(what: String, quest: QuestDefinition)

const TALK_REACH: float = 2.6
const THING_REACH: float = 2.2
## A place counts as reached this near its middle (m), or its clearing's radius + this.
const ARRIVE: float = 24.0
const FOLLOW_NEAR: float = 12.0
const FOLLOW_SPEED: float = 1.6
const THINGS_DIR: String = "res://assets/source_models/wildwood/%s.gltf"
## Quest things not modelled yet stand in as kit pieces that look alike.
const STAND_IN: Dictionary = {"quest_bundle_01": "camp_stuff_01", "quest_box_01": "camp_stuff_02", "quest_hat_01": "camp_stuff_03", "quest_seed_01": "camp_stuff_03"}

var world: ForestWorld
var player: Player3D
var clock: WorldClock
var log: QuestLog
var talk: DialogueWindow
var actors: Dictionary[String, NpcActor3D] = {}
## "<quest id>|<step>" -> {node, target, kind, label, pos}
var things: Dictionary = {}
## A camera for the talks; the game's own comes back after.
var game_camera: Camera3D

var _talking: NpcActor3D
var _page: String = ""
var _quest: QuestDefinition
var _cam: Camera3D
var _tick: float = 0.0


func setup(p_world: ForestWorld, p_player: Player3D, p_clock: WorldClock, p_camera: Camera3D) -> void:
	world = p_world
	player = p_player
	clock = p_clock
	game_camera = p_camera
	log = QuestLog.new()
	log.name = "QuestLog"
	add_child(log)
	log.count_items = func(id: String) -> int: return player.inventory.get_amount(id)
	log.is_night = func() -> bool: return clock != null and clock.is_night()
	log.near_place = func(place: String, at: Vector2) -> bool: return _near(place, at, 10.0)
	log.rewarded.connect(_give)
	for sig: Signal in [log.taken, log.ready_to_hand_in, log.tracking_changed]:
		sig.connect(func(_a: Variant = null) -> void: changed.emit())
	log.progressed.connect(func(_q: QuestDefinition, _i: int, _h: int, _n: int) -> void: changed.emit())
	log.completed.connect(func(_q: QuestDefinition, _c: String) -> void: changed.emit())
	talk = DialogueWindow.new()
	talk.name = "Dialogue"
	add_child(talk)
	talk.answered.connect(_on_answered)
	talk.closed.connect(_end_talk)
	player.inventory.changed.connect(func(_id: String, _t: int) -> void: log.refresh())
	var forager: Forager3D = player.get_node("Forager") as Forager3D
	forager.extra_offer = _offer
	forager.extra_used.connect(_use)
	if clock != null:
		clock.nightfall.connect(_refresh_all)
		clock.daybreak.connect(_refresh_all)
	for id: String in NpcDefinition.load_all():
		var n: NpcDefinition = NpcDefinition.by_id(id)
		if not ResourceLoader.exists(n.model_path()):
			continue
		var a: NpcActor3D = NpcActor3D.make(n)
		add_child(a)
		a.global_position = _ground(home_of(n))
		a.rotation.y = (hash(id) % 628) / 100.0
		a.set_player(player)
		actors[id] = a
	_refresh_all()


## Where a quest giver stands: free ground near their home.
func home_of(n: NpcDefinition) -> Vector2:
	return free_spot(QuestDefinition.spot(world, n.home) + n.offset, 0.9)


## A walkable spot near `p` with `room` metres free round it.
func free_spot(p: Vector2, room: float) -> Vector2:
	for k: int in 300:
		var q: Vector2 = p + Vector2.from_angle(k * 2.4) * (k * 0.15)
		if not world.is_walkable(q.x, q.y):
			continue
		var free: bool = true
		for o: Vector3 in world.scatter.obstacles:
			if absf(o.x - q.x) < room + 4.0 and absf(o.y - q.y) < room + 4.0 and Vector2(o.x, o.y).distance_to(q) < o.z + room:
				free = false
				break
		if free:
			return q
	return p


func _ground(p: Vector2) -> Vector3:
	return Vector3(p.x, world.stand_height(p.x, p.y) if world.has_method("stand_height") else world.height_at(p.x, p.y), p.y)


func _near(place: String, at: Vector2, extra: float) -> bool:
	var r: float = ARRIVE
	if WorldPlaces.PLACES.has(place):
		r = float(WorldPlaces.PLACES[place]["radius"]) + extra + 6.0
	return at.distance_to(QuestDefinition.spot(world, place)) < r + extra


func _process(delta: float) -> void:
	_tick -= delta
	if _tick > 0.0:
		_follow(delta)
		return
	_tick = 0.5
	_follow(0.5)
	var me: Vector2 = Vector2(player.global_position.x, player.global_position.z)
	for id: String in log.quests.keys():  # places reached
		if log.state(id) != "active":
			continue
		var q: QuestDefinition = QuestDefinition.by_id(id)
		var i: int = log.current_step(q)
		if i < q.objectives.size() and q.objectives[i]["kind"] == "go" and _near(q.objectives[i]["target"], me, 0.0):
			log.reached(q.objectives[i]["target"])
	log.refresh()  # night steps, things in the backpack
	_refresh_all()


# ---------------------------------------------------------------- what the game tells

func on_enemy_died(enemy: Enemy3D) -> void:
	if enemy != null and enemy.definition != null:
		log.killed(enemy.definition.id, enemy.ground())


func on_crafted(recipe: RecipeDefinition, times: int) -> void:
	log.crafted(recipe.result, recipe.amount * times)


func on_built(rec: Dictionary) -> void:
	var def: BuildPieceDefinition = rec["def"]
	var at: Vector3 = rec["pos"]
	log.built(def, func(giver: String) -> bool:
		var a: NpcActor3D = actors.get(giver)
		return a == null or Vector2(a.global_position.x, a.global_position.z).distance_to(Vector2(at.x, at.z)) < 40.0)


# ---------------------------------------------------------------- marks, things, people who walk along

func _refresh_all() -> void:
	var night: bool = clock != null and clock.is_night()
	for id: String in actors:
		var a: NpcActor3D = actors[id]
		a.visible = not a.npc.ghost or night
		a.marker.kind = mark_of(a.npc)
	_place_things()


## The mark over a giver: ? gold = something to hand in, ! = a quest to take, ? pale = a quest taken, "" = nothing.
func mark_of(n: NpcDefinition) -> String:
	var kind: String = ""
	for qid: String in n.quests:
		var q: QuestDefinition = QuestDefinition.by_id(qid)
		if q == null:
			continue
		match log.state(qid):
			"ready":
				return "ready"
			"active":
				if kind == "":
					kind = "waiting"
			"":
				if log.can_take(q):
					kind = "offer"
	for qid: String in log.quests:  # someone a quest sends the player to
		var q: QuestDefinition = QuestDefinition.by_id(qid)
		if log.state(qid) == "active":
			var i: int = log.current_step(q)
			if i < q.objectives.size() and q.objectives[i]["kind"] == "talk" and q.objectives[i]["target"] == n.id:
				return "ready"
	return kind


## Puts out the things the current steps ask for, takes away those no longer wanted.
func _place_things() -> void:
	var want: Dictionary = {}
	for qid: String in log.quests:
		if log.state(qid) != "active":
			continue
		var q: QuestDefinition = QuestDefinition.by_id(qid)
		var i: int = log.current_step(q)
		if i < q.objectives.size() and q.objectives[i]["kind"] in ["find", "use"]:
			want["%s|%d" % [qid, i]] = q.objectives[i]
	for key: String in things.keys():
		if not want.has(key):
			(things[key]["node"] as Node3D).queue_free()
			things.erase(key)
	for key: String in want:
		if things.has(key):
			continue
		var o: Dictionary = want[key]
		var seed_off: Vector2 = Vector2.from_angle(float(hash(o["target"]) % 628) / 100.0) * (6.0 + float(hash(o["target"]) % 7))
		var at: Vector2 = free_spot(QuestDefinition.spot(world, o["place"]) + seed_off, 0.6)
		var node: Node3D = Node3D.new()
		add_child(node)
		node.global_position = _ground(at)
		var mi: MeshInstance3D = MeshInstance3D.new()
		var model: String = STAND_IN.get(o.get("model", ""), o.get("model", ""))
		var mesh: Mesh = world.scatter.kit_mesh(model) if model != "" and ResourceLoader.exists(THINGS_DIR % model) else null
		if mesh == null:
			var box: BoxMesh = BoxMesh.new()
			box.size = Vector3(0.5, 0.35, 0.4)
			mesh = box
		mi.mesh = mesh
		node.add_child(mi)
		var glow: OmniLight3D = OmniLight3D.new()  # a soft gold light: something is here
		glow.light_color = Color(1.0, 0.78, 0.4)
		glow.light_energy = 1.3
		glow.omni_range = 3.5
		glow.position.y = 1.0
		node.add_child(glow)
		var spark: QuestMarker3D = QuestMarker3D.new()
		spark.kind = "thing"
		spark.position.y = maxf(1.4, mesh.get_aabb().end.y + 0.6)
		node.add_child(spark)
		things[key] = {"node": node, "target": o["target"], "kind": o["kind"], "label": o.get("label", ""), "pos": at}


func _follow(delta: float) -> void:
	for qid: String in log.quests:
		if log.state(qid) != "active":
			continue
		var q: QuestDefinition = QuestDefinition.by_id(qid)
		var i: int = log.current_step(q)
		if i >= q.objectives.size() or q.objectives[i]["kind"] != "follow":
			continue
		var o: Dictionary = q.objectives[i]
		var a: NpcActor3D = actors.get(o["target"])
		var me0: Vector2 = Vector2(player.global_position.x, player.global_position.z)
		if a == null:  # nobody to walk with: getting there is enough
			if _near(o["place"], me0, 0.0):
				log.reached(o["place"])
			continue
		var here: Vector2 = Vector2(a.global_position.x, a.global_position.z)
		var goal: Vector2 = QuestDefinition.spot(world, o["place"])
		var me: Vector2 = Vector2(player.global_position.x, player.global_position.z)
		if here.distance_to(goal) < 8.0:
			a.walking = false
			log.reached(o["place"])
			continue
		if me.distance_to(here) > FOLLOW_NEAR:  # waits for the player
			a.walking = false
			continue
		var step: Vector2 = (goal - here).normalized() * FOLLOW_SPEED * delta
		var next: Vector2 = here + step
		if not world.is_walkable(next.x, next.y):  # round what is in the way
			next = here + step.rotated(0.9)
		a.walking = true
		a.global_position = _ground(next)
		a.rotation.y = atan2(step.x, step.y)


# ---------------------------------------------------------------- the maps

## Marks for the minimap and the map: [[x/z, kind]] – the givers' marks, the tracked steps' goals.
func pins() -> Array:
	var out: Array = []
	for id: String in actors:
		var a: NpcActor3D = actors[id]
		if a.visible and a.marker.kind != "":
			out.append([Vector2(a.global_position.x, a.global_position.z), a.marker.kind])
	for qid: String in log.tracked:
		var q: QuestDefinition = QuestDefinition.by_id(qid)
		if q != null and log.state(qid) == "active":
			out.append([where(q), "goal"])
	return out


## Where the quest's current step is to be done (or its giver, when it is ready or the step is anywhere).
func where(q: QuestDefinition) -> Vector2:
	var i: int = log.current_step(q)
	var giver: NpcActor3D = actors.get(q.giver)
	var home: Vector2 = Vector2(giver.global_position.x, giver.global_position.z) if giver != null else QuestDefinition.spot(world, "homestead")
	if log.state(q.id) != "active" or i >= q.objectives.size():
		return home
	var o: Dictionary = q.objectives[i]
	var key: String = "%s|%d" % [q.id, i]
	if things.has(key):
		return things[key]["pos"]
	if o["kind"] == "talk" and actors.has(o["target"]):
		var t: NpcActor3D = actors[o["target"]]
		return Vector2(t.global_position.x, t.global_position.z)
	var place: String = o.get("place", "")
	if place == "" and o["kind"] == "go":
		place = o["target"]
	return QuestDefinition.spot(world, place) if place != "" else home


# ---------------------------------------------------------------- E

## What the player can talk to or use here (Forager3D asks it).
func _offer(me: Vector2, _reach: float) -> Dictionary:
	if talk.is_open:
		return {}
	var best: Dictionary = {}
	var bd: float = TALK_REACH
	for id: String in actors:
		var a: NpcActor3D = actors[id]
		var d: float = Vector2(a.global_position.x, a.global_position.z).distance_to(me)
		if a.visible and d < bd:
			bd = d
			best = {"name": "npc|" + id, "extra": true, "npc": id, "pos": Vector2(a.global_position.x, a.global_position.z), "label": "Talk to " + a.npc.display_name}
	for key: String in things:
		var t: Dictionary = things[key]
		var d: float = (t["pos"] as Vector2).distance_to(me)
		if d < minf(bd, THING_REACH):
			bd = d
			var words: String = t["label"] if t["kind"] == "use" else (t["label"] as String).replace("Find ", "Take ")
			best = {"name": "thing|" + key, "extra": true, "thing": key, "pos": t["pos"], "label": words}
	return best


func _use(offer: Dictionary) -> void:
	if offer.has("npc"):
		begin_talk(actors[offer["npc"]])
	elif offer.has("thing") and things.has(offer["thing"]):
		var t: Dictionary = things[offer["thing"]]
		player.bend_down(0.5)
		log.touched(t["target"])
		_refresh_all()


# ---------------------------------------------------------------- talking

func begin_talk(a: NpcActor3D) -> void:
	_talking = a
	for qid: String in log.quests.keys():  # someone a quest sent the player to
		var q: QuestDefinition = QuestDefinition.by_id(qid)
		if log.state(qid) == "active":
			var i: int = log.current_step(q)
			if i < q.objectives.size() and q.objectives[i]["kind"] == "talk" and q.objectives[i]["target"] == a.npc.id:
				log.talked(a.npc.id)
	for qid: String in a.npc.quests:
		recheck(QuestDefinition.by_id(qid))
	a.talking = true
	a.process_mode = Node.PROCESS_MODE_ALWAYS
	a.play("talk")
	_close_camera(a)
	_greet()


## The quests this giver has for the player now: to hand in, to take, taken.
func quests_of(n: NpcDefinition) -> Array:
	var out: Array = []
	for want: String in ["ready", "", "active"]:
		for qid: String in n.quests:
			var q: QuestDefinition = QuestDefinition.by_id(qid)
			if q == null or log.state(qid) != want or (want == "" and not log.can_take(q)):
				continue
			out.append([q, want])
	return out


## A quest ready to hand in whose things have left the backpack goes back to active.
func recheck(q: QuestDefinition) -> void:
	if q == null or log.state(q.id) != "ready":
		return
	for o: Dictionary in q.objectives:
		if o["kind"] == "gather" and player.inventory.get_amount(o["target"]) < int(o["count"]):
			log.quests[q.id]["state"] = "active"
			log.refresh(q)
			return


func _greet() -> void:
	_page = "greet"
	_quest = null
	var list: Array = quests_of(_talking.npc)
	talk.greet(_talking.npc, list)
	if list.is_empty() and not _talking.npc.idle_lines.is_empty():
		talk.finish_line()


func _on_answered(choice: String) -> void:
	if _talking == null:
		return
	match _page:
		"greet":
			if choice == "bye":
				talk.close()
				return
			_quest = QuestDefinition.by_id(choice)
			match log.state(choice):
				"ready":
					_page = "done"
					talk.done(_talking.npc, _quest)
				"active":
					_page = "waiting"
					talk.waiting(_talking.npc, _quest)
				_:
					_page = "offer"
					talk.offer(_talking.npc, _quest)
		"offer":
			if choice == "accept":
				log.take(_quest)
				told.emit("accepted", _quest)
				talk.close()
			elif choice.begins_with("ask:"):
				talk.answer(_quest, choice.substr(4).to_int())
			else:
				talk.close()
		"waiting":
			_greet()
		"done":
			_hand_in(_quest, "" if choice == "bye" else choice)
			talk.close()


func _hand_in(q: QuestDefinition, choice: String) -> void:
	for o: Dictionary in q.objectives:  # what was brought is given
		if o["kind"] == "gather":
			player.inventory.remove(o["target"], int(o["count"]))
	log.hand_in(q, choice)
	told.emit("completed", q)


func _give(xp: int, coins: int, items: Dictionary) -> void:
	if xp > 0:
		player.progression.gain(xp, "Quest")
	var all: Dictionary = items.duplicate()
	if coins > 0:
		all["coin"] = all.get("coin", 0) + coins
	for id: String in all:
		var item: ItemDefinition = ItemDefinition.by_id(id)
		if item == null:
			continue
		var left: int = player.inventory.add(item, int(all[id]))
		if int(all[id]) - left > 0:
			player.pickup.picked_up.emit(item, int(all[id]) - left)
		if left > 0:  # no room: it lies at the player's feet
			var rng: RandomNumberGenerator = RandomNumberGenerator.new()
			ResourceDrop3D.spill(get_parent(), world, item, left, world.scatter.item_mesh(item), 1.0, player.global_position, 1, rng)


func _close_camera(a: NpcActor3D) -> void:
	var at: Vector2 = Vector2(a.global_position.x, a.global_position.z)
	var me: Vector2 = Vector2(player.global_position.x, player.global_position.z)
	var away: Vector2 = (me - at).normalized() if me.distance_to(at) > 0.2 else Vector2(0, 1)
	player.face(at - me)
	a.rotation.y = atan2(away.x, away.y)
	var eye: Vector2 = at + away * 2.6 + away.orthogonal() * 0.6
	_cam = Camera3D.new()
	_cam.fov = 44.0
	_cam.process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(_cam)
	var h: float = a.npc.scale
	_cam.look_at_from_position(Vector3(eye.x, a.global_position.y + 1.65 * h, eye.y), a.global_position + Vector3(0, 1.3 * h, 0) - Vector3(away.orthogonal().x, 0, away.orthogonal().y) * 0.55)
	_cam.make_current()
	player.visible = false  # the talk is between the camera and them


func _end_talk() -> void:
	player.visible = true
	if _cam != null:
		_cam.queue_free()
		_cam = null
	if game_camera != null:
		game_camera.make_current()
	if _talking != null:
		_talking.talking = false
		_talking.process_mode = Node.PROCESS_MODE_INHERIT
		_talking.play("idle")
	_talking = null
	_refresh_all()
	changed.emit()


# ---------------------------------------------------------------- saving

func save_state() -> Dictionary:
	return log.save_state()


func load_state(data: Dictionary) -> void:
	log.load_state(data)
	_refresh_all()
