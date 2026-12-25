class_name CampMusic
extends Node
## The songs of the homestead, one by day and one by night: they play there and nowhere else. It begins once the player stands in the world (begin()), dies away
## as he walks out and comes back as he returns: soon after, where it stopped; after a long way, from its beginning.
## When it is over the wood is heard alone for a while. It steps back for a talk and falls silent for a fight.

const DAY_SONG: String = "res://assets/audio/music/home.ogg"
const NIGHT_SONG: String = "res://assets/audio/music/home_night.ogg"
## Heard whole this far from the middle of the clearing (m), and not at all from there on.
const FULL: float = 20.0
const GONE: float = 46.0
const DAY_DB: float = -10.0
const NIGHT_DB: float = -12.0
## Darkness (WorldClock) over which the day's song dies away and the night's rises; dusk takes nearly two minutes.
const DAY_OUT: Vector2 = Vector2(0.05, 0.5)
const NIGHT_IN: Vector2 = Vector2(0.5, 0.9)
## How much of it is left under a talk.
const UNDER_TALK: float = 0.35
## Away longer than this (s), and it begins anew.
const FORGET: float = 120.0
## Only the wood between two times (s).
const PAUSE: float = 90.0
## A fight this near (m) silences it, and it stays so for a moment (s) after.
const FIGHT: float = 26.0
const AFTER_FIGHT: float = 6.0
## Seconds to swell and to die away; quicker when a fight begins.
const SWELL: float = 4.0
const QUICK: float = 1.2
const NOTHING: float = 0.002

static var _now: CampMusic

var hero: Node3D
var clock: WorldClock
## Whether somebody talks with him (main: the DialogueWindow is open).
var talking: Callable = func() -> bool: return false
var begun: bool = false
## 0 .. 1: how much of it is heard now.
var share: float = 0.0
var _day: Song
var _night: Song
var _away: float = 0.0
var _calm: float = AFTER_FIGHT


## Can it be heard now?
static func is_heard() -> bool:
	return is_instance_valid(_now) and _now.share > 0.1


func setup(p_hero: Node3D, p_clock: WorldClock = null) -> void:
	hero = p_hero
	clock = p_clock
	process_mode = Node.PROCESS_MODE_ALWAYS  # it goes on while a window is open
	_day = Song.new(self, DAY_SONG, DAY_DB)
	_night = Song.new(self, NIGHT_SONG, NIGHT_DB)
	_now = self


func _exit_tree() -> void:
	if _now == self:
		_now = null


## The loading screen is gone: from here on it may be heard.
func begin() -> void:
	begun = true


## How much of it belongs to this place (0 .. 1).
static func share_at(p: Vector2) -> float:
	return 1.0 - smoothstep(FULL, GONE, p.distance_to(ForestTerrain.CLEARING_C))


## How much of the day's (night = false) or the night's song belongs to a darkness of 0 .. 1: at dusk the one dies away before the
## other rises, at dawn the other way round. The birds and the crickets follow the same darkness.
static func part_of(night: bool, dark: float) -> float:
	return smoothstep(NIGHT_IN.x, NIGHT_IN.y, dark) if night else 1.0 - smoothstep(DAY_OUT.x, DAY_OUT.y, dark)


func _process(delta: float) -> void:
	if not begun or not is_instance_valid(hero):
		return
	var here: float = share_at(Vector2(hero.global_position.x, hero.global_position.z))
	if not get_tree().paused:
		_calm = 0.0 if here > 0.0 and _is_fight() else _calm + delta
	var fight: bool = _calm < AFTER_FIGHT
	var want: float = 0.0 if fight else here * (UNDER_TALK if talking.call() else 1.0)
	share = move_toward(share, want, delta / (QUICK if fight else SWELL))
	if here <= 0.0:
		_away += delta
	elif want > 0.0:
		if _away > FORGET:
			_day.forget()
			_night.forget()
		_away = 0.0
	var dark: float = clock.darkness() if clock != null else 0.0
	_day.go_on(delta, share, want, part_of(false, dark))
	_night.go_on(delta, share, want, part_of(true, dark))


func _is_fight() -> bool:
	for n: Node in get_tree().get_nodes_in_group(Enemy3D.AWAKE):
		var e: Enemy3D = n as Enemy3D
		if e != null and not e.is_dead() and e.is_hostile() and e.global_position.distance_to(hero.global_position) < FIGHT:
			return true
	return false


## One of the two songs: how much of it the hour allows, and its rest after its end.
class Song extends RefCounted:
	var player: AudioStreamPlayer
	var part: float = 0.0
	var rest: float = 0.0
	var loud: float

	func _init(owner: Node, path: String, db: float) -> void:
		loud = db
		player = AudioStreamPlayer.new()
		player.stream = load(path)
		player.bus = GameSettings.bus(GameSettings.MUSIC)
		player.volume_db = -80.0
		player.finished.connect(func() -> void: rest = PAUSE)
		owner.add_child(player)

	## It will begin anew.
	func forget() -> void:
		player.stop()
		player.stream_paused = false
		rest = 0.0

	func go_on(delta: float, share: float, want: float, hour: float) -> void:
		part = move_toward(part, hour, delta / SWELL)  # (the hour can jump)
		var heard: float = share * part
		player.volume_db = loud + linear_to_db(maxf(heard, 0.0001))
		rest = maxf(rest - delta, 0.0)
		if hour <= 0.0 and part <= 0.0:
			if player.playing or player.stream_paused or rest > 0.0:
				forget()
			return
		if want > 0.0 and hour > 0.0 and not player.playing and not player.stream_paused and rest <= 0.0:  # (a paused one does not count as playing)
			player.play()
		if player.playing or player.stream_paused:
			player.stream_paused = share < NOTHING and want <= 0.0
