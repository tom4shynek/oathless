class_name HitStop
extends Node
## Freeze-frame on impact: slows the whole game for a few real milliseconds,
## which makes hits feel heavy. Overlapping requests extend the freeze.

@export var slow_scale: float = 0.05

var _until_msec: int = 0


func freeze(duration: float) -> void:
	if duration <= 0.0:
		return
	var end: int = Time.get_ticks_msec() + int(duration * 1000.0)
	if end <= _until_msec:
		return
	_until_msec = end
	Engine.time_scale = slow_scale
	await get_tree().create_timer(duration, true, false, true).timeout
	if Time.get_ticks_msec() >= _until_msec:
		Engine.time_scale = 1.0
