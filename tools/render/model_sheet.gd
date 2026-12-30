extends SceneTree
## Portrait sheets of models as Godot shows them, with their triangle counts. Needs a window and Forward+:
##   Godot --path . --always-on-top --script res://tools/render/model_sheet.gd [-- --sheet=minerals]
## creatures -> docs/creatures/godot_sheet.png; minerals, plants, items, stations, weapons, armor, treasure, elites -> docs/wildwood/wildwood_<sheet>.png
## (there the last picture shows them among the older kit, next to the hero)

const FOLIAGE: Shader = preload("res://assets/shaders/world/foliage_static.gdshader")
const MODELS: String = "res://assets/source_models/"
## id -> [label, camera yaw, camera pitch]
const CREATURES: Dictionary = {
	"deer": ["Deer", 40.0, 12.0], "wild_boar": ["Wild Boar", 40.0, 12.0], "wolf": ["Wolf", 40.0, 12.0], "rabbit": ["Rabbit", 40.0, 12.0],
	"bear": ["Bear", 40.0, 12.0], "forest_goblin": ["Forest Goblin", 30.0, 9.0], "goblin_mage": ["Goblin Mage", 30.0, 9.0], "forest_skeleton": ["Forest Skeleton", 22.0, 8.0],
	"giant_spider": ["Giant Spider", 30.0, 24.0], "corrupted_treant": ["Corrupted Treant", 18.0, 7.0], "forest_slime": ["Forest Slime", 14.0, 16.0],
	"forest_bandit": ["Forest Bandit", 26.0, 8.0],
}
const MINERALS: Dictionary = {
	"ore_stone": ["Stone", 25.0, 24.0], "ore_flint": ["Flint", 25.0, 24.0], "ore_coal": ["Coal", 25.0, 24.0], "ore_copper": ["Copper Ore", 25.0, 24.0],
	"ore_iron": ["Iron Ore", 25.0, 24.0], "ore_crystal": ["Crystal Shard", 25.0, 20.0], "ore_ancient": ["Ancient Stone", 25.0, 14.0],
}
const PLANTS: Dictionary = {
	"greenleaf": ["Greenleaf", 20.0, 28.0], "bloodroot": ["Bloodroot", 20.0, 22.0], "moonflower": ["Moonflower", 20.0, 18.0], "glowcap": ["Glowcap Mushroom", 20.0, 12.0],
	"sunpetal": ["Sunpetal", 20.0, 18.0], "thornweed": ["Thornweed", 20.0, 16.0], "frost_fern": ["Frost Fern", 20.0, 24.0], "wild_berry": ["Wild Berry", 20.0, 20.0],
	"white_blossom": ["White Blossom", 20.0, 16.0], "nightshade": ["Nightshade", 20.0, 14.0], "spirit_bloom": ["Spirit Bloom", 20.0, 20.0], "ancient_flower": ["Ancient Flower", 0.0, 20.0],
	"fiber_bush": ["Fibre Tussock", 20.0, 16.0], "dry_bush": ["Dry Tussock", 20.0, 16.0],
}
## The main story's Chapter I: proposals (whole model names).
const STORY_CH1: Dictionary = {
	"story_banner_01": ["A: Oak and Sword", 25.0, 18.0], "story_banner_02": ["B: Broken Ring and Tower", 25.0, 18.0], "story_banner_03": ["C: Antlers and Blade", 25.0, 18.0],
	"story_wartotem_01": ["A: Hide Drum Totem", 30.0, 14.0], "story_wartotem_02": ["B: Skull Cairn", 30.0, 14.0], "story_wartotem_03": ["C: Antler Frame", 30.0, 14.0],
	"story_burnt_01": ["Burnt Haystack", 35.0, 28.0], "story_burnt_02": ["Burnt Fence", 35.0, 28.0], "story_burnt_03": ["Burnt Cart", 35.0, 28.0],
}
## Chapter II.
const STORY_CH2: Dictionary = {
	"story_oathstone_01": ["Oath Stone", 25.0, 14.0], "story_oathstone_02": ["Oath Stone, leaning", 25.0, 14.0], "story_oathstone_03": ["Oath Stone, split", 25.0, 14.0],
	"story_page_01": ["Page on a Block", 25.0, 40.0], "story_page_02": ["Open Book", 25.0, 40.0], "story_scroll_01": ["The Oath", 25.0, 34.0],
}
## The gables of every wall material and the half pieces for the 1.5 m grid (whole model names).
const BUILD_HALF: Dictionary = {
	"build_gable_wattle_01": ["Wattle Gable", 30.0, 14.0], "build_gable_wattle_02": ["Wattle Peak Gable", 30.0, 14.0], "build_gable_wattle_03": ["Half Wattle Gable", 30.0, 14.0],
	"build_gable_field_01": ["Fieldstone Gable", 30.0, 14.0], "build_gable_field_02": ["Fieldstone Peak Gable", 30.0, 14.0], "build_gable_field_03": ["Half Fieldstone Gable", 30.0, 14.0],
	"build_gable_boards_01": ["Board Gable", 30.0, 14.0], "build_gable_boards_02": ["Board Peak Gable", 30.0, 14.0], "build_gable_boards_03": ["Half Board Gable", 30.0, 14.0],
	"build_gable_dark_01": ["Blackstone Gable", 30.0, 14.0], "build_gable_dark_02": ["Blackstone Peak Gable", 30.0, 14.0], "build_gable_dark_03": ["Half Blackstone Gable", 30.0, 14.0],
	"build_gable_willow_01": ["Willow Gable", 30.0, 14.0], "build_gable_willow_02": ["Willow Peak Gable", 30.0, 14.0], "build_gable_willow_03": ["Half Willow Gable", 30.0, 14.0],
	"build_halfgable_log_01": ["Half Log Gable", 30.0, 14.0], "build_halfgable_stone_01": ["Half Stone Gable", 30.0, 14.0], "build_halfgable_timber_01": ["Half Timbered Gable", 30.0, 14.0],
	"build_halffloor_01": ["Half Plank Floor", 30.0, 40.0], "build_halffloor_02": ["Half Flagstone Floor", 30.0, 40.0], "build_halffloor_03": ["Half Cobbled Floor", 30.0, 40.0],
	"build_halfroof_thatch_01": ["Narrow Thatched Roof", 35.0, 26.0], "build_halfroof_thatch_02": ["Short Thatched Roof", 35.0, 26.0], "build_halfroof_thatch_03": ["Narrow Thatched Ridge", 35.0, 26.0],
	"build_halfroof_shingle_01": ["Narrow Shingle Roof", 35.0, 26.0], "build_halfroof_shingle_02": ["Short Shingle Roof", 35.0, 26.0], "build_halfroof_shingle_03": ["Narrow Shingle Ridge", 35.0, 26.0],
	"build_halfroof_slate_01": ["Narrow Slate Roof", 35.0, 26.0], "build_halfroof_slate_02": ["Short Slate Roof", 35.0, 26.0], "build_halfroof_slate_03": ["Narrow Slate Ridge", 35.0, 26.0],
	"build_halfroof_turf_01": ["Narrow Turf Roof", 35.0, 26.0], "build_halfroof_turf_02": ["Short Turf Roof", 35.0, 26.0], "build_halfroof_turf_03": ["Narrow Turf Ridge", 35.0, 26.0],
	"build_halfroof_boards_01": ["Narrow Board Roof", 35.0, 26.0], "build_halfroof_boards_02": ["Short Board Roof", 35.0, 26.0], "build_halfroof_boards_03": ["Narrow Board Ridge", 35.0, 26.0],
}
const ITEMS: Dictionary = {
	"wood": ["Wood", 28.0, 28.0],
	"wooden_log": ["Wooden Log", 28.0, 28.0],
	"branch": ["Branch", 10.0, 50.0],
	"bark": ["Bark", 25.0, 38.0],
	"resin": ["Resin", 28.0, 28.0],
	"plant_fiber": ["Plant Fiber", 20.0, 45.0],
	"dry_grass": ["Dry Grass", 20.0, 38.0],
	"pine_cone": ["Pine Cone", 28.0, 28.0],
	"stone": ["Stone", 28.0, 28.0],
	"flint": ["Flint", 28.0, 28.0],
	"coal": ["Coal", 28.0, 28.0],
	"copper_ore": ["Copper Ore", 28.0, 28.0],
	"iron_ore": ["Iron Ore", 28.0, 28.0],
	"crystal_shard": ["Crystal Shard", 28.0, 28.0],
	"ancient_stone": ["Ancient Stone", 25.0, 18.0],
	"raw_meat": ["Raw Meat", 25.0, 52.0],
	"animal_hide": ["Animal Hide", 28.0, 28.0],
	"small_hide": ["Small Hide", 25.0, 50.0],
	"wolf_pelt": ["Wolf Pelt", 25.0, 50.0],
	"bear_hide": ["Bear Hide", 25.0, 46.0],
	"animal_bone": ["Animal Bone", 15.0, 48.0],
	"feather": ["Feather", 20.0, 58.0],
	"spider_silk": ["Spider Silk", 28.0, 28.0],
	"venom_sac": ["Venom Sac", 28.0, 28.0],
	"monster_essence": ["Monster Essence", 20.0, 12.0],
	"ancient_fragment": ["Ancient Fragment", 0.0, 60.0],
	"slime_gel": ["Slime Gel", 28.0, 28.0],
	"ancient_bark": ["Ancient Bark", 20.0, 42.0],
	"treant_core": ["Treant Core", 20.0, 16.0],
	"guardian_core": ["Guardian Core", 20.0, 14.0],
}
const STATIONS: Dictionary = {
	"workbench": ["Workbench", 24.0, 20.0], "campfire": ["Campfire", 20.0, 22.0], "furnace": ["Furnace", 22.0, 16.0], "tanning_rack": ["Tanning Rack", 22.0, 10.0],
	"alchemy_table": ["Alchemy Table", 18.0, 18.0], "enchanting_table": ["Enchanting Table", 10.0, 24.0], "cooking_station": ["Cooking Station", 20.0, 18.0],
	"weapon_station": ["Weapon Station", 22.0, 16.0], "armor_station": ["Armor Station", 20.0, 14.0], "arcane_station": ["Arcane Station", 16.0, 20.0],
	"builder_bench": ["Builder's Bench", 24.0, 18.0],
}
## The elite enemies (chapter 9.3), then each next to its common relative.
const ELITES: Dictionary = {
	"alpha_wolf": ["Alpha Wolf", 40.0, 12.0], "giant_bear": ["Giant Bear", 40.0, 12.0], "goblin_shaman": ["Goblin Shaman", 25.0, 9.0], "ancient_guardian": ["Ancient Guardian", 22.0, 8.0],
	"blighted_treant": ["Blighted Treant", 22.0, 8.0], "elder_treant": ["Elder Treant", 22.0, 8.0], "bandit_captain": ["Garrick Vane", 26.0, 8.0],
}
## Shown closed and open; the lid turns on its hinge.
const CHESTS: Dictionary = {
	"wooden_chest": ["Wooden Chest", 24.0, 20.0], "bandit_chest": ["Bandit Chest", 24.0, 20.0], "ancient_chest": ["Ancient Chest", 24.0, 20.0], "boss_chest": ["Boss Chest", 24.0, 20.0],
	"wardens_chest": ["Wardens' Chest", 24.0, 14.0],
	"farm_chest": ["Farmer's Chest", 24.0, 20.0], "hexed_chest": ["Hexed Chest", 24.0, 20.0], "witch_chest": ["Witch's Chest", 24.0, 20.0], "kirk_chest": ["Kirk Chest", 24.0, 20.0], "reeve_chest": ["The Reeve's Tithe", 24.0, 20.0],
}
const LID_OPEN: float = -105.0
const FINDS: Dictionary = {
	"ring_of_vitality": ["Ring of Vitality", 28.0, 14.0], "hunters_pendant": ["Hunter's Pendant", 0.0, 62.0], "forest_amulet": ["Forest Amulet", 0.0, 60.0], "ancient_ring": ["Ancient Ring", 28.0, 14.0],
	"goblins_lucky_coin": ["Goblin's Lucky Coin", 0.0, 62.0], "guardians_heart": ["Guardian's Heart", 15.0, 12.0], "explorers_map": ["Explorer's Map", 12.0, 50.0],
}
const MATERIALS: Dictionary = {
	"oath_bram": ["Keeper's Oath", 0.0, 66.0], "oath_joan": ["Builder's Oath", 0.0, 66.0], "oath_edric": ["Trapper's Oath", 0.0, 66.0], "oath_tor": ["Smith's Oath", 0.0, 66.0], "oath_maud": ["Farmer's Oath", 0.0, 66.0], "oath_grimble": ["Goblin's Oath", 0.0, 66.0],
	"oath_aldous": ["Captain's Oath", 0.0, 66.0], "oath_wren": ["Herbalist's Oath", 0.0, 66.0], "oath_ingrith": ["Rune-reader's Oath", 0.0, 66.0], "oath_cuthbert": ["Monk's Oath", 0.0, 66.0], "oath_rook": ["Deserter's Oath", 0.0, 66.0],
	"leather": ["Leather", 24.0, 28.0], "copper_ingot": ["Copper Ingot", 24.0, 30.0], "iron_ingot": ["Iron Ingot", 24.0, 30.0], "wood_plank": ["Wood Plank", 28.0, 28.0], "monster_glue": ["Monster Glue", 15.0, 22.0],
	"hardwood": ["Hardwood", 28.0, 24.0], "mooncap": ["Mooncap", 10.0, 12.0], "forest_bloom": ["Forest Bloom", 0.0, 44.0], "primal_essence": ["Primal Essence", 15.0, 10.0], "enchanting_stone": ["Enchanting Stone", 12.0, 30.0],
	"forest_heart": ["Forest Heart", 10.0, 12.0], "guardian_seed": ["Guardian Seed", 8.0, 8.0], "forest_guardian_trophy": ["Forest Guardian Trophy", 12.0, 4.0],
}
## Raw things of the Gloamfields.
const GLOAM: Dictionary = {
	"bog_iron": ["Bog Iron", 24.0, 28.0], "lead_ore": ["Lead Ore", 24.0, 28.0], "slate": ["Slate", 24.0, 38.0], "chalk": ["Chalk", 24.0, 28.0], "rock_salt": ["Rock Salt", 24.0, 28.0],
	"clay": ["Clay", 24.0, 28.0], "jet": ["Jet", 24.0, 28.0], "peat": ["Peat", 24.0, 28.0], "brick": ["Brick", 24.0, 28.0], "bog_iron_ingot": ["Bog Iron Ingot", 24.0, 28.0],
	"lead_ingot": ["Lead Ingot", 24.0, 28.0], "yew_wood": ["Yew Wood", 24.0, 28.0], "hawthorn_wood": ["Hawthorn Wood", 24.0, 28.0], "apple_wood": ["Apple Wood", 24.0, 28.0], "henbane": ["Henbane", 24.0, 28.0],
	"wormwood": ["Wormwood", 24.0, 28.0], "yarrow": ["Yarrow", 24.0, 28.0], "nettle": ["Nettle", 24.0, 28.0], "comfrey": ["Comfrey", 24.0, 28.0], "mandrake_root": ["Mandrake Root", 24.0, 28.0],
	"wild_garlic": ["Wild Garlic", 24.0, 28.0], "ghost_pipe": ["Ghost Pipe", 24.0, 28.0], "bluewort": ["Bluewort", 24.0, 28.0], "flax": ["Flax", 20.0, 45.0], "hemp": ["Hemp", 20.0, 45.0],
	"burlap": ["Burlap", 24.0, 28.0], "barley": ["Barley", 20.0, 45.0], "hops": ["Hops", 24.0, 28.0], "pumpkin": ["Pumpkin", 24.0, 28.0], "cabbage": ["Cabbage", 24.0, 28.0],
	"turnip": ["Turnip", 24.0, 28.0], "crab_apple": ["Crab Apple", 24.0, 28.0], "deer_hide": ["Fallow Hide", 24.0, 28.0], "fallow_antler": ["Fallow Antler", 24.0, 28.0], "hog_hide": ["Hog Hide", 24.0, 28.0],
	"hound_pelt": ["Hound Pelt", 24.0, 28.0], "bull_horn": ["Bull Horn", 24.0, 28.0], "wool": ["Matted Wool", 24.0, 28.0], "tallow": ["Tallow", 24.0, 28.0], "raven_feather": ["Raven Feather", 10.0, 50.0],
	"hexed_sack": ["Hexed Sack", 24.0, 28.0], "straw_heart": ["Straw Heart", 24.0, 28.0], "witch_hair_charm": ["Witch-hair Charm", 24.0, 28.0], "last_sheaf": ["The Last Sheaf", 24.0, 28.0],
}
## Potions, meals and what else is made by hand.
const PROVISIONS: Dictionary = {
	"water": ["Water", 20.0, 16.0], "minor_health_potion": ["Minor Health Potion", 20.0, 16.0], "health_potion": ["Health Potion", 20.0, 16.0], "ancient_elixir": ["Ancient Elixir", 20.0, 14.0],
	"spirit_essence": ["Spirit Essence", 20.0, 14.0], "healing_bandage": ["Healing Bandage", 30.0, 26.0], "roasted_meat": ["Roasted Meat", 10.0, 34.0], "berry_snack": ["Berry Snack", 20.0, 34.0],
	"mushroom_soup": ["Mushroom Soup", 10.0, 38.0], "herb_stew": ["Herb Stew", -10.0, 36.0], "bear_claw": ["Bear Claw", 0.0, 62.0],
}
## id -> [label, yaw, pitch, roll]: shown floating, the flat side to the camera
const WEAPONS: Dictionary = {
	"wooden_sword": ["Wooden Sword", 12.0, 6.0, -52.0], "stone_sword": ["Stone Sword", 12.0, 6.0, -52.0], "copper_sword": ["Copper Sword", 12.0, 6.0, -52.0],
	"iron_sword": ["Iron Sword", 12.0, 6.0, -52.0], "forestblade": ["Forestblade", 12.0, 6.0, -52.0], "copper_dagger": ["Copper Dagger", 12.0, 6.0, -52.0],
	"iron_dagger": ["Iron Dagger", 12.0, 6.0, -52.0], "bone_dagger": ["Bone Dagger", 12.0, 6.0, -52.0], "bear_claw_dagger": ["Bear Claw Dagger", 12.0, 6.0, -52.0],
	"bone_spear": ["Bone Spear", 12.0, 6.0, -52.0], "wooden_bow": ["Wooden Bow", 12.0, 6.0, -42.0], "hunter_bow": ["Hunter Bow", 12.0, 6.0, -42.0],
	"wooden_staff": ["Wooden Staff", 12.0, 6.0, -52.0], "forest_staff": ["Forest Staff", 12.0, 6.0, -52.0], "shaman_wand": ["Shaman Wand", 12.0, 6.0, -30.0],
	"wooden_arrow": ["Wooden Arrow", 12.0, 6.0, -52.0], "stone_arrow": ["Stone Arrow", 12.0, 6.0, -52.0], "iron_arrow": ["Iron Arrow", 12.0, 6.0, -52.0],
	"poison_arrow": ["Poison Arrow", 12.0, 6.0, -52.0], "wooden_shield": ["Wooden Shield", 14.0, 6.0], "reinforced_shield": ["Reinforced Shield", 14.0, 6.0], "iron_shield": ["Iron Shield", 14.0, 6.0],
	"wooden_club": ["Wooden Club", 12.0, 6.0, -52.0], "reinforced_club": ["Reinforced Club", 12.0, 6.0, -52.0], "bonecrusher": ["Bonecrusher", 12.0, 6.0, -52.0], "guardian_maul": ["Guardian Maul", 12.0, 6.0, -52.0],
	"forged_copper_sword": ["Forged Copper Sword", 12.0, 6.0, -52.0], "ironbark_sword": ["Ironbark Sword", 12.0, 6.0, -52.0], "guardian_blade": ["Guardian Blade", 12.0, 6.0, -52.0],
	"forged_copper_dagger": ["Forged Copper Dagger", 12.0, 6.0, -52.0], "ironbark_dagger": ["Ironbark Dagger", 12.0, 6.0, -52.0], "guardian_fang": ["Guardian Fang", 12.0, 6.0, -52.0],
	"hunting_bow": ["Hunting Bow", 12.0, 6.0, -42.0], "reinforced_bow": ["Reinforced Bow", 12.0, 6.0, -42.0], "stalker_bow": ["Stalker Bow", 12.0, 6.0, -42.0], "forestheart_bow": ["Forestheart Bow", 12.0, 6.0, -42.0],
	"runed_staff": ["Runed Staff", 12.0, 6.0, -52.0], "ancient_staff": ["Ancient Staff", 12.0, 6.0, -52.0], "forestheart_staff": ["Forestheart Staff", 12.0, 6.0, -52.0],
	"wooden_wand": ["Wooden Wand", 12.0, 6.0, -42.0], "reinforced_wand": ["Reinforced Wand", 12.0, 6.0, -42.0], "wildwood_wand": ["Wildwood Wand", 12.0, 6.0, -42.0], "forestheart_wand": ["Forestheart Wand", 12.0, 6.0, -42.0],
	"bone_shield": ["Bone Shield", 14.0, 6.0], "reinforced_bone_shield": ["Reinforced Bone Shield", 14.0, 6.0], "ironwood_shield": ["Ironwood Shield", 14.0, 6.0], "guardian_shield": ["Guardian Shield", 14.0, 6.0],
}
## Last word of an armour piece -> yaw, pitch.
const ARMOR_VIEW: Dictionary = {
	"helm": [-28.0, 6.0], "hood": [-28.0, 4.0], "chestplate": [-22.0, 6.0], "tunic": [-22.0, 6.0], "robe": [-22.0, 6.0], "pants": [-22.0, 6.0], "boots": [-35.0, 12.0], "gloves": [62.0, 4.0],
}
## id -> [label, yaw, pitch]
static var ARMOR: Dictionary = _armor()
## set -> [label, pieces, held in the group picture]: the rare ones; all tiers side by side: gear_tiers.gd
const ARMOR_SETS: Dictionary = {
	"guardian_iron": ["Guardian Iron", ["guardian_iron_helm", "guardian_iron_chestplate", "guardian_iron_pants", "guardian_iron_boots", "guardian_iron_gloves"], ["ironbark_sword", "ironwood_shield"]],
	"shadow_scout": ["Shadow Scout", ["shadow_scout_hood", "shadow_scout_tunic", "shadow_scout_pants", "shadow_scout_boots", "shadow_scout_gloves"], ["stalker_bow"]],
	"ancient_druid": ["Ancient Druid", ["ancient_druid_hood", "ancient_druid_robe", "ancient_druid_pants", "ancient_druid_boots", "ancient_druid_gloves"], ["ancient_staff"]],
}
const HERO: String = "res://assets/source_models/hero/wanderer.gltf"
## What already stands in the forest, for the group picture.
const NEIGHBOURS: Dictionary = {
	"minerals": ["boulder_01", "boulder_05", "rock_cluster_03", "fern_01", "grass_02", "stones_02"],
	"items": [],
	"stations": [],
	"weapons": [],
	"plants": ["bush_03", "fern_01", "fern_04", "grass_tall_02", "mossy_stone_02", "flowers_01", "mushrooms_03", "stump_01"],
}
const GROUP_HEIGHT: int = 1100


## Pixels of error the automatic LOD may make (--lod=0 = always the full model).
var lod: float = 1.0
var cell: Vector2i = Vector2i(720, 680)
var columns: int = 4
var sheet_name: String = "creatures"
var models: Dictionary = CREATURES
var out: String = "res://docs/creatures/godot_sheet.png"
var only: PackedStringArray = []


func _init() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--lod="):
			lod = a.substr(6).to_float()
		if a.begins_with("--sheet="):
			sheet_name = a.trim_prefix("--sheet=")
		if a.begins_with("--only="):
			only = a.trim_prefix("--only=").split(",")
		if a.begins_with("--out="):
			out = a.trim_prefix("--out=")
	var asked: String = out
	if sheet_name == "npcs":  # the quest givers, standing as they wait for the player
		models = {}
		for id: String in NpcDefinition.load_all():
			var n: NpcDefinition = NpcDefinition.by_id(id)
			if n.model.begins_with("npc_") and not n.ghost:
				models[n.model] = [n.display_name, 18.0, 6.0]
		out = "res://docs/quests/npc_sheet.jpg" if asked.begins_with("res://") else asked
		cell = Vector2i(520, 760)
		columns = 6
		_run.call_deferred()
		return
	if sheet_name != "creatures":
		models = ({"minerals": MINERALS, "plants": PLANTS, "items": ITEMS, "stations": STATIONS, "weapons": WEAPONS, "armor": ARMOR, "elites": ELITES, "build_half": BUILD_HALF, "story_ch1": STORY_CH1, "story_ch2": STORY_CH2, "treasure": CHESTS.merged(FINDS).merged(MATERIALS)}[sheet_name] as Dictionary).duplicate()
		out = "res://docs/wildwood/wildwood_%s.png" % sheet_name if asked.begins_with("res://") else asked
	if sheet_name == "items":
		cell = Vector2i(480, 450)
		columns = 6
	if sheet_name == "story_ch1":
		cell = Vector2i(560, 620)
		columns = 3
	if sheet_name == "build_half":
		cell = Vector2i(420, 380)
		columns = 6
	if sheet_name == "weapons":
		cell = Vector2i(480, 480)
		columns = 6
	if sheet_name == "armor":
		_dressed.call_deferred()
		return
	if sheet_name == "elites":
		_elites.call_deferred()
		return
	if sheet_name == "treasure":
		_treasury.call_deferred()
		return
	_run.call_deferred()


func _run() -> void:
	if not only.is_empty():
		for id: String in models.keys():
			if not only.has(id):
				models.erase(id)
		columns = mini(columns, models.size())
	var rows: int = ceili(models.size() / float(columns))
	var group: bool = NEIGHBOURS.has(sheet_name) and only.is_empty()
	var sheet: Image = Image.create(cell.x * columns, cell.y * rows + (GROUP_HEIGHT if group else 0), false, Image.FORMAT_RGB8)
	sheet.fill(Color("#0c0f11"))
	var i: int = 0
	for id: String in models:
		var image: Image = await _portrait(id)
		image.convert(Image.FORMAT_RGB8)
		var row: int = floori(i / float(columns))
		var missing: int = maxi((row + 1) * columns - models.size(), 0)
		var x: int = (i % columns) * cell.x + floori(missing * cell.x * 0.5)
		sheet.blit_rect(image, Rect2i(Vector2i.ZERO, cell - Vector2i(4, 4)), Vector2i(x + 2, row * cell.y + 2))
		i += 1
	if group:
		var image: Image = await _group(Vector2i(cell.x * columns, GROUP_HEIGHT))
		image.convert(Image.FORMAT_RGB8)
		sheet.blit_rect(image, Rect2i(Vector2i.ZERO, image.get_size()), Vector2i(0, rows * cell.y))
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(out.get_base_dir()))
	if out.ends_with(".jpg"):
		sheet.save_jpg(ProjectSettings.globalize_path(out), 0.85)
	else:
		sheet.save_png(ProjectSettings.globalize_path(out))
	print("Sheet: ", out)
	quit()


static func _armor() -> Dictionary:
	var out: Dictionary = {}
	for id: String in HeroOutfit.PIECES:
		out[id] = [id.capitalize()] + (ARMOR_VIEW[id.get_slice("_", id.get_slice_count("_") - 1)] as Array)
	return out


func _model(id: String) -> Node3D:
	if ARMOR.has(id):  # one piece of a set
		var all: Node3D = (load("res://assets/source_models/armor/%s.gltf" % HeroOutfit.PIECES[id]) as PackedScene).instantiate()
		for node: Node in all.find_children("*", "MeshInstance3D", true, false):
			if node.name != id:
				node.get_parent().remove_child(node)
				node.free()
		return all
	var path: String = MODELS + ("npcs/%s.gltf" % id if id.begins_with("npc_") else "creatures/%s.gltf" % id if CREATURES.has(id) or ELITES.has(id) else "items/%s.gltf" % id if ITEMS.has(id) or FINDS.has(id) or MATERIALS.has(id) or GLOAM.has(id) or PROVISIONS.has(id) else "chests/%s.gltf" % id if CHESTS.has(id) else "stations/%s.gltf" % id if STATIONS.has(id) else "weapons/%s.gltf" % id if WEAPONS.has(id) else "wildwood/%s.gltf" % (id + "_01" if models.has(id) and not BUILD_HALF.has(id) and not STORY_CH1.has(id) and not STORY_CH2.has(id) else id))
	var model: Node3D = (load(path) as PackedScene).instantiate()
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mi: MeshInstance3D = node as MeshInstance3D
		for i: int in mi.mesh.get_surface_count():
			var src: BaseMaterial3D = mi.mesh.surface_get_material(i) as BaseMaterial3D
			if src and src.resource_name.contains("foliage"):  # leaves as the forest draws them
				var mat: ShaderMaterial = ShaderMaterial.new()
				mat.shader = FOLIAGE
				mat.set_shader_parameter("albedo_tex", src.albedo_texture)
				mi.set_surface_override_material(i, mat)
	return model


## Everything on the sheet in one place, the older kit and the hero around it.
func _group(size: Vector2i) -> Image:
	var vp: SubViewport = SubViewport.new()
	vp.size = size
	vp.msaa_3d = Viewport.MSAA_4X
	vp.own_world_3d = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var minerals: bool = sheet_name == "minerals"
	if sheet_name == "items":
		return await _ground_shot(vp)
	if sheet_name == "stations":
		return await _camp_shot(vp)
	if sheet_name == "weapons":
		return await _armed_shot(vp)
	var step: float = 2.7 if minerals else 1.05
	var per_row: int = ceili(models.size() / 2.0)
	var i: int = 0
	for id: String in models:
		var m: Node3D = _model(id)
		vp.add_child(m)
		m.position = Vector3((i % per_row - (per_row - 1) * 0.5 + (0.4 if i >= per_row else 0.0)) * step, 0, step * (0.9 if i >= per_row else -0.2))
		i += 1
	i = 0
	for id: String in NEIGHBOURS[sheet_name]:
		var m: Node3D = _model(id)
		vp.add_child(m)
		var count: int = (NEIGHBOURS[sheet_name] as Array).size()
		m.position = Vector3((i - (count - 1) * 0.5) * step * per_row / count * 1.15, 0, step * -1.5 - (i % 2) * 0.5)
		i += 1
	var hero: Node3D = (load("res://assets/source_models/hero/wanderer.gltf") as PackedScene).instantiate()
	vp.add_child(hero)
	hero.position = Vector3(-step * (per_row * 0.5 + 0.35), 0, 0)
	_light(vp, 4.0 if minerals else 2.2, Vector3.ZERO)
	var cam: Camera3D = Camera3D.new()
	cam.fov = 27.0
	vp.add_child(cam)
	cam.make_current()
	var far: float = 11.5 if minerals else 6.6
	cam.look_at_from_position(Vector3(-0.2, far * 0.55, far), Vector3(-0.3, 0.35, -0.2))
	for f: int in 8:
		await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = vp.get_texture().get_image()
	vp.queue_free()
	return image


## All items lying on the forest floor at true size, the hero and some of the kit behind them.
func _ground_shot(vp: SubViewport) -> Image:
	var i: int = 0
	var row: Array[Node3D] = []
	for id: String in models:
		var m: Node3D = _model(id)
		vp.add_child(m)
		var box: AABB = (m.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh.get_aabb()
		if i % 10 == 0:
			_spread(row)
			row.clear()
		m.position = Vector3(box.size.x, box.get_center().x, floori(i / 10.0) * 0.95 - 0.5)
		row.append(m)
		i += 1
	_spread(row)
	var around: Dictionary = {"stump_01": Vector3(-1.2, 0, -2.0), "fern_01": Vector3(0.9, 0, -1.9), "mossy_stone_02": Vector3(2.6, 0, -1.8), "bush_03": Vector3(4.3, 0, -2.2)}
	for id: String in around:
		var m: Node3D = _model(id)
		vp.add_child(m)
		m.position = around[id]
	var hero: Node3D = (load("res://assets/source_models/hero/wanderer.gltf") as PackedScene).instantiate()
	vp.add_child(hero)
	hero.position = Vector3(-3.4, 0, -1.5)
	_light(vp, 2.2, Vector3.ZERO)
	var cam: Camera3D = Camera3D.new()
	cam.fov = 27.0
	vp.add_child(cam)
	cam.make_current()
	cam.look_at_from_position(Vector3(0, 4.2, 6.5), Vector3(0, 0.28, -0.45))
	for f: int in 8:
		await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = vp.get_texture().get_image()
	vp.queue_free()
	return image


## The stations as a craftsman's camp: two rows, the hero between them, forest behind.
func _camp_shot(vp: SubViewport) -> Image:
	var places: Dictionary = {
		"tanning_rack": [Vector3(-4.6, 0, -1.6), 18.0], "workbench": [Vector3(-1.75, 0, -1.9), 6.0], "cooking_station": [Vector3(1.4, 0, -1.9), -4.0], "furnace": [Vector3(4.4, 0, -1.6), -14.0],
		"alchemy_table": [Vector3(-3.6, 0, 1.1), 22.0], "enchanting_table": [Vector3(-1.2, 0, 1.0), 8.0], "campfire": [Vector3(1.5, 0, 1.2), 0.0],
		"weapon_station": [Vector3(-7.4, 0, -0.6), 30.0], "arcane_station": [Vector3(6.6, 0, 0.9), -22.0], "armor_station": [Vector3(7.4, 0, -2.2), -24.0],
		"bush_03": [Vector3(-8.6, 0, -3.8), 0.0], "fern_01": [Vector3(-3.1, 0, -3.3), 0.0], "stump_01": [Vector3(-0.2, 0, -3.6), 0.0], "boulder_01": [Vector3(9.4, 0, -5.0), 0.0], "fern_04": [Vector3(2.9, 0, -3.4), 0.0],
	}
	for id: String in places:
		var m: Node3D = _model(id)
		vp.add_child(m)
		m.position = places[id][0]
		m.rotation_degrees.y = places[id][1]
	var hero: Node3D = (load("res://assets/source_models/hero/wanderer.gltf") as PackedScene).instantiate()
	vp.add_child(hero)
	hero.position = Vector3(0.15, 0, -0.35)
	_light(vp, 4.5, Vector3.ZERO)
	var cam: Camera3D = Camera3D.new()
	cam.fov = 27.0
	vp.add_child(cam)
	cam.make_current()
	cam.look_at_from_position(Vector3(0, 5.6, 14.2), Vector3(0, 0.55, -0.4))
	for f: int in 8:
		await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = vp.get_texture().get_image()
	vp.queue_free()
	return image


## How a weapon lies in its portrait: on the diagonal, the flat side to the camera.
func turned(id: String) -> Basis:
	if not WEAPONS.has(id) or (WEAPONS[id] as Array).size() < 4:
		return Basis.IDENTITY
	return Basis(Vector3.BACK, deg_to_rad(WEAPONS[id][3])) * Basis(Vector3.UP, PI / 2)


## The armour sheet: the hero in each set from the front, close, from behind and walking; then all three together.
func _dressed() -> void:
	var sheet: Image = Image.create(2880, 1000 * 3 + 1300, false, Image.FORMAT_RGB8)
	var row: int = 0
	for id: String in ARMOR_SETS:
		var column: int = 0
		#             animation, time, yaw, pitch, distance, target height
		for s: Array in [["idle", 0.4, -22.0, 5.0, 4.9, 1.02], ["idle", 0.4, -26.0, 3.0, 2.15, 1.52], ["idle", 0.4, 155.0, 8.0, 4.9, 1.02], ["walk", 0.16, 48.0, 7.0, 4.9, 1.02]]:
			var vp: SubViewport = _view(Vector2i(716, 996))
			var hero: Node3D = _wearing(vp, id)
			pose(hero, s[0], s[1])
			_light(vp, 1.2, Vector3.ZERO)
			var dir: Vector3 = Vector3(0, 0, 1).rotated(Vector3.RIGHT, -deg_to_rad(s[3])).rotated(Vector3.UP, deg_to_rad(s[2]))
			_aim(vp, Vector3(0, s[5], 0) + dir * s[4], Vector3(0, s[5], 0))
			if column == 0:
				_caption(vp, ARMOR_SETS[id][0], _triangles(hero, ARMOR_SETS[id][1]))
			await _paste(vp, sheet, Vector2i(column * 720 + 2, row * 1000 + 2))
			column += 1
		row += 1
	var vp: SubViewport = _view(Vector2i(2880, 1300))
	var x: float = -1.75
	for id: String in ARMOR_SETS:
		var hero: Node3D = _wearing(vp, id)
		hero.position = Vector3(x, 0, 0.35 if x == 0.0 else 0.0)
		hero.rotation_degrees.y = 14.0 * -signf(x)
		pose(hero)
		for held: String in ARMOR_SETS[id][2]:
			hold(hero, _model(held), held)
		x += 1.75
	for s: Array in [["fern_01", Vector3(-3.3, 0, -1.2)], ["stump_01", Vector3(-0.9, 0, -2.0)], ["bush_03", Vector3(3.6, 0, -1.8)], ["boulder_01", Vector3(1.2, 0, -3.6)], ["fern_04", Vector3(2.6, 0, -0.9)]]:
		var m: Node3D = _model(s[0])
		vp.add_child(m)
		m.position = s[1]
	_light(vp, 3.0, Vector3.ZERO)
	_aim(vp, Vector3(0, 1.45, 6.0), Vector3(0, 1.08, 0))
	await _paste(vp, sheet, Vector2i(0, 3000))
	sheet.save_png(ProjectSettings.globalize_path(out))
	print("Sheet: ", out)
	quit()


## Four portraits, then a line-up: hero, and every elite beside the creature it grew from.
func _elites() -> void:
	out = "res://docs/creatures/elites.png"
	var sheet: Image = Image.create(2880, 900 * 2 + 1150, false, Image.FORMAT_RGB8)
	cell = Vector2i(1440, 900)
	var i: int = 0
	for id: String in ELITES:
		var image: Image = await _portrait(id)
		image.convert(Image.FORMAT_RGB8)
		sheet.blit_rect(image, Rect2i(Vector2i.ZERO, cell - Vector2i(4, 4)), Vector2i(i % 2 * cell.x + 2, floori(i / 2.0) * cell.y + 2))
		i += 1
	var vp: SubViewport = _view(Vector2i(2880, 1150))
	#          model, x, z, yaw
	for m: Array in [["wolf", -5.75, 0.7, 40.0], ["alpha_wolf", -4.3, -0.5, 40.0], ["goblin_shaman", -1.35, 0.3, 12.0], ["forest_goblin", -0.35, 0.8, 5.0], ["ancient_guardian", 0.75, -0.5, -4.0],
		["forest_skeleton", 2.0, 0.5, -10.0], ["giant_bear", 3.9, -1.0, -38.0], ["bear", 5.5, 0.9, -38.0]]:
		var model: Node3D = _model(m[0]) if models.has(m[0]) else (load("res://assets/source_models/creatures/%s.gltf" % m[0]) as PackedScene).instantiate()
		vp.add_child(model)
		model.position = Vector3(m[1], 0, m[2])
		model.rotation_degrees.y = m[3]
	var hero: Node3D = (load(HERO) as PackedScene).instantiate()
	vp.add_child(hero)
	hero.position = Vector3(-2.35, 0, 0.2)
	hero.rotation_degrees.y = 10.0
	pose(hero)
	_light(vp, 4.2, Vector3.ZERO)
	_aim(vp, Vector3(-0.1, 2.5, 11.4), Vector3(-0.1, 1.2, 0))
	await _paste(vp, sheet, Vector2i(0, 1800))
	sheet.save_png(ProjectSettings.globalize_path(out))
	print("Sheet: ", out)
	quit()


## Chests closed, the same chests open side by side, the finds and the materials.
func _treasury() -> void:
	var sheet: Image = Image.create(2880, 640 + 1150 + 420 + 560, false, Image.FORMAT_RGB8)
	var all: Dictionary = models
	var y: int = 0
	#              models, cell
	for row: Array in [[CHESTS, Vector2i(720, 640)], [{}, Vector2i(2880, 1150)], [FINDS, Vector2i(411, 420)], [MATERIALS, Vector2i(576, 560)]]:
		cell = row[1]
		if (row[0] as Dictionary).is_empty():
			var vp: SubViewport = _view(cell)
			var i: int = 0
			for id: String in CHESTS:
				var chest: Node3D = _model(id)
				vp.add_child(chest)
				chest.position = Vector3([-2.45, -0.95, 0.75, 2.6][i], 0, 0)
				chest.rotation_degrees.y = [14.0, 6.0, -4.0, -10.0][i]
				(chest.find_child("Lid", true, false) as Node3D).rotation_degrees.x = LID_OPEN
				i += 1
			for s: Array in [["fern_01", Vector3(-3.7, 0, -1.4)], ["stump_01", Vector3(-1.7, 0, -1.9)], ["mossy_stone_02", Vector3(1.75, 0, -1.6)], ["bush_03", Vector3(0.0, 0, -2.4)], ["boulder_01", Vector3(4.1, 0, -3.4)]]:
				var m: Node3D = _model(s[0])
				vp.add_child(m)
				m.position = s[1]
			var hero: Node3D = (load(HERO) as PackedScene).instantiate()
			vp.add_child(hero)
			hero.position = Vector3(-3.55, 0, -0.3)
			hero.rotation_degrees.y = 25.0
			pose(hero)
			_light(vp, 3.4, Vector3.ZERO)
			_aim(vp, Vector3(-0.35, 2.7, 6.5), Vector3(-0.35, 0.68, -0.1))
			await _paste(vp, sheet, Vector2i(0, y))
		else:
			models = row[0]
			var x: int = 0
			for id: String in models:
				var image: Image = await _portrait(id)
				image.convert(Image.FORMAT_RGB8)
				sheet.blit_rect(image, Rect2i(Vector2i.ZERO, cell - Vector2i(4, 4)), Vector2i(x * cell.x + 2, y + 2))
				x += 1
		y += cell.y
	models = all
	sheet.save_png(ProjectSettings.globalize_path(out))
	print("Sheet: ", out)
	quit()


func _view(size: Vector2i) -> SubViewport:
	var vp: SubViewport = SubViewport.new()
	vp.size = size
	vp.msaa_3d = Viewport.MSAA_4X
	vp.own_world_3d = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	return vp


func _wearing(vp: SubViewport, set_id: String) -> Node3D:
	var hero: Node3D = (load(HERO) as PackedScene).instantiate()
	vp.add_child(hero)
	HeroOutfit.dress(hero, PackedStringArray(ARMOR_SETS[set_id][1]))
	return hero


func _triangles(hero: Node3D, pieces: Array) -> int:
	var total: int = 0
	for piece: String in pieces:
		total += floori((hero.find_child(piece, true, false) as MeshInstance3D).mesh.get_faces().size() / 3.0)
	return total


func _aim(vp: SubViewport, from: Vector3, target: Vector3) -> void:
	var cam: Camera3D = Camera3D.new()
	cam.fov = 27.0
	vp.add_child(cam)
	cam.make_current()
	cam.look_at_from_position(from, target)


func _caption(vp: SubViewport, text: String, triangles: int) -> void:
	for s: Array in [[text, 44, 890, Color("#d8ccb0")], ["%d triangles" % triangles, 24, 945, Color("#8d8776")]]:
		var label: Label = Label.new()
		label.text = s[0]
		label.add_theme_font_size_override("font_size", s[1])
		label.add_theme_color_override("font_color", s[3])
		label.add_theme_constant_override("outline_size", 8)
		label.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.6))
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		label.position = Vector2(0, s[2])
		label.size = Vector2(vp.size.x, 50)
		vp.add_child(label)


func _paste(vp: SubViewport, sheet: Image, at: Vector2i) -> void:
	for f: int in 8:
		await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = vp.get_texture().get_image()
	image.convert(Image.FORMAT_RGB8)
	sheet.blit_rect(image, Rect2i(Vector2i.ZERO, image.get_size()), at)
	vp.queue_free()


## Heroes holding some of the weapons and shields, at true size.
func _armed_shot(vp: SubViewport) -> Image:
	var hands: Array[PackedStringArray] = [["stone_sword", "wooden_shield"], ["stalker_bow", ""], ["iron_sword", "iron_shield"], ["forest_staff", ""], ["bone_spear", "reinforced_shield"], ["forestblade", ""]]
	for i: int in hands.size():
		var hero: Node3D = (load("res://assets/source_models/hero/wanderer.gltf") as PackedScene).instantiate()
		vp.add_child(hero)
		hero.position = Vector3((i - (hands.size() - 1) * 0.5) * 1.3 + 0.1, 0, (i % 2) * -0.35)
		hero.rotation_degrees.y = [-18.0, 25.0, -14.0, 10.0, -12.0, 18.0][i]
		pose(hero)
		hold(hero, _model(hands[i][0]), hands[i][0])
		if hands[i][1] != "":
			hold(hero, _model(hands[i][1]), hands[i][1])
	_light(vp, 3.0, Vector3.ZERO)
	var cam: Camera3D = Camera3D.new()
	cam.fov = 29.5
	vp.add_child(cam)
	cam.make_current()
	cam.look_at_from_position(Vector3(0, 1.6, 6.3), Vector3(0, 0.98, 0))
	for f: int in 8:
		await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = vp.get_texture().get_image()
	vp.queue_free()
	return image


## Stands still in the idle pose.
func pose(hero: Node3D, anim: String = "idle", at: float = 0.4) -> void:
	var player: AnimationPlayer = hero.find_child("AnimationPlayer", true, false) as AnimationPlayer
	player.play(anim)
	player.seek(at, true)
	player.pause()


## Puts a weapon into the hero's hand as Player3D does; a shield goes on the left arm, face outwards.
func hold(hero: Node3D, model: Node3D, id: String) -> void:
	var skeleton: Skeleton3D = hero.find_child("Skeleton3D", true, false) as Skeleton3D
	var shield: bool = id.ends_with("shield")
	var bone: BoneAttachment3D = BoneAttachment3D.new()
	skeleton.add_child(bone)
	bone.bone_name = "hand.L" if shield or id.ends_with("bow") else "hand.R"
	bone.add_child(model)
	var grip: Transform3D = Transform3D(Basis.from_euler(Vector3(deg_to_rad(-90.0), 0.0, 0.0)), Vector3(0.016 if bone.bone_name == "hand.R" else -0.016, 0.09, 0.0))
	model.transform = grip
	if id.ends_with("bow") or id.ends_with("staff") or id.ends_with("spear") or shield:  # upright beside him
		var pose_: Transform3D = hero.global_transform * skeleton.transform * skeleton.get_bone_global_pose(skeleton.find_bone(bone.bone_name))
		var up: Basis = hero.global_basis * Basis(Vector3.UP, deg_to_rad(38.0 if shield else 70.0 if id.ends_with("staff") else -75.0))
		model.transform = Transform3D(pose_.basis.orthonormalized().inverse() * up, grip.origin)


## Puts a row side by side; each position holds (width, centre, z) of its model.
func _spread(row: Array[Node3D]) -> void:
	var total: float = -0.22
	for m: Node3D in row:
		total += m.position.x + 0.22
	var x: float = -total * 0.5
	for m: Node3D in row:
		var width: float = m.position.x
		m.position = Vector3(x + width * 0.5 - m.position.y, 0, m.position.z)
		x += width + 0.22


func _portrait(id: String) -> Image:
	var spec: Array = models[id]
	var vp: SubViewport = SubViewport.new()
	vp.size = cell
	vp.msaa_3d = Viewport.MSAA_4X
	vp.own_world_3d = true
	vp.mesh_lod_threshold = lod
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var model: Node3D = _model(id)
	vp.add_child(model)
	if sheet_name == "npcs":
		pose(model, "idle", 0.6)
		await process_frame
	if sheet_name == "weapons":
		model.position.y = 3.0
		if spec.size() > 3:
			model.basis = turned(id)
	var triangles: int = 0
	var points: PackedVector3Array = []
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var m: MeshInstance3D = node as MeshInstance3D
		for s: int in m.mesh.get_surface_count():
			var arrays: Array = m.mesh.surface_get_arrays(s)
			triangles += floori((arrays[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3.0)
			for p: Vector3 in (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array):
				points.append(m.global_transform * p)
	print("%s: %d triangles" % [id, triangles])
	var box: AABB = AABB(points[0], Vector3.ZERO)
	for p: Vector3 in points:
		box = box.expand(p)
	var radius: float = box.size.length() * 0.5
	_light(vp, radius, box.get_center())
	_frame(vp, points, box.get_center(), spec[1], spec[2])
	_label(vp, spec[0], Vector2(0, cell.y - 78), 30, Color("#d8ccb0"))
	_label(vp, "%s triangles" % _thousands(triangles), Vector2(0, cell.y - 40), 18, Color("#8d8672"))
	for f: int in 6:
		await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = vp.get_texture().get_image()
	vp.queue_free()
	return image


func _light(vp: SubViewport, radius: float, centre: Vector3) -> void:
	var env: Environment = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("#101417")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.62, 0.72, 0.82)
	env.ambient_light_energy = 0.35
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.ssao_enabled = true
	env.ssao_radius = radius * 0.25
	env.glow_enabled = true
	env.glow_intensity = 0.4
	env.fog_enabled = true
	env.fog_light_color = Color("#101417")
	env.fog_light_energy = 1.0
	env.fog_mode = Environment.FOG_MODE_DEPTH
	env.fog_depth_begin = radius * 5.0
	env.fog_depth_end = radius * 13.0
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = env
	vp.add_child(we)
	for l: Array in [[Vector3(-38, -42, 0), Color("#ffe2bb"), 2.1, true], [Vector3(-32, 140, 0), Color("#8fbcff"), 1.3, false], [Vector3(-12, 48, 0), Color("#cfe0ff"), 0.5, false]]:
		var sun: DirectionalLight3D = DirectionalLight3D.new()
		sun.rotation_degrees = l[0]
		sun.light_color = l[1]
		sun.light_energy = l[2]
		sun.shadow_enabled = l[3]
		sun.directional_shadow_max_distance = radius * 12.0
		vp.add_child(sun)
	var ground: MeshInstance3D = MeshInstance3D.new()
	var plane: PlaneMesh = PlaneMesh.new()
	plane.size = Vector2(80, 80)
	ground.mesh = plane
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.albedo_texture = load("res://assets/textures/ground/forest_floor.png")
	mat.albedo_color = Color(0.6, 0.6, 0.6)
	mat.uv1_scale = Vector3(32, 32, 32)
	mat.roughness = 0.95
	ground.mesh.surface_set_material(0, mat)
	ground.position = Vector3(centre.x, 0.0, centre.z)
	vp.add_child(ground)


## Camera that just fits all points.
func _frame(vp: SubViewport, points: PackedVector3Array, centre: Vector3, yaw: float, pitch: float) -> void:
	var cam: Camera3D = Camera3D.new()
	cam.fov = 27.0
	cam.near = 0.02
	vp.add_child(cam)
	cam.make_current()
	var dir: Vector3 = Vector3(0, 0, 1).rotated(Vector3.RIGHT, -deg_to_rad(pitch)).rotated(Vector3.UP, -deg_to_rad(yaw))
	var distance: float = 6.0
	var k: float = tan(deg_to_rad(cam.fov * 0.5))
	for step: int in 8:
		cam.look_at_from_position(centre + dir * distance, centre)
		var lo: Vector2 = Vector2.INF
		var hi: Vector2 = -Vector2.INF
		var inverse: Transform3D = cam.global_transform.affine_inverse()
		for p: Vector3 in points:
			var q: Vector3 = inverse * p
			var s: Vector2 = Vector2(q.x, q.y) / -q.z
			lo = lo.min(s)
			hi = hi.max(s)
		var mid: Vector2 = (lo + hi) * 0.5 * distance
		centre += cam.global_transform.basis.x * mid.x + cam.global_transform.basis.y * mid.y
		distance *= maxf((hi.x - lo.x) * 0.5 / (k * cell.x / cell.y), (hi.y - lo.y) * 0.5 / k) * (1.6 if sheet_name == "items" else 1.28)
	cam.look_at_from_position(centre + dir * distance, centre)
	cam.v_offset = -distance * k * 0.05


func _label(vp: SubViewport, text: String, pos: Vector2, size: int, color: Color) -> void:
	var label: Label = Label.new()
	label.text = text
	label.position = pos
	label.size.x = cell.x
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", color)
	vp.add_child(label)


func _thousands(n: int) -> String:
	return "%d %03d" % [floori(n / 1000.0), n % 1000] if n >= 1000 else str(n)
