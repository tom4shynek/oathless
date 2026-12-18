class_name ItemStack
extends RefCounted
## What one inventory slot holds: an item and how many of it.

var item: ItemDefinition
var amount: int = 0
## How far the White Stag's stones raised this weapon (0 = not at all, up to ItemDefinition.MAX_ENCHANT). Only weapons, which never stack, have it.
var enchant: int = 0


func _init(p_item: ItemDefinition = null, p_amount: int = 0, p_enchant: int = 0) -> void:
	item = p_item
	amount = p_amount
	enchant = p_enchant


func space_left() -> int:
	return maxi(item.max_stack - amount, 0)
