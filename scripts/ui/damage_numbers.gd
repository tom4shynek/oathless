class_name DamageNumbers
extends Control
## Small numbers that jump from whoever was hurt – gold and larger for a
## critical hit, red for the player, green for what heals him.

var _player: Player3D


func setup(player: Player3D, bands: Array[EnemyBands3D]) -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_player = player
	for b: EnemyBands3D in bands:
		b.enemy_spawned.connect(_watch)
		for e: Enemy3D in b.present():
			_watch(e)
	player.health.damaged.connect(func(hit: HitInfo) -> void:
		_show(player.global_position + Vector3.UP * 1.9, str(hit.damage), Color(0.7, 0.95, 0.35) if hit.lingering else Color(1.0, 0.42, 0.34), 22))
	player.ate.connect(func(_item: ItemDefinition, healed: int) -> void:
		_show(player.global_position + Vector3.UP * 1.9, "+%d" % healed, UiStyle.GOOD, 24))
	player.dodged.connect(func() -> void:
		_show(player.global_position + Vector3.UP * 1.9, "Slipped away", Color(0.7, 0.9, 1.0), 20))
	player.blocked.connect(func() -> void:
		_show(player.global_position + Vector3.UP * 1.9, "Blocked", Color(0.95, 0.86, 0.62), 20))
	player.evaded.connect(func() -> void:
		_show(player.global_position + Vector3.UP * 1.9, "Dodged", Color(0.8, 0.95, 0.85), 20))


func _watch(e: Enemy3D) -> void:
	e.health.damaged.connect(func(hit: HitInfo) -> void:
		_show(e.global_position + Vector3.UP * (e.definition.height_3d * 0.85), str(hit.damage) + ("!" if hit.critical else ""),
			Color(1.0, 0.8, 0.3) if hit.critical else Color(0.78, 0.9, 0.5) if hit.lingering else Color(0.98, 0.95, 0.88),
			34 if hit.critical else 18 if hit.lingering else 23))


func _show(at: Vector3, words: String, color: Color, font_size: int) -> void:
	var camera: Camera3D = get_viewport().get_camera_3d()
	if not GameSettings.on(&"numbers") or camera == null or camera.is_position_behind(at):
		return
	var l: Label = UiStyle.text(words, font_size, color, true)
	add_child(l)
	l.reset_size()
	l.pivot_offset = l.size * 0.5
	l.position = camera.unproject_position(at) - l.size * 0.5 + Vector2(randf_range(-16, 16), 0)
	l.scale = Vector2.ONE * 1.5
	var tw: Tween = l.create_tween().set_parallel()
	tw.tween_property(l, "scale", Vector2.ONE, 0.18).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(l, "position:y", l.position.y - 46.0, 0.85).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tw.tween_property(l, "modulate:a", 0.0, 0.3).set_delay(0.55)
	tw.chain().tween_callback(l.queue_free)
