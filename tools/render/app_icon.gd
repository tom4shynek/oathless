extends SceneTree
## The icon of the game in the Dock and the taskbar: the golden emblem (assets/title/emblem_ring_gold.png) on a dark
## rounded plate → icon.png. No window needed; then re-import.
## Godot --headless --path . --script res://tools/render/app_icon.gd

const SIDE: int = 1024
## The plate leaves the margin that icons on a Mac have.
const PLATE: float = 824.0
const ROUND: float = 186.0
const TALL: int = 730


func _initialize() -> void:
	var out: Image = Image.create_empty(SIDE, SIDE, false, Image.FORMAT_RGBA8)
	var mid: Vector2 = Vector2(SIDE, SIDE) * 0.5
	for y: int in SIDE:
		for x: int in SIDE:
			var p: Vector2 = Vector2(x + 0.5, y + 0.5) - mid
			var q: Vector2 = p.abs() - Vector2.ONE * (PLATE * 0.5 - ROUND)
			var d: float = q.max(Vector2.ZERO).length() + minf(maxf(q.x, q.y), 0.0) - ROUND  # < 0 = inside
			if d > 1.0:
				continue
			var lit: float = clampf(1.0 - (p - Vector2(0, 40)).length() / 470.0, 0.0, 1.0)
			var c: Color = Color(0.05, 0.047, 0.038).lerp(Color(0.25, 0.18, 0.09), lit * lit * (3.0 - 2.0 * lit))
			var edge: float = clampf(1.0 - absf(d + 7.0) / 5.0, 0.0, 1.0)  # a hairline of gold
			c = c.lerp(Color(0.72, 0.53, 0.27), edge * (0.75 - 0.35 * (p.y / PLATE + 0.5)))
			c.a = clampf(0.5 - d, 0.0, 1.0)
			out.set_pixel(x, y, c)
	var sign: Image = Image.load_from_file(ProjectSettings.globalize_path("res://assets/title/emblem_ring_gold.png"))
	sign.convert(Image.FORMAT_RGBA8)
	sign.adjust_bcs(1.35, 1.05, 1.05)  # small, it would drown in the dark
	sign = sign.get_region(sign.get_used_rect())
	sign.resize(roundi(float(TALL) * sign.get_width() / sign.get_height()), TALL, Image.INTERPOLATE_LANCZOS)
	out.blend_rect(sign, Rect2i(Vector2i.ZERO, sign.get_size()), Vector2i(mid) - sign.get_size() / 2)
	out.save_png(ProjectSettings.globalize_path("res://icon.png"))
	quit()
