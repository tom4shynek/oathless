class_name MeleeQuery
extends RefCounted
## Finds what a melee swing hits. Anything with `receive_hit(hit: HitInfo) -> bool`
## can be a target (the shared damage interface):
## - Hurtbox areas (enemies, the player): overlapping a circle of `reach`
##   around `origin`, centre within ±arc/2 of `facing`.
## - Bodies whose owner implements receive_hit (harvestable props): overlapping
##   a circle in front of the swing. Props are big, so their centre is a poor
##   angle reference; "touches the space in front of me" works for any size.
## Each receiver is returned once, so one swing never hits a target twice.

## Targets this close are hit whatever the angle (they overlap the attacker).
const POINT_BLANK: float = 36.0


static func find_targets(space: PhysicsDirectSpaceState2D, origin: Vector2, facing: Vector2, reach: float,
		arc_degrees: float, mask: int) -> Array[Node]:
	var found: Array[Node] = []
	var half_arc: float = deg_to_rad(arc_degrees) * 0.5
	for result: Dictionary in _query(space, origin, reach, mask, true, false):
		var hurtbox: Hurtbox = result["collider"] as Hurtbox
		if hurtbox == null or found.has(hurtbox):
			continue
		var to_target: Vector2 = hurtbox.global_position - origin
		if to_target.length() > POINT_BLANK and absf(facing.angle_to(to_target)) > half_arc:
			continue
		found.append(hurtbox)
	var front: Vector2 = origin + facing.normalized() * reach * 0.5
	for result: Dictionary in _query(space, front, reach * 0.55, mask, false, true):
		var receiver: Node = _receiver_of(result["collider"] as Node)
		if receiver != null and not found.has(receiver):
			found.append(receiver)
	return found


static func _query(space: PhysicsDirectSpaceState2D, center: Vector2, radius: float, mask: int,
		areas: bool, bodies: bool) -> Array[Dictionary]:
	var shape: CircleShape2D = CircleShape2D.new()
	shape.radius = radius
	var params: PhysicsShapeQueryParameters2D = PhysicsShapeQueryParameters2D.new()
	params.shape = shape
	params.transform = Transform2D(0.0, center)
	params.collision_mask = mask
	params.collide_with_areas = areas
	params.collide_with_bodies = bodies
	return space.intersect_shape(params, 32)


## The node that handles hits for a collider: itself or its parent (a Prop's Body).
static func _receiver_of(collider: Node) -> Node:
	if collider == null:
		return null
	if collider.has_method("receive_hit"):
		return collider
	var parent: Node = collider.get_parent()
	if parent != null and parent.has_method("receive_hit"):
		return parent
	return null
