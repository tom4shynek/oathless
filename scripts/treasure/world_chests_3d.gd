class_name WorldChests3D
extends Node3D
## Puts the treasure chests into Wildwood where the Content Bible wants them
## (chapter 12): plain ones by the houses and hidden in the woods, the bandits'
## and goblins' in their camps, ancient ones in the ruins, the great one under
## the corrupted tree, the wardens' in the Ancient Grove. Remembers which the player has found (the maps show
## them) and fills emptied ones again after a while.

signal chest_opened(chest: TreasureChest3D)

## Chest, site or place of the world, offset from its centre (m). The nearest free ground to it is taken.
const SPOTS: Array[Array] = [
	["wooden_chest", "homestead", Vector2(4.5, 4.5)], ["wooden_chest", "farm", Vector2(-4.0, 4.5)], ["wooden_chest", "lake_cabin", Vector2(4.0, 4.5)],
	["wooden_chest", "wolf_territory", Vector2(-4.0, -2.0)], ["wooden_chest", "bear_territory", Vector2(5.2, -1.8)], ["wooden_chest", "forest_cave", Vector2(-5.0, 2.6)],
	["bandit_chest", "bandit_hideout", Vector2(2.6, -4.6)], ["bandit_chest", "bandit_hideout", Vector2(-8.2, 4.6)],
	["bandit_chest", "encampment", Vector2(5.0, 4.6)], ["bandit_chest", "encampment", Vector2(3.0, -8.0)], ["bandit_chest", "stone_ring", Vector2(2.4, 1.6)],
	["ancient_chest", "ancient_ruins", Vector2(-2.8, -2.4)], ["ancient_chest", "ancient_ruins", Vector2(7.4, 4.0)], ["ancient_chest", "ruins", Vector2(0.0, -1.5)],
	["wooden_chest", "trapper_cabin", Vector2(4.0, 4.5)], ["wooden_chest", "south_farm", Vector2(-4.0, 4.5)],
	["ancient_chest", "old_battlefield", Vector2(3.4, -2.6)], ["wooden_chest", "old_battlefield", Vector2(-9.5, 1.5)],
	["ancient_chest", "witch_hollow", Vector2(3.0, -3.0)], ["wooden_chest", "witch_hollow", Vector2(-8.5, 1.0)],
	["bandit_chest", "forsaken_hamlet", Vector2(0.6, -2.6)], ["bandit_chest", "forsaken_hamlet", Vector2(10.5, -1.0)], ["wooden_chest", "forsaken_hamlet", Vector2(-10.5, 1.5)],
	["ancient_chest", "serpent_stones", Vector2(-2.6, -5.6)], ["ancient_chest", "serpent_stones", Vector2(5.6, 2.2)],
	["boss_chest", "ancient_forest_shrine", Vector2(2.9, -2.6)],
	["wardens_chest", "ancient_grove", Vector2(0.0, -3.6)],
]
## More wooden ones, each in its own corner of the woods.
const IN_THE_WOODS: int = 60
## What the clusters round a great place keep (PlaceOutskirts), by its map icon; two of its clusters have one.
const OUTSKIRT_CHESTS: Dictionary = {"bandit": "bandit_chest", "hamlet": "bandit_chest", "ruin": "ancient_chest", "serpent": "ancient_chest",
	"shrine": "ancient_chest", "battle": "ancient_chest", "witch": "ancient_chest"}
## The Gloamfields' own (placed after all the forest's, from a random stream of their own): by the hearts of the great places ...
const GLOAM_SPOTS: Array[Array] = [
	["reeve_chest", "threshing_floor", Vector2(0.0, -17.0)],
	["farm_chest", "fallow_croft", Vector2(5.0, 4.0)], ["farm_chest", "fallow_croft", Vector2(-7.0, -4.0)], ["farm_chest", "lanternpatch", Vector2(-5.0, 5.0)], ["hexed_chest", "lanternpatch", Vector2(6.0, -5.0)],
	["kirk_chest", "orlas_kirk", Vector2(5.0, 6.0)], ["kirk_chest", "orlas_kirk", Vector2(-7.0, 3.0)], ["witch_chest", "bramblewitch_hollow", Vector2(4.0, 5.0)], ["witch_chest", "bramblewitch_hollow", Vector2(-6.0, -3.0)],
	["hexed_chest", "hollowthorpe", Vector2(5.0, 5.0)], ["farm_chest", "hollowthorpe", Vector2(-8.0, 6.0)], ["farm_chest", "grindbone_mill", Vector2(6.0, 5.0)], ["hexed_chest", "grindbone_mill", Vector2(-6.0, 4.0)],
]
## ... the rest by what the map calls a place: two in its heart, one by every second scene round it.
const GLOAM_KINDS: Dictionary = {"farm": "farm_chest", "pumpkin": "farm_chest", "mill": "farm_chest", "witch": "witch_chest", "kirk": "kirk_chest", "howe": "kirk_chest", "hexed": "hexed_chest", "hamlet": "hexed_chest",
	"scarecrow": "hexed_chest", "mine": "farm_chest", "bull": "farm_chest", "wolf": "farm_chest"}
const IN_THE_FIELDS: int = 60
const APART: float = 34.0
const FOUND_AT: float = 16.0
const CHECK: float = 0.5
## An emptied chest fills up only when the player is farther than this.
const UNSEEN: float = 60.0

@export var seed_value: int = 1212

var chests: Array[TreasureChest3D] = []
var _world: ForestWorld
var _player: Player3D
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _refill: Dictionary[TreasureChest3D, float] = {}
var _since: float = 0.0


func setup(world: ForestWorld, player: Player3D) -> void:
	_world = world
	_player = player
	_rng.seed = seed_value
	var t0: int = Time.get_ticks_msec()
	var kinds: Dictionary[String, ChestDefinition] = ChestDefinition.load_all()
	for spot: Array in all_spots():
		if not world.scatter.sites.has(spot[1]):
			push_warning("No %s for its chest" % spot[1])
			continue
		var wanted: Vector2 = (world.scatter.sites[spot[1]] as Vector2) + spot[2]
		var p: Vector2 = wanted if kinds[spot[0]].grand else _free_near(wanted, kinds[spot[0]])
		for turn: float in [PI * 0.5, PI, PI * 1.5]:  # crowded there: the same way out from the middle, turned
			if p == Vector2.INF:
				p = _free_near((world.scatter.sites[spot[1]] as Vector2) + (spot[2] as Vector2).rotated(turn), kinds[spot[0]])
		if p == Vector2.INF:
			push_warning("No room for the %s of %s" % [spot[0], spot[1]])
			continue
		_add(kinds[spot[0]], p)
	for site: Dictionary in world.scatter.wild_sites:
		if site["chest"] == "" or site["at"].x > ForestTerrain.WIDE:
			continue
		var p: Vector2 = _free_near(site["chest_at"], kinds[site["chest"]])
		if p == Vector2.INF:
			push_warning("No room for the chest of a %s" % site["id"])
			continue
		_add(kinds[site["chest"]], p)
	for id: String in world.scatter.outskirts:
		if GloamPlaces.is_ours(id):
			continue
		var spots: Array = world.scatter.outskirts[id]
		for k: int in range(0, spots.size(), 2):
			var at: Vector2 = spots[k]
			var def: ChestDefinition = kinds[OUTSKIRT_CHESTS.get(WorldPlaces.PLACES[id]["icon"], "wooden_chest")]
			var p: Vector2 = _free_near(at + at.direction_to(WorldPlaces.centre(id)) * 3.0, def)
			if p != Vector2.INF:
				_add(def, p)
	for k: int in IN_THE_WOODS:
		var p: Vector2 = _in_the_woods(kinds["wooden_chest"])
		if p != Vector2.INF:
			_add(kinds["wooden_chest"], p)
	if world.terrain.east != null:
		_in_the_gloam(kinds)
	print("Treasure chests: %d, placed in %d ms" % [chests.size(), Time.get_ticks_msec() - t0])


func _in_the_gloam(kinds: Dictionary[String, ChestDefinition]) -> void:
	_rng = RandomNumberGenerator.new()
	_rng.seed = seed_value + 77
	var scatter: ForestScatter = _world.scatter
	var full: Dictionary[String, bool] = {}
	for spot: Array in GLOAM_SPOTS:
		full[spot[1]] = true
		for id: String in GloamPlaces.ids():
			if WorldPlaces.original(id) == spot[1]:
				full[id] = true
				var c: Vector2 = WorldPlaces.centre(id)
				_add_near(kinds[spot[0]], c + (spot[2] if id == spot[1] else WorldPlaces.offset(id, spot[2])), c)
	for id: String in GloamPlaces.ids():
		var c: Vector2 = WorldPlaces.centre(id)
		var def: ChestDefinition = kinds[GLOAM_KINDS.get(WorldPlaces.PLACES[id]["icon"], "farm_chest")]
		if not full.has(id):
			for k: int in 2:
				_add_near(def, c + Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(5.0, 9.0), c)
		var spots: Array = scatter.outskirts.get(id, [])
		for k: int in range(0, spots.size(), 2):
			_add_near(def, (spots[k] as Vector2) + (spots[k] as Vector2).direction_to(c) * 3.0, c)
	for site: Dictionary in scatter.wild_sites:
		if site["chest"] != "" and site["at"].x > ForestTerrain.WIDE:
			_add_near(kinds[site["chest"]], site["chest_at"], site["at"])
	for k: int in IN_THE_FIELDS:
		for t: int in 400:
			var p: Vector2 = GloamPlaces.any_spot(_rng, 16.0)
			if _world.terrain.path_dist(p) < 7.0 or WorldPlaces.at(p, 12.0, true) != "" or _world.terrain.east.ridge(p) > 0.0 or not _fits(p, kinds["farm_chest"]) \
					or chests.any(func(c: TreasureChest3D) -> bool: return c.ground().distance_to(p) < APART) or not _in_sight(p, kinds["farm_chest"]):
				continue
			_add(kinds["farm_chest"], p)
			break


func _add_near(def: ChestDefinition, wanted: Vector2, middle: Vector2) -> void:
	var p: Vector2 = wanted if def.grand else _free_near(wanted, def)
	for turn: float in [PI * 0.5, PI, PI * 1.5]:
		if p == Vector2.INF:
			p = _free_near(middle + (wanted - middle).rotated(turn), def)
	if p != Vector2.INF:
		_add(def, p)


## SPOTS, and the same again in every copy of a great place (mirrored with it; no second boss chest).
static func all_spots() -> Array[Array]:
	var out: Array[Array] = SPOTS.duplicate()
	for id: String in WorldPlaces.PLACES:
		var original: String = WorldPlaces.original(id)
		if original == id or GloamPlaces.is_ours(id):
			continue
		for spot: Array in SPOTS:
			if spot[1] == original:
				out.append(["ancient_chest" if spot[0] == "boss_chest" else spot[0], id, WorldPlaces.offset(id, spot[2])])
	return out


func _physics_process(delta: float) -> void:
	_since += delta
	if _since < CHECK or _player == null or not is_instance_valid(_player):
		return
	var me: Vector2 = Vector2(_player.global_position.x, _player.global_position.z)
	for chest: TreasureChest3D in chests:
		var d: float = chest.ground().distance_to(me)
		if d < FOUND_AT:
			chest.found = true
		if _refill.has(chest):
			_refill[chest] -= _since
			if _refill[chest] <= 0.0 and d > UNSEEN:
				_refill.erase(chest)
				chest.refill()
	_since = 0.0


## A chest that comes with something happening (WorldEvents): at `p`, or the nearest free spot.
func add_chest(def: ChestDefinition, p: Vector2) -> TreasureChest3D:
	_add(def, _free_near(p, def) if not _fits(p, def) else p)
	return chests[chests.size() - 1]


func _add(def: ChestDefinition, p: Vector2) -> void:
	var chest: TreasureChest3D = TreasureChest3D.new()
	chest.setup(def, _world)
	chest.name = "%s_%d" % [def.id, chests.size()]
	# Faces the camera (south), a little askew, and lies with the ground.
	var up: Vector3 = _world.terrain.normal(p.x, p.y)
	var forward: Vector3 = Vector3.BACK if def.grand else Basis(Vector3.UP, _rng.randf_range(-0.55, 0.55)) * Vector3.BACK
	var side: Vector3 = up.cross(forward).normalized()
	chest.transform = Transform3D(Basis(side, up, side.cross(up)), Vector3(p.x, _world.height_at(p.x, p.y) - 0.03, p.y))
	add_child(chest)
	chest.opened.connect(_on_opened)
	chests.append(chest)
	var r: float = def.half_size.length()
	_world.scatter._reserve(p.x, p.y, r)
	_world.scatter.obstacles.append(Vector3(p.x, p.y, r))  # nobody is spawned on top of it
	_clear_plants(p, r + 0.35)
	_clear_plants(p + Vector2(0.0, r + 0.5), 0.9)  # the camera looks from there


func _on_opened(chest: TreasureChest3D) -> void:
	if chest.definition.refill_time > 0.0:
		_refill[chest] = chest.definition.refill_time
	chest_opened.emit(chest)


# ---------------------------------------------------------------- where

## Level, walkable, nothing in the way, and room to stand in front of it.
func _fits(p: Vector2, def: ChestDefinition) -> bool:
	var scatter: ForestScatter = _world.scatter
	if not scatter._inside(p.x, p.y, 8.0) or _world.terrain.slope(p.x, p.y) > 0.08:
		return false
	if not scatter._free(p.x, p.y, def.half_size.length() + 0.15):
		return false
	var front: Vector2 = p + Vector2(0.0, def.half_size.y + 0.8)
	return _world.is_walkable(p.x, p.y) and _world.is_walkable(front.x, front.y) and scatter._free(front.x, front.y, 0.45) \
		and _world.terrain.brook_dist(p) > 2.5


## Not under a crown and not behind a bush, seen from the camera's side.
func _in_sight(p: Vector2, def: ChestDefinition) -> bool:
	var front: Vector2 = p + Vector2(0.0, 1.0)
	if not _world.scatter._free(p.x, p.y, def.half_size.length(), ["under"]) or not _world.scatter._free(front.x, front.y, 0.6, ["under"]):
		return false
	for tree: Vector3 in _world.scatter.trees:
		if absf(tree.x - p.x) < 8.0 and absf(tree.y - p.y) < 9.0 and Vector2(tree.x, tree.y).distance_to(p + Vector2(0.0, 1.5)) < tree.z + 0.6:
			return false
	return true


func _free_near(p: Vector2, def: ChestDefinition) -> Vector2:
	for in_sight: bool in [true, false]:  # somewhere visible if there is such a place
		for ring: int in 14:
			for k: int in maxi(1, ring * 6):
				var q: Vector2 = p + Vector2.from_angle(TAU * k / maxi(1, ring * 6)) * ring * 0.4
				if _fits(q, def) and (not in_sight or _in_sight(q, def)):
					return q
	return Vector2.INF


func _in_the_woods(def: ChestDefinition) -> Vector2:
	for k: int in 4000:
		var p: Vector2 = ForestTerrain.any_spot(_rng, 16.0)
		var path: float = _world.terrain.path_dist(p)
		if path < 7.0 or path > 45.0 or _world.terrain.opening_mask(p) > 0.4 or WorldPlaces.at(p, 12.0) != "":
			continue
		if chests.any(func(c: TreasureChest3D) -> bool: return c.ground().distance_to(p) < APART) or not _fits(p, def) or not _in_sight(p, def):
			continue
		return p
	push_warning("No room for a chest in the woods")
	return Vector2.INF


## Takes away the grass and small plants that would grow through the chest.
func _clear_plants(p: Vector2, radius: float) -> void:
	var scatter: ForestScatter = _world.scatter
	var squares: Array[Vector2i] = []
	for x: int in [floori((p.x - radius) / ForestScatter.CHUNK), floori((p.x + radius) / ForestScatter.CHUNK)]:
		for z: int in [floori((p.y - radius) / ForestScatter.CHUNK), floori((p.y + radius) / ForestScatter.CHUNK)]:
			if not squares.has(Vector2i(x, z)):
				squares.append(Vector2i(x, z))
	for name: String in scatter.plants:
		var fam: String = name.substr(0, name.rfind("_"))
		if not (fam in ForestScatter.SMALL or fam in GloamLand.SMALL and not fam.get_slice("_", 0) in ["herb", "fibre", "food"]):  # what can be gathered stays
			continue
		for c: Vector2i in squares:
			for i: int in scatter.count_in(name, c):
				var o: Vector3 = scatter.instance(name, c, i).origin
				if Vector2(o.x, o.z).distance_squared_to(p) < radius * radius:
					scatter.hide_instance(name, c, i)


## The chests he knows: where -> seconds until it fills again (-1 = still full).
func save_state() -> Dictionary:
	var out: Dictionary = {}
	for chest: TreasureChest3D in chests:
		if chest.is_emptied():
			out[SaveGames.spot(chest.ground())] = _refill.get(chest, 0.0)
		elif chest.found:
			out[SaveGames.spot(chest.ground())] = -1
	return out


func load_state(state: Dictionary) -> void:
	for chest: TreasureChest3D in chests:
		var key: String = SaveGames.spot(chest.ground())
		if not state.has(key):
			continue
		chest.found = true
		if float(state[key]) >= 0.0:
			chest.set_emptied()
			if chest.definition.refill_time > 0.0:
				_refill[chest] = float(state[key])
