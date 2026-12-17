class_name BlightLayouts
extends RefCounted
## The glades of the Corrupted Forest on the way to the Guardian, in the form of LocationLayouts. Every one is the seat
## of an Elder Treant with its Blighted Treants (data/spawns/blight_*), except the Wardens' Rest at the beginning.
## What grows between them is up to ForestBlight.

const GREEN: Color = GuardianLayouts.GREEN

## The road goes in under arches of thorn roots; the first Elder Treant keeps watch there.
const GATE: Dictionary = {
	"from": Vector3(6.0, 9.0, 27.0), "to": Vector3(0.0, 3.0, -2.0), "ground": "mud", "sky": Color("#3c4a46"), "sun": 2.0, "ring": 23.0, "dead": true,
	"lamps": [[-5.0, 1.2, 11.0, GREEN, 2.4, 7.0], [5.2, 1.2, 10.0, GREEN, 2.4, 7.0], [-6.2, 2.0, -11.0, GREEN, 2.4, 8.0], [6.4, 2.0, -11.0, GREEN, 2.4, 8.0], [13.0, 1.4, -1.0, GREEN, 2.2, 7.0]],
	"objects": [["boss_rib_01", -6.6, 12.6, 82, 0.95, -0.3], ["boss_rib_02", 6.6, 12.2, -84, 0.95, -0.3], ["boss_rib_03", -7.4, -11.0, 96, 1.15, -0.3], ["boss_rib_01", 7.4, -11.4, -94, 1.1, -0.3],
		["bramble_01", -10.6, 13.6, 20, 1.2], ["bramble_02", 10.8, 13.2, 80, 1.2], ["bramble_03", -12.0, -8.4, 130, 1.3], ["bramble_01", 12.2, -8.0, 200, 1.3], ["bramble_02", -15.4, 3.0, 60, 1.2],
		["boss_warden_02", -9.4, 4.6, 70], ["boss_warden_01", 9.8, 4.4, -70], ["boss_pods_01", -4.6, 10.4, 0, 1.2], ["boss_pods_02", 5.0, 9.4, 50, 1.2], ["boss_pods_02", 13.2, -1.2, 10, 1.5],
		["boss_roots_01", -12.6, -2.6, 10, 1.3], ["boss_roots_02", 14.6, -5.0, 190, 1.3], ["boss_relic_02", 4.4, -5.6, 0, 1, 0.1], ["boss_relic_01", -4.8, 1.6, 40, 1, 0.1], ["boss_relic_03", 6.4, 0.2, 110, 1, 0.1],
		["blight_snag_03", -15.6, 9.6, 30, 1.1], ["blight_snag_01", 16.4, 7.4, 120, 1.0], ["blightwood_03", -17.6, -8.0, 60, 1.0], ["blightwood_01", 18.0, -10.6, 10, 1.0], ["blight_caps_02", -3.8, -8.6, 0, 1.3], ["blight_caps_01", 3.9, 5.0, 0, 1.3]],
	"beings": [["elder_treant", 0.6, -4.6, 8], ["blighted_treant", -6.6, -3.6, 30], ["blighted_treant", 8.2, -2.6, -40]],
}

## The last guard of the old people: they fell here, and nothing has moved since.
const REST: Dictionary = {
	"from": Vector3(6.0, 8.0, 20.0), "to": Vector3(0.0, 1.5, -1.0), "ground": "moss", "sky": Color("#43524c"), "sun": 2.2, "ring": 18.0, "dead": true,
	"lamps": [[0.0, 1.6, -5.4, Color("#40e0c0"), 2.4, 7.0], [-7.6, 1.0, 5.0, GREEN, 2.0, 6.0], [8.0, 1.0, -3.6, GREEN, 2.0, 6.0]],
	"objects": [["boss_warden_01", -7.4, -5.6, 40], ["boss_warden_02", 7.6, -6.2, -40], ["boss_warden_02", -9.4, 2.4, 80], ["anc_tomb_02", -4.4, 4.4, 60], ["anc_tomb_01", 4.8, 4.2, -55], ["anc_rubble_01", 8.6, 3.4, 20],
		["rune_stone_01", 0.0, -6.6, 0, 1.1], ["anc_brazier_01", -2.8, -5.4, 20, 1.1], ["anc_brazier_01", 2.8, -5.4, -20, 1.1], ["boss_relic_01", -5.6, -0.6, 20, 1, 0.1], ["boss_relic_02", 5.8, -1.2, 70, 1, 0.1],
		["war_shields_01", -4.8, 8.6, 30], ["war_banner_01", 4.4, 8.4, -10], ["boss_pods_02", -8.0, 5.4, 0, 1.2], ["boss_pods_01", 8.4, -3.2, 90, 1.1], ["bramble_02", 11.8, -8.6, 30, 1.1], ["bramble_03", -12.4, -6.0, 140, 1.1],
		["forest_bloom_01", 3.6, 1.4, 30, 1.15], ["forest_bloom_03", -6.6, 8.0, 80, 1.15]],
	"beings": [],
}

## Sap that should have fed the trees has gathered in pools.
const POOLS: Dictionary = {
	"from": Vector3(7.0, 9.0, 22.0), "to": Vector3(0.0, 1.5, -1.0), "ground": "mud", "sky": Color("#3c4a46"), "sun": 2.0, "ring": 19.0, "dead": true,
	"lamps": [[-5.6, 1.2, -4.0, GREEN, 3.2, 8.0], [6.0, 1.2, 2.6, GREEN, 3.2, 8.0], [4.0, 1.2, -9.4, GREEN, 2.8, 7.0], [-8.4, 1.2, 6.4, GREEN, 2.4, 7.0]],
	"objects": [["boss_pool_01", -5.6, -4.0, 20, 1.15, 0.08], ["boss_pool_02", 6.4, 2.6, 200, 1.2, 0.08], ["boss_pool_02", 4.2, -9.6, 100, 0.9, 0.08], ["boss_pool_01", -8.6, 6.6, 60, 0.8, 0.08],
		["blightwood_02", 11.6, -7.2, 200, 1.15], ["boss_roots_01", -11.2, -0.6, 10, 1.4], ["boss_roots_03", 12.2, 3.0, 160, 1.3], ["boss_pods_01", -2.2, -8.8, 0, 1.3], ["boss_pods_02", 2.6, 6.6, 40, 1.2], ["boss_pods_01", 9.8, -2.0, 200, 1.3],
		["blight_snag_02", -12.0, -8.8, 50, 1.1], ["blight_snag_03", -3.8, -13.0, 140, 1.1], ["bramble_01", -13.2, 4.6, 70, 1.2], ["bramble_03", 8.6, 9.6, 10, 1.2], ["blight_caps_01", -3.0, 2.0, 0, 1.4], ["blight_caps_02", 1.8, -5.4, 0, 1.4]],
	"beings": [["elder_treant", 0.2, -2.0, 10], ["blighted_treant", -8.0, 1.6, 50], ["blighted_treant", 8.0, -5.4, -40]],
}

## The oldest tree of the forest, broken off and burning green inside.
const GIANT: Dictionary = {
	"from": Vector3(8.0, 9.0, 28.0), "to": Vector3(0.0, 5.0, -4.0), "ground": "mud", "sky": Color("#3c4a46"), "sun": 2.0, "ring": 21.0, "dead": true,
	"lamps": [[0.0, 2.6, 0.4, GREEN, 5.0, 12.0], [-9.4, 1.2, 3.0, GREEN, 2.4, 7.0], [9.8, 1.2, 2.4, GREEN, 2.4, 7.0]],
	"objects": [["hollow_giant_01", 0.0, -5.4, 0], ["boss_pods_01", -9.6, 3.2, 0, 1.5], ["boss_pods_02", 10.0, 2.6, 30, 1.5], ["giant_log_01", -11.4, 8.4, 60, 1.0], ["blight_snag_01", 13.6, -8.0, 60, 1.0], ["blight_snag_03", -14.2, -6.4, 200, 1.1],
		["boss_relic_03", 4.6, 6.4, 150, 1, 0.1], ["boss_relic_01", -5.2, 7.0, 20, 1, 0.1], ["bramble_02", 12.4, 8.4, 40, 1.2], ["bramble_01", -14.4, 1.2, 100, 1.2], ["blight_caps_02", -3.4, 3.0, 0, 1.6], ["blight_caps_01", 3.6, 2.6, 0, 1.6], ["blight_caps_02", 6.6, 1.0, 0, 1.4]],
	"beings": [["elder_treant", 0.6, 5.6, 5], ["blighted_treant", -8.4, 6.2, 50], ["blighted_treant", 8.6, 6.8, -40]],
}

## Everything that could not get away.
const BONES: Dictionary = {
	"from": Vector3(7.0, 9.0, 21.0), "to": Vector3(0.0, 1.5, -1.0), "ground": "mud", "sky": Color("#3c4a46"), "sun": 2.0, "ring": 18.0, "dead": true,
	"lamps": [[0.0, 1.4, -5.0, GREEN, 3.0, 8.0], [-9.4, 1.2, 2.0, GREEN, 2.2, 7.0], [9.0, 1.2, 3.4, GREEN, 2.2, 7.0]],
	"objects": [["giant_bones_01", -1.4, -5.6, 8, 1.35], ["giant_bones_02", 8.0, -4.4, 70, 1.15], ["boss_relic_03", -6.4, 3.4, 70, 1.2, 0.1], ["boss_relic_03", 5.6, 4.6, 200, 1.1, 0.1], ["boss_relic_02", -3.0, 7.4, 0, 1, 0.1],
		["boss_pods_02", -10.0, 2.2, 0, 1.4], ["boss_pods_01", 9.6, 3.6, 50, 1.3], ["boss_roots_02", -10.4, -5.6, 10, 1.3], ["bramble_01", 12.4, 0.0, 30, 1.2], ["bramble_03", -12.2, 6.6, 100, 1.1],
		["blight_snag_02", 11.4, -9.4, 30, 1.1], ["blight_snag_01", -7.6, -11.0, 150, 1.0], ["blight_caps_01", 0.8, -1.2, 0, 1.4], ["hex_effigy_02", 4.4, 9.0, -10]],
	"beings": [["elder_treant", 1.4, 1.2, 10], ["blighted_treant", -6.8, -1.0, 40], ["blighted_treant", 7.6, 0.4, -50]],
}

## A ring of thorns round the place where the blight came out of the ground.
const HEART: Dictionary = {
	"from": Vector3(7.0, 10.0, 23.0), "to": Vector3(0.0, 2.0, -1.0), "ground": "mud", "sky": Color("#3c4a46"), "sun": 2.0, "ring": 20.0, "dead": true,
	"lamps": [[0.0, 2.2, -5.2, GREEN, 4.2, 10.0], [-9.0, 1.2, 4.0, GREEN, 2.2, 7.0], [9.0, 1.2, 4.0, GREEN, 2.2, 7.0]],
	"objects": [["blightwood_04", 0.0, -8.0, 0, 1.45], ["boss_rib_02", -11.0, -7.6, 56, 1.05, -0.3], ["boss_rib_01", 11.0, -7.6, -56, 1.05, -0.3], ["boss_rib_03", -13.2, 1.6, 98, 0.95, -0.3], ["boss_rib_02", 13.2, 1.6, -98, 0.95, -0.3],
		["bramble_02", -9.6, 9.0, 10, 1.3], ["bramble_01", 9.8, 9.2, 80, 1.3], ["bramble_03", -5.8, -13.0, 40, 1.2], ["bramble_01", 6.2, -13.2, 160, 1.2], ["boss_pool_02", -4.6, -2.6, 0, 0.75, 0.08], ["boss_pool_01", 5.0, -2.2, 90, 0.75, 0.08],
		["boss_pods_01", -9.2, 4.4, 0, 1.4], ["boss_pods_02", 9.2, 4.6, 50, 1.4], ["boss_relic_01", -3.0, 7.0, 0, 1, 0.1], ["blight_caps_02", 3.2, 6.2, 0, 1.5]],
	"beings": [["elder_treant", 0.0, 0.8, 0], ["blighted_treant", -7.4, 1.4, 40], ["blighted_treant", 7.4, 1.4, -40]],
}

## Old stones the thorns could not break.
const CIRCLE: Dictionary = {
	"from": Vector3(7.0, 9.0, 21.0), "to": Vector3(0.0, 1.5, -1.0), "ground": "mud", "sky": Color("#3c4a46"), "sun": 2.0, "ring": 18.0, "dead": true,
	"lamps": [[0.0, 1.4, 0.0, Color("#40e0c0"), 2.2, 7.0], [-8.4, 1.2, -5.0, GREEN, 2.4, 7.0], [8.8, 1.2, -4.0, GREEN, 2.4, 7.0]],
	"objects": [["rune_dial_01", 0.0, -0.6, 0, 1.1], ["anc_obelisk_01", 0.0, -9.0, 0, 1.2], ["rune_stone_03", -7.0, -6.6, 42, 1.15], ["rune_stone_01", 7.0, -6.4, -42, 1.15], ["rune_stone_01", -9.6, 0.6, 88, 1.1], ["rune_stone_03", 9.6, 0.8, -88, 1.1],
		["anc_obelisk_01", -6.8, 7.2, 136, 1.05], ["boss_roots_03", 8.0, 7.2, 40, 1.2], ["boss_roots_01", -3.4, -7.2, 80, 1.1], ["boss_pods_01", -8.6, -4.2, 0, 1.3], ["boss_pods_02", 9.0, -3.6, 50, 1.3],
		["bramble_03", 12.8, 4.6, 20, 1.1], ["bramble_02", -12.6, 5.0, 120, 1.1], ["blight_snag_01", 12.0, -9.4, 0, 1.1], ["forest_bloom_02", 2.4, -7.0, 0, 1.15], ["forest_bloom_01", -4.6, 5.4, 60, 1.15]],
	"beings": [["elder_treant", 0.4, 3.2, 8], ["blighted_treant", -5.4, -2.6, 40], ["blighted_treant", 5.6, -2.8, -40]],
}
