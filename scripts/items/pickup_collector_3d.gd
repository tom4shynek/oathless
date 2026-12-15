class_name PickupCollector3D
extends Node3D
## The 3D player's "magnet": ResourceDrop3Ds within `radius` fly to it and go
## into the Inventory. A drop that doesn't fit stays on the ground. The 3D
## twin of PickupCollector (distance check over the "drops_3d" group).

signal picked_up(item: ItemDefinition, amount: int)

@export var inventory: Inventory
## Metres (on the ground plane) at which drops start flying in.
@export var radius: float = 2.4


func _physics_process(_delta: float) -> void:
	if inventory == null:
		return
	var me: Vector3 = global_position
	for node: Node in get_tree().get_nodes_in_group(ResourceDrop3D.GROUP):
		var drop: ResourceDrop3D = node as ResourceDrop3D
		if drop == null or not drop.can_be_collected():
			continue
		var d: Vector3 = drop.global_position - me
		if Vector2(d.x, d.z).length() <= radius and inventory.can_add(drop.item, drop.amount):
			drop.attract(self)


## Called by a drop when it arrives. False = no room any more: it stays in the world.
func collect(drop: ResourceDrop3D) -> bool:
	if inventory == null or not inventory.can_add(drop.item, drop.amount):
		return false
	inventory.add(drop.item, drop.amount)
	picked_up.emit(drop.item, drop.amount)
	return true
