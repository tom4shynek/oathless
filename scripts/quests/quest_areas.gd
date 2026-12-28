class_name QuestAreas
extends RefCounted
## The land round a spot where a quest's step is to be done, as the full map washes it: not a circle round the very
## spot but what one would call the place – the whole plateau up to its cliff, the encampment within its palisade, a
## great place, a pond and its shores, a farm and its yard – and in the wild wood a stretch of it with the spot somewhere in it.
## Each is {"key": which land it is, "middle": Vector2, "outline": PackedVector2Array (world x, z)}.

const RAYS: int = 72
## Round a homestead or a farm, and in the wild wood (m).
const YARD: float = 30.0
const WILD: float = 40.0
## The wild wood goes by squares this wide: the middle of the area is the square's, not the spot's.
const SQUARE: float = 24.0
const YARDS: Array[String] = ["homestead", "farm", "lake_cabin", "trapper_cabin", "south_farm", "stone_ring"]

var _world: ForestWorld
var _known: Dictionary[String, Dictionary] = {}


func _init(world: ForestWorld) -> void:
	_world = world


## The land the spot lies in.
func of(spot: Vector2) -> Dictionary:
	if spot.distance_to(ForestTerrain.ENCAMP_C) < ForestTerrain.encamp_wall(spot) + 6.0:
		return _keep("encampment", ForestTerrain.ENCAMP_C, func(a: float) -> float: return ForestTerrain.encamp_r(a) + 3.0)
	if on_plateau(spot):
		return _keep("plateau", ForestTerrain.PLATEAU_C, _to_the_rim)
	var place: String = WorldPlaces.at(spot, 6.0, true)
	if place != "":
		var c: Vector2 = WorldPlaces.centre(place)
		return _keep(place, c, _ragged.bind(c, float(WorldPlaces.PLACES[place]["radius"]) + 8.0))
	for pond: Dictionary in WorldPlaces.PONDS:
		var size: Vector2 = pond["size"]
		if ((spot - pond["at"]) / size).length() < 1.7:
			return _keep(pond["name"], pond["at"], func(a: float) -> float: return 1.8 / (Vector2.from_angle(a) / size).length())
	for site: String in YARDS:
		if _world.scatter.sites.has(site) and spot.distance_to(_world.scatter.sites[site]) < YARD * 0.8:
			var yard: Vector2 = _world.scatter.sites[site]
			return _keep(site, yard, _to_the_cliff.bind(yard, YARD))
	var middle: Vector2 = spot.snapped(Vector2(SQUARE, SQUARE))
	var wild: Dictionary = _keep("wild %s" % middle, middle, _to_the_cliff.bind(middle, WILD)) if not on_plateau(middle) else {}
	if wild.is_empty() or not Geometry2D.is_point_in_polygon(spot, wild["outline"]):  # the cliff stands between
		var near: Vector2 = spot.snapped(Vector2.ONE)
		return _keep("wild %s" % near, near, _to_the_cliff.bind(near, WILD))
	return wild


func on_plateau(p: Vector2) -> bool:
	return p.distance_to(ForestTerrain.PLATEAU_C) < ForestTerrain.PLATEAU_R + 13.0 and _world.terrain.plateau_mask(p) > 0.5


func _keep(key: String, middle: Vector2, reach: Callable) -> Dictionary:
	if not _known.has(key):
		var far: PackedFloat32Array = []
		for i: int in RAYS:
			far.append(maxf(reach.call(TAU * i / RAYS), 4.0))
		var line: PackedVector2Array = []
		for i: int in RAYS:  # smoothed, so that no single crag sticks out
			var near: Array[float] = [far[(i + RAYS - 2) % RAYS], far[(i + RAYS - 1) % RAYS], far[i], far[(i + 1) % RAYS], far[(i + 2) % RAYS]]
			near.sort()
			line.append(middle + Vector2.from_angle(TAU * i / RAYS) * (near[1] + near[2] + near[3]) / 3.0)
		_known[key] = {"key": key, "middle": middle, "outline": line}
	return _known[key]


## From the plateau's middle to its cliff.
func _to_the_rim(a: float) -> float:
	var r: float = 12.0
	while r < ForestTerrain.PLATEAU_R + 12.0 and on_plateau(ForestTerrain.PLATEAU_C + Vector2.from_angle(a) * r):
		r += 0.5
	return r


## No edge of a land is drawn with compasses.
func _ragged(a: float, c: Vector2, radius: float) -> float:
	var turn: float = c.x * 0.37 + c.y * 0.73
	return radius * (1.0 + 0.06 * sin(2.0 * a + turn) + 0.05 * sin(3.0 * a + turn * 1.7) + 0.03 * sin(5.0 * a + turn * 2.3))


## ... and what lies at the foot of the plateau's cliff ends there.
func _to_the_cliff(a: float, c: Vector2, radius: float) -> float:
	var far: float = _ragged(a, c, radius)
	var r: float = 1.0
	while r < far and not on_plateau(c + Vector2.from_angle(a) * r):
		r += 1.0
	return minf(r, far)
