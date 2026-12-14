class_name UiStyle
extends RefCounted
## Shared look for panels and slots: warm dark wood-and-parchment tones that
## sit on top of the painted world without shouting.

const PANEL_BG: Color = Color(0.11, 0.09, 0.07, 0.9)
const PANEL_BORDER: Color = Color(0.86, 0.74, 0.52, 0.45)
const SLOT_EMPTY_BG: Color = Color(0.06, 0.05, 0.04, 0.5)
const SLOT_EMPTY_BORDER: Color = Color(1.0, 1.0, 1.0, 0.08)
const SLOT_FULL_BG: Color = Color(0.25, 0.2, 0.15, 0.92)
const SLOT_FULL_BORDER: Color = Color(0.95, 0.84, 0.6, 0.35)
const SELECTED_BORDER: Color = Color(1.0, 0.8, 0.32, 1.0)
const TEXT: Color = Color(0.96, 0.93, 0.85)
const TEXT_DIM: Color = Color(0.8, 0.75, 0.66, 0.8)


static func box(bg: Color, border: Color, border_width: int = 2, radius: int = 8) -> StyleBoxFlat:
	var style: StyleBoxFlat = StyleBoxFlat.new()
	style.bg_color = bg
	style.border_color = border
	style.set_border_width_all(border_width)
	style.set_corner_radius_all(radius)
	style.anti_aliasing = true
	return style


static func panel() -> StyleBoxFlat:
	var style: StyleBoxFlat = box(PANEL_BG, PANEL_BORDER, 2, 12)
	style.shadow_color = Color(0, 0, 0, 0.35)
	style.shadow_size = 10
	style.set_content_margin_all(20)
	return style


static func label(node: Label, size: int, color: Color = TEXT) -> void:
	node.add_theme_font_size_override("font_size", size)
	node.add_theme_color_override("font_color", color)
	node.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	node.add_theme_constant_override("outline_size", 6)
