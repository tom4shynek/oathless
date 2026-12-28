class_name Collections
extends Node
## The journal's Collections: counts what the player fells, picks, finds and discovers towards the sets of
## data/collections, and gives a whole set's reward once it is claimed (experience, a thing for the home, a bonus for
## good through PlayerStats). Saved as "collections". The journal shows it, CollectionToast tells what is new.

signal changed
## The first of its kind (`whole` = that is also all it needs).
signal found(entry: Dictionary, in_set: CollectionSet, whole: bool)
## As many as it needs, after the first.
signal entry_done(entry: Dictionary, in_set: CollectionSet)
signal set_done(done: CollectionSet)
signal claimed(whose: CollectionSet)
## Same shape as QuestLog.rewarded: experience, coins, {item id: how many}.
signal rewarded(xp: int, coins: int, items: Dictionary)

const GIVER: StringName = &"collections"

## entry id -> how many (never more than it needs)
var counts: Dictionary[String, int] = {}
## ids of the sets whose reward was taken
var taken: Array[String] = []

var _player: Player3D
var _rewards: ExperienceRewards
var _where: Dictionary[String, Array] = {}  # entry id -> [entry, set]
var _places: Dictionary[String, String] = {}  # a place's name -> its id
var _quiet: bool = false
var _known: bool = false  # counts came with the journey
var _owed: bool = false  # its sets were claimed before they gave the wonders for the house


func _init() -> void:
	for s: CollectionSet in CollectionSet.load_all():
		for e: Dictionary in s.entries:
			_where[e["id"]] = [e, s]
			if s.category == "places":
				_places[e["name"]] = e["id"]


func setup(player: Player3D, world: ForestWorld, rewards: ExperienceRewards, bands: Array[EnemyBands3D]) -> void:
	_player = player
	_rewards = rewards
	for b: EnemyBands3D in bands:
		b.enemy_died.connect(func(enemy: Enemy3D) -> void: _count("beasts", enemy.definition.id, 1))
	world.harvest.harvested.connect(func(_target: Dictionary, item: ItemDefinition, amount: int) -> void: _count("herbs", item.id, amount))
	player.inventory.item_added.connect(func(item: ItemDefinition, _amount: int, _total: int) -> void: _count("treasures", item.id, 1))
	rewards.discovered.connect(func(place: String) -> void: _count("places", _places.get(place, ""), 1))


## Puts in what the player has already, without a word: treasures carried or worn, places seen. A journey from before
## the Collections also gets the herbs in the backpack and the foes its quests counted.
func catch_up(log: QuestLog = null) -> void:
	_quiet = true
	for place: String in _rewards.seen:
		_count("places", _places.get(place, ""), 1)
	for i: int in _player.inventory.all_size():
		var stack: ItemStack = _player.inventory.get_slot(i)
		if stack != null:
			_count("treasures", stack.item.id, 1)
	for slot: String in Equipment.SLOTS:
		if _player.equipment.get_item(slot) != null:
			_count("treasures", _player.equipment.get_item(slot).id, 1)
	if not _known:
		for id: String in _where:
			if (_where[id][1] as CollectionSet).category == "herbs":
				_count("herbs", id, _player.inventory.get_amount(id))
		if log != null:
			for id: String in log.quests:
				var q: QuestDefinition = QuestDefinition.by_id(id)
				for i: int in q.objectives.size():
					if q.objectives[i]["kind"] == "kill":
						_count("beasts", q.objectives[i]["target"], log.have(q, i))
	_quiet = false
	_known = true
	if _owed:
		_owed = false
		var things: Dictionary = {}
		for id: String in taken:
			things[CollectionSet.by_id(id).item] = 1
		rewarded.emit(0, 0, things)
	changed.emit()


func _count(category: String, id: String, many: int) -> void:
	if many <= 0 or not _where.has(id) or (_where[id][1] as CollectionSet).category != category:
		return
	var e: Dictionary = _where[id][0]
	var s: CollectionSet = _where[id][1]
	var had: int = have(id)
	if had >= int(e["need"]):
		return
	counts[id] = mini(had + many, int(e["need"]))
	if _quiet:
		return
	var whole: bool = counts[id] >= int(e["need"])
	if had == 0:
		found.emit(e, s, whole)
	elif whole:
		entry_done.emit(e, s)
	if whole and is_whole(s):
		set_done.emit(s)
	changed.emit()


func have(id: String) -> int:
	return counts.get(id, 0)


func is_done(entry: Dictionary) -> bool:
	return have(entry["id"]) >= int(entry["need"])


## How many of a set's entries are done.
func done_in(s: CollectionSet) -> int:
	return s.entries.filter(is_done).size()


func is_whole(s: CollectionSet) -> bool:
	return done_in(s) == s.entries.size()


## Whole, its reward not taken yet.
func waits(s: CollectionSet) -> bool:
	return is_whole(s) and not taken.has(s.id)


func waiting() -> Array[CollectionSet]:
	return CollectionSet.load_all().filter(waits)


## (done, all) entries of one kind, or of everything.
func totals(category: String = "") -> Vector2i:
	var t: Vector2i = Vector2i.ZERO
	for s: CollectionSet in CollectionSet.load_all():
		if category == "" or s.category == category:
			t += Vector2i(done_in(s), s.entries.size())
	return t


## Sets begun and not whole, the nearest to it first.
func nearest() -> Array[CollectionSet]:
	var out: Array[CollectionSet] = CollectionSet.load_all().filter(func(s: CollectionSet) -> bool: return not is_whole(s))
	out.sort_custom(func(a: CollectionSet, b: CollectionSet) -> bool:
		var pa: float = progress(a)
		var pb: float = progress(b)
		return pa > pb if not is_equal_approx(pa, pb) else a.order < b.order)
	return out


## 0..1, entries under way counted by their part.
func progress(s: CollectionSet) -> float:
	var sum: float = 0.0
	for e: Dictionary in s.entries:
		sum += float(have(e["id"])) / float(e["need"])
	return sum / s.entries.size()


func claim(s: CollectionSet) -> bool:
	if not waits(s):
		return false
	taken.append(s.id)
	_give_bonus()
	rewarded.emit(s.xp, 0, {s.item: 1})
	claimed.emit(s)
	changed.emit()
	return true


func _give_bonus() -> void:
	var sum: Dictionary = {}
	for id: String in taken:
		for stat: String in CollectionSet.by_id(id).bonus:
			sum[StringName(stat)] = float(sum.get(StringName(stat), 0.0)) + float(CollectionSet.by_id(id).bonus[stat])
	_player.stats.set_bonus(GIVER, sum)


func save_state() -> Dictionary:
	return {"counts": counts.duplicate(), "taken": taken.duplicate(), "wonders": not _owed}


func load_state(state: Dictionary) -> void:
	counts.clear()
	for id: String in state.get("counts", {}):
		if _where.has(id):
			counts[id] = clampi(int(state["counts"][id]), 0, int(_where[id][0]["need"]))
	taken.clear()
	for id: String in state.get("taken", []):
		if CollectionSet.by_id(id) != null and not taken.has(id):
			taken.append(id)
	_owed = not taken.is_empty() and not state.get("wonders", false)
	_known = true
	_give_bonus()
	changed.emit()
