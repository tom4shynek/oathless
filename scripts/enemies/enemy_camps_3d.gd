class_name EnemyCamps3D
extends EnemyBands3D
## Goblin camps in the 3D world. Each camp is a group of `members`
## (EnemyDefinitions) round a spot: the settlement `sites` named here (the
## ruins, the stone ring), one on the far shore of the pond across from the
## homestead (`across_pond`) and `extra_camps` more spots picked in the woods,
## all at least `min_spawn_distance` from the player's spawn. The goblin
## encampment (`stronghold_site`) holds `stronghold_groups` bands of
## `stronghold_members` – by the fire, under the towers, among the tents – and
## the `stronghold_elites` that lead them.

@export var members: Array[EnemyDefinition] = []
@export var sites: PackedStringArray = ["ruins", "stone_ring"]
## Sites that hold more than one band (site -> bands): the Plateau Ruins, where the main story first sends the player.
@export var site_bands: Dictionary = {"ruins": 3}
## How far round the site the other bands sit (m).
@export var site_band_reach: float = 8.0
@export var extra_camps: int = 36
## Farthest a picked woodland camp lies from the spawn.
@export var extra_radius: float = 560.0
## A camp on the pond's far shore, opposite the homestead (the starting hut).
@export var across_pond: bool = true
@export var min_spawn_distance: float = 22.0
@export_group("Stronghold")
## Settlement site of the goblin encampment ("" = none).
@export var stronghold_site: String = "encampment"
@export var stronghold_groups: int = 12
## One band of the encampment (empty = `members`).
@export var stronghold_members: Array[EnemyDefinition] = []
## Leaders, one with each band: the first by the fire, the next under the towers.
@export var stronghold_elites: Array[EnemyDefinition] = []

## Indices into `camps` of the bands inside the encampment.
var stronghold_camps: Array[int] = []


## Picks the camp spots and fills them. Call once the world is built.
func setup(p_world: ForestWorld, p_player: Player3D) -> void:
	_begin(p_world, p_player)
	var picked: Array[Vector2] = []
	var spawn: Vector3 = world.spawn_point()
	var sp: Vector2 = Vector2(spawn.x, spawn.z)
	for site: String in sites:
		if world.scatter.sites.has(site):
			var c: Vector2 = world.scatter.sites[site]
			if c.distance_to(sp) >= min_spawn_distance:
				picked.append(c)
				for k: int in int(site_bands.get(site, 1)) - 1:  # more bands round it, on open ground
					var a: float = TAU * (k + 0.5) / float(int(site_bands[site]) - 1) + 0.6
					for r: float in [site_band_reach, site_band_reach * 0.7, site_band_reach * 1.3]:
						var q: Vector2 = c + Vector2.from_angle(a) * r
						if _open_ground(q, 1.5) or r > site_band_reach:  # the last try takes it anyway: its goblins find their own feet
							picked.append(q)
							break
	var wild: int = 0
	var grown: Array[Vector2] = []
	for site: Dictionary in world.scatter.wild_sites:  # real camps in the woods, instead of some of the extra ones
		if site["band"] == WildSiteLayouts.GOBLINS:
			(grown if site.get("grown", false) else picked).append(site["at"])
			wild += 1
	if across_pond:
		var c: Vector2 = _across_pond()
		if c != Vector2.INF:
			picked.append(c)
	for c: Vector2 in picked:
		_add_band(c, members, 3.5)
	for c: Vector2 in grown:  # a camp grown twice as big holds twice as many
		_add_band(c, members + members, 6.0)
	var keep_off: Array[Vector2] = camps.duplicate()
	var finds: Array[Vector2] = _site_centres()
	var hold: Vector2 = world.scatter.sites.get(stronghold_site, Vector2.INF) if stronghold_site != "" else Vector2.INF
	if hold != Vector2.INF:
		_add_stronghold(hold)
	var tries: int = 0
	var wanted: int = camps.size() + maxi(0, extra_camps - wild)
	while camps.size() < wanted and tries < 3000:
		tries += 1
		var c: Vector2 = sp + Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(min_spawn_distance + 4.0, extra_radius)
		if not _open_ground(c, 2.2) or WorldPlaces.at(c, 22.0) != "":
			continue
		var ok: bool = hold == Vector2.INF or c.distance_to(hold) > ForestTerrain.ENCAMP_R + 22.0
		for o: Vector2 in keep_off:
			if o.distance_to(c) < 30.0:
				ok = false
		for o: Vector2 in finds:
			ok = ok and o.distance_to(c) > 16.0
		if ok:
			keep_off.append(c)
			_add_band(c, members, 3.5)
	for i: int in camps.size():
		spawn_camp(i)
	print("Goblin camps: %d (%d in the encampment), %d goblins" % [camps.size(), stronghold_camps.size(), get_child_count()])


## Bands inside the encampment: by the fire (with the chieftain), under each
## watchtower, by each of the lesser fires, then among the tents.
func _add_stronghold(centre: Vector2) -> void:
	var sites: Dictionary = world.scatter.sites
	var spots: Array[Vector2] = []
	var keys: Array[String] = [stronghold_site + "_fire"]
	for k: int in 6:
		keys.append(stronghold_site + "_tower_%d" % k)
	for k: int in 6:
		keys.append(stronghold_site + "_hearth_%d" % k)
	for key: String in keys:
		if sites.has(key):
			var q: Vector2 = sites[key]
			spots.append(q + (centre - q).normalized() * (2.5 if key.ends_with("fire") else 3.0) if not key.contains("hearth") else q + Vector2.from_angle(_rng.randf() * TAU) * 2.5)
	var tries: int = 0
	while spots.size() < stronghold_groups and tries < 200:
		tries += 1
		var dir: Vector2 = Vector2.from_angle(_rng.randf() * TAU)
		var q: Vector2 = centre + dir * _rng.randf_range(5.0, ForestTerrain.encamp_r(dir.angle()) - 5.0)
		var ok: bool = _open_ground(q, 1.0)
		for o: Vector2 in spots:
			if o.distance_to(q) < 7.0:
				ok = false
		if ok:
			spots.append(q)
	for i: int in mini(spots.size(), stronghold_groups):
		var band: Array[EnemyDefinition] = []
		band.assign(stronghold_members if not stronghold_members.is_empty() else members)
		if i < stronghold_elites.size():
			band.push_front(stronghold_elites[i])
		stronghold_camps.append(_add_band(spots[i], band, 2.8))


## Open ground on the far shore of the pond, seen from the homestead.
func _across_pond() -> Vector2:
	var from: Vector2 = world.scatter.sites.get("homestead", Vector2(world.spawn_point().x, world.spawn_point().z))
	var dir: Vector2 = from.direction_to(ForestTerrain.POND_C)
	var shore: float = 1.0 / (dir / ForestTerrain.POND_R).length()  # pond radius along dir
	var c: Vector2 = ForestTerrain.POND_C + dir * (shore + 6.0)
	for k: int in 80:
		var q: Vector2 = c + Vector2.from_angle(_rng.randf() * TAU) * (float(k) / 80.0 * 8.0)
		if world.terrain.pond_dist(q) > 1.25 and _open_ground(q, 2.0):
			return q
	return Vector2.INF
