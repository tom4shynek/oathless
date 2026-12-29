extends SceneTree
## Icons of the wardrobe (looks, companions) from their models → assets/icons/cosmetics (needs a window; then re-import):
##   godot --path . --always-on-top --script res://tools/render/cosmetic_icons.gd [-- --only=stag_mask,friend_crow]

const OUT: String = "res://assets/icons/cosmetics"
const SIZE: int = 256
## Slot -> turn of the thing (yaw, pitch, roll).
const TURNS: Dictionary = {"head": Vector3(-26, 6, 0), "shoulders": Vector3(-16, 12, 0), "back": Vector3(166, 6, 0), "body": Vector3(-24, 4, 0), "weapon": Vector3(70, 0, -45), "bow": Vector3(70, 0, -40), "shield": Vector3(-20, 6, 0), "companion": Vector3(-52, 8, 0)}


func _init() -> void:
	_run.call_deferred()


func _run() -> void:
	var only: PackedStringArray = []
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			only = a.trim_prefix("--only=").split(",")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	var stage: LiveStage = LiveStage.new()
	stage.stretch = false
	stage.size = Vector2(SIZE, SIZE) * 2.0
	stage._view.size = Vector2i(SIZE, SIZE) * 2
	root.add_child(stage)
	for piece: CosmeticDefinition in CosmeticDefinition.load_all().values():
		if not only.is_empty() and not only.has(piece.id):
			continue
		var it: Node3D
		if piece.slot == "companion":
			it = Companion3D.figure(piece)
			var moves: AnimationPlayer = it.find_child("AnimationPlayer", true, false)
			moves.play("idle")
		else:
			it = (load(piece.model) as PackedScene).instantiate()
			for mesh: MeshInstance3D in it.find_children("*", "MeshInstance3D", true, false):
				CosmeticLook.spirit(mesh)
		stage.show_thing(it, TURNS[piece.slot], 0.94)
		for f: int in 6:
			await process_frame
		await RenderingServer.frame_post_draw
		var im: Image = stage._view.get_texture().get_image()
		im.convert(Image.FORMAT_RGBA8)
		im = _fitted(im)
		im.save_png(ProjectSettings.globalize_path(OUT.path_join(piece.id + ".png")))
	print("ICONS DONE")
	quit()


## Cut to what is there, in a square with a little room.
static func _fitted(im: Image) -> Image:
	var used: Rect2i = im.get_used_rect()
	if used.size.x < 4:
		return im
	var side: int = int(maxi(used.size.x, used.size.y) * 1.05)
	var out: Image = Image.create(side, side, false, Image.FORMAT_RGBA8)
	out.blit_rect(im, used, (Vector2i(side, side) - used.size) / 2)
	out.resize(SIZE, SIZE, Image.INTERPOLATE_LANCZOS)
	return out
