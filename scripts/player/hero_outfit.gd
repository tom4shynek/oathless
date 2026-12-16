class_name HeroOutfit
## Dresses the hero's model: hangs a skinned armour piece on his skeleton and hides the clothes it replaces.
## Looks only – which item is equipped and what it does is up to the caller.

const MODELS: String = "res://assets/source_models/armor/%s.gltf"
## Item id -> the set file that holds its mesh.
const PIECES: Dictionary[String, String] = {
	"iron_helmet": "iron_guardian", "iron_chestplate": "iron_guardian", "iron_leggings": "iron_guardian", "iron_boots": "iron_guardian",
	"hunter_hood": "forest_hunter", "hunter_tunic": "forest_hunter", "hunter_pants": "forest_hunter", "hunter_boots": "forest_hunter",
	"druid_hood": "forest_druid", "druid_robe": "forest_druid", "druid_pants": "forest_druid", "druid_boots": "forest_druid",
}
const CHEST: PackedStringArray = ["Torso", "Belt", "Arms", "Cloak"]
## Last word of the item id -> meshes of the hero that it covers (headgear covers none: hair and beard stay).
const HIDES: Dictionary[String, PackedStringArray] = {
	"chestplate": CHEST, "tunic": CHEST, "robe": CHEST,
	"leggings": ["Legs"], "pants": ["Legs"], "boots": ["Boots"],
}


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
		for covered: String in HIDES.get(id.get_slice("_", 1), PackedStringArray()):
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


## Hangs the shield on the left arm, upright and face outwards when he stands (null = takes it off).
static func hold_shield(hero: Node3D, item: ItemDefinition) -> void:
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
	var model: Node3D = (load(item.model_3d) as PackedScene).instantiate()
	bone.add_child(model)
	var pose: Transform3D = _standing_pose(hero, skeleton, SHIELD_BONE)
	var up: Basis = Basis(Vector3.UP, deg_to_rad(38.0))
	model.transform = Transform3D(pose.basis.orthonormalized().inverse() * up, Vector3(-0.016, 0.09, 0.0))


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
