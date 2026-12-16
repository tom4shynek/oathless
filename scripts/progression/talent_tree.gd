class_name TalentTree
extends Node
## Which talents the player has learned. Reads all TalentDefinitions from
## data/talents, checks what may be learned, pays with Progression's points and
## hands the sum of bonuses to PlayerStats.

signal changed

const FOLDER: String = "res://data/talents"
const BRANCHES: PackedStringArray = ["warrior", "ranger", "survivor"]
## Points a branch must hold before each row opens.
const TIER_POINTS: PackedInt32Array = [0, 3, 6, 9, 12]

@export var progression: Progression
@export var stats: PlayerStats

var talents: Array[TalentDefinition] = []
var _ranks: Dictionary[String, int] = {}


func _init() -> void:
	for file: String in ResourceLoader.list_directory(FOLDER):
		var t: TalentDefinition = load(FOLDER.path_join(file)) as TalentDefinition
		if t != null:
			talents.append(t)
	talents.sort_custom(func(a: TalentDefinition, b: TalentDefinition) -> bool:
		return a.tier * 3 + a.column < b.tier * 3 + b.column)


func get_talent(id: String) -> TalentDefinition:
	for t: TalentDefinition in talents:
		if t.id == id:
			return t
	return null


func in_branch(branch: String) -> Array[TalentDefinition]:
	return talents.filter(func(t: TalentDefinition) -> bool: return t.branch == branch)


func rank(id: String) -> int:
	return _ranks.get(id, 0)


func is_full(t: TalentDefinition) -> bool:
	return rank(t.id) >= t.max_rank


func spent(branch: String = "") -> int:
	var sum: int = 0
	for t: TalentDefinition in talents:
		if branch == "" or t.branch == branch:
			sum += rank(t.id)
	return sum


## Why the next rank can't be learned, "" = it can (points aside).
func locked_by(t: TalentDefinition) -> String:
	var missing: int = TIER_POINTS[t.tier] - spent(t.branch)
	if missing > 0:
		return "Needs %d more %s in %s" % [missing, "point" if missing == 1 else "points", t.branch.capitalize()]
	var before: TalentDefinition = get_talent(t.requires) if t.requires != "" else null
	if before != null and not is_full(before):
		return "Needs %s %d/%d" % [before.display_name, before.max_rank, before.max_rank]
	return ""


func can_learn(t: TalentDefinition) -> bool:
	return t != null and not is_full(t) and locked_by(t) == "" and progression.points > 0


func learn(id: String) -> bool:
	var t: TalentDefinition = get_talent(id)
	if not can_learn(t) or not progression.spend():
		return false
	_ranks[id] = rank(id) + 1
	_apply()
	return true


## Gives every point back.
func reset() -> void:
	var back: int = spent()
	_ranks.clear()
	progression.refund(back)
	_apply()


func _apply() -> void:
	var sum: Dictionary = {}
	for t: TalentDefinition in talents:
		if rank(t.id) > 0:
			PlayerStats.add(sum, t.bonus, rank(t.id))
	stats.set_bonus(&"talents", sum)
	changed.emit()


func save_state() -> Dictionary:
	return _ranks.duplicate()


## After Progression. Points in a talent that is no more come back to be spent again.
func load_state(state: Dictionary) -> void:
	_ranks.clear()
	var back: int = 0
	for id: String in state:
		var t: TalentDefinition = get_talent(id)
		var had: int = maxi(int(state[id]), 0)
		var kept: int = mini(had, t.max_rank) if t != null else 0
		if kept > 0:
			_ranks[id] = kept
		back += had - kept
	progression.refund(back)
	_apply()
