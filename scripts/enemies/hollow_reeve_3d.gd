class_name HollowReeve3D
extends Guardian3D
## The Hollow Reeve, boss of the Gloamfields: fights as the Guardian does (Guardian3D) with movements of his own – cuts and
## backhands, a whirl of the mill sail on his back, the staff into the threshing floor, roots under the feet – and
## twice calls those who still work his fields.

const REEVE: Dictionary[StringName, Dictionary] = {
	&"claws": {"anim": &"attack"},
	&"slam": {"anim": &"slam", "time": 2.3, "hit": 0.51, "reach": 6.4, "rest": 7.5, "damage": 20, "radius": 5.0},
	&"whirl": {"anim": &"whirl", "time": 2.6, "hit": 0.45, "reach": 5.0, "rest": 9.0, "damage": 16, "radius": 5.4},
	&"roots": {"anim": &"roots", "time": 2.5, "hit": 0.44, "reach": 17.0, "rest": 8.0, "damage": 13, "radius": 1.9},
	&"roar": {"anim": &"summon", "time": 2.8, "hit": 0.58, "reach": 99.0, "rest": 0.0},
}


func _init() -> void:
	tint = Color(1.0, 0.8, 0.45)


func moves() -> Dictionary[StringName, Dictionary]:
	return REEVE


func _first_rests() -> Dictionary[StringName, float]:
	return {&"slam": 4.0, &"whirl": 6.5, &"roots": 2.5}


func _begin_move(m: StringName) -> void:
	super(m)
	if m == &"claws" and _rng.randf() < 0.4:
		_play(&"backhand", _length())
	elif m == &"whirl":
		_ring(ground(), &"whirl")


func _attack(me: Vector2, delta: float) -> void:
	super(me, 0.0 if _move_now == &"whirl" else delta)


## The ring on the ground shows how far the sail reaches.
func _ring(at: Vector2, m: StringName) -> void:
	var move: Dictionary = REEVE[m]
	var blow: GroundStrike3D = GroundStrike3D.new()
	blow.style = "shock"
	blow.radius = move["radius"]
	blow.delay = _length() * float(move["hit"])
	blow.target = target
	blow.tint = tint
	blow.hit = HitInfo.new(move["damage"], at, 7.0, self)
	get_parent().add_child(blow)
	blow.global_position = Vector3(at.x, world.height_at(at.x, at.y) if world != null else global_position.y, at.y)
