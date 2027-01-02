class_name WorldClock
extends Node
## The time of day: a long day, dusk, a short night, dawn, round and round. Darkens the world through
## `BlightAir.night` and says when night falls and the day breaks. Saved as "clock".
## --night (command line) = starts at dusk, for trying out what happens at night.

signal nightfall()
signal daybreak()
## Another day has begun (counted from 0).
signal new_day(day: int)

## Minutes of a whole day and night.
const DAY_MINUTES: float = 32.0
## Parts of the day (0 .. 1): dusk begins, night is full, dawn begins, day is full again.
const DUSK: float = 0.69
const DEEP: float = 0.75
const DAWN: float = 0.92
const MORNING: float = 0.98
## Seconds of a dawn that is called for (`break_day`).
const CALLED_DAWN: float = 40.0

var world: ForestWorld
## 0 .. 1 through the day; a new journey starts in the morning.
var time: float = 0.05
var running: bool = true
var day: int = 0
var _was_night: bool = false
var _dawning: bool = false  # the day was called for and is on its way


func setup(p_world: ForestWorld) -> void:
	world = p_world
	if OS.get_cmdline_user_args().has("--night"):
		time = DUSK - 0.01
	_apply()


func _process(delta: float) -> void:
	if not running:
		return
	var next: float = time + delta / (DAY_MINUTES * 60.0)
	if _dawning:
		next = time + delta * (MORNING - DAWN) / CALLED_DAWN
		_dawning = next < MORNING
	time = fmod(next, 1.0)
	if next >= 1.0:
		day += 1
		new_day.emit(day)
	_apply()


## How dark it is now: 0 by day, 1 at full night.
func darkness() -> float:
	if time < DUSK or time >= MORNING:
		return 0.0
	if time < DEEP:
		return smoothstep(DUSK, DEEP, time)
	if time < DAWN:
		return 1.0
	return 1.0 - smoothstep(DAWN, MORNING, time)


func is_night() -> bool:
	return darkness() > 0.5


## Goes on to the next full night (waiting by a fire).
func skip_to_night() -> void:
	if time >= DAWN:  # tonight is over: the next one
		day += 1
		new_day.emit(day)
	time = DEEP
	_apply()


## The night is over: the day breaks from now on, smoothly and sooner than by itself. By day nothing happens.
func break_day() -> void:
	if time < DUSK or time >= MORNING:
		return
	if time < DEEP:  # still falling: from the same twilight back to the light
		time = lerpf(MORNING, DAWN, inverse_lerp(DUSK, DEEP, time))
	time = maxf(time, DAWN)
	_dawning = true
	_apply()


func _apply() -> void:
	if world != null and world.air != null:
		world.air.night = darkness()
	var now: bool = is_night()
	if now != _was_night:
		_was_night = now
		if now:
			nightfall.emit()
		else:
			daybreak.emit()


func save_state() -> Dictionary:
	return {"time": time, "day": day}


func load_state(data: Dictionary) -> void:
	time = clampf(float(data.get("time", time)), 0.0, 1.0)
	day = maxi(int(data.get("day", 0)), 0)
	_dawning = false
	_apply()
