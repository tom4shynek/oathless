class_name TalentTree
extends Node
## Which talents the player has learned. Reads the paths of data/talents; they
## form one web that everybody enters in the middle: a talent can be learned
## once a neighbour of it is. Pays with Progression's points and hands the sum
## of bonuses to PlayerStats.

signal changed

const FOLDER: String = "res://data/talents"
const START: String = "oathless"

@export var progression: Progression
@export var stats: PlayerStats

var paths: Array[TalentPath] = []
var talents: Array[TalentDefinition] = []
var _by_id: Dictionary[String, TalentDefinition] = {}
var _ranks: Dictionary[String, int] = {}
var _open: Dictionary[String, bool] = {}  # joined to something learned


func _init() -> void:
	for file: String in ResourceLoader.list_directory(FOLDER):
		var path: TalentPath = load(FOLDER.path_join(file)) as TalentPath
		if path != null:
			paths.append(path)
			for t: TalentDefinition in path.talents:
				talents.append(t)
				_by_id[t.id] = t
	_held()


func get_talent(id: String) -> TalentDefinition:
	return _by_id.get(id, null)


func rank(id: String) -> int:
	return 1 if id == START else _ranks.get(id, 0)


func is_full(t: TalentDefinition) -> bool:
	return rank(t.id) >= t.max_rank


func spent() -> int:
	var sum: int = 0
	for id: String in _ranks:
		sum += _ranks[id]
	return sum


## Points in a path.
func spent_in(path: TalentPath) -> int:
	var sum: int = 0
	for t: TalentDefinition in path.talents:
		sum += _ranks.get(t.id, 0)
	return sum


## Joined to something learned (a sleeping talent lets the way through).
func is_open(t: TalentDefinition) -> bool:
	return _open.has(t.id)


## Learned, or asleep between two that are: the light goes on through it.
func carries(t: TalentDefinition) -> bool:
	if rank(t.id) > 0:
		return true
	var lit: int = 0
	if t.sleeps:
		for id: String in t.links:
			lit += signi(rank(id))
	return lit >= 2


func can_learn(t: TalentDefinition) -> bool:
	return t != null and t.kind != TalentDefinition.Kind.START and not t.sleeps and not is_full(t) and progression.points > 0 and is_open(t)


func learn(id: String) -> bool:
	if not can_learn(get_talent(id)) or not progression.spend():
		return false
	_ranks[id] = rank(id) + 1
	_apply()
	return true


## The cheapest way to a talent: what is still to be learned on it, itself last. Empty = learned already.
func way_to(id: String) -> PackedStringArray:
	var cost: Dictionary[String, int] = {}
	var before: Dictionary[String, String] = {}
	var near: PackedStringArray = [START]  # cheapest first
	var far: PackedStringArray = []
	cost[START] = 0
	for known: String in _ranks:
		cost[known] = 0
		near.append(known)
	var at: int = 0
	while at < near.size() or not far.is_empty():
		if at >= near.size():
			near = far
			far = []
			at = 0
		var here: String = near[at]
		at += 1
		if here == id:
			break
		for next: String in _by_id[here].links:
			var free: bool = _by_id[next].sleeps
			var price: int = cost[here] + (0 if free else 1)
			if price < cost.get(next, 100000):
				cost[next] = price
				before[next] = here
				if free:
					near.append(next)
				else:
					far.append(next)
	var way: PackedStringArray = []
	var step: String = id
	while before.has(step) and rank(step) == 0:
		if not _by_id[step].sleeps or step == id:
			way.append(step)
		step = before[step]
	way.reverse()
	return way


## Would everything learned still hang together without `id`?
func can_forget(id: String) -> bool:
	if _ranks.get(id, 0) == 0:
		return false
	return _ranks[id] > 1 or _held(id).size() == _ranks.size() - 1


## Takes one rank back.
func forget(id: String) -> bool:
	if not can_forget(id):
		return false
	_ranks[id] -= 1
	if _ranks[id] == 0:
		_ranks.erase(id)
	progression.refund(1)
	_apply()
	return true


## Gives every point back.
func reset() -> void:
	var back: int = spent()
	_ranks.clear()
	progression.refund(back)
	_apply()


## What of the learned is joined to the middle, going round `without`. Without one it also notes what is open.
func _held(without: String = "") -> PackedStringArray:
	var seen: Dictionary[String, bool] = {START: true}
	var queue: PackedStringArray = [START]
	var out: PackedStringArray = []
	if without == "":
		_open.clear()
	while not queue.is_empty():
		var here: String = queue[queue.size() - 1]
		queue.remove_at(queue.size() - 1)
		if _ranks.has(here):
			out.append(here)
		for next: String in _by_id[here].links:
			if without == "" and not _by_id[next].sleeps:
				_open[next] = true
			if not seen.has(next) and next != without and (_ranks.has(next) or _by_id[next].sleeps):
				seen[next] = true
				queue.append(next)
	return out


func _apply() -> void:
	var sum: Dictionary = {}
	for id: String in _ranks:
		PlayerStats.add(sum, _by_id[id].bonus, _ranks[id])
	_held()
	stats.set_bonus(&"talents", sum)
	changed.emit()


func save_state() -> Dictionary:
	return {"ring": _ranks.duplicate()}


## After Progression. Points from the tree before this one, and from talents that are
## no more or hang on nothing, come back to be spent again.
func load_state(state: Dictionary) -> void:
	_ranks.clear()
	var back: int = 0
	var saved: Dictionary = state["ring"] if state.get("ring") is Dictionary else {}
	if not state.has("ring"):
		for id: String in state:
			back += maxi(int(state[id]), 0)
	for id: String in saved:
		var t: TalentDefinition = get_talent(id)
		var had: int = maxi(int(saved[id]), 0)
		var kept: int = mini(had, t.max_rank) if t != null and not t.sleeps and id != START else 0
		if kept > 0:
			_ranks[id] = kept
		back += had - kept
	var held: PackedStringArray = _held()
	for id: String in _ranks.keys():
		if not held.has(id):
			back += _ranks[id]
			_ranks.erase(id)
	progression.refund(back)
	_apply()
