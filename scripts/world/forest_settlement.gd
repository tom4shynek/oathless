class_name ForestSettlement
extends RefCounted
## Built things: a homestead by the clearing, a small farm up the path, a cabin by Silver Lake and two homes far out, ruins on
## the plateau and by the pond, a ring of standing stones on the hill, the goblin
## encampment, reeds and lily pads on the pond. Uses the scatter's own second random stream (srng),
## so the trees, rocks and plants of the shared layout keep their places.

var s: ForestScatter
var t: ForestTerrain
var rng: RandomNumberGenerator


func _init(scatter: ForestScatter) -> void:
	s = scatter
	t = scatter.terrain
	rng = scatter.srng


# ---------------------------------------------------------------- helpers

func _pick(fam: String) -> String:
	var arr: Array = s.families[fam]
	return arr[rng.randi() % arr.size()]


## A free, gentle spot round a centre, or Vector2.INF.
func _site(centre: Vector2, rmin: float, rmax: float, clear: float, max_slope: float = 0.12) -> Vector2:
	for i: int in 400:
		var p: Vector2 = centre + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(rmin, rmax)
		if not s._inside(p.x, p.y, clear + 2.0):
			continue
		if t.path_dist(p) < clear + 1.5 or t.pond_dist(p) < 1.5 + clear * 0.1 or t.place_mask(p) > 0.0:
			continue
		if t.slope(p.x, p.y) > max_slope or t.slope(p.x + clear * 0.7, p.y) > max_slope * 1.5 \
				or t.slope(p.x - clear * 0.7, p.y) > max_slope * 1.5:
			continue
		if not s._free(p.x, p.y, clear, ["solid", "under"]):
			continue
		return p
	return Vector2.INF


## Yaw that turns a model's +Z (doors, fronts) towards dir.
static func _face(dir: Vector2) -> float:
	return fposmod(atan2(dir.x, dir.y), TAU)  # place() reads a negative yaw as 'random'


## Yaw that lays a model's X axis (fences, walls) along dir.
static func _along(dir: Vector2) -> float:
	return fposmod(atan2(-dir.y, dir.x), TAU)


func _put(name: String, p: Vector2, yaw: float, radius: float, scale: float = 1.0, sink: float = 0.05,
		solid: bool = true) -> void:
	s.place(name, p.x, p.y, scale, 0.0, sink, yaw)
	s._reserve(p.x, p.y, radius)
	s._reserve(p.x, p.y, radius + 0.6, "under")
	s._reserve(p.x, p.y, radius, "tree")
	s.built.append(Vector3(p.x, p.y, radius))
	if solid:
		s.obstacles.append(Vector3(p.x, p.y, radius * 0.85))


## Places a model without the single round obstacle of _put(): the caller adds
## its own (walls and long huts need a row of small ones).
func _put_long(name: String, p: Vector2, yaw: float, half_len: float, along: Vector2, depth: float,
		scale: float = 1.0, sink: float = 0.05, on_map: bool = true) -> void:
	s.place(name, p.x, p.y, scale, 0.0, sink, yaw)
	var n: int = maxi(1, int(ceil(half_len * 2.0 / (depth * 1.6))))
	for k: int in n + 1:
		var q: Vector2 = p + along * lerpf(-half_len + depth * 0.5, half_len - depth * 0.5, float(k) / n)
		s._reserve(q.x, q.y, depth)
		s._reserve(q.x, q.y, depth + 0.6, "under")
		s._reserve(q.x, q.y, depth + 0.4, "tree")
		s.obstacles.append(Vector3(q.x, q.y, depth * 0.8))
	if on_map:
		s.built.append(Vector3(p.x, p.y, maxf(half_len, depth)))


# ---------------------------------------------------------------- passes

func build() -> void:
	_homestead(t.CLEARING_C, 16.0, 24.0, true, "homestead")
	_homestead(Vector2(16.0, 52.0), 4.0, 16.0, false, "farm")
	# Hollow Farm's lower fields, towards the encampment (the main story's Chapter I burns them): open ground.
	s.sites["farm_fields"] = Vector2(37.0, 46.0)
	s._reserve(37.0, 46.0, 11.0, "tree")
	s._reserve(37.0, 46.0, 9.0)
	_plateau_ruins()
	_stone_ring()
	_pond_ruin()
	_goblin_encampment()
	_homestead(Vector2(-34.0, -196.0), 6.0, 22.0, false, "lake_cabin")
	_homestead(Vector2(-96.0, -268.0), 6.0, 24.0, false, "trapper_cabin")
	_homestead(Vector2(214.0, 222.0), 6.0, 24.0, false, "south_farm")
	for i: int in int(12 * ForestScatter.AREA):
		_lone_ruin()


## A cottage facing the clearing with its yard: well, wood pile, crates, hay,
## a split-rail fence with the front left open, a signpost on the path.
func _homestead(centre: Vector2, rmin: float, rmax: float, full: bool, label: String) -> void:
	var p: Vector2 = _site(centre, rmin, rmax, 6.5, 0.14)
	if p == Vector2.INF:
		push_warning("ForestSettlement: no homestead site near %s" % centre)
		return
	s.sites[label] = p
	t.flatten(p, 7.0, 4.0)
	var to_path: Vector2 = _closest_on_path(p) - p
	var f: Vector2 = ((centre - p).normalized() if full else to_path.normalized())
	var r: Vector2 = f.orthogonal()
	_put(_pick("hut"), p, _face(f), 3.0, 1.0, 0.12)
	t.paint(p, 8.0, t.CH_DIRT, 0.55, 0.2)
	t.paint(p + f * 3.0, 2.5, t.CH_GRAVEL, 0.7, 0.4)
	_put(_pick("log_pile"), p - r * 4.4 + f * 0.4, _face(r), 1.3)
	_put(_pick("crates"), p + r * 4.2 + f * 1.6, rng.randf() * TAU, 1.0)
	if full:
		_put("well_01", p + f * 6.5 + r * 4.0, rng.randf() * TAU, 1.2)
		s.wells.append(p + f * 6.5 + r * 4.0)
		_put(_pick("haystack"), p - f * 5.0 + r * 3.5, rng.randf() * TAU, 1.2)
		_put(_pick("haystack"), p - f * 5.6 + r * 1.0, rng.randf() * TAU, 1.0, 0.8)
	# Fence round the yard, open at the front.
	var yard: float = 9.0
	var a: float = 0.0
	var front: float = f.angle()
	while a < TAU:
		var dir: Vector2 = Vector2.from_angle(front + a)
		var q: Vector2 = p + dir * yard
		var open: bool = absf(angle_difference(0.0, a)) < 0.45
		if not open and t.path_dist(q) > 2.2 and t.slope(q.x, q.y) < 0.3 and s._free(q.x, q.y, 0.4):
			s.place(_pick("fence"), q.x, q.y, 1.0, 0.0, 0.08, _along(dir.orthogonal()))
			s._reserve(q.x, q.y, 1.2, "tree")
			s._reserve(q.x, q.y, 0.5)
		a += 3.0 / yard
	var on_path: Vector2 = _closest_on_path(p)
	var sp: Vector2 = on_path + (p - on_path).normalized() * 2.4
	if t.slope(sp.x, sp.y) < 0.3:
		_put(_pick("signpost"), sp, _face(on_path - sp), 0.3)


## Broken walls of a square hall round an arch, toppled pillars at the corners.
func _plateau_ruins() -> void:
	var p: Vector2 = _site(t.PLATEAU_C, 0.0, 18.0, 8.0, 0.16)
	if p == Vector2.INF:
		push_warning("ForestSettlement: no plateau ruin site")
		return
	s.sites["ruins"] = p
	var rot: float = rng.randf() * TAU
	var f: Vector2 = Vector2.from_angle(rot)
	var r: Vector2 = f.orthogonal()
	_put(_pick("ruin_arch"), p + f * 6.0, _face(f), 2.2, 1.1, 0.15)
	for side: float in [-1.0, 1.0]:
		_put(_pick("ruin_wall"), p + r * side * 6.0, _along(f), 2.4, 1.0, 0.2)
		_put(_pick("ruin_wall"), p + r * side * 4.0 - f * 6.0, _along(r), 2.0, 0.9, 0.2)
		_put(_pick("ruin_pillar"), p + r * side * 6.5 + f * 6.5, rng.randf() * TAU, 0.8, 1.0, 0.1)
		_put(_pick("ruin_pillar"), p + r * side * 6.5 - f * 6.5, rng.randf() * TAU, 0.8, 0.9, 0.1)
	t.paint(p, 9.0, t.CH_GRAVEL, 0.55, 0.2)
	t.paint(p, 6.0, t.CH_MOSS, 0.5, 0.3)
	for k: int in 6:
		var q: Vector2 = p + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(2.0, 8.0)
		if s._free(q.x, q.y, 0.6):
			s.place(_pick("stones"), q.x, q.y, rng.randf_range(0.8, 1.2), 1.0, 0.03, rng.randf() * TAU)


## Seven tall stones in a ring on the hill top, a flat slab in the middle.
func _stone_ring() -> void:
	var c: Vector2 = t.HILL_C + Vector2(rng.randf_range(-3, 3), rng.randf_range(-3, 3))
	t.flatten(c, 6.0, 5.0)
	s.sites["stone_ring"] = c
	var n: int = 7
	var ph: float = rng.randf() * TAU
	for i: int in n:
		if i == 3:
			continue  # one has fallen
		var dir: Vector2 = Vector2.from_angle(ph + TAU * i / n)
		_put(_pick("standing_stone"), c + dir * 5.5, _along(dir.orthogonal()), 0.8, rng.randf_range(0.85, 1.1), 0.3)
	var fallen: Vector2 = c + Vector2.from_angle(ph + TAU * 3 / n) * 5.8
	s.place(_pick("rock_tall"), fallen.x, fallen.y, 0.9, 1.0, 0.35, rng.randf() * TAU)
	s._reserve(fallen.x, fallen.y, 1.5)
	_put(_pick("slab"), c, rng.randf() * TAU, 1.4, 1.5, 0.1, false)
	t.paint(c, 7.5, t.CH_DRY, 0.0, 0.3)
	t.paint(c, 7.0, t.CH_MOSS, 0.45, 0.2)


func _pond_ruin() -> void:
	var p: Vector2 = _site(t.POND_C, 13.0, 19.0, 3.5, 0.15)
	if p == Vector2.INF:
		return
	var f: Vector2 = (t.POND_C - p).normalized()
	_put(_pick("ruin_wall"), p, _along(f.orthogonal()), 2.4, 1.0, 0.2)
	_put(_pick("ruin_pillar"), p + f.orthogonal() * 3.6, rng.randf() * TAU, 0.8, 1.0, 0.1)
	t.paint(p, 4.0, t.CH_MOSS, 0.6, 0.3)


func _lone_ruin() -> void:
	var c: Vector2 = Vector2(rng.randf_range(-t.WIDE + 14.0, t.WIDE - 14.0), rng.randf_range(-t.HALF + 14.0, t.BOTTOM - 14.0))
	var p: Vector2 = _site(c, 0.0, 10.0, 3.0, 0.15)
	if p == Vector2.INF:
		return
	var roll: float = rng.randf()
	if roll < 0.4:
		_put(_pick("ruin_pillar"), p, rng.randf() * TAU, 0.8, rng.randf_range(0.8, 1.1), 0.1)
	elif roll < 0.8:
		_put(_pick("ruin_wall"), p, rng.randf() * TAU, 2.4, rng.randf_range(0.7, 1.0), 0.25)
	else:
		_put(_pick("standing_stone"), p, rng.randf() * TAU, 0.8, 1.0, 0.3)
	t.paint(p, 3.5, t.CH_MOSS, 0.5, 0.3)


## The goblin encampment in the east: a palisade of sharpened logs that wanders in and out round it
## (`ForestTerrain.encamp_wall`), a skull-hung gate towards the side path, watchtowers along the wall, the
## chief's long hut at the back facing a big fire pit, rings of hide tents with fires of their own, totems,
## banners, drying racks, bone piles, spike barricades outside.
func _goblin_encampment() -> void:
	var c: Vector2 = t.ENCAMP_C
	var R: float = t.ENCAMP_R
	var gate: Vector2 = t.encamp_gate()
	var g: Vector2 = (gate - c).normalized()  # towards the gate (out)
	var side: Vector2 = g.orthogonal()
	var wall: Callable = func(dir: Vector2) -> float: return t.encamp_r(dir.angle())
	s.sites["encampment"] = c
	for k: int in 24:  # the trodden ground follows the wall
		var dir: Vector2 = Vector2.from_angle(k * TAU / 24.0)
		t.paint(c + dir * wall.call(dir) * 0.6, wall.call(dir) * 0.55, t.CH_DIRT, 0.62, 0.15)
	t.paint(c, R * 0.35, t.CH_DIRT, 0.85, 0.3)
	t.paint(c + g * 1.5, 4.0, t.CH_GRAVEL, 0.6, 0.3)
	t.paint(gate, 4.0, t.CH_DIRT, 0.9, 0.3)
	for k: int in 12:
		var dir: Vector2 = Vector2.from_angle(rng.randf() * TAU)
		t.paint(c + dir * rng.randf_range(4.0, wall.call(dir) - 3.0), rng.randf_range(1.5, 3.5), t.CH_MUD, 0.55, 0.3)
	# The back way (the main story's Chapter I): a gap in the palisade at the back, to one side of the long hut,
	# hidden from the woods by thorns; Grimble waits outside it.
	var back: Vector2 = (-g).rotated(0.75)
	var back_at: Vector2 = c + back * wall.call(back)
	s.sites["encampment_backway"] = c + back * (wall.call(back) - 5.0)
	s.sites["encampment_back_out"] = c + back * (wall.call(back) + 13.0)
	for d: float in [0.0, 4.0, 8.0, 12.0, 15.0]:  # the way out and Grimble's hiding place stay clear
		var q: Vector2 = back_at + back * d
		s._reserve(q.x, q.y, 2.6)
		s._reserve(q.x, q.y, 3.0, "tree")
	for k: int in 2:  # thorns either side of the way out, not across it
		var th: Vector2 = back_at + back * 3.0 + back.orthogonal() * (k * 2 - 1) * 3.2
		_put_long(_pick("gob_spikes"), th, _along(back.orthogonal()), 1.6, back.orthogonal(), 0.7, 1.0, 0.05, false)
	# The palisade, a run of stakes round the wandering line, with the gaps for the gate and the back way.
	var gate_a: float = g.angle()
	var a: float = gate_a + 2.9 / wall.call(g)
	var stop: float = gate_a + TAU - 2.9 / wall.call(g)
	while true:
		var r0: float = t.encamp_r(a)
		var da: float = 3.45 / r0
		var mid: float = a + da * 0.5
		if mid + da * 0.5 > stop + 0.02:
			break
		var p0: Vector2 = c + Vector2.from_angle(a) * r0
		var p1: Vector2 = c + Vector2.from_angle(a + da) * t.encamp_r(a + da)
		var q: Vector2 = (p0 + p1) * 0.5
		var along: Vector2 = (p1 - p0).normalized()
		var out: Vector2 = -along.orthogonal()
		if out.dot(q - c) < 0.0:
			out = -out
		var roll: float = rng.randf()
		var name: String = "gob_palisade_01" if roll < 0.6 else ("gob_palisade_02" if roll < 0.85 else "gob_palisade_03")
		if q.distance_to(back_at) > 4.2:
			_put_long(name, q, _face(out), 1.8, along, 0.45, 1.0, 0.0, false)  # the map draws the wall
		a += da
	s.place("gob_gate_01", gate.x, gate.y, 1.0, 0.0, 0.0, _face(g))
	for k: int in 2:  # only the posts block: the opening stays walkable
		var post: Vector2 = gate + side * (k * 2 - 1) * 2.3
		s._reserve(post.x, post.y, 0.8)
		s._reserve(post.x, post.y, 1.5, "tree")
		s.obstacles.append(Vector3(post.x, post.y, 0.45))
	s._reserve(gate.x, gate.y, 2.0, "under")
	for k: int in 2:  # spike barricades flanking the way in
		var sp: Vector2 = gate + g * 5.0 + side * (k * 2 - 1) * 4.2
		_put_long(_pick("gob_spikes"), sp, _along(side.rotated((k * 2 - 1) * 0.35)), 1.6, side, 0.7, 1.0, 0.05, false)
	_put(_pick("gob_banner"), gate + g * 2.2 + side * 3.4, _face(g), 0.4, 1.0, 0.1)
	_put(_pick("gob_banner"), gate + g * 2.2 - side * 3.4, _face(g), 0.4, 1.0, 0.1)
	# Chief's long hut at the back, door to the fire and the gate.
	var hut: Vector2 = c - g * (wall.call(-g) * 0.55)
	_put_long("gob_longhut_01", hut, _face(g), 3.9, g, 2.5, 1.0, 0.1)
	s.sites["encampment_hut"] = hut
	# The great fire pit in the middle.
	var fire: Vector2 = c + g * 1.5
	_put("gob_firepit_01", fire, _face(side), 1.1, 1.0, 0.03)
	s.fire_spots.append(fire)
	s.sites["encampment_fire"] = fire
	# Watchtowers along the wall: two by the gate, two at the far sides.
	var towers: Array[float] = [0.42, -0.42, 2.0, -2.0]
	for k: int in towers.size():
		var dir: Vector2 = g.rotated(towers[k])
		var tw: Vector2 = c + dir * (wall.call(dir) - 4.0)
		_put("gob_tower_01", tw, _face(c - tw), 1.6, 1.0, 0.05)
		s.sites["encampment_tower_%d" % k] = tw
	# Totems on the way in.
	for k: int in 2:
		_put(_pick("gob_totem"), c + g * 9.5 + side * (k * 2 - 1) * 3.2, _face(g), 0.6, 1.0, 0.1)
	# Lesser fires, each with its ring of tents, round the great one.
	var hearths: Array[Vector2] = []
	for k: int in 5:
		var dir: Vector2 = g.rotated(1.05 + k * (TAU - 2.1) / 4.0)
		var hp: Vector2 = c + dir * wall.call(dir) * 0.55
		if s._free(hp.x, hp.y, 2.0):
			_put("gob_firepit_01", hp, rng.randf() * TAU, 1.1, 0.8, 0.03)
			s.fire_spots.append(hp)
			hearths.append(hp)
			s.sites["encampment_hearth_%d" % k] = hp
	var tents: int = 0
	for hp: Vector2 in hearths:
		var ta: float = rng.randf() * TAU
		for i: int in 14:
			ta += 1.25 + rng.randf_range(-0.15, 0.15)
			var tp: Vector2 = hp + Vector2.from_angle(ta) * rng.randf_range(5.5, 7.0)
			var dir: Vector2 = (tp - c).normalized()
			if absf(angle_difference(dir.angle(), g.angle())) < 0.3 or tp.distance_to(c) > wall.call(dir) - 3.5 or not s._free(tp.x, tp.y, 2.6):
				continue
			_put(_pick("gob_tent"), tp, _face(hp - tp), 2.1, rng.randf_range(0.92, 1.08), 0.08)
			tents += 1
	var ta2: float = rng.randf() * TAU
	for i: int in 30:  # and a ring round the great fire
		ta2 += 0.9 + rng.randf_range(-0.12, 0.12)
		var dir: Vector2 = Vector2.from_angle(ta2)
		if absf(angle_difference(dir.angle(), g.angle())) < 0.75 or absf(angle_difference(dir.angle(), (-g).angle())) < 0.6:
			continue
		var tp: Vector2 = c + dir * rng.randf_range(9.0, 11.5)
		if s._free(tp.x, tp.y, 2.6):
			_put(_pick("gob_tent"), tp, _face(fire - tp), 2.1, rng.randf_range(0.92, 1.08), 0.08)
			tents += 1
	# Yard clutter between the tents and the wall.
	var clutter: Array[String] = ["crates", "log_pile", "crates", "crates", "log_pile",
		"gob_rack", "gob_rack", "gob_rack", "gob_rack", "gob_bones", "gob_bones", "gob_bones", "gob_bones", "gob_bones", "gob_bones",
		"gob_banner", "gob_banner", "gob_banner", "gob_banner", "gob_totem"]
	for fam: String in clutter:
		for k: int in 30:
			var dir: Vector2 = Vector2.from_angle(rng.randf() * TAU)
			var q: Vector2 = c + dir * rng.randf_range(wall.call(dir) * 0.3, wall.call(dir) - 2.5)
			if absf(angle_difference(dir.angle(), g.angle())) < 0.25:
				continue
			var r: float = {"gob_rack": 1.5, "gob_bones": 0.7, "gob_banner": 0.4, "crates": 1.0, "log_pile": 1.3, "gob_totem": 0.6}[fam]
			if not s._free(q.x, q.y, r + 0.6):
				continue
			_put(_pick(fam), q, _face(c - q) if fam != "gob_bones" else rng.randf() * TAU, r, 1.0, 0.05, fam != "gob_bones")
			break


func _closest_on_path(p: Vector2) -> Vector2:
	var best: Vector2 = p
	var bd: float = 1e9
	for i: int in t.path.size() - 1:
		var q: Vector2 = Geometry2D.get_closest_point_to_segment(p, t.path[i], t.path[i + 1])
		var d: float = q.distance_to(p)
		if d < bd:
			bd = d
			best = q
	return best


## After the shared passes: reeds round the ponds and lily pads on them.
func details() -> void:
	for i: int in WorldPlaces.PONDS.size():
		var c: Vector2 = WorldPlaces.PONDS[i]["at"]
		var r: Vector2 = WorldPlaces.PONDS[i]["size"]
		for k: int in int(1.7 * (r.x + r.y)):
			var p: Vector2 = c + Vector2.from_angle(rng.randf() * TAU) * r * rng.randf_range(0.9, 1.06)
			s.place(_pick("reeds"), p.x, p.y, rng.randf_range(0.8, 1.2), 0.3, 0.1, rng.randf() * TAU)
		for k: int in int(0.45 * (r.x + r.y)):
			var p: Vector2 = c + Vector2.from_angle(rng.randf() * TAU) * r * rng.randf_range(0.25, 0.75)
			s._add(_pick("lilypads"), Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * rng.randf_range(0.9, 1.3)),
				Vector3(p.x, t.pond_levels[i] + 0.015, p.y)))
