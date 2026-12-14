class_name HitStop
extends Node
## Freeze-frame on impact: slows the whole game for a few real milliseconds,
## which makes hits feel heavy. Overlapping requests extend the freeze.
##
## Safety: the game speed is always restored by the latest request, and a
## watchdog resets it if anything ever leaves it slowed for too long.

@export var slow_scale: float = 0.05
## Longest a freeze may last, real seconds (watchdog).
@export var max_freeze: float = 0.25

var _request: int = 0
var _frozen_since_msec: int = -1


func freeze(duration: float) -> void:
	if duration <= 0.0:
		return
	_request += 1
	var my_request: int = _request
	if _frozen_since_msec < 0:
		_frozen_since_msec = Time.get_ticks_msec()
	Engine.time_scale = slow_scale
	# ignore_time_scale = true: the timer runs in real time while slowed.
	await get_tree().create_timer(minf(duration, max_freeze), true, false, true).timeout
	if my_request == _request:  # no newer freeze started meanwhile
		_release()


func is_frozen() -> bool:
	return _frozen_since_msec >= 0


func _process(_delta: float) -> void:
	if _frozen_since_msec >= 0 and Time.get_ticks_msec() - _frozen_since_msec > int(max_freeze * 1000.0) + 100:
		_release()


func _exit_tree() -> void:
	_release()


func _release() -> void:
	Engine.time_scale = 1.0
	_frozen_since_msec = -1
