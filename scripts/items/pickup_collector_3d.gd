class_name PickupCollector3D
extends Node3D
## The 3D player's "magnet": ResourceDrop3Ds within `radius` fly to it and go
## into the Inventory. A drop that doesn't fit stays on the ground. The 3D
## twin of PickupCollector (distance check over the "drops_3d" group).

signal picked_up(item: ItemDefinition, amount: int)

@export var inventory: Inventory
## Metres (on the ground plane) at which drops start flying in.
@export var radius: float = 2.4
@export var stats: PlayerStats


func _physics_process(_delta: float) -> void:
	if inventory == null:
		return
	var reach: float = radius + (stats.total(Stats.REACH) if stats else 0.0)
	var me: Vector3 = global_position
	for node: Node in get_tree().get_nodes_in_group(ResourceDrop3D.GROUP):
		var drop: ResourceDrop3D = node as ResourceDrop3D
		if drop == null or not drop.can_be_collected():
			continue
		var d: Vector3 = drop.global_position - me
		if Vector2(d.x, d.z).length() <= reach and inventory.can_add(drop.item, drop.amount):
			drop.attract(self)


## Called by a drop when it arrives. False = no room any more: it stays in the world.
func collect(drop: ResourceDrop3D) -> bool:
	if inventory == null or not inventory.can_add(drop.item, drop.amount):
		return false
	var amount: int = drop.amount
	if stats != null and drop.item.id == "coin":
		amount = PlayerStats.whole(amount * stats.scale(Stats.COINS))
	inventory.add(drop.item, amount)
	picked_up.emit(drop.item, amount)
	return true
