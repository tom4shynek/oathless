class_name EquipmentSet
extends Resource
## An armour set: wearing all its pieces gives one more bonus.

@export var id: String = ""
@export var display_name: String = ""
@export var pieces: PackedStringArray = []
## Stats id -> amount.
@export var bonus: Dictionary = {}
