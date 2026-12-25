class_name CampMusic
extends Node
## The main song: it plays at the homestead and nowhere else. It begins once the player stands in the world (begin()), dies away
## as he walks out and comes back as he returns: soon after, where it stopped; after a long way, from its beginning.
## When it is over the wood is heard alone for a while. It steps back for a talk and falls silent for a fight.

const SONG: String = "res://assets/audio/music/home.ogg"
## Heard whole this far from the middle of the clearing (m), and not at all from there on.
const FULL: float = 20.0
const GONE: float = 46.0
const LOUD_DB: float = -10.0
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
## Whether somebody talks with him (main: the DialogueWindow is open).
var talking: Callable = func() -> bool: return false
var begun: bool = false
## 0 .. 1: how much of it is heard now.
var share: float = 0.0
var _song: AudioStreamPlayer
var _away: float = 0.0
var _rest: float = 0.0
var _calm: float = AFTER_FIGHT


## Can it be heard now?
static func is_heard() -> bool:
	return is_instance_valid(_now) and _now.share > 0.1


func setup(p_hero: Node3D) -> void:
	hero = p_hero
	process_mode = Node.PROCESS_MODE_ALWAYS  # it goes on while a window is open
	_song = AudioStreamPlayer.new()
	_song.stream = load(SONG)
	_song.bus = GameSettings.bus(GameSettings.MUSIC)
	_song.volume_db = -80.0
	_song.finished.connect(func() -> void: _rest = PAUSE)
	add_child(_song)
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


func _process(delta: float) -> void:
	if not begun or not is_instance_valid(hero):
		return
	var here: float = share_at(Vector2(hero.global_position.x, hero.global_position.z))
	if not get_tree().paused:
		_calm = 0.0 if here > 0.0 and _is_fight() else _calm + delta
	var fight: bool = _calm < AFTER_FIGHT
	var want: float = 0.0 if fight else here * (UNDER_TALK if talking.call() else 1.0)
	share = move_toward(share, want, delta / (QUICK if fight else SWELL))
	_song.volume_db = LOUD_DB + linear_to_db(maxf(share, 0.0001))
	_rest = maxf(_rest - delta, 0.0)
	if here <= 0.0:
		_away += delta
	elif want > 0.0:
		if _away > FORGET:
			_song.stop()
			_song.stream_paused = false
			_rest = 0.0
		_away = 0.0
		if not _song.playing and not _song.stream_paused and _rest <= 0.0:  # (a paused one does not count as playing)
			_song.play()
	if _song.playing or _song.stream_paused:
		_song.stream_paused = share < NOTHING and want <= 0.0


func _is_fight() -> bool:
	for n: Node in get_tree().get_nodes_in_group(Enemy3D.AWAKE):
		var e: Enemy3D = n as Enemy3D
		if e != null and not e.is_dead() and e.is_hostile() and e.global_position.distance_to(hero.global_position) < FIGHT:
			return true
	return false
