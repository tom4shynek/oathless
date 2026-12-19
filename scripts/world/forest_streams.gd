class_name ForestStreams
extends RefCounted
## The brooks of Wildwood: each runs from a spring on a hill or out of a pond down to
## another pond (or off the edge of the land). ForestTerrain cuts their beds after the
## heights are made and keeps the water level along each one; ForestWorld lays the water
## on it, ForestScatter keeps trees out of the bed and sets stones and reeds on the banks.

## name, the points it is drawn through (from the spring down), and where it starts.
const STREAMS: Array[Dictionary] = [
	{"name": "Tarn Beck", "from": "spring", "points": [Vector2(300, -46), Vector2(308, -24), Vector2(298, -2), Vector2(300, 18), Vector2(292, 34)]},
	{"name": "Willow Run", "from": "spring", "points": [Vector2(354, 252), Vector2(340, 282), Vector2(318, 316), Vector2(298, 350), Vector2(274, 384), Vector2(258, 410)]},
	{"name": "Alder Brook", "from": "spring", "points": [Vector2(-162, 392), Vector2(-138, 400), Vector2(-112, 410), Vector2(-88, 414), Vector2(-68, 420)]},
	{"name": "Heron Beck", "from": "pond", "points": [Vector2(-280, 268), Vector2(-308, 280), Vector2(-338, 288), Vector2(-368, 302), Vector2(-398, 320)]},
	{"name": "Frost Run", "from": "pond", "points": [Vector2(-142, -276), Vector2(-130, -252), Vector2(-114, -230), Vector2(-98, -208), Vector2(-88, -194)]},
	{"name": "Otter Run", "from": "pond", "points": [Vector2(414, 4), Vector2(440, -4), Vector2(468, 8), Vector2(496, 2), Vector2(530, 10)]},
]
## Metres between two points of a bed, how far it winds off its line, and how deep it runs.
const STEP: float = 2.0
const WIND: float = 3.2
const DEPTH: float = 0.42
## Half the width of the water.
const HALF_WIDTH: float = 1.7
## The banks rise this much a metre (gentle enough to walk through the water).
const BANK: float = 0.3
## The bed and banks reach this far from the middle.
const REACH: float = 6.0


## The beds, point every STEP metres, winding a little (the same every time).
static func lines() -> Array[PackedVector2Array]:
	var out: Array[PackedVector2Array] = []
	var noise: FastNoiseLite = FastNoiseLite.new()
	noise.seed = 811
	noise.frequency = 0.035
	for s: Dictionary in STREAMS:
		var pts: Array = s["points"]
		var line: PackedVector2Array = []
		var walked: float = 0.0
		for i: int in pts.size() - 1:
			var a: Vector2 = pts[i]
			var b: Vector2 = pts[i + 1]
			var steps: int = maxi(1, int(a.distance_to(b) / STEP))
			var side: Vector2 = (b - a).normalized().orthogonal()
			for k: int in steps:
				var t: float = float(k) / steps
				var p: Vector2 = _spline(pts, i, t)
				walked += a.distance_to(b) / steps
				# Winds less at its ends, so it still meets its spring and its pond.
				var ends: float = minf(1.0, minf(walked, _length(pts) - walked) / 14.0)
				line.append(p + side * noise.get_noise_1d(walked + out.size() * 300.0) * WIND * ends)
		line.append(pts[pts.size() - 1])
		out.append(line)
	return out


static func _length(pts: Array) -> float:
	var l: float = 0.0
	for i: int in pts.size() - 1:
		l += (pts[i] as Vector2).distance_to(pts[i + 1])
	return l


## Catmull-Rom through the points (ends repeated).
static func _spline(pts: Array, i: int, t: float) -> Vector2:
	var p0: Vector2 = pts[maxi(i - 1, 0)]
	var p1: Vector2 = pts[i]
	var p2: Vector2 = pts[i + 1]
	var p3: Vector2 = pts[mini(i + 2, pts.size() - 1)]
	var t2: float = t * t
	var t3: float = t2 * t
	return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


## Where a bed crosses a path: the fords (stepping stones go there).
static func fords(beds: Array[PackedVector2Array], paths: Array[PackedVector2Array]) -> Array[Vector2]:
	var out: Array[Vector2] = []
	for bed: PackedVector2Array in beds:
		for i: int in bed.size() - 1:
			for pl: PackedVector2Array in paths:
				for k: int in pl.size() - 1:
					var hit: Variant = Geometry2D.segment_intersects_segment(bed[i], bed[i + 1], pl[k], pl[k + 1])
					if hit != null:
						out.append(hit)
	return out
