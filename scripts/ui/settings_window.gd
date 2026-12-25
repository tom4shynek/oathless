class_name SettingsWindow
extends GameWindow
## The Settings in the journal's style, opened from the pause menu and from the title. All they hold is GameSettings'; the
## page (SettingsPage) shows it. Volumes can be heard while they are set, though the world stands still behind.

## setting -> file, bus, loudness (dB), from which second
const SOUNDS: Dictionary[StringName, Array] = {&"volume": ["forest_day", &"Forest", -9.0, 3.0], &"volume_forest": ["forest_day", &"Forest", -9.0, 3.0],
	&"volume_weather": ["rain", &"Weather", -5.0, 3.0], &"volume_effects": ["sfx/axe_tree_1", &"Effects", -8.0, 0.0], &"volume_music": ["music/home.ogg", &"Music", -10.0, 12.0], &"volume_voices": ["voices/bram_greeting", &"Voices", -3.0, 0.0], &"volume_signs": ["sfx/quest_new_1", &"Signs", -14.0, 0.0]}
const HEARD_FOR: float = 1.6

var page: SettingsPage
var _sample: AudioStreamPlayer
var _left: float = 0.0


func _ready() -> void:
	super()
	_dim.color = Color(0.015, 0.02, 0.02, 0.72)
	_sample = AudioStreamPlayer.new()
	add_child(_sample)


## On the title nothing stands still behind it (the bear breathes on).
func over_title() -> void:
	remove_from_group(GROUP)


func _build() -> Control:
	var panel: WoodPanel = WoodPanel.make(0)
	page = SettingsPage.new()
	page.back_wanted.connect(func() -> void: set_open(false))
	page.heard.connect(_hear)
	panel.add_child(page)
	return panel


func _opened() -> void:
	GameSettings.see_window()
	page.open_tab(page.tab)


func set_open(open: bool) -> void:
	super(open)
	if not open:
		page.listening = &""
		_left = 0.0
		if _sample != null:
			_sample.stop()


func _hear(id: StringName) -> void:
	if not SOUNDS.has(id) or (id == &"volume_music" and CampMusic.is_heard()):  # it plays already
		return
	var s: Array = SOUNDS[id]
	var path: String = "res://assets/audio/" + (s[0] if (s[0] as String).ends_with(".ogg") else s[0] + ".wav")
	if _sample.stream == null or _sample.stream.resource_path != path:
		_sample.stream = load(path)
	_sample.bus = GameSettings.bus(s[1])
	_sample.volume_db = s[2]
	_left = HEARD_FOR
	if not _sample.playing:
		_sample.play(s[3])


func _process(delta: float) -> void:
	if _left > 0.0:
		_left -= delta
		if _left <= 0.0:
			_sample.stop()


## An action that waits for its key hears it before anything else does.
func _input(event: InputEvent) -> void:
	if is_open and page.hear(event):
		get_viewport().set_input_as_handled()


func _unhandled_input(event: InputEvent) -> void:
	if not is_open:
		return
	var key: InputEventKey = event as InputEventKey
	var code: Key = key.physical_keycode if key != null and key.pressed else KEY_NONE
	var pad: InputEventJoypadButton = event as InputEventJoypadButton
	var button: int = pad.button_index if pad != null and pad.pressed else -1
	if event.is_action_pressed(&"ui_cancel"):
		set_open(false)
	elif event.is_action_pressed(&"ui_down", true) or code == KEY_S:
		page.step(1)
	elif event.is_action_pressed(&"ui_up", true) or code == KEY_W:
		page.step(-1)
	elif event.is_action_pressed(&"ui_left", true) or code == KEY_A:
		page.turn(-1)
	elif event.is_action_pressed(&"ui_right", true) or code == KEY_D:
		page.turn(1)
	elif code == KEY_TAB or button == JOY_BUTTON_RIGHT_SHOULDER:
		page.open_tab(page.tab + (-1 if key != null and key.shift_pressed else 1))
	elif button == JOY_BUTTON_LEFT_SHOULDER:
		page.open_tab(page.tab - 1)
	elif event.is_action_pressed(&"ui_accept"):
		page.use()
	get_viewport().set_input_as_handled()
