class_name SoundPlayer
extends Node
## Plays the sounds of the SoundBank: `at()` somewhere in the world, `tell()` from no place (menus, signs). Both may be
## called from anywhere, like SkillFx; without a player of sounds (tests, tools) they do nothing. Every sound has a
## few variants, never the same twice running, each time a little higher or lower. The ears are the hero's, not the
## camera's (it hangs 24 m away): an AudioListener3D goes with him.

const VOICES: int = 28
const SIGNS: int = 8
## The same sound again only after this long (s): ten blows at once are one.
const GAP: float = 0.045
const JITTER: float = 0.06
## A voice: loudness (dB), and how far somebody speaking in the world is heard (m).
const SPEECH_DB: float = -3.0
const SPEECH_FAR: float = 32.0
## Heard at its full loudness up to this share of how far it carries.
const NEAR: float = 0.2

## Somebody spoke in the world, or a sound was made (for tests).
signal made(id: String)

static var now: SoundPlayer

var bank: SoundBank
var hero: Node3D
var _streams: Dictionary[String, Array] = {}
var _last: Dictionary[String, int] = {}
var _when: Dictionary[String, float] = {}
var _voices: Array[AudioStreamPlayer3D] = []
var _signs: Array[AudioStreamPlayer] = []
var _next_voice: int = 0
var _next_sign: int = 0
var _ears: AudioListener3D
var _talker: AudioStreamPlayer
var _passer: AudioStreamPlayer3D
var _clock: float = 0.0


## A sound at a place in the world. `gap` = not again before that many seconds.
static func at(id: String, where: Vector3, pitch: float = 1.0, db: float = 0.0, gap: float = GAP) -> void:
	if is_instance_valid(now):
		now.play_at(id, where, pitch, db, gap)


## A sound from no place.
static func tell(id: String, pitch: float = 1.0, db: float = 0.0) -> void:
	if is_instance_valid(now):
		now.play(id, pitch, db)


## Says `words` in the voice of `who` (NPC id), if they are recorded: in a talk (from no place), or in the world from where
## `from` stands. One speaks at a time: a talk silences who speaks in passing, in passing nobody breaks in.
static func speak(who: String, words: String, from: Node3D = null) -> void:
	if is_instance_valid(now):
		now.speak_now(who, words, from)


static func is_speaking() -> bool:
	return is_instance_valid(now) and (now._talker.playing or now._passer.playing)


static func hush() -> void:
	if is_instance_valid(now):
		now._talker.stop()
		now._passer.stop()


func setup(p_hero: Node3D) -> void:
	hero = p_hero
	process_mode = Node.PROCESS_MODE_ALWAYS
	bank = load(SoundBank.PATH) as SoundBank
	for id: String in bank.sounds:
		var all: Array = []
		for n: int in int(bank.sounds[id]["count"]):
			var s: AudioStreamWAV = load(SoundBank.file(id, n + 1)) as AudioStreamWAV
			all.append(AmbientLife._looping(s) if bank.sounds[id]["loop"] else s)
		_streams[id] = all
	for i: int in VOICES:
		var v: AudioStreamPlayer3D = voice()
		v.process_mode = Node.PROCESS_MODE_PAUSABLE  # the world holds its breath with the game
		_voices.append(v)
	for i: int in SIGNS:
		var s: AudioStreamPlayer = AudioStreamPlayer.new()
		add_child(s)
		_signs.append(s)
	_talker = AudioStreamPlayer.new()
	_talker.volume_db = SPEECH_DB
	_talker.bus = GameSettings.bus(GameSettings.VOICES)
	add_child(_talker)
	_passer = voice()
	_passer.process_mode = Node.PROCESS_MODE_PAUSABLE
	_passer.bus = _talker.bus
	_passer.volume_db = SPEECH_DB
	_passer.max_db = SPEECH_DB
	_passer.unit_size = 9.0
	_passer.max_distance = SPEECH_FAR
	_ears = AudioListener3D.new()
	add_child(_ears)
	_ears.make_current()
	now = self


func _exit_tree() -> void:
	if now == self:
		now = null


func _process(delta: float) -> void:
	_clock += delta
	var cam: Camera3D = get_viewport().get_camera_3d()
	if is_instance_valid(hero) and cam != null:
		_ears.global_transform = Transform3D(Basis(Vector3.UP, cam.global_rotation.y), hero.global_position + Vector3.UP * 1.4)


## One more source of sound in the world (also for the loops of WorldAmbience).
func voice() -> AudioStreamPlayer3D:
	var v: AudioStreamPlayer3D = AudioStreamPlayer3D.new()
	v.bus = GameSettings.bus(GameSettings.EFFECTS)
	add_child(v)
	return v


func speak_now(who: String, words: String, from: Node3D) -> void:
	if from != null and is_speaking():
		return
	var said: AudioStream = bank.spoken(who, words)
	if said == null:
		return
	if from == null:
		hush()
		_talker.stream = said
		_talker.play()
	else:
		_passer.global_position = from.global_position + Vector3.UP * 1.6
		_passer.stream = said
		_passer.play()
	made.emit("voice_" + who)


func has(id: String) -> bool:
	return _streams.has(id)


## Loudness and reach of `id` on a source.
func tune(v: AudioStreamPlayer3D, id: String, db: float = 0.0) -> void:
	var about: Dictionary = bank.sounds[id]
	v.volume_db = float(about["db"]) + db
	v.max_db = clampf(v.volume_db, -24.0, 6.0)  # standing in it is no louder than near it
	v.unit_size = maxf(float(about["far"]) * NEAR, 1.0)
	v.max_distance = maxf(float(about["far"]), 1.0)


func play_at(id: String, where: Vector3, pitch: float = 1.0, db: float = 0.0, gap: float = GAP) -> void:
	if not _streams.has(id):
		return
	var far: float = bank.sounds[id]["far"]
	if far <= 0.0 or get_tree().paused:  # with the game stopped only the signs can be heard
		play(id, pitch, db, gap)
		return
	if is_instance_valid(hero) and hero.global_position.distance_to(where) > far or not _free(id, gap):
		return
	var v: AudioStreamPlayer3D = _voices[_next_voice]
	for i: int in VOICES:  # a silent one, else the one that has played longest
		var other: AudioStreamPlayer3D = _voices[(_next_voice + i) % VOICES]
		if not other.playing:
			v = other
			_next_voice = (_next_voice + i) % VOICES
			break
	_next_voice = (_next_voice + 1) % VOICES
	tune(v, id, db)
	v.stream = _pick(id)
	v.pitch_scale = pitch * randf_range(1.0 - JITTER, 1.0 + JITTER)
	v.global_position = where
	v.play()
	made.emit(id)


func play(id: String, pitch: float = 1.0, db: float = 0.0, gap: float = GAP) -> void:
	if not _streams.has(id) or not _free(id, gap):
		return
	var s: AudioStreamPlayer = _signs[_next_sign]
	_next_sign = (_next_sign + 1) % SIGNS
	s.bus = GameSettings.bus(GameSettings.SIGNS if float(bank.sounds[id]["far"]) <= 0.0 else GameSettings.EFFECTS)
	s.volume_db = float(bank.sounds[id]["db"]) + db
	s.pitch_scale = pitch
	s.stream = _pick(id)
	s.play()
	made.emit(id)


## One of its variants, not the one heard last.
func _pick(id: String) -> AudioStream:
	var all: Array = _streams[id]
	var i: int = randi() % all.size()
	if all.size() > 1 and i == _last.get(id, -1):
		i = (i + 1) % all.size()
	_last[id] = i
	return all[i]


func _free(id: String, gap: float) -> bool:
	if _clock - _when.get(id, -100.0) < gap:
		return false
	_when[id] = _clock
	return true
