class_name TalentBoard
extends Control
## The great circle of the skill tree: drawn once in its own measure, then
## only moved and scaled (wheel or pinch = zoom, drag or two fingers = move).
## Tells which talent the mouse is on and was clicked; knows no rules itself.

signal hovered(talent: TalentDefinition)
signal clicked(talent: TalentDefinition, button: MouseButton)
## A learned skill is dragged out of the tree / let go (places on the screen).
signal carried(talent: TalentDefinition, at: Vector2)
signal dropped(at: Vector2)

const RING_R: float = 1300.0
const HEART_R: float = 262.0
const CLOSEST: float = 1.15
## Names of the talents show from this zoom on.
const NAMES_FROM: float = 0.5
const RADIUS: Dictionary = {
	TalentDefinition.Kind.START: 58.0, TalentDefinition.Kind.ATTRIBUTE: 23.0, TalentDefinition.Kind.PASSIVE: 38.0,
	TalentDefinition.Kind.SKILL: 52.0, TalentDefinition.Kind.GREAT: 72.0,
}
const GOLD: Color = Color(1.0, 0.82, 0.4)
const DRAG_FROM: float = 6.0

var tree: TalentTree
var zoom: float = 0.3
var centre: Vector2 = Vector2.ZERO
var hover: TalentDefinition
var _goal_zoom: float = 0.3
var _goal_centre: Vector2 = Vector2.ZERO
var _pressed: Vector2 = Vector2.INF
var _dragging: bool = false
var _carry: TalentDefinition  # pressed on a learned skill: that moves, not the circle
var _sky: ShaderMaterial
var _world: Node2D
var _links: Node2D
var _base: Node2D
var _grey: Node2D
var _bright: Node2D
var _rims: Node2D
var _names: Node2D
var _over: Node2D
var _way: Array[TalentDefinition] = []
var _flash: Dictionary[String, float] = {}


func setup(p_tree: TalentTree) -> void:
	tree = p_tree
	clip_contents = true
	var back: ColorRect = ColorRect.new()
	back.set_anchors_preset(Control.PRESET_FULL_RECT)
	back.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_sky = ShaderMaterial.new()
	_sky.shader = preload("res://assets/shaders/ui/talent_sky.gdshader")
	back.material = _sky
	add_child(back)
	_world = Node2D.new()
	_world.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	add_child(_world)
	_layer(_draw_circle)
	_links = _layer(_draw_links)
	_base = _layer(_draw_base)
	_grey = _layer(_draw_pictures.bind(false))
	var dull: ShaderMaterial = ShaderMaterial.new()
	dull.shader = preload("res://assets/shaders/ui/locked.gdshader")
	dull.set_shader_parameter("colour", 0.5)
	dull.set_shader_parameter("light", 0.72)
	_grey.material = dull
	_bright = _layer(_draw_pictures.bind(true))
	_rims = _layer(_draw_rims)
	_names = _layer(_draw_names)
	_over = _layer(_draw_over)
	var emblem: Sprite2D = Sprite2D.new()
	emblem.texture = load("res://assets/title/emblem_ring_gold.png")
	emblem.scale = Vector2.ONE * 116.0 / emblem.texture.get_height()
	_world.add_child(emblem)
	resized.connect(whole)
	mouse_exited.connect(func() -> void: _set_hover(null))


func _layer(painter: Callable) -> Node2D:
	var n: Node2D = Node2D.new()
	_world.add_child(n)
	n.draw.connect(painter.bind(n))
	return n


## Something was learned or taken back.
func refresh() -> void:
	for n: Node2D in [_links, _base, _grey, _bright, _rims, _names]:
		n.queue_redraw()
	_find_way()


## The whole circle.
func whole(at_once: bool = true) -> void:
	_goal_zoom = _farthest()
	_goal_centre = Vector2.ZERO
	if at_once:
		zoom = _goal_zoom
		centre = _goal_centre
		_place()


func look_at(at: Vector2, p_zoom: float, at_once: bool = false) -> void:
	_goal_zoom = clampf(p_zoom, _farthest(), CLOSEST)
	_goal_centre = at
	if at_once:
		zoom = _goal_zoom
		centre = at
		_place()


## Where a talent is on the screen.
func rect_of(t: TalentDefinition) -> Rect2:
	var r: float = RADIUS[t.kind] * zoom
	return Rect2(global_position + _to_screen(t.at) - Vector2(r, r), Vector2(r, r) * 2.0)


func celebrate(t: TalentDefinition) -> void:
	_flash[t.id] = 1.0


func _farthest() -> float:
	return maxf(minf(size.y / 3030.0, size.x / 3100.0), 0.05)


func _to_screen(at: Vector2) -> Vector2:
	return size * 0.5 + (at - centre) * zoom


func _to_world(at: Vector2) -> Vector2:
	return centre + (at - size * 0.5) / zoom


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	if not is_equal_approx(zoom, _goal_zoom) or not centre.is_equal_approx(_goal_centre):
		var t: float = 1.0 - exp(-14.0 * delta)
		# The point under the mouse stays where it is while both glide.
		zoom = lerpf(zoom, _goal_zoom, t)
		centre = centre.lerp(_goal_centre, t)
		if absf(zoom - _goal_zoom) < 0.0005 and centre.distance_to(_goal_centre) < 0.2:
			zoom = _goal_zoom
			centre = _goal_centre
		_place()
	for id: String in _flash.keys():
		_flash[id] -= delta * 1.7
		if _flash[id] <= 0.0:
			_flash.erase(id)
	_over.queue_redraw()


func _place() -> void:
	_world.scale = Vector2.ONE * zoom
	_world.position = size * 0.5 - centre * zoom
	_names.modulate.a = smoothstep(NAMES_FROM - 0.08, NAMES_FROM + 0.06, zoom)
	_names.visible = _names.modulate.a > 0.0
	_sky.set_shader_parameter("size", size)
	_sky.set_shader_parameter("centre", centre)
	_sky.set_shader_parameter("zoom", 1.0 / zoom)


# ---------------------------------------------------------------- mouse

func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var b: InputEventMouseButton = event
		if b.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
			if b.pressed:
				_zoom_by(1.16 if b.button_index == MOUSE_BUTTON_WHEEL_UP else 1.0 / 1.16, b.position)
		elif b.pressed:
			_pressed = b.position
			_dragging = false
			var on: TalentDefinition = _at(b.position)
			_carry = on if on != null and b.button_index == MOUSE_BUTTON_LEFT and on.kind == TalentDefinition.Kind.SKILL and tree.rank(on.id) > 0 else null
		elif _pressed != Vector2.INF:
			if _dragging and _carry != null:
				dropped.emit(global_position + b.position)
			elif not _dragging and b.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT]:
				_set_hover(_at(b.position))
				if hover != null:
					clicked.emit(hover, b.button_index)
				elif b.double_click or b.button_index == MOUSE_BUTTON_LEFT:
					_click_name(_to_world(b.position))
			_pressed = Vector2.INF
			_dragging = false
			_carry = null
		accept_event()
	elif event is InputEventMouseMotion:
		var m: InputEventMouseMotion = event
		if _pressed != Vector2.INF:
			if not _dragging and m.position.distance_to(_pressed) > DRAG_FROM:
				_dragging = true
				_set_hover(null)
			if _dragging and _carry != null:
				carried.emit(_carry, global_position + m.position)
				return
			if _dragging:
				_move_by(-m.relative)
				return
		_set_hover(_at(m.position))
	elif event is InputEventMagnifyGesture:
		_zoom_by((event as InputEventMagnifyGesture).factor, (event as InputEventMagnifyGesture).position)
	elif event is InputEventPanGesture:
		_move_by((event as InputEventPanGesture).delta * 14.0)


func _zoom_by(factor: float, at: Vector2) -> void:
	var under: Vector2 = _goal_centre + (at - size * 0.5) / _goal_zoom
	_goal_zoom = clampf(_goal_zoom * factor, _farthest(), CLOSEST)
	_goal_centre = _inside(under - (at - size * 0.5) / _goal_zoom)


func _move_by(pixels: Vector2) -> void:
	_goal_centre = _inside(_goal_centre + pixels / zoom)
	centre = _goal_centre
	_place()


## The circle never leaves the screen.
func _inside(at: Vector2) -> Vector2:
	var most: float = RING_R * clampf((_goal_zoom / _farthest() - 1.0) * 1.2, 0.0, 1.0)
	return at.limit_length(most)


## A click on the name of a path goes there.
func _click_name(at: Vector2) -> void:
	if at.length() < RING_R + 30.0:
		return
	for p: TalentPath in tree.paths:
		if p.motto + p.display_name != "Wanderer" and absf(angle_difference(at.angle(), p.angle)) < p.half_width:
			look_at(Vector2.from_angle(p.angle) * 820.0, 0.62 if not p.is_bridge() else 0.7)


func _at(position_: Vector2) -> TalentDefinition:
	var at: Vector2 = _to_world(position_)
	for t: TalentDefinition in tree.talents:
		if t.kind != TalentDefinition.Kind.START and t.at.distance_to(at) < RADIUS[t.kind] + 6.0:
			return t
	return null


func _set_hover(t: TalentDefinition) -> void:
	if t == hover:
		return
	hover = t
	_find_way()
	hovered.emit(t)


func _find_way() -> void:
	_way.clear()
	if hover != null and not hover.sleeps and tree.rank(hover.id) == 0:
		for id: String in tree.way_to(hover.id):
			_way.append(tree.get_talent(id))


# ---------------------------------------------------------------- drawing

static func colour(t: TalentDefinition) -> Color:
	return UiStyle.CALLING[t.calling]


func _draw_circle(n: Node2D) -> void:
	var gold: Color = Color(0.86, 0.72, 0.45)
	for k: int in [2, 4, 6, 8]:
		n.draw_arc(Vector2.ZERO, 330.0 + k * 98.0, 0, TAU, 200, Color(gold, 0.05), 2.0, true)
	n.draw_circle(Vector2.ZERO, 250.0, Color(0.05, 0.04, 0.03, 0.75), true, -1.0, true)
	for r: float in [HEART_R, RING_R]:  # two rings of iron, the outer one broken at the top: the oath
		var gap: float = 0.0 if r < 500.0 else 0.035
		for e: Array in [[26.0, Color(0, 0, 0, 0.5)], [17.0, Color(0.15, 0.12, 0.1)], [5.0, Color(0.3, 0.24, 0.18)]]:
			n.draw_arc(Vector2.ZERO, r, -PI * 0.5 + gap, PI * 1.5 - gap, 256, e[1], e[0], true)
		n.draw_arc(Vector2.ZERO, r - 9.0, -PI * 0.5 + gap, PI * 1.5 - gap, 256, Color(gold, 0.7), 2.5, true)
		n.draw_arc(Vector2.ZERO, r + 9.0, -PI * 0.5 + gap, PI * 1.5 - gap, 256, Color(gold, 0.45), 2.0, true)
		var ticks: int = int(r / 10.0)
		for k: int in ticks:
			var d: Vector2 = Vector2.from_angle(TAU * k / ticks)
			if absf(angle_difference(d.angle(), -PI * 0.5)) > gap:
				n.draw_line(d * (r - 5), d * (r + 5), Color(gold, 0.3), 2.0, true)
	for p: TalentPath in tree.paths:
		if p.half_width <= 0.0:
			continue
		var end: Vector2 = Vector2.from_angle(p.angle + p.half_width)  # where it ends
		n.draw_line(end * 290.0, end * 1284.0, Color(gold, 0.07), 2.0, true)
		var c: Color = UiStyle.CALLING[p.calling]
		if p.is_bridge():
			c = c.lerp(UiStyle.CALLING[p.other_calling], 0.5)
		_arc_words(n, p.display_name, p.angle, 1380.0 if p.is_bridge() else 1448.0, 40 if p.is_bridge() else 74, c.lightened(0.3))
		if p.motto != "":
			_arc_words(n, p.motto, p.angle, 1368.0, 34, UiStyle.TEXT_DIM)


## Words bent along a circle, letter by letter; readable from below in the lower half.
func _arc_words(n: Node2D, words: String, mid: float, r: float, px: int, c: Color) -> void:
	var font: Font = MapView.map_font()
	var flip: bool = sin(mid) > 0.05
	var space: float = px * 0.06
	var total: float = 0.0
	for ch: String in words:
		total += font.get_string_size(ch, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x + space
	var run: float = -total * 0.5
	for ch: String in words:
		var w: float = font.get_string_size(ch, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x
		var a: float = mid + (run + w * 0.5) / r * (-1.0 if flip else 1.0)
		n.draw_set_transform(Vector2.from_angle(a) * r, a + (PI * 0.5 if not flip else -PI * 0.5))
		n.draw_string_outline(font, Vector2(-w * 0.5, px * 0.33), ch, HORIZONTAL_ALIGNMENT_LEFT, -1, px, 12, Color(0, 0, 0, 0.7))
		n.draw_string(font, Vector2(-w * 0.5, px * 0.33), ch, HORIZONTAL_ALIGNMENT_LEFT, -1, px, c)
		run += w + space
	n.draw_set_transform(Vector2.ZERO)


func _draw_links(n: Node2D) -> void:
	for lit: bool in [false, true]:
		for a: TalentDefinition in tree.talents:
			for id: String in a.links:
				var b: TalentDefinition = tree.get_talent(id)
				if a.id > b.id:
					continue
				var on: bool = tree.carries(a) and tree.carries(b)
				if on != lit:
					continue
				var c: Color = colour(a).lerp(colour(b), 0.5)
				if on:
					for w: Array in [[22.0, 0.10], [13.0, 0.2], [6.0, 0.95]]:
						n.draw_line(a.at, b.at, Color(c, w[1]), w[0], true)
					n.draw_line(a.at, b.at, Color(1, 0.97, 0.85, 0.9), 2.0, true)
				else:
					var reach: bool = (tree.rank(a.id) > 0) != (tree.rank(b.id) > 0)
					n.draw_line(a.at, b.at, Color(0, 0, 0, 0.5), 7.0, true)
					n.draw_line(a.at, b.at, Color(c.lerp(Color(0.6, 0.55, 0.48), 0.45), 0.75 if reach else 0.42), 2.8, true)


static func _glow(n: Node2D, at: Vector2, r: float, c: Color, strength: float) -> void:
	for k: int in 7:
		n.draw_circle(at, r * (1.0 + k * 0.11), Color(c, strength * 0.07), true, -1.0, true)


func _rim(t: TalentDefinition) -> Color:
	var c: Color = colour(t)
	if tree.rank(t.id) > 0:
		return GOLD
	return c.lightened(0.15) if tree.is_open(t) else Color(c.lerp(Color(0.62, 0.55, 0.44), 0.55), 0.4 if t.sleeps else 0.75)


## Light under what is learned or can be, and the small attribute nodes.
func _draw_base(n: Node2D) -> void:
	for t: TalentDefinition in tree.talents:
		if t.kind == TalentDefinition.Kind.START:
			continue
		var on: bool = tree.rank(t.id) > 0
		var open: bool = tree.is_open(t)
		var c: Color = colour(t)
		var r: float = RADIUS[t.kind]
		if t.kind == TalentDefinition.Kind.GREAT:
			_glow(n, t.at, r * 1.05, c, 2.2 if on else 0.3 if t.sleeps else 0.9)
			for k: int in 8:
				var d: Vector2 = Vector2.from_angle(TAU * k / 8.0)
				var side: Vector2 = d.orthogonal() * 12.0
				n.draw_colored_polygon([t.at + d * r + side, t.at + d * (r + (28.0 if k % 2 == 0 else 18.0)), t.at + d * r - side], Color(_rim(t), 1.0).darkened(0.6 if t.sleeps else 0.25))
		elif on or open:
			_glow(n, t.at, r, c, 1.5 if on else 0.8)
		if t.kind != TalentDefinition.Kind.ATTRIBUTE:
			continue
		n.draw_circle(t.at, r + 4.0, Color(0, 0, 0, 0.5), true, -1.0, true)
		n.draw_circle(t.at, r, c.darkened(0.42) if on else c.darkened(0.78).lerp(Color(0.09, 0.075, 0.06), 0.4), true, -1.0, true)
		if on:
			n.draw_circle(t.at - Vector2(0, r * 0.25), r * 0.62, Color(c, 0.4), true, -1.0, true)
		n.draw_arc(t.at, r, 0, TAU, 48, _rim(t), 2.6, true)
		var ink: Color = Color(1, 0.97, 0.88) if on else Color(c.lightened(0.45), 0.95 if open else 0.7)
		_text(n, ThemeDB.fallback_font, t.at + Vector2(0, 1.0), "+1", 19.0, ink)
		_text(n, ThemeDB.fallback_font, t.at + Vector2(0, 13.0), String(t.bonus.keys()[0]).substr(0, 3).to_upper(), 10.0, ink)


func _draw_pictures(n: Node2D, bright: bool) -> void:
	for t: TalentDefinition in tree.talents:
		if t.icon == null or (tree.rank(t.id) > 0) != bright:
			continue
		var r: float = RADIUS[t.kind]
		var tone: Color = Color(0.5, 0.5, 0.5) if t.sleeps else Color.WHITE if bright or tree.is_open(t) else Color(0.8, 0.8, 0.8)
		if t.kind == TalentDefinition.Kind.SKILL:
			var hex: PackedVector2Array = _hex(Vector2(0.5, 0.5), 0.49)
			n.draw_colored_polygon(_hex(t.at, r), tone, hex, t.icon)
		else:
			n.draw_texture_rect(t.icon, Rect2(t.at - Vector2(r, r), Vector2(r, r) * 2.0), false, tone)


static func _hex(at: Vector2, r: float) -> PackedVector2Array:
	var out: PackedVector2Array = []
	for k: int in 6:
		out.append(at + Vector2.from_angle(TAU * k / 6.0 - PI * 0.5) * r)
	return out


func _draw_rims(n: Node2D) -> void:
	for t: TalentDefinition in tree.talents:
		if t.icon == null:
			continue
		var rim: Color = _rim(t)
		var r: float = RADIUS[t.kind]
		if t.kind == TalentDefinition.Kind.SKILL:  # six sides: something you do yourself
			var hex: PackedVector2Array = _hex(t.at, r)
			hex.append_array([hex[0], hex[1]])
			n.draw_polyline(hex, Color(0, 0, 0, 0.55), 13.0, true)
			n.draw_polyline(hex, Color(0.17, 0.12, 0.08), 8.0, true)
			n.draw_polyline(hex, rim, 3.0, true)
		else:
			var w: float = 10.0 if t.kind == TalentDefinition.Kind.GREAT else 6.0
			n.draw_arc(t.at, r + 1.0, 0, TAU, 64, Color(0, 0, 0, 0.55), w + 5.0, true)
			n.draw_arc(t.at, r + 1.0, 0, TAU, 64, Color(0.17, 0.12, 0.08), w, true)
			n.draw_arc(t.at, r + 1.0 - w * 0.5, 0, TAU, 64, rim, 2.4, true)
			n.draw_arc(t.at, r + 1.0 + w * 0.5, 0, TAU, 64, Color(rim, rim.a * 0.6), 1.8, true)
		if t.max_rank > 1:
			for k: int in t.max_rank:
				var p: Vector2 = t.at + Vector2.from_angle(PI * 0.5 - (k - (t.max_rank - 1) * 0.5) * 0.36) * (r + 1.0)
				n.draw_circle(p, 6.0, Color(0.1, 0.07, 0.05), true, -1.0, true)
				n.draw_circle(p, 4.0, GOLD if k < tree.rank(t.id) else Color(0.45, 0.38, 0.3), true, -1.0, true)


func _draw_names(n: Node2D) -> void:
	for t: TalentDefinition in tree.talents:
		if t.icon == null:
			continue
		var great: bool = t.kind == TalentDefinition.Kind.GREAT
		var below: float = RADIUS[t.kind] + (40.0 if great else 21.0)
		_text(n, MapView.map_font(), t.at + Vector2(0, below), t.display_name, 25.0 if great else 17.0,
			Color(1, 0.93, 0.75) if tree.rank(t.id) > 0 else Color(0.92, 0.88, 0.8, 0.45 if t.sleeps else 0.85), true)


## Centred; drawn big and scaled down so that it stays sharp.
static func _text(n: Node2D, font: Font, at: Vector2, words: String, size_n: float, c: Color, shade: bool = false) -> void:
	var w: float = font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, 48).x
	var k: float = size_n / 48.0
	n.draw_set_transform(at - Vector2(w * 0.5 * k, 0), 0.0, Vector2(k, k))
	if shade:
		n.draw_string_outline(font, Vector2.ZERO, words, HORIZONTAL_ALIGNMENT_LEFT, -1, 48, 16, Color(0, 0, 0, 0.8))
	n.draw_string(font, Vector2.ZERO, words, HORIZONTAL_ALIGNMENT_LEFT, -1, 48, c)
	n.draw_set_transform(Vector2.ZERO)


## What moves: the way to the talent under the mouse, its light, the moment of learning.
func _draw_over(n: Node2D) -> void:
	var beat: float = 0.65 + 0.35 * sin(Time.get_ticks_msec() * 0.005)
	if hover != null:
		n.draw_arc(hover.at, RADIUS[hover.kind] + 9.0, 0, TAU, 64, Color(1, 0.92, 0.7, 0.9), 3.0, true)
	if _way.size() > 1:
		for t: TalentDefinition in _way:
			n.draw_arc(t.at, RADIUS[t.kind] + 9.0, 0, TAU, 48, Color(GOLD, beat), 5.0, true)
	for id: String in _flash:
		var t: TalentDefinition = tree.get_talent(id)
		var f: float = _flash[id]
		var r: float = RADIUS[t.kind]
		n.draw_circle(t.at, r, Color(1, 0.95, 0.8, f * 0.6), true, -1.0, true)
		n.draw_arc(t.at, r + 8.0 + (1.0 - f) * 70.0, 0, TAU, 64, Color(GOLD, f), 6.0, true)
