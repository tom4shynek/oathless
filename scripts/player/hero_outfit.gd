class_name HeroOutfit
## Dresses the hero's model: hangs a skinned armour piece on his skeleton and hides the clothes it replaces.
## Looks only – which item is equipped and what it does is up to the caller.

const MODELS: String = "res://assets/source_models/armor/%s.gltf"
const HEAVY: PackedStringArray = ["helm", "chestplate", "pants", "boots", "gloves"]
const LIGHT: PackedStringArray = ["hood", "tunic", "pants", "boots", "gloves"]
const MAGIC: PackedStringArray = ["hood", "robe", "pants", "boots", "gloves"]
## Set file -> its pieces; the item's id and its mesh are "<set>_<piece>".
const SETS: Dictionary[String, PackedStringArray] = {
	"iron_armor": HEAVY, "reinforced_iron": HEAVY, "guardian_iron": HEAVY, "forest_guardian": HEAVY,
	"scout_armor": LIGHT, "reinforced_scout": LIGHT, "shadow_scout": LIGHT, "forest_stalker": LIGHT,
	"druid_armor": MAGIC, "wildwood_druid": MAGIC, "ancient_druid": MAGIC, "forestheart_druid": MAGIC,
}
## Item id -> the set file that holds its mesh.
static var PIECES: Dictionary[String, String] = _pieces()
const CHEST: PackedStringArray = ["Torso", "Belt", "Arms", "Cloak"]
const LEGS: PackedStringArray = ["Legs"]
const FEET: PackedStringArray = ["Boots"]
const HANDS: PackedStringArray = ["Hands"]
## Last word of the item id -> meshes of the hero that it covers (headgear covers none: hair and beard stay).
## Values are named typed consts: [] literals here would stay plain Arrays and crash exported builds.
const HIDES: Dictionary[String, PackedStringArray] = {
	"chestplate": CHEST, "tunic": CHEST, "robe": CHEST,
	"pants": LEGS, "boots": FEET, "gloves": HANDS,
}


static func _pieces() -> Dictionary[String, String]:
	var out: Dictionary[String, String] = {}
	for set_id: String in SETS:
		for piece: String in SETS[set_id]:
			out["%s_%s" % [set_id, piece]] = set_id
	return out


## Meshes of the hero that this piece covers.
static func covers(id: String) -> PackedStringArray:
	return HIDES.get(id.get_slice("_", id.get_slice_count("_") - 1), PackedStringArray())


## Puts the pieces on, replacing whatever armour the hero wore. Unknown ids are skipped with a warning.
static func dress(hero: Node3D, ids: PackedStringArray) -> void:
	undress(hero)
	var skeleton: Skeleton3D = hero.find_child("Skeleton3D", true, false) as Skeleton3D
	for id: String in ids:
		if not PIECES.has(id):
			push_warning("No armour model for '%s'" % id)
			continue
		var source: Node = (load(MODELS % PIECES[id]) as PackedScene).instantiate()
		var mesh: MeshInstance3D = source.find_child(id, true, false) as MeshInstance3D
		mesh.get_parent().remove_child(mesh)
		mesh.owner = null
		skeleton.add_child(mesh)
		mesh.skeleton = NodePath("..")
		source.free()
		for covered: String in covers(id):
			_show(skeleton, covered, false)


## Back to the hero's own clothes.
static func undress(hero: Node3D) -> void:
	var skeleton: Skeleton3D = hero.find_child("Skeleton3D", true, false) as Skeleton3D
	for id: String in PIECES:
		var worn: Node = skeleton.get_node_or_null(id)
		if worn:
			skeleton.remove_child(worn)
			worn.queue_free()
	for list: PackedStringArray in HIDES.values():
		for piece: String in list:
			_show(skeleton, piece, true)


static func _show(skeleton: Skeleton3D, piece: String, on: bool) -> void:
	var mesh: MeshInstance3D = skeleton.get_node_or_null(piece) as MeshInstance3D
	if mesh:
		mesh.visible = on


# ---------------------------------------------------------------- shield

const SHIELD_NODE: String = "Shield"
const SHIELD_BONE: String = "hand.L"


## Hangs the shield on the left arm, upright and face outwards when he stands (null = takes it off); `look` = seen instead of it.
static func hold_shield(hero: Node3D, item: ItemDefinition, look: CosmeticDefinition = null) -> void:
	var skeleton: Skeleton3D = hero.find_child("Skeleton3D", true, false) as Skeleton3D
	var old: Node = skeleton.get_node_or_null(SHIELD_NODE)
	if old != null:
		skeleton.remove_child(old)
		old.queue_free()
	if item == null or not ResourceLoader.exists(item.model_3d):
		return
	var bone: BoneAttachment3D = BoneAttachment3D.new()
	bone.name = SHIELD_NODE
	skeleton.add_child(bone)
	bone.bone_name = SHIELD_BONE
	bone.visible = not skeleton.get_meta(BOW, false)
	var model: Node3D = (load(look.model if look != null else item.model_3d) as PackedScene).instantiate()
	bone.add_child(model)
	if look != null:
		CosmeticLook.finish(model, look)
	var pose: Transform3D = _standing_pose(hero, skeleton, SHIELD_BONE)
	var up: Basis = Basis(Vector3.UP, deg_to_rad(38.0))
	model.transform = Transform3D(pose.basis.orthonormalized().inverse() * up, Vector3(-0.016, 0.09, 0.0))


const BOW: StringName = &"holds_bow"


## The left hand is for the bow now: the shield is out of sight meanwhile.
static func take_bow(hero: Node3D, on: bool) -> void:
	var skeleton: Skeleton3D = hero.find_child("Skeleton3D", true, false) as Skeleton3D
	if skeleton == null:
		return
	skeleton.set_meta(BOW, on)
	var shield: Node3D = skeleton.get_node_or_null(SHIELD_NODE) as Node3D
	if shield != null:
		shield.visible = not on


## How a bow lies in the left hand: upright, its string to him, when he stands.
static func bow_grip(hero: Node3D) -> Transform3D:
	var skeleton: Skeleton3D = hero.find_child("Skeleton3D", true, false) as Skeleton3D
	var pose: Transform3D = _standing_pose(hero, skeleton, SHIELD_BONE)
	return Transform3D(pose.basis.orthonormalized().inverse() * Basis(Vector3.UP, deg_to_rad(-75.0)), Vector3(-0.016, 0.09, 0.0))


## Where a bone is in hero space at the start of "idle", whatever he is doing now.
static func _standing_pose(hero: Node3D, skeleton: Skeleton3D, bone_name: String) -> Transform3D:
	var player: AnimationPlayer = hero.find_child("AnimationPlayer", true, false) as AnimationPlayer
	var idle: Animation = player.get_animation("idle") if player != null and player.has_animation("idle") else null
	var out: Transform3D = Transform3D.IDENTITY
	var bone: int = skeleton.find_bone(bone_name)
	while bone >= 0:
		var local: Transform3D = skeleton.get_bone_rest(bone)
		if idle != null:
			for t: int in idle.get_track_count():
				if idle.track_get_path(t).get_concatenated_subnames() != skeleton.get_bone_name(bone):
					continue
				if idle.track_get_type(t) == Animation.TYPE_ROTATION_3D:
					local.basis = Basis(idle.rotation_track_interpolate(t, 0.0))
				elif idle.track_get_type(t) == Animation.TYPE_POSITION_3D:
					local.origin = idle.position_track_interpolate(t, 0.0)
		out = local * out
		bone = skeleton.get_bone_parent(bone)
	var node: Node3D = skeleton
	while node != null and node != hero:
		out = node.transform * out
		node = node.get_parent() as Node3D
	return out
