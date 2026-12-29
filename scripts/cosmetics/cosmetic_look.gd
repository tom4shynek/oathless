class_name CosmeticLook
## Shows looks of the wardrobe on any copy of the hero's model (the game's, the character sheet's, the portrait) and on what
## he holds: the skinned meshes on his skeleton, the spirit parts, the lights and the motes round them.

## The wonders for the house: their spirit parts and their glow.
const IN_ROOM: float = 1.7
const GLOW_IN_ROOM: float = 0.8
const SPIRIT: Shader = preload("res://assets/shaders/fx/spirit.gdshader")
const MOTES: Shader = preload("res://assets/shaders/fx/motes.gdshader")
## Marks what this script has put on a skeleton.
const MARK: StringName = &"look"
const HIDDEN: StringName = &"look_hides"
## Which bone the lights of a worn look go with.
const BONES: Dictionary[String, String] = {"head": "head", "shoulders": "chest", "back": "chest", "body": "chest"}
const LIGHT: float = 0.55
const REACH: float = 2.2
## How strongly spirit parts shine in a window's little stage, and in the wood, whose own light would bleach their colour.
const IN_WINDOW: float = 2.2
const IN_WOOD: float = 1.15
const RICH: float = 1.8
const MOTES_EACH: int = 9


## Puts these on (and takes off what he had on). Call it after his armour is on.
static func dress(hero: Node3D, wardrobe: Wardrobe) -> void:
	var skeleton: Skeleton3D = hero.find_child("Skeleton3D", true, false) as Skeleton3D
	if skeleton == null:
		return
	for n: Node in skeleton.get_children():
		if n.has_meta(MARK):
			skeleton.remove_child(n)
			n.queue_free()
	for own: String in skeleton.get_meta(HIDDEN, PackedStringArray()):
		if not HeroOutfit.HIDES.values().any(func(l: PackedStringArray) -> bool: return l.has(own)):  # (his clothes HeroOutfit has settled already)
			HeroOutfit._show(skeleton, own, true)
	var hidden: PackedStringArray = []
	var body: Array[CosmeticDefinition] = wardrobe.on_body()
	for piece: CosmeticDefinition in body:
		if not ResourceLoader.exists(piece.model):
			continue
		_put_on(skeleton, piece, 1.0 / sqrt(body.size()))
		for own: String in piece.hides:  # (his armour's own hiding is undone by HeroOutfit)
			HeroOutfit._show(skeleton, own, false)
			hidden.append(own)
		if piece.slot == "back":
			HeroOutfit._show(skeleton, "Cloak", false)
		elif piece.slot == "head":  # the helm or hood under it is worn, not seen
			for id: String in HeroOutfit.PIECES:
				if id.ends_with("_helm") or id.ends_with("_hood"):
					HeroOutfit._show(skeleton, id, false)
		elif piece.slot == "body":  # so is all his armour but the headgear
			for id: String in HeroOutfit.PIECES:
				if not id.ends_with("_helm") and not id.ends_with("_hood"):
					HeroOutfit._show(skeleton, id, false)
	skeleton.set_meta(HIDDEN, hidden)


static func _put_on(skeleton: Skeleton3D, piece: CosmeticDefinition, dim: float) -> void:
	var source: Node = (load(piece.model) as PackedScene).instantiate()
	for mesh: MeshInstance3D in source.find_children("*", "MeshInstance3D", true, false):
		mesh.get_parent().remove_child(mesh)
		mesh.owner = null
		mesh.set_meta(MARK, true)
		skeleton.add_child(mesh)
		mesh.skeleton = NodePath("..")
		spirit(mesh)
	source.free()
	var bone: int = skeleton.find_bone(BONES.get(piece.slot, "chest"))
	if bone < 0:
		return
	var with: BoneAttachment3D = BoneAttachment3D.new()
	with.set_meta(MARK, true)
	skeleton.add_child(with)
	with.bone_name = skeleton.get_bone_name(bone)
	var lamp: Node3D = Node3D.new()
	lamp.transform = skeleton.get_bone_global_rest(bone).affine_inverse()  # its places are told on the standing hero
	with.add_child(lamp)
	shine(lamp, piece, dim)


## Makes a held model (a weapon's or a shield's look, already in the hand) what it is to be.
static func finish(model: Node3D, piece: CosmeticDefinition) -> void:
	for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		spirit(mesh)
	shine(model, piece)


## Its spirit parts get their mist.
static func spirit(mesh: MeshInstance3D) -> void:
	for i: int in mesh.mesh.get_surface_count():
		var own: BaseMaterial3D = mesh.mesh.surface_get_material(i) as BaseMaterial3D
		if own != null and own.resource_name == "ghost":
			var ghost: ShaderMaterial = ShaderMaterial.new()
			ghost.shader = SPIRIT
			ghost.set_shader_parameter("energy", IN_WOOD if in_wood(mesh) else IN_WINDOW)
			ghost.set_shader_parameter("rich", RICH if in_wood(mesh) else 1.0)
			mesh.set_surface_override_material(i, ghost)


## The same for a mesh that stands in the wood by itself (the wonders for the house): its own materials are changed.
static func enchant(mesh: Mesh) -> void:
	for i: int in mesh.get_surface_count():
		if mesh.surface_get_material(i) != null and mesh.surface_get_material(i).resource_name == "ghost":
			var ghost: ShaderMaterial = ShaderMaterial.new()
			ghost.resource_name = "spirit"
			ghost.shader = SPIRIT
			ghost.set_shader_parameter("energy", IN_ROOM)
			ghost.set_shader_parameter("rich", RICH)
			mesh.surface_set_material(i, ghost)
		elif mesh.surface_get_material(i) is BaseMaterial3D:  # in a dark room the full glow burns every colour to white
			(mesh.surface_get_material(i) as BaseMaterial3D).emission_energy_multiplier = GLOW_IN_ROOM


## Is it seen in the game itself (and not in a window's own stage)?
static func in_wood(node: Node) -> bool:
	return node.is_inside_tree() and node.get_viewport() == node.get_tree().root


## The lights of a look and the motes round them, under `lamp`; `dim` = weaker (many worn at once).
static func shine(lamp: Node3D, piece: CosmeticDefinition, dim: float = 1.0) -> void:
	if piece.lights_at.is_empty():
		return
	for at: Vector3 in piece.lights_at:
		var l: OmniLight3D = OmniLight3D.new()
		l.light_color = piece.light
		l.light_energy = LIGHT * piece.power * dim
		l.omni_range = REACH
		l.omni_attenuation = 1.3
		l.light_volumetric_fog_energy = 0.3
		l.position = at
		lamp.add_child(l)
	lamp.add_child(motes(piece.lights_at, piece.light, hash(piece.id)))


static func motes(at: PackedVector3Array, c: Color, seed_id: int, spread: float = 0.22) -> MultiMeshInstance3D:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = seed_id
	var dot: SphereMesh = SphereMesh.new()
	dot.radius = 0.004
	dot.height = 0.008
	dot.radial_segments = 6
	dot.rings = 3
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = MOTES
	m.set_shader_parameter("tint", c)
	dot.material = m
	var many: MultiMesh = MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.mesh = dot
	many.instance_count = at.size() * MOTES_EACH
	for i: int in many.instance_count:
		var p: Vector3 = at[i / MOTES_EACH] + Vector3(rng.randfn(0, spread), rng.randfn(0.06, spread * 0.9), rng.randfn(0, spread))
		many.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * rng.randf_range(0.6, 1.4)), p))
	var node: MultiMeshInstance3D = MultiMeshInstance3D.new()
	node.multimesh = many
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.extra_cull_margin = 0.3
	return node
