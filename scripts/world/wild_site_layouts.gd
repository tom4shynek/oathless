class_name WildSiteLayouts
extends RefCounted
## The small finds scattered through the woods: camps, ruins of cottages, rune
## stones, graves, old giants of the forest. Each kind stands in several copies,
## ForestWildSites chooses where (its own random stream), turns and mirrors them.
##
## A kind is: "name" (on the minimap; "" = a detail without a name), "count",
## "radius" (cleared ground, m; at most 9), "where" (habitats, see
## ForestWildSites.HABITATS, or a kind of WorldPlaces.WOODS),
## "ground" [[channel, share of the radius, strength]],
## "objects" [model, x, z, yaw in degrees, scale, y] like in LocationLayouts (+Z = front;
## an array of models = another one in each copy), "lamps" [x, y, z, colour, energy, range],
## "fires" [x, z, height], "bands" = who lives in each copy in turn (enemy ids, [] = nobody,
## GOBLINS = one of the goblin camps of EnemyCamps3D), "chests" in each copy in turn ("" = none)
## and "chest_at" their spot; "tilt" 1 = lies with the ground, which is left as it is.

const GOBLINS: Array = ["goblins"]
const TEAL: Color = Color("#40e0c0")
const WARM: Color = Color("#ffb060")
const FLOOR: int = ForestTerrain.CH_FLOOR
const DIRT: int = ForestTerrain.CH_DIRT
const MOSS: int = ForestTerrain.CH_MOSS
const GRAVEL: int = ForestTerrain.CH_GRAVEL

## Every kind of find: the first set below and the second one.
static var SITES: Dictionary = FIRST.merged(WildSiteLayouts2.SITES)

const FIRST: Dictionary = {
	# ---------------------------------------------------------------- camps
	"goblin_camp": {"name": "Goblin Camp", "count": 4, "radius": 8.0, "where": ["wood"], "ground": [[DIRT, 1.0, 0.8]],
		"objects": [["gob_firepit_01", 0, 0.4, 0], [["gob_tent_01", "gob_tent_02"], -4.6, -3.0, 48], [["gob_tent_03", "gob_tent_01"], 4.4, -3.4, -46], [["gob_totem_01", "gob_totem_02"], 0.2, -6.2, 0], ["gob_rack_01", 5.8, 1.6, -70],
			["gob_spikes_01", -5.2, 4.8, 30], ["gob_spikes_02", 5.2, 5.0, -30], ["gob_bones_01", -3.0, 2.6, 40], ["camp_stuff_03", -6.2, 0.8, 70]],
		"bands": [GOBLINS], "chests": ["bandit_chest", "", "", ""], "chest_at": Vector2(2.2, -4.6)},
	"goblin_lookout": {"name": "Goblin Lookout", "count": 2, "radius": 8.0, "where": ["wood"], "ground": [[DIRT, 1.0, 0.75]],
		"objects": [["gob_tower_01", -3.4, -4.2, 15], ["gob_firepit_01", 1.2, 0.6, 0], ["gob_tent_03", 4.8, -3.4, -50], ["camp_cage_01", 5.6, 2.0, -60], ["camp_wall_01", -4.6, 4.6, 35], ["camp_wall_01", 4.4, 6.0, -20], ["gob_banner_01", -0.4, -5.8, 0], ["gob_bones_02", -2.4, 2.2, 10]],
		"bands": [GOBLINS], "chests": ["", "bandit_chest"], "chest_at": Vector2(2.4, -4.4)},
	"hunters_camp": {"name": "Hunters' Camp", "count": 3, "radius": 6.5, "where": ["wood"], "ground": [[DIRT, 0.9, 0.7]],
		"objects": [["camp_tent_01", -2.6, -2.8, 28], ["camp_fire_01", 0.4, 0.8, 0], ["camp_seat_01", -1.9, 2.4, 40], ["camp_seat_01", 2.9, 1.6, -70], ["camp_rack_01", 2.6, -3.6, -15], ["camp_rack_02", 5.0, -1.4, -50], ["camp_stuff_02", -4.6, 0.2, 40], ["camp_bedroll_02", 0.5, -2.7, 10]],
		"fires": [[0.4, 0.8]], "bands": [[]], "chests": ["wooden_chest", "", ""], "chest_at": Vector2(-4.4, 2.0)},
	"bandit_camp": {"name": "Bandit Camp", "count": 4, "radius": 7.5, "where": ["wood", "road", "autumn"], "ground": [[DIRT, 1.0, 0.8]],
		"objects": [["camp_fire_01", 0, 0.6, 0], ["camp_tent_02", -4.0, -2.8, 30], ["camp_tent_01", 3.4, -3.8, -28], ["camp_stuff_01", 0.0, -4.4, 5], [["camp_cage_01", "camp_target_01"], 5.6, 0.8, -55], ["camp_seat_02", -0.2, 3.0, 0], ["camp_seat_01", -2.7, 1.2, 80],
			["camp_wall_02", -5.2, 4.2, 35], ["camp_wall_01", 4.8, 5.0, -35], ["camp_lamp_01", 2.4, -1.6, 180]],
		"fires": [[0, 0.6]], "lamps": [[1.7, 1.9, -1.6, WARM, 1.6, 5.0]], "bands": [["forest_bandit", "forest_bandit", "forest_bandit"]], "chests": ["bandit_chest", "", "wooden_chest", ""], "chest_at": Vector2(-1.8, -5.0)},
	"lost_camp": {"name": "Abandoned Camp", "count": 4, "radius": 6.0, "where": ["wood", "wolfwood", "mire"], "ground": [[DIRT, 0.7, 0.5], [FLOOR, 1.1, 0.7]],
		"objects": [["camp_tent_03", -2.4, -2.2, 20], ["camp_fire_02", 0.6, 1.2, 0], ["camp_stuff_03", 3.0, -1.8, -25], ["camp_bedroll_01", -2.4, 2.2, 100], ["camp_seat_01", 2.6, 2.8, -40], ["gob_bones_01", 0.6, -3.4, 60]],
		"bands": [["forest_skeleton", "forest_skeleton"], [], ["wolf", "wolf", "wolf"], ["forest_slime", "forest_slime"]], "chests": ["wooden_chest", "", "", ""], "chest_at": Vector2(3.8, -3.4)},
	"woodcutters": {"name": "Woodcutters' Clearing", "count": 3, "radius": 8.0, "where": ["wood", "birchwood"], "ground": [[DIRT, 0.8, 0.6], [FLOOR, 1.1, 0.8]],
		"objects": [["old_shed_01", -3.0, -4.6, 12], ["camp_chop_01", 0.4, 0.6, 0], ["camp_saw_01", 3.8, -1.8, -20], ["camp_stack_01", 2.2, -5.4, -6], ["log_pile_01", -5.8, 0.4, 80], ["stump_01", 3.4, 3.6, 0], ["stump_02", -2.6, 4.2, 60], ["stump_03", 6.2, 1.2, 120], ["stump_04", -4.6, 4.8, 200], ["stump_01", 0.8, 5.8, 90], ["log_02", 5.0, 5.0, 25]],
		"bands": [[]], "chests": ["", "wooden_chest"], "chest_at": Vector2(-0.6, -4.4)},
	"charcoal_burner": {"name": "Charcoal Burner's Yard", "count": 2, "radius": 8.0, "where": ["wood"], "ground": [[DIRT, 1.0, 0.85]],
		"objects": [["camp_kiln_01", -2.4, -2.6, 0], ["camp_kiln_01", 4.4, -3.8, 130, 0.75], ["camp_stack_01", -6.2, 1.8, 70], ["camp_tent_02", 4.2, 2.0, -35], ["camp_chop_01", -1.6, 3.6, 40], ["camp_seat_02", 1.4, 4.2, 10], ["camp_stuff_01", 0.9, -5.2, 0]],
		"lamps": [[-2.2, 0.9, -0.2, Color("#ff7a30"), 1.2, 4.0]], "bands": [[]], "chests": [""]},
	"beekeeper": {"name": "Beekeeper's Glade", "count": 2, "radius": 7.0, "where": ["wood", "birchwood"], "ground": [[MOSS, 1.0, 0.4]],
		"objects": [["camp_hives_01", -2.4, -2.6, 16], ["camp_hives_01", 2.8, -2.8, -18], ["old_shed_01", 0.2, -5.6, 0, 0.9], ["camp_stuff_01", 4.8, 0.2, -50], ["flowers_01", -3.8, 1.2, 0], ["flowers_03", 2.4, 1.8, 40], ["flowers_05", -1.2, 2.6, 90], ["flowers_02", 0.8, 0.4, 10], ["flowers_04", 4.0, 3.2, 70], ["flowers_06", -4.4, 3.4, 20], ["camp_seat_01", -0.6, 4.2, 15]],
		"bands": [["bear"]], "chests": ["wooden_chest"], "chest_at": Vector2(-4.8, -1.0)},
	"high_seat": {"name": "High Seat", "count": 4, "radius": 3.5, "where": ["wood", "birchwood", "wolfwood"], "ground": [[DIRT, 0.8, 0.5]],
		"objects": [["old_stand_01", 0, -0.6, 0], ["camp_stuff_02", 2.2, 0.9, -30]],
		"lamps": [[0.7, 4.1, -1.4, WARM, 1.4, 5.0]], "bands": [[]], "chests": ["", "wooden_chest", "", ""], "chest_at": Vector2(-2.3, 0.6)},
	# ---------------------------------------------------------------- abandoned
	"stone_cottage": {"name": "Ruined Cottage", "count": 3, "radius": 7.0, "where": ["wood", "road", "oldwood"], "ground": [[DIRT, 0.7, 0.6], [MOSS, 1.1, 0.6]],
		"objects": [["old_cottage_01", 0, -1.4, 0], ["fence_01", -4.6, 3.8, 20], ["fence_02", 4.4, 4.2, -15], ["old_cart_01", 5.4, 0.6, -60, 0.9], ["crates_01", -4.6, -0.6, 30], ["old_grave_01", -5.0, -5.0, 10, 0.8]],
		"bands": [["forest_skeleton", "forest_skeleton"], ["giant_spider"], []], "chests": ["wooden_chest", "", ""], "chest_at": Vector2(1.8, 2.2)},
	"burnt_cottage": {"name": "Burnt Cottage", "count": 2, "radius": 6.5, "where": ["wood", "road"], "ground": [[DIRT, 1.0, 0.8]],
		"objects": [["old_cottage_02", 0, -1.2, 0], ["fence_03", -4.6, 3.2, 35], ["camp_stuff_03", 3.4, 2.6, -20], ["old_grave_01", -4.4, 1.0, 60, 0.8], ["snag_02", 5.0, -3.6, 0, 0.8]],
		"bands": [["forest_bandit", "forest_bandit"], ["forest_skeleton", "forest_skeleton", "forest_skeleton"]], "chests": ["", "wooden_chest"], "chest_at": Vector2(0.4, 3.4)},
	"fallen_cabin": {"name": "Fallen Cabin", "count": 3, "radius": 6.0, "where": ["wood", "mire", "wolfwood"], "ground": [[FLOOR, 1.0, 0.8], [MOSS, 0.8, 0.5]],
		"objects": [["old_cottage_03", -0.4, -1.4, 0], ["log_pile_02", 3.9, 1.0, -70], ["old_scarecrow_01", -4.0, 2.4, 20], ["camp_chop_01", 2.6, 3.4, 60]],
		"bands": [["giant_spider", "giant_spider"], [], ["forest_slime", "forest_slime", "forest_slime"]], "chests": ["", "wooden_chest", ""], "chest_at": Vector2(-2.8, 2.4)},
	"lonely_hearth": {"name": "Lonely Hearth", "count": 3, "radius": 4.5, "where": ["wood", "autumn"], "ground": [[DIRT, 0.8, 0.5], [MOSS, 1.1, 0.6]],
		"objects": [["old_chimney_01", 0, -1.0, 0], ["ruin_wall_01", -3.2, 1.6, 75, 0.8]], "bands": [[], ["wild_boar", "wild_boar"]], "chests": [""]},
	"watchtower": {"name": "Broken Watchtower", "count": 3, "radius": 7.0, "where": ["wood", "oldwood"], "ground": [[GRAVEL, 0.9, 0.7], [MOSS, 1.1, 0.5]],
		"objects": [["old_tower_01", -0.8, -2.4, 12], ["ruin_wall_02", 4.4, -2.6, 25], ["ruin_wall_04", -5.0, 1.4, 70], ["camp_fire_01", 2.0, 2.6, 0], ["camp_bedroll_02", 4.4, 1.6, -40], ["camp_seat_01", -0.2, 3.8, 30]],
		"fires": [[2.0, 2.6]], "bands": [["forest_bandit", "forest_bandit"], ["forest_skeleton", "forest_skeleton", "forest_skeleton"]], "chests": ["bandit_chest", "ancient_chest", ""], "chest_at": Vector2(3.8, -0.4)},
	"broken_cart": {"name": "Broken Cart", "count": 6, "radius": 3.6, "where": ["road"], "ground": [[DIRT, 0.9, 0.6]],
		"objects": [[["old_cart_01", "old_cart_02"], 0, -0.4, 8], ["camp_stuff_03", -2.6, 1.0, 30, 0.85]], "bands": [["forest_bandit", "forest_bandit"], [], ["wild_boar", "wild_boar"], [], []], "chests": ["wooden_chest", "", "", "", ""], "chest_at": Vector2(2.6, 1.0)},
	"graveyard": {"name": "Forgotten Graves", "count": 3, "radius": 7.0, "where": ["wood", "birchwood", "blight"], "ground": [[MOSS, 1.0, 0.6], [DIRT, 0.6, 0.4]],
		"objects": [["old_grave_02", -2.2, -2.6, 6], ["old_grave_01", 2.6, -2.4, -8], ["old_grave_03", -2.4, 1.6, 10], ["old_grave_02", 2.8, 1.6, -4], ["old_shrine_02", 0.2, -5.4, 0], ["fence_01", -5.6, -3.4, 95], ["fence_02", -5.8, 0.4, 85], ["fence_03", 5.8, -3.2, 88], ["snag_04", 4.8, -5.4, 0, 0.9], ["nightshade_01", -0.2, -3.0, 0], ["nightshade_02", 0.4, 3.0, 70]],
		"lamps": [[0.2, 1.0, -4.6, WARM, 1.4, 4.0]], "bands": [["forest_skeleton", "forest_skeleton", "forest_skeleton"]], "chests": ["", "ancient_chest", ""], "chest_at": Vector2(0.2, -1.8)},
	"gallows": {"name": "Hangman's Rest", "count": 2, "radius": 5.0, "where": ["road", "blight"], "ground": [[DIRT, 1.0, 0.7]],
		"objects": [["old_gibbet_01", -1.4, -1.4, 0], ["old_gibbet_01", 2.0, -2.4, 200, 0.92], ["old_grave_01", 1.4, 1.8, 0, 0.8], ["gob_bones_02", -2.2, 1.6, 0]], "bands": [["forest_skeleton", "forest_skeleton"]], "chests": [""]},
	"old_field": {"name": "Overgrown Field", "count": 2, "radius": 7.5, "where": ["wood", "autumn"], "ground": [[ForestTerrain.CH_DRY, 1.0, 0.8]],
		"objects": [["old_scarecrow_01", 0, -1.0, 0], ["old_scarecrow_01", 4.0, 2.4, -40, 0.85], ["haystack_01", -4.6, -3.4, 0], ["haystack_02", -2.6, -4.8, 0], ["old_cart_02", 3.8, -4.0, -12], ["fence_01", -6.4, 1.0, 90], ["fence_03", -3.6, 5.2, 10], ["fence_02", 1.0, 5.8, -4], ["fence_01", 6.6, -0.8, 85]],
		"bands": [["wild_boar", "wild_boar", "wild_boar"], []], "chests": [""]},
	"landing": {"name": "", "count": 8, "radius": 2.6, "tilt": 1.0, "where": ["shore"], "ground": [[ForestTerrain.CH_MUD, 0.9, 0.5]],
		"objects": [[["old_boat_01", "old_boat_02"], 0, 0, 25], ["camp_stuff_02", -2.4, 0.4, 20]], "bands": [[]], "chests": [""]},
	"sunken_walk": {"name": "Sunken Walk", "count": 2, "radius": 6.5, "where": ["mire"], "ground": [[ForestTerrain.CH_MUD, 1.0, 0.8]],
		"objects": [["old_walk_01", -3.6, 0.3, 0], ["old_walk_02", 0.1, 0.0, 4], ["old_walk_02", 3.8, -0.5, 8], ["reeds_01", -2.0, 2.0, 0], ["reeds_02", 2.0, 1.8, 80], ["reeds_03", 0.6, -2.2, 30], ["old_boat_02", 2.4, 4.0, -30], ["giant_cap_03", -3.2, -3.2, 0, 0.8]],
		"lamps": [[-3.2, 1.2, -3.0, TEAL, 1.6, 5.0]], "bands": [["forest_slime", "forest_slime", "forest_slime"]], "chests": ["wooden_chest"], "chest_at": Vector2(1.0, -3.4)},
	# ---------------------------------------------------------------- the old people
	"rune_circle": {"name": "Rune Circle", "count": 3, "radius": 7.5, "where": ["wood", "oldwood", "birchwood"], "ground": [[MOSS, 1.0, 0.7], [GRAVEL, 0.5, 0.5]],
		"objects": [["rune_dial_01", 0, 0, 0], ["rune_stone_01", 0, -5.4, 0], ["rune_stone_02", -4.6, -3.0, 40], ["rune_stone_01", 4.6, -3.0, -40], ["rune_stone_03", -5.2, 2.0, 60], ["rune_stone_04", 5.2, 2.2, -60], ["rune_marker_01", -2.4, 5.2, 10], ["rune_marker_02", 2.4, 5.2, -10], ["spirit_bloom_01", 2.6, -2.2, 0], ["spirit_bloom_02", -2.4, 2.4, 50]],
		"lamps": [[0, 0.8, 0, TEAL, 2.2, 6.5], [0, 1.6, -4.8, TEAL, 1.2, 4.0]], "bands": [["forest_skeleton", "forest_skeleton"], [], ["forest_slime", "forest_slime"]], "chests": ["ancient_chest", "", ""], "chest_at": Vector2(2.2, -3.6)},
	"rune_gate": {"name": "Gate of Runes", "count": 3, "radius": 6.0, "where": ["wood", "autumn", "oldwood"], "ground": [[GRAVEL, 0.7, 0.7], [MOSS, 1.1, 0.6]],
		"objects": [[["rune_arch_01", "rune_arch_01", "rune_arch_02"], 0, -1.6, 0], ["rune_marker_01", -2.0, 2.0, 12], ["rune_marker_02", 2.0, 2.0, -12], ["rune_marker_03", -2.2, 4.6, 12], ["rune_stone_02", 4.2, -2.8, -25], ["ruin_pillar_02", -4.2, -2.6, 0]],
		"lamps": [[0, 1.6, -0.8, TEAL, 1.8, 6.0]], "bands": [[], ["forest_skeleton", "forest_skeleton"]], "chests": ["", "", ""], "chest_at": Vector2(0.4, -4.2)},
	"stone_head": {"name": "Stone Face", "count": 3, "radius": 5.0, "where": ["wood", "oldwood", "wolfwood"], "ground": [[MOSS, 1.1, 0.8]],
		"objects": [[["rune_head_01", "rune_head_02"], 0, -1.0, 0, 1.15], ["ruin_pillar_01", -3.4, 0.2, 0], ["rune_marker_03", 2.8, 1.4, -20], ["moonflower_01", 1.8, 2.2, 0], ["moonflower_02", -1.8, 2.0, 70]],
		"lamps": [[0, 1.7, 1.4, TEAL, 1.2, 4.5]], "bands": [[]], "chests": ["ancient_chest", "", ""], "chest_at": Vector2(-3.0, 2.0)},
	"speaking_oak": {"name": "Speaking Oak", "count": 2, "radius": 5.0, "where": ["wood", "wolfwood"], "ground": [[FLOOR, 1.0, 0.9]],
		"objects": [["rune_tree_01", 0, -1.2, 0, 1.2], ["rune_marker_01", -3.0, 0.6, 25], ["rune_marker_02", 3.0, 0.6, -25], ["old_grave_02", -0.2, 3.0, 0, 0.7]],
		"lamps": [[0, 2.2, 0.4, TEAL, 1.6, 5.0]], "bands": [["wolf", "wolf"], []], "chests": ["", ""], "chest_at": Vector2(2.6, 2.0)},
	"lone_stone": {"name": "Rune Stone", "count": 8, "radius": 2.2, "where": ["wood", "hill", "autumn", "birchwood"], "ground": [[MOSS, 1.2, 0.7]],
		"objects": [[["rune_stone_01", "rune_stone_02", "rune_stone_04", "rune_stone_03"], 0, 0, 0]], "lamps": [[0, 1.2, 0.9, TEAL, 0.9, 3.5]], "bands": [[]], "chests": [""]},
	"cairn": {"name": "Wanderers' Cairn", "count": 7, "radius": 1.8, "where": ["road", "hill", "wood"], "ground": [[GRAVEL, 1.0, 0.3], [MOSS, 1.3, 0.5]],
		"objects": [[["rune_cairn_01", "rune_cairn_02"], 0, 0, 0]], "bands": [[]], "chests": [""]},
	"idol": {"name": "Forest Idol", "count": 4, "radius": 4.5, "where": ["wood", "wolfwood", "blight", "mire"], "ground": [[DIRT, 0.7, 0.7], [FLOOR, 1.1, 0.8]],
		"objects": [[["old_idol_01", "old_idol_02"], 0, -0.8, 0], ["gob_bones_01", 2.4, 0.8, 20], ["wolf_bones_01", -2.4, 1.0, 60, 0.8], ["giant_cap_01", 2.6, -2.2, 0, 0.55], ["bloodroot_01", -1.6, 2.0, 0]],
		"lamps": [[0, 1.0, 0.8, WARM, 1.3, 4.0]], "bands": [["corrupted_treant"], [], ["forest_slime", "forest_slime"], ["wolf", "wolf"]], "chests": ["", "", "wooden_chest", ""], "chest_at": Vector2(-2.6, -1.4)},
	"wayside_shrine": {"name": "Wayside Shrine", "count": 7, "radius": 2.0, "where": ["road"], "ground": [[GRAVEL, 0.8, 0.35]],
		"objects": [[["old_shrine_01", "old_shrine_02"], 0, 0, 0], ["white_blossom_01", 1.3, 0.5, 0]], "lamps": [[0, 1.3, 0.7, WARM, 1.6, 4.5]], "bands": [[]], "chests": [""]},
	# ---------------------------------------------------------------- the old forest
	"fallen_giant": {"name": "Fallen Giant", "count": 4, "radius": 5.0, "where": ["wood", "oldwood", "wolfwood"], "ground": [[MOSS, 1.1, 0.8]],
		"objects": [[["giant_log_01", "giant_log_02"], 0, -0.6, 8], ["giant_cap_01", -2.8, 1.7, 0, 0.5], ["mushrooms_02", 2.6, 1.6, 0], ["mushrooms_05", 1.0, 1.9, 40]], "bands": [[], ["giant_spider"], [], ["wild_boar", "wild_boar"]], "chests": ["", "wooden_chest", "", ""], "chest_at": Vector2(0.4, 2.6)},
	"great_stump": {"name": "Great Stump", "count": 3, "radius": 4.2, "where": ["wood", "oldwood", "autumn"], "ground": [[FLOOR, 1.1, 0.8]],
		"objects": [["giant_stump_01", 0, -0.4, 0], ["fern_03", -2.6, 1.6, 0], ["flowers_07", 2.4, 1.8, 0], ["sunpetal_01", 1.4, 2.4, 30]], "bands": [[]], "chests": [""]},
	"hollow_oak": {"name": "Hollow Oak", "count": 3, "radius": 5.0, "where": ["wood", "birchwood"], "ground": [[DIRT, 0.7, 0.6], [FLOOR, 1.1, 0.8]],
		"objects": [["giant_stump_02", 0, -1.2, 0], ["camp_seat_02", 2.6, 1.8, -20], ["camp_stuff_02", -2.4, 0.8, 25], ["camp_fire_02", 0.4, 2.8, 0], ["camp_lamp_01", 3.0, -0.6, 180]],
		"lamps": [[0, 1.2, -0.9, WARM, 2.4, 5.0], [2.3, 1.9, -0.6, WARM, 1.6, 5.0]], "bands": [[]], "chests": ["wooden_chest", "", ""], "chest_at": Vector2(-2.8, -0.8)},
	"uprooted": {"name": "Uprooted Oak", "count": 5, "radius": 4.8, "where": ["wood", "blight", "wolfwood", "autumn"], "ground": [[DIRT, 0.7, 0.6], [FLOOR, 1.1, 0.7]],
		"objects": [["giant_roots_01", 0, 0.6, 0, 1.1]], "bands": [[], ["giant_spider"], []], "chests": [""]},
	"giant_mushrooms": {"name": "Mushroom Hollow", "count": 7, "radius": 5.0, "where": ["wood", "mire", "birchwood", "oldwood"], "ground": [[MOSS, 1.1, 0.9]],
		"objects": [[["giant_cap_01", "giant_cap_03", "giant_cap_02"], -1.0, -1.6, 0, 1.2], [["giant_cap_01", "giant_cap_03", "giant_cap_02"], 2.4, -0.4, 140, 0.8], [["giant_cap_03", "giant_cap_03", "giant_cap_01"], -2.8, 1.4, 60, 0.6], ["mushrooms_01", 0.8, 1.6, 0], ["mushrooms_03", -0.6, 2.4, 40], ["mushrooms_06", 2.8, 2.0, 80], ["glowcap_01", 1.2, -2.8, 0]],
		"lamps": [[-1.8, 1.0, 0.8, TEAL, 1.5, 5.0]], "bands": [["forest_slime", "forest_slime"], [], []], "chests": ["", "", "wooden_chest"], "chest_at": Vector2(0.8, 3.0)},
	"old_bones": {"name": "Bones of the Old One", "count": 3, "radius": 5.5, "where": ["wood", "wolfwood", "blight"], "ground": [[DIRT, 0.6, 0.5], [MOSS, 1.1, 0.6]],
		"objects": [["giant_bones_01", 0.6, -1.6, 12], ["giant_bones_02", -2.6, 2.0, 25], ["wolf_bones_02", 2.8, 2.0, 0]], "bands": [["wolf", "wolf", "wolf"], ["bear"], []], "chests": [""]},
	"web_hollow": {"name": "Web Hollow", "count": 2, "radius": 6.0, "where": ["wolfwood", "blight", "wood"], "ground": [[FLOOR, 1.1, 0.9]],
		"objects": [["cave_web_01", -2.8, -2.6, 30], ["cave_web_02", 3.0, -2.2, -35], ["cave_eggs_01", 0.2, -2.4, 0], ["cave_eggs_02", -3.6, 1.6, 60], ["camp_tent_03", 2.8, 2.0, -50], ["snag_01", -4.6, -3.6, 0, 0.9], ["snag_03", 4.6, -4.0, 90, 0.9]],
		"bands": [["giant_spider", "giant_spider", "giant_spider"]], "chests": ["wooden_chest"], "chest_at": Vector2(-0.4, 0.8)},
	# ---------------------------------------------------------------- along the roads
	"way_marker": {"name": "", "count": 20, "radius": 0.9, "where": ["verge"], "ground": [],
		"objects": [[["rune_marker_01", "rune_marker_02", "rune_marker_03"], 0, 0, 0]], "bands": [[]], "chests": [""]},
	"road_lamp": {"name": "", "count": 13, "radius": 0.9, "where": ["verge"], "ground": [],
		"objects": [["camp_lamp_01", 0, 0, 0]], "lamps": [[0.7, 1.9, 0, WARM, 2.0, 6.5]], "bands": [[]], "chests": [""]},
}


## The models of a kind, all alternatives.
static func models(id: String) -> PackedStringArray:
	var out: PackedStringArray = []
	for o: Array in SITES[id]["objects"]:
		if o[0] is Array:
			out.append_array(PackedStringArray(o[0] as Array))
		else:
			out.append(o[0])
	return out
