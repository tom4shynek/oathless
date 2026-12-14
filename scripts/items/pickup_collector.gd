class_name PickupCollector
extends Area2D
## The player's "magnet": drops inside its radius fly to it and go into the
## Inventory. A drop that doesn't fit is left on the ground. Looks only at
## layer 7 (pickups).

signal picked_up(item: ItemDefinition, amount: int)

@export var inventory: Inventory


func _physics_process(_delta: float) -> void:
	if inventory == null:
		return
	for area: Area2D in get_overlapping_areas():
		var drop: ResourceDrop = area as ResourceDrop
		if drop != null and drop.can_be_collected() and inventory.can_add(drop.item, drop.amount):
			drop.attract(self)


## Called by a ResourceDrop when it reaches the collector. False = no room
## any more (filled up while it was flying): the drop stays in the world.
func collect(drop: ResourceDrop) -> bool:
	if inventory == null or not inventory.can_add(drop.item, drop.amount):
		return false
	inventory.add(drop.item, drop.amount)
	picked_up.emit(drop.item, drop.amount)
	return true
