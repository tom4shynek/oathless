class_name SkillBelt
extends Node
## The three skills the player carries (Q, right mouse button, R) out of those he has
## learned, and the rest each needs after use. Skills rest by themselves, not
## their places: moving one to another key does not make it ready.

signal changed
signal used(id: String)
## One he carries has rested.
signal ready_again(id: String)
## It can't be done now; `why` is for the player's eyes ("" = it still rests).
signal refused(slot: int, why: String)

const SLOTS: int = 3
## A press waits this long for its turn (s) – over a roll or another skill.
const PATIENCE: float = 0.45

var player: Player3D
var caster: SkillCaster
var slots: PackedStringArray = ["", "", ""]
var _rest: Dictionary[String, float] = {}
var _known: PackedStringArray = []
var _wish: int = -1
var _wish_left: float = 0.0


func setup(p_player: Player3D) -> void:
	player = p_player
	caster = SkillCaster.new()
	caster.name = "Caster"
	add_child(caster)
	caster.setup(player)
	caster.broken.connect(_on_broken)
	player.talents.changed.connect(_on_talents_changed)


func _physics_process(delta: float) -> void:
	for id: String in _rest.keys():
		_rest[id] -= delta
		if _rest[id] <= 0.0:
			_rest.erase(id)
			if slots.has(id):
				ready_again.emit(id)
	if player.input_provider == null:
		return
	for i: int in SLOTS:
		if player.input_provider.consume_action(InputProvider.skill_action(i)):
			ask(i)
	_wish_left -= delta
	if _wish >= 0 and not _busy():
		use(_wish)
		_wish = -1
	elif _wish_left <= 0.0:
		_wish = -1


## Wants the skill at `slot` as soon as it can be.
func ask(slot: int) -> void:
	if slots[slot] != "":
		_wish = slot
		_wish_left = PATIENCE


func _busy() -> bool:
	return player.is_rolling() or caster.is_casting()


func use(slot: int) -> bool:
	var skill: SkillDefinition = SkillDefinition.of(slots[slot])
	if skill == null or player.is_dead() or _busy():
		return false
	if _rest.has(skill.id):
		refused.emit(slot, "")
		return false
	var why: String = caster.cast(skill)
	if why != "":
		if not player.mana.has(skill.mana):
			player.mana.short.emit()
		refused.emit(slot, why)
		return false
	player.mana.spend(skill.mana)
	_rest[skill.id] = skill.rest
	used.emit(skill.id)
	return true


## Nothing came of it: neither its rest nor its mana is lost.
func _on_broken(id: String) -> void:
	if _rest.erase(id):
		player.mana.give(SkillDefinition.of(id).mana)


## Seconds until it can be used again, 0 = ready.
func rest_left(id: String) -> float:
	return _rest.get(id, 0.0)


## Puts a learned skill on a key; what was there goes where this one was ("" = empties it).
func put(slot: int, id: String) -> void:
	if id != "" and not _is_known(id):
		return
	var before: int = slots.find(id) if id != "" else -1
	if before >= 0:
		slots[before] = slots[slot]
	slots[slot] = id
	changed.emit()


func _is_known(id: String) -> bool:
	return player.talents.rank(id) > 0 and SkillDefinition.of(id) != null


## A newly learned skill takes the first free place, a forgotten one leaves.
func _on_talents_changed() -> void:
	var now: PackedStringArray = []
	for t: TalentDefinition in player.talents.talents:
		if t.kind == TalentDefinition.Kind.SKILL and _is_known(t.id):
			now.append(t.id)
	if now == _known:
		return
	for i: int in SLOTS:
		if not now.has(slots[i]):
			slots[i] = ""
	for id: String in now:
		if not _known.has(id) and not slots.has(id) and slots.has(""):
			slots[slots.find("")] = id
	_known = now
	changed.emit()


func forget_rest() -> void:
	_rest.clear()


func save_state() -> Dictionary:
	return {"slots": Array(slots)}


## After the talents.
func load_state(state: Dictionary) -> void:
	var saved: Variant = state.get("slots")
	if not saved is Array:
		return
	for i: int in SLOTS:
		var id: String = str(saved[i]) if i < (saved as Array).size() else ""
		slots[i] = id if id != "" and _is_known(id) and slots.find(id) not in range(i) else ""
	changed.emit()
