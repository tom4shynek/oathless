class_name ResourceStorage
extends Node
## The player's central store of collected resources: item id -> amount.
## Deliberately simple (no slots yet); the future slot inventory and crafting
## build on the same add / remove / get_amount API and signals.

## A resource was added (GDD §11.5: item_added).
signal item_added(item: ItemDefinition, amount: int, total: int)
signal item_removed(item_id: String, amount: int, total: int)
## Any change of one item's total.
signal changed(item_id: String, total: int)

var _amounts: Dictionary = {}
var _items: Dictionary = {}


func add(item: ItemDefinition, amount: int = 1) -> void:
	if item == null or amount <= 0:
		return
	_items[item.id] = item
	var total: int = get_amount(item.id) + amount
	_amounts[item.id] = total
	item_added.emit(item, amount, total)
	changed.emit(item.id, total)


## Takes `amount` away if there is enough. Returns false (and changes nothing) otherwise.
func remove(item_id: String, amount: int = 1) -> bool:
	if amount <= 0 or get_amount(item_id) < amount:
		return false
	var total: int = get_amount(item_id) - amount
	_amounts[item_id] = total
	item_removed.emit(item_id, amount, total)
	changed.emit(item_id, total)
	return true


func get_amount(item_id: String) -> int:
	return _amounts.get(item_id, 0)


func has(item_id: String, amount: int = 1) -> bool:
	return get_amount(item_id) >= amount


## Definition of an item that has been stored at least once (for icons/names).
func get_item(item_id: String) -> ItemDefinition:
	return _items.get(item_id, null)
