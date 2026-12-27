class_name WorldLevels
extends RefCounted
## How strong what lives at a point of the Wildwood is: its level (docs: the levels of the forest).
## By distance from the Old Homestead in bands (RINGS: home 1–3, near woods 3–7, deep wood 7–12, the wild 12+),
## a little easier on the paths and in the south, a little harder in the north; a great place has its own
## level (WorldPlaces "level", the copies far out the harder ones) over its heart and outskirts, blending into
## the band round it; the Corrupted Forest by its glades. `ForestWorld.levels`.

## [metres from home, level] – between them it rises evenly.
const RINGS: Array[Vector2] = [Vector2(0, 1), Vector2(70, 1), Vector2(130, 3), Vector2(250, 7), Vector2(400, 12), Vector2(620, 17)]
## Sites with their own level (the encampment's chief is an elite: +2 on top).
const SITES: Dictionary = {"encampment": 7}
## A great place's level holds this many times its radius out, then fades into the band by BLEND times.
const HOLD: float = 1.6
const BLEND: float = 3.0
## Elites are this much above what lives round them.
const ELITE: int = 2
const TOP: int = 30
## In the Gloamfields it rises eastwards, whatever the distance from home: [x, level].
const EAST: Array[Vector2] = [Vector2(600, 15), Vector2(760, 17), Vector2(1056, 20), Vector2(1584, 25)]

var _home: Vector2 = Vector2.ZERO
var _sites: Dictionary = {}
var _terrain: ForestTerrain


func _init(world: ForestWorld) -> void:
	_terrain = world.terrain
	_home = world.scatter.sites.get("homestead", ForestTerrain.CLEARING_C)
	for id: String in SITES:
		if world.scatter.sites.has(id):
			_sites[world.scatter.sites[id]] = SITES[id]


## The level of the band at `p`, without the places: what the map's rings show.
func band_at(p: Vector2) -> float:
	if p.x > EAST[0].x:
		var far: float = EAST[-1].y
		for i: int in range(1, EAST.size()):
			if p.x <= EAST[i].x:
				far = remap(p.x, EAST[i - 1].x, EAST[i].x, EAST[i - 1].y, EAST[i].y)
				break
		return far - (0.7 if _terrain != null and _terrain.path_dist(p) < 4.0 else 0.0)
	var d: float = p.distance_to(_home)
	var lv: float = RINGS[-1].y
	for i: int in range(1, RINGS.size()):
		if d <= RINGS[i].x:
			lv = lerpf(RINGS[i - 1].y, RINGS[i].y, (d - RINGS[i - 1].x) / (RINGS[i].x - RINGS[i - 1].x))
			break
	lv += clampf(-p.y / 400.0, -1.0, 1.0) * 1.0  # north harder, south easier
	if _terrain != null and _terrain.path_dist(p) < 4.0:
		lv -= 0.7
	return maxf(1.0, lv)


## The level at `p` (whole), places and the Corrupted Forest counted.
func level_at(p: Vector2) -> int:
	var lv: float = band_at(p)
	var best_w: float = 0.0
	var place_lv: float = 0.0
	for id: String in WorldPlaces.PLACES:
		var info: Dictionary = WorldPlaces.PLACES[id]
		if not info.has("level"):
			continue
		var r: float = float(info["radius"])
		var d: float = p.distance_to(WorldPlaces.centre(id))
		var w: float = 1.0 - smoothstep(r * HOLD, r * BLEND, d)
		if w > best_w:
			best_w = w
			place_lv = float(info["level"])
	for at: Vector2 in _sites:
		var w: float = 1.0 - smoothstep(30.0, 60.0, p.distance_to(at))
		if w > best_w:
			best_w = w
			place_lv = float(_sites[at])
	if best_w > 0.0:
		lv = lerpf(lv, place_lv, best_w)
	if _terrain != null and _terrain.taint(p) > 0.15:  # the Corrupted Forest: never below its gate
		lv = maxf(lv, 14.0)
	return clampi(roundi(lv), 1, TOP)


## [lowest, highest] level within `radius` of `p` (tooltips: "Lv 6–8").
func range_at(p: Vector2, radius: float) -> Vector2i:
	var lo: int = TOP
	var hi: int = 1
	for k: int in 9:
		var q: Vector2 = p if k == 0 else p + Vector2.from_angle(k * TAU / 8.0) * radius
		var lv: int = level_at(q)
		lo = mini(lo, lv)
		hi = maxi(hi, lv)
	return Vector2i(lo, hi)


## How a level looks to a player of `player_level`: grey (far below) … red (far above), "skull" at +8.
static func tier(level: int, player_level: int) -> String:
	var d: int = level - player_level
	if d <= -5:
		return "grey"
	if d <= -2:
		return "green"
	if d <= 1:
		return "even"
	if d <= 4:
		return "orange"
	if d <= 7:
		return "red"
	return "skull"


static func tier_color(t: String) -> Color:
	return {"grey": Color(0.6, 0.58, 0.54), "green": Color(0.56, 0.78, 0.42), "even": Color(0.96, 0.87, 0.6),
		"orange": Color(0.98, 0.6, 0.24), "red": Color(0.93, 0.27, 0.2), "skull": Color(0.93, 0.27, 0.2)}.get(t, Color.WHITE)


## Which tier of finds a level gives (LevelFinds): 0 common (1–6), 1 uncommon (7–12), 2 rare (13–18), 3 epic (19+).
static func loot_tier(level: int) -> int:
	return clampi((level - 1) / 6, 0, 3)


## Experience for a kill, by how far the foe was above or below the player.
static func experience_scale(level: int, player_level: int) -> float:
	var d: int = level - player_level
	if d <= -5:
		return 0.1
	if d <= -2:
		return 0.6
	if d <= 1:
		return 1.0
	if d <= 4:
		return 1.25
	return 1.5
