class_name ControlsHint
extends VBoxContainer
## The controls at the bottom left, on key badges: shown for the first while,
## then out of the way; H brings them back.

const ACTION: StringName = &"toggle_help"
# Untyped on purpose: a typed const collection of [] literals holds plain Arrays where it promises Packed ones (crashes exports).
const ROWS: Array = [["run", "Run"], [InputProvider.DODGE, "Dodge roll"], [InputProvider.ATTACK, "Attack, cast, chop (hold)"], ["skills", "Your three skills"], ["1 – 0", "Action bar"], [InputProvider.INTERACT, "Pick up, open, craft, talk"],
	[&"toggle_backpack", "Character and backpack"], [&"toggle_crafting", "Crafting"], [&"toggle_talents", "Talents"], [&"toggle_map", "Map"], ["Wheel", "Zoom"], ["Esc", "Pause"], [ACTION, "Show or hide this"]]
const FIRST: float = 22.0

var _left: float = FIRST


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_theme_constant_override("separation", 4)
	alignment = BoxContainer.ALIGNMENT_END
	var key: Array[Key] = [KEY_H]
	InputProvider.ensure_action(ACTION, key)
	for row: Array in ROWS:
		var line: Control = Control.new()
		line.custom_minimum_size = Vector2(300, 26)
		line.mouse_filter = Control.MOUSE_FILTER_IGNORE
		line.draw.connect(func() -> void:
			if row[0] == "skills":
				for i: int in InputProvider.SKILL_SLOTS:
					UiStyle.draw_action(line, Vector2(11 + 23 * i, 13), InputProvider.skill_action(i), 10.5)
			elif row[0] == "run":
				UiStyle.draw_key(line, Vector2(34, 13), "".join([&"move_up", &"move_left", &"move_down", &"move_right"].map(func(a: StringName) -> String: return GameSettings.key_name(GameSettings.key_of(a)))), 11.0)
			elif row[0] is StringName:
				UiStyle.draw_action(line, Vector2(34, 13), row[0], 11.0)
			else:
				UiStyle.draw_key(line, Vector2(34, 13), row[0], 11.0)
			line.draw_string_outline(MapView.map_font(), Vector2(76, 19), row[1], HORIZONTAL_ALIGNMENT_LEFT, -1, 18, 5, Color(0, 0, 0, 0.8))
			line.draw_string(MapView.map_font(), Vector2(76, 19), row[1], HORIZONTAL_ALIGNMENT_LEFT, -1, 18, UiStyle.CAPTION))
		add_child(line)


func _process(delta: float) -> void:
	_left = maxf(_left - delta, 0.0)
	for line: CanvasItem in get_children():
		line.modulate.a = clampf(_left, 0.0, 1.0)


## Out of the way till it is asked for (the tip cards tell the keys one by one).
func rest() -> void:
	_left = 0.0


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(ACTION, false):
		_left = 0.0 if _left > 0.0 else 100000.0
