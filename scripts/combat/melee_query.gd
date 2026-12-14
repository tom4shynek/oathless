class_name MeleeQuery
extends RefCounted
## Finds hurtboxes inside a melee swing: everything overlapping a circle of
## `reach` around `origin` whose centre lies within ±arc/2 of `facing`.
## Pure physics query, so it is deterministic and easy to test.

## Targets this close are hit whatever the angle (they overlap the attacker).
const POINT_BLANK: float = 36.0


static func find_targets(space: PhysicsDirectSpaceState2D, origin: Vector2, facing: Vector2, reach: float,
		arc_degrees: float, mask: int) -> Array[Hurtbox]:
	var shape: CircleShape2D = CircleShape2D.new()
	shape.radius = reach
	var params: PhysicsShapeQueryParameters2D = PhysicsShapeQueryParameters2D.new()
	params.shape = shape
	params.transform = Transform2D(0.0, origin)
	params.collision_mask = mask
	params.collide_with_areas = true
	params.collide_with_bodies = false
	var half_arc: float = deg_to_rad(arc_degrees) * 0.5
	var found: Array[Hurtbox] = []
	for result: Dictionary in space.intersect_shape(params, 32):
		var hurtbox: Hurtbox = result["collider"] as Hurtbox
		if hurtbox == null or found.has(hurtbox):
			continue
		var to_target: Vector2 = hurtbox.global_position - origin
		if to_target.length() > POINT_BLANK and absf(facing.angle_to(to_target)) > half_arc:
			continue
		found.append(hurtbox)
	return found
