class_name HeroAnimator
extends Node
## Moves the hero's skeleton. Mixes the clips of wanderer.gltf itself, bone by
## bone, because he does several things at once:
## - the legs stand, walk, run or run backwards. One phase drives them all and
##   goes on with the distance covered, so the feet never slide;
## - an action (a cut, a spell) takes the upper body while he goes and the whole
##   body when he stands; a roll, a fall or picking takes all of it always;
## - the back twists between where the legs go and where he aims;
## - he leans into speeding up, braking and turning.
## Every change of action starts from the pose he is in and melts over a moment,
## so nothing ever jumps. Player3D says what to do; this only shows it.

## A foot lands (the dust). `left` = which one.
signal stepped(left: bool)

enum Part { UPPER, WHOLE }

## Metres covered by one cycle of the clips (tools/blender/hero_moves.py).
const STRIDE: Dictionary[StringName, float] = {&"walk": 1.5, &"run": 3.3, &"run_back": 2.1}
## Below this he walks, above RUN_FROM he runs, between it is mixed (m/s).
const WALK_TO: float = 1.5
const RUN_FROM: float = 3.2
const UPPER: PackedStringArray = ["spine", "chest", "neck", "head", "shoulder.L", "upper_arm.L", "forearm.L", "hand.L",
	"shoulder.R", "upper_arm.R", "forearm.R", "hand.R"]
## How the twist is shared out along the back.
const TWIST: Dictionary[String, float] = {"spine": 0.45, "chest": 0.4, "neck": 0.1, "head": 0.05}

## What the player does now: set every physics tick.
var speed: float = 0.0
var backwards: bool = false
## Radians from the legs to the aim, to his left.
var twist: float = 0.0
## Speeding up in his own frame (m/s²): x = to his left, y = forward.
var push: Vector2 = Vector2.ZERO
## Turning (radians per second).
var turning: float = 0.0
var _whirl: float = 0.0  # turns round himself still to come (radians)
var _whirl_speed: float = 0.0

var _skeleton: Skeleton3D
var _model: Node3D
var _clips: Dictionary[StringName, Animation] = {}
var _tracks: Dictionary[StringName, PackedInt32Array] = {}  # per bone, -1 = none
var _hips_track: Dictionary[StringName, int] = {}
var _bones: int = 0
var _mine: PackedInt32Array = []  # all but the net of the cloak (CapeCloth moves that)
var _upper: PackedByteArray = []
var _hips: int = 0
var _order: PackedInt32Array = []
var _twist_share: PackedFloat32Array = []

var _time: float = 0.0
var _phase: float = 0.0
var _moving: float = 0.0  # 0 stands .. 1 goes
var _gait: float = 0.0  # 0 walks .. 1 runs
var _back: float = 0.0
var _twist_now: float = 0.0
var _lean: Vector2 = Vector2.ZERO

var _action: StringName = &""
var _action_part: Part = Part.UPPER
var _action_time: float = 0.0
var _action_length: float = 0.0
var _stays: bool = false
var _legs_in: float = 0.0  # how much of the action the legs do

var _pose: Array[Quaternion] = []
var _pose_hips: Vector3 = Vector3.ZERO
var _from: Array[Quaternion] = []
var _from_hips: Vector3 = Vector3.ZERO
var _melt: float = 0.0
var _melt_length: float = 0.0


func setup(model: Node3D) -> void:
	_model = model
	_skeleton = model.find_child("Skeleton3D", true, false) as Skeleton3D
	var player: AnimationPlayer = model.find_child("AnimationPlayer", true, false) as AnimationPlayer
	player.active = false
	_skeleton.reset_bone_poses()
	_bones = _skeleton.get_bone_count()
	_hips = _skeleton.find_bone("hips")
	_pose.resize(_bones)
	_from.resize(_bones)
	_upper.resize(_bones)
	_mine.clear()
	_twist_share.resize(_bones)
	for b: int in _bones:
		if not CapeCloth.owns(_skeleton.get_bone_name(b)):
			_mine.append(b)
		_pose[b] = _skeleton.get_bone_pose_rotation(b)
		_upper[b] = 1 if _skeleton.get_bone_name(b) in UPPER else 0
		_twist_share[b] = TWIST.get(_skeleton.get_bone_name(b), 0.0)
	for clip: StringName in player.get_animation_list():
		var a: Animation = player.get_animation(clip)
		var of_bone: PackedInt32Array = []
		of_bone.resize(_bones)
		of_bone.fill(-1)
		for t: int in a.get_track_count():
			var b: int = _skeleton.find_bone(a.track_get_path(t).get_concatenated_subnames())
			if b < 0:
				continue
			if a.track_get_type(t) == Animation.TYPE_ROTATION_3D:
				of_bone[b] = t
			elif a.track_get_type(t) == Animation.TYPE_POSITION_3D and b == _hips:
				_hips_track[clip] = t
		_clips[clip] = a
		_tracks[clip] = of_bone
	_order.clear()
	for name: String in ["spine", "chest", "neck", "head"]:
		_order.append(_skeleton.find_bone(name))
	_pose_hips = _hips_at(&"idle", 0.0)


func has_clip(clip: StringName) -> bool:
	return _clips.has(clip)


## Plays `clip` once, stretched to `duration` seconds. `stays` = keeps its last pose (the fall).
func play(clip: StringName, duration: float, part: Part = Part.UPPER, melt: float = 0.09, stays: bool = false) -> void:
	if not _clips.has(clip):
		return
	_start_melt(melt)
	_action = clip
	_action_part = part
	_action_time = 0.0
	_action_length = maxf(duration, 0.05)
	_stays = stays
	_legs_in = 1.0 if part == Part.WHOLE or speed < 0.8 else 0.0


## Spins round himself `turns` times (0 = stops).
func whirl(turns: int, duration: float) -> void:
	_whirl = TAU * turns
	_whirl_speed = _whirl / maxf(duration, 0.05)


## Lets go of the action; the body goes back to what the legs do.
func stop(melt: float = 0.18) -> void:
	if _action != &"":
		_start_melt(melt)
		_action = &""


func current() -> StringName:
	return _action


## Straight to standing (getting up again somewhere else).
func reset() -> void:
	_action = &""
	_melt = 0.0
	_moving = 0.0
	_lean = Vector2.ZERO
	_twist_now = 0.0


func _start_melt(length: float) -> void:
	for b: int in _mine:
		_from[b] = _pose[b]
	_from_hips = _pose_hips
	_melt_length = length
	_melt = length


func _process(delta: float) -> void:
	if _skeleton != null:
		advance(minf(delta, 0.1))


func advance(delta: float) -> void:
	_time += delta
	if _action != &"":
		_action_time += delta
		if _action_time >= _action_length and not _stays:
			stop(0.2)
	_melt = maxf(0.0, _melt - delta)
	_step(delta)
	_mix()
	_twist_back(delta)
	for b: int in _mine:
		_skeleton.set_bone_pose_rotation(b, _pose[b])
	_skeleton.set_bone_pose_position(_hips, _pose_hips)
	_bend_over(delta)


# ---------------------------------------------------------------- parts

func _step(delta: float) -> void:
	_moving = move_toward(_moving, clampf((speed - 0.15) / 0.9, 0.0, 1.0), delta * 7.0)
	_gait = lerpf(_gait, smoothstep(WALK_TO, RUN_FROM, speed), 1.0 - exp(-12.0 * delta))
	_back = move_toward(_back, 1.0 if backwards else 0.0, delta * 7.0)
	if _moving <= 0.0:
		_phase = 0.95  # the next step starts with the left foot about to land
		return
	var stride: float = lerpf(lerpf(STRIDE[&"walk"], STRIDE[&"run"], _gait), STRIDE[&"run_back"], _back)
	var was: float = _phase
	_phase += maxf(speed, 0.5) / stride * delta
	if _action_part == Part.UPPER or _action == &"":
		if was < 0.5 and _phase >= 0.5:
			stepped.emit(false)
		elif _phase >= 1.0:
			stepped.emit(true)
	_phase = fposmod(_phase, 1.0)


func _mix() -> void:
	var whole: bool = _action != &"" and _action_part == Part.WHOLE
	_legs_in = 1.0 if whole else lerpf(_legs_in, 1.0 - smoothstep(0.3, 1.3, speed), 0.25)
	var melt: float = 0.0
	if _melt > 0.0:
		var m: float = _melt / _melt_length
		melt = m * m * (3.0 - 2.0 * m)
	var idle: float = fposmod(_time, _clips[&"idle"].length)
	var at: float = _action_time / _action_length * _clips[_action].length if _action != &"" else 0.0
	if _action != &"":
		at = minf(at, _clips[_action].length)
	for b: int in _mine:
		var q: Quaternion
		var in_action: float = 0.0
		if _action != &"":
			in_action = 1.0 if whole or _upper[b] == 1 else _legs_in
		if in_action < 1.0:
			q = _going(b, idle)
		if in_action > 0.0:
			var a: Quaternion = _turn(_action, b, at)
			q = a if in_action >= 1.0 else q.slerp(a, in_action)
		if melt > 0.0:
			q = q.slerp(_from[b], melt)
		_pose[b] = q
	var hips: Vector3 = _hips_at(&"idle", idle)
	if _moving > 0.0:
		var go: Vector3 = _hips_at(&"walk", _phase).lerp(_hips_at(&"run", _phase), _gait).lerp(_hips_at(&"run_back", _phase), _back)
		hips = hips.lerp(go, _moving)
	if _action != &"":
		var act: Vector3 = _clips[_action].position_track_interpolate(_hips_track[_action], at) if _hips_track.has(_action) else hips
		hips = hips.lerp(act, 1.0 if whole else _legs_in)
	_pose_hips = hips.lerp(_from_hips, melt)


## A bone of the standing or going body.
func _going(b: int, idle: float) -> Quaternion:
	if _moving <= 0.0:
		return _turn(&"idle", b, idle)
	var q: Quaternion
	if _gait < 0.01:
		q = _turn(&"walk", b, _phase * _clips[&"walk"].length)
	elif _gait > 0.99:
		q = _turn(&"run", b, _phase * _clips[&"run"].length)
	else:
		q = _turn(&"walk", b, _phase * _clips[&"walk"].length).slerp(_turn(&"run", b, _phase * _clips[&"run"].length), _gait)
	if _back > 0.0:
		q = q.slerp(_turn(&"run_back", b, _phase * _clips[&"run_back"].length), _back)
	return q if _moving >= 1.0 else _turn(&"idle", b, idle).slerp(q, _moving)


func _turn(clip: StringName, b: int, at: float) -> Quaternion:
	var t: int = _tracks[clip][b]
	return _clips[clip].rotation_track_interpolate(t, at) if t >= 0 else _skeleton.get_bone_rest(b).basis.get_rotation_quaternion()


func _hips_at(clip: StringName, at: float) -> Vector3:
	if not _hips_track.has(clip):
		return _skeleton.get_bone_rest(_hips).origin
	return _clips[clip].position_track_interpolate(_hips_track[clip], at if clip == &"idle" else at * _clips[clip].length)


## Turns the back, vertebra by vertebra, from where the legs go to where he aims.
func _twist_back(delta: float) -> void:
	var want: float = 0.0 if _action != &"" and _action_part == Part.WHOLE else twist
	_twist_now = lerpf(_twist_now, want, 1.0 - exp(-16.0 * delta))
	if absf(_twist_now) < 0.01:
		return
	var above: Quaternion = _pose[_hips]
	for b: int in _order:
		var turned: Quaternion = Quaternion(Vector3.UP, _twist_now * _twist_share[b]) * above * _pose[b]
		_pose[b] = (above.inverse() * turned).normalized()
		above = turned


## The whole body against the push: forward when he speeds up, back when he brakes, into the bend when he turns.
func _bend_over(delta: float) -> void:
	var want: Vector2 = Vector2.ZERO
	if _action == &"" or _action_part == Part.UPPER:
		want = Vector2(clampf(push.x * 0.006 + turning * speed * 0.011, -0.2, 0.2), clampf(push.y * 0.008, -0.16, 0.14))
	_lean = _lean.lerp(want, 1.0 - exp(-9.0 * delta))
	_whirl = maxf(0.0, _whirl - _whirl_speed * delta)
	_model.rotation = Vector3(_lean.y, _whirl, -_lean.x)
