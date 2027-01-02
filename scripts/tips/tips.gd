class_name Tips
extends Node
## Which tip card is on the screen: each once in a journey, one at a time, when what it is about comes up (`calls`), and gone
## as soon as the player has done it (`know()`, or `knows` finds it out). Who has done it already never sees it.
## Never over a great announcement, a window or a talk (`busy`), nor in a fight (`fighting`) unless it is about fighting.
## What the game asks of it is wired in TipWatch, the card is TipCard, all that were shown stay in the journal (JournalTips).

signal changed

## Seconds between two cards, and how long a card stays once it was done (with its seal).
const GAP: float = 1.5
const DONE: float = 1.4
const TICK: float = 0.4

## tip id -> func() -> bool: is it the moment for it?
var calls: Dictionary[String, Callable] = {}
## tip id -> func() -> bool: does he know it anyway?
var knows: Dictionary[String, Callable] = {}
var busy: Callable = func() -> bool: return false
var fighting: Callable = func() -> bool: return false
## Those that are over: shown, or not needed. The journal has them.
var over: Array[String] = []
var now: TipDefinition
## The one on the screen was done just now.
var well: bool = false
var _left: float = 0.0
var _gap: float = GAP
var _tick: float = 0.0


func _process(delta: float) -> void:
	step(delta)


func step(delta: float) -> void:
	_tick -= delta
	if _tick <= 0.0:
		_tick = TICK
		for t: TipDefinition in TipDefinition.load_all():
			if not over.has(t.id) and knows.has(t.id) and knows[t.id].call():
				know(t.id)
		if GameSettings.on(&"tips") and not busy.call():
			if now == null and _gap <= 0.0:
				_next(true)
				if now == null:
					_next()
			elif now != null and not now.pressing and not well:
				_next(true)  # it takes the place of this one, which comes again later
	if now == null:
		_gap -= delta
	elif well or is_seen():
		_left -= delta
		if _left <= 0.0:
			_end()


## Is the card to be seen right now, or does it stand back for a while?
func is_seen() -> bool:
	return now != null and GameSettings.on(&"tips") and not busy.call() and (now.in_fight or not fighting.call())


## He has done what tip `id` is about.
func know(id: String) -> void:
	if now != null and now.id == id:
		if not well:
			well = true
			_left = DONE
			changed.emit()
	elif not over.has(id):
		over.append(id)
		changed.emit()


func _next(pressing: bool = false) -> void:
	var fight: bool = fighting.call()
	for t: TipDefinition in TipDefinition.load_all():
		if not over.has(t.id) and (t.in_fight or not fight) and (t.pressing or not pressing) and calls.has(t.id) and calls[t.id].call():
			now = t
			well = false
			_left = t.stay
			changed.emit()
			return


func _end() -> void:
	over.append(now.id)
	now = null
	well = false
	_gap = GAP
	changed.emit()


## Those the journal shows.
func told() -> Array[TipDefinition]:
	return TipDefinition.load_all().filter(func(t: TipDefinition) -> bool: return over.has(t.id) or t == now)


func save_state() -> Dictionary:
	return {"over": over.duplicate()}


func load_state(state: Dictionary) -> void:
	over.clear()
	now = null
	for id: Variant in state.get("over", []):
		if TipDefinition.by_id(str(id)) != null and not over.has(str(id)):
			over.append(str(id))
	changed.emit()
