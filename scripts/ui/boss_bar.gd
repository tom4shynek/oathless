class_name BossBar
extends Control
## The name and health of an elite enemy that has noticed the player, at the top middle.

const WIDTH: float = 560.0
const NEAR: float = 26.0

var enemy: Enemy3D
var _player: Player3D
var _shown: float = 1.0
var _since: float = 0.0


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	custom_minimum_size = Vector2(WIDTH, 60)
	modulate.a = 0.0


func setup(player: Player3D) -> void:
	_player = player


func _process(delta: float) -> void:
	_since += delta
	if _since > 0.25:
		_since = 0.0
		var found: Enemy3D = _find()
		if found != enemy:
			if found != null:
				_shown = _share(found)
			enemy = found
	var here: bool = _ok(enemy)
	modulate.a = move_toward(modulate.a, 1.0 if here else 0.0, delta * 3.0)
	if here:
		_shown = move_toward(_shown, _share(enemy), delta * 0.5)
		queue_redraw()


func _find() -> Enemy3D:
	if _player == null:
		return null
	for e: Enemy3D in Enemy3D.find_in_arc(get_tree(), Vector2(_player.global_position.x, _player.global_position.z), Vector2.ZERO, NEAR):
		if e.definition.elite and e.state in [Enemy3D.State.CHASE, Enemy3D.State.ATTACK, Enemy3D.State.HURT]:
			return e
	return enemy if _ok(enemy) and enemy.state != Enemy3D.State.RETURN and enemy.state != Enemy3D.State.IDLE and enemy.state != Enemy3D.State.WANDER else null


## (Untyped: he may have been freed, left far behind.)
func _ok(e: Variant) -> bool:
	return e != null and is_instance_valid(e) and not e.is_dead()


func _share(e: Enemy3D) -> float:
	return float(e.health.current) / float(maxi(e.health.max_health, 1))


func _draw() -> void:
	if not _ok(enemy):
		return
	var font: Font = MapView.map_font()
	var words: String = enemy.definition.display_name
	var w: float = font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, 26).x
	draw_string_outline(font, Vector2((size.x - w) * 0.5, 22), words, HORIZONTAL_ALIGNMENT_LEFT, -1, 26, 7, Color(0, 0, 0, 0.8))
	draw_string(font, Vector2((size.x - w) * 0.5, 22), words, HORIZONTAL_ALIGNMENT_LEFT, -1, 26, UiStyle.TITLE)
	var bar: Rect2 = Rect2((size.x - WIDTH) * 0.5, 34, WIDTH, 24)
	var inner: Rect2 = bar.grow(-6.0)
	draw_rect(inner, Color(0.06, 0.03, 0.03, 0.95))
	draw_rect(Rect2(inner.position, Vector2(inner.size.x * _shown, inner.size.y)), Color(0.95, 0.85, 0.7, 0.7))
	var f: float = inner.size.x * _share(enemy)
	if f > 0.5:
		draw_polygon(PackedVector2Array([inner.position, inner.position + Vector2(f, 0), inner.position + Vector2(f, inner.size.y), inner.position + Vector2(0, inner.size.y)]),
			PackedColorArray([Color(0.78, 0.2, 0.14), Color(0.78, 0.2, 0.14), Color(0.36, 0.05, 0.05), Color(0.36, 0.05, 0.05)]))
	UiStyle.draw_frame(self, bar, 6.0, false, 6)
	for x: float in [bar.position.x + 1.0, bar.end.x - 1.0]:
		UiStyle.draw_diamond(self, Vector2(x, bar.get_center().y), 13.0)
