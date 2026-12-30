class_name QuestLog
extends Node
## What the player has of the side quests: which are open to take, taken, done; how far each step is;
## which are tracked on the screen. The game tells it what happens (a kill, a word with someone, a thing
## used, a piece built, an item made, a place reached) and it moves the steps on and says so through signals.
## Saved as "quests". Rewards go to the player through `rewarded`, so that the log needs no player.

signal taken(quest: QuestDefinition)
signal step_done(quest: QuestDefinition, index: int)
signal progressed(quest: QuestDefinition, index: int, have: int, need: int)
signal ready_to_hand_in(quest: QuestDefinition)
signal completed(quest: QuestDefinition, choice: String)
signal rewarded(xp: int, coins: int, items: Dictionary)
signal tracking_changed()
## It ended by itself, without anybody to hand it in to.
signal finished_by_itself(quest: QuestDefinition)

## How many quests the tracker shows at once.
const TRACKED_MAX: int = 8
## Steps that count things in the backpack ask it through this (item id -> how many); set by the game.
var count_items: Callable = func(_id: String) -> int: return 0
## Night now? Set by the game (the sky).
var is_night: Callable = func() -> bool: return false
## Does a point lie at a place (a step's "place")? Set by the game; without it any point counts.
var near_place: Callable = func(_place: String, _at: Vector2) -> bool: return true
## Does this crafting station stand already? Set by the game (Story); without it every one does.
var has_station: Callable = func(_id: String) -> bool: return true

## Does the player have a weapon with a stone's light in it? Set by the game.
var has_enchanted: Callable = func() -> bool: return false

## Does the main story lead on by itself (`leads`)? Set by the game (Story).
var story_on: Callable = func() -> bool: return false

## Is this person where one can talk to them? Set by the game (people not met yet are nowhere).
var is_about: Callable = func(_npc: String) -> bool: return true
## Has this person a place in the player's camp? Set by the game.
var is_settled: Callable = func(_npc: String) -> bool: return false

## Quests that ended by themselves and whose thanks were not said yet (their givers say them at the next talk).
var unsaid: Array[String] = []

## The main story as it was till the end of 2026: which of today's quests an old one stands for.
const OLD_STORY: Dictionary[String, String] = {"story_wake_up": "tale_stone", "story_hides": "tale_edric", "story_burnt": "tale_maud", "story_furnace": "tale_tor",
	"story_back_way": "tale_back_way", "story_chief": "tale_chief", "story_roll_call": "tale_aldous", "story_herbs": "tale_wren", "story_stag": "tale_stag",
	"story_stones": "tale_cuthbert", "story_camp": "tale_lantern", "story_scroll": "tale_rook", "story_shame": "tale_shame"}

## quest id -> {"state": "active"|"ready"|"done", "steps": [have, ...], "choice": ""}
var quests: Dictionary = {}
var tracked: Array[String] = []


## May the player take this quest now? (not taken yet, the one before it done, its condition met)
func can_take(q: QuestDefinition) -> bool:
	if quests.has(q.id):
		return false
	for before: String in q.befores():
		if state(before) != "done":
			return false
	if (not q.auto and not is_about.call(q.giver)) or (not q.main and q.objectives.any(func(o: Dictionary) -> bool: return o["kind"] in ["talk", "follow"] and not is_about.call(o["target"]))):
		return false
	if not Array(q.stations).all(func(id: String) -> bool: return has_station.call(id)):
		return false
	if q.needs == "night":
		return is_night.call()
	if q.needs != "":
		return quests.values().any(func(s: Dictionary) -> bool: return s.get("choice", "") == q.needs)
	return true


## The main story's next quests, not taken yet: whom to go and see. Shown like quests under way (tracker, journal,
## maps), so that the story never seems to end between two people.
func leads() -> Array[QuestDefinition]:
	var out: Array[QuestDefinition] = []
	if not story_on.call():
		return out
	for q: QuestDefinition in QuestDefinition.load_all().values():
		if q.main and not q.auto and can_take(q):
			out.append(q)
	return out


func state(quest_id: String) -> String:
	return quests.get(quest_id, {}).get("state", "")


func take(q: QuestDefinition) -> void:
	if not can_take(q):
		return
	var steps: Array = []
	steps.resize(q.objectives.size())
	steps.fill(0)
	for i: int in steps.size():
		steps[i] = _shared(q, q.objectives[i])
	quests[q.id] = {"state": "active", "steps": steps, "choice": ""}
	if tracked.size() < TRACKED_MAX:
		tracked.append(q.id)
	taken.emit(q)
	refresh(q)
	tracking_changed.emit()


## How many of the foes step `o` wants already fell for the quest `q` shares them with (nobody has to be beaten twice in a row).
func _shared(q: QuestDefinition, o: Dictionary) -> int:
	var other: QuestDefinition = QuestDefinition.by_id(q.shares) if q.shares != "" else null
	if other == null or o["kind"] != "kill" or not quests.has(other.id):
		return 0
	for i: int in other.objectives.size():
		if other.objectives[i]["kind"] == "kill" and other.objectives[i]["target"] == o["target"]:
			return mini(int(o["count"]), int(other.objectives[i]["count"]) if state(other.id) == "done" else have(other, i))
	return 0


func track(quest_id: String, on: bool) -> void:
	tracked.erase(quest_id)
	if on:
		tracked.push_front(quest_id)
		tracked = tracked.slice(0, TRACKED_MAX)
	tracking_changed.emit()


## The step being worked on: the first one not done (steps go in order, unless `any_order`: see `open_steps`).
func current_step(q: QuestDefinition) -> int:
	if not quests.has(q.id):
		return 0
	var s: Dictionary = quests.get(q.id, {})
	for i: int in q.objectives.size():
		if s.get("steps", [])[i] < int(q.objectives[i].get("count", 1)):
			return i
	return q.objectives.size()


## The steps something that happens may move on now: the current one, or with `any_order` every one not done.
func open_steps(q: QuestDefinition) -> Array[int]:
	var out: Array[int] = []
	var cur: int = current_step(q)
	var together: Vector2i = group_of(q, cur)
	for i: int in range(cur, together.y if together.y > cur else mini(cur + 1, q.objectives.size())):
		if have(q, i) < int(q.objectives[i].get("count", 1)):
			out.append(i)
	return out


## Steps done together round step `i`, [first, end): the whole quest with `any_order`, else those next to one another
## with the same "group"; [i, i] = it stands alone.
static func group_of(q: QuestDefinition, i: int) -> Vector2i:
	if q.any_order and i < q.objectives.size():
		return Vector2i(0, q.objectives.size())
	if i >= q.objectives.size() or q.objectives[i].get("group", "") == "":
		return Vector2i(i, i)
	var g: String = q.objectives[i]["group"]
	var first: int = i
	while first > 0 and q.objectives[first - 1].get("group", "") == g:
		first -= 1
	var end: int = i + 1
	while end < q.objectives.size() and q.objectives[end].get("group", "") == g:
		end += 1
	return Vector2i(first, end)


## Steps that are worked on together: all of an `any_order` quest; gather steps that follow one another are one shopping list, all shown at once.
## Returns [first, end) round the current step (just the current step if it is not a gather).
func step_span(q: QuestDefinition) -> Vector2i:
	var cur: int = current_step(q) if quests.has(q.id) else 0  # not taken yet: from its first step
	var together: Vector2i = group_of(q, cur)
	if together.y > cur:
		return together
	if cur >= q.objectives.size() or q.objectives[cur]["kind"] != "gather":
		return Vector2i(cur, mini(cur + 1, q.objectives.size()))
	var first: int = cur
	while first > 0 and q.objectives[first - 1]["kind"] == "gather":
		first -= 1
	var end: int = cur + 1
	while end < q.objectives.size() and q.objectives[end]["kind"] == "gather":
		end += 1
	return Vector2i(first, end)


func have(q: QuestDefinition, index: int) -> int:
	return quests.get(q.id, {}).get("steps", [])[index] if quests.has(q.id) else 0


# ---------------------------------------------------------------- what happens in the world

## An enemy of this kind died at `at` (counts for a step with a place only there).
## Kill steps that follow one another are one fight: a kill counts for whichever of them wants it
## (the pack's leader may fall before its last wolf).
func killed(enemy_id: String, at: Vector2) -> void:
	for id: String in quests.keys():
		var q: QuestDefinition = QuestDefinition.by_id(id)
		if q == null or quests[id]["state"] != "active":
			continue
		var i: int = current_step(q)
		var together: Vector2i = group_of(q, i)
		while i < q.objectives.size() and (i < together.y or q.objectives[i]["kind"] == "kill"):
			var o: Dictionary = q.objectives[i]
			if o["kind"] == "kill" and o["target"] == enemy_id and have(q, i) < int(o["count"]) and (o.get("place", "") == "" or near_place.call(o["place"], at)):
				_set_step(q, i, have(q, i) + 1)
				refresh(q)
				_check_ready(q)
				break
			i += 1


func talked(npc_id: String) -> void:
	_each(func(_q: QuestDefinition, _i: int, o: Dictionary) -> bool: return o["kind"] == "talk" and o["target"] == npc_id)


## A quest thing was taken (find) or used (use) with E.
func touched(thing: String) -> void:
	_each(func(_q: QuestDefinition, _i: int, o: Dictionary) -> bool: return o["kind"] in ["find", "use"] and o["target"] == thing)


func reached(place: String) -> void:
	_each(func(_q: QuestDefinition, _i: int, o: Dictionary) -> bool: return o["kind"] in ["go", "follow"] and (o["target"] == place or o.get("place", "") == place))


## A piece was built within reach of the giver of a quest that asks for it.
func built(def: BuildPieceDefinition, near_giver: Callable) -> void:
	_each(func(q: QuestDefinition, _i: int, o: Dictionary) -> bool:
		return o["kind"] == "build" and (o["target"] == def.id or o["target"] == def.tab) and near_giver.call(q.giver))


## A crafting station was built (Story).
func station_built(station_id: String) -> void:
	_each(func(_q: QuestDefinition, _i: int, o: Dictionary) -> bool: return o["kind"] == "station" and o["target"] == station_id)


func crafted(item: ItemDefinition, amount: int) -> void:
	for _n: int in amount:
		_each(func(_q: QuestDefinition, _i: int, o: Dictionary) -> bool: return o["kind"] == "craft" and QuestDefinition.wants_made(o["target"], item))


## Steps that depend on what is in the backpack or on the time of day are looked at again.
func refresh(only: QuestDefinition = null) -> void:
	for id: String in quests.keys():
		var q: QuestDefinition = QuestDefinition.by_id(id)
		if q == null or (only != null and q != only) or quests[id]["state"] != "active":
			continue
		var span: Vector2i = step_span(q)
		for k: int in range(span.x, span.y):  # a list of things is counted all together
			if q.objectives[k]["kind"] == "gather":
				_set_step(q, k, mini(count_items.call(q.objectives[k]["target"]), int(q.objectives[k].get("count", 1))))
		var i: int = current_step(q)
		while i < q.objectives.size():
			var o: Dictionary = q.objectives[i]
			if o["kind"] == "gather":
				_set_step(q, i, mini(count_items.call(o["target"]), int(o.get("count", 1))))
			elif o["kind"] == "night" and is_night.call():
				_set_step(q, i, 1)
			elif o["kind"] == "enchant" and has_enchanted.call():
				_set_step(q, i, 1)
			elif o["kind"] == "settle" and is_settled.call(o["target"]):
				_set_step(q, i, 1)
			elif o["kind"] == "station" and has_station.call(o["target"]):
				_set_step(q, i, 1)
			if current_step(q) == i:
				break
			i = current_step(q)
		_check_ready(q)


## Hands a quest in to its giver: things it asked for are taken (by the caller), the rewards given.
func hand_in(q: QuestDefinition, choice_id: String = "") -> void:
	if state(q.id) != "ready":
		return
	quests[q.id]["state"] = "done"
	quests[q.id]["choice"] = choice_id
	tracked.erase(q.id)
	var xp: int = q.xp
	var coins: int = q.coins
	var items: Dictionary = q.items.duplicate()
	for opt: Array in q.choice.get("options", []):
		if opt[1] == choice_id:
			xp += int(opt[2].get("xp", 0))
			coins += int(opt[2].get("coin", 0))
			items.merge(opt[2].get("items", {}))
	completed.emit(q, choice_id)
	rewarded.emit(xp, coins, items)
	tracking_changed.emit()


func _each(match_fn: Callable) -> void:
	for id: String in quests.keys():
		var q: QuestDefinition = QuestDefinition.by_id(id)
		if q == null or quests[id]["state"] != "active":
			continue
		for i: int in open_steps(q):
			if match_fn.call(q, i, q.objectives[i]):
				_set_step(q, i, have(q, i) + 1)
				refresh(q)
				_check_ready(q)
				break


func _set_step(q: QuestDefinition, i: int, value: int) -> void:
	var need: int = int(q.objectives[i].get("count", 1))
	var old: int = quests[q.id]["steps"][i]
	value = clampi(value, 0, need)
	if value == old:
		return
	quests[q.id]["steps"][i] = value
	progressed.emit(q, i, value, need)
	if value >= need:
		step_done.emit(q, i)


## Back to step `i`: it and all after it are to be done anew.
func begin_again(q: QuestDefinition, i: int) -> void:
	for k: int in range(i, q.objectives.size()):
		quests[q.id]["steps"][k] = 0
	tracking_changed.emit()


func _check_ready(q: QuestDefinition) -> void:
	if quests[q.id]["state"] == "active" and current_step(q) >= q.objectives.size():
		quests[q.id]["state"] = "ready"
		if ends_by_itself(q):
			if not q.done.is_empty() and not unsaid.has(q.id):
				unsaid.append(q.id)
			hand_in(q)
			finished_by_itself.emit(q)
		else:
			ready_to_hand_in.emit(q)


## In the story nobody has to walk back to say it is done, unless he brings somebody things or has to choose.
func ends_by_itself(q: QuestDefinition) -> bool:
	return story_on.call() and q.choice.is_empty() and q.receiver == "" \
		and (q.keep_items or not q.objectives.any(func(o: Dictionary) -> bool: return o["kind"] == "gather"))


# ---------------------------------------------------------------- saving

func save_state() -> Dictionary:
	return {"quests": quests.duplicate(true), "tracked": tracked.duplicate(), "unsaid": unsaid.duplicate()}


## Quests written down before they were changed, as they are now: the war totems and the chief are one trip (their
## quest was two), Chief Grimble and The Luck of Goblins no longer begin with going to the encampment. The errands of the
## first story became few quests that each win somebody for the camp (OLD_STORY): what was done then is done now.
static func _renewed(data: Dictionary) -> Dictionary:
	var out: Dictionary = data.duplicate(true)
	var had: Dictionary = out.get("quests", {})
	if had.has("story_totems"):
		var totems: Dictionary = had["story_totems"]
		var down: Array = totems.get("steps", []) if totems.get("state", "") == "active" else [1, 1, 1]
		down.resize(3)
		var chief: Dictionary = had.get("story_chief", {"state": "active", "steps": [0, 0], "choice": ""})
		if chief.get("state", "") != "done":
			chief["steps"] = down + (chief.get("steps", []) as Array)
			had["story_chief"] = chief
		had.erase("story_totems")
		var shown: Array = out.get("tracked", [])
		if shown.has("story_totems"):
			shown[shown.find("story_totems")] = "story_chief"
	for id: String in ["grimble_revenge", "hobb_lucky_coin"]:
		if had.has(id) and (had[id].get("steps", []) as Array).size() == 3:
			had[id]["steps"] = (had[id]["steps"] as Array).slice(1)
	for old: String in OLD_STORY:
		if had.has(old) and not had.has(OLD_STORY[old]) and (had[old].get("state", "") == "done" or old == "story_wake_up"):
			had[OLD_STORY[old]] = {"state": "done", "steps": [], "choice": "rook_sworn" if old == "story_scroll" else ""}
	# Bram's bench was the last step of the first quest (5 or 6 steps then), now it is a quest of its own.
	var stone: Dictionary = had.get("tale_stone", {})
	if not stone.is_empty() and not had.has("tale_bench") and (stone.get("steps", []) as Array).size() != 3:
		var steps: Array = stone.get("steps", [])
		if stone.get("state", "") == "done":
			had["tale_bench"] = {"state": "done", "steps": [1], "choice": ""}
		elif steps.size() > 3 and int(steps[3]) > 0:
			stone["state"] = "done"
			had["tale_bench"] = {"state": "active", "steps": [0], "choice": ""}
	return out


func load_state(old_data: Dictionary) -> void:
	var data: Dictionary = _renewed(old_data)
	quests = {}
	for id: String in data.get("quests", {}):
		var q: QuestDefinition = QuestDefinition.by_id(id)
		if q == null:  # a quest that is no more
			continue
		var s: Dictionary = data["quests"][id]
		var steps: Array = s.get("steps", [])
		steps.resize(q.objectives.size())
		quests[id] = {"state": s.get("state", "active"), "steps": steps.map(func(v: Variant) -> int: return int(v) if v != null else 0), "choice": s.get("choice", "")}
		if quests[id]["state"] == "active" and current_step(q) >= q.objectives.size():  # a step it no longer has was all that was left
			quests[id]["state"] = "ready"
	unsaid.assign((data.get("unsaid", []) as Array).filter(func(id: Variant) -> bool: return QuestDefinition.by_id(str(id)) != null))
	tracked.clear()
	for id: String in data.get("tracked", []):
		if quests.has(id) and quests[id]["state"] != "done":
			tracked.append(id)
	for id: String in quests:  # journeys from when fewer were followed: the rest of what is under way too
		if tracked.size() < TRACKED_MAX and quests[id]["state"] != "done" and not tracked.has(id):
			tracked.append(id)
	tracking_changed.emit()
