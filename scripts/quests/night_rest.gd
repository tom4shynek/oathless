class_name NightRest
extends CanvasLayer
## Waiting by a fire until it is dark: the picture goes black for a moment and it is night (WorldClock.skip_to_night).

const DARK: float = 0.9
const HOLD: float = 0.5


static func begin(parent: Node, clock: WorldClock) -> void:
	if clock == null or clock.is_night():
		return
	var rest: NightRest = NightRest.new()
	rest.name = "NightRest"
	rest.layer = 40
	var veil: ColorRect = ColorRect.new()
	veil.color = Color(0.01, 0.015, 0.03, 0.0)
	veil.set_anchors_preset(Control.PRESET_FULL_RECT)
	veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	rest.add_child(veil)
	parent.add_child(rest)
	var tw: Tween = rest.create_tween()
	tw.tween_property(veil, "color:a", 1.0, DARK)
	tw.tween_callback(clock.skip_to_night)
	tw.tween_interval(HOLD)
	tw.tween_property(veil, "color:a", 0.0, DARK * 1.5)
	tw.tween_callback(rest.queue_free)
