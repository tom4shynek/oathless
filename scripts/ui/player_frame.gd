class_name PlayerFrame
extends Control
## Top left: the hero's portrait in a light ring (the minimap's small sister),
## his level on a gold diamond, and in a translucent box like the action bar's
## slots three bars: health (a pale trail shows what was just lost), mana and
## stamina. One of which there is not enough flashes. Also reddens the screen's
## edges when he is hurt.

const CENTRE: Vector2 = Vector2(42.0, 42.0)
const RADIUS: float = 36.0
const RING: float = 5.0
const BOX: Rect2 = Rect2(34.0, 6.0, 322.0, 72.0)
## Health, mana, stamina.
const BARS: Array[Rect2] = [Rect2(98, 14, 244, 20), Rect2(98, 38, 244, 15), Rect2(98, 57, 244, 15)]
const RED: Color = Color(0.72, 0.31, 0.26)
const POISONED: Color = Color(0.56, 0.74, 0.2)
const BLUE: Color = Color(0.36, 0.51, 0.68)
const GREEN: Color = Color(0.55, 0.62, 0.36)

var _vignette: ColorRect
var _player: Player3D
var _health: HealthComponent
var _progression: Progression
var _status: StatusEffects
var _portrait: HeroPreview
var _over: Control
## What is drawn now: shares, words and how much each flashes.
var _shares: Array[float] = [1.0, 1.0, 1.0]
var _said: PackedStringArray = ["", "", ""]
var _flashes: Array[float] = [0.0, 0.0, 0.0]
var _shown: float = 1.0
var _time: float = 0.0


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	custom_minimum_size = Vector2(BOX.end.x, CENTRE.y * 2.0 + 12.0)


## `vignette` (optional) is a full-screen rect to flash red.
func setup(player: Player3D, vignette: ColorRect = null) -> void:
	_player = player
	_health = player.health
	_progression = player.progression
	_status = player.status
	_vignette = vignette
	if _vignette:
		_vignette.color = Color(0.7, 0.05, 0.02, 0.0)
		_vignette.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_portrait = HeroPreview.new()
	_portrait.setup(player, true)
	_portrait.size = Vector2.ONE * RADIUS * 5.0  # drawn larger, shown in the ring
	_portrait.visible = true
	_portrait.position = Vector2(-4000, -4000)
	add_child(_portrait)
	_over = Control.new()
	_over.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_over.draw.connect(_draw_over)
	add_child(_over)
	_health.damaged.connect(func(hit: HitInfo) -> void: _flash(hit.damage))
	_progression.level_up.connect(func(_l: int) -> void: _over.queue_redraw())
	player.mana.short.connect(func() -> void: _flashes[1] = 1.0)
	player.stamina.short.connect(func() -> void: _flashes[2] = 1.0)
	_shown = _health_share()


## What stands on the bar: 0 = health, 1 = mana, 2 = stamina.
func text(i: int = 0) -> String:
	if i == 0:
		return "%d / %d" % [_health.current, _health.max_health]
	var r: Reserve = _player.mana if i == 1 else _player.stamina
	return "%d / %d" % [floori(r.current + 0.001), roundi(r.most)]


func _health_share() -> float:
	return float(_health.current) / float(maxi(_health.max_health, 1))


func _process(delta: float) -> void:
	if _health == null:
		return
	_time += delta
	var now: Array[float] = [_health_share(), _player.mana.share(), _player.stamina.share()]
	var moving: bool = _shown != now[0] or now[0] < PlayerStats.HURT_SHARE or _status.poison_left > 0
	_shown = move_toward(_shown, now[0], delta * 0.6) if _shown > now[0] else now[0]
	for i: int in 3:
		moving = moving or _flashes[i] > 0.0 or now[i] != _shares[i] or _said[i] != text(i)
		_flashes[i] = maxf(0.0, _flashes[i] - delta * 2.5)
		_said[i] = text(i)
	_shares = now
	if moving or Engine.get_process_frames() % 20 == 0:  # the portrait lives
		_over.queue_redraw()


func _draw_over() -> void:
	_over.draw_style_box(UiStyle.box(Color(0.045, 0.034, 0.024, 0.5), Color(UiStyle.RARITY[0], 0.2), 2, 8), BOX)
	_draw_portrait()
	var red: Color = POISONED if _status.poison_left > 0 else RED
	if _shares[0] < PlayerStats.HURT_SHARE:
		red = red.lightened(0.14 + 0.14 * sin(_time * 6.0))
	for i: int in 3:
		_draw_bar(i, BARS[i], [red, BLUE, GREEN][i])
		_draw_words(i, BARS[i])


func _draw_words(i: int, r: Rect2) -> void:
	var px: int = 14 if i == 0 else 11
	var font: Font = ThemeDB.fallback_font
	var w: float = font.get_string_size(_said[i], HORIZONTAL_ALIGNMENT_LEFT, -1, px).x
	var at: Vector2 = r.get_center() + Vector2(-w * 0.5, px * 0.36)
	_over.draw_string_outline(font, at, _said[i], HORIZONTAL_ALIGNMENT_LEFT, -1, px, 5, Color(0, 0, 0, 0.75))
	_over.draw_string(font, at, _said[i], HORIZONTAL_ALIGNMENT_LEFT, -1, px, UiStyle.TEXT)


func _draw_portrait() -> void:
	_over.draw_circle(CENTRE, RADIUS, Color(0.1, 0.078, 0.052, 0.92), true, -1.0, true)
	for k: int in 5:
		_over.draw_circle(CENTRE, RADIUS * (0.9 - k * 0.16), Color(0.9, 0.62, 0.32, 0.035), true, -1.0, true)
	var points: PackedVector2Array = []
	var uvs: PackedVector2Array = []
	for k: int in 64:
		var d: Vector2 = Vector2.from_angle(TAU * k / 64.0)
		points.append(CENTRE + d * RADIUS)
		uvs.append(Vector2(0.5, 0.55) + d * 0.39)
	_over.draw_colored_polygon(points, Color.WHITE, uvs, _portrait.texture())
	var middle: float = RADIUS + RING * 0.5
	_over.draw_arc(CENTRE, middle + 1.0, 0, TAU, 96, Color(0, 0, 0, 0.28), RING + 4.0, true)
	_over.draw_arc(CENTRE, middle, 0, TAU, 96, UiStyle.WOOD, RING, true)
	_over.draw_arc(CENTRE, RADIUS, 0, TAU, 96, Color(UiStyle.SELECTED_BORDER, 0.8), 1.5, true)
	_over.draw_arc(CENTRE, RADIUS + RING, 0, TAU, 96, UiStyle.PANEL_BORDER, 1.2, true)
	var at: Vector2 = CENTRE + Vector2(0, RADIUS + 3.0)
	UiStyle.draw_diamond(_over, at, 13.0)
	var level: String = str(_progression.level)
	var font: Font = MapView.map_font()
	var w: float = font.get_string_size(level, HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x
	_over.draw_string(font, at + Vector2(-w * 0.5, 5.0), level, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, UiStyle.SELECTED_BORDER)


func _draw_bar(i: int, r: Rect2, color: Color) -> void:
	var bed: Color = Color(0.05, 0.04, 0.03, 0.6).lerp(Color(color, 0.75), _flashes[i] * 0.6)
	_over.draw_style_box(UiStyle.box(bed, UiStyle.EDGE.lerp(UiStyle.TEXT, _flashes[i]), 1, 5), r)
	var inner: Rect2 = r.grow(-3.0 if i == 0 else -2.0)
	if i == 0 and _shown > _shares[0]:
		_over.draw_rect(Rect2(inner.position, Vector2(inner.size.x * _shown, inner.size.y)), Color(0.95, 0.85, 0.7, 0.75))
	var w: float = inner.size.x * _shares[i]
	if w > 0.5:
		_fill(Rect2(inner.position, Vector2(w, inner.size.y)), color)


func _fill(r: Rect2, color: Color) -> void:
	var deep: Color = color.darkened(0.45)
	var a: Vector2 = r.position
	_over.draw_polygon(PackedVector2Array([a, a + Vector2(r.size.x, 0), r.end, a + Vector2(0, r.size.y)]), PackedColorArray([color, color, deep, deep]))


## The harder the blow, the redder.
func _flash(damage: int) -> void:
	if _vignette == null or not GameSettings.on(&"red_edges"):
		return
	var tw: Tween = create_tween()
	_vignette.color.a = clampf(1.6 * damage / float(_health.max_health), 0.12, 0.42)
	tw.tween_property(_vignette, "color:a", 0.0, 0.45)
