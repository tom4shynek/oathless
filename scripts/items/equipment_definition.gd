class_name EquipmentDefinition
extends Resource
## What wearing an item does: the slot it goes to, its bonus and its set.

## head | chest | legs | feet | shield | amulet | ring
@export_enum("head", "chest", "legs", "feet", "shield", "amulet", "ring") var slot: String = "head"
## Stats id -> amount.
@export var bonus: Dictionary = {}
@export var set_bonus: EquipmentSet
