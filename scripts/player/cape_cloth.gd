class_name CapeCloth
extends Node
## Every cloak hangs on a net of bones (`cape_<row>_<column>`, made in tools/blender/hero.py); this moves the net like cloth:
## it has weight, the air of his running lifts it and runs through it in waves, his back and legs push it away.
## One for a figure (`CapeCloth.on(model)`), whatever cloak it wears: its own, a set's or a look of the wardrobe.

const ROWS: int = 4
const COLS: int = 5
## Row 0 (on the chest) stands this high; the columns stand round the back this far apart (as in hero.py).
const TOP: float = 1.30
const STEP: float = 1.0 / 60.0
const GRAVITY: float = 9.8
## How the air takes hold of it: across the cloth, along it.
const ACROSS: float = 2.6
const ALONG: float = 0.75
## Pull towards the shape it was sewn in: standing, and at a run.
const SHAPE: float = 15.0
const SHAPE_FAST: float = 2.0
const WAVES: float = 2.1
const BREEZE: float = 0.35
const FAR: float = 28.0
## From -> to, radius: what of the body the cloth can't pass.
const BODY: Array[Array] = [["chest", "hips", 0.150], ["hips", "spine", 0.160], ["thigh.L", "shin.L", 0.125], ["thigh.R", "shin.R", 0.125]]
## Points of the lower legs with their radius: these the cloth must always have on its inner side, however fast the heel flies up
## (bone, metres along it, radius).
const KICKS: Array[Array] = [["shin.L", 0.0, 0.10], ["shin.L", 0.20, 0.10], ["foot.L", 0.0, 0.10], ["foot.L", 0.13, 0.08],
	["shin.R", 0.0, 0.10], ["shin.R", 0.20, 0.10], ["foot.R", 0.0, 0.10], ["foot.R", 0.13, 0.08]]
const KICK_WIDE: float = 0.30

var _skeleton: Skeleton3D
var _chest: int = -1
var _bones: PackedInt32Array = []
var _rest: PackedVector3Array = []  # rows 0..ROWS in the skeleton's space
var _rest_basis: Array[Basis] = []
var _rest_frame: Array[Basis] = []
var _chest_rest: Transform3D
var _p: PackedVector3Array = []
var _v: PackedVector3Array = []
var _links: Array[PackedInt32Array] = []
var _long: PackedFloat32Array = []  # of the links
var _soft: PackedFloat32Array = []
var _reach: PackedFloat32Array = []  # farthest from its row 0
var _limbs: Array[PackedInt32Array] = []
var _limb_radius: PackedFloat32Array = []
var _kick_bones: PackedInt32Array = []
var _time: float = 0.0
var _left: float = 0.0
var _set: bool = false
var _scale: float = 1.0
var _was: Vector3 = Vector3.ZERO
var _air: float = 0.0  # speed of the air round him, smoothed


## Lets the cloaks of this figure blow; null when its skeleton has no net for them.
static func on(model: Node3D) -> CapeCloth:
	var skeleton: Skeleton3D = model.find_child("Skeleton3D", true, false) as Skeleton3D
	if skeleton == null or skeleton.find_bone("cape_1_0") < 0:
		return null
	var old: CapeCloth = skeleton.get_node_or_null("CapeCloth") as CapeCloth
	if old != null:
		return old
	var cloth: CapeCloth = CapeCloth.new()
	cloth.name = "CapeCloth"
	cloth.process_priority = 50  # after whoever moves the skeleton
	cloth._setup(skeleton)
	skeleton.add_child(cloth)
	return cloth


## Is this bone one of the net (nobody else should turn it)?
static func owns(bone_name: String) -> bool:
	return bone_name.begins_with("cape_")


func _setup(skeleton: Skeleton3D) -> void:
	_skeleton = skeleton
	_chest = skeleton.find_bone("chest")
	_chest_rest = skeleton.get_bone_global_rest(_chest)
	for c: int in COLS:
		_rest.append(Vector3.ZERO)
	for r: int in range(1, ROWS + 1):
		for c: int in COLS:
			var b: int = skeleton.find_bone("cape_%d_%d" % [r, c])
			_bones.append(b)
			var at: Transform3D = skeleton.get_bone_global_rest(b)
			_rest.append(at.origin)
			_rest_basis.append(at.basis)
	for c: int in COLS:  # above the first row, as far as that is above the second, a little closer to him
		var a: Vector3 = _rest[COLS + c]
		_rest[c] = Vector3(a.x * 0.96, TOP, a.z * 0.96)
	for i: int in range(COLS, _rest.size()):
		_rest_frame.append(_frame(_rest, i).inverse())
	for r: int in ROWS + 1:
		for c: int in COLS:
			var i: int = r * COLS + c
			_reach.append(0.0 if r == 0 else _reach[i - COLS] + _rest[i].distance_to(_rest[i - COLS]))
			if r > 0:
				_link(i - COLS, i, 1.0)
				if c > 0:
					_link(i - 1, i, 0.7)
					_link(i - COLS - 1, i, 0.35)
				if c < COLS - 1:
					_link(i - COLS + 1, i, 0.35)
			if r > 1:
				_link(i - 2 * COLS, i, 0.12)
	for limb: Array in BODY:
		var ends: PackedInt32Array = [skeleton.find_bone(limb[0]), skeleton.find_bone(limb[1])]
		_limbs.append(ends)
		_limb_radius.append(limb[2])
	for kick: Array in KICKS:
		_kick_bones.append(skeleton.find_bone(kick[0]))
	_p = _rest.duplicate()
	_v.resize(_rest.size())


func _link(a: int, b: int, soft: float) -> void:
	var pair: PackedInt32Array = [a, b]
	_links.append(pair)
	_long.append(_rest[a].distance_to(_rest[b]))
	_soft.append(soft)


## Down the cloth, across it, out of it.
static func _frame(p: PackedVector3Array, i: int) -> Basis:
	var c: int = i % COLS
	var down: Vector3 = p[i] - p[i - COLS]
	if i + COLS < p.size():
		down = down.normalized() + (p[i + COLS] - p[i]).normalized()
	var across: Vector3 = p[i + 1 if c < COLS - 1 else i] - p[i - 1 if c > 0 else i]
	down = down.normalized()
	var out: Vector3 = across.cross(down)
	if out.length_squared() < 1e-8:
		return Basis.IDENTITY
	out = out.normalized()
	return Basis(out.cross(down) * -1.0, down, out)


## Hangs it straight again (he appeared somewhere else).
func settle() -> void:
	_set = false


func _process(delta: float) -> void:
	if delta <= 0.0 or not _skeleton.is_visible_in_tree() or not _worn():
		_set = false
		return
	var cam: Camera3D = _skeleton.get_viewport().get_camera_3d()
	var place: Transform3D = _skeleton.get_global_transform_interpolated() if _skeleton.is_inside_tree() else _skeleton.global_transform
	if cam != null and cam.global_position.distance_squared_to(place.origin) > FAR * FAR:
		_set = false
		return
	advance(minf(delta, 0.1), place)


## One frame; `place` = where the skeleton is.
func advance(delta: float, place: Transform3D) -> void:
	var chest: Transform3D = _skeleton.get_bone_global_pose(_chest)
	var body: Transform3D = place * chest * _chest_rest.affine_inverse()
	var hang: Transform3D = _hanging(chest, place)
	if not _set or _p[2].distance_to(body * _rest[2]) > 1.2:
		_scale = place.basis.get_scale().x
		for i: int in _rest.size():
			_p[i] = body * _rest[i]
			_v[i] = Vector3.ZERO
		_was = body * _rest[2]
		_set = true
		_left = 0.0
	var going: Vector3 = (body * _rest[2] - _was) / delta
	_was = body * _rest[2]
	_air = lerpf(_air, going.length(), 1.0 - exp(-8.0 * delta))
	# what the cloth has to keep out of
	var from: PackedVector3Array = []
	var to: PackedVector3Array = []
	for limb: PackedInt32Array in _limbs:
		from.append(place * _skeleton.get_bone_global_pose(limb[0]).origin)
		to.append(place * _skeleton.get_bone_global_pose(limb[1]).origin)
	var kicks: PackedVector3Array = []
	for k: int in KICKS.size():
		kicks.append(place * _skeleton.get_bone_global_pose(_kick_bones[k]) * Vector3(0, KICKS[k][1], 0))
	var pins: PackedVector3Array = []
	for c: int in COLS:
		pins.append(body * _rest[c])
	var home: PackedVector3Array = []
	for r: Vector3 in _rest:
		home.append(hang * r)
	var starts: PackedVector3Array = _p.slice(0, COLS)
	_left += delta
	var steps: int = mini(int(_left / STEP), 9)
	_left = fmod(_left, STEP)
	for s: int in steps:
		_time += STEP
		for c: int in COLS:
			_p[c] = starts[c].lerp(pins[c], float(s + 1) / steps)
		_step(home, from, to, kicks, place.origin.y + 0.035 * _scale)
	_show(place, chest)


## Where the cloak would hang on a still body: with the chest's turn, but upright.
func _hanging(chest: Transform3D, place: Transform3D) -> Transform3D:
	var turn: Basis = chest.basis * _chest_rest.basis.inverse()
	var ahead: Vector3 = turn.z
	var flat: Basis = Basis(Vector3.UP, atan2(ahead.x, ahead.z)) if absf(ahead.y) < 0.85 else turn.orthonormalized()
	var top: Vector3 = chest * _chest_rest.affine_inverse() * _rest[2]
	return place * Transform3D(flat, top - flat * _rest[2])


func _step(home: PackedVector3Array, from: PackedVector3Array, to: PackedVector3Array, kicks: PackedVector3Array, floor_y: float) -> void:
	var before: PackedVector3Array = _p.duplicate()
	var fast: float = smoothstep(0.8, 4.0, _air)
	var shape: float = lerpf(SHAPE, SHAPE_FAST, fast)
	var beat: float = _time * (4.0 + 1.9 * _air)
	var gust: Vector3 = Vector3(sin(_time * 0.7), 0.0, cos(_time * 0.53)) * BREEZE * (1.0 + 0.6 * sin(_time * 1.9))
	for i: int in range(COLS, _p.size()):
		@warning_ignore("integer_division")
		var r: int = i / COLS
		var c: int = i % COLS
		var out: Vector3 = _frame(_p, i).z
		var wind: Vector3 = gust - _v[i]
		var through: Vector3 = out * wind.dot(out)
		var pull: Vector3 = through * ACROSS + (wind - through) * ALONG
		# waves run down the cloth, a little askew
		var wave: float = sin(beat - r * 1.35 + c * 0.55) + 0.55 * sin(beat * 1.63 - r * 2.1 - c * 1.15 + 1.7)
		pull += out * wave * WAVES * minf(_air, 7.0) * fast * (0.25 + 0.25 * r)
		pull += (home[i] - _p[i]) * shape
		pull.y -= GRAVITY * lerpf(0.15, 1.0, fast)  # standing, the sewn shape already hangs
		_v[i] += pull * STEP
		_p[i] += _v[i] * STEP
	for turn: int in 3:
		for k: int in _links.size():
			var a: int = _links[k][0]
			var b: int = _links[k][1]
			var d: Vector3 = _p[b] - _p[a]
			var far: float = d.length()
			if far < 1e-5:
				continue
			var fix: Vector3 = d * ((far - _long[k] * _scale) / far * _soft[k])
			if a < COLS:
				_p[b] -= fix
			else:
				_p[a] += fix * 0.5
				_p[b] -= fix * 0.5
		for i: int in range(COLS, _p.size()):
			for l: int in from.size():
				var along: Vector3 = to[l] - from[l]
				var at: float = clampf((_p[i] - from[l]).dot(along) / maxf(along.length_squared(), 1e-6), 0.0, 1.0)
				var off: Vector3 = _p[i] - from[l] - along * at
				var room: float = _limb_radius[l] * _scale
				var near: float = off.length()
				if near < room and near > 1e-5:
					_p[i] += off * ((room - near) / near)
			if _p[i].y < floor_y:
				_p[i].y = floor_y
	_kicked(kicks)
	for i: int in range(COLS, _p.size()):
		var pin: Vector3 = _p[i % COLS]
		var away: Vector3 = _p[i] - pin
		var most: float = _reach[i] * _scale * 1.03
		if away.length_squared() > most * most:
			_p[i] = pin + away.normalized() * most
		_v[i] = ((_p[i] - before[i]) / STEP).limit_length(14.0) * 0.992


## A leg that would come out through the cloth takes it along instead.
func _kicked(kicks: PackedVector3Array) -> void:
	var wide: float = KICK_WIDE * _scale
	for k: int in kicks.size():
		var nearest: int = -1
		var best: float = 0.36 * _scale * _scale
		for i: int in range(COLS, _p.size()):
			var far: float = _p[i].distance_squared_to(kicks[k])
			if far < best:
				best = far
				nearest = i
		if nearest < 0:
			continue
		var frame: Basis = _frame(_p, nearest)
		var d: Vector3 = kicks[k] - _p[nearest]
		var deep: float = d.dot(frame.z) + float(KICKS[k][2]) * _scale
		if deep <= 0.0:
			continue
		if nearest >= ROWS * COLS and d.dot(frame.y) > 0.10 * _scale:
			continue  # under the hem
		var push: Vector3 = frame.z * minf(deep, 0.09 * _scale)
		for i: int in range(COLS, _p.size()):
			var aside: Vector3 = _p[i] - kicks[k]
			aside -= frame.z * aside.dot(frame.z)
			_p[i] += push * smoothstep(wide, wide * 0.45, aside.length())


func _show(place: Transform3D, chest: Transform3D) -> void:
	var into: Transform3D = place.affine_inverse()
	var here: PackedVector3Array = []
	for q: Vector3 in _p:
		here.append(into * q)
	var from_chest: Transform3D = chest.affine_inverse()
	for k: int in _bones.size():
		var turn: Basis = _frame(here, k + COLS) * _rest_frame[k]
		_skeleton.set_bone_pose(_bones[k], from_chest * Transform3D(turn * _rest_basis[k], here[k + COLS]))


## Does he wear anything that hangs on the net, and is it seen?
func _worn() -> bool:
	for n: Node in _skeleton.get_children():
		var mesh: MeshInstance3D = n as MeshInstance3D
		if mesh == null or not mesh.visible or mesh.skin == null:
			continue
		if not mesh.has_meta(&"cape"):
			mesh.set_meta(&"cape", _uses_net(mesh))
		if mesh.get_meta(&"cape"):
			return true
	return false


## Some of its points hang on the net (every skin names all the bones).
static func _uses_net(mesh: MeshInstance3D) -> bool:
	var net: Dictionary[int, bool] = {}
	for i: int in mesh.skin.get_bind_count():
		if owns(mesh.skin.get_bind_name(i)):
			net[i] = true
	if net.is_empty():
		return false
	for s: int in mesh.mesh.get_surface_count():
		var arrays: Array = mesh.mesh.surface_get_arrays(s)
		var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
		var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
		for i: int in range(0, bones.size(), 7):
			if weights[i] > 0.3 and net.has(bones[i]):
				return true
	return false
