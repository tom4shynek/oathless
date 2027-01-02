class_name GloamSiteLayouts
extends RefCounted
## The small finds of the Gloamfields, written like WildSiteLayouts: bands of the Hexed, scarecrows that wandered off,
## graves, witches' trees, lairs, what the farmers left behind. GloamSites finds each its room. Lamps and fires come from
## the models themselves (GloamLayouts.LIGHTS, FIRES).

const Y: int = GloamTerrain.CH_YARD
const T: int = GloamTerrain.CH_TRACK
const M: int = GloamTerrain.CH_MOSS
const L: int = GloamTerrain.CH_LITTER
const U: int = GloamTerrain.CH_MUD
const G: int = GloamTerrain.CH_GRAVE
const P: int = GloamTerrain.CH_PLOUGHED

const HEXED: Array = ["hexed_farmer", "hexed_farmer", "hexed_reaper"]
const MOB: Array = ["hexed_farmer", "hexed_farmer", "hexed_farmer", "hexed_reaper"]
const DEAD: Array = ["shroud_walker", "shroud_walker", "shroud_walker"]
const STRAW: Array = ["field_scarecrow", "field_scarecrow"]
const PACK: Array = ["gaunt_hound", "gaunt_hound", "gaunt_hound"]
const ROOTS: Array = ["mandrake", "mandrake", "mandrake"]
const GOURDS: Array = ["gourd_crawler", "gourd_crawler"]
const COVEN: Array = ["hedge_witch", "hedge_witch"]

const SITES: Dictionary = {
	# ---------------------------------------------------------------- camps of the Hexed
	"gl_hexed_camp": {"name": "Hexed Camp", "count": 12, "radius": 7.5, "where": ["wood", "road", "pasture"], "ground": [[Y, 0.7, 0.8], [T, 1.0, 0.6]],
		"objects": [["hexed_fire_01", 0, 0.4, 0], [["hexed_tent_01", "hexed_tent_03"], -4.4, -3.0, 46], [["hexed_tent_02", "hexed_tent_01"], 4.4, -3.2, -46], [["hexed_effigy_01", "hexed_effigy_02"], 0, -5.6, 0], ["hexed_rack_01", 6.2, 1.8, -70], ["hexed_spikes_01", -5.0, 5.0, 30], ["hexed_loot_03", -6.2, 1.2, 40]],
		"bands": [MOB, HEXED, MOB, ["hexed_miller", "hexed_farmer", "hexed_farmer"]], "chests": ["hexed_chest", "", "hexed_chest", ""], "chest_at": Vector2(2.2, -5.0)},
	"gl_hexed_watch": {"name": "Hexed Lookout", "count": 7, "radius": 6.5, "where": ["road", "wood"], "ground": [[T, 1.0, 0.7]],
		"objects": [["hexed_watch_01", -2.6, -3.4, 15], ["hexed_fire_02", 1.6, 0.8, 0], ["hexed_tent_01", 4.2, -3.0, -50], ["hexed_banner_01", -5.0, 1.0, 20], ["hexed_spikes_02", 0, 5.0, 0]],
		"bands": [HEXED, MOB], "chests": ["", "hexed_chest"], "chest_at": Vector2(1.0, -4.2)},
	"gl_hexed_altar": {"name": "Sackcloth Altar", "count": 6, "radius": 6.0, "where": ["wood", "gloam_dead", "gloam_oak"], "ground": [[U, 0.8, 0.7], [L, 1.1, 0.8]],
		"objects": [["hexed_altar_01", 0, -2.0, 0], ["hexed_effigy_02", -4.0, -1.6, 30], ["hexed_effigy_01", 4.0, -1.6, -30], ["hexed_banner_03", 0, -4.8, 0], ["witch_candles_01", -1.8, 1.4, 0], ["witch_candles_03", 1.8, 1.4, 0]],
		"bands": [["hexed_reaper", "hexed_reaper", "hedge_witch"], MOB], "chests": ["hexed_chest", ""], "chest_at": Vector2(3.4, 2.0)},
	"gl_hexed_prison": {"name": "Hexed Cages", "count": 4, "radius": 6.0, "where": ["road", "wood"], "ground": [[Y, 0.9, 0.7]],
		"objects": [["hexed_cage_02", -3.4, -2.4, 20], ["hexed_cage_01", 0, -3.6, 0], ["hexed_cage_02", 3.4, -2.4, -20], ["hexed_bones_01", 0, 0.6, 10], ["hexed_fire_02", 0, 3.4, 0]], "bands": [["hexed_miller", "hexed_reaper", "hexed_farmer"]], "chests": [""]},
	"gl_plunder_cart": {"name": "Plundered Cart", "count": 8, "radius": 4.2, "where": ["road"], "ground": [[T, 1.0, 0.7]],
		"objects": [[["lorn_wagon_01", "yard_cart_02", "lorn_wagon_02"], 0, -0.8, 14], ["yard_sacks_01", -2.8, 1.8, 20], [["yard_crates_01", "yard_barrels_02"], 2.6, 2.0, -20]], "bands": [HEXED, [], ["hexed_reaper", "hexed_reaper"], PACK], "chests": ["farm_chest", "", "", ""], "chest_at": Vector2(3.4, -0.4)},
	# ---------------------------------------------------------------- straw
	"gl_straw_ring": {"name": "Straw Moot", "count": 7, "radius": 6.0, "where": ["pasture", "wood"], "ground": [[P, 0.9, 0.6]],
		"objects": [["strawman_circle_01", 0, 0, 0], ["strawman_01", -4.4, -2.4, 50], ["strawman_07", 4.4, -2.4, -50], ["strawman_03", 0, -5.0, 0], ["patch_lantern_05", 3.2, 2.6, 0]], "bands": [["field_scarecrow", "field_scarecrow", "field_scarecrow"], STRAW], "chests": ["", "farm_chest"], "chest_at": Vector2(-3.4, 2.4)},
	"gl_strawman_lone": {"name": "", "count": 14, "radius": 1.6, "where": ["pasture", "verge", "wood"], "ground": [[L, 0.8, 0.5]], "objects": [[["strawman_01", "strawman_02", "strawman_05", "strawman_07", "strawman_08"], 0, 0, 10]], "bands": [[], [], ["field_scarecrow"], []], "chests": [""]},
	"gl_strawman_broken": {"name": "", "count": 9, "radius": 1.6, "where": ["pasture", "verge"], "ground": [[L, 0.8, 0.5]], "objects": [[["strawman_broken_01", "strawman_broken_02", "strawman_broken_03"], 0, 0, 0]], "bands": [[]], "chests": [""]},
	"gl_harvest_stooks": {"name": "The Last Sheaves", "count": 6, "radius": 4.5, "where": ["pasture"], "ground": [[P, 1.0, 0.8]],
		"objects": [["stook_01", -2.4, -1.4, 0], ["stook_02", 0.2, -2.6, 0], ["stook_03", 2.6, -1.0, 0], ["yard_scythes_01", -0.4, 1.6, 10], [["hayrick_01", "hayrick_03"], -3.0, 2.0, 0]], "bands": [STRAW, ["hexed_reaper", "hexed_reaper"], []], "chests": [""]},
	"gl_rick": {"name": "", "count": 10, "radius": 2.6, "where": ["pasture", "verge"], "ground": [[L, 0.9, 0.6]], "objects": [[["hayrick_01", "hayrick_02", "hayrick_03"], 0, 0, 0]], "bands": [[], ["field_hog"], []], "chests": [""]},
	# ---------------------------------------------------------------- crofts
	"gl_ruined_croft": {"name": "Empty Croft", "count": 9, "radius": 7.5, "where": ["road", "wood", "pasture"], "ground": [[Y, 0.6, 0.7], [M, 1.0, 0.5]],
		"objects": [[["croft_ruin_01", "croft_ruin_02", "croft_ruin_04"], 0, -2.0, 0], ["yard_fence_01", -5.4, 3.6, 20], ["yard_fence_03", 5.0, 4.0, -14], ["yard_well_02", 5.6, 0.4, 0], ["yard_furniture_01", -3.4, 3.4, 30], ["yard_woodpile_02", -6.2, -1.0, 60]],
		"bands": [DEAD, HEXED, [], ["hedge_witch"], PACK], "chests": ["farm_chest", "", "farm_chest", "", ""], "chest_at": Vector2(1.6, 2.8)},
	"gl_lived_croft": {"name": "Shuttered Croft", "count": 6, "radius": 8.0, "where": ["road", "wood"], "ground": [[Y, 0.8, 0.8]],
		"objects": [[["croft_house_01", "croft_house_05", "croft_house_03"], 0, -2.6, 0], ["yard_barrels_01", 4.4, 1.4, 0], ["yard_chop_01", -4.6, 2.2, 0], ["yard_laundry_01", 0.6, 4.8, 4], ["pumpkin_04", 2.0, 2.0, 0], ["croft_henhouse_01", -6.6, -1.4, 50]], "bands": [HEXED, MOB, []], "chests": ["farm_chest", ""], "chest_at": Vector2(5.4, -1.0)},
	"gl_barn": {"name": "Old Barn", "count": 5, "radius": 9.0, "where": ["road", "pasture"], "ground": [[Y, 0.8, 0.7]],
		"objects": [[["croft_barn_02", "croft_barn_01"], 0, -2.6, 0], ["yard_cart_01", -6.4, 4.6, 40], ["yard_plough_01", 5.6, 5.2, -30], ["yard_sacks_02", 2.2, 6.2, 0]], "bands": [MOB, STRAW, ["bramble_bull"]], "chests": ["farm_chest", "farm_chest", ""], "chest_at": Vector2(-2.4, 6.0)},
	"gl_cellar_door": {"name": "Root Cellar", "count": 6, "radius": 5.4, "where": ["wood", "road"], "ground": [[U, 0.8, 0.6]],
		"objects": [["croft_cellar_01", 0, -1.4, 0], ["yard_barrels_02", 4.4, 1.2, 0], ["gourd_nest_01", -3.6, 2.6, 0]], "bands": [GOURDS, ["gourd_crawler", "gourd_crawler", "gourd_crawler"], ROOTS], "chests": ["farm_chest", ""], "chest_at": Vector2(2.6, 3.0)},
	"gl_mill_ruin": {"name": "Fallen Mill", "count": 4, "radius": 7.6, "where": ["pasture", "wood"], "ground": [[Y, 0.7, 0.6]],
		"objects": [["postmill_ruin_01", 0, -1.4, 0], ["mill_grindstone_01", -4.6, 4.4, 20], ["mill_sail_01", 3.0, 5.6, 14], ["yard_sacks_03", 5.8, 1.6, 0]], "bands": [["hexed_miller", "hexed_farmer", "hexed_farmer"], DEAD], "chests": ["hexed_chest", ""], "chest_at": Vector2(-5.4, 1.0)},
	"gl_well": {"name": "Dry Well", "count": 6, "radius": 3.0, "where": ["road", "pasture"], "ground": [[Y, 0.9, 0.7]], "objects": [[["yard_well_01", "yard_well_02"], 0, 0, 0], ["yard_trough_01", 2.4, 1.2, 40]], "bands": [[], ["shroud_walker"], []], "chests": [""]},
	"gl_skeps": {"name": "Bee Garth", "count": 4, "radius": 4.0, "where": ["pasture", "gloam_orchard"], "ground": [[M, 1.0, 0.5]], "objects": [["yard_skeps_01", -1.6, -1.6, 10], ["yard_skeps_02", 1.8, -1.2, -10], ["crabtree_01", 0.4, -3.2, 0], ["foxglove_01", -2.6, 1.2, 0], ["cowparsley_02", 2.6, 1.6, 0]], "bands": [[]], "chests": ["", "farm_chest"], "chest_at": Vector2(0, 1.8)},
	"gl_laundry": {"name": "", "count": 5, "radius": 3.0, "where": ["wood", "shore"], "ground": [], "objects": [[["yard_laundry_02", "witch_wash_01", "yard_laundry_01"], 0, 0, 0], ["yard_baskets_03", 1.8, 1.2, 0]], "bands": [[], ["hedge_witch"]], "chests": [""]},
	"gl_cart_left": {"name": "", "count": 9, "radius": 3.0, "where": ["verge", "road"], "ground": [[T, 0.8, 0.5]], "objects": [[["yard_cart_03", "yard_cart_01", "yard_plough_01", "yard_harrow_01", "yard_roller_01"], 0, 0, 20]], "bands": [[]], "chests": [""]},
	"gl_sheepfold": {"name": "Sheepfold", "count": 6, "radius": 5.0, "where": ["pasture"], "ground": [[T, 0.8, 0.6]], "objects": [[["sheepfold_01", "sheepfold_02"], 0, -0.6, 0], ["sheep_wool_01", 3.6, 2.4, 0]], "bands": [["stray_sheep", "stray_sheep", "stray_sheep"], ["gaunt_hound", "gaunt_hound"]], "chests": [""]},
	# ---------------------------------------------------------------- pumpkins
	"gl_pumpkin_patch": {"name": "Wild Pumpkin Patch", "count": 8, "radius": 5.6, "where": ["pasture", "wood"], "ground": [[P, 1.0, 0.8]],
		"objects": [["pumpkinrow_01", -2.0, -2.8, 0], ["pumpkinrow_03", 2.0, -2.8, 0], ["pumpkinrow_02", -2.0, 0, 0], ["pumpkinrow_04", 2.0, 0, 0], [["giantpumpkin_01", "giantpumpkin_03"], 0, 3.2, 0], ["patch_lantern_01", 3.0, 3.0, 0]], "bands": [["pumpkin_head", "gourd_crawler", "gourd_crawler"], GOURDS, ["pumpkin_head"]], "chests": ["farm_chest", "", ""], "chest_at": Vector2(-3.6, 3.2)},
	"gl_lantern_stone": {"name": "", "count": 12, "radius": 1.6, "where": ["verge", "wood"], "ground": [], "objects": [[["patch_lantern_03", "patch_lantern_05", "patch_lantern_02", "patch_lantern_04"], 0, 0, 0], ["pumpkin_03", 0.9, 0.9, 0]], "bands": [[]], "chests": [""]},
	"gl_giant_gourd": {"name": "The Great Gourd", "count": 4, "radius": 4.4, "where": ["wood", "gloam_witch", "pasture"], "ground": [[P, 0.9, 0.6]], "objects": [["giantpumpkin_02", 0, -0.6, 0, 1.4], ["gourd_nest_02", 3.0, 1.6, 0], ["pumpkinvine_01", -2.6, 1.8, 0]], "bands": [["pumpkin_head", "pumpkin_head"], ["gourd_crawler", "gourd_crawler", "gourd_crawler"]], "chests": [""]},
	"gl_gourd_nest": {"name": "Crawler Nest", "count": 7, "radius": 4.4, "where": ["wood", "gloam_dead"], "ground": [[U, 0.8, 0.6]], "objects": [["gourd_nest_01", -1.4, -0.8, 0], ["gourd_nest_02", 1.8, -1.6, 0], [["gourd_nest_03", "brushpile_01"], 0.2, 2.0, 0], ["hexed_bones_02", -3.0, 1.6, 0]], "bands": [["gourd_crawler", "gourd_crawler", "gourd_crawler"], GOURDS], "chests": ["farm_chest", "", ""], "chest_at": Vector2(3.0, 1.4)},
	# ---------------------------------------------------------------- witches
	"gl_witch_hut": {"name": "Hedge Witch's Hut", "count": 5, "radius": 7.5, "where": ["gloam_witch", "gloam_spruce", "gloam_alder", "wood"], "ground": [[U, 0.7, 0.6], [L, 1.1, 0.8]],
		"objects": [[["witch_cottage_01", "witch_cottage_03"], 0, -2.8, 0], ["witch_cauldron_01", 3.6, 2.8, 0], ["witch_garden_01", -4.4, 2.0, 30], ["witch_drying_01", -5.6, -1.0, 40], ["witch_lantern_01", 1.6, 3.8, 0], ["witch_totem_02", -2.0, 5.4, 20]], "bands": [["witch_matron", "hedge_witch", "hedge_witch"], COVEN], "chests": ["witch_chest", "witch_chest", ""], "chest_at": Vector2(5.6, -0.6)},
	"gl_witch_circle": {"name": "Witching Circle", "count": 6, "radius": 5.0, "where": ["wood", "gloam_witch", "gloam_yew"], "ground": [[M, 1.0, 0.7]],
		"objects": [["witch_circle_01", 0, 0, 0], ["witch_stones_01", -3.6, -1.6, 0], ["witch_stones_02", 0, -4.0, 0], ["witch_stones_03", 3.6, -1.6, 0], ["witch_candles_01", 0, 1.8, 0]], "bands": [COVEN, ["hedge_witch", "hedge_witch", "hedge_witch"], ROOTS], "chests": ["", "witch_chest"], "chest_at": Vector2(2.6, 2.6)},
	"gl_witch_brew": {"name": "Left Brew", "count": 6, "radius": 3.6, "where": ["wood", "shore", "gloam_witch"], "ground": [[U, 0.9, 0.6]], "objects": [[["witch_cauldron_01", "witch_cauldron_03"], 0, -0.4, 0], ["witch_table_01", 2.4, -1.4, -30], ["witch_jars_01", -2.0, 1.0, 0]], "bands": [["hedge_witch"], COVEN], "chests": [""]},
	"gl_bottle_tree": {"name": "", "count": 8, "radius": 2.0, "where": ["wood", "verge", "gloam_witch"], "ground": [], "objects": [[["witch_bottletree_01", "witch_bottletree_02", "witch_charms_03", "witch_totem_03", "witch_charms_02"], 0, 0, 0]], "bands": [[]], "chests": [""]},
	"gl_mandrake_bed": {"name": "Mandrake Bed", "count": 7, "radius": 3.6, "where": ["wood", "gloam_yew", "gloam_witch"], "ground": [[G, 1.0, 0.7]], "objects": [["mandrake_bed_01", -1.4, -1.2, 0], ["mandrake_bed_02", 1.4, 0.6, 0], [["witch_poppet_02", "witch_poppet_03"], -2.2, 1.6, 0]], "bands": [ROOTS, ["mandrake", "mandrake", "mandrake", "mandrake"]], "chests": [""]},
	"gl_face_tree": {"name": "The Watching Tree", "count": 5, "radius": 5.4, "where": ["wood", "gloam_oak", "gloam_witch"], "ground": [[L, 1.0, 0.8]], "objects": [[["facetree_01", "facetree_02"], 0, -1.2, 0], ["witch_candles_03", -2.2, 2.4, 0], ["witch_charms_04", 3.2, 1.6, 0]], "bands": [[], ["hedge_witch"], STRAW], "chests": ["witch_chest", "", ""], "chest_at": Vector2(2.0, 3.0)},
	"gl_hollow_tree": {"name": "Hollow Tree", "count": 6, "radius": 5.0, "where": ["wood", "gloam_dead", "gloam_oak"], "ground": [[L, 1.0, 0.7]], "objects": [[["hollowtree_01", "hollowtree_02"], 0, -0.6, 0]], "bands": [[], ["fog_fox"], ["gourd_crawler"]], "chests": ["farm_chest", "", ""], "chest_at": Vector2(0.6, 3.6)},
	"gl_goat_rock": {"name": "Goat Rock", "count": 4, "radius": 4.2, "where": ["wood", "pasture"], "ground": [[M, 1.0, 0.5]], "objects": [["goat_rock_01", 0, -0.6, 0]], "bands": [["black_goat", "black_goat"]], "chests": [""]},
	# ---------------------------------------------------------------- the dead
	"gl_graves": {"name": "Roadside Graves", "count": 9, "radius": 4.8, "where": ["road", "wood", "gloam_yew"], "ground": [[G, 1.0, 0.7]],
		"objects": [["grave_mound_01", -2.2, 0, 0], ["grave_mound_02", 0.4, 0.2, 0], [["grave_open_01", "grave_open_02"], 3.0, 0.2, 0], ["grave_cross_01", -2.2, -2.0, 0], ["grave_stone_01", 0.4, -2.0, 0], ["grave_cross_03", 3.0, -2.4, 0], ["grave_lantern_01", -3.6, 1.8, 0]], "bands": [DEAD, ["shroud_walker", "shroud_walker"], []], "chests": ["", "kirk_chest", ""], "chest_at": Vector2(1.6, 2.6)},
	"gl_crypt": {"name": "Lonely Crypt", "count": 5, "radius": 5.8, "where": ["wood", "gloam_yew", "gloam_dead"], "ground": [[G, 0.9, 0.7], [M, 1.1, 0.5]],
		"objects": [[["grave_crypt_01", "grave_crypt_02"], 0, -1.4, 0], ["grave_angel_01", -3.8, 1.2, 20], ["grave_lantern_02", 2.4, 2.2, 0], ["yew_02", 4.4, -3.0, 0]], "bands": [["shroud_walker", "shroud_walker", "shroud_walker", "shroud_walker"], DEAD], "chests": ["kirk_chest", ""], "chest_at": Vector2(0.8, 3.0)},
	"gl_chapel": {"name": "Roofless Chapel", "count": 4, "radius": 7.0, "where": ["wood", "road"], "ground": [[Y, 0.8, 0.6], [M, 1.1, 0.6]],
		"objects": [[["kirk_ruin_01", "kirk_ruin_02"], 0, -1.6, 0], ["kirk_pew_02", 2.6, 4.0, 30], ["kirk_font_01", -2.8, 4.0, 0], ["grave_stone_06", 5.4, 2.4, 0]], "bands": [["shroud_walker", "shroud_walker", "shroud_walker", "witch_matron"], DEAD], "chests": ["kirk_chest", "kirk_chest"], "chest_at": Vector2(0.4, 3.6)},
	"gl_shrine": {"name": "Wayside Shrine", "count": 7, "radius": 2.0, "where": ["verge"], "ground": [[Y, 0.8, 0.5]], "objects": [[["cross_shrine_01", "cross_shrine_02"], 0, 0, 0]], "bands": [[]], "chests": [""]},
	"gl_howe": {"name": "Old Howe", "count": 5, "radius": 7.0, "where": ["pasture", "wood"], "ground": [[M, 1.0, 0.7]], "objects": [[["howe_mound_01", "howe_door_01"], 0, -1.4, 0], ["howe_stone_01", -4.6, 3.4, 0], ["howe_stone_03", 4.6, 3.2, 0], ["howe_offering_02", 0, 5.0, 0]], "bands": [DEAD, ["shroud_walker", "shroud_walker", "shroud_walker", "shroud_walker"]], "chests": ["kirk_chest", ""], "chest_at": Vector2(2.4, 5.0)},
	"gl_stone_ring": {"name": "Standing Stones", "count": 5, "radius": 5.0, "where": ["pasture", "wood"], "ground": [[M, 1.0, 0.6]], "objects": [["howe_ring_01", 0, 0, 0], ["howe_offering_01", 0, 0, 0]], "bands": [[], DEAD, ["fog_fox"]], "chests": ["", "kirk_chest", ""], "chest_at": Vector2(1.6, 0.4)},
	"gl_menhir": {"name": "", "count": 9, "radius": 1.6, "where": ["pasture", "wood"], "ground": [[M, 0.9, 0.6]], "objects": [[["howe_stone_01", "howe_stone_02", "howe_stone_03", "howe_stone_04"], 0, 0, 0, 1.2]], "bands": [[]], "chests": [""]},
	"gl_gallows": {"name": "Gallows Hill", "count": 6, "radius": 4.4, "where": ["road", "wood"], "ground": [[T, 0.8, 0.6]], "objects": [[["cross_gallows_01", "hangingtree_01"], 0, -0.8, 0], ["raven_post_02", 2.8, 1.8, 0], ["grave_mound_03", -2.6, 1.8, 20]], "bands": [["gallows_raven", "gallows_raven", "shroud_walker"], DEAD], "chests": [""]},
	"gl_crossroad": {"name": "", "count": 12, "radius": 1.4, "where": ["verge"], "ground": [], "objects": [[["cross_sign_01", "cross_sign_02", "cross_sign_03", "thorpe_sign_02"], 0, 0, 0]], "bands": [[]], "chests": [""]},
	"gl_cage": {"name": "", "count": 5, "radius": 1.8, "where": ["verge"], "ground": [], "objects": [["cross_cage_01", 0, 0, 0]], "bands": [[], ["gallows_raven"]], "chests": [""]},
	# ---------------------------------------------------------------- lairs
	"gl_hound_den": {"name": "Hound Den", "count": 9, "radius": 5.0, "where": ["wood", "gloam_dead", "gloam_thorn", "gloam_spruce"], "ground": [[U, 0.9, 0.6]], "objects": [[["hound_den_01", "hound_den_02"], 0, -1.2, 0], ["hound_bones_01", 2.6, 1.8, 0], ["thornbush_04", -3.6, -0.6, 0]], "bands": [PACK, ["gaunt_hound", "gaunt_hound", "gaunt_hound", "gaunt_hound"]], "chests": [""]},
	"gl_bull_wallow": {"name": "Bull Wallow", "count": 5, "radius": 5.0, "where": ["pasture", "gloam_thorn"], "ground": [[U, 1.0, 0.7]], "objects": [["bull_wallow_01", 0, -0.4, 0], ["bull_skull_02", 3.4, -2.0, -20]], "bands": [["bramble_bull"], ["bramble_bull", "bramble_bull"]], "chests": [""]},
	"gl_hog_wallow": {"name": "Hog Wallow", "count": 7, "radius": 4.0, "where": ["wood", "pasture", "shore"], "ground": [[U, 1.0, 0.7]], "objects": [[["hog_wallow_01", "hog_wallow_02"], 0, 0, 0], [["hog_rooting_01", "hog_rooting_02"], 2.4, 2.0, 40]], "bands": [["field_hog", "field_hog", "field_hog"], ["field_hog", "field_hog"]], "chests": [""]},
	"gl_raven_tree": {"name": "Raven Tree", "count": 5, "radius": 4.4, "where": ["wood", "gloam_dead", "pasture"], "ground": [[L, 1.0, 0.6]], "objects": [["raven_tree_01", 0, -0.6, 0], ["raven_nest_02", 2.8, 1.8, 0]], "bands": [["gallows_raven", "gallows_raven", "gallows_raven"]], "chests": ["", "farm_chest"], "chest_at": Vector2(-2.4, 2.0)},
	"gl_fox_earth": {"name": "Fox Earth", "count": 5, "radius": 3.0, "where": ["wood", "pasture"], "ground": [], "tilt": 1.0, "objects": [[["fox_earth_01", "fox_earth_02"], 0, 0, 0]], "bands": [["fog_fox"], []], "chests": [""]},
	"gl_hareform": {"name": "", "count": 8, "radius": 1.5, "where": ["pasture"], "ground": [], "tilt": 1.0, "objects": [[["hareform_01", "hareform_02"], 0, 0, 0]], "bands": [["black_hare", "black_hare"], ["black_hare"]], "chests": [""]},
	# ---------------------------------------------------------------- what was left
	"gl_lost_camp": {"name": "Cold Camp", "count": 7, "radius": 4.2, "where": ["wood"], "ground": [[T, 0.8, 0.5]], "objects": [["lorn_tent_01", -1.6, -1.6, 20], [["lorn_camp_01", "lorn_camp_02"], 1.8, 0.8, 0]], "bands": [[], DEAD, PACK], "chests": ["farm_chest", "", ""], "chest_at": Vector2(2.6, -2.0)},
	"gl_swing": {"name": "The Swing", "count": 3, "radius": 4.0, "where": ["wood", "gloam_orchard"], "ground": [[L, 0.8, 0.6]], "objects": [["lorn_swing_01", 0, -0.4, 0], ["lorn_doll_01", 1.8, 1.8, 0]], "bands": [[], ["mandrake", "mandrake"]], "chests": [""]},
	"gl_lost_things": {"name": "", "count": 9, "radius": 1.8, "where": ["wood", "verge"], "ground": [], "objects": [[["lorn_boots_01", "lorn_doll_01", "lorn_doll_02", "lorn_letterbox_01", "yard_cradle_01", "yard_churn_01"], 0, 0, 0]], "bands": [[]], "chests": [""]},
	"gl_boat": {"name": "Rotten Boat", "count": 6, "radius": 2.8, "where": ["shore"], "ground": [[U, 0.9, 0.6]], "objects": [["lorn_boat_01", 0, 0, 40]], "bands": [[], ["shroud_walker", "shroud_walker"]], "chests": ["", "", "farm_chest"], "chest_at": Vector2(1.8, 1.0)},
	"gl_peat": {"name": "Peat Cutting", "count": 5, "radius": 5.0, "where": ["shore", "gloam_alder"], "ground": [[U, 1.0, 0.8]], "objects": [[["peat_bank_01", "peat_bank_03"], 0, -1.0, 0], ["peat_stack_01", 3.0, 2.0, 0], ["ore_bogiron_01", -3.2, 1.8, 0], ["peat_tools_01", -0.4, 2.8, 0]], "bands": [ROOTS, DEAD, []], "chests": [""]},
	"gl_small_quarry": {"name": "Old Delving", "count": 6, "radius": 6.0, "where": ["wood", "pasture"], "ground": [[Y, 1.0, 0.8]], "objects": [[["quarry_adit_02", "quarry_face_03", "quarry_heap_02"], 0, -2.2, 0], ["quarry_cart_01", -3.0, 2.6, 30], [["ore_slate_01", "ore_lead_01", "ore_jet_01"], 3.4, 1.6, 0], [["ore_lead_02", "ore_salt_01", "ore_jet_02"], 1.0, 3.6, 0]], "bands": [["hexed_miller", "hexed_farmer"], DEAD, []], "chests": ["hexed_chest", "", ""], "chest_at": Vector2(-1.0, 4.4)},
	"gl_kiln": {"name": "Cold Kiln", "count": 4, "radius": 5.0, "where": ["wood", "road"], "ground": [[Y, 1.0, 0.7]], "objects": [["clay_kiln_01", 0, -1.4, 0], ["clay_bricks_02", 3.4, 1.0, 20], ["ore_clay_01", -3.2, 1.2, 0], ["yard_woodpile_01", -3.4, -2.0, 60]], "bands": [["hexed_farmer", "hexed_farmer"], []], "chests": [""]},
	"gl_fairy_ring": {"name": "", "count": 8, "radius": 2.0, "where": ["wood", "gloam_spruce", "gloam_yew"], "ground": [[M, 1.0, 0.7]], "tilt": 1.0, "objects": [[["fairyring_01", "fairyring_02"], 0, 0, 0]], "bands": [[], ["black_hare"]], "chests": [""]},
	"gl_windfall": {"name": "", "count": 12, "radius": 3.0, "where": ["wood", "gloam_spruce", "gloam_oak", "gloam_dead"], "ground": [[L, 1.0, 0.7]], "tilt": 1.0, "objects": [[["windfall_01", "windfall_03", "rootplate_01", "bogoak_01"], 0, 0, 0]], "bands": [[]], "chests": [""]},
}


static func models(id: String) -> PackedStringArray:
	var out: PackedStringArray = []
	for o: Array in SITES[id]["objects"]:
		if o[0] is Array:
			out.append_array(PackedStringArray(o[0] as Array))
		else:
			out.append(o[0])
	return out
