extends SceneTree
## Generates all placeholder sprites into res://assets/sprites/.
##
## Run from the project folder:
##   godot --headless --path . --script res://tools/art/generate_placeholder_art.gd
##
## Convention: every grounded sprite has its ground contact point at
## (width / 2, height - 8). PropDefinition.base_margin = 8 matches this.
## Deterministic (fixed seeds) – re-running gives identical files.

const Painter: GDScript = preload("res://tools/art/painter.gd")
const PROPS: String = "res://assets/sprites/props/"
const DECOR: String = "res://assets/sprites/decor/"
const CHARS: String = "res://assets/sprites/characters/"
const FX: String = "res://assets/sprites/fx/"
const BASE_MARGIN: float = 8.0


func _init() -> void:
	print("Generating OATHLESS placeholder art...")
	_soft_shadow()
	_tree("tree_01", 11, 1.0, Color(0.20, 0.40, 0.18), Color(0.11, 0.22, 0.13), Color(0.46, 0.62, 0.25), Color(0.36, 0.26, 0.18), false)
	_tree("tree_02", 23, 0.9, Color(0.36, 0.45, 0.17), Color(0.18, 0.27, 0.12), Color(0.70, 0.70, 0.30), Color(0.40, 0.30, 0.20), false)
	_tree("tree_03", 37, 0.95, Color(0.25, 0.44, 0.24), Color(0.12, 0.25, 0.17), Color(0.55, 0.70, 0.35), Color(0.82, 0.80, 0.74), true)
	_bush("bush_01", 51, Color(0.22, 0.40, 0.17), "")
	_bush("bush_02", 52, Color(0.17, 0.34, 0.19), "berries")
	_bush("bush_03", 53, Color(0.28, 0.44, 0.18), "flowers")
	_rock_boulder()
	_rock_cluster()
	_rock_flat()
	_log()
	for i: int in 3:
		_grass_tuft("grass_tuft_%02d" % (i + 1), 70 + i)
	_flowers("flowers_01", 81, Color(0.95, 0.93, 0.86))
	_flowers("flowers_02", 82, Color(0.66, 0.52, 0.86))
	_flowers("flowers_03", 83, Color(0.98, 0.80, 0.30))
	_reeds()
	_pebbles()
	_lily_pad("lily_pad_01", 91, false)
	_lily_pad("lily_pad_02", 92, true)
	_player_views()
	_foot()
	print("Done.")
	quit()


func _base(p: RefCounted) -> Vector2:
	return Vector2(p.width * 0.5, p.height - BASE_MARGIN)


func _soft_shadow() -> void:
	var img: Image = Image.create_empty(128, 64, false, Image.FORMAT_RGBA8)
	for y: int in 64:
		for x: int in 128:
			var d: float = Vector2((x + 0.5 - 64.0) / 64.0, (y + 0.5 - 32.0) / 32.0).length()
			var a: float = pow(1.0 - smoothstep(0.0, 1.0, d), 1.4) * 0.55
			img.set_pixel(x, y, Color(0.02, 0.05, 0.03, a))
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(FX))
	img.save_png(FX + "soft_shadow.png")
	print("  wrote ", FX + "soft_shadow.png")


func _tree(tree_name: String, seed_value: int, s: float, mid: Color, dark: Color,
		light: Color, bark: Color, birch: bool) -> void:
	var p: RefCounted = Painter.new(400, 480, seed_value)
	var base: Vector2 = _base(p)
	p.trunk(base.x, base.y, base.y - 250.0 * s, 46.0 * s, 20.0 * s, bark, birch)
	var cc: Vector2 = Vector2(base.x, base.y - 268.0 * s)
	var cr: Vector2 = Vector2(165.0, 128.0) * s
	# Back, darker clumps.
	for i: int in 12:
		var pos: Vector2 = p.random_in_ellipse(cc + Vector2(0, 10), cr * 0.72)
		p.blob(pos, Vector2.ONE * p.rng.randf_range(40.0, 56.0) * s, dark.lerp(mid, 0.3), 0.65, 0.2, 0.12, 0.05)
	# Mid clumps, lighter towards the top.
	for i: int in 18:
		var pos: Vector2 = p.random_in_ellipse(cc, cr * 0.72)
		var up: float = clampf((cc.y + cr.y - pos.y) / (cr.y * 2.0), 0.0, 1.0)
		p.blob(pos, Vector2.ONE * p.rng.randf_range(32.0, 46.0) * s, dark.lerp(mid, 0.45 + up * 0.55), 0.7, 0.2, 0.12, 0.05)
	# Sunlit clumps biased up-left.
	for i: int in 10:
		var pos: Vector2 = cc + Vector2(p.rng.randf_range(-0.7, 0.25) * cr.x, p.rng.randf_range(-0.85, 0.05) * cr.y)
		p.blob(pos, Vector2.ONE * p.rng.randf_range(20.0, 32.0) * s, mid.lerp(light, 0.55), 0.6, 0.22, 0.15, 0.04)
	# Leaf dabs for painterly texture.
	for i: int in 170:
		var pos: Vector2 = p.random_in_ellipse(cc + Vector2(-0.08 * cr.x, -0.1 * cr.y), cr * 0.66)
		var up: float = clampf((cc.y + cr.y - pos.y) / (cr.y * 2.0), 0.0, 1.0)
		var col: Color = mid.lerp(light, up * 0.9) if p.rng.randf() < 0.7 else dark.lerp(mid, 0.4)
		p.blob(pos, Vector2(p.rng.randf_range(5.0, 9.0), p.rng.randf_range(2.5, 4.5)) * s, col, 0.25, 0.05, 0.5, 0.02, p.rng.randf() * TAU, 0.85)
	p.edge_darken(0.32)
	p.save(PROPS + tree_name + ".png")


func _bush(bush_name: String, seed_value: int, mid: Color, accent: String) -> void:
	var p: RefCounted = Painter.new(220, 160, seed_value)
	var base: Vector2 = _base(p)
	var cc: Vector2 = Vector2(base.x, base.y - 56.0)
	var cr: Vector2 = Vector2(78.0, 40.0)
	var dark: Color = Color(mid.r * 0.55, mid.g * 0.6, mid.b * 0.7)
	var light: Color = mid.lerp(Color(0.75, 0.82, 0.4), 0.5)
	for i: int in 10:
		p.blob(p.random_in_ellipse(cc + Vector2(0, 8), cr * 0.8), Vector2.ONE * p.rng.randf_range(24.0, 32.0), dark, 0.6, 0.2, 0.12, 0.05)
	for i: int in 14:
		var pos: Vector2 = p.random_in_ellipse(cc, cr * 0.8)
		p.blob(pos, Vector2.ONE * p.rng.randf_range(18.0, 27.0), dark.lerp(mid, 0.7), 0.7, 0.22, 0.12, 0.05)
	for i: int in 8:
		var pos: Vector2 = cc + Vector2(p.rng.randf_range(-0.7, 0.3) * cr.x, p.rng.randf_range(-0.9, 0.0) * cr.y)
		p.blob(pos, Vector2.ONE * p.rng.randf_range(12.0, 19.0), mid.lerp(light, 0.6), 0.6, 0.2, 0.15, 0.04)
	for i: int in 90:
		var pos: Vector2 = p.random_in_ellipse(cc + Vector2(-8, -8), cr * 0.9)
		p.blob(pos, Vector2(p.rng.randf_range(4.0, 7.0), p.rng.randf_range(2.0, 3.5)), mid.lerp(light, p.rng.randf()), 0.2, 0.05, 0.5, 0.02, p.rng.randf() * TAU, 0.85)
	if accent == "berries":
		for i: int in 16:
			var pos: Vector2 = p.random_in_ellipse(cc + Vector2(0, -6), cr * 0.75)
			p.blob(pos, Vector2(3.6, 3.6), Color(0.72, 0.12, 0.16), 0.8, 0.0, 0.3, 0.0)
	elif accent == "flowers":
		for i: int in 12:
			var pos: Vector2 = p.random_in_ellipse(cc + Vector2(0, -10), cr * 0.75)
			for k: int in 5:
				var a: float = TAU * k / 5.0
				p.blob(pos + Vector2(cos(a), sin(a)) * 3.2, Vector2(2.6, 2.6), Color(0.97, 0.95, 0.9), 0.3, 0.0, 0.4, 0.0)
			p.blob(pos, Vector2(1.8, 1.8), Color(0.98, 0.78, 0.25), 0.2, 0.0, 0.4, 0.0)
	p.edge_darken(0.3)
	p.save(PROPS + bush_name + ".png")


func _stone(p: RefCounted, center: Vector2, radius: Vector2, col: Color, moss: bool) -> void:
	p.blob(center, radius, col, 0.8, 0.2, 0.06, 0.07)
	p.blob(center + Vector2(-radius.x * 0.15, -radius.y * 0.32), radius * Vector2(0.62, 0.42), col.lerp(Color(0.95, 0.92, 0.82), 0.25), 0.4, 0.22, 0.35, 0.05, 0.0, 0.75)
	# Shaded underside so the stone sits on the ground.
	p.blob(center + Vector2(radius.x * 0.1, radius.y * 0.45), radius * Vector2(0.85, 0.4), col * Color(0.55, 0.55, 0.6), 0.2, 0.15, 0.6, 0.03, 0.0, 0.55)
	if moss:
		for i: int in 9:
			var pos: Vector2 = center + Vector2(p.rng.randf_range(-0.6, 0.4) * radius.x, -radius.y * p.rng.randf_range(0.25, 0.75))
			p.blob(pos, Vector2(p.rng.randf_range(8.0, 16.0), p.rng.randf_range(5.0, 9.0)), Color(0.36, 0.48, 0.18), 0.5, 0.3, 0.35, 0.05, 0.0, 0.9)


func _rock_boulder() -> void:
	var p: RefCounted = Painter.new(190, 150, 61)
	var base: Vector2 = _base(p)
	_stone(p, base + Vector2(0, -52), Vector2(78, 54), Color(0.6, 0.55, 0.47), true)
	p.edge_darken(0.35)
	p.save(PROPS + "rock_01.png")


func _rock_cluster() -> void:
	var p: RefCounted = Painter.new(220, 130, 62)
	var base: Vector2 = _base(p)
	_stone(p, base + Vector2(-40, -44), Vector2(56, 40), Color(0.55, 0.52, 0.46), false)
	_stone(p, base + Vector2(48, -30), Vector2(44, 28), Color(0.6, 0.55, 0.46), true)
	_stone(p, base + Vector2(10, -16), Vector2(30, 18), Color(0.64, 0.6, 0.52), false)
	p.edge_darken(0.35)
	p.save(PROPS + "rock_02.png")


func _rock_flat() -> void:
	var p: RefCounted = Painter.new(150, 100, 63)
	var base: Vector2 = _base(p)
	_stone(p, base + Vector2(0, -26), Vector2(62, 28), Color(0.57, 0.54, 0.45), true)
	p.edge_darken(0.35)
	p.save(PROPS + "rock_03.png")


func _log() -> void:
	var p: RefCounted = Painter.new(230, 100, 64)
	var base: Vector2 = _base(p)
	var bark: Color = Color(0.38, 0.28, 0.19)
	p.blob(base + Vector2(-6, -30), Vector2(96, 24), bark, 0.75, 0.05, 0.08, 0.1)
	for i: int in 14:
		var x: float = p.rng.randf_range(-90.0, 80.0)
		p.blob(base + Vector2(x, -30 + p.rng.randf_range(-12.0, 10.0)), Vector2(p.rng.randf_range(8.0, 18.0), 1.6), bark * Color(0.55, 0.5, 0.5), 0.0, 0.0, 0.5, 0.0, 0.0, 0.7)
	p.blob(base + Vector2(88, -30), Vector2(15, 23), Color(0.72, 0.58, 0.40), 0.5, 0.04, 0.12, 0.05)
	p.blob(base + Vector2(88, -30), Vector2(8, 13), Color(0.58, 0.44, 0.28), 0.3, 0.04, 0.3, 0.03)
	for i: int in 7:
		p.blob(base + Vector2(p.rng.randf_range(-80.0, 60.0), -46 + p.rng.randf_range(-3.0, 4.0)), Vector2(p.rng.randf_range(10.0, 18.0), 6.0), Color(0.36, 0.5, 0.18), 0.5, 0.3, 0.35, 0.05, 0.0, 0.9)
	p.edge_darken(0.35)
	p.save(PROPS + "log_01.png")


func _blades(p: RefCounted, root: Vector2, count: int, min_h: float, max_h: float, spread: float, width_px: float,
		base_col: Color, tip_col: Color) -> Array[Vector2]:
	var tips: Array[Vector2] = []
	for i: int in count:
		var start: Vector2 = root + Vector2(p.rng.randf_range(-spread, spread), p.rng.randf_range(-2.0, 1.0))
		var lean: float = p.rng.randf_range(-0.55, 0.55)
		var h: float = p.rng.randf_range(min_h, max_h)
		var end: Vector2 = start + Vector2(lean * h, -h)
		var ctrl: Vector2 = start.lerp(end, 0.5) + Vector2(-lean * h * 0.3, 0.0)
		p.stroke(start, ctrl, end, width_px * p.rng.randf_range(0.8, 1.2), base_col, tip_col.lerp(base_col, p.rng.randf() * 0.3))
		tips.append(end)
	return tips


func _grass_tuft(tuft_name: String, seed_value: int) -> void:
	var p: RefCounted = Painter.new(80, 70, seed_value)
	_blades(p, _base(p), 13, 22.0, 50.0, 12.0, 3.2, Color(0.15, 0.28, 0.11), Color(0.58, 0.70, 0.30))
	p.save(DECOR + tuft_name + ".png")


func _flowers(flower_name: String, seed_value: int, petal: Color) -> void:
	var p: RefCounted = Painter.new(80, 70, seed_value)
	var tips: Array[Vector2] = _blades(p, _base(p), 7, 18.0, 40.0, 12.0, 2.4, Color(0.15, 0.3, 0.12), Color(0.45, 0.62, 0.26))
	for i: int in mini(4, tips.size()):
		var c: Vector2 = tips[i]
		for k: int in 5:
			var a: float = TAU * k / 5.0 + i
			p.blob(c + Vector2(cos(a), sin(a)) * 3.6, Vector2(3.0, 3.0), petal, 0.35, 0.0, 0.4, 0.0)
		p.blob(c, Vector2(2.0, 2.0), Color(0.95, 0.75, 0.22), 0.3, 0.0, 0.4, 0.0)
	p.save(DECOR + flower_name + ".png")


func _reeds() -> void:
	var p: RefCounted = Painter.new(100, 150, 85)
	var base: Vector2 = _base(p)
	_blades(p, base, 14, 55.0, 118.0, 14.0, 2.8, Color(0.2, 0.3, 0.12), Color(0.6, 0.66, 0.32))
	for i: int in 3:
		var x: float = base.x + (i - 1) * 11.0
		var top: Vector2 = Vector2(x + (i - 1) * 6.0, base.y - 108.0 + i * 8.0)
		p.stroke(Vector2(x, base.y), Vector2(x, base.y - 50.0), top, 1.8, Color(0.28, 0.34, 0.14), Color(0.42, 0.46, 0.2))
		p.blob(top + Vector2(0, 8), Vector2(3.8, 11.0), Color(0.42, 0.27, 0.15), 0.7, 0.02, 0.2, 0.03)
	p.save(DECOR + "reeds_01.png")


func _pebbles() -> void:
	var p: RefCounted = Painter.new(64, 40, 87)
	for i: int in 6:
		var pos: Vector2 = Vector2(p.rng.randf_range(12.0, 52.0), p.rng.randf_range(14.0, 30.0))
		p.blob(pos, Vector2(p.rng.randf_range(4.0, 8.0), p.rng.randf_range(3.0, 5.0)), Color(0.6, 0.58, 0.53), 0.8, 0.15, 0.15, 0.05)
	p.save(DECOR + "pebbles_01.png")


func _lily_pad(pad_name: String, seed_value: int, flower: bool) -> void:
	var p: RefCounted = Painter.new(64, 48, seed_value)
	var c: Vector2 = Vector2(32, 24)
	p.blob(c, Vector2(26, 17), Color(0.3, 0.5, 0.22), 0.6, 0.05, 0.12, 0.05)
	p.erase_wedge(c, -0.35, 0.05)
	if flower:
		for k: int in 6:
			var a: float = TAU * k / 6.0
			p.blob(c + Vector2(-6, -2) + Vector2(cos(a) * 4.5, sin(a) * 3.0), Vector2(4.0, 3.0), Color(0.96, 0.78, 0.84), 0.4, 0.0, 0.35, 0.0, a)
		p.blob(c + Vector2(-6, -2), Vector2(2.4, 2.0), Color(0.98, 0.84, 0.3), 0.3, 0.0, 0.4, 0.0)
	p.edge_darken(0.25, 1)
	p.save(DECOR + pad_name + ".png")


# ---------------------------------------------------------------- player

const CLOAK: Color = Color(0.27, 0.34, 0.25)
const CLOAK_DARK: Color = Color(0.2, 0.25, 0.19)
const SKIN: Color = Color(0.92, 0.74, 0.58)
const SCARF: Color = Color(0.74, 0.2, 0.16)
const PACK: Color = Color(0.46, 0.32, 0.2)
const EYE: Color = Color(0.12, 0.09, 0.08)


func _player_views() -> void:
	# Front (facing down).
	var p: RefCounted = Painter.new(96, 128, 101)
	p.blob(Vector2(48, 100), Vector2(25, 16), CLOAK_DARK, 0.6, 0.05, 0.12, 0.03)
	p.blob(Vector2(48, 86), Vector2(22, 26), CLOAK, 0.7, 0.05, 0.1, 0.03)
	p.blob(Vector2(26, 86), Vector2(7, 15), CLOAK_DARK, 0.6, 0.05, 0.15, 0.02)
	p.blob(Vector2(70, 86), Vector2(7, 15), CLOAK_DARK, 0.6, 0.05, 0.15, 0.02)
	p.blob(Vector2(26, 101), Vector2(5, 5), SKIN, 0.5, 0.0, 0.2, 0.0)
	p.blob(Vector2(70, 101), Vector2(5, 5), SKIN, 0.5, 0.0, 0.2, 0.0)
	p.blob(Vector2(48, 92), Vector2(18, 3), PACK, 0.4, 0.0, 0.3, 0.0)
	p.blob(Vector2(48, 49), Vector2(21, 21), CLOAK_DARK, 0.7, 0.04, 0.1, 0.03)
	p.blob(Vector2(48, 55), Vector2(12, 11), SKIN, 0.55, 0.02, 0.2, 0.02)
	p.blob(Vector2(43, 55), Vector2(2.0, 2.6), EYE, 0.0, 0.0, 0.3, 0.0)
	p.blob(Vector2(53, 55), Vector2(2.0, 2.6), EYE, 0.0, 0.0, 0.3, 0.0)
	p.blob(Vector2(48, 70), Vector2(19, 7), SCARF, 0.6, 0.06, 0.15, 0.03)
	p.edge_darken(0.35, 1)
	p.save(CHARS + "player_down.png")

	# Back (facing up).
	p = Painter.new(96, 128, 102)
	p.blob(Vector2(48, 100), Vector2(25, 16), CLOAK_DARK, 0.6, 0.05, 0.12, 0.03)
	p.blob(Vector2(48, 86), Vector2(22, 26), CLOAK, 0.7, 0.05, 0.1, 0.03)
	p.blob(Vector2(26, 86), Vector2(7, 15), CLOAK_DARK, 0.6, 0.05, 0.15, 0.02)
	p.blob(Vector2(70, 86), Vector2(7, 15), CLOAK_DARK, 0.6, 0.05, 0.15, 0.02)
	p.blob(Vector2(48, 69), Vector2(15, 5), SCARF, 0.5, 0.05, 0.2, 0.02)
	p.blob(Vector2(48, 85), Vector2(16, 19), PACK, 0.75, 0.06, 0.1, 0.04)
	p.blob(Vector2(48, 67), Vector2(18, 6), Color(0.78, 0.7, 0.55), 0.6, 0.03, 0.15, 0.03)
	p.blob(Vector2(48, 49), Vector2(21, 21), CLOAK_DARK, 0.7, 0.04, 0.1, 0.03)
	p.edge_darken(0.35, 1)
	p.save(CHARS + "player_up.png")

	# Profile (facing right; flipped in-game for left).
	p = Painter.new(96, 128, 103)
	p.blob(Vector2(29, 84), Vector2(10, 18), PACK, 0.75, 0.06, 0.12, 0.04)
	p.blob(Vector2(46, 100), Vector2(21, 16), CLOAK_DARK, 0.6, 0.05, 0.12, 0.03)
	p.blob(Vector2(46, 86), Vector2(18, 26), CLOAK, 0.7, 0.05, 0.1, 0.03)
	p.blob(Vector2(31, 74), Vector2(9, 4), SCARF, 0.5, 0.05, 0.2, 0.02, 0.5)
	p.blob(Vector2(48, 70), Vector2(16, 7), SCARF, 0.6, 0.06, 0.15, 0.03)
	p.blob(Vector2(45, 50), Vector2(20, 20), CLOAK_DARK, 0.7, 0.04, 0.1, 0.03)
	p.blob(Vector2(55, 55), Vector2(9, 10), SKIN, 0.55, 0.02, 0.2, 0.02)
	p.blob(Vector2(59, 54), Vector2(2.0, 2.6), EYE, 0.0, 0.0, 0.3, 0.0)
	p.blob(Vector2(52, 88), Vector2(6, 15), CLOAK_DARK, 0.6, 0.05, 0.15, 0.02)
	p.blob(Vector2(54, 102), Vector2(5, 5), SKIN, 0.5, 0.0, 0.2, 0.0)
	p.edge_darken(0.35, 1)
	p.save(CHARS + "player_side.png")


func _foot() -> void:
	var p: RefCounted = Painter.new(24, 16, 104)
	p.blob(Vector2(12, 8), Vector2(8, 5), Color(0.26, 0.18, 0.12), 0.7, 0.05, 0.2, 0.02)
	p.save(CHARS + "player_foot.png")
