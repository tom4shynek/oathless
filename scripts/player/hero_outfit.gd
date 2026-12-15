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
