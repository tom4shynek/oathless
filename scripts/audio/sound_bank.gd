class_name SoundBank
extends Resource
## Which sounds the game has and who makes them (data/audio/sound_bank.tres, written by tools/audio/prepare.py –
## change them there). A sound `id` lies in assets/audio/sfx/<id>_1.wav, _2 ...

const PATH: String = "res://data/audio/sound_bank.tres"

## id -> {"count": how many of it, "db": loudness, "far": heard this far (m; 0 = comes from no place), "loop"}
@export var sounds: Dictionary = {}
## Enemy id -> {"notice", "attack", "hurt", "death", "howl": sound ids; "body": what a blade meets ("flesh" if not said, "wood",
## "bone"); "pitch": deeper for the big ones; "own": sounds the pitch does not touch}
@export var creatures: Dictionary = {}
## Station id -> the sound of making something there.
@export var stations: Dictionary = {}
## How the name of a quest thing begins -> its sound when used.
@export var things: Dictionary = {}
## NPC id -> {words: name of the recording in assets/audio/voices}. Words changed in data/npcs are simply not heard.
@export var voices: Dictionary = {}


static func file(id: String, n: int) -> String:
	return "res://assets/audio/sfx/%s_%d.wav" % [id, n]


## The recording of `words` as `who` (NPC id) says them, null = there is none.
func spoken(who: String, words: String) -> AudioStream:
	var name: String = (voices.get(who, {}) as Dictionary).get(words, "")
	return load("res://assets/audio/voices/%s.wav" % name) as AudioStream if name != "" else null


## The sound of a quest thing ("" = none of its own).
func of_thing(target: String) -> String:
	for start: String in things:
		if target.begins_with(start):
			return things[start]
	return ""
