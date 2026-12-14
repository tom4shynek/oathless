class_name DropSpawner
extends RefCounted
## Turns "N of item X came out of something at P" into ResourceDrops lying
## around P. Kept apart from what produced them (trees, rocks, later enemies
## and chests all use this).

const DROP_SCENE: PackedScene = preload("res://scenes/items/resource_drop.tscn")


## One drop per unit, spread in a ring around `origin` (pushed a little
## towards `bias`, e.g. the direction a tree fell). Returns the drops.
static func scatter(parent: Node, item: ItemDefinition, amount: int, origin: Vector2,
		bias: Vector2 = Vector2.ZERO, rng: RandomNumberGenerator = null) -> Array[ResourceDrop]:
	var drops: Array[ResourceDrop] = []
	if item == null or amount <= 0 or parent == null:
		return drops
	if rng == null:
		rng = RandomNumberGenerator.new()
		rng.randomize()
	var start_angle: float = rng.randf() * TAU
	for i: int in amount:
		var angle: float = start_angle + TAU * float(i) / float(amount) + rng.randf_range(-0.4, 0.4)
		var dist: float = rng.randf_range(32.0, 68.0)
		var target: Vector2 = origin + bias * 36.0 + Vector2(cos(angle) * dist, sin(angle) * dist * 0.7)
		var drop: ResourceDrop = DROP_SCENE.instantiate() as ResourceDrop
		drop.item = item
		drop.amount = 1
		parent.add_child(drop)
		drop.launch(origin + Vector2(0.0, -6.0), target)
		drops.append(drop)
	return drops
