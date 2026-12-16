class_name StatusIcons
extends Label
## Under the health bar: what ails the player (poisoned, webbed or rooted).

var _status: StatusEffects


func setup(status: StatusEffects) -> void:
	_status = status
	UiStyle.title(self, 20)
	status.changed.connect(_refresh)
	_refresh()


func _refresh() -> void:
	var lines: PackedStringArray = []
	if _status.poison_left > 0:
		lines.append("Poisoned")
	if _status.slow_left > 0.0:
		lines.append("Held fast" if _status.speed_scale() < 0.05 else "Slowed")
	text = "   ".join(lines)
	modulate = Color(0.66, 0.95, 0.35) if _status.poison_left > 0 else Color(0.88, 0.86, 0.95)
