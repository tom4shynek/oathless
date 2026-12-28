class_name DebugCommands
extends Node
## Commands for trying things out: what the console (DebugConsole) and the debug menu (DebugMenu) run, and what
## `--give=` on the command line does. A line is written as on the command line, `give=wood*200` (with or without
## the leading --, several after one another), or with spaces, `give wood 200`. Knows nothing of who asks: run()
## answers in words.

## Something was done (the line, what came of it).
signal ran(line: String, answer: String)

## name -> [how it is written, what it does]. The order is that of `help`.
const COMMANDS: Dictionary[String, Array] = {
	"help": ["help", "this list"],
	"give": ["give=wood*200,iron_sword+9", "things into the backpack (*N = how many, +N = enchanted)"],
	"items": ["items=sword", "ids of the items with that in their name"],
	"time": ["time=night", "morning, noon, dusk, night, dawn; +5 = five minutes on; stop, go"],
	"day": ["day=1", "that many days on"],
	"night": ["night", "just before dusk"],
	"event": ["event=storm", "storm, raiders, hunt, wagon; calm = the storm is over"],
	"events": ["events=fast", "something happens every half minute; events=normal"],
	"tp": ["tp=wolf_territory", "to a place, or tp=120,-40"],
	"places": ["places", "ids of the places for tp"],
	"heal": ["heal", "full health, mana and stamina"],
	"god": ["god", "nothing hurts you; again = off"],
	"speed": ["speed=3", "runs that many times faster; 1 = as before"],
	"level": ["level=10", "up to that level"],
	"xp": ["xp=500", "experience"],
	"points": ["points=10", "skill points"],
	"spawn": ["spawn=wolf*3", "enemies or animals in front of you"],
	"enemies": ["enemies", "ids for spawn"],
	"kill": ["kill=30", "everything living within that many metres"],
	"reveal": ["reveal", "the whole map"],
	"unlock-all": ["unlock-all", "recipes of all stations"],
	"all-cosmetics": ["all-cosmetics", "every look, companion and glowing thing"],
}
const TIMES: Dictionary[String, float] = {"morning": 0.05, "noon": 0.35, "dusk": WorldClock.DUSK, "night": WorldClock.DEEP, "dawn": WorldClock.DAWN}
const EVENTS: PackedStringArray = ["storm", "raiders", "hunt", "wagon", "calm"]
## They need more than a spot to stand on (his hollow, the stag's own ways).
const NO_SPAWN: PackedStringArray = ["corrupted_guardian", "white_stag"]
const MOST_ITEMS: int = 9999
const MOST_ENEMIES: int = 20
const MOST_DAYS: int = 100

var player: Player3D
var world: ForestWorld
var clock: WorldClock
var events: WorldEvents
var story: Story
var explored: ExploredMap
var wild: WildSpawns3D
var camera: FollowCamera3D
var bands: Array[EnemyBands3D] = []
## Gives every look (Main3D's, shared with `--all-cosmetics`).
var give_looks: Callable
var _pace: float = 0.0  # his own running speed, once it was changed


## Runs a line and says what came of it.
func run(line: String) -> String:
	var answers: PackedStringArray = []
	for c: PackedStringArray in parse(line):
		answers.append(_do(c[0], c[1]))
	var answer: String = "\n".join(answers)
	if answer != "":
		ran.emit(line.strip_edges(), answer)
	return answer


## The commands of a line as [name, value].
static func parse(line: String) -> Array[PackedStringArray]:
	var out: Array[PackedStringArray] = []
	var words: PackedStringArray = line.strip_edges().split(" ", false)
	if words.is_empty():
		return out
	if words[0].contains("=") or words[0].begins_with("--"):
		for w: String in words:
			out.append(PackedStringArray([w.get_slice("=", 0).trim_prefix("--").to_lower(), w.substr(w.find("=") + 1).to_lower() if w.contains("=") else ""]))
	else:
		out.append(PackedStringArray([words[0].to_lower(), " ".join(words.slice(1)).to_lower()]))
	return out


## What can stand after `command=` (for Tab in the console).
static func options(command: String) -> PackedStringArray:
	match command:
		"give", "items":
			return _files("res://data/items")
		"spawn":
			return _enemy_ids()
		"tp":
			return PackedStringArray(["home", "waystone", "encampment"] + WorldPlaces.PLACES.keys())
		"time":
			return PackedStringArray(TIMES.keys() + ["stop", "go"])
		"event":
			return EVENTS
		"events":
			return ["fast", "normal"]
	return []


## Puts things into an inventory: "wood*200,iron_sword+9" or "wood 200". `only_new` = a single plain thing he has already is left out.
static func give(to: Inventory, what: String, only_new: bool = false) -> PackedStringArray:
	var said: PackedStringArray = []
	var entries: PackedStringArray = []
	for word: String in what.replace(" ", ",").split(",", false):
		if word.is_valid_int() and not entries.is_empty() and not entries[-1].contains("*"):
			entries[-1] += "*" + word  # "wood 200"
		else:
			entries.append(word)
	for entry: String in entries:
		var id: String = entry.get_slice("+", 0).get_slice("*", 0)
		var item: ItemDefinition = ItemDefinition.by_id(id) if id != "" else null
		if item == null:
			said.append(_unknown("item", id, options("give")))
			continue
		var level: int = clampi(entry.get_slice("+", 1).get_slice("*", 0).to_int() if entry.contains("+") else 0, 0, ItemDefinition.MAX_ENCHANT)
		var many: int = clampi(entry.get_slice("*", 1).get_slice("+", 0).to_int() if entry.contains("*") else 1, 1, MOST_ITEMS)
		if only_new and level == 0 and many == 1 and to.has(id):
			continue
		var before: Array[bool] = []
		for i: int in to.all_size():
			before.append(to.get_slot(i) == null)
		var got: int = many - to.add(item, many)
		if level > 0 and item.enchantable():
			for i: int in to.all_size():
				var stack: ItemStack = to.get_slot(i)
				if before[i] and stack != null and stack.item == item:
					to.set_enchant(i, level)
		if got == 0:
			said.append("%s: the backpack is full" % item.display_name)
			continue
		said.append("%d × %s" % [got, item.named(level if item.enchantable() else 0)]
			+ (" (no room for %d more)" % (many - got) if got < many else "")
			+ (" (can't be enchanted)" if level > 0 and not item.enchantable() else ""))
	return said


func _do(command: String, value: String) -> String:
	match command:
		"help", "?":
			return "\n".join(COMMANDS.values().map(func(c: Array) -> String: return "%s  –  %s" % c))
		"give":
			return "\n".join(give(player.inventory, value)) if value != "" else _usage(command)
		"items":
			return _list(options("give"), value)
		"enemies":
			return _list(options("spawn"), value)
		"places":
			return _list(options("tp"), value)
		"time":
			return _time(value)
		"day":
			clock.pass_time(clampi(value.to_int() if value != "" else 1, 1, MOST_DAYS))
			return "Day %d" % (clock.day + 1)
		"night":
			clock.go_to(WorldClock.DUSK - 0.01)
			return "The sun is about to set"
		"event":
			return _event(value)
		"events":
			if value not in ["fast", "normal"]:
				return _usage(command)
			events.set_fast(value == "fast")
			return "Something happens every half minute" if value == "fast" else "Things happen as usual"
		"tp":
			return _travel(value)
		"heal":
			if player.is_dead():
				return "Too late, he has fallen; he gets up by himself"
			player.health.heal(player.health.max_health)
			player.mana.refill()
			player.stamina.refill()
			player.status.clear()
			return "Whole again"
		"god":
			player.health.invulnerable = value == "on" or (value != "off" and not player.health.invulnerable)
			return "Nothing hurts you now" if player.health.invulnerable else "You can be hurt again"
		"speed":
			return _speed(value)
		"level":
			if value.to_int() <= player.progression.level:
				return "He is on level %d already, only a higher one can be set (up to %d)" % [player.progression.level, Progression.MAX_LEVEL]
			player.progression.reach(value.to_int())
			return "Level %d, %d skill points" % [player.progression.level, player.progression.points]
		"xp":
			if value.to_int() <= 0:
				return _usage(command)
			player.progression.gain(value.to_int())
			return "Level %d, %d of %d experience" % [player.progression.level, player.progression.experience, player.progression.needed()]
		"points":
			if value.to_int() <= 0:
				return _usage(command)
			player.progression.refund(value.to_int())
			return "%d skill points" % player.progression.points
		"spawn":
			return _spawn(value)
		"kill":
			return _kill(value.to_float() if value != "" else 30.0)
		"reveal":
			explored.reveal_all()
			return "The whole map is known"
		"unlock-all":
			story.teach_all()
			return "All stations can be made"
		"all-cosmetics":
			give_looks.call()
			return "Every look is in the wardrobe"
	return _unknown("command", command, PackedStringArray(COMMANDS.keys())) + "  (help = the list)"


func _time(value: String) -> String:
	if value == "stop" or value == "go":
		clock.running = value == "go"
		return "Time goes on" if clock.running else "Time stands still"
	if value.is_valid_float() and value.to_float() > 0.0:
		clock.pass_time(minf(value.to_float() / WorldClock.DAY_MINUTES, MOST_DAYS))
	elif TIMES.has(value):
		clock.go_to(TIMES[value])
	elif value != "":
		return _usage("time")
	return "Day %d, minute %d of %d%s" % [clock.day + 1, floori(clock.time * WorldClock.DAY_MINUTES), roundi(WorldClock.DAY_MINUTES), ", night" if clock.is_night() else ""]


func _event(value: String) -> String:
	if not EVENTS.has(value):
		return _usage("event")
	if value == "calm":
		events.calm()
		return "The storm is over"
	return "It begins: " + value if events.start(value) else "No room for it here, try it elsewhere (raiders and the wagon need a road)"


func _speed(value: String) -> String:
	if not value.is_valid_float() or value.to_float() <= 0.0:
		return _usage("speed")
	if _pace == 0.0:
		_pace = player.max_speed
	var times: float = clampf(value.to_float(), 0.1, 10.0)
	player.max_speed = _pace * times
	return "Runs %s times as fast" % String.num(times, 2)


func _travel(value: String) -> String:
	if player.is_dead():
		return "He has fallen, wait until he gets up"
	var to: Vector2
	var parts: PackedStringArray = value.replace(" ", ",").split(",", false)
	if parts.size() == 2 and parts[0].is_valid_float() and parts[1].is_valid_float():
		to = Vector2(parts[0].to_float(), parts[1].to_float())
	else:
		var id: String = value.replace(" ", "_").replace("'", "")
		var spawn: Vector3 = world.spawn_point()
		if id == "home":
			to = Vector2(spawn.x, spawn.z)
		elif WorldPlaces.PLACES.has(id):
			to = WorldPlaces.centre(id)
		elif options("tp").has(id) and world.scatter.sites.has(id):
			to = world.scatter.sites[id]
		else:
			return _usage("tp") if id == "" else _unknown("place", id, options("tp"))
	var at: Vector2 = _open_ground(to)
	if at == Vector2.INF:
		return "Nobody can stand there"
	player.velocity = Vector3.ZERO
	player.step_to(at, player.facing())
	_settle_camera()
	return "%s (%d, %d)" % [world.place_name(at.x, at.y), roundi(at.x), roundi(at.y)]


## The jump leaves the drawn body behind for a tick: again once it has caught up (as WaystoneTravel does).
func _settle_camera() -> void:
	if camera == null:
		return
	camera.snap()
	for i: int in 2:
		await get_tree().physics_frame
	player.reset_physics_interpolation()
	await get_tree().process_frame
	camera.snap()


## The nearest spot to `p` where somebody can stand, clear of trunks and walls; INF = none.
func _open_ground(p: Vector2, reach: float = 40.0) -> Vector2:
	var near: Array[Vector3] = world.scatter.obstacles.filter(func(o: Vector3) -> bool: return Vector2(o.x, o.y).distance_to(p) < reach + o.z + 1.0)
	for ring: int in int(reach):
		var n: int = maxi(1, ring * 6)
		for k: int in n:
			var q: Vector2 = p + Vector2.from_angle(TAU * k / n) * ring
			if world.is_walkable(q.x, q.y) and not near.any(func(o: Vector3) -> bool: return Vector2(o.x, o.y).distance_to(q) < o.z + 0.6):
				return q
	return Vector2.INF


func _spawn(value: String) -> String:
	var id: String = value.get_slice("*", 0).get_slice(" ", 0)
	if id == "":
		return _usage("spawn")
	if not options("spawn").has(id):
		return _unknown("enemy", id, options("spawn"))
	var count: String = value.trim_prefix(id).trim_prefix("*").strip_edges()
	var members: Array[EnemyDefinition] = []
	for i: int in clampi(count.to_int() if count != "" else 1, 1, MOST_ENEMIES):
		members.append(load("res://data/enemies/%s.tres" % id) as EnemyDefinition)
	var at: Vector2 = _open_ground(player.ground() + player.facing() * 9.0)
	if at == Vector2.INF:
		return "No room for them here"
	var came: Array[Enemy3D] = wild.add_travellers(members, PackedVector2Array([at]), 0.0)
	return "%d × %s, level %d" % [came.size(), members[0].display_name, came[0].level if not came.is_empty() else 0]


func _kill(reach: float) -> String:
	var fell: int = 0
	for b: EnemyBands3D in bands:
		for e: Enemy3D in b.present():
			if not e.is_dead() and e.ground().distance_to(player.ground()) <= reach and e.receive_hit(HitInfo.new(1000000, player.ground(), 0.0, player)):
				fell += 1
	return "%d fell within %d m" % [fell, roundi(reach)]


static func _enemy_ids() -> PackedStringArray:
	return PackedStringArray(Array(_files("res://data/enemies")).filter(func(id: String) -> bool: return not NO_SPAWN.has(id)))


static func _files(folder: String) -> PackedStringArray:
	var out: PackedStringArray = []
	for f: String in ResourceLoader.list_directory(folder):
		if f.ends_with(".tres"):
			out.append(f.get_basename())
	out.sort()
	return out


static func _usage(command: String) -> String:
	return "%s  –  %s" % COMMANDS[command]


static func _list(ids: PackedStringArray, part: String) -> String:
	var hits: PackedStringArray = _like(ids, part)
	return ", ".join(hits) if not hits.is_empty() else "Nothing with \"%s\" in it" % part


static func _like(ids: PackedStringArray, part: String) -> PackedStringArray:
	return PackedStringArray(Array(ids).filter(func(id: String) -> bool: return part == "" or id.contains(part.replace(" ", "_"))))


static func _unknown(kind: String, id: String, ids: PackedStringArray) -> String:
	var close: Array = Array(_like(ids, id)) if id != "" else []
	if close.is_empty():
		close = Array(ids).filter(func(other: String) -> bool: return other.similarity(id) > 0.6)
	return "No %s \"%s\"" % [kind, id] + (", did you mean %s?" % ", ".join(PackedStringArray(close.slice(0, 6))) if not close.is_empty() else "")
