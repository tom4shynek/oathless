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
	if _toolbar != null:
		_toolbar.visible = not open


func _process(_delta: float) -> void:
	if not _debug.visible or _player == null:
		return
	_debug.text = "FPS %d\nposition %s\nspeed %.0f\nfacing %s\nzoom %.2f" % [
		Engine.get_frames_per_second(),
		_player.global_position.round(),
		_player.velocity.length(),
		_player.facing.round(),
		_camera.get_zoom_level(),
	]
