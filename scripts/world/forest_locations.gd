class_name ForestLocations
extends RefCounted
## Builds the places of WorldPlaces from LocationLayouts: the objects on the
## levelled ground, the ground's own look, the lamps, and what blocks the way.
## Big irregular things (the cave mouth, gates, colonnades) are walked round by
## their real outline: tools/world/bake_footprints.gd reads it off the models
## into footprints.json (circles at body height, in the model's own space).

const FOOTPRINTS: String = "res://assets/source_models/wildwood/footprints.json"
## Ground of each place: channel, radius as a share of the clearing, strength.
const GROUND: Dictionary = {
	"wolf_territory": [[ForestTerrain.CH_DIRT, 0.8, 0.6], [ForestTerrain.CH_FLOOR, 1.2, 0.8]],
	"ancient_ruins": [[ForestTerrain.CH_GRAVEL, 1.0, 0.75], [ForestTerrain.CH_MOSS, 1.2, 0.5]],
	"forest_cave": [[ForestTerrain.CH_GRAVEL, 1.2, 0.7], [ForestTerrain.CH_DIRT, 0.9, 0.7]],
	"ancient_forest_shrine": [[ForestTerrain.CH_MUD, 1.0, 0.75], [ForestTerrain.CH_FLOOR, 1.5, 0.9]],
	"bear_territory": [[ForestTerrain.CH_DIRT, 0.7, 0.6], [ForestTerrain.CH_MOSS, 1.1, 0.6]],
	"bandit_hideout": [[ForestTerrain.CH_DIRT, 1.0, 0.8], [ForestTerrain.CH_GRAVEL, 0.35, 0.6]],
	"old_battlefield": [[ForestTerrain.CH_DIRT, 1.0, 0.75], [ForestTerrain.CH_DRY, 1.2, 0.5]],
	"witch_hollow": [[ForestTerrain.CH_MUD, 0.8, 0.7], [ForestTerrain.CH_FLOOR, 1.4, 0.9]],
	"forsaken_hamlet": [[ForestTerrain.CH_DIRT, 1.0, 0.75], [ForestTerrain.CH_GRAVEL, 0.4, 0.6]],
	"blight_gate": [[ForestTerrain.CH_MUD, 0.95, 0.75], [ForestTerrain.CH_FLOOR, 1.3, 0.9], [ForestTerrain.CH_DIRT, 0.55, 0.6]],
	"weeping_pools": [[ForestTerrain.CH_MUD, 0.95, 0.75], [ForestTerrain.CH_FLOOR, 1.3, 0.9], [ForestTerrain.CH_DIRT, 0.55, 0.6]],
	"hollow_giant": [[ForestTerrain.CH_MUD, 0.95, 0.75], [ForestTerrain.CH_FLOOR, 1.3, 0.9], [ForestTerrain.CH_DIRT, 0.55, 0.6]],
	"bone_glade": [[ForestTerrain.CH_MUD, 0.95, 0.75], [ForestTerrain.CH_FLOOR, 1.3, 0.9], [ForestTerrain.CH_DIRT, 0.55, 0.6]],
	"thornheart": [[ForestTerrain.CH_MUD, 0.95, 0.75], [ForestTerrain.CH_FLOOR, 1.3, 0.9], [ForestTerrain.CH_DIRT, 0.55, 0.6]],
	"withered_circle": [[ForestTerrain.CH_MUD, 0.95, 0.75], [ForestTerrain.CH_FLOOR, 1.3, 0.9], [ForestTerrain.CH_DIRT, 0.55, 0.6]],
	"wardens_rest": [[ForestTerrain.CH_MOSS, 1.0, 0.7], [ForestTerrain.CH_FLOOR, 1.3, 0.9]],
	"guardian_hollow": [[ForestTerrain.CH_MUD, 0.9, 0.7], [ForestTerrain.CH_FLOOR, 1.35, 0.9], [ForestTerrain.CH_MOSS, 1.1, 0.5]],
	"ancient_grove": [[ForestTerrain.CH_MOSS, 1.1, 0.9], [ForestTerrain.CH_FLOOR, 0.9, 0.35]],
	"serpent_stones": [[ForestTerrain.CH_GRAVEL, 0.8, 0.65], [ForestTerrain.CH_MOSS, 1.2, 0.7]],
}

## Flat things no grass should grow through: their radius.
const COVERS: Dictionary = {"rune_dial": 1.9, "camp_bedroll": 1.0, "old_walk": 1.5, "hex_ring": 1.9, "dell_ring": 1.9, "war_spears": 1.3}

var s: ForestScatter
var t: ForestTerrain
var _footprints: Dictionary = {}


func _init(scatter: ForestScatter) -> void:
	s = scatter
	t = scatter.terrain
	_footprints = JSON.parse_string(FileAccess.get_file_as_string(FOOTPRINTS))


## The places of the old square.
func build() -> void:
	_build_side(false)


## ... and those beyond its northern edge.
func build_north() -> void:
	_build_side(true)


func _build_side(north: bool) -> void:
	for id: String in WorldPlaces.PLACES:
		if (WorldPlaces.centre(id).y < -t.HALF) != north:
			continue
		_place(id, WorldPlaces.centre(id), WorldPlaces.PLACES[id]["radius"], LocationLayouts.LAYOUTS[id])


func _place(id: String, c: Vector2, radius: float, layout: Dictionary) -> void:
	s.sites[id] = c
	for g: Array in GROUND[id]:
		t.paint(c, radius * float(g[1]) + 3.0, g[0], g[2], 0.45)
	for o: Array in layout["objects"]:
		_set_up(o, c)
	for l: Array in layout["lamps"]:
		_lamp(l, c)


## A layout's offset in a place that is turned by `turn` and maybe mirrored.
static func turned(off: Vector2, turn: float, flip: bool) -> Vector2:
	return Vector2(-off.x if flip else off.x, off.y).rotated(-turn)


## One object of a layout round `c`.
func _set_up(o: Array, c: Vector2, turn: float = 0.0, flip: bool = false, tilt: float = 0.0) -> void:
	var p: Vector2 = c + turned(Vector2(o[1], o[2]), turn, flip)
	var yaw: float = fposmod(deg_to_rad(-o[3] if flip else o[3]) + turn, TAU)
	var scale: float = o[4] if o.size() > 4 else 1.0
	var ref: Array = s.place(o[0], p.x, p.y, scale, tilt, -float(o[5]) if o.size() > 5 else 0.0, yaw)
	var kind: String = s.kinds.get(String(o[0]).substr(0, String(o[0]).rfind("_")), "")
	if kind == "ore" or kind == "herb":
		_gatherable(ref, p, scale, kind == "ore")
		return
	if String(o[0]).begins_with("elder"):
		s.trees.append(Vector3(p.x, p.y, 4.0 * scale))
		_gatherable(ref, p, scale, true)
		return
	if String(o[0]).begins_with("gob_firepit"):
		s.fire_spots.append(p)
	_block(o[0], p, yaw, scale)


func _lamp(l: Array, c: Vector2, turn: float = 0.0, flip: bool = false) -> void:
	var at: Vector2 = c + turned(Vector2(l[0], l[2]), turn, flip)
	s.lamps.append({"pos": Vector3(at.x, t.height(at.x, at.y) + float(l[1]), at.y), "color": l[3], "energy": l[4], "range": l[5]})


## An ore or herb of the layout can be gathered like any other.
func _gatherable(ref: Array, p: Vector2, scale: float, solid: bool) -> void:
	var radius: float = 0.7 * scale
	s._reserve(p.x, p.y, radius if solid else 0.3)
	if solid:
		s.obstacles.append(Vector3(p.x, p.y, radius))
	s._harvestable(ref, p.x, p.y, s.obstacles.size() - 1 if solid else -1)


## Obstacles and kept-free ground along the object's outline.
func _block(model: String, p: Vector2, yaw: float, scale: float) -> void:
	var circles: Array = _footprints.get(model, [])
	var reach: float = 0.0
	for q: Array in circles:
		var off: Vector3 = Basis(Vector3.UP, yaw) * Vector3(q[0], 0.0, q[1]) * scale
		var at: Vector2 = p + Vector2(off.x, off.z)
		var r: float = float(q[2]) * scale
		s.obstacles.append(Vector3(at.x, at.y, r))
		s._reserve(at.x, at.y, r)
		s._reserve(at.x, at.y, r + 0.4, "under")
		s._reserve(at.x, at.y, r, "tree")
		reach = maxf(reach, Vector2(off.x, off.z).length() + r)
	if reach > 0.0:
		s.built.append(Vector3(p.x, p.y, clampf(reach * 0.75, 0.6, 5.0)))
	else:
		s._reserve(p.x, p.y, COVERS.get(model.substr(0, model.rfind("_")), 0.8))
