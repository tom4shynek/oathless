class_name TitleScreen
extends Node
## The first scene of the game: the bear in the dark wood (TitleBackdrop), the
## menu over it (TitleMenu), and the way into the world when New Game is chosen.
## `-- --play` or `-- --shots=/dir` goes straight into the world.

const GAME: String = "res://scenes/main/main_3d.tscn"
## The wood is drawn in at most this many rows and scaled up; the menu is always sharp.
const ROWS: float = 840.0

var backdrop: TitleBackdrop
var menu: TitleMenu
var _loading: LoadingScreen
var _leaving: bool = false


func _ready() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a == "--play" or a.begins_with("--shots="):
			get_tree().change_scene_to_file.call_deferred(GAME)
			return
	ForestWorld.apply_render_settings(get_viewport())
	get_viewport().scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR
	get_viewport().fsr_sharpness = 1.4  # soft: the fur and needles are sharp enough
	get_window().size_changed.connect(_fit)
	_fit()
	var layer: CanvasLayer = CanvasLayer.new()
	add_child(layer)
	menu = TitleMenu.new()
	layer.add_child(menu)
	_loading = LoadingScreen.new()
	_loading.visible = false
	layer.add_child(_loading)
	for part: Control in [menu, _loading]:
		part.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	menu.chosen.connect(_on_chosen)
	await get_tree().process_frame  # a dark screen first, while the wood is put together
	backdrop = TitleBackdrop.new()
	add_child(backdrop)
	for i: int in 3:  # the first frames compile shaders
		await get_tree().process_frame
	menu.appear()
	ResourceLoader.load_threaded_request(GAME)


func _exit_tree() -> void:
	get_viewport().scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	get_viewport().scaling_3d_scale = 1.0


func _fit() -> void:
	get_viewport().scaling_3d_scale = clampf(ROWS / maxf(get_window().size.y, 1.0), 0.4, 1.0)


func _on_chosen(id: StringName) -> void:
	if id == &"new" and not _leaving:
		_leaving = true
		new_game()


## The bear has its say, the dark closes in, the loading screen comes up, and the world starts growing.
func new_game() -> void:
	var wait: float = backdrop.roar()
	menu.leave(wait)
	await get_tree().create_timer(wait).timeout
	_loading.modulate.a = 0.0
	_loading.visible = true
	_loading.step(0.0, "Shaping the hills")
	var tw: Tween = create_tween()
	tw.tween_property(_loading, "modulate:a", 1.0, 0.45)
	await tw.finished
	var scene: PackedScene = ResourceLoader.load_threaded_get(GAME) as PackedScene
	get_tree().change_scene_to_packed(scene)
