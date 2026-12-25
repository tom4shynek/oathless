class_name CompanyVision
extends Node3D
## The past seen for a while where something of it is left (a quest's `visions`): see-through people come up round it,
## say what they once said, one after another, and fade away. data: {"who": [[model, x, z, name], ...], "says": [[who, words], ...]}.

signal over

const FADE: float = 1.2
## Seconds a line stays: a little for each letter.
const LINE: float = 2.2
const LETTER: float = 0.045

var people: Array[NpcActor3D] = []
## The line being said (the count of them = all are said).
var line: int = -1
var _says: Array = []
var _left: float = FADE


static func make(data: Dictionary) -> CompanyVision:
	var v: CompanyVision = CompanyVision.new()
	v.name = "CompanyVision"
	v._says = data.get("says", [])
	for w: Array in data.get("who", []):
		var def: NpcDefinition = NpcDefinition.new()
		def.id = (w[3] as String).to_snake_case()
		def.display_name = w[3]
		def.model = w[0]
		def.ghost = true
		var a: NpcActor3D = NpcActor3D.make(def)
		a.position = Vector3(float(w[1]), 0.0, float(w[2]))
		v.people.append(a)
	return v


## Call once it stands where it should: puts each of them on the ground, turned to the middle of them.
func begin(height_at: Callable) -> void:
	var middle: Vector3 = Vector3.ZERO
	for a: NpcActor3D in people:
		add_child(a)
		a._say.no_depth_test = true  # leaves must not cover the words
		middle += a.position / people.size()
	for a: NpcActor3D in people:
		var at: Vector3 = a.global_position
		a.global_position.y = height_at.call(at.x, at.z)
		var to: Vector3 = middle - a.position
		a.rotation.y = atan2(to.x, to.z)
	var light: OmniLight3D = OmniLight3D.new()
	light.light_color = Color(0.5, 0.75, 1.0)
	light.light_energy = 0.0
	light.omni_range = 7.0
	light.position = middle + Vector3(0, 1.8, 0)
	add_child(light)
	SoundPlayer.at("vision_begin", light.global_position)
	create_tween().tween_property(light, "light_energy", 1.4, FADE)
	_fade(1.0, 0.0)


func _process(delta: float) -> void:
	_left -= delta
	if _left > 0.0:
		return
	line += 1
	if line < _says.size():
		var words: String = _says[line][1]
		_left = LINE + words.length() * LETTER
		for i: int in people.size():
			people[i].play("talk" if i == int(_says[line][0]) else "idle")
		people[int(_says[line][0])].say("%s\n%s" % [people[int(_says[line][0])].npc.display_name, _folded(words)], _left - 0.2)
	else:
		set_process(false)
		SoundPlayer.at("vision_end", global_position)
		_fade(0.0, 1.0)
		var tw: Tween = create_tween()
		tw.tween_interval(FADE + 0.1)
		tw.tween_callback(func() -> void:
			over.emit()
			queue_free())


## Long words over a head in lines of about forty letters.
static func _folded(words: String) -> String:
	var out: String = ""
	var width: int = 0
	for w: String in words.split(" "):
		if width > 0 and width + w.length() > 40:
			out += "\n"
			width = 0
		out += (" " if width > 0 else "") + w
		width += w.length() + 1
	return out


func _fade(from: float, to: float) -> void:
	for a: NpcActor3D in people:
		for m: Node in a.model.find_children("*", "GeometryInstance3D", true, false):
			(m as GeometryInstance3D).transparency = from
			create_tween().tween_property(m, "transparency", to, FADE)
