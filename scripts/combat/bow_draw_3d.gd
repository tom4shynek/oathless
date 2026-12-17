class_name BowDraw3D
extends Node3D
## A bow being drawn: turns it upright towards where he aims (the hand alone would lay it flat), holds the
## arrow between his hands until it leaves, then lets the bow down again.

var _player: Player3D
var _lands: float = 0.5
var _whole: float = 0.8
var _time: float = 0.0
var _arrow: Node3D
var _bow: Node3D
var _rest: Transform3D


static func draw(player: Player3D, item: ItemDefinition, lands: float, whole: float) -> BowDraw3D:
	var d: BowDraw3D = BowDraw3D.new()
	d._player = player
	d._lands = lands
	d._whole = whole
	d._bow = player.held_tool()
	if item != null:
		d._arrow = Arrow3D.model_of(item)
		d.add_child(d._arrow)
	player.get_parent().add_child(d)
	return d


func _ready() -> void:
	process_priority = 10  # after the hands have moved
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	visible = false
	if is_instance_valid(_bow):
		_rest = HeroOutfit.bow_grip(_player._visual)


## Broken off.
func let_go() -> void:
	if is_instance_valid(_bow):
		_bow.transform = _rest
	queue_free()


func _process(delta: float) -> void:
	_time += delta
	if not is_instance_valid(_player) or not is_instance_valid(_bow) or _time >= _whole:
		let_go()
		return
	var way: Vector3 = Vector3(_player.facing().x, 0.0, _player.facing().y)
	var up: float = smoothstep(0.0, 0.3 * _lands, _time) * (1.0 - smoothstep(_lands + (_whole - _lands) * 0.7, _whole, _time))
	var hand: Vector3 = _player.hand_point(Player3D.BOW_BONE)
	var aimed: Basis = Basis.looking_at(way, Vector3.UP, true) * Basis(Vector3.BACK, deg_to_rad(-8.0))
	_bow.transform = _rest
	var still: Quaternion = _bow.global_basis.get_rotation_quaternion()
	_bow.global_basis = Basis(still.slerp(aimed.get_rotation_quaternion(), up))
	visible = _arrow != null and _time > _lands * 0.28 and _time < _lands
	if not visible:
		return
	var back: Vector3 = _player.hand_point(Player3D.HAND_BONE)
	var line: Vector3 = hand + Vector3.UP * 0.03 - back
	if line.length() > 0.05:
		global_basis = Basis.looking_at(line, Vector3.UP, true)
	global_position = back + line.normalized() * 0.36
