class_name CosmeticFinds
extends Node
## Gives the looks that are earned by felling foes: every theme has its foes, and so many of them bring its next piece
## (CosmeticDefinition: source "fell"). A boss gives the next piece at once. The falls are counted in the Wardrobe;
## the merchant's looks are bought in MerchantStall.

var wardrobe: Wardrobe
## How many looks an old journey was given when it was opened.
var caught: int = 0
var _collections: Collections


func setup(p_wardrobe: Wardrobe, bands: Array[EnemyBands3D], collections: Collections) -> void:
	wardrobe = p_wardrobe
	_collections = collections
	for b: EnemyBands3D in bands:
		b.enemy_died.connect(func(enemy: Enemy3D) -> void: on_felled(enemy.definition.id))


## A creature fell: counted, and what it was the last one for is given.
func on_felled(enemy_id: String) -> void:
	var looks: Array[CosmeticDefinition] = in_turn(CosmeticDefinition.from("fell", enemy_id))
	if looks.is_empty():
		return
	wardrobe.felled[enemy_id] = wardrobe.felled.get(enemy_id, 0) + 1
	_give_earned(looks)
	if looks[0].boss == enemy_id:
		for piece: CosmeticDefinition in looks:
			if wardrobe.give(piece.id):
				return


func _give_earned(looks: Array[CosmeticDefinition]) -> void:
	for piece: CosmeticDefinition in looks:
		if wardrobe.felled_for(piece) >= int(piece.number):
			wardrobe.give(piece.id)


## In the order they are given.
static func in_turn(pieces: Array[CosmeticDefinition]) -> Array[CosmeticDefinition]:
	pieces.sort_custom(func(a: CosmeticDefinition, b: CosmeticDefinition) -> bool: return a.number < b.number)
	return pieces


## A journey from before the falls were counted starts with what its Collections know, and at least with one fall for each
## look he has already. What that has earned is given without a word for each.
func catch_up() -> void:
	var before: int = wardrobe.owned.size()
	var looks: Array[CosmeticDefinition] = in_turn(CosmeticDefinition.from("fell"))
	if not wardrobe.counted:
		for piece: CosmeticDefinition in looks:
			for id: String in piece.of:
				wardrobe.felled[id] = maxi(wardrobe.felled.get(id, 0), _collections.have(id))
		for piece: CosmeticDefinition in looks:
			var his: int = CosmeticDefinition.from("fell", piece.of[0]).filter(func(c: CosmeticDefinition) -> bool: return wardrobe.has(c.id)).size()
			wardrobe.felled[piece.of[0]] = maxi(wardrobe.felled[piece.of[0]], his)
		wardrobe.counted = true
	wardrobe.quiet = true
	_give_earned(looks)
	wardrobe.quiet = false
	caught = wardrobe.owned.size() - before
