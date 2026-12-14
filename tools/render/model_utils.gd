extends RefCounted
## Helpers for working with imported 3D models in the sprite render tools.


## Combined world-space AABB of every mesh under `node`.
static func world_aabb(node: Node) -> AABB:
	var result: AABB = AABB()
	var first: bool = true
	for child: Node in _all(node):
		var vi: VisualInstance3D = child as VisualInstance3D
		if vi == null:
			continue
		var box: AABB = vi.global_transform * vi.get_aabb()
		if first:
			result = box
			first = false
		else:
			result = result.merge(box)
	return result


static func set_cast_shadow(node: Node, mode: GeometryInstance3D.ShadowCastingSetting) -> void:
	for child: Node in _all(node):
		var gi: GeometryInstance3D = child as GeometryInstance3D
		if gi != null:
			gi.cast_shadow = mode


static func find_animation_player(node: Node) -> AnimationPlayer:
	for child: Node in _all(node):
		if child is AnimationPlayer:
			return child as AnimationPlayer
	return null


static func _all(node: Node) -> Array[Node]:
	var out: Array[Node] = [node]
	for child: Node in node.get_children():
		out.append_array(_all(child))
	return out
