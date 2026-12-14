extends SceneTree
## Saves a bird's-eye picture of the whole test level (docs/map_overview.png).
## Needs a window (no --headless):
##   Godot --path . --always-on-top --script res://tools/render/map_overview.gd

const LEVEL: String = "res://scenes/levels/forest_clearing.tscn"
const OUT: String = "res://docs/map_overview.png"
const WIDTH: int = 3200


func _init() -> void:
	_run.call_deferred()


func _run() -> void:
	var level: Level = (load(LEVEL) as PackedScene).instantiate() as Level
	var bounds: Rect2 = level.world_bounds
	var size: Vector2i = Vector2i(WIDTH, int(WIDTH * bounds.size.y / bounds.size.x))
	var viewport: SubViewport = SubViewport.new()
	viewport.size = size
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(viewport)
	viewport.add_child(level)
	var camera: Camera2D = Camera2D.new()
	camera.position = bounds.get_center()
	camera.zoom = Vector2.ONE * (float(WIDTH) / bounds.size.x)
	viewport.add_child(camera)
	camera.make_current()
	for i: int in 30:
		await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = viewport.get_texture().get_image()
	image.save_png(ProjectSettings.globalize_path(OUT))
	print("Map overview saved: ", OUT, " ", image.get_size())
	quit()
