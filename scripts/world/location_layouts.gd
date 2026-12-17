class_name LocationLayouts
extends RefCounted
## How each place is put together from the kit: shared by the world
## (ForestLocations) and the pictures of the places (tools/render/location_sheet.gd).
## An object or being is [model, x, z, yaw in degrees, scale, y], relative to the
## place's centre; +Z is the front (towards the game camera). A lamp is
## [x, y, z, colour, energy, range]. The rest (camera, sky, sun) is for the pictures.

const LAYOUTS: Dictionary = {
	"guardian_hollow": GuardianLayouts.HOLLOW,
	"ancient_grove": GuardianLayouts.GROVE,
	"blight_gate": BlightLayouts.GATE,
	"wardens_rest": BlightLayouts.REST,
	"weeping_pools": BlightLayouts.POOLS,
	"hollow_giant": BlightLayouts.GIANT,
	"bone_glade": BlightLayouts.BONES,
	"thornheart": BlightLayouts.HEART,
	"withered_circle": BlightLayouts.CIRCLE,
	"wolf_territory": {
		"from": Vector3(6.5, 5.6, 15.5), "to": Vector3(0.2, 1.0, -0.8), "ground": "forest_floor", "sky": Color("#56666c"), "sun": 3.0, "ring": 13.0,
		"lamps": [],
		"objects": [["wolf_den_01", -3.6, -3.6, 22], ["wolf_howl_01", 5.4, -3.4, -8, 1.15], ["wolf_kill_01", 0.8, 2.6, 15], ["wolf_kill_02", 5.6, 2.2, 60], ["wolf_bones_01", -2.2, 1.6, 0],
			["wolf_bones_02", 3.0, 0.2, 80], ["wolf_bones_03", -5.4, 3.0, 30], ["wolf_tree_01", -7.2, 1.4, 25], ["wolf_tree_02", 1.6, -6.2, -10], ["wolf_post_01", -3.9, 6.0, 12], ["wolf_trap_01", -0.9, 6.0, 20],
			["wolf_trap_02", 4.2, 5.4, 140], ["wolf_lair_01", 1.2, -2.4, 0], ["boulder_03", 8.6, 0.6, 40], ["boulder_05", -8.4, -2.0, 10]],
		"beings": [["alpha_wolf", 5.5, -3.2, 40, 1.0, 2.0], ["wolf", -1.7, -0.4, 30], ["wolf", 2.6, 3.6, -100], ["wolf", 8.0, 3.6, -55]],
	},
	"ancient_ruins": {
		"from": Vector3(7.0, 10.0, 18.5), "to": Vector3(0.0, 1.2, -0.6), "ground": "gravel", "sky": Color("#5c6c70"), "sun": 3.0, "ring": 15.0,
		"lamps": [[-3.2, 2.0, 3.6, Color("#40e0c0"), 2.2, 6.0], [3.2, 2.0, 3.6, Color("#40e0c0"), 2.2, 6.0], [0.0, 3.6, -6.4, Color("#40e0c0"), 1.6, 5.0]],
		"objects": [["anc_gate_01", -1.2, 5.6, 0], ["anc_floor_01", 0, 0.4, 0, 1.1], ["anc_floor_02", -3.8, 1.2, 8], ["anc_floor_02", 3.9, 0.6, 95], ["anc_stairs_01", 0, -5.4, 0], ["anc_altar_01", 0, -5.0, 0, 1.0, 1.1],
			["anc_colonnade_01", -7.0, -1.6, 78], ["anc_colonnade_02", 7.2, -1.8, -80], ["anc_statue_01", -3.9, -5.0, 14], ["anc_statue_02", 4.6, -4.6, -22], ["anc_obelisk_01", -8.4, 5.0, 15], ["anc_obelisk_02", 8.0, 4.8, -20],
			["anc_brazier_01", -3.3, 3.4, 0], ["anc_brazier_01", 3.3, 3.4, 45], ["anc_tomb_01", -4.4, 1.4, 70], ["anc_tomb_02", 4.4, 1.0, -55], ["anc_rubble_01", -5.8, 6.2, 0], ["anc_rubble_02", 5.4, 5.4, 30],
			["ruin_wall_02", -4.6, -8.6, 10], ["ruin_wall_03", 5.2, -8.8, -8], ["ore_crystal_01", 8.2, 1.6, 0], ["ore_ancient_02", -2.2, -2.0, 30]],
		"beings": [["ancient_guardian", 1.3, 0.8, 18, 1.0, 0.08], ["forest_skeleton", -2.6, 2.6, 30], ["forest_skeleton", 2.7, -1.4, -20]],
	},
	"forest_cave": {
		"from": Vector3(4.6, 4.6, 17.5), "to": Vector3(0.1, 1.9, -1.0), "ground": "dirt", "sky": Color("#4c585e"), "sun": 2.7, "ring": 14.0,
		"lamps": [[1.05, 1.7, 1.4, Color("#ffb060"), 3.0, 7.0], [-4.6, 1.5, 4.0, Color("#ffb060"), 1.8, 4.0], [5.6, 0.8, 1.6, Color("#40d8c0"), 1.4, 4.0]],
		"objects": [["cave_entrance_01", 0, -2.8, 0], ["cave_wall_01", -7.4, -0.4, 35], ["cave_wall_02", 7.6, -0.6, -38], ["cave_wall_03", 9.4, 3.6, -70], ["cave_wall_01", -9.6, 3.6, 72], ["cave_arch_01", -6.6, 3.0, 50],
			["cave_rails_01", 0, 1.6, 90], ["cave_rails_01", 0, 4.6, 90], ["cave_rails_02", 0, 7.6, -90], ["cave_rails_01", 0, -1.4, 90], ["cave_cart_01", 0, 3.4, 90, 1.0, 0.16], ["cave_cart_02", 2.4, 6.6, 20, 0.95], ["cave_dig_01", -2.9, 4.4, 15],
			["cave_spikes_01", 3.4, 2.2, 0], ["cave_spikes_02", -3.3, 1.6, 0], ["cave_spikes_03", 6.2, 1.0, 0, 0.8], ["cave_web_01", 6.4, 4.4, -35], ["cave_web_02", -7.8, 6.4, 40, 0.9], ["cave_eggs_01", 5.0, 6.0, 0], ["cave_eggs_02", 7.8, 6.2, 60],
			["cave_frame_02", -4.4, 7.4, 25], ["ore_copper_01", 3.0, 4.3, 0], ["ore_iron_02", -5.0, 5.4, 60], ["ore_coal_01", -2.2, 6.9, 0], ["glowcap_01", 5.3, 2.1, 0], ["glowcap_02", 5.9, 1.9, 0], ["glowcap_03", 4.7, 1.6, 0]],
		"beings": [["giant_spider", 4.2, 5.0, 10]],
	},
	"ancient_forest_shrine": {
		"from": Vector3(6.8, 7.6, 19.5), "to": Vector3(0.0, 2.6, -1.0), "ground": "mud", "sky": Color("#3c3c46"), "sun": 2.2, "ring": 16.0, "dead": true,
		"lamps": [[0.1, 2.3, -5.9, Color("#ff3040"), 4.0, 8.0], [0, 2.4, -1.2, Color("#ff3040"), 1.6, 6.0], [-3.3, 1.6, 6.4, Color("#ffa050"), 2.0, 5.0], [3.6, 1.6, 6.4, Color("#ff3040"), 1.8, 5.0]],
		"objects": [["shrine_tree_01", 0, -7.4, 0, 1.25], ["shrine_dais_01", 0, 0.6, 0], ["shrine_altar_01", 0, -2.2, 0, 0.9, 0.06], ["shrine_gate_01", 0, 7.6, 0], ["shrine_monolith_01", -5.6, 2.6, 60], ["shrine_monolith_02", -5.4, -1.8, 35], ["shrine_monolith_03", 5.5, -1.6, -35],
			["shrine_monolith_02", 5.8, 2.6, -60], ["shrine_monolith_03", -3.6, -5.0, 25], ["shrine_monolith_01", 3.7, -5.0, -25], ["shrine_roots_01", -7.4, 0.4, 20], ["shrine_roots_02", 7.4, 0.6, 130], ["shrine_roots_03", 7.2, -4.4, 0], ["shrine_roots_03", -7.0, -5.0, 50],
			["shrine_roots_01", 4.8, 5.6, 200], ["shrine_pods_01", -3.4, 4.9, 0], ["shrine_pods_02", 6.6, 4.6, 40], ["shrine_pods_01", 2.6, -5.8, 80], ["shrine_lantern_01", -4.1, 6.6, 0], ["shrine_lantern_02", 2.8, 6.4, 0],
			["shrine_offering_01", -2.9, 7.8, 25], ["shrine_offering_02", 3.4, 8.0, -20]],
		"beings": [["hero", 0.3, 5.4, 175]],
	},
	"bear_territory": {
		"from": Vector3(6.0, 6.0, 15.5), "to": Vector3(0.0, 1.0, -1.0), "ground": "forest_floor", "sky": Color("#56666c"), "sun": 3.0, "ring": 12.0,
		"lamps": [],
		"objects": [["cave_arch_01", -1.0, -5.4, 4, 1.0], ["boulder_large_02", -5.6, -5.4, 40, 1.15], ["boulder_large_04", 3.6, -6.0, 120, 1.2], ["boulder_large_01", -1.2, -8.0, 10, 1.5], ["rock_cluster_03", 6.6, -3.6, 70], ["wolf_lair_01", -1.0, -4.6, 0, 1.15],
			["wolf_kill_01", 3.2, 1.4, 35], ["wolf_bones_02", -3.6, 1.8, 10], ["wolf_bones_03", 1.2, -2.0, 140], ["wolf_tree_01", -7.2, 0.6, 200], ["wolf_tree_02", 7.4, 2.8, 70], ["log_03", -4.6, 5.0, 25], ["stump_broken_02", 5.4, 5.8, 0],
			["berry_bush_01", 8.2, 0.4, 0], ["berry_bush_02", -8.4, 3.8, 0], ["boulder_05", -8.2, -2.6, 30]],
		"beings": [["giant_bear", 0.6, 0.2, 25], ["bear", -5.2, 3.2, 70]],
	},
	"bandit_hideout": {
		"from": Vector3(6.0, 7.0, 16.5), "to": Vector3(0.0, 1.0, -0.6), "ground": "dirt", "sky": Color("#5a686c"), "sun": 3.0, "ring": 12.5,
		"lamps": [],
		"objects": [["gob_firepit_01", 0, 0.6, 0], ["hut_02", -0.4, -6.6, 0], ["gob_tent_01", -6.2, -2.2, 62], ["gob_tent_02", 6.2, -2.4, -60], ["gob_tent_03", -6.0, 3.6, 110], ["crates_01", 4.4, -5.6, 20], ["crates_02", 5.4, 2.6, 75], ["crates_03", -3.8, -5.0, -15],
			["log_pile_01", 7.8, 1.0, 90], ["log_03", 0.6, 3.4, 8, 0.6], ["log_04", -2.6, 1.4, 70, 0.55], ["haystack_01", -8.4, 0.6, 0, 0.8], ["gob_rack_01", 3.2, 5.6, 25], ["fence_01", -7.6, 7.0, 35], ["fence_02", -5.0, 8.6, 25], ["fence_03", 5.6, 8.4, -25], ["fence_01", 8.0, 6.6, -40],
			["gob_spikes_01", -3.4, 10.2, 12], ["gob_spikes_02", 3.6, 10.2, -10], ["cave_cart_02", 8.6, -4.6, -50, 0.95]],
		"beings": [["forest_bandit", -2.0, 2.4, 40], ["forest_bandit", 2.4, 1.6, -60], ["forest_bandit", 0.4, -2.6, 0]],
	},
	"old_battlefield": {
		"from": Vector3(6.5, 9.0, 20.0), "to": Vector3(0.0, 1.0, -1.5), "ground": "dirt", "sky": Color("#5c6468"), "sun": 2.8, "ring": 16.5,
		"lamps": [],
		"objects": [["war_ram_01", -6.6, -3.6, 18, 1.15], ["war_catapult_01", 7.2, -4.6, -28, 1.15], ["war_spears_01", 0.4, 0.4, 0, 1.1], ["war_spears_01", -3.4, 4.6, 130], ["war_spears_01", 5.4, 1.6, 220, 0.9], ["war_shields_01", 2.4, 5.6, -6, 1.1], ["war_shields_01", -8.2, 1.6, 55],
			["war_banner_02", 0.6, -5.6, 0, 1.15], ["war_banner_01", -4.4, 8.6, 10], ["war_banner_01", 9.6, 3.6, -15], ["war_graves_01", -5.6, -9.4, 8], ["war_mantlet_01", 9.6, 0.2, -40], ["war_drum_01", 3.8, -9.0, -12], ["war_beacon_01", -11.2, -6.4, 10],
			["gob_bones_01", -0.8, 3.4, 30], ["gob_bones_02", 4.4, -1.6, 70], ["war_banner_01", -1.8, -10.6, 0], ["gob_spikes_01", 7.0, 9.4, -20], ["gob_spikes_02", -8.6, 8.2, 25], ["snag_02", 11.6, -8.0, 0, 0.9], ["snag_04", -12.0, 4.6, 0, 0.8]],
		"beings": [["forest_skeleton", -2.4, 1.8, 30], ["forest_skeleton", 3.2, 2.8, -40], ["forest_skeleton", -4.6, 0.8, 80], ["forest_skeleton", 2.4, -3.2, -10], ["forest_skeleton", -2.6, -4.6, 20], ["forest_skeleton", 6.6, 6.8, -60]],
	},
	"witch_hollow": {
		"from": Vector3(6.0, 7.2, 17.5), "to": Vector3(0.0, 1.8, -1.4), "ground": "mud", "sky": Color("#404a44"), "sun": 2.3, "ring": 14.0, "dead": true,
		"lamps": [[-0.4, 2.6, -3.6, Color("#ffb060"), 2.2, 6.0], [1.2, 1.7, 1.4, Color("#6cd050"), 2.4, 6.0], [-4.4, 0.9, 6.6, Color("#ffb060"), 1.4, 4.0], [5.8, 2.0, -4.4, Color("#40e0c0"), 1.4, 5.0], [0.0, 1.6, 8.2, Color("#40e0c0"), 1.0, 4.0]],
		"objects": [["hex_hut_01", -0.2, -6.0, 6, 1.1], ["hex_cauldron_01", 1.2, 1.2, 0, 1.1], ["hex_effigy_01", -6.2, 2.0, 35, 1.15], ["hex_effigy_02", 6.8, 0.4, -30, 1.1], ["hex_charms_01", 0, 8.0, 0, 1.15], ["hex_drying_01", -6.4, -4.4, 42], ["hex_bottles_01", 5.6, -5.0, 0, 1.15],
			["hex_masks_01", -4.4, 6.0, 20], ["hex_altar_01", 4.6, 4.6, -30], ["hex_effigy_02", -9.2, -1.4, 60, 0.9], ["giant_cap_01", 8.6, -2.6, 0, 0.8], ["giant_cap_03", -8.4, 4.8, 60, 0.7], ["nightshade_01", 2.8, -2.2, 0], ["nightshade_02", -2.8, 3.6, 0], ["bloodroot_01", 7.2, 3.4, 0], ["snag_04", -9.0, -6.6, 0]],
		"beings": [["corrupted_treant", -3.6, -0.6, 30], ["corrupted_treant", 7.8, -7.4, -20], ["giant_spider", 3.2, -1.0, -40], ["giant_spider", -1.6, 4.2, 10], ["giant_spider", 8.4, 6.0, -70]],
	},
	"forsaken_hamlet": {
		"from": Vector3(6.5, 9.0, 20.0), "to": Vector3(0.0, 1.0, -1.2), "ground": "dirt", "sky": Color("#5c6a6c"), "sun": 3.0, "ring": 16.5,
		"lamps": [[0, 1.7, -8.4, Color("#ffb060"), 2.2, 6.0], [7.4, 1.2, -2.4, Color("#ff7a30"), 1.6, 4.5], [-6.0, 0.7, 6.4, Color("#ff7a30"), 1.4, 4.0]],
		"objects": [["folk_chapel_01", 0.2, -7.6, 0, 1.2], ["folk_mill_01", -8.2, -3.8, 28, 1.1], ["folk_oven_01", 7.6, -3.6, -28], ["folk_cellar_01", 10.4, 3.2, -62], ["folk_wagon_02", -1.2, 5.4, 12], ["folk_pottery_01", -6.6, 5.4, 25], ["well_01", 0.8, 0.8, 0], ["folk_pillory_01", 4.6, 5.2, -22],
			["folk_dovecote_01", -4.2, -0.4, 0], ["old_cottage_02", 6.6, -9.2, -20, 0.95], ["folk_smoker_01", -6.8, -10.0, 24], ["folk_trough_01", 3.6, 1.4, -10], ["fence_01", -11.6, 2.6, 80], ["fence_02", -9.8, 8.6, 40], ["fence_03", 8.8, 9.0, -35], ["fence_01", 3.6, 11.4, -8], ["crates_01", 4.4, -3.6, 20], ["haystack_01", -11.0, -0.4, 0, 0.9]],
		"beings": [["forest_bandit", -2.2, 2.4, 40], ["forest_bandit", 2.4, 3.4, -50], ["forest_bandit", 5.2, -1.2, -20], ["forest_bandit", -5.2, 2.2, 60], ["forest_bandit", 1.6, 8.4, 0], ["forest_bandit", -3.4, -5.0, 20]],
	},
	"serpent_stones": {
		"from": Vector3(6.5, 8.0, 18.5), "to": Vector3(0.0, 1.4, -1.2), "ground": "gravel", "sky": Color("#54686a"), "sun": 2.8, "ring": 14.5,
		"lamps": [[-3.0, 2.8, 0.2, Color("#40e0c0"), 1.6, 5.5], [0, 2.4, -6.6, Color("#40e0c0"), 2.4, 6.5], [-2.6, 1.6, 8.0, Color("#40e0c0"), 1.8, 5.0], [2.6, 1.6, 8.0, Color("#40e0c0"), 1.8, 5.0], [8.0, 1.4, -4.4, Color("#40e0c0"), 1.6, 5.0]],
		"objects": [["lore_serpent_01", -0.8, 0.2, 0, 1.3], ["lore_moon_01", 0, -7.4, 0, 1.3], ["lore_beast_01", -5.8, 5.4, 25, 1.1], ["lore_beast_02", 5.8, 5.4, -25, 1.1], ["lore_lantern_01", -2.6, 7.6, 0], ["lore_lantern_01", 2.6, 7.6, 0], ["lore_dolmen_01", -7.8, -3.6, 45], ["lore_crystal_01", 8.0, -4.8, 0],
			["lore_sword_01", 4.4, -6.4, -20, 1.1], ["lore_spring_02", 8.2, 1.6, 0], ["lore_eye_01", -4.6, -7.2, 20], ["rune_stone_02", -9.2, 1.4, 60], ["rune_stone_01", 9.8, -1.6, -60], ["rune_marker_01", -2.4, 10.2, 10], ["rune_marker_02", 2.4, 10.2, -10], ["spirit_bloom_01", 1.8, -5.0, 0], ["moonflower_01", -2.0, -5.0, 0]],
		"beings": [["forest_skeleton", -4.6, 2.8, 40], ["forest_skeleton", 4.4, 2.8, -40], ["forest_skeleton", -2.2, -3.2, 10], ["forest_slime", 1.4, 4.6, 0], ["forest_slime", 6.2, -1.2, -60], ["forest_slime", -7.0, 0.6, 70]],
	},
}
