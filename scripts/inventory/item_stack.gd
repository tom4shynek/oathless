class_name ItemStack
extends RefCounted
## What one inventory slot holds: an item and how many of it.

var item: ItemDefinition
var amount: int = 0


func _init(p_item: ItemDefinition = null, p_amount: int = 0) -> void:
	item = p_item
	amount = p_amount


func space_left() -> int:
	return maxi(item.max_stack - amount, 0)
