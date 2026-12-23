class_name MerchantStall
extends Node
## What the wandering merchant sells for coins: OFFERS looks a day out of those the player has not (other ones than the day
## before while there are enough). Saved as "merchant".

signal changed
signal sold(piece: CosmeticDefinition)

const OFFERS: int = 2
const COIN: String = "coin"

var wardrobe: Wardrobe
var inventory: Inventory
## Today's looks; one that was bought stays on the table as sold.
var offers: Array[String] = []
var day: int = -1
## Did he ever look at the wares?
var met: bool = false
var _journey: int = 0


func setup(p_wardrobe: Wardrobe, p_inventory: Inventory) -> void:
	wardrobe = p_wardrobe
	inventory = p_inventory
	_journey = randi() % 100000


## Lays out the wares of a day (once for each).
func open_day(today: int) -> void:
	if today == day:
		return
	day = today
	var left: Array[String] = []
	var seen_yesterday: Array[String] = []
	for piece: CosmeticDefinition in CosmeticDefinition.from("shop"):
		if not wardrobe.has(piece.id):
			(seen_yesterday if offers.has(piece.id) else left).append(piece.id)
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = hash([_journey, today])
	_shuffle(left, rng)
	_shuffle(seen_yesterday, rng)
	left.append_array(seen_yesterday)
	offers = left.slice(0, OFFERS)
	changed.emit()


static func _shuffle(list: Array[String], rng: RandomNumberGenerator) -> void:
	for i: int in range(list.size() - 1, 0, -1):
		var k: int = rng.randi_range(0, i)
		var kept: String = list[i]
		list[i] = list[k]
		list[k] = kept


func coins() -> int:
	return inventory.get_amount(COIN)


func can_buy(id: String) -> bool:
	var piece: CosmeticDefinition = CosmeticDefinition.by_id(id)
	return piece != null and piece.price() > 0 and offers.has(id) and not wardrobe.has(id) and coins() >= piece.price()


func buy(id: String) -> bool:
	if not can_buy(id):
		return false
	var piece: CosmeticDefinition = CosmeticDefinition.by_id(id)
	inventory.remove(COIN, piece.price())
	wardrobe.give(id)
	sold.emit(piece)
	changed.emit()
	return true


func save_state() -> Dictionary:
	return {"day": day, "offers": offers.duplicate(), "met": met, "journey": _journey}


func load_state(state: Dictionary) -> void:
	day = int(state.get("day", -1))
	met = bool(state.get("met", false))
	_journey = int(state.get("journey", _journey))
	offers.clear()
	for id: Variant in state.get("offers", []):
		var piece: CosmeticDefinition = CosmeticDefinition.by_id(str(id))
		if piece != null and piece.source == "shop":
			offers.append(piece.id)
	if offers.is_empty():
		day = -1
	changed.emit()
