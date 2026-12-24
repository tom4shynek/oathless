class_name PlayerFrame
extends Control
## Top left: the hero's portrait in a light ring (the minimap's small sister),
## his level on a gold diamond, and the health bar in a translucent box like
## the action bar's slots (a pale trail shows what was just lost). Also reddens
## the screen's edges when he is hurt.

const CENTRE: Vector2 = Vector2(42.0, 42.0)
const RADIUS: float = 36.0
const RING: float = 5.0
const BOX: Rect2 = Rect2(34.0, 12.0, 322.0, 60.0)
const BAR: Rect2 = Rect2(98.0, 46.0, 244.0, 14.0)

var _vignette: ColorRect
var _health: HealthComponent
var _progression: Progression
var _status: StatusEffects
var _portrait: HeroPreview
var _over: Control
var _shown: float = 1.0
var _target: float = 1.0
var _time: float = 0.0


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	custom_minimum_size = Vector2(BOX.end.x, CENTRE.y * 2.0 + 12.0)


## `vignette` (optional) is a full-screen rect to flash red.
func setup(player: Player3D, vignette: ColorRect = null) -> void:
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
	_health.health_changed.connect(func(_c: int, _m: int) -> void: _on_changed())
	_health.damaged.connect(func(hit: HitInfo) -> void: _flash(hit.damage))
	_progression.level_up.connect(func(_l: int) -> void: _over.queue_redraw())
	_on_changed()
	_shown = _target


func text() -> String:
	return "%d / %d" % [_health.current, _health.max_health]


func _on_changed() -> void:
	_target = float(_health.current) / float(maxi(_health.max_health, 1))
	_over.queue_redraw()


func _process(delta: float) -> void:
	if _health == null:
		return
	_time += delta
	var before: float = _shown
	_shown = move_toward(_shown, _target, delta * 0.6) if _shown > _target else _target
	if before != _shown or _target < PlayerStats.HURT_SHARE or _status.poison_left > 0 or Engine.get_process_frames() % 20 == 0:
		_over.queue_redraw()


func _draw_over() -> void:
	_over.draw_style_box(UiStyle.box(Color(0.045, 0.034, 0.024, 0.5), Color(UiStyle.RARITY[0], 0.2), 2, 8), BOX)
	_draw_portrait()
	_draw_bar()
	var words: String = text()
	var at: Vector2 = Vector2(BAR.position.x + 2.0, BAR.position.y - 9.0)
	_over.draw_string_outline(ThemeDB.fallback_font, at, words, HORIZONTAL_ALIGNMENT_LEFT, -1, 17, 5, Color(0, 0, 0, 0.75))
	_over.draw_string(ThemeDB.fallback_font, at, words, HORIZONTAL_ALIGNMENT_LEFT, -1, 17, UiStyle.TEXT)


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


func _draw_bar() -> void:
	_over.draw_style_box(UiStyle.box(Color(0.05, 0.04, 0.03, 0.6), UiStyle.EDGE, 1, 5), BAR)
	var inner: Rect2 = BAR.grow(-3.0)
	_over.draw_rect(Rect2(inner.position, Vector2(inner.size.x * _shown, inner.size.y)), Color(0.95, 0.85, 0.7, 0.75))
	var red: Color = Color(0.56, 0.74, 0.2) if _status.poison_left > 0 else Color(0.86, 0.3, 0.24)
	if _target < PlayerStats.HURT_SHARE:
		red = red.lightened(0.14 + 0.14 * sin(_time * 6.0))
	var w: float = inner.size.x * _target
	if w > 0.5:
		var deep: Color = red.darkened(0.45)
		_over.draw_polygon(PackedVector2Array([inner.position, inner.position + Vector2(w, 0), inner.position + Vector2(w, inner.size.y), inner.position + Vector2(0, inner.size.y)]),
			PackedColorArray([red, red, deep, deep]))


## The harder the blow, the redder.
func _flash(damage: int) -> void:
	if _vignette == null or not GameSettings.on(&"red_edges"):
		return
	var tw: Tween = create_tween()
	_vignette.color.a = clampf(1.6 * damage / float(_health.max_health), 0.12, 0.42)
	tw.tween_property(_vignette, "color:a", 0.0, 0.45)
