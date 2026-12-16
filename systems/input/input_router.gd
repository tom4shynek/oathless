class_name InputRouter
extends InputProvider
## Merges every child InputProvider into one intent stream for the local player.
##
## Movement: the strongest active source wins, so keyboard and a touch
## joystick can coexist without adding up. Zoom: all sources are summed.
## To add mobile controls, add a VirtualJoystickInputProvider as a child.


func get_move_vector() -> Vector2:
	var best: Vector2 = Vector2.ZERO
	if not enabled:
		return best
	for provider: InputProvider in _providers():
		if not provider.enabled:
			continue
		var move: Vector2 = provider.get_move_vector()
		if move.length_squared() > best.length_squared():
			best = move
	return best.limit_length(1.0)


func consume_zoom_delta() -> float:
	var total: float = 0.0
	# Always drain every child so stale steps never pile up while disabled.
	for provider: InputProvider in _providers():
		total += provider.consume_zoom_delta()
	return total if enabled else 0.0


func consume_action(action: StringName) -> bool:
	var pressed: bool = false
	# Drain every child (no early exit) so a press never lingers in another source.
	for provider: InputProvider in _providers():
		if provider.consume_action(action):
			pressed = true
	return pressed and enabled


func is_action_held(action: StringName) -> bool:
	return enabled and _providers().any(func(p: InputProvider) -> bool: return p.is_action_held(action))


func _providers() -> Array[InputProvider]:
	var result: Array[InputProvider] = []
	for child: Node in get_children():
		if child is InputProvider:
			result.append(child as InputProvider)
	return result
