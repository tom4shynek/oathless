class_name TitleScreen
extends Node
## The first scene of the game: the bear in the dark wood (TitleBackdrop), the
## menu over it (TitleMenu), the table of saved journeys (LoadTable), and the way into
## the world. `-- --play` goes straight on with the last journey (or begins one),
## `-- --shots=/dir` into a world where nothing is saved.

const SCENE: String = "res://scenes/title/title.tscn"
const GAME: String = "res://scenes/main/main_3d.tscn"
## The wood is drawn in at most this many rows and scaled up; the menu is always sharp.
const ROWS: float = 840.0

## The way straight into the world is taken once; the pause menu leads here.
static var _skipped: bool = false

var backdrop: TitleBackdrop
var menu: TitleMenu
var table: LoadTable
var settings: SettingsWindow
var _loading: LoadingScreen
var _leaving: bool = false


func _ready() -> void:
	set_process(false)
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--saves="):  # another folder, for trying things out
			SaveGames.folder = a.substr(8)
	SaveGames.close()
	GameSettings.start(get_window())
	for a: String in OS.get_cmdline_user_args():
		if not _skipped and (a == "--play" or a.begins_with("--shots=")):
			_skipped = true
			if a == "--play" and not _open_last():
				SaveGames.begin()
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
	table = LoadTable.new()
	layer.add_child(table)
	_loading = LoadingScreen.new()
	_loading.visible = false
	layer.add_child(_loading)
	for part: Control in [menu, table, _loading]:
		part.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	menu.chosen.connect(_on_chosen)
	table.picked.connect(_on_picked)
	settings = SettingsWindow.new()
	add_child(settings)
	settings.over_title()
	settings.toggled.connect(func(open: bool) -> void: menu.step_aside(open))
	table.closed.connect(menu.step_aside.bind(false))
	table.changed.connect(menu.refresh)
	await get_tree().process_frame  # a dark screen first, while the wood is put together
	backdrop = TitleBackdrop.new()
	add_child(backdrop)
	for i: int in 3:  # the first frames compile shaders
		await get_tree().process_frame
	menu.appear()
	ResourceLoader.load_threaded_request(GAME)
	WorldAhead.start(ForestWorld.SEED)
	set_process(true)


func _process(_delta: float) -> void:
	if ResourceLoader.load_threaded_get_status(GAME) != ResourceLoader.THREAD_LOAD_IN_PROGRESS:  # the game itself first
		WorldAhead.tick()


func _exit_tree() -> void:
	get_viewport().scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	get_viewport().scaling_3d_scale = 1.0


func _fit() -> void:
	get_viewport().scaling_3d_scale = clampf(ROWS / maxf(get_window().size.y, 1.0), 0.4, 1.0)


func _on_chosen(id: StringName) -> void:
	if _leaving:
		return
	match id:
		&"new":
			SaveGames.begin()
			enter()
		&"continue":
			if _open_last():
				enter()
			else:
				_show_table()
		&"load":
			_show_table()
		&"settings":
			settings.set_open(true)


func _on_picked(slot: String) -> void:
	if _leaving:
		return
	if SaveGames.open(slot):
		table.close()
		menu.step_aside(true)
		enter()
	else:
		table.mark_broken(slot)


func _show_table() -> void:
	menu.step_aside(true)
	table.open()


## The last journey that can be read.
func _open_last() -> bool:
	for head: Dictionary in SaveGames.list():
		if SaveGames.open(head["slot"]):
			return true
	return false


## The bear has its say, the dark closes in, the loading screen comes up, and the world starts growing.
func enter() -> void:
	_leaving = true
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
