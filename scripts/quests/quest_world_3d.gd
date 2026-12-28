class_name QuestWorld3D
extends Node3D
## The side quests in the world: every quest giver standing at home (`NpcActor3D` with its mark), the things that
## quests ask to find or use (a kit model with a soft gold light, only while that step is the current one), E on
## them (through `Forager3D.extra_offer`), the talks (`DialogueWindow`; the game camera stays), people who
## walk with the player, places reached, and the rewards. The game's events come in through the `on_*` functions;
## the state lives in `log` (QuestLog). Saved as "quests".

signal changed()
## A quest accepted or completed (for the banners): what = "accepted" / "completed".
signal told(what: String, quest: QuestDefinition)
## Something was read: its heading and words (for the banner).
signal read(heading: String, words: String)
## A thing of a quest was used; `reads` = there was something to read on it.
signal used(target: String, reads: bool, at: Vector3)
## He wants to see what a merchant sells.
signal trade_wanted(npc: NpcDefinition)

const TALK_REACH: float = 2.6
const THING_REACH: float = 2.2
## A place counts as reached this near its middle (m), or its clearing's radius + this.
const ARRIVE: float = 24.0
const FOLLOW_NEAR: float = 12.0
const FOLLOW_SPEED: float = 1.6
## Someone who walked off goes back home when the player is this far from them (m).
const GOES_HOME: float = 60.0
const THINGS_DIR: String = "res://assets/source_models/wildwood/%s.gltf"
## Quest things not modelled yet stand in as kit pieces that look alike.
const STAND_IN: Dictionary = {"quest_bundle_01": "camp_stuff_01", "quest_box_01": "camp_stuff_02", "quest_hat_01": "camp_stuff_03", "quest_seed_01": "camp_stuff_03"}

## A tracked kill step shows the nearest of its foes on the maps: this many, within this far.
const HUNT_SHOWN: int = 4
const HUNT_REACH: float = 80.0

var world: ForestWorld
var player: Player3D
var clock: WorldClock
var log: QuestLog
## The main story's stations (set before setup; none in tools and tests = every station stands).
var story: Story
## The White Stag: a quest that asks for its stone at a place calls it there (set by the game).
var stag: SpiritStag3D
var talk: DialogueWindow
var actors: Dictionary[String, NpcActor3D] = {}
## "<quest id>|<step>" -> {node, target, kind, label, pos}
var things: Dictionary = {}
## What stands about since a quest of the story (its `dressing`): "<quest id>|<n>" -> node.
var dressings: Dictionary[String, Node3D] = {}
## The past being seen now (null = none).
var vision: CompanyVision
## A camera for the talks; the game's own comes back after.
var game_camera: Camera3D

var _talking: NpcActor3D
var _page: String = ""
var _quest: QuestDefinition
var _tick: float = 0.0
var _strayed: Dictionary[String, bool] = {}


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
	log.near_place = func(place: String, at: Vector2) -> bool: return _near(place, at, 30.0)  # a fight spills out round the place (a raid comes from 30-40 m off)
	log.has_enchanted = _has_enchanted
	log.has_station = func(id: String) -> bool: return story == null or story.is_built(id)
	if story != null:
		log.story_on = func() -> bool: return story.enabled
		story.raid_wanted = _raids
		story.station_built.connect(func(id: String) -> void:
			log.station_built(id)
			_refresh_all())
	log.rewarded.connect(_give)
	for sig: Signal in [log.taken, log.ready_to_hand_in, log.tracking_changed]:
		sig.connect(func(_a: Variant = null) -> void: changed.emit())
	log.progressed.connect(func(_q: QuestDefinition, _i: int, _h: int, _n: int) -> void: changed.emit())
	log.completed.connect(func(_q: QuestDefinition, _c: String) -> void: changed.emit())
	talk = DialogueWindow.new()
	talk.name = "Dialogue"
	talk.log = log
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
		if n.at_door:
			var f: Vector2 = _front(n)
			a.rotation.y = atan2(f.x, f.y)
		a.set_player(player)
		actors[id] = a
	_refresh_all()


## Where a quest giver stands: free ground near their home.
func home_of(n: NpcDefinition) -> Vector2:
	var home: Vector2 = QuestDefinition.spot(world, n.home)
	if n.at_door:
		var f: Vector2 = _front(n)
		return free_spot(home + f * n.offset.x + f.orthogonal() * n.offset.y, 0.9)
	return free_spot(home + n.offset, 0.9)


## Where the cottage of a homestead looks: to the clearing (as ForestSettlement builds it).
func _front(n: NpcDefinition) -> Vector2:
	return (ForestTerrain.CLEARING_C - QuestDefinition.spot(world, n.home)).normalized()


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
	if stag != null:
		stag.called = _stag_wanted()
	_send_home(me)
	_refresh_all()


func _has_enchanted() -> bool:
	for i: int in player.inventory.all_size():
		var s: ItemStack = player.inventory.get_slot(i)
		if s != null and s.enchant > 0:
			return true
	return false


## Where a quest wants the White Stag now, INF = nowhere.
func _stag_wanted() -> Vector2:
	for qid: String in log.quests:
		var q: QuestDefinition = QuestDefinition.by_id(qid)
		if q == null or log.state(qid) != "active":
			continue
		for i: int in log.open_steps(q):
			var o: Dictionary = q.objectives[i]
			if o["kind"] == "gather" and o["target"] == "enchanting_stone" and o.get("place", "") != "":
				return QuestDefinition.spot(world, o["place"])
	return Vector2.INF


## Whoever walked off with the player goes home once no quest needs them and nobody sees it.
func _send_home(me: Vector2) -> void:
	for id: String in _strayed.keys():
		var a: NpcActor3D = actors[id]
		var home: Vector2 = home_of(a.npc)
		if a == _talking or _needed(id) or me.distance_to(Vector2(a.global_position.x, a.global_position.z)) < GOES_HOME or me.distance_to(home) < GOES_HOME:
			continue
		a.walking = false
		a.global_position = _ground(home)
		_strayed.erase(id)


## Does a quest under way still need this person (its giver, someone in its steps, who it is handed in to)?
func _needed(id: String) -> bool:
	for qid: String in log.quests:
		var q: QuestDefinition = QuestDefinition.by_id(qid)
		if q != null and log.state(qid) in ["active", "ready"] and (q.giver == id or q.handed_to() == id or q.objectives.any(func(o: Dictionary) -> bool: return o["target"] == id)):
			return true
	return false


## A ghost walks at night; for the main story also by day, when it is his turn (so that it never waits for the dark).
func _ghost_wanted(id: String) -> bool:
	if log.leads().any(func(q: QuestDefinition) -> bool: return q.giver == id):
		return true
	for qid: String in log.quests:
		var q: QuestDefinition = QuestDefinition.by_id(qid)
		if q == null or not q.main:
			continue
		match log.state(qid):
			"ready":
				if q.handed_to() == id:
					return true
			"active":
				var i: int = log.current_step(q)
				if q.giver == id or (i < q.objectives.size() and q.objectives[i]["target"] == id):
					return true
	return false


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
		return a == null or Vector2(a.global_position.x, a.global_position.z).distance_to(Vector2(at.x, at.z)) < 60.0)


# ---------------------------------------------------------------- marks, things, people who walk along

func _refresh_all() -> void:
	var night: bool = clock != null and clock.is_night()
	for id: String in actors:
		var a: NpcActor3D = actors[id]
		a.visible = not a.npc.ghost or night or _ghost_wanted(id)
		var m: Array = _mark(a.npc)
		a.marker.main = m[1]
		a.marker.kind = m[0]
	_place_things()
	if story != null:  # the stations the current steps ask for: he learns to make them
		var want: Array[String] = []
		for qid: String in log.quests:
			var q: QuestDefinition = QuestDefinition.by_id(qid)
			if log.state(qid) == "active":
				var i: int = log.current_step(q)
				if i < q.objectives.size() and q.objectives[i]["kind"] == "station":
					want.append(q.objectives[i]["target"])
		story.teach(want)


## The mark over a giver: ? gold = something to hand in, ! = a quest to take, ? pale = a quest taken, "" = nothing.
## The beasts the current steps of the main story want driven off a site (Story sends them):
## [quest id, enemy id, how many still, where].
func _raids() -> Array:
	var out: Array = []
	for qid: String in log.quests:
		var q: QuestDefinition = QuestDefinition.by_id(qid)
		if q == null or not q.main or log.state(qid) != "active":
			continue
		var i: int = log.current_step(q)
		if i >= q.objectives.size():
			continue
		var o: Dictionary = q.objectives[i]
		if o["kind"] == "kill" and world.scatter.sites.has(o.get("place", "")) and not (o["place"] as String).begins_with("encampment"):
			out.append([qid, o["target"], int(o["count"]) - log.have(q, i), QuestDefinition.spot(world, o["place"])])
	return out


func mark_of(n: NpcDefinition) -> String:
	return _mark(n)[0]


## [kind, main]: the mark and whether a quest of the main story gives it (then it is blue). A sign of the
## main story goes before a side quest's, but a side quest to take or hand in before a main one only waited on.
func _mark(n: NpcDefinition) -> Array:
	var found: Array = []  # [kind, main] of every quest of theirs that shows something
	for qid: String in n.quests:
		var q: QuestDefinition = QuestDefinition.by_id(qid)
		if q == null:
			continue
		match log.state(qid):
			"active":
				found.append(["waiting", q.main])
			"":
				if offers(n, q):
					found.append(["offer", q.main])
	for q: QuestDefinition in _brought(n):
		found.append(["ready", q.main])
	for qid: String in log.quests:  # someone a quest sends the player to
		var q: QuestDefinition = QuestDefinition.by_id(qid)
		if log.state(qid) == "active":
			var i: int = log.current_step(q)
			if i < q.objectives.size() and q.objectives[i]["kind"] == "talk" and q.objectives[i]["target"] == n.id:
				found.append(["ready", q.main])
	var rank: Dictionary = {"waiting": 1, "offer": 2, "ready": 3}
	var best: Array = ["trade" if n.trades else "", false]
	var score: int = 0
	for f: Array in found:
		var v: int = rank[f[0]] * 2 + (1 if f[1] else 0) + (4 if f[1] and f[0] != "waiting" else 0)
		if v > score:
			score = v
			best = f
	return best


## Puts out the things the current steps ask for, takes away those no longer wanted.
func _place_things() -> void:
	var want: Dictionary = {}
	for qid: String in log.quests:
		var q: QuestDefinition = QuestDefinition.by_id(qid)
		if q == null:
			continue
		_dress(q)
		var open: Array[int] = log.open_steps(q) if log.state(qid) == "active" else ([] as Array[int])
		for i: int in q.objectives.size():
			var step: Dictionary = q.objectives[i]
			if step["kind"] not in ["find", "use"]:
				continue
			if open.has(i):
				want["%s|%d" % [qid, i]] = step
			elif step.get("stays", false) and (log.state(qid) == "done" or log.have(q, i) > 0 or log.state(qid) == "ready"):
				want["%s|%d|still" % [qid, i]] = step
	for key: String in things.keys():
		if not want.has(key):
			(things[key]["node"] as Node3D).queue_free()
			things.erase(key)
	for key: String in want:
		if things.has(key):
			continue
		var o: Dictionary = want[key]
		var seed_off: Vector2 = Vector2.from_angle(float(hash(o["target"]) % 628) / 100.0) * (6.0 + float(hash(o["target"]) % 7))
		var bare: bool = o.get("model", "") == "-"  # nothing to put there: the step is done at a thing that stands (the Waystone)
		var place_at: Vector2 = QuestDefinition.spot(world, o["place"])
		if (o["place"] as String).begins_with("encampment_"):  # by a watchtower or the hut: towards the middle, inside the palisade
			seed_off = (ForestTerrain.ENCAMP_C - place_at).normalized() * 5.0 + seed_off.normalized() * 1.5
		if o.has("at"):  # just there
			seed_off = Vector2(float(o["at"][0]), float(o["at"][1]))
		var at: Vector2 = place_at + Vector2(0.0, 2.6) if bare else free_spot(place_at + seed_off, 0.6)
		var node: Node3D = Node3D.new()
		add_child(node)
		node.global_position = _ground(at)
		node.rotation.y = deg_to_rad(float(o.get("yaw", 0.0)))
		var mi: MeshInstance3D = MeshInstance3D.new()
		var model: String = STAND_IN.get(o.get("model", ""), o.get("model", ""))
		var mesh: Mesh = world.scatter.kit_mesh(model) if model != "" and ResourceLoader.exists(THINGS_DIR % model) else null
		if bare:
			mesh = BoxMesh.new()
			(mesh as BoxMesh).size = Vector3(0.6, 2.0, 0.6)
			mi.visible = false
		elif mesh == null:
			var box: BoxMesh = BoxMesh.new()
			box.size = Vector3(0.5, 0.35, 0.4)
			mesh = box
		mi.mesh = mesh
		node.add_child(mi)
		if key.ends_with("|still"):  # it only stands there now
			if o.has("burns") and world.fx != null:
				world.fx.light_fire(node, Vector3(0.0, 0.1, 0.0), float(o["burns"]))
			things[key] = {"node": node, "target": o["target"], "kind": "still", "label": "", "pos": at}
			continue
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


## Puts out what stands about since a quest was taken (an old camp), once.
func _dress(q: QuestDefinition) -> void:
	for n: int in q.dressing.size():
		var key: String = "%s|%d" % [q.id, n]
		if dressings.has(key):
			continue
		var d: Array = q.dressing[n]
		var mesh: Mesh = world.scatter.kit_mesh(d[0]) if ResourceLoader.exists(THINGS_DIR % d[0]) else null
		var mi: MeshInstance3D = MeshInstance3D.new()
		mi.mesh = mesh
		add_child(mi)
		mi.global_position = _ground(free_spot(QuestDefinition.spot(world, d[1]) + Vector2(float(d[2][0]), float(d[2][1])), 0.6))
		mi.rotation.y = deg_to_rad(float(d[3]))
		dressings[key] = mi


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
		_strayed[a.npc.id] = true
		a.global_position = _ground(next)
		a.rotation.y = atan2(step.x, step.y)


# ---------------------------------------------------------------- the maps

## Marks for the minimap and the map: [x/z, kind, title, line, number, main story?] – the givers' signs, the tracked
## steps' goals ("goal" = somewhere round there, "person" = go to this one person). A goal has two more: the outline of the
## land it lies in and that land's middle (QuestAreas). Several goals of one quest in one land = one goal, the others "step".
func pins() -> Array:
	var out: Array = []
	for q: QuestDefinition in log.leads():  # whom the story leads to next, known place or not
		out.append(_goal_pin(q, log.current_step(q), "%s, %s" % [q.lead_line(), q.giver_place()], -1))
	for qid: String in log.tracked:
		var q: QuestDefinition = QuestDefinition.by_id(qid)
		if q == null or log.state(qid) not in ["active", "ready"]:
			continue
		var i: int = log.current_step(q)
		var number: int = log.tracked.find(qid) + 1
		if log.state(qid) == "ready" or i >= q.objectives.size():
			out.append(_goal_pin(q, i, "Return to " + e_npc(q.handed_to()), number))
			continue
		if q.any_order:
			out.append_array(_together(q))
			continue
		out.append(_goal_pin(q, i, QuestDefinition.line(q.objectives[i]), number))
		var lands: Array[String] = [_land(out[-1][0])["key"]]
		var span: Vector2i = log.step_span(q)
		for k: int in range(span.x, span.y):  # the rest of a list of things, each where it is to be had (ore: its mine)
			var o: Dictionary = q.objectives[k]
			if k != i and o.get("place", "") != "" and log.have(q, k) < int(o.get("count", 1)):
				var pin: Array = _with_land([QuestDefinition.spot(world, o["place"]), "goal", q.display_name, QuestDefinition.line(o), number, q.main])
				var land: String = _land(pin[0])["key"]
				if lands.has(land):
					pin = pin.slice(0, 6)
					pin[1] = "step"
					pin[4] = 0
				lands.append(land)
				out.append(pin)
		if q.objectives[i]["kind"] == "kill":
			out.append_array(_hunted(q, q.objectives[i]))
	var led_to: Array = out.filter(func(p: Array) -> bool: return p[1] == "person")
	for id: String in actors:
		var a: NpcActor3D = actors[id]
		if not a.visible or a.marker.kind == "":
			continue
		var at: Vector2 = Vector2(a.global_position.x, a.global_position.z)
		if led_to.any(func(p: Array) -> bool: return p[0] == at and (a.marker.kind != "offer" or p[4] == -1)):
			continue  # one mark for one person: the quest that leads there has its own
		var said: String = {"offer": "Has a quest for you", "ready": "Waiting for you – hand in the quest", "waiting": "Quest taken, not done yet", "trade": "Sells looks for coins"}.get(a.marker.kind, "")
		out.append([at, a.marker.kind, a.npc.display_name if a.npc != null else "", said, 0, a.marker.main])
	return out


## The mark of step `i`: of a person, or of the land where it is to be done.
func _goal_pin(q: QuestDefinition, i: int, words: String, number: int) -> Array:
	var aim: Array = _aim(q, i)
	var pin: Array = [aim[0], "person" if aim[1] else "goal", q.display_name, words, number, q.main]
	return pin if aim[1] else _with_land(pin)


var _areas: QuestAreas


func _land(at: Vector2) -> Dictionary:
	if _areas == null:
		_areas = QuestAreas.new(world)
	return _areas.of(at)


func _with_land(pin: Array) -> Array:
	var land: Dictionary = _land(pin[0])
	return pin + [land["outline"], land["middle"]]


## A quest whose steps are done in any order: one goal zone over each land they lie in, a small mark at each that is left;
## the people among them have each their own mark and no zone.
func _together(q: QuestDefinition) -> Array:
	var out: Array = []
	var number: int = log.tracked.find(q.id) + 1
	var lands: Dictionary[String, Dictionary] = {}
	for i: int in log.open_steps(q):
		var pin: Array = _goal_pin(q, i, QuestDefinition.line(q.objectives[i]), number)
		if pin[1] == "goal":
			pin[1] = "step"
			pin[4] = 0
			pin = pin.slice(0, 6)
			var land: Dictionary = _land(pin[0])
			lands[land["key"]] = land
		out.append(pin)
	for land: Dictionary in lands.values():
		out.push_front([land["middle"], "goal", q.display_name, q.summary, number, q.main, land["outline"], land["middle"]])
	return out


## Up to HUNT_SHOWN living foes a tracked kill step wants, near the player: small marks on the maps ("hunt").
func _hunted(q: QuestDefinition, o: Dictionary) -> Array:
	var out: Array = []
	if player == null:
		return out
	var me: Vector2 = Vector2(player.global_position.x, player.global_position.z)
	var found: Array = []
	for n: Node in get_tree().get_nodes_in_group(Enemy3D.AWAKE):
		var e: Enemy3D = n as Enemy3D
		if e == null or e.is_dead() or e.definition == null or e.definition.id != o["target"]:
			continue
		var p: Vector2 = Vector2(e.global_position.x, e.global_position.z)
		if p.distance_to(me) < HUNT_REACH:
			found.append(p)
	found.sort_custom(func(a: Vector2, b: Vector2) -> bool: return a.distance_to(me) < b.distance_to(me))
	for p: Vector2 in found.slice(0, HUNT_SHOWN):
		out.append([p, "hunt", e_name(o["target"]), q.display_name, 0, q.main])
	return out


## Where the nearest living `enemy_id` is (awake or asleep), INF if none lives anywhere.
func nearest_foe(enemy_id: String) -> Vector2:
	if player == null:
		return Vector2.INF
	var me: Vector2 = Vector2(player.global_position.x, player.global_position.z)
	var best: Vector2 = Vector2.INF
	for n: Node in get_tree().get_nodes_in_group(Enemy3D.GROUP):
		var e: Enemy3D = n as Enemy3D
		if e == null or e.is_dead() or e.definition == null or e.definition.id != enemy_id:
			continue
		var p: Vector2 = Vector2(e.global_position.x, e.global_position.z)
		if best == Vector2.INF or p.distance_to(me) < best.distance_to(me):
			best = p
	for bands: Node in get_tree().get_nodes_in_group(EnemyBands3D.BANDS):  # those far off nobody has met yet
		var far: Vector2 = (bands as EnemyBands3D).nearest_waiting(enemy_id, me)
		if far != Vector2.INF and (best == Vector2.INF or far.distance_to(me) < best.distance_to(me)):
			best = far
	return best


static func e_npc(id: String) -> String:
	var n: NpcDefinition = NpcDefinition.by_id(id)
	return n.display_name if n != null else "the giver"


static func e_name(id: String) -> String:
	var path: String = "res://data/enemies/%s.tres" % id
	return (load(path) as EnemyDefinition).display_name if ResourceLoader.exists(path) else id.capitalize()


## Where the quest's current step is to be done (or whoever it is handed in to, when it is ready or the step is anywhere;
## its giver while it is still to be taken).
func where(q: QuestDefinition) -> Vector2:
	return where_step(q, log.current_step(q))


## Where step `i` of a quest is to be done.
func where_step(q: QuestDefinition, i: int) -> Vector2:
	return _aim(q, i)[0]


## [where step `i` is to be done, does it lead to one person?]
func _aim(q: QuestDefinition, i: int) -> Array:
	var giver: NpcActor3D = actors.get(q.handed_to() if log.quests.has(q.id) else q.giver)
	var home: Vector2 = Vector2(giver.global_position.x, giver.global_position.z) if giver != null else QuestDefinition.spot(world, "homestead")
	var to_giver: Array = [home, giver != null]
	if log.state(q.id) != "active" or i >= q.objectives.size():
		return to_giver
	var o: Dictionary = q.objectives[i]
	var key: String = "%s|%d" % [q.id, i]
	if things.has(key):
		return [things[key]["pos"], false]
	if o["kind"] == "talk" and actors.has(o["target"]):
		var t: NpcActor3D = actors[o["target"]]
		return [Vector2(t.global_position.x, t.global_position.z), true]
	var place: String = o.get("place", "")
	if place == "" and o["kind"] == "kill":
		var foe: Vector2 = nearest_foe(o["target"])
		return [foe, false] if foe != Vector2.INF else to_giver
	if place == "" and o["kind"] == "go":
		place = o["target"]
	return [QuestDefinition.spot(world, place), false] if place != "" else to_giver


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
		if t["kind"] == "still":
			continue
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
		var key: String = offer["thing"]
		var q: QuestDefinition = QuestDefinition.by_id(key.get_slice("|", 0))
		var o: Dictionary = q.objectives[key.get_slice("|", 1).to_int()]
		used.emit(t["target"], q.reads.has(t["target"]), _ground(t["pos"]))
		if q.reads.has(t["target"]):
			read.emit(q.reads[t["target"]][0], q.reads[t["target"]][1])
		if q.visions.has(t["target"]):
			see(q.visions[t["target"]], t["pos"])
		if o.get("till_night", false):
			NightRest.begin(self, clock)
		log.touched(t["target"])
		_refresh_all()


## The past comes up round `at`; one that is still there goes.
func see(data: Dictionary, at: Vector2) -> void:
	if vision != null and is_instance_valid(vision):
		vision.queue_free()
	vision = CompanyVision.make(data)
	add_child(vision)
	vision.global_position = _ground(at)
	vision.begin(func(x: float, z: float) -> float: return _ground(Vector2(x, z)).y)


# ---------------------------------------------------------------- talking

func begin_talk(a: NpcActor3D) -> void:
	_talking = a
	for qid: String in log.quests.keys():  # someone a quest sent the player to
		var q: QuestDefinition = QuestDefinition.by_id(qid)
		if log.state(qid) == "active":
			var i: int = log.current_step(q)
			if i < q.objectives.size() and q.objectives[i]["kind"] == "talk" and q.objectives[i]["target"] == a.npc.id:
				log.talked(a.npc.id)
	for q: QuestDefinition in _brought(a.npc):
		recheck(q)
	a.talking = true
	a.process_mode = Node.PROCESS_MODE_ALWAYS
	a.play("talk")
	_close_camera(a)
	_greet()


## Whether `n` offers `q` now. A person gives one side quest at a time: the first of theirs that can be
## taken, and only while none of their others is under way (the main story's quests are not held back).
func offers(n: NpcDefinition, q: QuestDefinition) -> bool:
	if not log.can_take(q):
		return false
	if q.main:
		return true
	for qid: String in n.quests:
		var o: QuestDefinition = QuestDefinition.by_id(qid)
		if o == null or o.main or o == q:
			continue
		if log.state(qid) in ["active", "ready"]:
			return false
		if n.quests.find(qid) < n.quests.find(q.id) and log.state(qid) == "" and log.can_take(o):
			return false
	return true


## The quests ready to be handed in to them (their own, or another's that ends with them).
func _brought(n: NpcDefinition) -> Array[QuestDefinition]:
	var out: Array[QuestDefinition] = []
	for qid: String in log.quests:
		var q: QuestDefinition = QuestDefinition.by_id(qid)
		if q != null and log.state(qid) == "ready" and q.handed_to() == n.id:
			out.append(q)
	return out


## The quests this giver has for the player now: to hand in, to take, taken.
func quests_of(n: NpcDefinition) -> Array:
	var out: Array = _brought(n).map(func(q: QuestDefinition) -> Array: return [q, "ready"])
	for want: String in ["", "active"]:
		for qid: String in n.quests:
			var q: QuestDefinition = QuestDefinition.by_id(qid)
			if q == null or log.state(qid) != want or (want == "" and not offers(n, q)):
				continue
			out.append([q, want])
	return out


## A quest ready to hand in whose things have left the backpack goes back to active.
func recheck(q: QuestDefinition) -> void:
	if q == null or log.state(q.id) != "ready":
		return
	for i: int in q.objectives.size():
		var o: Dictionary = q.objectives[i]
		if q.keep_items and range(i + 1, q.objectives.size()).any(func(k: int) -> bool: return q.objectives[k]["kind"] != "gather"):
			continue  # it was for the next steps, and went into them
		if o["kind"] == "gather" and player.inventory.get_amount(o["target"]) < int(o["count"]):
			log.quests[q.id]["state"] = "active"
			log.refresh(q)
			return


func _greet() -> void:
	_page = "greet"
	_quest = null
	var list: Array = quests_of(_talking.npc)
	talk.greet(_talking.npc, list, _talking.npc.trades)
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
			if choice == "trade":
				var who: NpcDefinition = _talking.npc
				talk.close()
				trade_wanted.emit(who)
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
			var over: QuestDefinition = _quest
			_hand_in(over, "" if choice == "bye" else choice)
			for q: QuestDefinition in log.leads():  # the same person goes on with the story: at once, without a new talk
				if q.after == over.id and q.giver == _talking.npc.id:
					_quest = q
					_page = "offer"
					talk.offer(_talking.npc, q)
					return
			talk.close()


func _hand_in(q: QuestDefinition, choice: String) -> void:
	for o: Dictionary in q.objectives:  # what was brought is given (unless it is needed next)
		if o["kind"] == "gather" and not q.keep_items:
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


## The two turn to each other; the game's own camera stays as it is (no close-up while the people are still plain).
func _close_camera(a: NpcActor3D) -> void:
	var at: Vector2 = Vector2(a.global_position.x, a.global_position.z)
	var me: Vector2 = Vector2(player.global_position.x, player.global_position.z)
	var away: Vector2 = (me - at).normalized() if me.distance_to(at) > 0.2 else Vector2(0, 1)
	player.face(at - me)
	a.rotation.y = atan2(away.x, away.y)


func _end_talk() -> void:
	player.visible = true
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
