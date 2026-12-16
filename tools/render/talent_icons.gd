extends "res://tools/render/item_icons.gd"
## Round pictures of the talents, composed of our own models: a glow of the
## branch's colour, the thing itself with a halo, and a stroke of light, sparks
## or lightning over it → assets/icons/talents/<talent id>.png (192 px). Needs a window:
##   Godot --path . --always-on-top --script res://tools/render/talent_icons.gd [-- --only=heavy_hand]

const OUT: int = 192
const CANVAS: int = 768
const COLORS: Dictionary = {
	"warrior": [Color("#e0642c"), Color("#3a0f0a"), Color("#ffc27a")],
	"ranger": [Color("#3f9fd0"), Color("#0a1c34"), Color("#bfeaff")],
	"survivor": [Color("#86b23c"), Color("#14260f"), Color("#f0f3a0")],
}
## talent -> [branch, effect, [model, size (1 = fills the circle), turn in degrees, x, y, mirrored]...]
const PICTURES: Dictionary = {
	"heavy_hand": ["warrior", "impact", ["iron_sword", 1.15, 0.0, 0.02, 0.0, false]],
	"thick_skin": ["warrior", "none", ["bear_hide", 1.05, 0.0, 0.0, 0.02, false]],
	"wide_swing": ["warrior", "arc", ["axe", 0.95, 12.0, 0.04, 0.04, false]],
	"ram": ["warrior", "rings", ["reinforced_shield", 0.86, -14.0, 0.0, 0.0, false]],
	"shield_wall": ["warrior", "none", ["iron_shield", 0.72, -16.0, -0.2, 0.03, false], ["iron_shield", 0.72, 16.0, 0.2, 0.03, true], ["iron_shield", 0.92, 0.0, 0.0, 0.02, false]],
	"battle_rhythm": ["warrior", "sparks", ["copper_sword", 0.98, 0.0, 0.0, 0.0, false], ["copper_sword", 0.98, 0.0, 0.0, 0.0, true]],
	"blood_price": ["warrior", "drops", ["guardians_heart", 0.95, 0.0, 0.0, 0.0, false]],
	"finisher": ["warrior", "slash", ["bear_claw_dagger", 1.05, 0.0, 0.0, 0.0, false]],
	"oathless_fury": ["warrior", "fire", ["forestblade", 1.2, -45.0, 0.0, -0.04, false]],
	"fleet_foot": ["ranger", "speed", ["hunter_boots", 0.92, -8.0, 0.04, 0.0, false]],
	"storm_touched": ["ranger", "bolt", ["wand", 1.1, 0.0, 0.0, 0.0, true]],
	"slip_away": ["ranger", "speed", ["feather", 1.0, 20.0, 0.0, 0.0, false]],
	"keen_eye": ["ranger", "sight", ["hunter_hood", 1.0, 0.0, 0.0, 0.05, false]],
	"far_reach": ["ranger", "speed", ["iron_arrow", 1.15, 0.0, 0.0, 0.0, false]],
	"wolfs_run": ["ranger", "speed", ["wolf_pelt", 1.05, 0.0, 0.0, 0.0, false]],
	"quick_hands": ["ranger", "sparks", ["wand", 1.0, 0.0, 0.0, 0.0, false], ["shaman_wand", 1.0, 0.0, 0.0, 0.0, true]],
	"cruel_aim": ["ranger", "slash", ["poison_arrow", 1.1, 0.0, 0.0, 0.0, true], ["iron_arrow", 1.1, 0.0, 0.0, 0.0, false]],
	"forked_lightning": ["ranger", "fork", ["crystal_shard", 0.86, 0.0, 0.0, 0.1, false]],
	"practised_hands": ["survivor", "impact", ["axe", 0.98, 0.0, 0.0, 0.0, false], ["pickaxe", 0.98, 0.0, 0.0, 0.0, true]],
	"gatherer": ["survivor", "leaves", ["wild_berry", 1.02, 0.0, 0.0, 0.0, false]],
	"prospector": ["survivor", "sparks", ["iron_ore", 0.72, 0.0, 0.0, 0.2, false], ["pickaxe", 0.98, 0.0, 0.0, -0.1, false]],
	"quick_learner": ["survivor", "rings", ["explorers_map", 1.0, 0.0, 0.0, 0.0, false]],
	"hearty_meals": ["survivor", "leaves", ["raw_meat", 0.95, -10.0, 0.0, 0.0, false]],
	"magpie": ["survivor", "sparks", ["coin", 1.0, 0.0, 0.0, 0.05, false]],
	"deep_breath": ["survivor", "leaves", ["spirit_bloom", 1.0, 0.0, 0.0, 0.0, false]],
	"bitter_blood": ["survivor", "drops", ["venom_sac", 0.95, 0.0, 0.0, 0.0, false]],
	"second_wind": ["survivor", "rings", ["treant_core", 1.0, 0.0, 0.0, 0.0, false]],
}

var _cache: Dictionary[String, ImageTexture] = {}
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()


func _run() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			only = a.trim_prefix("--only=").split(",")
	sheet_name = "icons"
	models = {}
	for kit: Dictionary in [HAND, ITEMS, MATERIALS, WEAPONS, ARMOR, FINDS, CHESTS, PLANTS]:
		models.merge(kit)
	cell = Vector2i.ONE * SIZE * SUPER
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://assets/icons/talents"))
	for id: String in PICTURES:
		if only.is_empty() or only.has(id):
			(await _picture(id)).save_png(ProjectSettings.globalize_path("res://assets/icons/talents/%s.png" % id))
	print("Talent icons done")
	quit()


func _picture(id: String) -> Image:
	var spec: Array = PICTURES[id]
	var colors: Array = COLORS[spec[0]]
	_rng.seed = hash(id)
	var vp: SubViewport = SubViewport.new()
	vp.size = Vector2i(CANVAS, CANVAS)
	vp.transparent_bg = true
	vp.msaa_2d = Viewport.MSAA_4X
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var ground: ColorRect = ColorRect.new()
	ground.size = Vector2(CANVAS, CANVAS)
	ground.material = _shaded("talent_ground", {"glow": colors[0], "deep": colors[1], "seed": _rng.randf() * 20.0})
	vp.add_child(ground)
	var behind: Node2D = Node2D.new()
	behind.draw.connect(_effect.bind(behind, spec[1], colors[2], false))
	vp.add_child(behind)
	for part: Array in spec.slice(2):
		if not _cache.has(part[0]):
			var im: Image = await _icon(part[0], 512)
			im.generate_mipmaps()
			_cache[part[0]] = ImageTexture.create_from_image(im)
		for layer: String in ["halo", "shade", "model"]:
			var s: Sprite2D = Sprite2D.new()
			s.texture = _cache[part[0]]
			s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
			s.position = Vector2(0.5 + part[3] * 0.5, 0.5 + part[4] * 0.5) * CANVAS
			s.rotation_degrees = part[2]
			s.scale = Vector2(-1.0 if part[5] else 1.0, 1.0) * CANVAS * 0.8 * float(part[1]) / 512.0
			if layer == "halo":
				s.material = _shaded("talent_halo", {"glow": Color(colors[2], 0.85)})
			elif layer == "shade":
				s.position += Vector2(10, 16)
				s.modulate = Color(0, 0, 0, 0.55)
			else:
				s.modulate = Color(1.28, 1.25, 1.2)
			vp.add_child(s)
	var over: Node2D = Node2D.new()
	var add: CanvasItemMaterial = CanvasItemMaterial.new()
	add.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	over.material = add
	over.draw.connect(_effect.bind(over, spec[1], colors[2], true))
	vp.add_child(over)
	for f: int in 5:
		await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = vp.get_texture().get_image()
	vp.queue_free()
	image.convert(Image.FORMAT_RGBA8)
	var c: float = CANVAS * 0.5
	for y: int in CANVAS:  # round, a little darker at the rim
		for x: int in CANVAS:
			var r: float = Vector2(x + 0.5 - c, y + 0.5 - c).length() / c
			var p: Color = image.get_pixel(x, y).darkened(0.55 * smoothstep(0.72, 1.0, r))
			p.a = 1.0 if r < 1.0 else 0.0
			image.set_pixel(x, y, p)
	image.resize(OUT, OUT, Image.INTERPOLATE_LANCZOS)
	return image


func _shaded(shader: String, values: Dictionary) -> ShaderMaterial:
	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = load("res://assets/shaders/ui/%s.gdshader" % shader)
	for key: String in values:
		mat.set_shader_parameter(key, values[key])
	return mat


## Light round and over the thing. `front` = the layer above it (added to the picture).
func _effect(ci: Node2D, kind: String, color: Color, front: bool) -> void:
	_rng.seed = hash(kind) + 5
	var c: Vector2 = Vector2.ONE * CANVAS * 0.5
	match kind:
		"arc":
			if front:
				_crescent(ci, c + Vector2(-30, 40), 300.0, -2.7, 0.35, 62.0, Color(color, 0.75))
		"slash":
			if front:
				for k: int in 3:
					_streak(ci, c + Vector2(-190 + k * 90, -250 + k * 30), c + Vector2(40 + k * 90, 240 + k * 10), 20.0, Color(color, 0.7))
		"impact":
			if front:
				var at: Vector2 = c + Vector2(165, -165)
				for k: int in 11:
					var a: float = TAU * k / 11.0 + 0.2
					_streak(ci, at + Vector2.from_angle(a) * 20.0, at + Vector2.from_angle(a) * _rng.randf_range(90.0, 190.0), 13.0, Color(color, 0.75))
				ci.draw_circle(at, 26.0, Color(color, 0.8))
		"rings":
			if not front:
				for k: int in 3:
					ci.draw_arc(c, 235.0 + k * 48.0, 0.0, TAU, 96, Color(color, 0.55 - k * 0.14), 11.0 - k * 2.0, true)
		"speed":
			if not front:
				for k: int in 13:
					var y: float = 120.0 + k * 45.0
					var x: float = _rng.randf_range(20.0, 160.0)
					_streak(ci, Vector2(x, y + 60.0), Vector2(x + _rng.randf_range(260.0, 520.0), y - 40.0), 9.0, Color(color, _rng.randf_range(0.25, 0.65)))
		"sparks":
			if front:
				for k: int in 9:
					_star(ci, c + Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(110.0, 320.0), _rng.randf_range(22.0, 62.0), Color(color, 0.9))
		"bolt", "fork":
			if front:
				_lightning(ci, c + Vector2(-150, -330), c + Vector2(40, 60), color)
				_lightning(ci, c + Vector2(190, -320), c + Vector2(20, 30), color)
				if kind == "fork":
					_lightning(ci, c + Vector2(0, 60), c + Vector2(-260, 270), color)
					_lightning(ci, c + Vector2(0, 60), c + Vector2(260, 260), color)
		"drops":
			if front:
				for k: int in 6:
					var at: Vector2 = c + Vector2(-240 + k * 96, 170 + 70 * sin(k * 2.3))
					ci.draw_circle(at, 13.0 + 7.0 * (k % 3), Color(color, 0.5))
					ci.draw_circle(at - Vector2(4, 5), 5.0, Color(1, 1, 1, 0.7))
		"leaves":
			if not front:
				for k: int in 14:
					var a: float = TAU * k / 14.0 + 0.1
					var at: Vector2 = c + Vector2.from_angle(a) * _rng.randf_range(250.0, 330.0)
					_crescent(ci, at, 34.0, a, a + 2.4, 22.0, Color(color, 0.55))
		"fire":
			for k: int in 26 if not front else 8:
				var x: float = _rng.randf_range(-240.0, 240.0)
				var h: float = _rng.randf_range(230.0, 520.0) * (1.0 - absf(x) / 420.0)
				var base: Vector2 = c + Vector2(x * 1.5, 390.0)
				var tint: Color = Color("#ff7a1e") if k % 3 else Color("#ffd76a")
				var sway: float = _rng.randf_range(-40.0, 40.0)
				var w: float = _rng.randf_range(22.0, 46.0)
				ci.draw_colored_polygon(PackedVector2Array([base + Vector2(-w, 0), base + Vector2(-w * 0.8 + sway * 0.3, -h * 0.45), base + Vector2(sway, -h),
					base + Vector2(w * 0.7 + sway * 0.5, -h * 0.4), base + Vector2(w, 0)]), Color(tint, 0.34 if not front else 0.22))
		"sight":
			if front:
				for k: int in 4:
					var d: Vector2 = Vector2.from_angle(TAU * k / 4.0)
					ci.draw_line(c + d * 215.0, c + d * 330.0, Color(color, 0.8), 9.0, true)
				ci.draw_arc(c, 262.0, 0.0, TAU, 96, Color(color, 0.65), 8.0, true)


func _streak(ci: Node2D, a: Vector2, b: Vector2, width: float, color: Color) -> void:
	var side: Vector2 = (b - a).normalized().orthogonal() * width
	var mid: Vector2 = a.lerp(b, 0.55)
	ci.draw_polygon(PackedVector2Array([a, mid + side, b, mid - side]), PackedColorArray([Color(color, 0.0), color, Color(1, 1, 1, color.a), color]))


func _star(ci: Node2D, at: Vector2, r: float, color: Color) -> void:
	for k: int in 4:
		_streak(ci, at - Vector2.from_angle(k * PI * 0.5) * r * 0.1, at + Vector2.from_angle(k * PI * 0.5) * r, r * 0.12, color)
	ci.draw_circle(at, r * 0.16, Color(1, 1, 1, 0.9))


func _crescent(ci: Node2D, at: Vector2, radius: float, from: float, to: float, width: float, color: Color) -> void:
	const N: int = 28
	for k: int in N:
		var quad: PackedVector2Array = []
		for e: Array in [[k, 0.0], [k + 1, 0.0], [k + 1, 1.0], [k, 1.0]]:
			var f: float = float(e[0]) / N
			quad.append(at + Vector2.from_angle(lerpf(from, to, f)) * (radius - width * sin(f * PI) * (1.0 - float(e[1]))))
		if quad[0].distance_to(quad[3]) + quad[1].distance_to(quad[2]) > 1.0:
			ci.draw_polygon(quad, PackedColorArray([Color(color, 0.0), Color(color, 0.0), Color(1, 1, 1, color.a), Color(1, 1, 1, color.a)]))


func _lightning(ci: Node2D, a: Vector2, b: Vector2, color: Color) -> void:
	var line: PackedVector2Array = [a]
	var side: Vector2 = (b - a).normalized().orthogonal()
	for k: int in range(1, 8):
		line.append(a.lerp(b, k / 8.0) + side * _rng.randf_range(-42.0, 42.0))
	line.append(b)
	for w: Array in [[34.0, 0.12], [18.0, 0.3], [8.0, 0.95]]:
		ci.draw_polyline(line, Color(color if w[0] > 10.0 else Color.WHITE, w[1]), w[0], true)
