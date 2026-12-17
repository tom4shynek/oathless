class_name EquipmentDefinition
extends Resource
## What wearing an item does: the slot it goes to, its bonus and its set.

## head | chest | hands | legs | feet | shield | amulet | ring
@export_enum("head", "chest", "legs", "feet", "shield", "amulet", "ring", "hands") var slot: String = "head"
## Some talents ask what it is made of ("none" = nothing that matters).
@export_enum("none", "cloth", "leather", "metal", "wood") var material: String = "none"
## Stats id -> amount.
@export var bonus: Dictionary = {}
@export var set_bonus: EquipmentSet
