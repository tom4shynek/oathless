class_name ForestHarvest
extends Node3D
## Felling and mining in the 3D forest. Turns the scatter's harvestable trees
## and rocks (ForestScatter.harvest_refs) into targets with health, using the
## HarvestableDefinitions in data/harvestables/ that name 3D kit families
## (families_3d). A hit shakes the target and throws chips; at zero health a
## tree topples away from the player and leaves a stump, a rock or ore crumbles,
## a plant is plucked; then the drops (the main item and the lucky finds of
## extra_drops) spill out as ResourceDrop3D pieces to pick up. Plants and loose
## things are gathered by hand: find_gatherable() + gather().
##
## The stump of a felled tree is a target of its own (kind "stump", a node instead of an instance): worked out with the
## axe it gives a little wood and leaves the ground free to build on. REGROW_DAYS after it was felled a tree stands there
## again, stump or no stump, as soon as the player is out of sight; if something is built within ROOM of the place by
## then, it never does. The rest (rocks, ores, plants) does not grow again.
##
## Trees and rocks are MultiMesh instances: a felled one is hidden in its
## place in the scatter's stock (zero scale, ForestScatter.hide_instance) and, for the fall, stood in for by its own
## MeshInstance3D. Its collision cylinder is shrunk to the stump or switched off.

signal hit_landed(target: Dictionary, damage: int)
## Chance (0..1) that the main find comes out double, by HarvestableDefinition.kind. Set by the player's talents.
var bonus_yield: Dictionary[String, float] = {}

signal harvested(target: Dictionary, item: ItemDefinition, amount: int)

const CELL: float = 8.0
## Days (WorldClock) until a felled tree has grown again.
const REGROW_DAYS: float = 2.0
## No tree comes back this near to anything built (m): room for its crown, and for streets and yards.
const ROOM: float = 6.0
## Trees come back only farther than this from the player (m).
const UNSEEN: float = 45.0
## When a tree in `felled` never comes back.
const NEVER: float = -1.0
## Felled in a journey saved before that was written down: counts from now on.
const UNKNOWN: float = -2.0

var world: ForestWorld
var scatter: ForestScatter
## Target: {name, family, chunk, index, pos, obstacle, def, health, radius, alive}
var targets: Array[Dictionary] = []
## What is gone, by key_of() (from the moment its wood or stone is out).
var taken: Dictionary[String, bool] = {}
## Felled trees by key_of(): {tree (its target), day (when, in days; NEVER = built over), dug (the stump is out too)}.
var felled: Dictionary[String, Dictionary] = {}
## The time in days, from the WorldClock (Main); without it nothing grows again.
var today: Callable
## Who must not see a tree appear.
var watcher: Node3D
var _tick: float = 0.0
var _grid: Dictionary = {}  # Vector2i -> Array[int] (indices into targets)
var _defs: Dictionary = {}  # family -> HarvestableDefinition
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _chip_mesh: BoxMesh
var _chip_material: StandardMaterial3D


func setup(w: ForestWorld) -> void:
	world = w
	scatter = w.scatter
	_rng.randomize()
	_load_defs()
	for ref: Dictionary in scatter.harvest_refs:
		var def: HarvestableDefinition = _defs.get(ref["family"], null)
		if def == null or not def.harvestable:
			continue
		var t: Dictionary = ref.duplicate()
		t["def"] = def
		t["health"] = def.max_health
		t["alive"] = true
		t["radius"] = scatter.obstacles[ref["obstacle"]].z if ref["obstacle"] >= 0 else 0.5
		var c: Vector2i = _cell(t["pos"])
		if not _grid.has(c):
			_grid[c] = []
		(_grid[c] as Array).append(targets.size())
		targets.append(t)
	_chip_mesh = BoxMesh.new()
	_chip_mesh.size = Vector3(0.07, 0.04, 0.05)
	_chip_material = StandardMaterial3D.new()
	_chip_material.vertex_color_use_as_albedo = true
	_chip_material.roughness = 1.0


func _load_defs() -> void:
	for def: HarvestableDefinition in HarvestableDefinition.load_all() + HarvestableDefinition.load_all(HarvestableDefinition.GLOAM):
		for fam: String in def.families_3d:
			_defs[fam] = def


func _cell(p: Vector2) -> Vector2i:
	return Vector2i(floori(p.x / CELL), floori(p.y / CELL))


func _process(delta: float) -> void:
	_tick -= delta
	if _tick <= 0.0:
		_tick = 1.0
		regrow()


# ---------------------------------------------------------------- growing again

## Brings back the felled trees whose time has come.
func regrow() -> void:
	if not today.is_valid():
		return
	var now: float = today.call()
	for key: String in felled.keys():
		var f: Dictionary = felled[key]
		if f["day"] == UNKNOWN:
			f["day"] = now
		if f["day"] == NEVER or now - float(f["day"]) < REGROW_DAYS:
			continue
		var at: Vector2 = f["tree"]["pos"]
		if world.base != null and world.base.is_near(at, ROOM):
			f["day"] = NEVER
		elif watcher == null or Vector2(watcher.global_position.x, watcher.global_position.z).distance_to(at) > UNSEEN:
			_grow(key)


func _grow(key: String) -> void:
	var t: Dictionary = felled[key]["tree"]
	_remove_stump(t)
	_show_roots(t)
	felled.erase(key)
	taken.erase(key)
	t["alive"] = true
	t["health"] = (t["def"] as HarvestableDefinition).max_health
	scatter.set_instance(t["name"], t["chunk"], t["index"], t["base"])
	if int(t["obstacle"]) >= 0:
		world.colliders.set_radius(t["obstacle"], t["radius"])


## Is a stump or a fallen log within `reach` of the point (measured to its edge)?
func stump_near(at: Vector2, reach: float) -> bool:
	return targets_near(at, reach + 2.0).any(func(t: Dictionary) -> bool:
		return t["alive"] and (t["def"] as HarvestableDefinition).kind == "stump" and (t["pos"] as Vector2).distance_to(at) - float(t["radius"]) < reach)


# ---------------------------------------------------------------- queries

## Every target (alive or not) within `radius` of `at`, from the grid.
func targets_near(at: Vector2, radius: float) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var lo: Vector2i = _cell(at - Vector2(radius, radius))
	var hi: Vector2i = _cell(at + Vector2(radius, radius))
	for cx: int in range(lo.x, hi.x + 1):
		for cy: int in range(lo.y, hi.y + 1):
			for i: int in _grid.get(Vector2i(cx, cy), []):
				var t: Dictionary = targets[i]
				if (t["pos"] as Vector2).distance_to(at) <= radius:
					out.append(t)
	return out


## The living target a swing from `origin` facing `facing` (both on the ground
## plane) would hit: inside reach (to its edge) and the arc, nearest first.
## Empty dictionary = nothing. Tools don't see plants and loose things; with
## `by_hand` those are all it looks for.
func find_target(origin: Vector2, facing: Vector2, reach: float, arc_degrees: float = 360.0,
		by_hand: bool = false) -> Dictionary:
	var best: Dictionary = {}
	var best_d: float = INF
	var c: Vector2i = _cell(origin)
	var half_arc: float = deg_to_rad(arc_degrees) * 0.5
	for dz: int in range(-1, 2):
		for dx: int in range(-1, 2):
			for i: int in _grid.get(c + Vector2i(dx, dz), []):
				var t: Dictionary = targets[i]
				if not t["alive"] or (t["def"] as HarvestableDefinition).by_hand() != by_hand:
					continue
				var to: Vector2 = (t["pos"] as Vector2) - origin
				var d: float = to.length() - float(t["radius"])
				if d > reach or d >= best_d:
					continue
				if facing != Vector2.ZERO and to.length() > 0.3 and absf(facing.angle_to(to)) > half_arc:
					continue
				best = t
				best_d = d
	return best


## The nearest plant or loose thing within reach of the hand.
func find_gatherable(origin: Vector2, reach: float) -> Dictionary:
	return find_target(origin, Vector2.ZERO, reach, 360.0, true)


## Picks a plant or loose thing by hand.
func gather(target: Dictionary, from: Vector2) -> void:
	hit(target, null, from)


func alive_count() -> int:
	var n: int = 0
	for t: Dictionary in targets:
		if t["alive"]:
			n += 1
	return n


# ---------------------------------------------------------------- hits

## One blow with `weapon` from a wielder standing at `from`. Returns the damage done.
func hit(target: Dictionary, weapon: WeaponDefinition, from: Vector2, strength: float = 1.0) -> int:
	if target.is_empty() or not target["alive"]:
		return 0
	var def: HarvestableDefinition = target["def"]
	var raw: int = weapon.damage_against(def.tool_kind()) if weapon != null else 1
	var dmg: int = maxi(1, PlayerStats.whole(roundi(raw * def.damage_multiplier) * strength))
	target["health"] = int(target["health"]) - dmg
	hit_landed.emit(target, dmg)
	var away: Vector2 = ((target["pos"] as Vector2) - from).normalized()
	_chips(target, away, def.chip_color, 7 if def.kind == "tree" else 9)
	if int(target["health"]) <= 0:
		_destroy(target, away)
	else:
		_shake(target, away)
	return dmg


func _shake(target: Dictionary, away: Vector2) -> void:
	var name: String = target["name"]
	var c: Vector2i = target["chunk"]
	var i: int = target["index"]
	var node: MeshInstance3D = target.get("node", null)
	var base: Transform3D = target["base"] if node != null else scatter.instance(name, c, i)
	var show: Callable = func(tr: Transform3D) -> void:
		if node == null:
			scatter.show_instance(name, c, i, tr)
		elif is_instance_valid(node):
			node.global_transform = tr
	var tree: bool = (target["def"] as HarvestableDefinition).kind == "tree"
	var axis: Vector3 = Vector3(away.y, 0.0, -away.x).normalized()
	var amp: float = 0.045 if tree else 0.0
	var tween: Tween = create_tween()
	tween.tween_method(func(k: float) -> void:
		if not target["alive"]:
			return
		var wob: float = sin(k * 22.0) * exp(-k * 5.0)
		var tr: Transform3D = base
		if tree:
			tr.basis = Basis(axis, wob * amp) * base.basis
		else:
			tr.origin += Vector3(away.x, 0.0, away.y) * wob * 0.04
		show.call(tr), 0.0, 1.0, 0.6)
	tween.tween_callback(func() -> void:
		if target["alive"]:
			show.call(base))


# ---------------------------------------------------------------- destruction

func _destroy(target: Dictionary, away: Vector2) -> void:
	target["alive"] = false
	var def: HarvestableDefinition = target["def"]
	var base: Transform3D
	var stand_in: MeshInstance3D = target.get("node", null)
	if stand_in != null:  # the stump of a felled tree
		base = target["base"]
	else:
		base = scatter.instance(target["name"], target["chunk"], target["index"])
		scatter.hide_instance(target["name"], target["chunk"], target["index"])
		stand_in = MeshInstance3D.new()
		stand_in.mesh = scatter.meshes.get(target["name"], null)
		add_child(stand_in)
		stand_in.global_transform = base
	_collision(target, def)
	if def.kind == "tree":
		target["base"] = base
		felled[key_of(target)] = {"tree": target, "day": float(today.call()) if today.is_valid() else 0.0, "dug": def.leaves_family_3d == ""}
	elif target.has("tree"):
		felled[target["tree"]]["dug"] = true
		_hide_roots(felled[target["tree"]]["tree"])
	if def.destroy_effect == "fall":
		_fall(target, def, stand_in, base, away)
	elif def.destroy_effect == "pick":
		_pluck(target, def, stand_in, base, away)
	else:
		_crumble(target, def, stand_in, base, away)


func _collision(target: Dictionary, def: HarvestableDefinition) -> void:
	var o: int = target["obstacle"]
	if o >= 0:
		world.colliders.set_radius(o, minf(float(target["radius"]), 0.4) if def.leaves_family_3d != "" else 0.0)


## Topples away from the player round its foot, bounces once, the trunk
## spills its wood along the ground, then it sinks away. A stump stays.
func _fall(target: Dictionary, def: HarvestableDefinition, tree: MeshInstance3D, base: Transform3D,
		away: Vector2) -> void:
	var dir: Vector3 = Vector3(away.x, 0.0, away.y)
	var axis: Vector3 = Vector3.UP.cross(dir).normalized()
	var pivot: Node3D = Node3D.new()
	add_child(pivot)
	pivot.global_position = base.origin
	tree.reparent(pivot)
	_stump(target, def, base)
	var tween: Tween = create_tween()
	tween.tween_method(func(a: float) -> void: pivot.basis = Basis(axis, a), 0.0, deg_to_rad(84.0), 1.25) \
		.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tween.tween_method(func(a: float) -> void: pivot.basis = Basis(axis, a), deg_to_rad(84.0), deg_to_rad(80.0), 0.12) \
		.set_ease(Tween.EASE_OUT)
	tween.tween_method(func(a: float) -> void: pivot.basis = Basis(axis, a), deg_to_rad(80.0), deg_to_rad(86.0), 0.18) \
		.set_ease(Tween.EASE_IN)
	tween.tween_callback(func() -> void:
		var height: float = tree.get_aabb().size.y * base.basis.get_scale().y
		var pos: Vector2 = target["pos"]
		_spill(target, def, pos + away * 1.2, away, minf(height * 0.6, 6.0))
		for k: int in 3:
			var q: Vector2 = pos + away * (1.5 + k * height * 0.22)
			_dust(Vector3(q.x, world.height_at(q.x, q.y) + 0.3, q.y)))
	tween.tween_interval(2.2)
	tween.tween_property(pivot, "position:y", pivot.position.y - 2.5, 1.6).set_trans(Tween.TRANS_QUAD) \
		.set_ease(Tween.EASE_IN)
	tween.tween_callback(pivot.queue_free)


func _stump(target: Dictionary, def: HarvestableDefinition, base: Transform3D) -> void:
	if def.leaves_family_3d == "" or not scatter.families.has(def.leaves_family_3d):
		return
	var names: Array = scatter.families[def.leaves_family_3d]
	var name: String = names[_rng.randi() % names.size()]
	var stump: MeshInstance3D = MeshInstance3D.new()
	stump.mesh = scatter._mesh(name, false, false)
	add_child(stump)
	stump.global_transform = _stump_place(target, base)
	var stump_def: HarvestableDefinition = _defs.get(def.leaves_family_3d, null)
	if stump_def == null:
		return
	var t: Dictionary = {"name": name, "family": def.leaves_family_3d, "chunk": target["chunk"], "index": -1, "pos": target["pos"],
		"obstacle": target["obstacle"], "def": stump_def, "health": stump_def.max_health, "alive": true,
		"radius": minf(float(target["radius"]), 0.4), "node": stump, "base": stump.global_transform, "tree": key_of(target)}
	(_grid[_cell(t["pos"])] as Array).append(targets.size())
	target["stump"] = targets.size()
	targets.append(t)


func _stump_place(target: Dictionary, base: Transform3D) -> Transform3D:
	var s: float = clampf(float(target["radius"]) / 0.4, 0.5, 1.4)  # kit stumps are ~0.4 m in radius
	return Transform3D(Basis(Vector3.UP, _rng.randf() * TAU).scaled(Vector3.ONE * s), base.origin + Vector3(0.0, 0.05, 0.0))


func _remove_stump(tree: Dictionary) -> void:
	if not tree.has("stump"):
		return
	var i: int = tree["stump"]
	var t: Dictionary = targets[i]
	tree.erase("stump")
	if t["alive"]:
		(t["node"] as Node).queue_free()
	t["alive"] = false
	(_grid[_cell(t["pos"])] as Array).erase(i)


## The roots drawn round a trunk go with its stump ...
func _hide_roots(tree: Dictionary) -> void:
	var at: Vector2 = tree["pos"]
	var c: Vector2i = tree["chunk"]
	var hidden: Array = []
	for name: String in scatter.families.get("roots", []):
		for i: int in scatter.count_in(name, c):
			var t: Transform3D = scatter.instance(name, c, i)
			if Vector2(t.origin.x, t.origin.z).distance_to(at) < 0.35 and t.basis.get_scale().x > 0.0:
				hidden.append([name, c, i, t])
				scatter.hide_instance(name, c, i)
	tree["roots"] = hidden


## ... and come back with the tree.
func _show_roots(tree: Dictionary) -> void:
	for r: Array in tree.get("roots", []):
		scatter.set_instance(r[0], r[1], r[2], r[3])
	tree.erase("roots")


## Shudders, sinks and shrinks into the ground in a burst of grit.
func _crumble(target: Dictionary, def: HarvestableDefinition, rock: MeshInstance3D, base: Transform3D,
		away: Vector2) -> void:
	var pos: Vector2 = target["pos"]
	_chips(target, away, def.chip_color, 22)
	_dust(base.origin + Vector3(0.0, 0.4, 0.0))
	var tween: Tween = create_tween()
	tween.tween_method(func(k: float) -> void:
		var tr: Transform3D = base
		var shrink: float = 1.0 - k * k
		tr.basis = base.basis.scaled(Vector3(shrink, shrink * (1.0 - k * 0.5), shrink))
		tr.origin += Vector3(sin(k * 40.0) * 0.03, -k * 0.4, 0.0)
		rock.global_transform = tr, 0.0, 1.0, 0.45).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tween.tween_callback(rock.queue_free)
	_spill(target, def, pos, away, 0.0)


## Comes up out of the ground and is gone.
func _pluck(target: Dictionary, def: HarvestableDefinition, plant: MeshInstance3D, base: Transform3D, away: Vector2) -> void:
	var tween: Tween = create_tween()
	tween.tween_method(func(k: float) -> void:
		plant.global_transform = Transform3D(base.basis.scaled(Vector3.ONE * maxf(1.0 - k * k, 0.01)),
			base.origin + Vector3(0.0, k * 0.5, 0.0)), 0.0, 1.0, 0.22)
	tween.tween_callback(plant.queue_free)
	_spill(target, def, target["pos"], away, 0.0)


## The drop item comes out as single pieces, spread round `at` (along `away`
## for `length` metres: a fallen trunk).
func _spill(target: Dictionary, def: HarvestableDefinition, at: Vector2, away: Vector2, length: float) -> void:
	if not target.has("tree"):  # (a felled tree's stump is written down with the tree)
		taken[key_of(target)] = true
	var found: int = def.roll_drop_amount(_rng)
	if bonus_yield.get(def.kind, 0.0) > 0.0 and _rng.randf() < bonus_yield[def.kind]:
		found *= 2
	var finds: Array = [[def.drop_item, found]]
	for extra: LootEntry in def.extra_drops:
		finds.append([extra.item, extra.roll(_rng)])
	for find: Array in finds:
		var item: ItemDefinition = find[0]
		var amount: int = find[1]
		if item == null or amount <= 0:
			continue
		for k: int in amount:
			var drop: ResourceDrop3D = ResourceDrop3D.new()
			drop.item = item
			drop.mesh = scatter.item_mesh(item)
			drop.mesh_scale = item.model_scale
			drop.world = world
			add_child(drop)
			var along: float = (float(k) + 0.5) / float(amount) * length
			var q: Vector2 = at + away * along + Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(0.6, 1.5) * (0.5 if def.by_hand() else 1.0)
			var from: Vector3 = Vector3(at.x, world.height_at(at.x, at.y) + (0.3 if def.by_hand() else 0.8), at.y)
			drop.launch(from, Vector3(q.x, world.height_at(q.x, q.y), q.y))
		harvested.emit(target, item, amount)


# ---------------------------------------------------------------- particles

func _chips(target: Dictionary, away: Vector2, color: Color, n: int) -> void:
	var pos: Vector2 = target["pos"]
	var tree: bool = (target["def"] as HarvestableDefinition).kind == "tree"
	var p: CPUParticles3D = CPUParticles3D.new()
	p.mesh = _chip_mesh
	p.material_override = _chip_material
	p.one_shot = true
	p.explosiveness = 0.95
	p.amount = n
	p.lifetime = 0.9
	p.direction = Vector3(-away.x, 1.2, -away.y)
	p.spread = 55.0
	p.initial_velocity_min = 2.0
	p.initial_velocity_max = 4.5
	p.gravity = Vector3(0, -12.0, 0)
	p.angular_velocity_min = -720.0
	p.angular_velocity_max = 720.0
	p.scale_amount_min = 0.6
	p.scale_amount_max = 1.4
	p.color = color
	var ramp: Gradient = Gradient.new()
	ramp.set_color(0, color)
	ramp.set_color(1, color.darkened(0.3))
	p.color_ramp = ramp
	add_child(p)
	var edge: Vector2 = pos - away * float(target["radius"])
	p.global_position = Vector3(edge.x, world.height_at(edge.x, edge.y) + (1.0 if tree else 0.3 if target.has("tree") else 0.5), edge.y)
	p.emitting = true
	get_tree().create_timer(1.5).timeout.connect(p.queue_free)


func _dust(at: Vector3) -> void:
	var p: CPUParticles3D = CPUParticles3D.new()
	var quad: QuadMesh = QuadMesh.new()
	quad.size = Vector2(0.9, 0.9)
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	mat.vertex_color_use_as_albedo = true
	var tex: GradientTexture2D = GradientTexture2D.new()
	tex.fill = GradientTexture2D.FILL_RADIAL
	tex.fill_from = Vector2(0.5, 0.5)
	tex.fill_to = Vector2(1.0, 0.5)
	var g: Gradient = Gradient.new()
	g.set_color(0, Color(1, 1, 1, 1))
	g.set_color(1, Color(1, 1, 1, 0))
	tex.gradient = g
	mat.albedo_texture = tex
	quad.material = mat
	p.mesh = quad
	p.one_shot = true
	p.explosiveness = 0.9
	p.amount = 10
	p.lifetime = 1.6
	p.direction = Vector3.UP
	p.spread = 80.0
	p.initial_velocity_min = 0.6
	p.initial_velocity_max = 1.6
	p.gravity = Vector3(0, 0.15, 0)
	p.damping_min = 1.0
	p.damping_max = 2.0
	p.scale_amount_min = 1.0
	p.scale_amount_max = 2.2
	var ramp: Gradient = Gradient.new()
	ramp.set_color(0, Color(0.55, 0.5, 0.42, 0.45))
	ramp.set_color(1, Color(0.55, 0.5, 0.42, 0.0))
	p.color_ramp = ramp
	add_child(p)
	p.global_position = at
	p.emitting = true
	get_tree().create_timer(2.5).timeout.connect(p.queue_free)


# ---------------------------------------------------------------- saved games

static func key_of(target: Dictionary) -> String:
	return "%s %s" % [target["family"], SaveGames.spot(target["pos"])]


## What is gone, and everything that lies on the ground (chests' and enemies' loot too).
func save_state() -> Dictionary:
	var trees: Dictionary = {}
	for key: String in felled:
		if taken.has(key):
			trees[key] = [snappedf(felled[key]["day"], 0.001), felled[key]["dug"]]
	return {"taken": taken.keys(), "felled": trees, "lying": ResourceDrop3D.save_all(get_tree())}


## Takes away what was felled, broken and picked before, without the show.
func load_state(state: Dictionary) -> void:
	ResourceDrop3D.load_all(self, world, state.get("lying", []))
	var trees: Dictionary = state.get("felled", {})
	var gone: Dictionary = {}
	for key: Variant in state.get("taken", []):
		gone[str(key)] = true
	if gone.is_empty():
		return
	for t: Dictionary in targets.duplicate():  # (stumps are added)
		var key: String = key_of(t)
		if not t["alive"] or not gone.has(key):
			continue
		taken[key] = true
		t["alive"] = false
		var def: HarvestableDefinition = t["def"]
		_collision(t, def)
		var base: Transform3D = scatter.instance(t["name"], t["chunk"], t["index"])
		scatter.hide_instance(t["name"], t["chunk"], t["index"])
		if def.kind == "tree":
			# From an older journey, which did not write down when: as if felled now (the clock is not set yet: see regrow).
			var was: Array = trees.get(key, [UNKNOWN, def.leaves_family_3d == ""])
			t["base"] = base
			felled[key] = {"tree": t, "day": float(was[0]), "dug": bool(was[1])}
			if felled[key]["dug"]:
				world.colliders.set_radius(t["obstacle"], 0.0)
				_hide_roots(t)
				continue
		if def.destroy_effect == "fall":
			_stump(t, def, base)
