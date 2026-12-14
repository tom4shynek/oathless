class_name PickupCollector
extends Area2D
## The player's "magnet": drops inside its radius fly to it and are put into
## the ResourceStorage. Looks only at layer 7 (pickups).

signal picked_up(item: ItemDefinition, amount: int)

@export var storage: ResourceStorage


func _physics_process(_delta: float) -> void:
	for area: Area2D in get_overlapping_areas():
		var drop: ResourceDrop = area as ResourceDrop
		if drop != null and drop.can_be_collected():
			drop.attract(self)


## Called by a ResourceDrop when it reaches the collector.
func collect(drop: ResourceDrop) -> void:
	if storage != null:
		storage.add(drop.item, drop.amount)
	picked_up.emit(drop.item, drop.amount)
