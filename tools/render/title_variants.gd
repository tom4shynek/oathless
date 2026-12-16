extends SceneTree
## Proposals for the title and the loading screen as full-screen pictures. Needs a window:
##   Godot --path . --always-on-top --script res://tools/render/title_variants.gd -- --out=/abs/dir --art=/folder/with/logos [--only=menu_1_dawn_gate]

const Stage: GDScript = preload("res://scripts/title/title_stage.gd")
const Scenes: GDScript = preload("res://tools/render/title_scenes.gd")


const Overlay: GDScript = preload("res://tools/render/title_overlay.gd")
## name -> scene ("" = none), overlay ("menu" / "loading"), its arguments
static var SHEETS: Dictionary = {
	"menu_1_dawn_gate": ["dawn_gate", "menu", ["left", "gold", Color("#ffc860")]],
	"menu_2_moon_runes": ["moon_runes", "menu", ["panel", "steel", Color("#3fe6c4")]],
	"menu_3_overlook": ["overlook", "menu", ["centre", "flat", Color("#ffcf8c")]],
	"menu_4_howling_rock": ["howling_rock", "menu", ["left", "steel", Color("#9cd0ff")]],
	"menu_5_campfire": ["campfire", "menu", ["boxes", "bronze", Color("#ffa048")]],
	"menu_6_cursed_tree": ["cursed_tree", "menu", ["centre", "ember", Color("#ff6a3a")]],
	"menu_7_portrait": ["close_portrait", "menu", ["left", "stone", Color("#8fe0a0")]],
	"buttons_1_steel": ["beast", "buttons", ["steel"]],
	"buttons_2_stone": ["beast", "buttons", ["stone"]],
	"buttons_3_wood": ["beast", "buttons", ["wood"]],
	"buttons_4_sword": ["beast", "buttons", ["sword"]],
	"buttons_5_ring": ["beast", "buttons", ["ring"]],
	"buttons_6_ember": ["beast", "buttons", ["ember"]],
	"buttons_7_brush": ["beast", "buttons", ["brush"]],
	"buttons_8_leather": ["beast", "buttons", ["leather"]],
	"frame_A_none": ["beast", "buttons", ["steel", "none"]],
	"frame_B_cloud": ["beast", "buttons", ["steel", "cloud"]],
	"frame_C_wash": ["beast", "buttons", ["steel", "wash"]],
	"frame_D_clear": ["beast", "buttons", ["steel", "clear"]],
	"frame_E_glass": ["beast", "buttons", ["steel", "glass"]],
	"frame_F_line": ["beast", "buttons", ["steel", "line"]],
	"frame_G_corners": ["beast", "buttons", ["steel", "corners"]],
	"frame_H_banner": ["beast", "buttons", ["steel", "banner"]],
	"loading_1_emblem": ["", "loading", ["emblem"]],
	"loading_2_ring": ["", "loading", ["ring"]],
	"loading_3_wolf": ["", "loading", ["wolf"]],
	"loading_4_map": ["", "loading", ["map"]],
	"loading_5_art": ["howling_rock", "loading", ["art"]],
	"loading_6_beast": ["beast", "loading", ["beast"]],
}


func _init() -> void:
	_run.call_deferred()


func _run() -> void:
	var out: String = ""
	var art: String = ""
	var only: PackedStringArray = []
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out = a.substr(6)
		if a.begins_with("--art="):
			art = a.substr(6)
		if a.begins_with("--only="):
			only = a.substr(7).split(",")
	DirAccess.make_dir_recursive_absolute(out)
	RenderingServer.directional_shadow_atlas_set_size(4096, true)
	for id: String in SHEETS:
		if not only.is_empty() and not only.has(id):
			continue
		var sheet: Array = SHEETS[id]
		var vp: SubViewport = SubViewport.new()
		vp.size = Vector2i(1920, 1080)
		vp.own_world_3d = true
		vp.msaa_3d = Viewport.MSAA_4X
		vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		root.add_child(vp)
		if sheet[0] != "":
			var stage: Node3D = Stage.new()
			vp.add_child(stage)
			stage.build(Scenes.SCENES[sheet[0]])
		var over: Control = Overlay.new(art)
		vp.add_child(over)
		over.callv(sheet[1], sheet[2])
		for i: int in 60:
			await process_frame
		await RenderingServer.frame_post_draw
		vp.get_texture().get_image().save_png("%s/%s.png" % [out, id])
		print("saved ", id)
		vp.queue_free()
		await process_frame
	quit()
