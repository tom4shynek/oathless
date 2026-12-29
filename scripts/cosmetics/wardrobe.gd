class_name Wardrobe
extends Node
## The looks the player owns, kept apart from the backpack, and which of them he wears. Looks only: no bonus ever comes from
## here. A weapon's look lies over any real weapon of its kinds, one for each kind; a shield's over the real shield.
## Saved as "wardrobe". Who gives them: CosmeticFinds and Merchant3D; who shows them: CosmeticLook through Equipment.

## A look came to him (not told while an old journey is being caught up with).
signal gained(piece: CosmeticDefinition)
signal changed

## look id -> true
var owned: Dictionary[String, bool] = {}
## place ("head", "back" ..., "companion") or weapon kind ("kind:sword") -> look id
var worn: Dictionary[String, String] = {}
## Came since he last looked into the wardrobe.
var fresh: Dictionary[String, bool] = {}
## Foes felled whose looks he can earn: enemy id -> how many; counted = the journey has kept them from the start.
var felled: Dictionary[String, int] = {}
var counted: bool = false
var quiet: bool = false


func has(id: String) -> bool:
	return owned.has(id)


## False when he has it already (nothing is ever given twice).
func give(id: String) -> bool:
	var piece: CosmeticDefinition = CosmeticDefinition.by_id(id)
	if piece == null or owned.has(id):
		return false
	owned[id] = true
	fresh[id] = true
	if not quiet:
		gained.emit(piece)
	for friend: CosmeticDefinition in CosmeticDefinition.from("pieces", id):  # the last of its pieces calls a companion
		if Array(friend.of).all(has):
			give(friend.id)
	changed.emit()
	return true


## How many of the foes that bring this look have fallen.
func felled_for(piece: CosmeticDefinition) -> int:
	var sum: int = 0
	for id: String in piece.of:
		sum += felled.get(id, 0)
	return sum


## (owned, all) of one place, or of everything.
func totals(place: String = "") -> Vector2i:
	var t: Vector2i = Vector2i.ZERO
	for c: CosmeticDefinition in CosmeticDefinition.load_all().values():
		if place == "" or c.place() == place:
			t += Vector2i(1 if has(c.id) else 0, 1)
	return t


# ---------------------------------------------------------------- wearing

## Where it is worn: its place, or each kind of weapon it lies over.
static func keys_of(piece: CosmeticDefinition) -> PackedStringArray:
	if piece.kinds.is_empty():
		return PackedStringArray([piece.place()])
	var out: PackedStringArray = []
	for k: String in piece.kinds:
		out.append("kind:" + k)
	return out


func wears(id: String) -> bool:
	return worn.values().has(id)


func wear(id: String) -> bool:
	var piece: CosmeticDefinition = CosmeticDefinition.by_id(id)
	if piece == null or not has(id):
		return false
	for key: String in keys_of(piece):
		worn[key] = id
	fresh.erase(id)
	changed.emit()
	return true


func take_off(id: String) -> void:
	for key: String in worn.keys():
		if worn[key] == id:
			worn.erase(key)
	changed.emit()


func worn_at(key: String) -> CosmeticDefinition:
	return CosmeticDefinition.by_id(worn.get(key, ""))


## The look that lies over this weapon (null = it looks as it is).
func look_of(weapon: WeaponDefinition) -> CosmeticDefinition:
	return worn_at("kind:" + weapon.kind) if weapon != null else null


## What he has on his body: the outfit, head, shoulders, back.
func on_body() -> Array[CosmeticDefinition]:
	var out: Array[CosmeticDefinition] = []
	for place: String in ["body", "head", "shoulders", "back"]:
		if worn_at(place) != null:
			out.append(worn_at(place))
	return out


func seen(id: String) -> void:
	if fresh.erase(id):
		changed.emit()


# ---------------------------------------------------------------- saving

func save_state() -> Dictionary:
	return {"owned": owned.keys(), "worn": worn.duplicate(), "fresh": fresh.keys(), "felled": felled.duplicate()}


func load_state(state: Dictionary) -> void:
	owned.clear()
	worn.clear()
	fresh.clear()
	felled.clear()
	counted = state.has("felled")
	for id: Variant in state.get("felled", {}):
		felled[str(id)] = int(state["felled"][id])
	for id: Variant in state.get("owned", []):
		if CosmeticDefinition.by_id(str(id)) != null:
			owned[str(id)] = true
	for id: Variant in state.get("fresh", []):
		if owned.has(str(id)):
			fresh[str(id)] = true
	var was: Dictionary = state.get("worn", {})
	for key: Variant in was:
		var piece: CosmeticDefinition = CosmeticDefinition.by_id(str(was[key]))
		if piece != null and owned.has(piece.id) and keys_of(piece).has(str(key)):
			worn[str(key)] = piece.id
	changed.emit()
