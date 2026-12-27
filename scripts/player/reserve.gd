class_name Reserve
extends RefCounted
## Something the hero spends and that comes back by itself: mana for spells, stamina for dodge rolls.

signal changed
## He wanted more than there is.
signal short

## From nothing to full (s), and how long after spending it starts to come back (s).
var fill_time: float = 25.0
var delay: float = 0.0
var most: float = 100.0
var current: float = 100.0
var _wait: float = 0.0


func _init(p_most: float, p_fill_time: float, p_delay: float) -> void:
	most = p_most
	current = p_most
	fill_time = p_fill_time
	delay = p_delay


func has(amount: float) -> bool:
	return current >= amount - 0.001


## Spends it if there is enough; if not, nothing is taken.
func spend(amount: float) -> bool:
	if not has(amount):
		short.emit()
		return false
	if amount > 0.0:
		current = maxf(0.0, current - amount)
		_wait = delay
		changed.emit()
	return true


func give(amount: float) -> void:
	current = minf(most, current + amount)
	changed.emit()


func refill() -> void:
	_wait = 0.0
	give(most)


## A higher most brings the difference with it.
func set_most(value: float) -> void:
	if is_equal_approx(value, most):
		return
	current = clampf(current + maxf(0.0, value - most), 0.0, value)
	most = value
	changed.emit()


func share() -> float:
	return clampf(current / maxf(most, 1.0), 0.0, 1.0)


func tick(delta: float) -> void:
	_wait -= delta
	if _wait <= 0.0 and current < most:
		give(most / fill_time * delta)
