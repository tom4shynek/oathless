class_name SaveMark
extends Control
## The oath ring glimmers for a moment under the portrait: the journey is saved.

const EMBLEM: Texture2D = preload("res://assets/title/emblem_ring_gold.png")
const HEIGHT: float = 34.0

var _tween: Tween


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	modulate.a = 0.0


func glimmer() -> void:
	if _tween != null:
		_tween.kill()
	_tween = create_tween()
	_tween.tween_property(self, "modulate:a", 0.85, 0.4)
	_tween.tween_interval(1.1)
	_tween.tween_property(self, "modulate:a", 0.0, 0.9)


func _draw() -> void:
	var wide: float = HEIGHT * EMBLEM.get_width() / EMBLEM.get_height()
	draw_texture_rect(EMBLEM, Rect2(0, 0, wide, HEIGHT), false)
	var at: Vector2 = Vector2(wide + 8.0, 23.0)
	draw_string_outline(MapView.map_font(), at, "Saved", HORIZONTAL_ALIGNMENT_LEFT, -1, 18, 5, Color(0, 0, 0, 0.75))
	draw_string(MapView.map_font(), at, "Saved", HORIZONTAL_ALIGNMENT_LEFT, -1, 18, UiStyle.CAPTION)
