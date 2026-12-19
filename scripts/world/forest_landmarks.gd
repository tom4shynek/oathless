class_name ForestLandmarks
extends RefCounted
## The landmarks of WorldPlaces.LANDMARKS: a giant oak, a beacon tower and a ring of
## old stones on the hill tops, big enough to be seen over the trees and found again.
## Built before the forest (it grows round them), with the locations' own helpers.

var s: ForestScatter
var t: ForestTerrain


func _init(scatter: ForestScatter) -> void:
	s = scatter
	t = scatter.terrain


func build() -> void:
	var loc: ForestLocations = ForestLocations.new(s)
	var r: RandomNumberGenerator = RandomNumberGenerator.new()
	r.seed = 5150
	for mark: Dictionary in WorldPlaces.LANDMARKS:
		var c: Vector2 = mark["at"]
		t.flatten(c, 8.0, 8.0)
		t.keep_clear(c, 24.0)  # a bare hill top: seen from below, and from it the land round
		var turn: float = r.randf_range(-0.4, 0.4)
		for part: Array in mark["parts"]:
			if String(part[0]).begins_with("elder"):
				_great_tree(part, c)  # stands for good: not a tree to fell
			else:
				loc._set_up(loc._resolved(part, r), c, turn)
		var ring: int = mark.get("ring", 0)
		for k: int in ring:
			var a: float = TAU * k / ring + r.randf_range(-0.08, 0.08)
			var at: Vector2 = Vector2.from_angle(a) * float(mark["ring_radius"]) * r.randf_range(0.94, 1.06)
			var stone: Array = ["standing_stone", at.x, at.y, rad_to_deg(-a) + 90.0 + r.randf_range(-12.0, 12.0), float(mark.get("stone_scale", 1.7)) * r.randf_range(0.8, 1.1)]
			if k == 4:
				stone[0] = "rune_stone"  # one of them still bears its signs
			loc._set_up(loc._resolved(stone, r), c, turn)
		if mark.has("fire"):
			var part: Array = (mark["parts"] as Array)[int(mark["fire"])]
			var at: Vector2 = c + ForestLocations.turned(Vector2(part[1], part[2]), turn, false)
			s.small_fires.append(Vector3(at.x, _top_of(part[0], part[4]) - 0.35, at.y))


func _great_tree(part: Array, c: Vector2) -> void:
	var p: Vector2 = c + Vector2(part[1], part[2])
	var scale: float = part[4]
	s.place(part[0], p.x, p.y, scale, 0.0, 0.1, deg_to_rad(part[3]))
	s.trees.append(Vector3(p.x, p.y, 4.0 * scale))
	s.obstacles.append(Vector3(p.x, p.y, 0.75 * scale))
	s._reserve(p.x, p.y, 2.0 * scale)
	s._reserve(p.x, p.y, 5.0 * scale, "tree")


## How high a kit model stands at a scale.
func _top_of(model: String, scale: float) -> float:
	var mesh: Mesh = s.kit_mesh(model)
	return mesh.get_aabb().end.y * scale if mesh != null else 8.0
