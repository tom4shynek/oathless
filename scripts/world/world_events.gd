class_name WorldEvents
extends Node3D
## Things that happen in Wildwood by themselves, now and then, near the player but not under
## his nose: a storm rolls over (rain, wind in the crowns, lightning and thunder), a goblin war
## band marches down a road, wolves run a herd of deer through the wood, robbers go through an
## ambushed wagon (their chest is for whoever drives them off). Nothing of it is saved: an event
## is gone with the journey's next loading. `--events=fast` = one every half minute (trying out).

signal started(kind: String)

const KINDS: Array[String] = ["raiders", "hunt", "wagon"]
## Seconds to the first event and between two; the same for storms.
const FIRST: Vector2 = Vector2(150.0, 260.0)
const BETWEEN: Vector2 = Vector2(240.0, 480.0)
const STORM_FIRST: Vector2 = Vector2(420.0, 900.0)
const STORM_BETWEEN: Vector2 = Vector2(900.0, 1500.0)

var world: ForestWorld
var player: Player3D
var wild: WildSpawns3D
var chests: WorldChests3D
var life: AmbientLife
## Told when something begins (title, words).
var tell: Callable
## How strong the storm is now (0 .. 1).
var storm: float = 0.0
## The wagons robbed so far (their spots), for the map and the tests.
var wagons: Array[Vector2] = []
var _storm_plan: Vector3 = Vector3.ZERO  # rise ends, hold ends, fall ends (seconds from its start); 0 = none
var _storm_t: float = 0.0
var _next: float
var _next_storm: float
var _next_flash: float = 4.0
var _last: String = ""
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _thunder: AudioStreamPlayer
var _bolt: DirectionalLight3D
var _bolt_left: float = 0.0
var _pending_wagon: Vector2 = Vector2.INF
var _fast: bool = false


func setup(p_world: ForestWorld, p_player: Player3D, p_wild: WildSpawns3D, p_chests: WorldChests3D, p_life: AmbientLife) -> void:
	world = p_world
	player = p_player
	wild = p_wild
	chests = p_chests
	life = p_life
	_rng.randomize()
	_fast = OS.get_cmdline_user_args().has("--events=fast")
	_next = 30.0 if _fast else _rng.randf_range(FIRST.x, FIRST.y)
	_next_storm = 45.0 if _fast else _rng.randf_range(STORM_FIRST.x, STORM_FIRST.y)
	_thunder = AudioStreamPlayer.new()
	_thunder.stream = load(SoundBank.file("thunder_roll", 1))
	_thunder.volume_db = 0.0
	_thunder.bus = GameSettings.bus(GameSettings.WEATHER)
	add_child(_thunder)
	_bolt = DirectionalLight3D.new()  # the flash: cold white from high up, for a blink or two
	_bolt.light_color = Color(0.82, 0.88, 1.0)
	_bolt.light_energy = 0.0
	_bolt.shadow_enabled = false
	_bolt.rotation = Vector3(deg_to_rad(-70.0), deg_to_rad(30.0), 0.0)
	_bolt.visible = false
	add_child(_bolt)


func _process(delta: float) -> void:
	if player == null or not is_instance_valid(player):
		return
	_next -= delta
	_next_storm -= delta
	if _next <= 0.0:
		_next = 30.0 if _fast else _rng.randf_range(BETWEEN.x, BETWEEN.y)
		var kinds: Array[String] = KINDS.filter(func(k: String) -> bool: return k != _last)
		start(kinds[_rng.randi() % kinds.size()])
	if _next_storm <= 0.0 and _storm_plan == Vector3.ZERO:
		_next_storm = 60.0 if _fast else _rng.randf_range(STORM_BETWEEN.x, STORM_BETWEEN.y)
		start("storm")
	_weather(delta)
	if _pending_wagon != Vector2.INF and _here().distance_to(_pending_wagon) < 45.0:
		_pending_wagon = Vector2.INF
		_say("An ambushed wagon", "Robbers are going through its load")


## Begins an event of `kind` now (storm, raiders, hunt, wagon); false = no room for it here.
func start(kind: String, plan: float = -1.0) -> bool:
	var ok: bool = false
	match kind:
		"storm":
			var hold: float = plan if plan > 0.0 else _rng.randf_range(90.0, 160.0)
			_storm_plan = Vector3(25.0, 25.0 + hold, 60.0 + hold)
			_storm_t = 0.0
			_say("A storm is coming", "The wind turns and the light goes grey")
			ok = true
		"raiders":
			ok = _raiders()
		"hunt":
			ok = _hunt()
		"wagon":
			ok = _wagon()
	if ok:
		_last = kind
		started.emit(kind)
	return ok


## Something every half minute (as `--events=fast`), or as usual again.
func set_fast(on: bool) -> void:
	_fast = on
	_next = 30.0 if on else _rng.randf_range(BETWEEN.x, BETWEEN.y)
	_next_storm = 45.0 if on else _rng.randf_range(STORM_BETWEEN.x, STORM_BETWEEN.y)


# ---------------------------------------------------------------- the storm

## The storm is over at once.
func calm() -> void:
	_storm_plan = Vector3.ZERO
	set_storm(0.0)


func _weather(delta: float) -> void:
	if _storm_plan != Vector3.ZERO:
		_storm_t += delta
		if _storm_t < _storm_plan.x:
			storm = smoothstep(0.0, _storm_plan.x, _storm_t)
		elif _storm_t < _storm_plan.y:
			storm = 1.0
		elif _storm_t < _storm_plan.z:
			storm = 1.0 - smoothstep(_storm_plan.y, _storm_plan.z, _storm_t)
		else:
			storm = 0.0
			_storm_plan = Vector3.ZERO
	set_storm(storm)
	if _bolt_left > 0.0:
		_bolt_left -= delta
		var k: float = clampf(_bolt_left / 0.35, 0.0, 1.0)
		_bolt.light_energy = k * k * 5.0 * (0.6 + 0.4 * sin(_bolt_left * 90.0))
		_bolt.visible = _bolt_left > 0.0
	if storm > 0.7:
		_next_flash -= delta
		if _next_flash <= 0.0:
			_next_flash = _rng.randf_range(7.0, 18.0)
			lightning()


## Sets how stormy it is (0 .. 1) for the air, the woods and the small life.
func set_storm(k: float) -> void:
	storm = k
	if world.air != null:
		world.air.storm = k
	if life != null:
		life.storm = k
	RenderingServer.global_shader_parameter_set(&"wind_storm", k)


func lightning() -> void:
	if world.air != null:
		world.air.flash = 1.0 if not GameSettings.on(&"calm_flashes") else 0.12
	if not GameSettings.on(&"calm_flashes"):
		_bolt_left = 0.35
		_bolt.visible = true
		_bolt.light_energy = 5.0
	_thunder.pitch_scale = _rng.randf_range(0.85, 1.1)
	get_tree().create_timer(_rng.randf_range(0.8, 3.5)).timeout.connect(_thunder.play)


# ---------------------------------------------------------------- bands on the road

## A goblin war band down the nearest road, from far ahead of the player, past him and on.
func _raiders() -> bool:
	var road: PackedVector2Array = _road_near(_here())
	if road.size() < 2:
		return false
	var near: int = _nearest(road, _here())
	var dir: int = 1 if _rng.randf() < 0.5 else -1
	if near + dir * 30 < 0 or near + dir * 30 >= road.size():
		dir = -dir
	var from: int = clampi(near + dir * 30, 0, road.size() - 1)
	var way: PackedVector2Array = []
	var i: int = from
	while i >= 0 and i < road.size() and way.size() < 70:
		way.append(road[i])
		i -= dir
	if way.size() < 10 or way[0].distance_to(_here()) < 60.0:
		return false
	var band: Array[EnemyDefinition] = []
	for id: String in ["forest_goblin", "forest_goblin", "goblin_shaman", "forest_goblin"]:
		band.append(load("res://data/enemies/%s.tres" % id) as EnemyDefinition)
	wild.add_travellers(band, way, 1.25, false, 2.5)
	_say("Goblin raiders on the road", "A war band is marching this way")
	return true


## Wolves running a herd of deer through the wood, across the way in front of the player.
func _hunt() -> bool:
	var here: Vector2 = _here()
	var facing: Vector3 = -player.global_basis.z
	var centre: Vector2 = here + Vector2(facing.x, facing.z).normalized() * 28.0
	for attempt: int in 12:
		var across: Vector2 = Vector2.from_angle(_rng.randf() * TAU)
		var way: PackedVector2Array = []
		for k: int in range(-10, 13):
			var p: Vector2 = centre + across * k * 10.0
			if world.is_walkable(p.x, p.y) and world.terrain.pond_dist(p) > 1.4 and world.terrain.taint(p) < 0.02 and WorldPlaces.at(p, 6.0, true) == "":
				way.append(p)
		if way.size() < 16:
			continue
		var deer: Array[EnemyDefinition] = []
		for k: int in 4:
			deer.append(load("res://data/enemies/deer.tres") as EnemyDefinition)
		var wolves: Array[EnemyDefinition] = []
		for k: int in 3:
			wolves.append(load("res://data/enemies/wolf.tres") as EnemyDefinition)
		wild.add_travellers(deer, way, 4.6, true, 3.5)
		var behind: PackedVector2Array = [way[0] - (way[1] - way[0]).normalized() * 24.0]
		behind.append_array(way)
		wild.add_travellers(wolves, behind, 4.9, true, 2.5)
		_say("Wolves on the hunt", "Something is running through the wood")
		return true
	return false


## Robbers at an overturned wagon by a road, a little way off; their chest stands by it.
func _wagon() -> bool:
	var road: PackedVector2Array = _road_near(_here())
	if road.size() < 2:
		return false
	var near: int = _nearest(road, _here())
	for attempt: int in 16:
		var i: int = clampi(near + (_rng.randi_range(14, 26) * (1 if _rng.randf() < 0.5 else -1)), 1, road.size() - 2)
		var along: Vector2 = (road[i + 1] - road[i - 1]).normalized()
		var at: Vector2 = road[i] + along.orthogonal() * (5.0 if _rng.randf() < 0.5 else -5.0)
		if at.distance_to(_here()) < 50.0 or not world.is_walkable(at.x, at.y) or WorldPlaces.at(at, 8.0, true) != "" or world.terrain.taint(at) > 0.02 \
				or world.terrain.brook_dist(at) < 4.0 or world.terrain.place_mask(at) > 0.05 or _near_site(at, 10.0):
			continue
		_set_wagon(at, along)
		var robbers: Array[EnemyDefinition] = []
		for k: int in 3:
			robbers.append(load("res://data/enemies/forest_bandit.tres") as EnemyDefinition)
		wild.add_travellers(robbers, PackedVector2Array([at + along * 3.0]), 0.0, false, 4.0)
		wagons.append(at)
		_pending_wagon = at
		return true
	return false


func _set_wagon(at: Vector2, along: Vector2) -> void:
	var root: Node3D = Node3D.new()
	root.name = "AmbushedWagon"
	add_child(root)
	var yaw: float = atan2(along.x, along.y)
	var parts: Array = [["folk_wagon", Vector2.ZERO, yaw + 0.3, 1.0, 0.35], ["crates", Vector2(2.6, -1.4), yaw, 1.0, 0.0],
		["crates", Vector2(-1.8, 2.2), yaw + 1.2, 0.85, 0.2], ["camp_stuff", Vector2(-2.4, -1.8), yaw, 1.0, 0.0],
		["branch", Vector2(1.5, 2.8), yaw + 0.7, 1.2, 0.0]]
	for part: Array in parts:
		var names: Array = world.scatter.families.get(part[0], [])
		if names.is_empty():
			continue
		var mesh: Mesh = world.scatter.kit_mesh(names[_rng.randi() % names.size()])
		if mesh == null:
			continue
		var off: Vector2 = (part[1] as Vector2).rotated(-yaw)
		var p: Vector2 = at + off
		var mi: MeshInstance3D = MeshInstance3D.new()
		mi.mesh = mesh
		var b: Basis = Basis(Vector3.UP, part[2]).scaled(Vector3.ONE * float(part[3]))
		if float(part[4]) > 0.0:  # thrown over on its side a little
			b = Basis(Vector3(cos(part[2]), 0.0, -sin(part[2])), float(part[4])) * b
		mi.transform = Transform3D(b, Vector3(p.x, world.height_at(p.x, p.y), p.y))
		root.add_child(mi)
	var body: StaticBody3D = StaticBody3D.new()
	var shape: CollisionShape3D = CollisionShape3D.new()
	var cyl: CylinderShape3D = CylinderShape3D.new()
	cyl.radius = 1.6
	cyl.height = 3.0
	shape.shape = cyl
	body.add_child(shape)
	body.position = Vector3(at.x, world.height_at(at.x, at.y) + 1.5, at.y)
	root.add_child(body)
	if world.fx != null:
		var fire: Vector2 = at + Vector2(-4.0, 1.5).rotated(-yaw)
		world.fx._campfire(root, world.terrain, fire, 0.75)
	if chests != null:
		var spot: Vector2 = at + Vector2(3.4, 2.4).rotated(-yaw)
		chests.add_chest(load("res://data/chests/bandit_chest.tres") as ChestDefinition, spot)


# ---------------------------------------------------------------- helpers

func _here() -> Vector2:
	return Vector2(player.global_position.x, player.global_position.z)


## The road nearest to `p`, its points every 4 m (none in the Corrupted Forest).
func _road_near(p: Vector2) -> PackedVector2Array:
	var best: float = INF
	var road: PackedVector2Array = []
	for pl: PackedVector2Array in world.terrain.paths:
		for q: Vector2 in pl:
			if q.distance_to(p) < best and world.terrain.taint(q) < 0.02:
				best = q.distance_to(p)
				road = pl
	var dense: PackedVector2Array = []
	for i: int in road.size() - 1:
		var steps: int = maxi(1, int(road[i].distance_to(road[i + 1]) / 4.0))
		for k: int in steps:
			dense.append(road[i].lerp(road[i + 1], float(k) / steps))
	if not road.is_empty():
		dense.append(road[road.size() - 1])
	return dense


func _near_site(p: Vector2, margin: float) -> bool:
	for site: Dictionary in world.scatter.wild_sites:
		if p.distance_to(site["at"]) < float(site["radius"]) + margin:
			return true
	return false


static func _nearest(line: PackedVector2Array, p: Vector2) -> int:
	var best: int = 0
	for i: int in line.size():
		if line[i].distance_to(p) < line[best].distance_to(p):
			best = i
	return best


func _say(title: String, words: String) -> void:
	if tell.is_valid():
		tell.call(title, words)
