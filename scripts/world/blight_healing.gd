class_name BlightHealing
extends RefCounted
## A PROPOSAL (pictures only, not in the game yet): what happens round a glade of the Corrupted Forest when its seal is lit.
## Everything is local, within `reach` metres of the glade:
##   calm   – the blight's map is lifted there: the ground loses its sickly grey, fog and spores thin out, the green lights
##            and sap boils and caps go out;
##   silver – and the thorns go, the black trees stand as dead silver trunks, moss, grass and ferns come up;
##   spring – and young birches and beeches stand among them, flowers, saplings, a warm light on the seal stone;
##   living – and every dead tree there is a living one again (what the whole forest could look like after the end).
## The steps add up: call them in this order.

const DEAD_WOOD: String = """
shader_type spatial;
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic;
void fragment() {
	vec3 c = texture(albedo_tex, UV).rgb;
	float l = dot(c, vec3(0.3, 0.59, 0.11));
	ALBEDO = (mix(vec3(l), c, 0.25) * 1.15 + vec3(0.09, 0.085, 0.075)) * vec3(1.0, 0.97, 0.92);
	ROUGHNESS = 0.95;
}
"""
const BLIGHT_TREES: Array[String] = ["blightwood", "blight_snag", "twisted"]
const GONE_CALM: Array[String] = ["blight_caps", "boss_pods"]
const GONE_SILVER: Array[String] = ["bramble", "boss_roots", "boss_rib", "dead_bush"]

var world: ForestWorld
var s: ForestScatter
var t: ForestTerrain
var centre: Vector2
var reach: float
var rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _dead: ShaderMaterial
var _root: Node3D


func _init(p_world: ForestWorld, at: Vector2, p_reach: float = 48.0) -> void:
	world = p_world
	s = world.scatter
	t = world.terrain
	centre = at
	reach = p_reach
	rng.seed = 7171
	_root = Node3D.new()
	_root.name = "BlightHealing"
	world.add_child(_root)


## How much of the healing reaches p: 1 inside, fading over the last third.
func k(p: Vector2) -> float:
	return 1.0 - smoothstep(reach * 0.62, reach, p.distance_to(centre) + t.n_detail.get_noise_2d(p.x * 3.0, p.y * 3.0) * 6.0)


func calm() -> void:
	# The blight's own map: the ground, the air (BlightAir asks it) and the maps follow it.
	var step: float = ForestTerrain.TAINT_STEP
	for z: int in ForestTerrain.TAINT_ROWS:
		for x: int in ForestTerrain.TAINT_RES:
			var p: Vector2 = Vector2(-ForestTerrain.WIDE + x * step, -ForestTerrain.TOP + z * step)
			if p.distance_to(centre) < reach + step:
				var i: int = z * ForestTerrain.TAINT_RES + x
				t._taint[i] *= 1.0 - k(p)
	_ground(0.0)
	_hide(GONE_CALM, 1.0)
	for name: String in _names(BLIGHT_TREES):
		var src: Mesh = s.meshes.get(name)
		if src != null:
			_batch(_remade(src, false), _take(name, 1.0), true, name)
	for l: OmniLight3D in _lights():
		l.visible = false


func silver() -> void:
	_hide(GONE_SILVER, 0.85)
	for node: Node in _root.get_children():
		if node is MultiMeshInstance3D and node.has_meta("dead"):
			var mm: MultiMesh = (node as MultiMeshInstance3D).multimesh
			mm.mesh = _remade(s.meshes[node.get_meta("dead")], true)
	_ground(1.0)
	_sow(["grass", "grass_tall", "clover", "fern", "grass", "mushrooms"], 900, 0.9)


func spring() -> void:
	var young: Array[Transform3D] = []
	for name: String in _names(["blightwood"]):
		for tr: Transform3D in _silvered_near(name, 0.55, 0.45):
			young.append(tr)
	for tr: Transform3D in young:
		var fam: String = ["birch", "beech", "birch", "oak"][rng.randi() % 4]
		var nm: String = s._pick(fam)
		_batch(s._mesh(nm, false, false), [Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * rng.randf_range(0.55, 0.85)), tr.origin)], true)
	_sow(["flowers", "flowers", "sapling", "fern", "clover", "grass_tall"], 520, 0.7)
	# The seal: an old stone in the middle of the glade, warm light on it.
	var stone: Vector2 = centre + Vector2(-4.0, 13.0)
	_batch(s._mesh(s._pick("rune_stone"), false, false), [Transform3D(Basis.IDENTITY, Vector3(stone.x, t.height(stone.x, stone.y), stone.y))], true)
	var gold: OmniLight3D = OmniLight3D.new()
	gold.light_color = Color("#ffc26a")
	gold.light_energy = 6.0
	gold.omni_range = 18.0
	gold.omni_attenuation = 1.3
	gold.position = Vector3(stone.x, t.height(stone.x, stone.y) + 3.0, stone.y)
	_root.add_child(gold)


func living() -> void:
	for node: MultiMeshInstance3D in _root.get_children().filter(func(n: Node) -> bool: return n is MultiMeshInstance3D and n.has_meta("dead")):
		var mm: MultiMesh = node.multimesh
		for i: int in mm.instance_count:
			var tr: Transform3D = mm.get_instance_transform(i)
			if tr.basis.get_scale().x < 0.01:
				continue
			var p: Vector2 = Vector2(tr.origin.x, tr.origin.z)
			var nm: String = s._pick(s.tree_for(p.x, p.y)[0] if rng.randf() < 0.3 else ["oak", "beech", "birch", "spruce"][rng.randi() % 4])
			_batch(s._mesh(nm, false, false), [Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * rng.randf_range(0.8, 1.15)), tr.origin)], true)
			mm.set_instance_transform(i, Transform3D(Basis().scaled(Vector3.ZERO), tr.origin))
	_sow(["bush", "fern", "berry_bush", "flowers"], 300, 0.5)


# ------------------------------------------------------------------------------------------

## A copy of a sick tree: without its green fire (cracks dark like the bark), or as dead silver wood without leaves.
func _remade(src: Mesh, dead: bool) -> Mesh:
	var out: Mesh = src.duplicate()
	var bark: Material = null
	for i: int in src.get_surface_count():
		var m: Material = src.surface_get_material(i)
		if m is ShaderMaterial and (m as ShaderMaterial).shader == ForestScatter.SURFACE_SHADER:
			bark = m
	for i: int in out.get_surface_count():
		var m: Material = src.surface_get_material(i)
		var leaves: bool = m is ShaderMaterial and (m as ShaderMaterial).shader in [ForestScatter.FOLIAGE_SHADER, ForestScatter.FOLIAGE_STATIC_SHADER]
		if dead:
			out.surface_set_material(i, _gone() if leaves else _silver(m))
		elif not (m is ShaderMaterial):  # the glowing cracks
			out.surface_set_material(i, bark if bark != null else _gone())
	return out


func _silver(src: Material) -> ShaderMaterial:
	if _dead == null:
		_dead = ShaderMaterial.new()
		var sh: Shader = Shader.new()
		sh.code = DEAD_WOOD
		_dead.shader = sh
	var m: ShaderMaterial = _dead.duplicate()
	var tex: Texture2D = null
	if src is ShaderMaterial:
		tex = (src as ShaderMaterial).get_shader_parameter("albedo_tex")
	elif src is BaseMaterial3D:
		tex = (src as BaseMaterial3D).albedo_texture
	m.set_shader_parameter("albedo_tex", tex)
	return m


var _nothing: ShaderMaterial


func _gone() -> ShaderMaterial:
	if _nothing == null:
		_nothing = ShaderMaterial.new()
		var sh: Shader = Shader.new()
		sh.code = "shader_type spatial;\nrender_mode unshaded;\nvoid fragment() { discard; }\n"
		_nothing.shader = sh
	return _nothing


func _names(fams: Array[String]) -> Array[String]:
	var out: Array[String] = []
	for name: String in s.buckets:
		if name.substr(0, name.rfind("_")) in fams:
			out.append(name)
	return out


## Hides the instances of these families in reach (each one with the chance of `share` × how much the healing reaches).
func _hide(fams: Array[String], share: float) -> void:
	for name: String in _names(fams):
		_take(name, share)


## Takes instances of a model out of the scatter's MultiMeshes in reach; returns their transforms.
func _take(name: String, share: float) -> Array[Transform3D]:
	var out: Array[Transform3D] = []
	var b: Dictionary = s.buckets[name]
	for c: Vector2i in b:
		var node: MultiMeshInstance3D = s.chunk_nodes.get("%s|%d|%d" % [name, c.x, c.y])
		if node == null:
			continue
		var arr: Array = b[c]
		for i: int in arr.size():
			var tr: Transform3D = arr[i]
			var p: Vector2 = Vector2(tr.origin.x, tr.origin.z)
			if p.distance_to(centre) > reach or rng.randf() > k(p) * share:
				continue
			out.append(tr)
			node.multimesh.set_instance_transform(i, Transform3D(Basis().scaled(Vector3.ZERO), tr.origin))
	return out


## Of the silvered trees of a model, takes some out (nearer the middle more) and returns where they stood.
func _silvered_near(name: String, share: float, inner: float) -> Array[Transform3D]:
	var out: Array[Transform3D] = []
	for node: Node in _root.get_children():
		if not (node is MultiMeshInstance3D and node.has_meta("dead") and node.get_meta("dead") == name):
			continue
		var mm: MultiMesh = (node as MultiMeshInstance3D).multimesh
		for i: int in mm.instance_count:
			var tr: Transform3D = mm.get_instance_transform(i)
			var p: Vector2 = Vector2(tr.origin.x, tr.origin.z)
			if p.distance_to(centre) < reach * inner + 10.0 and rng.randf() < share:
				out.append(tr)
				mm.set_instance_transform(i, Transform3D(Basis().scaled(Vector3.ZERO), tr.origin))
	return out


## A MultiMesh of our own; `dead` names the model of silvered trees (they cast no shadow of their own kind, ask `living`).
func _batch(mesh: Mesh, transforms: Array[Transform3D], shadow: bool, dead: String = "") -> void:
	if transforms.is_empty():
		return
	var mm: MultiMesh = MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = transforms.size()
	for i: int in transforms.size():
		mm.set_instance_transform(i, transforms[i])
	var node: MultiMeshInstance3D = MultiMeshInstance3D.new()
	node.multimesh = mm
	if dead != "":
		node.set_meta("dead", dead)
	_root.add_child(node)


## Low plants in reach, where nothing stands.
func _sow(fams: Array, count: int, inner: float) -> void:
	var by: Dictionary = {}
	for i: int in count:
		var p: Vector2 = centre + Vector2.from_angle(rng.randf() * TAU) * sqrt(rng.randf()) * reach * inner
		if t.path_dist(p) < 1.6 or rng.randf() > k(p) or not s._free(p.x, p.y, 0.7, ["solid"]):
			continue
		var nm: String = s._pick(fams[rng.randi() % fams.size()])
		if not by.has(nm):
			by[nm] = [] as Array[Transform3D]
		var n: Vector3 = Vector3.UP.lerp(t.normal(p.x, p.y), 0.6).normalized()
		var basis: Basis = Basis(Vector3.UP, rng.randf() * TAU)
		var axis: Vector3 = Vector3.UP.cross(n)
		if axis.length() > 0.001:
			basis = Basis(axis.normalized(), Vector3.UP.angle_to(n)) * basis
		(by[nm] as Array[Transform3D]).append(Transform3D(basis.scaled(Vector3.ONE * rng.randf_range(0.8, 1.3)), Vector3(p.x, t.height(p.x, p.y), p.y)))
	for nm: String in by:
		var fam: String = nm.substr(0, nm.rfind("_"))
		var small: bool = fam in ForestScatter.SMALL or s.kinds.get(fam, "") == "herb"
		_batch(s._mesh(nm, small, fam in ForestScatter.STILL), by[nm], true)


## Mud gone and, from `moss` on, moss and leaf floor coming back; then the textures again for the ground and the maps.
func _ground(moss: float) -> void:
	var px: float = ForestTerrain.SPLAT_RES / ForestTerrain.SIZE
	var cx: float = (centre.x + ForestTerrain.WIDE) * px
	var cy: float = (centre.y + ForestTerrain.TOP) * px
	var r: float = reach * px
	for y: int in range(maxi(0, int(cy - r)), mini(ForestTerrain.SPLAT_ROWS - 1, int(cy + r) + 1) + 1):
		for x: int in range(maxi(0, int(cx - r)), mini(ForestTerrain.SPLAT_RES - 1, int(cx + r) + 1) + 1):
			var p: Vector2 = Vector2(x / px - ForestTerrain.WIDE, y / px - ForestTerrain.TOP)
			var h: float = k(p)
			if h <= 0.0:
				continue
			var i: int = y * ForestTerrain.SPLAT_RES + x
			t.splat[ForestTerrain.CH_MUD][i] *= 1.0 - h * 0.9
			t.splat[ForestTerrain.CH_DRY][i] *= 1.0 - h * 0.7
			if moss > 0.0:
				var n: float = t.n_detail.get_noise_2d(p.x * 1.3, p.y * 1.3) * 0.5 + 0.5
				t.splat[ForestTerrain.CH_MOSS][i] = maxf(t.splat[ForestTerrain.CH_MOSS][i], h * moss * smoothstep(0.35, 0.7, n) * 0.8)
	var taint: ImageTexture = t.taint_texture()
	var splats: Array[ImageTexture] = t.splat_textures()
	world.splat_textures = splats
	var data: ForestMapData = world.map_data()
	data.taint = taint
	data.splat_a = splats[0]
	data.splat_b = splats[1]
	for mat: ShaderMaterial in _blight_materials(world.get_tree().root):
		mat.set_shader_parameter("blight_tex", taint)
		mat.set_shader_parameter("splat_a", splats[0])
		mat.set_shader_parameter("splat_b", splats[1])


func _blight_materials(n: Node) -> Array[ShaderMaterial]:
	var out: Array[ShaderMaterial] = []
	var m: Material = null
	if n is GeometryInstance3D:
		m = (n as GeometryInstance3D).material_override
	elif n is CanvasItem:
		m = (n as CanvasItem).material
	if m is ShaderMaterial and (m as ShaderMaterial).shader != null and (m as ShaderMaterial).shader.code.contains("blight_tex"):
		out.append(m)
	for c: Node in n.get_children():
		out.append_array(_blight_materials(c))
	return out


func _lights() -> Array[OmniLight3D]:
	var out: Array[OmniLight3D] = []
	for n: Node in world.find_children("*", "OmniLight3D", true, false):
		var l: OmniLight3D = n
		var p: Vector2 = Vector2(l.global_position.x, l.global_position.z)
		if p.distance_to(centre) < reach * 0.95 and l.light_color.g > l.light_color.r * 1.3:
			out.append(l)
	return out
