class_name GameSettings
extends RefCounted
## What the player has set for the game itself (sound, picture, the screen, keys): the same for all journeys, kept in
## `user://settings.cfg`. Knows every setting, its limits and its default (PARTS); applies what belongs to no scene (sound
## buses, the window, frame rate, keys). What a scene must do is done by whoever listens to `news().changed` (WorldSettings).

signal changed(id: StringName)

## A row: id, kind ("slide": from, to, step, unit | "switch" | "pick": words of the choices), default, name, a line about it.
## "quality" is no value of its own: it names a PRESET when the settings below it match one.
const PARTS: Dictionary = {
	"Sound": [
		{"id": &"volume", "kind": "slide", "from": 0.0, "to": 1.0, "step": 0.05, "unit": "%", "default": 1.0, "name": "Overall volume", "line": "Everything you hear"},
		{"id": &"volume_music", "kind": "slide", "from": 0.0, "to": 1.0, "step": 0.05, "unit": "%", "default": 1.0, "name": "Music", "line": "The song of the homestead"},
		{"id": &"volume_forest", "kind": "slide", "from": 0.0, "to": 1.0, "step": 0.05, "unit": "%", "default": 1.0, "name": "The forest", "line": "Birdsong, brooks, wings and crows"},
		{"id": &"volume_weather", "kind": "slide", "from": 0.0, "to": 1.0, "step": 0.05, "unit": "%", "default": 1.0, "name": "Weather", "line": "Wind, rain and thunder"},
		{"id": &"volume_effects", "kind": "slide", "from": 0.0, "to": 1.0, "step": 0.05, "unit": "%", "default": 1.0, "name": "Blows, steps and beasts", "line": "Everything you and the others do"},
		{"id": &"volume_voices", "kind": "slide", "from": 0.0, "to": 1.0, "step": 0.05, "unit": "%", "default": 1.0, "name": "Voices", "line": "What the people of the wood say"},
		{"id": &"volume_signs", "kind": "slide", "from": 0.0, "to": 1.0, "step": 0.05, "unit": "%", "default": 1.0, "name": "Menus and signs", "line": "Windows, finds, quests and new levels"},
		{"id": &"quiet_away", "kind": "switch", "default": false, "name": "Quiet in the background", "line": "No sound while another window is in front"}],
	"Picture": [
		{"id": &"quality", "kind": "pick", "words": ["Light", "Balanced", "Beautiful"], "default": 1, "name": "Quality", "line": "Sets the five below at once; Light runs smoothest"},
		{"id": &"sharpness", "kind": "slide", "from": 0.5, "to": 1.0, "step": 0.05, "unit": "%", "default": 1.0, "name": "Sharpness", "line": "How finely the world is drawn; lower is faster"},
		{"id": &"shadows", "kind": "pick", "words": ["Low", "Medium", "High"], "default": 1, "name": "Shadows", "line": "How fine they are and how far they reach"},
		{"id": &"edges", "kind": "pick", "words": ["Off", "Soft", "Fine"], "default": 1, "name": "Smooth edges", "line": "Of leaves, blades and roofs"},
		{"id": &"mist", "kind": "switch", "default": true, "name": "Mist and rays of light", "line": "The air between the trees"},
		{"id": &"depth", "kind": "switch", "default": true, "name": "Deep shade", "line": "Darker corners and undergrowth"},
		{"id": &"brightness", "kind": "slide", "from": 0.7, "to": 1.5, "step": 0.05, "unit": "%", "default": 1.0, "name": "Brightness", "line": "Raise it if the nights are too dark"},
		{"id": &"fullscreen", "kind": "switch", "default": false, "name": "Full screen", "line": "The game alone on the screen"},
		{"id": &"frames", "kind": "pick", "words": ["30", "60", "Screen", "No limit"], "default": 2, "name": "Frames per second", "line": "30 keeps a laptop cool and quiet"}],
	"Game": [
		{"id": &"ui_size", "kind": "slide", "from": 0.75, "to": 1.0, "step": 0.05, "unit": "%", "default": 1.0, "name": "Size of windows and bars", "line": "Smaller shows more of the forest"},
		{"id": &"minimap", "kind": "switch", "default": true, "name": "Minimap", "line": "In the corner of the screen"},
		{"id": &"tracker", "kind": "switch", "default": true, "name": "Quests on the screen", "line": "What you follow, under the minimap"},
		{"id": &"tips", "kind": "switch", "default": true, "name": "Tips", "line": "Cards that tell how a thing works, each once"},
		{"id": &"numbers", "kind": "switch", "default": true, "name": "Damage numbers", "line": "Over whoever was hurt or healed"},
		{"id": &"red_edges", "kind": "switch", "default": true, "name": "Red edges when hurt", "line": "The harder the blow, the redder"},
		{"id": &"calm_flashes", "kind": "switch", "default": false, "name": "Calm lightning", "line": "Storms without bright flashes"},
		{"id": &"look_ahead", "kind": "switch", "default": true, "name": "Camera looks ahead", "line": "Leans a little where you are going"},
		{"id": &"wheel_turned", "kind": "switch", "default": false, "name": "Turn the zoom round", "line": "The wheel the other way"},
		{"id": &"pause_away", "kind": "switch", "default": false, "name": "Pause when you leave", "line": "Stops the game when another window is in front"},
		{"id": &"counter", "kind": "switch", "default": false, "name": "Frame counter", "line": "A small number in the corner"}]}

const PRESETS: Array[Dictionary] = [
	{&"sharpness": 0.7, &"shadows": 0, &"edges": 1, &"mist": false, &"depth": false},
	{&"sharpness": 1.0, &"shadows": 1, &"edges": 1, &"mist": true, &"depth": true},
	{&"sharpness": 1.0, &"shadows": 2, &"edges": 2, &"mist": true, &"depth": true}]

## What a key can be set for: action, words, the key it has from the start (a mouse button = -its number, 0 = none).
const KEYS: Array[Array] = [
	[&"move_up", "Run up", KEY_W], [&"move_down", "Run down", KEY_S], [&"move_left", "Run left", KEY_A], [&"move_right", "Run right", KEY_D],
	[&"attack", "Attack, cast, chop", -MOUSE_BUTTON_LEFT], [&"dodge", "Dodge roll", KEY_SPACE], [&"interact", "Pick up, open, talk", KEY_E],
	[&"skill_1", "First skill", KEY_Q], [&"skill_2", "Second skill", -MOUSE_BUTTON_RIGHT], [&"skill_3", "Third skill", KEY_R],
	[&"toggle_backpack", "Character and backpack", KEY_I], [&"toggle_crafting", "Crafting", KEY_C], [&"toggle_talents", "Talents", KEY_K],
	[&"toggle_map", "Map", KEY_M], [&"toggle_journal", "Journal", 0], [&"toggle_help", "Show the keys", KEY_H]]
## Never given away: the menu, the action bar, the wheel.
const TAKEN: Array[int] = [KEY_ESCAPE, KEY_1, KEY_2, KEY_3, KEY_4, KEY_5, KEY_6, KEY_7, KEY_8, KEY_9, KEY_0,
	-MOUSE_BUTTON_WHEEL_UP, -MOUSE_BUTTON_WHEEL_DOWN, -MOUSE_BUTTON_WHEEL_LEFT, -MOUSE_BUTTON_WHEEL_RIGHT]

const FOREST: StringName = &"Forest"
const WEATHER: StringName = &"Weather"
const EFFECTS: StringName = &"Effects"
const SIGNS: StringName = &"Signs"
const VOICES: StringName = &"Voices"
const MUSIC: StringName = &"Music"

## "" = nothing is read or written (screenshots: always the defaults).
static var path: String = "user://settings.cfg"

static var _news: GameSettings
static var _values: Dictionary[StringName, Variant] = {}
static var _keys: Dictionary[StringName, int] = {}
static var _rows: Dictionary[StringName, Dictionary] = {}
static var _first: Dictionary[StringName, Array] = {}  # what an action answered to before any key was set
static var _root: Window
static var _away: bool = false


## Where `changed` is heard ("" as the id = the keys).
static func news() -> GameSettings:
	if _news == null:
		_news = GameSettings.new()
	return _news


## Once the game runs: reads the file and sets the sound, the window and the frame rate.
static func start(root: Window) -> void:
	if _root != null:
		return
	_root = root
	if Array(OS.get_cmdline_user_args()).any(func(a: String) -> bool: return a.begins_with("--shots=")):
		path = ""
	load_file()
	root.focus_exited.connect(_on_focus.bind(true))
	root.focus_entered.connect(_on_focus.bind(false))
	_apply_sound()
	_apply_frames()
	_apply_size()
	if value(&"fullscreen"):
		_apply_window()


static func row(id: StringName) -> Dictionary:
	if _rows.is_empty():
		for part: String in PARTS:
			for r: Dictionary in PARTS[part]:
				_rows[r["id"]] = r
	return _rows.get(id, {})


static func value(id: StringName) -> Variant:
	if id == &"quality":
		for i: int in PRESETS.size():
			if PRESETS[i].keys().all(func(k: StringName) -> bool: return is_same_value(value(k), PRESETS[i][k])):
				return i
		return -1  # a mixture of his own
	return _values.get(id, row(id)["default"])


static func on(id: StringName) -> bool:
	return value(id) == true


## Sets it (within its limits) and tells everybody; `keep` = also writes the file (not at every step of a slider).
static func put(id: StringName, to: Variant, keep: bool = true) -> void:
	if id == &"quality":
		for k: StringName in PRESETS[clampi(int(to), 0, PRESETS.size() - 1)]:
			put(k, PRESETS[clampi(int(to), 0, PRESETS.size() - 1)][k], false)
	else:
		var good: Variant = _fit(id, to)
		if good == null:
			return
		var news_of_it: bool = not is_same_value(good, value(id))
		_values[id] = good
		if news_of_it:
			_apply(id)
			news().changed.emit(id)
	if keep:
		save_file()


## Everything in a part ("Sound" ... or "Controls") as it was from the start.
static func reset(part: String) -> void:
	if part == "Controls":
		_keys.clear()
		_apply_keys_and_tell()
	else:
		for r: Dictionary in PARTS[part]:
			if r["id"] != &"quality":
				put(r["id"], r["default"], false)
	save_file()


static func is_same_value(a: Variant, b: Variant) -> bool:
	return is_equal_approx(a, b) if a is float and b is float else a == b


## A value as the setting can hold it (null = it is nonsense).
static func _fit(id: StringName, to: Variant) -> Variant:
	var r: Dictionary = row(id)
	if r.is_empty():
		return null
	match r["kind"]:
		"switch":
			return to if to is bool else null
		"pick":
			return clampi(int(to), 0, (r["words"] as Array).size() - 1) if to is int or to is float else null
	return clampf(snappedf(float(to), r["step"]), r["from"], r["to"]) if (to is int or to is float) and is_finite(float(to)) else null


# ---------------------------------------------------------------- the file

static func load_file() -> void:
	_values.clear()
	_keys.clear()
	var file: ConfigFile = ConfigFile.new()
	if path == "" or file.load(path) != OK:
		return
	for id: String in file.get_section_keys("settings") if file.has_section("settings") else PackedStringArray():
		var good: Variant = _fit(StringName(id), file.get_value("settings", id))
		if good != null and id != "quality":
			_values[StringName(id)] = good
	for line: Array in KEYS:
		var code: Variant = file.get_value("keys", line[0]) if file.has_section_key("keys", line[0]) else null
		if code is int and not TAKEN.has(code):
			_keys[line[0]] = code


static func save_file() -> void:
	if path == "":
		return
	var file: ConfigFile = ConfigFile.new()
	for id: StringName in _values:
		file.set_value("settings", id, _values[id])
	for id: StringName in _keys:
		file.set_value("keys", id, _keys[id])
	file.save(path)


# ---------------------------------------------------------------- applying

static func _apply(id: StringName) -> void:
	match id:
		&"volume", &"volume_forest", &"volume_weather", &"volume_effects", &"volume_signs", &"volume_voices", &"volume_music", &"quiet_away":
			_apply_sound()
		&"fullscreen":
			_apply_window()
		&"frames":
			_apply_frames()
		&"ui_size":
			_apply_size()


## The buses the sounds of the world play on; made when first needed.
static func bus(name: StringName) -> StringName:
	if AudioServer.get_bus_index(name) < 0:
		AudioServer.add_bus()
		AudioServer.set_bus_name(AudioServer.bus_count - 1, name)
		AudioServer.set_bus_send(AudioServer.bus_count - 1, &"Master")
		_apply_sound()
	return name


static func _apply_sound() -> void:
	for pair: Array in [[&"Master", &"volume"], [FOREST, &"volume_forest"], [WEATHER, &"volume_weather"], [EFFECTS, &"volume_effects"], [SIGNS, &"volume_signs"], [VOICES, &"volume_voices"], [MUSIC, &"volume_music"]]:
		var i: int = AudioServer.get_bus_index(pair[0])
		if i < 0:
			continue
		var loud: float = value(pair[1])
		AudioServer.set_bus_volume_db(i, linear_to_db(maxf(loud * loud, 0.0001)))  # squared: half sounds like half
		AudioServer.set_bus_mute(i, loud <= 0.0 or (pair[0] == &"Master" and _away and on(&"quiet_away")))


static func _on_focus(away: bool) -> void:
	_away = away
	_apply_sound()


static func _apply_window() -> void:
	if _root != null and DisplayServer.get_name() != "headless":
		_root.mode = Window.MODE_FULLSCREEN if on(&"fullscreen") else Window.MODE_WINDOWED


## The window may have been made full by the system's own button.
static func see_window() -> void:
	if _root != null and DisplayServer.get_name() != "headless":
		_values[&"fullscreen"] = _root.mode in [Window.MODE_FULLSCREEN, Window.MODE_EXCLUSIVE_FULLSCREEN]


static func _apply_frames() -> void:
	var pick: int = value(&"frames")
	Engine.max_fps = [30, 60, 0, 0][pick]
	if DisplayServer.get_name() != "headless":
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED if pick == 3 else DisplayServer.VSYNC_ENABLED)


static func _apply_size() -> void:
	if _root != null:
		_root.content_scale_factor = value(&"ui_size")


# ---------------------------------------------------------------- keys

## The key (or -mouse button) an action has now; 0 = none.
static func key_of(action: StringName) -> int:
	if _keys.has(action):
		return _keys[action]
	for line: Array in KEYS:
		if line[0] == action:
			return line[2]
	return 0


## Gives `code` to an action; whoever had it gets the old one instead. False = that key is never given away.
static func set_key(action: StringName, code: int) -> bool:
	if TAKEN.has(code):
		return false
	var before: int = key_of(action)
	for line: Array in KEYS:
		if code != 0 and line[0] != action and key_of(line[0]) == code:
			_keys[line[0]] = before
	_keys[action] = code
	_apply_keys_and_tell()
	save_file()
	return true


static func _apply_keys_and_tell() -> void:
	apply_keys()
	news().changed.emit(&"")


## Puts the keys into the InputMap, for the actions that are there (the windows and the InputProvider add theirs as they
## come): the set key first, then what else the action answered to (arrows, J, Tab, the gamepad) unless it is another's key now.
static func apply_keys() -> void:
	var mine: Array[int] = []
	for line: Array in KEYS:
		mine.append(key_of(line[0]))
	for line: Array in KEYS:
		var action: StringName = line[0]
		if not InputMap.has_action(action):
			continue
		if not _first.has(action):
			_first[action] = InputMap.action_get_events(action)
		InputMap.action_erase_events(action)
		var code: int = key_of(action)
		if code != 0:
			InputMap.action_add_event(action, _event(code))
		for e: InputEvent in _first[action]:
			var old: int = code_of(e)
			if old == 0 or (old != line[2] and not mine.has(old)):
				InputMap.action_add_event(action, e)


## The key or -mouse button of an event; 0 = neither (a gamepad).
static func code_of(e: InputEvent) -> int:
	if e is InputEventKey:
		var key: InputEventKey = e as InputEventKey
		return key.physical_keycode if key.physical_keycode != KEY_NONE else key.keycode
	return -(e as InputEventMouseButton).button_index if e is InputEventMouseButton else 0


static func _event(code: int) -> InputEvent:
	if code < 0:
		var button: InputEventMouseButton = InputEventMouseButton.new()
		button.device = -1
		button.button_index = -code as MouseButton
		return button
	var key: InputEventKey = InputEventKey.new()
	key.device = -1
	key.physical_keycode = code as Key
	return key


## What stands on that key of this keyboard ("Z" where others have Y).
static func key_name(code: int) -> String:
	if code < 0:
		return {MOUSE_BUTTON_LEFT: "Left mouse", MOUSE_BUTTON_RIGHT: "Right mouse", MOUSE_BUTTON_MIDDLE: "Middle mouse"}.get(-code, "Mouse %d" % -code)
	if code == 0:
		return ""
	var label: Key = code as Key
	if DisplayServer.get_name() != "headless" and code >= KEY_A and code <= KEY_Z:
		label = DisplayServer.keyboard_get_label_from_physical(label)
	return OS.get_keycode_string(label if label != KEY_NONE else code as Key)
