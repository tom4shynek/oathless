class_name WorldSettings
extends Node
## Does in the running game what GameSettings says: the picture of the world, what of the HUD shows, the camera, the keys
## on the screen, stopping when the player leaves the window. Main3D adds it once everything stands.

## Shadows low, medium, high: atlas, and how far they reach (m).
const SHADOWS: Array[Vector2i] = [Vector2i(1024, 38), Vector2i(2048, 60), Vector2i(4096, 60)]

var main: Node
var _exposure: float
var _look_ahead: float
var _counter: Label
var _next: float = 0.0


func setup(p_main: Node) -> void:
	main = p_main
	process_mode = Node.PROCESS_MODE_ALWAYS
	_exposure = main.world.environment.tonemap_exposure
	_look_ahead = main.camera.look_ahead
	_counter = UiStyle.text("", 15, UiStyle.TEXT_DIM)
	_counter.position = Vector2(10, 2)
	main.get_node("HUD").add_child(_counter)
	GameSettings.news().changed.connect(_on_changed)
	get_window().focus_exited.connect(_on_left)
	GameSettings.apply_keys()
	_on_changed(&"")
	for part: String in ["Picture", "Game"]:
		for r: Dictionary in GameSettings.PARTS[part]:
			if not (r["id"] in [&"shadows", &"edges"] and OS.get_cmdline_user_args().has("--hq")):
				_on_changed(r["id"])


func _exit_tree() -> void:
	var view: Viewport = get_viewport()  # the title sets its own
	view.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	view.scaling_3d_scale = 1.0
	view.msaa_3d = Viewport.MSAA_DISABLED


func _on_changed(id: StringName) -> void:
	var view: Viewport = get_viewport()
	var env: Environment = main.world.environment
	var now: Variant = GameSettings.value(id) if id != &"" else null
	match id:
		&"sharpness":
			view.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR if now < 0.99 else Viewport.SCALING_3D_MODE_BILINEAR
			view.scaling_3d_scale = now
		&"shadows":
			RenderingServer.directional_shadow_atlas_set_size(SHADOWS[now].x, true)
			main.world.sun.directional_shadow_max_distance = SHADOWS[now].y
		&"edges":
			view.msaa_3d = Viewport.MSAA_2X if now == 2 else Viewport.MSAA_DISABLED
			view.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA if now == 1 else Viewport.SCREEN_SPACE_AA_DISABLED
		&"mist":
			env.volumetric_fog_enabled = now
		&"depth":
			env.ssao_enabled = now
		&"brightness":
			env.tonemap_exposure = _exposure * now
		&"minimap":
			main.minimap.visible = now
		&"tracker":
			main.quest_tracker.visible = now
		&"look_ahead":
			main.camera.look_ahead = _look_ahead if now else 0.0
		&"wheel_turned":
			main.camera.zoom_step = absf(main.camera.zoom_step) * (-1.0 if now else 1.0)
		&"counter":
			_counter.visible = now
		&"":  # the keys: whatever shows one is drawn anew
			for part: Node in main.get_node("HUD").find_children("*", "Control", true, false):
				(part as Control).queue_redraw()


func _process(delta: float) -> void:
	_next -= delta
	if _counter.visible and _next <= 0.0:
		_next = 0.5
		_counter.text = "%d" % roundi(Engine.get_frames_per_second())


func _on_left() -> void:
	var busy: bool = get_tree().get_nodes_in_group(GameWindow.GROUP).any(func(n: Node) -> bool: return n.get("is_open"))
	if GameSettings.on(&"pause_away") and not busy and not main.player.is_dead():
		main.pause_menu.set_open(true)
