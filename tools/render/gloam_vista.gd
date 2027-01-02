extends SceneTree
## The Gloamfields kit together in one landscape, straight from the source files (no import needed) - pictures for the mood, not a game map:
##   tools/blender/blend.sh tools/render/gloam_vista.gd --out=/abs/dir [--shot=field,croft] [--size=1920x1080] [--view=game] [--air=1.0]
## -> <out>/vista_<shot>[_game].jpg   ("ww:" before a name = the forest's kit; the light and the picture grade are the forest's, the fog is ours)
## A scene = _shot_<name>(): _base(), things by _put(), fields by _crops(), _beast(), then _grass() and _camera(). FIELDS = ploughed rectangles, WAYS = tracks.

const FOLIAGE: Shader = preload("res://assets/shaders/world/foliage_static.gdshader")
const SURFACE: Shader = preload("res://assets/shaders/world/surface.gdshader")
const WATER: Shader = preload("res://assets/shaders/world/water.gdshader")
const KIT: String = "res://assets/source_models/gloam/"
const FOREST: String = "res://assets/source_models/wildwood/"
const POST: Shader = preload("res://assets/shaders/world/post.gdshader")
const BEASTS: String = "res://assets/source_models/creatures/"
const GROUND: String = """
shader_type spatial;
uniform sampler2D a : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D b : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D c : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D d : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D e : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
varying vec3 w;
void vertex() { w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 u = w.xz / 3.5;
	float big = sin(w.x * 0.05 + sin(w.z * 0.037) * 2.0) * sin(w.z * 0.043 + 1.0) * 0.5 + 0.5;
	vec3 k = texture(a, u).rgb;
	k = mix(k, texture(b, u).rgb, smoothstep(0.55, 0.85, big) * 0.8);
	k = mix(k, texture(c, u).rgb, COLOR.g);
	k = mix(k, texture(d, u).rgb, COLOR.b);
	k = mix(k, texture(e, w.xz / 3.4).rgb, COLOR.r);
	ALBEDO = k * (0.82 + 0.3 * texture(a, w.xz / 41.0).r);
	ROUGHNESS = 0.95;
	SPECULAR = 0.1;
}
"""

var opt: Dictionary = {"out": "", "shot": "field", "size": "1920x1080", "view": "eye", "air": "1.0"}
var _mats: Dictionary = {}
var _parts: Dictionary = {}
var _low: bool = false  # loading a low plant: lit like the ground it grows from (as the game does)
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _world: Node3D
var _taken: Array[Vector3] = []  # x, z, radius kept free of grass
var _fields: Array[Rect2] = []
var _ways: Array = []  # [from, to, half width]
var _yards: Array = []  # [centre, radius] cobbled or trodden
var _water: Array = []  # [from, to, half width] of ditches and pools


func _init() -> void:
	for a: String in OS.get_cmdline_user_args():
		var kv: PackedStringArray = a.trim_prefix("--").split("=", true, 1)
		if kv.size() == 2:
			opt[kv[0]] = kv[1]
	_run.call_deferred()


func _run() -> void:
	var wh: PackedStringArray = String(opt["size"]).split("x")
	var vp: SubViewport = SubViewport.new()
	vp.size = Vector2i(int(wh[0]), int(wh[1]))
	vp.msaa_3d = Viewport.MSAA_4X
	vp.own_world_3d = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	_world = Node3D.new()
	vp.add_child(_world)
	var grade: CanvasLayer = CanvasLayer.new()
	var rect: ColorRect = ColorRect.new()
	rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	rect.material = ShaderMaterial.new()
	(rect.material as ShaderMaterial).shader = POST
	grade.add_child(rect)
	vp.add_child(grade)
	for shot: String in String(opt["shot"]).split(","):
		for c: Node in _world.get_children():
			c.free()
		for a: Array in [_taken, _fields, _ways, _yards, _water]:
			a.clear()
		_rng.seed = 11
		call("_shot_" + shot)
		for i: int in 24:  # the fog needs some frames to settle
			await process_frame
		await RenderingServer.frame_post_draw
		var path: String = String(opt["out"]).path_join("vista_%s%s.jpg" % [shot, "" if opt["view"] == "eye" else "_game"])
		vp.get_texture().get_image().save_jpg(path, 0.92)
		print("VISTA ", path)
	quit()


# ------------------------------------------------------------------ the scenes

## The first look: a pumpkin field, barley that never ripens, hedges run wild, the forest's edge in the fog.
func _shot_field() -> void:
	_fields.assign([Rect2(-15, -19, 13, 17), Rect2(5, -24, 15, 20)])
	_ways = [[Vector2(1.5, 14), Vector2(0.5, -8), 1.3], [Vector2(0.5, -8), Vector2(3, -26), 1.3], [Vector2(3, -26), Vector2(-6, -60), 1.4]]
	_base()
	for z: int in 6:
		for x: int in 4:
			_put("pumpkinrow_0%d" % (1 + _rng.randi() % 4), Vector3(-13.2 + x * 3.1, 0, -17.6 + z * 2.9), _rng.randf_range(-8, 8))
	for g: Array in [["pumpkin_04", Vector3(-3.4, 0, 1.0), 0.0], ["pumpkin_08", Vector3(-7.6, 0, 0.6), 60.0], ["pumpkin_03", Vector3(-1.9, 0, 3.2), 120.0], ["pumpkin_05", Vector3(-10, 0, -9), 0.0], ["crabtree_01", Vector3(-5, 0, -24), 0.0], ["crabtree_02", Vector3(8.5, 0, -1), 120.0], ["haw_02", Vector3(-17.5, 0, -7), 0.0], ["crabtree_04", Vector3(4.5, 0, -31), 40.0],
			["croft_house_05", Vector3(-9, 0, -34), 25.0], ["strawman_01", Vector3(-8.6, 0, -10.4), 20.0], ["haw_01", Vector3(21, 0, -15), 0.0], ["cross_sign_01", Vector3(3.6, 0, 0.8), -20.0]]:
		_put(g[0], g[1], g[2])
	_crops(["barley_01", "barley_02", "barley_03", "barley_05", "barley_01"], Rect2(5.5, -23.5, 14, 19), 1.05)
	for i: int in 5:
		_put("hedgerow_0%d" % (1 + i % 6), Vector3(-15.8 + i * 3.9, 0, -20.6), 0.0)
	for i: int in 5:
		_put("hedgerow_0%d" % (1 + (i + 2) % 6), Vector3(20.6, 0, -5.5 - i * 3.9), 90.0)
	_scatter(["gloamspruce_02", "gloamoak_02", "gloamspruce_04", "ashtree_03", "crabtree_05", "alder_02", "deadtree_03"], 90, Rect2(-90, -120, 180, 74), 0.9, 1.25)
	_scatter(["thornbush_01", "bracken_02", "haw_03", "elderbush_02"], 50, Rect2(-40, -60, 80, 60), 0.8, 1.1)
	_grass(Vector2(0, 8))
	_camera(Vector3(0.5, 4.0, 11.5), Vector3(-0.6, 2.3, -14), 56.0)


## Woods, bushes and weeds round a place; trees keep out of `clear`.
func _wild(clear: Rect2, trees: Array = ["gloamspruce_02", "gloamoak_01", "gloamspruce_04", "ashtree_02", "deadtree_01", "blackpine_01", "gloamspruce_01", "yew_02"]) -> void:
	for i: int in 110:
		var p: Vector2 = Vector2(_rng.randf_range(-95, 95), _rng.randf_range(-130, -18))
		if not clear.has_point(p) and _free(p, 1.0):
			_put(trees[i % trees.size()], Vector3(p.x, 0, p.y), _rng.randf_range(0, 360), _rng.randf_range(0.85, 1.2))
	_scatter(["thornbush_01", "elderbush_01", "bracken_02", "dogrose_01", "nettlebed_01", "thornbush_03", "bracken_01", "fieldrock_01"], 70, Rect2(-45, -60, 90, 62), 0.8, 1.1)
	_scatter(["cowparsley_01", "thistle_01", "nettlebed_02", "dockweed_01", "foxglove_02", "darkpoppy_01", "fieldblue_02", "burdock_01", "paleaster_02", "toadstool_01"], 170, Rect2(-28, -34, 56, 44), 0.8, 1.15)


## An abandoned farm: house, barn, yard, windmill in the fog.
func _shot_croft() -> void:
	_fields.assign([Rect2(-22, -9, 13, 11)])
	_ways = [[Vector2(1.5, 14), Vector2(1, -6), 1.3]]
	_yards = [[Vector2(1, -12), 9.0]]
	_base()
	for g: Array in [["croft_house_01", Vector3(-7, 0, -19), 18.0], ["croft_barn_01", Vector3(12, 0, -19), -32.0], ["croft_granary_01", Vector3(-15.5, 0, -14), 60.0], ["postmill_01", Vector3(28, 0, -46), -20.0], ["yard_well_01", Vector3(4.6, 0, -13.5), 20.0], ["yard_cart_02", Vector3(4.6, 0, -6.6), 60.0], ["yard_laundry_01", Vector3(-3.4, 0, -9.6), -14.0],
			["yard_gate_01", Vector3(1.2, 0, -1.4), 0.0], ["yard_wall_01", Vector3(-2.4, 0, -1.3), 0.0], ["yard_wall_05", Vector3(-5.4, 0, -1.2), 0.0], ["yard_wall_06", Vector3(4.9, 0, -1.4), 0.0], ["yard_wall_01", Vector3(7.9, 0, -1.5), 0.0], ["yard_fence_04", Vector3(11, 0, -1.8), -10.0], ["yard_fence_01", Vector3(13.9, 0, -2.4), -12.0],
			["yard_barrels_01", Vector3(7.6, 0, -14.4), 0.0], ["yard_woodpile_01", Vector3(-11.6, 0, -13.0), 60.0], ["gloamoak_02", Vector3(-19, 0, -25), 0.0], ["crabtree_02", Vector3(8.6, 0, 1.6), 0.0], ["yard_plough_02", Vector3(-7.4, 0, 1.6), 50.0], ["strawman_02", Vector3(-14, 0, -4), 30.0], ["hayrick_01", Vector3(19, 0, -9), 0.0], ["yard_chop_01", Vector3(-6.6, 0, -11), 0.0]]:
		_put(g[0], g[1], g[2])
	for z: int in 5:
		for x: int in 4:
			_put(["cabbagerow_0%d", "turniprow_0%d", "cabbagerow_0%d"][z % 3] % (1 + x % 3), Vector3(-20.4 + x * 3.0, 0, -7.8 + z * 2.1), 0.0)
	_wild(Rect2(-24, -44, 62, 60))
	_grass(Vector2(0, 8))
	_camera(Vector3(-1, 4.6, 12.0), Vector3(0.6, 2.8, -14), 58.0)


## The empty village: houses round the green, the feast still laid, the Reeve with a sack over his head.
func _shot_village() -> void:
	_ways = [[Vector2(1.5, 14), Vector2(0, -10), 1.8], [Vector2(0, -10), Vector2(3, -60), 1.6]]
	_yards = [[Vector2(0, -12), 10.5]]
	_base()
	for g: Array in [["thorpe_house_01", Vector3(-14.5, 0, -9), 62.0], ["thorpe_house_02", Vector3(-11, 0, -24), 28.0], ["thorpe_inn_01", Vector3(14.5, 0, -13), -58.0], ["thorpe_shop_01", Vector3(11, 0, -27), -24.0], ["thorpe_house_04", Vector3(-4, 0, -36), 10.0], ["kirk_church_01", Vector3(6, 0, -58), -8.0],
			["thorpe_statue_01", Vector3(0.4, 0, -13.5), 0.0], ["thorpe_feast_01", Vector3(-5.4, 0, -13), 72.0], ["thorpe_well_01", Vector3(5.8, 0, -18.5), 0.0], ["thorpe_stall_01", Vector3(6.6, 0, -7.4), -50.0], ["thorpe_lamp_01", Vector3(-2.8, 0, -4.2), 0.0], ["thorpe_lamp_02", Vector3(4.4, 0, -4.0), 180.0], ["thorpe_notice_01", Vector3(3.8, 0, 1.6), -24.0],
			["yard_cart_01", Vector3(-7.6, 0, -4.2), 130.0], ["yard_barrels_01", Vector3(9.4, 0, -10.4), 0.0], ["gloamoak_01", Vector3(-22, 0, -20), 0.0], ["pumpkin_03", Vector3(-4.2, 0, 1.4), 0.0], ["yard_fence_02", Vector3(-6.6, 0, 1.2), 14.0], ["yard_fence_02", Vector3(-9.7, 0, 1.9), 12.0], ["pumpkin_07", Vector3(-3.2, 0, 2.6), 0.0]]:
		_put(g[0], g[1], g[2])
	_wild(Rect2(-24, -72, 50, 90))
	_lamps([[Vector3(-2.8, 2.4, -4.2), "#ffb050", 1.4, 5.0]])
	_grass(Vector2(0, 8))
	_camera(Vector3(-0.4, 4.4, 12.5), Vector3(0.3, 3.6, -14), 60.0)


## The kirkyard in the late evening.
func _shot_kirk() -> void:
	_ways = [[Vector2(1.0, 14), Vector2(0, -20), 1.1]]
	_base(Vector3(-30, -58, 0), 0.6)
	for g: Array in [["kirk_church_01", Vector3(0.5, 0, -27), 0.0], ["kirk_lychgate_01", Vector3(0.6, 0, -1), 0.0], ["kirk_wall_01", Vector3(-4.4, 0, -1), 0.0], ["kirk_wall_02", Vector3(-9.3, 0, -1), 0.0], ["kirk_wall_01", Vector3(-14.2, 0, -1), 0.0], ["kirk_wall_03", Vector3(5.6, 0, -1), 0.0], ["kirk_wall_01", Vector3(10.6, 0, -1), 0.0], ["kirk_wall_02", Vector3(15.5, 0, -1), 0.0],
			["grave_angel_01", Vector3(-4.6, 0, -9.5), 24.0], ["grave_angel_02", Vector3(6.4, 0, -10), -24.0], ["grave_crypt_01", Vector3(13.5, 0, -17), -42.0], ["grave_crypt_02", Vector3(-15, 0, -17), 40.0], ["grave_open_01", Vector3(3.6, 0, -5.6), 8.0], ["grave_lantern_01", Vector3(-1.9, 0, -4.4), 0.0], ["grave_lantern_02", Vector3(2.2, 0, -12.5), 0.0], ["grave_coffin_01", Vector3(6.4, 0, -5.4), 35.0],
			["yew_02", Vector3(-11.5, 0, -24), 0.0], ["yew_01", Vector3(13, 0, -26), 0.0], ["deadtree_06", Vector3(-13.6, 0, -4.8), 0.0], ["cross_sign_02", Vector3(3.6, 0, 2.4), -20.0]]:
		_put(g[0], g[1], g[2])
	for i: int in 26:
		var p: Vector2 = Vector2(-13 + (i % 7) * 4.2 + _rng.randf_range(-0.6, 0.6), -4.6 - floorf(i / 7.0) * 3.7 + _rng.randf_range(-0.5, 0.5))
		if absf(p.x) > 1.7 and _free(p, 0.9):
			_put(["grave_stone_01", "grave_cross_01", "grave_stone_03", "grave_mound_01", "grave_stone_05", "grave_cross_03", "grave_stone_02", "grave_mound_02", "grave_stone_04", "grave_stone_06"][i % 10], Vector3(p.x, 0, p.y), _rng.randf_range(-12, 12))
	_beast("black_goat", Vector3(9, 0, -7), -40.0)
	_beast("gallows_raven", Vector3(-3.4, 0, 1.2), 30.0)
	_wild(Rect2(-19, -46, 38, 62), ["yew_02", "gloamspruce_02", "deadtree_01", "yew_01", "gloamspruce_04", "deadtree_03", "alder_01"])
	_lamps([[Vector3(-1.9, 1.3, -4.4), "#ffb050", 1.2, 4.5], [Vector3(2.2, 1.3, -12.5), "#ffb050", 1.2, 4.5]])
	_grass(Vector2(0, 8))
	_camera(Vector3(-6.4, 3.9, 6.4), Vector3(1.4, 4.0, -16), 60.0)


## The pumpkin farm at dusk, with its scarecrows.
func _shot_pumpkins() -> void:
	_fields.assign([Rect2(-18, -20, 15, 18), Rect2(4.5, -13, 13, 11)])
	_ways = [[Vector2(1.5, 14), Vector2(0.5, -24), 1.4]]
	_yards = [[Vector2(4, -20), 6.0]]
	_base(Vector3(-28, -58, 0), 0.35)
	for z: int in 6:
		for x: int in 4:
			_put("pumpkinrow_0%d" % (1 + _rng.randi() % 4), Vector3(-15.6 + x * 3.3, 0, -18.4 + z * 2.9), _rng.randf_range(-8, 8))
	for z: int in 3:
		for x: int in 3:
			_put("pumpkinrow_0%d" % (1 + _rng.randi() % 4), Vector3(7.4 + x * 3.3, 0, -11 + z * 3.2), _rng.randf_range(-8, 8))
	for g: Array in [["patch_arch_01", Vector3(1.4, 0, 0.6), 0.0], ["patch_house_01", Vector3(9.5, 0, -25), -24.0], ["patch_shed_01", Vector3(-6, 0, -28), 24.0], ["patch_cart_01", Vector3(4.6, 0, -16.5), 50.0], ["patch_heap_01", Vector3(3.8, 0, -1.0), 0.0], ["patch_stand_01", Vector3(-4.2, 0, 1.8), 24.0], ["patch_totem_01", Vector3(5.4, 0, 1.4), -20.0], ["patch_heap_03", Vector3(-1.8, 0, -21.5), 0.0],
			["patch_lantern_01", Vector3(-1.2, 0, 1.2), 14.0], ["patch_lantern_03", Vector3(3.2, 0, 2.0), -20.0], ["patch_lantern_05", Vector3(-1.4, 0, -5.4), 10.0], ["patch_fence_01", Vector3(-3.6, 0, -0.6), 0.0], ["patch_fence_02", Vector3(-6.7, 0, -0.7), 0.0], ["patch_fence_01", Vector3(-9.8, 0, -0.8), 0.0], ["patch_fence_01", Vector3(7.4, 0, -0.6), 0.0], ["patch_fence_02", Vector3(10.5, 0, -0.7), 0.0],
			["strawman_01", Vector3(-8.2, 0, -7.4), 24.0], ["strawman_04", Vector3(-13, 0, -14), 40.0], ["strawman_06", Vector3(10.4, 0, -7.6), -24.0], ["strawman_08", Vector3(-4.6, 0, -15.6), 10.0], ["postmill_ruin_01", Vector3(-24, 0, -42), 20.0], ["crabtree_03", Vector3(16, 0, -16), 0.0]]:
		_put(g[0], g[1], g[2])
	_beast("field_scarecrow", Vector3(-1.0, 0, -8.5), 14.0)
	_beast("pumpkin_head", Vector3(2.0, 0, 3.6), -8.0)
	_beast("gourd_crawler", Vector3(-3.0, 0, 5.0), 30.0)
	_wild(Rect2(-22, -46, 44, 62))
	_lamps([[Vector3(-1.2, 1.0, 1.6), "#ffa040", 1.4, 4.0], [Vector3(3.2, 1.0, 2.4), "#ffa040", 1.4, 4.0], [Vector3(-1.4, 0.8, -5), "#ffa040", 1.4, 4.0]])
	_grass(Vector2(0, 8))
	_camera(Vector3(0.4, 4.2, 11.6), Vector3(0.4, 3.0, -14), 58.0)


## The camp of the Hexed, their hall and fire.
func _shot_hexed() -> void:
	_ways = [[Vector2(1.0, 14), Vector2(0, -8), 1.6]]
	_yards = [[Vector2(0, -11), 9.5]]
	_base(Vector3(-28, -58, 0), 0.35)
	for g: Array in [["hexed_gate_01", Vector3(0.6, 0, -0.4), 0.0], ["hexed_palisade_01", Vector3(-5.0, 0, -0.4), 0.0], ["hexed_palisade_03", Vector3(-8.0, 0, -0.8), 10.0], ["hexed_palisade_04", Vector3(6.2, 0, -0.4), 0.0], ["hexed_palisade_01", Vector3(9.2, 0, -0.8), -10.0], ["hexed_palisade_02", Vector3(12.0, 0, -1.8), -26.0], ["hexed_palisade_01", Vector3(-10.8, 0, -1.8), 26.0],
			["hexed_hall_01", Vector3(-1, 0, -24), 6.0], ["hexed_fire_01", Vector3(0.6, 0, -10), 0.0], ["hexed_tent_01", Vector3(-9.5, 0, -10), 60.0], ["hexed_tent_02", Vector3(10, 0, -9), -60.0], ["hexed_tent_03", Vector3(11.5, 0, -17), -40.0], ["hexed_effigy_01", Vector3(-7, 0, -17.5), 24.0], ["hexed_effigy_02", Vector3(17, 0, -28), -20.0], ["hexed_watch_01", Vector3(-13.5, 0, -5.5), 20.0],
			["hexed_banner_01", Vector3(-2.8, 0, 1.4), 10.0], ["hexed_banner_02", Vector3(4.2, 0, 1.2), -10.0], ["hexed_rack_01", Vector3(5.6, 0, -13.5), -30.0], ["hexed_loot_01", Vector3(-5.2, 0, -13), 20.0], ["hexed_table_01", Vector3(5.4, 0, -6.2), 70.0], ["hexed_cage_01", Vector3(-5.4, 0, -4.6), 30.0], ["hexed_spikes_01", Vector3(8.0, 0, 2.2), -10.0], ["hexed_bones_01", Vector3(-5.8, 0, 2.4), 10.0]]:
		_put(g[0], g[1], g[2])
	_beast("hexed_farmer", Vector3(-1.6, 0, -8.2), 40.0)
	_beast("hexed_reaper", Vector3(2.8, 0, -8.6), -60.0)
	_beast("hexed_reaper", Vector3(1.6, 0, 3.4), 14.0)
	_beast("hexed_miller", Vector3(-3.4, 0, -11.0), 70.0)
	_wild(Rect2(-18, -40, 38, 54))
	_lamps([[Vector3(0.6, 1.2, -10), "#ff9040", 3.5, 9.0]])
	_grass(Vector2(0, 8))
	_camera(Vector3(0.6, 4.8, 12.2), Vector3(0.4, 3.2, -14), 58.0)


## The threshing floor of the Hollow Reeve below his mill.
func _shot_arena() -> void:
	_ways = [[Vector2(0.6, 16), Vector2(0, -4), 1.6]]
	_yards = [[Vector2(0, -14), 10.5]]
	_base(Vector3(-24, -62, 0), 0.5)
	for g: Array in [["reeve_floor_01", Vector3(0, 0.02, -14), 0.0], ["reeve_mill_01", Vector3(-6.5, 0, -34), 14.0], ["reeve_throne_01", Vector3(3.6, 0, -25.6), -8.0], ["reeve_gate_01", Vector3(0.3, 0, -0.8), 0.0], ["reeve_wall_01", Vector3(-7.2, 0, -2.6), 24.0], ["reeve_wall_02", Vector3(8.0, 0, -2.8), -24.0], ["reeve_pillar_01", Vector3(-10.8, 0, -10), 0.0], ["reeve_pillar_02", Vector3(10.8, 0, -10), 0.0], ["reeve_pillar_03", Vector3(-10, 0, -20), 0.0],
			["reeve_pillar_01", Vector3(10.4, 0, -20), 90.0], ["reeve_effigy_01", Vector3(-13, 0, -15.5), 60.0], ["reeve_effigy_02", Vector3(13.4, 0, -15.5), -60.0], ["reeve_scythes_01", Vector3(8.6, 0, -24), -30.0], ["reeve_sheaf_01", Vector3(-2.2, 0, -24.8), 0.0], ["reeve_lantern_01", Vector3(-4.0, 0, -3.8), 0.0], ["reeve_lantern_02", Vector3(4.8, 0, -4.2), 0.0], ["reeve_roots_01", Vector3(-8.6, 0, -23), 0.0], ["reeve_bell_01", Vector3(14, 0, -23), -40.0], ["deadtree_01", Vector3(19, 0, -26), 0.0], ["deadtree_04", Vector3(-19, 0, -20), 0.0]]:
		_put(g[0], g[1], g[2])
	_beast("hollow_reeve", Vector3(0.8, 0.1, -16.5), 14.0)
	_wild(Rect2(-22, -52, 44, 68), ["deadtree_01", "gloamspruce_02", "gloamspruce_04", "deadtree_03", "yew_02", "blackpine_01"])
	_lamps([[Vector3(-4.0, 1.6, -3.4), "#ffb050", 1.6, 5.0], [Vector3(4.8, 1.6, -3.8), "#ffb050", 1.6, 5.0], [Vector3(-2.2, 1.2, -24), "#ffb050", 1.6, 6.0]])
	_grass(Vector2(0, 8))
	_camera(Vector3(3.6, 3.4, -4.4), Vector3(-1.6, 4.6, -22), 62.0)


## The root cellar put together: pieces 3 m wide, room side -Y of the model (= +Z here), seen from the game camera.
func _shot_cellar() -> void:
	_yards = [[Vector2(0, -6), 60.0]]
	_base(Vector3(-50, -40, 0), 1.0)
	for i: int in 4:
		_put(["cellar_wall_01", "cellar_arch_01", "cellar_wall_02", "cellar_wall_03"][i], Vector3(-4.5 + i * 3.0, 0, -10.4), 0.0)
	for i: int in 3:
		_put(["cellar_wall_02", "cellar_wall_01", "cellar_stairs_01"][i], Vector3(-6.4, 0, -8.5 + i * 3.0), 90.0)
		_put(["cellar_wall_03", "cellar_wall_02", "cellar_wall_01"][i], Vector3(6.4, 0, -8.5 + i * 3.0), -90.0)
	for g: Array in [["cellar_shelf_01", Vector3(-4.4, 0, -9.0), 0.0], ["cellar_roots_01", Vector3(3.4, 0, -8.0), 0.0], ["cellar_eggs_01", Vector3(4.6, 0, -5.0), -30.0], ["cellar_webs_01", Vector3(4.4, 0, -8.8), -20.0], ["yard_barrels_01", Vector3(-4.8, 0, -6.4), 40.0], ["cellar_roots_02", Vector3(-1.6, 0, -4.4), 20.0], ["yard_sacks_01", Vector3(1.4, 0, -9.0), 0.0], ["witch_candles_01", Vector3(0.6, 0, -5.6), 0.0]]:
		_put(g[0], g[1], g[2])
	_beast("giant_spider", Vector3(2.6, 0, -4.4), 20.0)
	_lamps([[Vector3(0.6, 1.4, -5.4), "#ffb050", 4.5, 9.0], [Vector3(-4.6, 1.8, -8.0), "#ffb050", 2.0, 5.0]])
	_camera(Vector3(0.4, 7.6, 1.6), Vector3(0, 0.3, -7.2), 60.0)


## The slate quarry and the clay pit, left in the middle of a day's work.
func _shot_quarry() -> void:
	_ways = [[Vector2(1.5, 14), Vector2(0, -12), 1.6]]
	_yards = [[Vector2(0, -13), 10.0]]
	_base()
	for g: Array in [["quarry_face_01", Vector3(-7, 0, -23), 14.0], ["quarry_adit_01", Vector3(0.6, 0, -24), 0.0], ["quarry_face_02", Vector3(8, 0, -23), -14.0], ["quarry_shed_01", Vector3(10.4, 0, -13), -50.0], ["quarry_crane_01", Vector3(-6.4, 0, -14), 30.0], ["quarry_cart_01", Vector3(0.6, 0, -13.5), 0.0], ["quarry_rails_01", Vector3(0.6, 0, -17), 90.0], ["quarry_rails_01", Vector3(0.6, 0, -14), 90.0], ["quarry_rails_03", Vector3(0.6, 0, -11), -90.0],
			["clay_kiln_01", Vector3(-14, 0, -9), 45.0], ["peat_stack_01", Vector3(5.6, 0, -3.2), 20.0], ["peat_tools_01", Vector3(-4.0, 0, -2.4), -20.0]]:
		_put(g[0], g[1], g[2])
	_wild(Rect2(-20, -34, 40, 50))
	_grass(Vector2(0, 8))
	_camera(Vector3(0, 4.6, 11.0), Vector3(0.4, 2.6, -14), 58.0)


## A hedge witch's cottage at the edge of the wood, dusk.
func _shot_witch() -> void:
	_ways = [[Vector2(3, 14), Vector2(0.5, 2), 0.8], [Vector2(0.5, 2), Vector2(1.5, -10), 0.8]]
	_yards = [[Vector2(4.6, -7), 3.6]]
	_water = [[Vector2(-22, -9), Vector2(-11, -5), 2.6]]
	_base(Vector3(-30, -62, 0), 0.45)
	for g: Array in [["witch_cottage_01", Vector3(0.6, 0, -16), 0.0], ["witch_cauldron_01", Vector3(5.4, 0, -7), 0.0], ["witch_gate_01", Vector3(0.8, 0, -1.6), 0.0], ["witch_fence_01", Vector3(-2.6, 0, -1.8), 0.0], ["witch_fence_02", Vector3(4.2, 0, -1.8), 0.0], ["witch_fence_03", Vector3(-5.8, 0, -2.6), 20.0], ["witch_garden_01", Vector3(-5.4, 0, -8), 30.0], ["witch_garden_03", Vector3(8.6, 0, -4), -20.0],
			["witch_bottletree_01", Vector3(9.4, 0, -11), 0.0], ["witch_drying_01", Vector3(-7.6, 0, -13), 40.0], ["witch_totem_02", Vector3(-3.4, 0, 1.6), 20.0], ["witch_lantern_01", Vector3(2.9, 0, 0.6), 0.0], ["witch_charms_02", Vector3(7.8, 0, 1.4), -20.0], ["witch_brooms_01", Vector3(5.0, 0, -12), 0.0], ["witch_oven_01", Vector3(12.6, 0, -8.6), -45.0], ["witch_stones_01", Vector3(-10, 0, 0.4), 30.0],
			["facetree_02", Vector3(-12, 0, -14.5), 25.0], ["hollowtree_01", Vector3(14.5, 0, -16), -20.0], ["yew_01", Vector3(-6.5, 0, -22), 0.0], ["deadtree_01", Vector3(12, 0, 0.6), 0.0]]:
		_put(g[0], g[1], g[2])
	_beast("hedge_witch", Vector3(-0.2, 0, 3.4), 14.0)
	_beast("black_goat", Vector3(-2.0, 0, -5.4), 60.0)
	_beast("gallows_raven", Vector3(-1.4, 0, 2.6), 30.0)
	_wild(Rect2(-16, -23, 34, 40), ["gloamspruce_02", "yew_02", "gloamspruce_04", "blackpine_02", "deadtree_03", "alder_01", "gloamspruce_01", "gloamoak_03"])
	_scatter(["ghostcap_02", "toadstool_03", "inkcap_02", "bracken_02", "cattail_01", "fairyring_01"], 60, Rect2(-18, -14, 34, 20), 0.9, 1.3)
	_lamps([[Vector3(5.4, 1.0, -7), "#a8e070", 2.2, 6.0], [Vector3(0.6, 2.0, -11.5), "#ffb050", 2.0, 6.0], [Vector3(2.9, 1.6, 0.6), "#a8e070", 0.9, 3.5]])
	_grass(Vector2(0, 8))
	_camera(Vector3(0.6, 4.0, 11.0), Vector3(1.2, 3.3, -14), 58.0)


func _lamps(list: Array) -> void:
	for l: Array in list:
		var o: OmniLight3D = OmniLight3D.new()
		o.light_color = Color(l[1])
		o.light_energy = l[2]
		o.omni_range = l[3]
		o.light_volumetric_fog_energy = 1.2
		o.position = l[0] + Vector3(0, _height(l[0].x, l[0].z), 0)
		_world.add_child(o)


# ------------------------------------------------------------------ ground, light, sky

func _shore(x: float, z: float) -> float:
	var best: float = 999.0
	for s: Array in _water:
		best = minf(best, Vector2(x, z).distance_to(Geometry2D.get_closest_point_to_segment(Vector2(x, z), s[0], s[1])) - s[2])
	return best + sin(x * 0.9 + z * 0.4) * 0.3 + sin(z * 1.3 - x * 0.5) * 0.2


func _height(x: float, z: float) -> float:
	var far: float = clampf((Vector2(x, z).length() - 34.0) / 90.0, 0.0, 1.0)
	var h: float = 0.2 + far * (sin(x * 0.021 + 0.7) * cos(z * 0.026) * 4.0 + 1.0) + sin(x * 0.15 + 1.0) * cos(z * 0.17) * 0.22
	if _water.is_empty():
		return h
	var d: float = _shore(x, z)
	return lerpf(-1.1, lerpf(-0.1, h, smoothstep(0.0, 3.0, d)), smoothstep(-1.6, 0.6, d))


## Metres from the edge of a ploughed field (inside = above zero).
func _tilled(x: float, z: float) -> float:
	var best: float = -99.0
	for r: Rect2 in _fields:
		best = maxf(best, minf(minf(x - r.position.x, r.end.x - x), minf(z - r.position.y, r.end.y - z)))
	return best


func _way(x: float, z: float) -> float:
	var best: float = 0.0
	for s: Array in _ways:
		best = maxf(best, 1.0 - smoothstep(s[2] * 0.7, s[2] * 1.5, Vector2(x, z).distance_to(Geometry2D.get_closest_point_to_segment(Vector2(x, z), s[0], s[1])) + sin(x * 1.7 + z) * 0.25))
	for y: Array in _yards:
		best = maxf(best, 1.0 - smoothstep(y[1] * 0.7, y[1], Vector2(x, z).distance_to(y[0]) + sin(x * 1.3 + z * 0.8) * 0.5))
	return best


func _base(sun_angle: Vector3 = Vector3(-36, -58, 0), night: float = 0.0) -> void:
	var air: float = float(opt["air"]) * (1.0 if opt["view"] == "eye" else 0.4)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation_degrees = sun_angle
	sun.light_color = Color("#e6e6d2").lerp(Color("#9fb4d8"), night)
	sun.light_energy = lerpf(1.7, 0.7, night)
	sun.shadow_enabled = true
	sun.shadow_blur = 3.0
	sun.light_volumetric_fog_energy = 1.3
	sun.directional_shadow_max_distance = 90.0
	_world.add_child(sun)
	var sky_m: ProceduralSkyMaterial = ProceduralSkyMaterial.new()
	sky_m.sky_top_color = Color("#5c6e6e").lerp(Color("#18222e"), night)
	sky_m.sky_horizon_color = Color("#a3b0a4").lerp(Color("#34444a"), night)
	sky_m.ground_horizon_color = Color("#76847a").lerp(Color("#28343a"), night)
	sky_m.ground_bottom_color = Color("#262e26").lerp(Color("#0c1014"), night)
	var env: Environment = Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	env.sky.sky_material = sky_m
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = lerpf(0.75, 0.7, night)
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.3
	env.ssao_enabled = true
	env.ssao_radius = 1.4
	env.ssao_intensity = 2.6
	env.ssao_power = 1.6
	env.glow_enabled = true
	env.glow_intensity = 0.5
	env.glow_bloom = 0.04
	env.glow_hdr_threshold = 1.1
	env.fog_enabled = true
	env.fog_light_color = Color("#8c9c90").lerp(Color("#2c3a40"), night)
	env.fog_density = 0.0125 * air
	env.fog_aerial_perspective = 0.2
	env.fog_sky_affect = 0.92
	env.fog_height = 0.9
	env.fog_height_density = 0.10 * air
	env.volumetric_fog_enabled = true
	env.volumetric_fog_density = 0.006 * air
	env.volumetric_fog_albedo = Color("#c2ccc0")
	env.volumetric_fog_emission = Color("#0d1410")
	env.volumetric_fog_anisotropy = 0.4
	env.volumetric_fog_length = 90.0
	env.volumetric_fog_ambient_inject = 0.5
	env.volumetric_fog_sky_affect = 0.0
	env.adjustment_enabled = true
	env.adjustment_saturation = 0.9
	env.adjustment_contrast = 1.18
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = env
	_world.add_child(we)
	for k: int in 16:  # banks of mist lying over the fields
		var v: FogVolume = FogVolume.new()
		v.shape = RenderingServer.FOG_VOLUME_SHAPE_ELLIPSOID
		v.size = Vector3(_rng.randf_range(12, 26), _rng.randf_range(1.6, 3.4), _rng.randf_range(7, 14))
		v.position = Vector3(_rng.randf_range(-34, 34), _rng.randf_range(0.4, 1.0), _rng.randf_range(-52, -4))
		var fm: FogMaterial = FogMaterial.new()
		fm.density = _rng.randf_range(0.05, 0.13) * air
		fm.albedo = Color("#c8d2c6")
		fm.edge_fade = 0.7
		v.material = fm
		_world.add_child(v)
	_ground()
	if not _water.is_empty():
		var w: MeshInstance3D = MeshInstance3D.new()
		var pm: PlaneMesh = PlaneMesh.new()
		pm.size = Vector2(300, 300)
		w.mesh = pm
		var wm: ShaderMaterial = ShaderMaterial.new()
		wm.shader = WATER
		for p: Array in [["shallow", "#4c5a44"], ["deep", "#141d18"], ["sky", "#8c9a90"]]:
			wm.set_shader_parameter(p[0], Color(p[1]))
		w.material_override = wm
		w.position = Vector3(0, -0.3, -60)
		_world.add_child(w)


func _ground() -> void:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var near: Array[float] = []
	var t: float = 0.0
	while t < 700.0:  # finer near the camera
		near.append(t)
		t += 0.6 + maxf(0.0, t - 36.0) * 0.12
	var axis: Array[float] = []
	for i: int in range(near.size() - 1, 0, -1):
		axis.append(-near[i])
	axis.append_array(near)
	var n: int = axis.size()
	for z: float in axis:
		for x: float in axis:
			var shore: float = 0.0 if _water.is_empty() else 1.0 - smoothstep(0.0, 0.9, _shore(x, z))
			st.set_color(Color(smoothstep(-0.2, 0.7, _tilled(x, z) + sin(x * 1.9 + z * 1.3) * 0.25), _way(x, z), shore))
			st.set_normal(Vector3(_height(x - 0.5, z) - _height(x + 0.5, z), 1.0, _height(x, z - 0.5) - _height(x, z + 0.5)).normalized())
			st.add_vertex(Vector3(x, _height(x, z), z))
	for j: int in n - 1:
		for i: int in n - 1:
			for k: int in [0, 1, n + 1, 0, n + 1, n]:
				st.add_index(j * n + i + k)
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = st.commit()
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = Shader.new()
	m.shader.code = GROUND
	for s: Array in [["a", "fog_grass"], ["b", "dark_grass"], ["c", "cart_track"], ["d", "farm_mud"], ["e", "ploughed_weeds"]]:
		var img: Image = Image.load_from_file(ProjectSettings.globalize_path("res://assets/textures/ground_gloam/%s.png" % s[1]))
		img.generate_mipmaps()
		m.set_shader_parameter(s[0], ImageTexture.create_from_image(img))
	mi.material_override = m
	_world.add_child(mi)


# ------------------------------------------------------------------ models

func _model(name: String) -> Array:
	if not _parts.has(name):
		var out: Array = []
		var doc: GLTFDocument = GLTFDocument.new()
		var state: GLTFState = GLTFState.new()
		var file: String = ProjectSettings.globalize_path((FOREST + name.trim_prefix("ww:") if name.begins_with("ww:") else KIT + name) + ".gltf")
		if FileAccess.file_exists(file) and doc.append_from_file(file, state) == OK:
			var scene: Node = doc.generate_scene(state)
			for mi: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
				for s: int in mi.mesh.get_surface_count():
					mi.mesh.surface_set_material(s, _material(mi.mesh.surface_get_material(s)))
				out.append([mi.mesh, mi.transform])
			scene.free()
		else:
			print("VISTA: no ", name)
		_parts[name] = out
	return _parts[name]


func _material(src: Material) -> Material:
	var key: String = src.resource_name + ("_low" if _low else "")
	if key.contains("glow") or key.contains("metal") or key.contains("gloss"):
		return src
	if not _mats.has(key):
		var leaf: bool = key.contains("foliage")
		var m: ShaderMaterial = ShaderMaterial.new()
		m.shader = FOLIAGE if leaf else SURFACE
		if _low:
			m.set_shader_parameter("up_normal", 0.65)
			m.set_shader_parameter("brightness", 1.3)
		if leaf:
			m.set_shader_parameter("backlight_tint", Color(0.4, 0.5, 0.25))
		else:
			m.set_shader_parameter("roughness", 0.85)
			m.set_shader_parameter("wind_strength", 0.0)
		m.set_shader_parameter("albedo_tex", (src as BaseMaterial3D).albedo_texture)
		_mats[key] = m
	return _mats[key]


func _put(name: String, at: Vector3, yaw: float, k: float = 1.0, stand: bool = true, tall: float = 1.0) -> void:
	var t: Transform3D = Transform3D(Basis(Vector3.UP, deg_to_rad(yaw)).scaled(Vector3(k, k * tall, k)), Vector3(at.x, at.y + (_height(at.x, at.z) if stand and at.y > -0.2 else 0.0), at.z))
	var size: float = 0.0
	for p: Array in _model(name):
		var mi: MeshInstance3D = MeshInstance3D.new()
		mi.mesh = p[0]
		mi.transform = t * (p[1] as Transform3D)
		_world.add_child(mi)
		size = maxf(size, (p[0] as Mesh).get_aabb().size.x)
	if stand and size > 1.6 and not name.contains("wall") and not name.get_slice("_", 0) in ["barley", "pumpkinrow"]:
		_taken.append(Vector3(at.x, at.z, size * 0.3 * k))


func _scatter(names: Array, n: int, area: Rect2, lo: float, hi: float) -> void:
	for i: int in n:
		var p: Vector2 = area.position + Vector2(_rng.randf(), _rng.randf()) * area.size
		if _free(p, 1.0):
			_put(names[i % names.size()], Vector3(p.x, 0, p.y), _rng.randf_range(-30, 30), _rng.randf_range(lo, hi))


## Fills a rectangle with a crop.
func _crops(names: Array, area: Rect2, gap: float) -> void:
	var x: float = area.position.x
	while x < area.end.x:
		var z: float = area.position.y
		while z < area.end.y:
			if _way(x, z) < 0.4 and _free(Vector2(x, z), 0.0, true):
				_put(names[_rng.randi() % names.size()], Vector3(x + _rng.randf_range(-0.12, 0.12), 0, z + _rng.randf_range(-0.12, 0.12)), _rng.randf_range(-30, 30), _rng.randf_range(0.85, 1.1))
			z += gap
		x += gap


func _free(p: Vector2, margin: float, crop: bool = false) -> bool:
	if not _water.is_empty() and _shore(p.x, p.y) < 0.35 + margin * 0.3:
		return false
	if not crop and (_tilled(p.x, p.y) > 0.1 or _way(p.x, p.y) > 0.55):
		return false
	for t: Vector3 in _taken:
		if p.distance_to(Vector2(t.x, t.y)) < t.z:
			return false
	return true


func _grass(eye: Vector2) -> void:
	var kinds: Dictionary = {}
	for name: String in ["ww:grass_01", "ww:grass_02", "ww:grass_03", "ww:grass_04", "ww:clover_02", "ww:grass_tall_05", "ww:grass_tall_01", "ww:grass_tall_02", "ww:grass_tall_03", "foggrass_tall_01", "foggrass_02"]:
		kinds[name] = []
	var names: Array = kinds.keys()
	for i: int in 46000:
		var r: float = pow(_rng.randf(), 1.75) * 90.0
		var a: float = _rng.randf_range(-PI, 0.0) if r > 12.0 else _rng.randf_range(-PI, PI)
		var p: Vector2 = eye + Vector2(cos(a), sin(a)) * r
		if not _free(p, 0.0):
			continue
		var patch: float = sin(p.x * 0.13 + sin(p.y * 0.09) * 2.0) + sin(p.y * 0.17)
		var pick: int = _rng.randi() % 7
		if patch < -0.5:
			pick = 7 + _rng.randi() % 2
		elif patch > 1.45:
			pick = 9 + _rng.randi() % 2
		var near_low: float = 0.75 if r < 7.0 else 1.15
		(kinds[names[pick]] as Array).append(Transform3D(Basis(Vector3.UP, _rng.randf_range(-0.6, 0.6)).scaled(Vector3.ONE * _rng.randf_range(0.6, 1.0) * near_low), Vector3(p.x, _height(p.x, p.y), p.y)))
	_low = true
	for name: String in names:
		for p: Array in _model(name):
			var mm: MultiMesh = MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.mesh = p[0]
			mm.instance_count = kinds[name].size()
			for i: int in mm.instance_count:
				mm.set_instance_transform(i, kinds[name][i] * (p[1] as Transform3D))
			var mi: MultiMeshInstance3D = MultiMeshInstance3D.new()
			mi.multimesh = mm
			_world.add_child(mi)


func _beast(name: String, at: Vector3, yaw: float) -> void:
	var file: String = ProjectSettings.globalize_path(BEASTS + name + ".gltf")
	var doc: GLTFDocument = GLTFDocument.new()
	var state: GLTFState = GLTFState.new()
	if not FileAccess.file_exists(file) or doc.append_from_file(file, state) != OK:
		print("VISTA: no beast ", name)
		return
	var scene: Node3D = doc.generate_scene(state)
	_world.add_child(scene)
	scene.position = Vector3(at.x, _height(at.x, at.z) + at.y, at.z)
	scene.rotation_degrees.y = yaw
	for mi: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):  # as damp and dark as what stands round them
		for i: int in mi.mesh.get_surface_count():
			var m: BaseMaterial3D = mi.get_active_material(i) as BaseMaterial3D
			if m:
				m.albedo_color = m.albedo_color * Color(0.85, 0.85, 0.8)
				m.metallic_specular = 0.15
	var ap: AnimationPlayer = scene.find_child("AnimationPlayer", true, false)
	if ap and ap.get_animation_list().size() > 0:
		var clip: String = ap.get_animation_list()[0]
		for c: String in ap.get_animation_list():
			if c.to_lower().contains("idle"):
				clip = c
		ap.play(clip)
		ap.seek(_rng.randf(), true)


func _birds(at: Vector3, yaw: float) -> void:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for s: float in [-1.0, 1.0]:
		for v: Vector3 in [Vector3(0, 0, 0.25), Vector3(0, 0, -0.25), Vector3(s * 0.9, 0.35, 0), Vector3(s * 0.9, 0.35, 0), Vector3(0.0, 0, -0.2), Vector3(s * 1.9, 0.15, 0.3)]:
			st.add_vertex(v)
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = st.commit()
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = Color(0.1, 0.08, 0.07)
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	mi.material_override = m
	mi.position = at
	mi.rotation = Vector3(0.2, yaw, _rng.randf_range(-0.5, 0.5))
	_world.add_child(mi)


func _camera(at: Vector3, to: Vector3, fov: float) -> void:
	_low = false
	if opt["view"] != "eye":  # the height the game is played from
		at = Vector3(1, 15, 9)
		to = Vector3(1, 0, -6)
	var cam: Camera3D = Camera3D.new()
	cam.fov = fov
	cam.far = 3000.0
	_world.add_child(cam)
	cam.global_position = at
	cam.look_at(to)
	cam.make_current()
