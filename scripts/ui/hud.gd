class_name Hud
extends CanvasLayer
## Minimal HUD: player health, collected resources (ResourcePanel), a
## controls hint that fades out, and an F3 debug readout.

@export var hint_duration: float = 7.0

var _player: Player
var _camera: CameraRig
var _health_fill: ColorRect
var _health_label: Label

@onready var _hint: Label = $Hint
@onready var _debug: Label = $Debug
@onready var _resources: ResourcePanel = get_node_or_null("Resources") as ResourcePanel
@onready var _toolbar: Toolbar = get_node_or_null("Toolbar") as Toolbar
@onready var _inventory_window: InventoryWindow = get_node_or_null("InventoryWindow") as InventoryWindow

var _crafting_window: CraftingWindow
var _build_panel: BuildPanel
var _prompt: Label


func setup(player: Player, camera: CameraRig) -> void:
	_player = player
	_camera = camera
	if player.inventory != null and _resources != null:
		_resources.setup(player.inventory)
	if player.tools != null and _toolbar != null:
		_toolbar.setup(player.tools, player.inventory)
	if player.inventory != null and _inventory_window != null:
		_inventory_window.setup(player.inventory)
		_inventory_window.toggled.connect(_on_inventory_toggled)
	_build_crafting_and_building(player)
	if player.health != null:
		player.health.health_changed.connect(_on_health_changed)
		_on_health_changed(player.health.current, player.health.max_health)


func _ready() -> void:
	_build_health_bar()
	_debug.visible = false
	var tween: Tween = create_tween()
	tween.tween_interval(hint_duration)
	tween.tween_property(_hint, "modulate:a", 0.0, 1.5)


func _build_health_bar() -> void:
	var frame: ColorRect = ColorRect.new()
	frame.name = "HealthBar"
	frame.color = Color(0.06, 0.05, 0.04, 0.7)
	frame.position = Vector2(28, 26)
	frame.size = Vector2(300, 26)
	frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(frame)
	_health_fill = ColorRect.new()
	_health_fill.color = Color(0.84, 0.2, 0.17)
	_health_fill.position = Vector2(4, 4)
	_health_fill.size = Vector2(292, 18)
	frame.add_child(_health_fill)
	_health_label = Label.new()
	_health_label.position = Vector2(10, -2)
	_health_label.add_theme_font_size_override("font_size", 20)
	_health_label.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	_health_label.add_theme_constant_override("outline_size", 6)
	frame.add_child(_health_label)


func _on_health_changed(current: int, maximum: int) -> void:
	if _health_fill == null:
		return
	_health_fill.size.x = 292.0 * float(current) / float(maxi(maximum, 1))
	_health_label.text = "HP %d / %d" % [current, maximum]


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"toggle_debug"):
		_debug.visible = not _debug.visible
	elif _crafting_window != null and _crafting_window.is_open() and (event.is_action_pressed(&"interact", false)
			or event.is_action_pressed(&"cancel")):
		_crafting_window.close()
		get_viewport().set_input_as_handled()
	elif _inventory_window != null and event.is_action_pressed(&"inventory", false):
		_inventory_window.toggle()
		get_viewport().set_input_as_handled()
	elif _inventory_window != null and _inventory_window.is_open() and event.is_action_pressed(&"ui_cancel"):
		_inventory_window.set_open(false)
		get_viewport().set_input_as_handled()


## Inventory window (I / Tab). The toolbar hides while it is open.
func toggle_inventory() -> void:
	if _inventory_window != null:
		_inventory_window.toggle()


func inventory_window() -> InventoryWindow:
	return _inventory_window


func toolbar() -> Toolbar:
	return _toolbar


func _on_inventory_toggled(open: bool) -> void:
	_update_toolbar_visibility()


func crafting_window() -> CraftingWindow:
	return _crafting_window


func build_panel() -> BuildPanel:
	return _build_panel


func prompt_text() -> String:
	return _prompt.text if _prompt != null and _prompt.visible else ""


## Crafting window (opened by using a CraftingStation), building-mode panel
## and the "[E] …" prompt. Built in code; they only listen to the player.
func _build_crafting_and_building(player: Player) -> void:
	_prompt = Label.new()
	_prompt.name = "InteractPrompt"
	_prompt.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	_prompt.offset_left = -300
	_prompt.offset_right = 300
	_prompt.offset_top = -250
	_prompt.offset_bottom = -214
	_prompt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	UiStyle.label(_prompt, 24)
	_prompt.visible = false
	add_child(_prompt)
	if player.builder != null and player.inventory != null:
		# Full-width strip above the toolbar; the panel centres itself in it.
		var strip: CenterContainer = CenterContainer.new()
		strip.name = "BuildPanelStrip"
		strip.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(strip)
		strip.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
		strip.offset_top = -330
		strip.offset_bottom = -122
		_build_panel = BuildPanel.new()
		_build_panel.name = "BuildPanel"
		_build_panel.size_flags_vertical = Control.SIZE_SHRINK_END
		strip.add_child(_build_panel)
		_build_panel.setup(player.builder, player.inventory)
		player.builder.mode_changed.connect(func(_on: bool) -> void: _update_toolbar_visibility())
	if player.interactor != null and player.inventory != null:
		_crafting_window = CraftingWindow.new()
		_crafting_window.name = "CraftingWindow"
		add_child(_crafting_window)
		_crafting_window.toggled.connect(func(_open: bool) -> void:
			_update_toolbar_visibility()
			_update_prompt(player.interactor.target))
		player.interactor.target_changed.connect(_update_prompt)
		player.interactor.interacted.connect(func(target: Interactable) -> void:
			var station: CraftingStation = target.get_parent() as CraftingStation
			if station != null:
				_crafting_window.open(station, player.inventory)
				_update_prompt(target))


func _update_prompt(target: Interactable) -> void:
	if _prompt == null:
		return
	var busy: bool = _crafting_window != null and _crafting_window.is_open()
	_prompt.visible = target != null and is_instance_valid(target) and not busy
	if _prompt.visible:
		_prompt.text = "[E]  " + target.prompt


func _update_toolbar_visibility() -> void:
	var window_open: bool = (_inventory_window != null and _inventory_window.is_open()) \
		or (_crafting_window != null and _crafting_window.is_open())
	if _toolbar != null:
		_toolbar.visible = not window_open
	if _build_panel != null:
		_build_panel.visible = not window_open and _player.builder.active
	if _hint != null and _player != null and _player.builder != null and _player.builder.active:
		_hint.visible = false


func _process(_delta: float) -> void:
	# Walking away from the crafting table closes its window.
	if _crafting_window != null and _crafting_window.is_open() and _player != null:
		var station: CraftingStation = _crafting_window.station
		if not is_instance_valid(station) or _player.global_position.distance_to(station.global_position) > station.use_distance:
			_crafting_window.close()
	if not _debug.visible or _player == null:
		return
	_debug.text = "FPS %d\nposition %s\nspeed %.0f\nfacing %s\nzoom %.2f" % [
		Engine.get_frames_per_second(),
		_player.global_position.round(),
		_player.velocity.length(),
		_player.facing.round(),
		_camera.get_zoom_level(),
	]
