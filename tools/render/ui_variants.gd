extends RefCounted
## PROPOSALS, not in the game: other ways our windows could look, in the journal's style, on the real screen with real things:
##   Godot --path . --always-on-top --resolution 1920x1080 -- --shots=/abs/dir --only=ui_variants [--cards=character,map_B]
## Each file of ui_cards/ draws one window's variants.

const CARDS: PackedStringArray = ["character", "map", "skills", "crafting", "chest", "building", "pause", "dialogue", "cosmetics"]
const BAG: Dictionary = {
	"guardian_blade": 1, "stalker_bow": 1, "ironbark_dagger": 1, "shaman_wand": 1, "forged_copper_sword": 1, "bone_spear": 1, "guardian_shield": 1,
	"forest_guardian_helm": 1, "forest_guardian_chestplate": 1, "forest_guardian_pants": 1, "forest_guardian_boots": 1, "forest_guardian_gloves": 1,
	"shadow_scout_hood": 1, "shadow_scout_tunic": 1, "ancient_druid_robe": 1, "guardians_heart": 1, "ring_of_vitality": 1, "ancient_ring": 1, "hunters_pendant": 1,
	"iron_arrow": 48, "health_potion": 6, "minor_health_potion": 9, "roasted_meat": 7, "herb_stew": 3, "healing_bandage": 5, "wild_berry": 14,
	"wood": 64, "stone": 41, "iron_ore": 23, "iron_ingot": 12, "copper_ingot": 9, "coal": 17, "leather": 11, "hardwood": 8, "plant_fiber": 32, "wolf_pelt": 6,
	"spider_silk": 7, "crystal_shard": 4, "glowcap": 9, "spirit_bloom": 5, "mooncap": 3, "enchanting_stone": 2, "ancient_bark": 3, "resin": 10, "feather": 21, "block_timber": 40,
}


func run(s: Showcase) -> void:
	var only: PackedStringArray = CARDS
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--cards="):
			only = a.trim_prefix("--cards=").split(",")
	_prepare(s)
	for which: String in CARDS:
		if not Array(only).any(func(o: String) -> bool: return o.begins_with(which)):
			continue
		var card: RefCounted = load("res://tools/render/ui_cards/%s.gd" % which).new()
		card.s = s
		var all: Dictionary = card.variants()
		for key: String in all:
			var id: String = "%s_%s" % [which, key]
			if not (only.has(which) or only.has(id)):
				continue
			await card.shoot(id, all[key])


## Somebody who has been in the wood for a while: level 14, dressed, a full backpack.
func _prepare(s: Showcase) -> void:
	s.main.explored.reveal_all()
	var p: Player3D = s.player
	p.progression.level = 14
	p.progression.experience = 620
	p.progression.refund(46)
	for id: String in BAG:
		var item: ItemDefinition = ItemDefinition.by_id(id)
		if item == null:
			push_warning("no item " + id)
			continue
		p.inventory.add(item, BAG[id])
	for i: int in p.inventory.size():
		var stack: ItemStack = p.inventory.get_slot(i)
		if stack != null and stack.item.equipment != null and (stack.item.id.begins_with("forest_guardian") or stack.item.id in ["guardian_shield", "guardians_heart", "ring_of_vitality", "ancient_ring"]):
			p.equipment.equip_from(i)
	s.main.character_window._hold(ItemDefinition.by_id("guardian_blade"))
	for goal: String in ["unseen", "shadowstep", "cold_blood", "riposte", "keen_eye"]:
		for id: String in p.talents.way_to(goal):
			while p.talents.learn(id):
				pass
	p.health.heal(9999)
