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
const DECOR: String = "res://assets/sprites/decor/"
const FX: String = "res://assets/sprites/fx/"
const BASE_MARGIN: float = 8.0


func _init() -> void:
	print("Generating OATHLESS placeholder art...")
	_soft_shadow()
	_reeds()
	_lily_pad("lily_pad_01", 91, false)
	_lily_pad("lily_pad_02", 92, true)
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


