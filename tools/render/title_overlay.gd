extends Control
## What lies over the pictures in the proposals: the logo, the menu, the loading screens.

const TITLE: Color = Color(0.98, 0.9, 0.7)
const ITEMS: PackedStringArray = ["New Game", "Continue", "Load Game"]
var art: String = ""  # folder with the logos


func _init(p_art: String) -> void:
	art = p_art
	size = Vector2(1920, 1080)


func picture(file: String, at: Vector2, width: float, alpha: float = 1.0) -> TextureRect:
	var im: Image = Image.load_from_file("%s/%s.png" % [art, file])
	var bytes: int = im.get_width()
	im.generate_mipmaps()
	var t: TextureRect = TextureRect.new()
	t.texture = ImageTexture.create_from_image(im)
	t.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.size = Vector2(width, width * im.get_height() / bytes)
	t.position = at
	t.modulate.a = alpha
	add_child(t)
	return t


## The logo over a soft dark cloud, so that it reads on any picture.
func logo_at(style: String, at: Vector2, width: float, cloud: float = 0.6) -> void:
	var h: float = width * 0.29
	if cloud > 0.0:
		shadow(Vector2(0.5, 0.5), Vector2(0.5, 0.0), Color(0, 0, 0, cloud), Rect2(at.x - width * 0.22, at.y - h * 0.75, width * 1.44, h * 2.5), true)
	var light: float = {"steel": 1.5, "stone": 1.5, "bronze": 1.55, "gold": 1.25}.get(style, 1.0)
	picture("logo_" + style, at, width).self_modulate = Color(light, light, light)


func shadow(from: Vector2, to: Vector2, color: Color, rect: Rect2 = Rect2(0, 0, 1920, 1080), radial: bool = false) -> void:
	var g: GradientTexture2D = GradientTexture2D.new()
	var ramp: Gradient = Gradient.new()
	ramp.set_color(0, color)
	ramp.set_color(1, Color(color, 0.0))
	if radial:
		ramp.add_point(0.45, Color(color, color.a * 0.5))
	g.gradient = ramp
	g.fill_from = from
	g.fill_to = to
	if radial:
		g.fill = GradientTexture2D.FILL_RADIAL
	g.width = 512
	g.height = 512
	var t: TextureRect = TextureRect.new()
	t.texture = g
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.position = rect.position
	t.size = rect.size
	add_child(t)


func words(text: String, at: Rect2, font_size: int, color: Color, align: HorizontalAlignment = HORIZONTAL_ALIGNMENT_LEFT, serif: bool = true) -> Label:
	var l: Label = UiStyle.text(text, font_size, color, serif)
	l.add_theme_constant_override("outline_size", 0)
	l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.7))
	l.add_theme_constant_override("shadow_offset_y", 2)
	l.add_theme_constant_override("shadow_outline_size", 6 if font_size > 20 else 0)
	l.horizontal_alignment = align
	l.position = at.position
	l.size = at.size
	if at.size.y > font_size * 2.6:
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	add_child(l)
	return l


func drawing(what: Callable) -> Control:
	var c: Control = Control.new()
	c.size = size
	c.draw.connect(func() -> void: what.call(c))
	add_child(c)
	return c


# ---------------------------------------------------------------- the menus

func menu(style: String, logo: String, glow: Color) -> void:
	match style:
		"left": _menu_left(logo, glow)
		"centre": _menu_centre(logo, glow)
		"panel": _menu_panel(logo, glow)
		"boxes": _menu_boxes(logo, glow)
	words("v0.1  ·  Wildwood", Rect2(1560, 1034, 330, 26), 16, Color(1, 1, 1, 0.45), HORIZONTAL_ALIGNMENT_RIGHT)


## Words only, down the left side; a line of light behind the chosen one.
func _menu_left(logo: String, glow: Color) -> void:
	shadow(Vector2(0, 0.5), Vector2(0.62, 0.5), Color(0, 0, 0, 0.72))
	logo_at(logo, Vector2(88, 120), 660)
	for i: int in 3:
		var y: float = 520.0 + i * 84.0
		if i == 0:
			shadow(Vector2(0, 0.5), Vector2(1, 0.5), Color(glow, 0.30), Rect2(118, y - 8, 480, 62))
			drawing(func(c: Control) -> void:
				UiStyle.draw_diamond(c, Vector2(118, y + 23), 9.0, glow, Color(1, 1, 1, 0.8))
				c.draw_line(Vector2(130, y + 54), Vector2(480, y + 54), Color(glow, 0.5), 1.5))
		words(ITEMS[i], Rect2(152, y - 4, 500, 54), 40 if i == 0 else 36, Color.WHITE if i == 0 else Color(0.93, 0.89, 0.8, 0.62))


## The name on top in the middle, the menu in a row at the bottom.
func _menu_centre(logo: String, glow: Color) -> void:
	shadow(Vector2(0.5, 0), Vector2(0.5, 0.5), Color(0, 0, 0, 0.6))
	shadow(Vector2(0.5, 1), Vector2(0.5, 0.62), Color(0, 0, 0, 0.8))
	logo_at(logo, Vector2(500, 40), 920)
	for i: int in 3:
		var x: float = 480.0 + i * 320.0
		if i == 0:
			shadow(Vector2(0.5, 1), Vector2(0.5, 0), Color(glow, 0.28), Rect2(x + 10, 918, 300, 66))
		words(ITEMS[i], Rect2(x, 922, 320, 54), 36, Color.WHITE if i == 0 else Color(0.93, 0.89, 0.8, 0.62), HORIZONTAL_ALIGNMENT_CENTER)
	drawing(func(c: Control) -> void:
		for side: float in [-1.0, 1.0]:
			c.draw_line(Vector2(960 + side * 14, 984), Vector2(960 + side * 520, 984), Color(glow, 0.35), 1.5)
		UiStyle.draw_diamond(c, Vector2(960, 984), 6.0, Color(0, 0, 0, 0.4), glow)
		UiStyle.draw_diamond(c, Vector2(640, 984), 8.0, glow, Color(1, 1, 1, 0.8)))


## The game's own quiet dark panel with the emblem.
func _menu_panel(logo: String, glow: Color) -> void:
	var p: WoodPanel = WoodPanel.make(30, Color(0.06, 0.06, 0.055, 0.86))
	p.position = Vector2(110, 90)
	p.size = Vector2(560, 900)
	add_child(p)
	picture("emblem_ring_" + logo, Vector2(250, 112), 280).self_modulate = Color(1.5, 1.5, 1.5)
	logo_at(logo, Vector2(146, 466), 488, 0.0)
	drawing(func(c: Control) -> void:
		for side: float in [-1.0, 1.0]:
			c.draw_line(Vector2(390 + side * 11, 640), Vector2(390 + side * 210, 640), UiStyle.RULE, 1.5)
		UiStyle.draw_diamond(c, Vector2(390, 640), 4.0, Color(0, 0, 0, 0), Color(UiStyle.PANEL_BORDER, 0.5))
		for i: int in 3:
			var r: Rect2 = Rect2(170, 676 + i * 88, 440, 70)
			c.draw_style_box(UiStyle.box(Color(glow, 0.16) if i == 0 else Color(1, 1, 1, 0.025), Color(glow, 0.75) if i == 0 else UiStyle.EDGE, 1, 8), r))
	for i: int in 3:
		words(ITEMS[i], Rect2(170, 676 + i * 88, 440, 70), 32, Color.WHITE if i == 0 else Color(0.93, 0.89, 0.8, 0.6), HORIZONTAL_ALIGNMENT_CENTER).vertical_alignment = VERTICAL_ALIGNMENT_CENTER


## Pointed plates under the name.
func _menu_boxes(logo: String, glow: Color) -> void:
	shadow(Vector2(0, 0.5), Vector2(0.6, 0.5), Color(0, 0, 0, 0.62))
	logo_at(logo, Vector2(96, 110), 680)
	drawing(func(c: Control) -> void:
		for i: int in 3:
			var a: Vector2 = Vector2(150, 480 + i * 100)
			var p: PackedVector2Array = [a + Vector2(22, 0), a + Vector2(398, 0), a + Vector2(424, 37), a + Vector2(398, 74), a + Vector2(22, 74), a + Vector2(-4, 37)]
			c.draw_colored_polygon(p, Color(0.30, 0.19, 0.08, 0.88) if i == 0 else Color(0.06, 0.05, 0.045, 0.72))
			p.append(p[0])
			c.draw_polyline(p, glow if i == 0 else Color(UiStyle.PANEL_BORDER, 0.28), 2.0 if i == 0 else 1.5, true)
			UiStyle.draw_diamond(c, a + Vector2(-4, 37), 7.0, glow if i == 0 else UiStyle.WOOD_DARK, Color(UiStyle.PANEL_BORDER, 0.7))
			UiStyle.draw_diamond(c, a + Vector2(424, 37), 7.0, glow if i == 0 else UiStyle.WOOD_DARK, Color(UiStyle.PANEL_BORDER, 0.7)))
	for i: int in 3:
		words(ITEMS[i], Rect2(150, 480 + i * 100, 420, 74), 33, Color.WHITE if i == 0 else Color(0.93, 0.89, 0.8, 0.62), HORIZONTAL_ALIGNMENT_CENTER).vertical_alignment = VERTICAL_ALIGNMENT_CENTER


# ---------------------------------------------------------------- the chosen menu with buttons to choose from

## kind -> [colour of the chosen word, of the others, size, capitals, distance, upright]
static var LOOKS: Dictionary = {
	"steel": [Color("#e9fff8"), Color("#9aa5a4"), 31, false, 96.0],
	"stone": [Color("#c9fff0"), Color("#8d9088"), 29, true, 96.0],
	"wood": [Color("#fff0cc"), Color("#b9a27e"), 31, false, 96.0],
	"sword": [Color("#ffe9b8"), Color("#a99f8c"), 37, false, 96.0],
	"ring": [Color("#fff0cc"), Color("#a89c84"), 32, false, 98.0],
	"ember": [Color("#ffe2bd"), Color("#9c8e82"), 29, true, 96.0],
	"brush": [Color("#f2fffb"), Color("#a7aca6"), 37, false, 88.0],
	"leather": [Color("#fff0cc"), Color("#b39c7c"), 32, false, 96.0],
}


func buttons(kind: String, back: String = "panel") -> void:
	# How dark the left side of the picture gets: less where there is little or nothing behind the menu.
	var dark: float = {"panel": 0.9, "none": 0.45, "cloud": 0.3, "clear": 0.5, "glass": 0.3, "line": 0.66, "corners": 0.66, "banner": 0.35, "wash": 0.0}[back]
	shadow(Vector2(0, 0.5), Vector2(0.6, 0.5), Color(0.02, 0.025, 0.02, dark))
	shadow(Vector2(0.5, 1), Vector2(0.5, 0.75), Color(0, 0, 0, 0.8 if back == "panel" else 0.55))
	_behind(back)
	picture("emblem_ring_steel", Vector2(255, 100), 270).self_modulate = Color(1.5, 1.5, 1.5)
	logo_at("steel", Vector2(146, 436), 488, 0.0)
	drawing(func(c: Control) -> void:
		for side: float in [-1.0, 1.0]:
			c.draw_line(Vector2(390 + side * 11, 608), Vector2(390 + side * 210, 608), UiStyle.RULE, 1.5)
		UiStyle.draw_diamond(c, Vector2(390, 608), 4.0, Color(0, 0, 0, 0), Color(UiStyle.PANEL_BORDER, 0.5)))
	var look: Array = LOOKS[kind]
	for i: int in 3:
		var mid: float = 692.0 + i * float(look[4])
		var on: bool = i == 0
		picture("btn_%s_%d" % [kind, 1 if on else 0], Vector2(140, mid - 55), 500)
		var text: String = ITEMS[i].to_upper() if look[3] else ITEMS[i]
		var box: Rect2 = Rect2(170, mid - 35, 440, 74)
		if kind == "ring":
			box = Rect2(282, mid - 35, 340, 74)
			_mark(i, Vector2(201, mid), look[0] if on else look[1])
		if kind == "sword":
			box.position += Vector2(16, -8)
		var l: Label = words(text, box, look[2], look[0] if on else look[1], HORIZONTAL_ALIGNMENT_LEFT if kind == "ring" else HORIZONTAL_ALIGNMENT_CENTER)
		l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		if look[3]:
			var wide: FontVariation = FontVariation.new()
			var up: SystemFont = SystemFont.new()
			up.font_names = PackedStringArray(["Palatino", "Book Antiqua", "Georgia", "serif"])
			up.font_weight = 700
			wide.base_font = up
			wide.spacing_glyph = 4
			l.add_theme_font_override("font", wide)
		if on and kind in ["steel", "stone", "ember", "brush"]:
			var glow: Color = Color("#ff5a14") if kind == "ember" else Color("#12a88a")
			l.add_theme_color_override("font_shadow_color", Color(glow, 0.4))
			l.add_theme_constant_override("shadow_outline_size", 12)
			l.add_theme_constant_override("shadow_offset_x", 0)
			l.add_theme_constant_override("shadow_offset_y", 0)


## What lies behind the logo and the buttons.
func _behind(back: String) -> void:
	var at: Rect2 = Rect2(110, 80, 560, 920)
	match back:
		"panel", "clear":
			var p: WoodPanel = WoodPanel.make(30, Color(0.045, 0.05, 0.048, 0.86 if back == "panel" else 0.38))
			p.position = at.position
			p.size = at.size
			add_child(p)
		"cloud":  # a soft darkness without an edge
			shadow(Vector2(0.5, 0.5), Vector2(0.5, 0.0), Color(0.01, 0.015, 0.015, 0.9), Rect2(-310, -260, 1400, 1600), true)
		"glass":
			var mat: ShaderMaterial = ShaderMaterial.new()
			mat.shader = preload("res://tools/render/title_glass.gdshader")
			mat.set_shader_parameter("size", at.size)
			var g: ColorRect = ColorRect.new()
			g.material = mat
			g.position = at.position
			g.size = at.size
			add_child(g)
			drawing(func(c: Control) -> void: c.draw_style_box(UiStyle.box(Color(0, 0, 0, 0), Color(0.8, 0.95, 0.95, 0.2), 1, 10), at))
		"line":  # a thin double line only, open in the middle of the top and bottom
			drawing(func(c: Control) -> void:
				for k: int in 2:
					var r: Rect2 = at.grow(-9.0 * k)
					var ink: Color = Color(0.86, 0.74, 0.56, 0.5 if k == 0 else 0.2)
					for side: float in [-1.0, 1.0]:
						var x: float = r.get_center().x + side * r.size.x * 0.5
						for y: float in [r.position.y, r.end.y]:
							c.draw_line(Vector2(x, y), Vector2(r.get_center().x + side * 90.0, y), ink, 1.5, true)
						c.draw_line(Vector2(x, r.position.y), Vector2(x, r.end.y), ink, 1.5, true)
				for y: float in [at.position.y, at.end.y]:
					for side: float in [-1.0, 1.0]:
						UiStyle.draw_diamond(c, Vector2(at.get_center().x + side * 90.0, y), 5.0, Color(0.86, 0.74, 0.56, 0.8), Color(1, 1, 1, 0.5)))
		"corners":  # four forged corners
			for k: int in 4:
				var t: TextureRect = picture("corner_steel", Vector2.ZERO, 120)
				t.flip_h = k % 2 == 1
				t.flip_v = k >= 2
				t.position = Vector2(at.end.x - 104 if k % 2 == 1 else at.position.x - 16, at.end.y - 104 if k >= 2 else at.position.y - 16)
		"banner":  # a strip from top to bottom of the screen
			var tone: Color = Color(0.015, 0.022, 0.022, 0.62)
			drawing(func(c: Control) -> void: c.draw_rect(Rect2(at.position.x, 0, at.size.x, 1080), tone))
			for side: int in 2:
				var x: float = at.position.x if side == 0 else at.end.x
				drawing(func(c: Control) -> void:
					c.draw_line(Vector2(x, 0), Vector2(x, 1080), Color(0.86, 0.74, 0.56, 0.4), 1.5)
					var inner: float = x + (9.0 if side == 0 else -9.0)
					c.draw_line(Vector2(inner, 0), Vector2(inner, 1080), Color(0.86, 0.74, 0.56, 0.14), 1.5))
		"wash":  # the whole left side, darkest at the edge of the screen
			shadow(Vector2(0.45, 0.5), Vector2(1.0, 0.5), Color(0.01, 0.016, 0.016, 0.86), Rect2(0, 0, 1060, 1080))


## A leaf for a new start, a flame to come back to, a book of old stories.
func _mark(i: int, at: Vector2, color: Color) -> void:
	drawing(_draw_mark.bind(i, at, color))


func _draw_mark(c: Control, i: int, at: Vector2, color: Color) -> void:
	match i:
		0:
			for side: float in [-1.0, 1.0]:
				var leaf: PackedVector2Array = []
				for k: int in 13:
					var t: float = k / 12.0
					leaf.append(at + Vector2(side * (2 + 15 * t), 1 - 14 * t - 7 * sin(t * PI)))
				for k: int in 13:
					var t: float = 1.0 - k / 12.0
					leaf.append(at + Vector2(side * (2 + 15 * t), 1 - 14 * t + 7 * sin(t * PI)))
				c.draw_colored_polygon(leaf, color)
			c.draw_line(at + Vector2(0, 16), at + Vector2(0, -1), color, 2.5, true)
		1:
			var flame: PackedVector2Array = []
			for k: int in 40:
				var t: float = k / 40.0 * TAU
				var up: float = (1.0 - cos(t)) * 0.5
				flame.append(at + Vector2(sin(t) * 10.5 * (1.0 - up * 0.55) + sin(up * 5.0) * 3.0, 13.0 - up * 32.0))
			c.draw_colored_polygon(flame, color)
		2:
			for side: float in [-1.0, 1.0]:
				c.draw_colored_polygon(PackedVector2Array([at + Vector2(side * 1.5, -8), at + Vector2(side * 9, -12), at + Vector2(side * 17, -10), at + Vector2(side * 17, 9), at + Vector2(side * 9, 8), at + Vector2(side * 1.5, 12)]), color)


# ---------------------------------------------------------------- the loading screens

func _dark(color: Color) -> void:
	var p: WoodPanel = WoodPanel.make(0, color)
	p.position = Vector2(-20, -20)
	p.size = Vector2(1960, 1120)
	add_child(p)
	drawing(func(c: Control) -> void:
		for k: int in 40:
			c.draw_arc(Vector2(960, 500), 560.0 + k * 22.0, 0, TAU, 96, Color(0, 0, 0, minf(0.028 * k, 0.8)), 24.0))


func _line(c: Control, y: float, half: float, part: float, color: Color, x: float = 960.0) -> void:
	c.draw_line(Vector2(x - half, y), Vector2(x + half, y), Color(1, 1, 1, 0.13), 2.0)
	var end: Vector2 = Vector2(x - half + 2.0 * half * part, y)
	for k: int in 5:
		c.draw_line(Vector2(x - half, y), end, Color(color, 0.07), 4.0 + k * 4.0)
	c.draw_line(Vector2(x - half, y), end, color, 2.5)
	UiStyle.draw_diamond(c, end, 7.0, color, Color(1, 1, 1, 0.85))


func loading(kind: String) -> void:
	var gold: Color = Color("#ffcf6e")
	var teal: Color = Color("#3fe6c4")
	match kind:
		"emblem":
			_dark(Color(0.06, 0.065, 0.055, 1))
			shadow(Vector2(0.5, 0.5), Vector2(0.5, 0.0), Color(0.9, 0.6, 0.25, 0.16), Rect2(260, -200, 1400, 1400), true)
			picture("emblem_ring_gold", Vector2(780, 130), 360)
			logo_at("gold", Vector2(590, 590), 740, 0.0)
			drawing(func(c: Control) -> void: _line(c, 890, 240, 0.62, gold))
			words("Growing the forest", Rect2(560, 910, 800, 40), 24, Color(0.93, 0.87, 0.72, 0.85), HORIZONTAL_ALIGNMENT_CENTER)
		"ring":
			_dark(Color(0.035, 0.05, 0.05, 1))
			var c0: Vector2 = Vector2(960, 440)
			drawing(func(c: Control) -> void:
				for k: int in 9:
					c.draw_arc(c0, 322, -PI * 0.5, -PI * 0.5 + TAU * 0.68, 120, Color(teal, 0.045), 4.0 + k * 7.0, true)
				c.draw_arc(c0, 322, 0, TAU, 120, Color(1, 1, 1, 0.08), 2.0, true)
				c.draw_arc(c0, 322, -PI * 0.5, -PI * 0.5 + TAU * 0.68, 120, teal, 4.0, true)
				for k: int in 24:
					var d: Vector2 = Vector2.from_angle(TAU * k / 24 - PI * 0.5)
					c.draw_line(c0 + d * 336, c0 + d * (356 if k % 6 == 0 else 346), Color(teal, 0.8) if k <= 16 else Color(1, 1, 1, 0.18), 2.0, true)
				UiStyle.draw_diamond(c, c0 + Vector2.from_angle(-PI * 0.5 + TAU * 0.68) * 322, 9.0, teal, Color.WHITE))
			picture("emblem_tree_stone", c0 - Vector2(290, 290), 580)
			words("68 %", Rect2(760, 816, 400, 50), 34, Color(0.8, 1.0, 0.94), HORIZONTAL_ALIGNMENT_CENTER)
			words("Growing the forest", Rect2(560, 864, 800, 40), 24, Color(0.75, 0.86, 0.82, 0.75), HORIZONTAL_ALIGNMENT_CENTER)
			logo_at("steel", Vector2(800, 936), 320, 0.0)
		"wolf":
			_dark(Color(0.045, 0.03, 0.025, 1))
			shadow(Vector2(0.5, 0.5), Vector2(0.5, 0.0), Color(1.0, 0.35, 0.08, 0.2), Rect2(260, -300, 1400, 1400), true)
			picture("emblem_wolf_ember", Vector2(690, 80), 540)
			picture("logo_ember", Vector2(570, 640), 780)
			drawing(func(c: Control) -> void: _line(c, 930, 240, 0.62, Color("#ff8a3a")))
			words("Some woods remember every promise.", Rect2(560, 952, 800, 40), 24, Color(0.95, 0.82, 0.7, 0.8), HORIZONTAL_ALIGNMENT_CENTER)
		"map":
			picture("map", Vector2.ZERO, 1920)
			shadow(Vector2(0.5, 1), Vector2(0.5, 0.3), Color(0.08, 0.05, 0.03, 1.0))
			shadow(Vector2(0, 0.5), Vector2(0.25, 0.5), Color(0.10, 0.06, 0.03, 0.7))
			shadow(Vector2(1, 0.5), Vector2(0.75, 0.5), Color(0.10, 0.06, 0.03, 0.7))
			shadow(Vector2(0.5, 0), Vector2(0.5, 0.25), Color(0.10, 0.06, 0.03, 0.7))
			logo_at("gold", Vector2(570, 690), 780, 0.85)
			drawing(func(c: Control) -> void: _line(c, 972, 300, 0.62, gold))
			words("Drawing the map of the Wildwood", Rect2(560, 992, 800, 40), 23, Color(0.95, 0.88, 0.72, 0.85), HORIZONTAL_ALIGNMENT_CENTER)
		"art":
			shadow(Vector2(0.5, 1), Vector2(0.5, 0.55), Color(0, 0, 0, 0.9))
			shadow(Vector2(0, 0), Vector2(0.4, 0.4), Color(0, 0, 0, 0.5))
			logo_at("steel", Vector2(70, 50), 480, 0.4)
			words("Wildwood", Rect2(90, 862, 700, 70), 50, TITLE)
			words("A wolf that howls is calling its pack. Strike first, or be somewhere else.", Rect2(92, 934, 1100, 40), 24, Color(0.9, 0.9, 0.86, 0.85))
			drawing(func(c: Control) -> void: _line(c, 1010, 868, 0.62, Color("#a8d4ff")))
		"beast":
			shadow(Vector2(0, 0.5), Vector2(0.6, 0.5), Color(0.02, 0.025, 0.02, 0.9))
			shadow(Vector2(0.5, 1), Vector2(0.5, 0.75), Color(0, 0, 0, 0.8))
			logo_at("bronze", Vector2(80, 60), 440, 0.0)
			words("Creatures of the Wildwood", Rect2(110, 330, 700, 36), 22, Color(0.85, 0.75, 0.55, 0.85))
			words("Giant Bear", Rect2(108, 362, 800, 90), 68, TITLE)
			drawing(func(c: Control) -> void:
				c.draw_line(Vector2(110, 466), Vector2(660, 466), UiStyle.RULE, 1.5)
				UiStyle.draw_diamond(c, Vector2(110, 466), 5.0, gold, Color(1, 1, 1, 0.6))
				_line(c, 1000, 850, 0.62, gold))
			words("Old enough to have moss on its back, and nobody has told it that it is old. It sleeps among the boulders and wakes badly.", Rect2(110, 490, 600, 200), 26, Color(0.92, 0.89, 0.82, 0.9))
			words("Drops:  Bear Claw,  Bear Hide,  Monster Essence", Rect2(110, 660, 700, 40), 20, Color(0.62, 0.86, 0.56, 0.95))
			words("Growing the forest", Rect2(110, 950, 500, 36), 21, Color(0.9, 0.85, 0.74, 0.75))
