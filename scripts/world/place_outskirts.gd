class_name PlaceOutskirts
extends RefCounted
## What fills a great place of WorldPlaces out round its old heart (LocationLayouts), to its whole radius:
## a few "clusters" (small scenes: a second hut, a siege engine, a ring of stones; each is also where one more band of
## its folk stands, WildSpawns3D) and loose things from its "pool" between them. Keyed by the original place;
## a copy (WorldPlaces "copy") is filled the same way, with its own draws. ForestLocations builds it.
##
## pool: [model or family, weight, smallest scale, largest]; cluster: [[model or family, x, z, yaw, scale], ...]
## (+Z towards the place's middle). "heart" = radius of the old layout, "count" = loose things.

const BANDS: int = 4

const OUTSKIRTS: Dictionary = {
	"wolf_territory": {"heart": 11.0, "count": 26,
		"pool": [["wolf_bones", 4, 0.8, 1.1], ["wolf_kill", 2, 0.9, 1.1], ["wolf_tree", 2, 0.9, 1.15], ["wolf_post", 1, 0.9, 1.1], ["wolf_trap", 2, 0.9, 1.1],
			["boulder", 3, 0.8, 1.3], ["boulder_large", 2, 0.8, 1.2], ["log", 2, 0.9, 1.1], ["stump_broken", 2, 0.9, 1.1], ["giant_bones", 1, 0.6, 0.75]],
		"clusters": [
			[["wolf_den_01", 0, -1.0, 0], ["wolf_bones_02", 2.6, 1.4, 40], ["wolf_kill_01", -2.4, 1.8, 15], ["boulder_large", 3.6, -2.2, 0, 0.9]],
			[["wolf_howl_01", 0, -0.6, 0, 1.05], ["wolf_bones_01", 2.2, 1.6, 80], ["wolf_tree_02", -3.0, -0.4, 30]],
			[["wolf_lair_01", 0, 0, 0], ["wolf_kill_02", 2.4, 1.8, 60], ["wolf_post_01", -2.6, 2.2, 10], ["stump_broken", 3.0, -1.6, 0]],
			[["giant_bones_01", 0, 0, 30, 0.75], ["wolf_bones_03", -2.8, 1.8, 0], ["wolf_trap_01", 2.6, 2.4, 40]],
		]},
	"ancient_ruins": {"heart": 12.0, "count": 30,
		"pool": [["anc_rubble", 4, 0.8, 1.1], ["ruin_wall", 3, 0.8, 1.05], ["ruin_pillar", 3, 0.85, 1.1], ["anc_obelisk", 1, 0.85, 1.0], ["anc_statue", 1, 0.9, 1.0],
			["anc_tomb", 2, 0.9, 1.0], ["ruin_arch", 1, 0.9, 1.0], ["rune_stone", 2, 0.8, 1.0], ["mossy_stone", 2, 0.9, 1.2], ["ore_ancient", 1, 0.9, 1.0],
			["lost_wall", 2, 0.9, 1.0], ["lost_cistern", 1, 0.9, 1.0]],
		"clusters": [
			[["anc_colonnade_01", 0, -1.0, 0], ["anc_rubble_01", 2.8, 1.6, 30], ["anc_brazier_01", -2.6, 1.8, 0]],
			[["anc_tomb_01", -2.4, 0, 90], ["anc_tomb_02", 2.4, 0, -90], ["anc_obelisk_01", 0, -3.2, 0, 0.9]],
			[["lost_tower_01", 0, -1.4, 0, 0.9], ["ruin_pillar_02", 3.4, 1.2, 0], ["anc_rubble_02", -3.0, 1.8, 60]],
			[["anc_statue_02", 0, -0.8, 0], ["anc_floor_02", 0, 1.2, 0, 0.9], ["anc_brazier_01", 2.4, 1.4, 0], ["ore_crystal_01", -2.6, 1.2, 0]],
		]},
	"forest_cave": {"heart": 11.0, "count": 24,
		"pool": [["crates", 3, 0.9, 1.05], ["cave_rails", 1, 1.0, 1.0], ["cave_cart", 1, 0.9, 1.0], ["cave_frame", 1, 0.9, 1.0], ["cave_spikes", 2, 0.7, 1.0],
			["cave_web", 1, 0.8, 1.0], ["boulder_large", 3, 0.8, 1.3], ["rock_cluster", 2, 0.8, 1.1], ["log_pile", 1, 0.9, 1.0], ["camp_stuff", 2, 0.9, 1.0],
			["ore_copper", 1, 0.9, 1.0], ["ore_iron", 1, 0.9, 1.0], ["ore_coal", 1, 0.9, 1.0]],
		"clusters": [
			[["camp_tent_01", 0, -1.4, 0], ["camp_fire_01", 0, 1.6, 0], ["crates_02", 2.8, -0.4, 30], ["camp_seat_01", -2.4, 1.6, 70]],
			[["cave_dig_01", 0, -0.8, 0], ["cave_cart_02", 2.6, 1.0, 40], ["ore_iron_01", -2.4, 0.8, 0], ["cave_rails_01", 0, 2.4, 90]],
			[["lost_leanto_01", 0, -0.8, 0], ["crates_01", 2.8, 1.4, 15], ["cave_frame_01", -3.0, 1.2, 80, 0.9]],
			[["cave_eggs_01", 0, 0, 0], ["cave_web_02", -2.2, -1.2, 30], ["cave_spikes_02", 2.4, 0.8, 0]],
		]},
	"ancient_forest_shrine": {"heart": 12.0, "count": 26,
		"pool": [["shrine_monolith", 3, 0.75, 0.95], ["shrine_roots", 3, 0.8, 1.0], ["shrine_pods", 2, 0.8, 1.0], ["shrine_lantern", 1, 0.9, 1.0],
			["shrine_offering", 1, 0.9, 1.0], ["rune_stone", 1, 0.8, 1.0], ["dead_bush", 2, 0.9, 1.2], ["giant_roots", 1, 0.7, 0.8], ["snag", 2, 0.9, 1.1], ["lost_wayside", 1, 0.9, 1.0]],
		"clusters": [
			[["shrine_pods_01", 0, 0, 0], ["shrine_monolith_01", -3.0, -1.6, 40, 0.8], ["shrine_monolith_02", 3.0, -1.6, -40, 0.8], ["shrine_monolith_03", 0, -3.4, 0, 0.8]],
			[["shrine_roots_01", 0, -0.6, 0], ["shrine_lantern_02", 2.2, 1.6, 0], ["shrine_offering_02", -2.0, 1.4, 20]],
			[["lost_tomb_01", 0, -1.6, 0, 0.9], ["shrine_pods_02", 3.0, 1.4, 30], ["dead_bush", -2.8, 1.6, 0]],
			[["shrine_monolith_02", -1.6, 0, 20, 0.85], ["shrine_monolith_03", 1.6, 0, -20, 0.85], ["shrine_lantern_01", 0, 1.6, 0]],
		]},
	"bear_territory": {"heart": 10.0, "count": 22,
		"pool": [["boulder_large", 3, 0.8, 1.3], ["rock_cluster", 2, 0.8, 1.1], ["wolf_bones", 2, 0.8, 1.1], ["wolf_kill", 1, 0.9, 1.0], ["log", 2, 0.9, 1.1],
			["stump_broken", 2, 0.9, 1.1], ["berry_bush", 3, 0.9, 1.2], ["giant_log", 1, 0.6, 0.7], ["wolf_tree", 1, 0.9, 1.1], ["dell_burrow", 1, 0.9, 1.0]],
		"clusters": [
			[["cave_arch_01", 0, -1.4, 0, 0.9], ["boulder_large_02", -3.2, -1.6, 40], ["wolf_lair_01", 0, -0.8, 0], ["wolf_bones_02", 2.4, 1.4, 20]],
			[["dell_bees_01", 0, -0.6, 0], ["berry_bush_01", 2.4, 1.0, 0], ["berry_bush_02", -2.4, 1.2, 0], ["log_03", 0, 2.4, 80, 0.8]],
			[["giant_log_01", 0, 0, 20, 0.65], ["wolf_kill_01", 2.4, 2.0, 40], ["stump_broken_02", -3.0, 1.6, 0]],
			[["lost_lookout_01", 0, -0.6, 0], ["boulder_large_04", 3.0, 0.4, 60, 0.9], ["wolf_bones_03", -2.4, 1.6, 0]],
		]},
	"bandit_hideout": {"heart": 11.0, "count": 28,
		"pool": [["crates", 3, 0.9, 1.05], ["log_pile", 1, 0.9, 1.0], ["haystack", 1, 0.8, 0.9], ["fence", 3, 1.0, 1.0], ["camp_stuff", 2, 0.9, 1.0],
			["camp_rack", 1, 0.9, 1.0], ["camp_bedroll", 2, 1.0, 1.0], ["camp_cage", 1, 0.9, 1.0], ["old_cart", 1, 0.9, 1.0], ["camp_target", 1, 1.0, 1.0], ["gob_spikes", 2, 0.9, 1.0]],
		"clusters": [
			[["gob_firepit_01", 0, 0.6, 0], ["gob_tent_02", -2.6, -2.2, 50], ["gob_tent_01", 2.8, -2.0, -45], ["crates_03", 3.2, 1.8, 20]],
			[["crates_01", 0, -0.6, 0], ["crates_02", 2.0, 0.2, 40], ["cave_cart_02", -2.4, 0.6, 70, 0.95], ["camp_stuff_01", 0, 2.0, 0]],
			[["lost_lookout_01", 0, -0.8, 0], ["camp_bedroll_01", 2.4, 1.8, 30], ["camp_fire_02", -2.0, 2.0, 0]],
			[["camp_cage_01", 0, -0.6, 0], ["camp_target_01", 2.8, 0.4, -30], ["camp_rack_01", -2.8, 0.6, 50]],
		]},
	"old_battlefield": {"heart": 14.0, "count": 34,
		"pool": [["war_spears", 3, 0.9, 1.1], ["war_shields", 2, 0.9, 1.05], ["war_banner", 2, 0.9, 1.05], ["war_graves", 2, 0.9, 1.0], ["war_mantlet", 1, 0.9, 1.0],
			["gob_bones", 3, 0.9, 1.1], ["war_rack", 1, 0.9, 1.0], ["lost_wall", 2, 0.9, 1.0], ["war_drum", 1, 0.9, 1.0], ["snag", 2, 0.85, 1.05], ["old_cart", 1, 0.9, 1.0], ["gob_spikes", 2, 0.9, 1.0]],
		"clusters": [
			[["war_catapult_01", 0, -1.0, 0, 1.05], ["war_mantlet_01", 3.4, 1.4, -30], ["war_spears_01", -3.0, 1.6, 40]],
			[["war_pavilion_01", 0, -1.4, 0], ["war_table_01", 0, 1.6, 0], ["war_banner_02", 3.0, -0.6, 0]],
			[["war_beacon_01", 0, -0.6, 0], ["war_graves_01", 2.8, 1.4, 20], ["war_shields_01", -2.8, 1.2, 60]],
			[["lost_knight_01", 0, -2.4, 0, 0.8], ["gob_bones_01", 3.2, 2.0, 0], ["war_banner_01", -3.4, 1.0, 0]],
		]},
	"witch_hollow": {"heart": 11.0, "count": 26,
		"pool": [["hex_effigy", 2, 0.9, 1.05], ["hex_charms", 1, 0.9, 1.0], ["hex_drying", 1, 0.9, 1.0], ["hex_bottles", 1, 0.9, 1.0], ["hex_masks", 1, 0.9, 1.0],
			["giant_cap", 2, 0.6, 0.8], ["nightshade", 2, 0.9, 1.1], ["bloodroot", 1, 0.9, 1.0], ["snag", 2, 0.9, 1.05], ["dead_bush", 2, 0.9, 1.2], ["old_grave", 1, 0.8, 0.9]],
		"clusters": [
			[["hex_hut_01", 0, -1.6, 0, 0.95], ["hex_cauldron_01", 0, 1.8, 0], ["hex_drying_01", 3.0, 0.2, -40]],
			[["hex_ring_01", 0, 0, 0], ["hex_effigy_01", -2.8, -1.4, 30], ["hex_effigy_02", 2.8, -1.4, -30]],
			[["hex_altar_01", 0, -0.6, 0], ["hex_bottles_01", 2.4, 1.0, 0], ["giant_cap_02", -2.6, 0.6, 0, 0.7]],
			[["old_gibbet_01", 0, -0.4, 0], ["hex_masks_01", 2.2, 1.4, 20], ["old_grave_02", -2.2, 1.4, 0, 0.85]],
		]},
	"forsaken_hamlet": {"heart": 14.0, "count": 32,
		"pool": [["fence", 4, 1.0, 1.0], ["haystack", 2, 0.8, 0.95], ["crates", 2, 0.9, 1.0], ["folk_trough", 1, 0.9, 1.0], ["folk_wagon", 1, 0.95, 1.0],
			["folk_stall", 1, 0.95, 1.0], ["folk_millstones", 1, 0.9, 1.0], ["log_pile", 2, 0.9, 1.0], ["old_cart", 1, 0.9, 1.0], ["old_scarecrow", 1, 0.95, 1.0],
			["folk_pottery", 1, 0.9, 1.0], ["camp_hives", 1, 0.9, 1.0], ["lost_wall", 2, 0.9, 1.0], ["lost_wayside", 1, 0.9, 1.0]],
		"clusters": [
			[["old_cottage_01", 0, -1.6, 0], ["fence_02", -3.4, 1.6, 20], ["haystack_02", 3.2, 1.0, 0, 0.85]],
			[["lost_burnt_01", 0, -1.6, 0, 0.95], ["crates_02", 3.2, 1.6, 30], ["log_pile_02", -3.2, 1.4, 80]],
			[["hut_01", 0, -1.4, 0], ["folk_trough_01", 2.4, 1.6, 10], ["fence_03", -3.0, 1.8, -20]],
			[["old_cottage_03", 0, -1.6, 0, 0.95], ["folk_wagon_01", 3.0, 1.0, 30], ["old_scarecrow_01", -2.8, 1.4, 0]],
		]},
	"serpent_stones": {"heart": 12.0, "count": 28,
		"pool": [["rune_stone", 3, 0.8, 1.0], ["rune_marker", 2, 0.9, 1.0], ["rune_cairn", 2, 0.9, 1.0], ["standing_stone", 3, 0.8, 1.1], ["lore_lantern", 1, 0.9, 1.0],
			["mossy_stone", 2, 0.9, 1.2], ["spirit_bloom", 1, 0.9, 1.0], ["moonflower", 1, 0.9, 1.0], ["lore_crystal", 1, 0.8, 0.9]],
		"clusters": [
			[["standing_stone_01", 0, -3.4, 0], ["standing_stone_02", 3.0, -1.4, 50], ["standing_stone_03", 2.8, 2.0, 110], ["standing_stone_01", -2.8, 2.0, 200], ["standing_stone_02", -3.0, -1.4, 290]],
			[["lore_beast_01", -2.6, -0.6, 25], ["lore_beast_02", 2.6, -0.6, -25], ["lore_lantern_01", 0, 1.6, 0]],
			[["lore_dolmen_02", 0, -0.8, 0], ["rune_cairn_01", 2.6, 1.2, 0], ["rune_marker_03", -2.4, 1.4, 10]],
			[["lore_crystal_01", 0, -0.4, 0, 0.9], ["rune_stone_03", 2.4, 1.2, 30], ["spirit_bloom_02", -2.0, 1.4, 0]],
		]},
}
