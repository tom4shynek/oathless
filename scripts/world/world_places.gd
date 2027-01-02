class_name WorldPlaces
extends RefCounted
## The layout of Wildwood on one page: every named place, pond, path and wood
## with a character of its own. ForestTerrain levels the ground and paths here,
## ForestLocations builds the places from LocationLayouts, the spawn groups and
## the maps refer to a place by its id.
## Danger grows outwards: meadows and goblin camps round the Clearing, wolves,
## bears and bandits beyond them, then the cave, the ruins and the shrine; in the outermost
## ring the battlefield, the witches, the robbers' hamlet and the serpent's stones; beyond them, in the new lands
## west, east and south, all the great places once more, bigger and fuller. All the north is
## the Corrupted Forest (ForestBlight); at its end waits the Guardian, and behind its gate lies the Ancient Grove (GuardianHollow3D).

## id -> name, centre (x, z), radius of the levelled clearing, map icon (level_of = as high as that place),
## level = how strong what lives there is (WorldLevels; the copies far out are the harder ones).
## The goblin encampment has its own builder (ForestSettlement) and keeps its constants in ForestTerrain.
## The great places stand twice: "copy" = built like that place (its layout, ground, outskirts, folk), "flip" = mirrored.
## Round each the outskirts of PlaceOutskirts fill the clearing out to its radius.
const PLACES: Dictionary = {
	"wolf_territory": {"name": "Wolf Territory", "at": Vector2(-152.0, -128.0), "radius": 22.0, "icon": "wolf", "level": 5},
	"ancient_ruins": {"name": "Ancient Ruins", "at": Vector2(98.0, -168.0), "radius": 24.0, "icon": "ruin", "level": 6},
	"forest_cave": {"name": "Forest Cave", "at": Vector2(178.0, -44.0), "radius": 22.0, "icon": "cave", "level": 7},
	"ancient_forest_shrine": {"name": "Ancient Forest Shrine", "at": Vector2(172.0, 166.0), "radius": 24.0, "icon": "shrine", "level": 8},
	"bear_territory": {"name": "Bear Territory", "at": Vector2(-172.0, 18.0), "radius": 20.0, "icon": "bear", "level": 6},
	"bandit_hideout": {"name": "Bandit Hideout", "at": Vector2(-52.0, 172.0), "radius": 22.0, "icon": "bandit", "level": 5},
	"old_battlefield": {"name": "Old Battlefield", "at": Vector2(248.0, -262.0), "radius": 27.0, "icon": "battle", "level": 10},
	"witch_hollow": {"name": "Witches' Hollow", "at": Vector2(-272.0, -196.0), "radius": 23.0, "icon": "witch", "level": 10},
	"forsaken_hamlet": {"name": "Forsaken Hamlet", "at": Vector2(258.0, 262.0), "radius": 27.0, "icon": "hamlet", "level": 11},
	"serpent_stones": {"name": "Serpent Stones", "at": Vector2(-282.0, 104.0), "radius": 24.0, "icon": "serpent", "level": 9},
	"blight_gate": {"name": "Thorngate", "at": Vector2(140.0, -276.0), "radius": 20.0, "icon": "blight", "level": 14},
	"wardens_rest": {"name": "Wardens' Rest", "at": Vector2(140.0, -313.0), "radius": 15.0, "icon": "blight", "level_of": "blight_gate", "level": 15},
	# The three mines round home (added 2026-12-21 on free ground, nothing moved for them): copper south, iron west, coal north.
	"copper_mine": {"name": "Copper Mine", "at": Vector2(-107.0, 211.0), "radius": 20.0, "icon": "mine", "late": true, "level": 6},
	"iron_mine": {"name": "Iron Mine", "at": Vector2(-194.0, -46.0), "radius": 20.0, "icon": "mine", "late": true, "level": 6},
	"coal_mine": {"name": "Coal Mine", "at": Vector2(38.0, -215.0), "radius": 20.0, "icon": "mine", "late": true, "level": 7},
	# The new lands west, east and south of the first square: the great places once more.
	"fallen_spires": {"name": "Fallen Spires", "at": Vector2(-440.0, -250.0), "radius": 24.0, "icon": "ruin", "copy": "ancient_ruins", "flip": true, "level": 14},
	"deepdelve": {"name": "Deepdelve Cave", "at": Vector2(-448.0, -40.0), "radius": 22.0, "icon": "cave", "copy": "forest_cave", "flip": true, "level": 13},
	"field_of_crows": {"name": "Field of Crows", "at": Vector2(-436.0, 200.0), "radius": 27.0, "icon": "battle", "copy": "old_battlefield", "flip": true, "level": 16},
	"ashford": {"name": "Ashford", "at": Vector2(-430.0, 450.0), "radius": 27.0, "icon": "hamlet", "copy": "forsaken_hamlet", "flip": true, "level": 17},
	"blackroot_shrine": {"name": "Blackroot Shrine", "at": Vector2(-210.0, 480.0), "radius": 24.0, "icon": "shrine", "copy": "ancient_forest_shrine", "flip": true, "level": 15},
	"cutthroat_camp": {"name": "Cutthroat Camp", "at": Vector2(110.0, 470.0), "radius": 22.0, "icon": "bandit", "copy": "bandit_hideout", "flip": true, "level": 12},
	"crones_bog": {"name": "Crone's Bog", "at": Vector2(420.0, 480.0), "radius": 23.0, "icon": "witch", "copy": "witch_hollow", "flip": true, "level": 17},
	"adder_stones": {"name": "Adder Stones", "at": Vector2(452.0, 320.0), "radius": 24.0, "icon": "serpent", "copy": "serpent_stones", "flip": true, "level": 16},
	"grizzly_dell": {"name": "Grizzly Dell", "at": Vector2(440.0, 110.0), "radius": 20.0, "icon": "bear", "copy": "bear_territory", "flip": true, "level": 13},
	"moonfang_den": {"name": "Moonfang Den", "at": Vector2(446.0, -120.0), "radius": 22.0, "icon": "wolf", "copy": "wolf_territory", "flip": true, "level": 12},
	# Beyond the old northern edge: the Corrupted Forest, at its end the Guardian, behind its gate the Ancient Grove.
	"weeping_pools": {"name": "Weeping Pools", "at": Vector2(208.0, -404.0), "radius": 16.0, "icon": "blight", "level": 16},
	"hollow_giant": {"name": "The Hollow Giant", "at": Vector2(62.0, -410.0), "radius": 18.0, "icon": "blight", "level": 17},
	"bone_glade": {"name": "Glade of Bones", "at": Vector2(-120.0, -392.0), "radius": 15.0, "icon": "blight", "level": 18},
	"thornheart": {"name": "Thornheart", "at": Vector2(-220.0, -470.0), "radius": 17.0, "icon": "blight", "level": 19},
	"withered_circle": {"name": "Withered Circle", "at": Vector2(256.0, -508.0), "radius": 15.0, "icon": "blight", "level": 20},
	"guardian_hollow": {"name": "Guardian's Hollow", "at": Vector2(-40.0, -516.0), "radius": 20.0, "icon": "guardian", "level": 22},
	"ancient_grove": {"name": "Ancient Grove", "at": Vector2(-40.0, -553.0), "radius": 15.0, "icon": "grove", "level_of": "guardian_hollow", "level": 22},
	# The Gloamfields, east of the forest (GloamPlaces, GloamLayouts): laid out after everything else, so "late" for the forest's own passes.
	"fallow_croft": {"name": "Fallow Croft", "at": Vector2(674.0, 40.0), "radius": 44.0, "icon": "farm", "land": "gloam", "late": true, "level": 16},
	"lanternpatch": {"name": "Lanternpatch", "at": Vector2(694.0, 326.0), "radius": 44.0, "icon": "pumpkin", "land": "gloam", "late": true, "level": 17},
	"howling_lane": {"name": "Howling Lane", "at": Vector2(684.0, -150.0), "radius": 40.0, "icon": "wolf", "land": "gloam", "late": true, "level": 17},
	"orlas_kirk": {"name": "Saint Orla's Kirk", "at": Vector2(740.0, -336.0), "radius": 44.0, "icon": "kirk", "land": "gloam", "late": true, "level": 18},
	"coven_dell": {"name": "Coven Dell", "at": Vector2(664.0, 498.0), "radius": 42.0, "icon": "witch", "land": "gloam", "late": true, "level": 18},
	"slatecut_quarry": {"name": "Slatecut Quarry", "at": Vector2(654.0, -486.0), "radius": 36.0, "icon": "mine", "land": "gloam", "late": true, "level": 18},
	"hollowthorpe": {"name": "Hollowthorpe", "at": Vector2(884.0, 58.0), "radius": 50.0, "icon": "hamlet", "land": "gloam", "late": true, "level": 19},
	"grindbone_mill": {"name": "Grindbone Mill", "at": Vector2(866.0, -150.0), "radius": 42.0, "icon": "mill", "land": "gloam", "late": true, "level": 19},
	"watching_field": {"name": "The Watching Field", "at": Vector2(872.0, 262.0), "radius": 44.0, "icon": "scarecrow", "land": "gloam", "late": true, "level": 19},
	"sackcloth_camp": {"name": "Sackcloth Camp", "at": Vector2(846.0, 436.0), "radius": 46.0, "icon": "hexed", "land": "gloam", "late": true, "level": 20},
	"thornhide_pasture": {"name": "Thornhide Pasture", "at": Vector2(884.0, -396.0), "radius": 42.0, "icon": "bull", "land": "gloam", "late": true, "level": 20},
	"blackpeat_diggings": {"name": "Blackpeat Diggings", "at": Vector2(816.0, -532.0), "radius": 34.0, "icon": "mine", "land": "gloam", "late": true, "level": 20},
	"tithe_hold": {"name": "Tithe Hold", "at": Vector2(1086.0, -12.0), "radius": 64.0, "icon": "hexed", "land": "gloam", "late": true, "level": 22},
	"howe_field": {"name": "The Howe Field", "at": Vector2(1062.0, -226.0), "radius": 42.0, "icon": "howe", "land": "gloam", "late": true, "level": 21},
	"drownstone_kirk": {"name": "Drownstone Kirk", "at": Vector2(1088.0, 218.0), "radius": 44.0, "icon": "kirk", "copy": "orlas_kirk", "flip": true, "land": "gloam", "late": true, "level": 21},
	"marrow_farm": {"name": "Marrow Farm", "at": Vector2(1056.0, 398.0), "radius": 44.0, "icon": "farm", "copy": "fallow_croft", "flip": true, "land": "gloam", "late": true, "level": 21},
	"claybank_pits": {"name": "Claybank Pits", "at": Vector2(996.0, 524.0), "radius": 36.0, "icon": "mine", "land": "gloam", "late": true, "level": 21},
	"bramblewitch_hollow": {"name": "Bramblewitch Hollow", "at": Vector2(1084.0, -466.0), "radius": 42.0, "icon": "witch", "copy": "coven_dell", "flip": true, "land": "gloam", "late": true, "level": 22},
	"emberwick": {"name": "Emberwick", "at": Vector2(1290.0, 118.0), "radius": 50.0, "icon": "hamlet", "copy": "hollowthorpe", "flip": true, "land": "gloam", "late": true, "level": 23},
	"widows_mill": {"name": "Widow's Mill", "at": Vector2(1284.0, -150.0), "radius": 42.0, "icon": "mill", "copy": "grindbone_mill", "flip": true, "land": "gloam", "late": true, "level": 23},
	"old_gourd_farm": {"name": "Old Gourd Farm", "at": Vector2(1276.0, 384.0), "radius": 44.0, "icon": "pumpkin", "copy": "lanternpatch", "flip": true, "land": "gloam", "late": true, "level": 23},
	"reapers_muster": {"name": "Reapers' Muster", "at": Vector2(1268.0, -374.0), "radius": 46.0, "icon": "hexed", "copy": "sackcloth_camp", "flip": true, "land": "gloam", "late": true, "level": 24},
	"straw_parliament": {"name": "Straw Parliament", "at": Vector2(1476.0, 250.0), "radius": 44.0, "icon": "scarecrow", "copy": "watching_field", "flip": true, "land": "gloam", "late": true, "level": 24},
	"shucks_den": {"name": "Black Shuck's Den", "at": Vector2(1498.0, 56.0), "radius": 40.0, "icon": "wolf", "copy": "howling_lane", "flip": true, "land": "gloam", "late": true, "level": 25},
	"harrowhorn_pasture": {"name": "Harrowhorn Pasture", "at": Vector2(1476.0, 464.0), "radius": 42.0, "icon": "bull", "copy": "thornhide_pasture", "flip": true, "land": "gloam", "late": true, "level": 24},
	"gravelight_howe": {"name": "Gravelight Howe", "at": Vector2(1464.0, -160.0), "radius": 42.0, "icon": "howe", "copy": "howe_field", "flip": true, "land": "gloam", "late": true, "level": 25},
	"threshing_floor": {"name": "The Threshing Floor", "at": Vector2(1452.0, -452.0), "radius": 36.0, "icon": "reeve", "land": "gloam", "late": true, "level": 28},
}

## Ponds: name, centre, half axes, how deep the hollow is.
const PONDS: Array[Dictionary] = [
	{"name": "Still Pond", "at": Vector2(-20.0, 14.0), "size": Vector2(12.0, 8.5), "depth": 2.8},
	{"name": "Black Mire", "at": Vector2(-164.0, 140.0), "size": Vector2(17.0, 11.0), "depth": 2.0},
	{"name": "Silver Lake", "at": Vector2(-84.0, -184.0), "size": Vector2(23.0, 15.0), "depth": 3.2},
	{"name": "Frost Mere", "at": Vector2(-152.0, -290.0), "size": Vector2(22.0, 14.0), "depth": 3.0},
	{"name": "Mirror Tarn", "at": Vector2(290.0, 44.0), "size": Vector2(18.0, 13.0), "depth": 2.8},
	{"name": "Heron Water", "at": Vector2(-262.0, 262.0), "size": Vector2(20.0, 13.0), "depth": 2.2},
	{"name": "Moss Mere", "at": Vector2(-420.0, 90.0), "size": Vector2(19.0, 13.0), "depth": 2.6},
	{"name": "Otter Pool", "at": Vector2(400.0, 0.0), "size": Vector2(16.0, 11.0), "depth": 2.4},
	{"name": "Reed Water", "at": Vector2(-60.0, 420.0), "size": Vector2(21.0, 13.0), "depth": 2.2},
	{"name": "Willow Tarn", "at": Vector2(250.0, 420.0), "size": Vector2(19.0, 14.0), "depth": 2.8},
	{"name": "Grey Water", "at": Vector2(-410.0, 325.0), "size": Vector2(18.0, 12.0), "depth": 2.4},
]

## Woods with their own trees and undergrowth: kind (ForestScatter.region), name, centre, radius.
const WOODS: Array[Dictionary] = [
	{"kind": "autumn", "name": "Amber Wood", "at": Vector2(-52.0, -30.0), "radius": 22.0},
	{"kind": "autumn", "name": "Amber Wood", "at": Vector2(136.0, 104.0), "radius": 34.0},
	{"kind": "wolfwood", "name": "Howling Pines", "at": Vector2(-152.0, -128.0), "radius": 46.0},
	{"kind": "blight", "name": "Blighted Wood", "at": Vector2(172.0, 160.0), "radius": 42.0},
	{"kind": "mire", "name": "Black Mire", "at": Vector2(-164.0, 140.0), "radius": 38.0},
	{"kind": "birchwood", "name": "Silver Birches", "at": Vector2(-84.0, -184.0), "radius": 44.0},
	{"kind": "birchwood", "name": "Silver Birches", "at": Vector2(60.0, 200.0), "radius": 34.0},
	{"kind": "oldwood", "name": "Old Wood", "at": Vector2(98.0, -168.0), "radius": 44.0},
	{"kind": "autumn", "name": "Rustfall Wood", "at": Vector2(248.0, -262.0), "radius": 44.0},
	{"kind": "autumn", "name": "Ember Wood", "at": Vector2(292.0, 104.0), "radius": 28.0},
	{"kind": "wolfwood", "name": "Grey Pines", "at": Vector2(24.0, -300.0), "radius": 38.0},
	{"kind": "blight", "name": "Crooked Wood", "at": Vector2(-272.0, -196.0), "radius": 40.0},
	{"kind": "mire", "name": "Heron Fen", "at": Vector2(-262.0, 262.0), "radius": 38.0},
	{"kind": "birchwood", "name": "White Row", "at": Vector2(258.0, 262.0), "radius": 42.0},
	{"kind": "oldwood", "name": "Elder Wood", "at": Vector2(-282.0, 104.0), "radius": 44.0},
	{"kind": "wolfwood", "name": "Dimwood", "at": Vector2(140.0, -286.0), "radius": 46.0},
	{"kind": "oldwood", "name": "Deep Wood", "at": Vector2(-8.0, 288.0), "radius": 34.0},
	{"kind": "wolfwood", "name": "Moonfang Pines", "at": Vector2(446.0, -120.0), "radius": 52.0},
	{"kind": "oldwood", "name": "Spire Wood", "at": Vector2(-440.0, -250.0), "radius": 50.0},
	{"kind": "birchwood", "name": "Pale Birches", "at": Vector2(-470.0, 50.0), "radius": 40.0},
	{"kind": "autumn", "name": "Crowfall Wood", "at": Vector2(-436.0, 200.0), "radius": 50.0},
	{"kind": "birchwood", "name": "Ashford Birches", "at": Vector2(-430.0, 450.0), "radius": 48.0},
	{"kind": "autumn", "name": "Honey Wood", "at": Vector2(440.0, 110.0), "radius": 46.0},
	{"kind": "oldwood", "name": "Adder Wood", "at": Vector2(452.0, 320.0), "radius": 48.0},
	{"kind": "mire", "name": "Crone's Fen", "at": Vector2(420.0, 480.0), "radius": 48.0},
	{"kind": "blight", "name": "Blackroot", "at": Vector2(-210.0, 480.0), "radius": 46.0},
	{"kind": "wolfwood", "name": "Cutthroat Pines", "at": Vector2(110.0, 470.0), "radius": 46.0},
	{"kind": "mire", "name": "Reed Fen", "at": Vector2(-60.0, 420.0), "radius": 40.0},
	{"kind": "autumn", "name": "Willow Wood", "at": Vector2(250.0, 420.0), "radius": 38.0},
	{"kind": "mire", "name": "Grey Fen", "at": Vector2(-410.0, 325.0), "radius": 36.0},
	{"kind": "birchwood", "name": "Otter Birches", "at": Vector2(400.0, 0.0), "radius": 36.0},
	{"kind": "oldwood", "name": "Southern Wood", "at": Vector2(-120.0, 530.0), "radius": 40.0},
	{"kind": "wolfwood", "name": "Ridge Pines", "at": Vector2(-500.0, -130.0), "radius": 36.0},
	# Woods of their own kind (2026-12-19): tall pine halls, fern dells, windfall, black spruce.
	{"kind": "pinewood", "name": "The Tall Pines", "at": Vector2(-330.0, -60.0), "radius": 52.0},
	{"kind": "pinewood", "name": "Resin Hall", "at": Vector2(340.0, -150.0), "radius": 46.0},
	{"kind": "pinewood", "name": "Sun Pines", "at": Vector2(160.0, 380.0), "radius": 44.0},
	{"kind": "fernwood", "name": "Fern Dell", "at": Vector2(-200.0, 330.0), "radius": 42.0},
	{"kind": "fernwood", "name": "Green Hollow", "at": Vector2(380.0, 160.0), "radius": 40.0},
	{"kind": "fernwood", "name": "Bracken Wood", "at": Vector2(-360.0, -170.0), "radius": 40.0},
	{"kind": "deadfall", "name": "The Windfall", "at": Vector2(200.0, -110.0), "radius": 38.0},
	{"kind": "deadfall", "name": "Storm Wood", "at": Vector2(-470.0, 270.0), "radius": 40.0},
	{"kind": "deadfall", "name": "Broken Wood", "at": Vector2(30.0, 400.0), "radius": 34.0},
	{"kind": "darkspruce", "name": "Black Spruce", "at": Vector2(-300.0, 400.0), "radius": 44.0},
	{"kind": "darkspruce", "name": "Murkwood", "at": Vector2(470.0, -10.0), "radius": 40.0},
	{"kind": "darkspruce", "name": "Raven Wood", "at": Vector2(-230.0, -40.0), "radius": 36.0},
]

## Things seen from far away, on the hill tops of the new land: name on the map, where, and what stands there
## ([model, x, z, yaw°, scale] round it). "fire" = a fire burns on top of that part (a beacon).
const LANDMARKS: Array[Dictionary] = [
	{"name": "The Elder Oak", "at": Vector2(-184.0, 404.0), "parts": [["elder_01", 0, 0, 30, 2.5],
		["standing_stone", -10.5, 7.0, 20, 1.3], ["old_grave", 8.5, 9.0, -15, 1.0], ["rune_cairn", -8.0, -10.0, 0, 1.2]]},
	{"name": "Beacon Tower", "at": Vector2(282.0, -66.0), "fire": 4, "parts": [["lost_tower_01", 0, 0, 15, 2.3],
		["lost_wall", 10.5, 4.0, 70, 1.3], ["lost_wall", -8.5, 9.0, -40, 1.3], ["crates", 6.5, -8.0, 10, 1.0], ["war_beacon_01", -8.0, -7.0, 30, 1.4]]},
	{"name": "The Old Stones", "at": Vector2(362.0, 226.0), "ring": 11, "ring_radius": 12.5, "stone_scale": 2.4, "parts": [["lore_dolmen_02", 0, 0, 0, 1.7]]},
]


## The rocky hill the cave opens in: centre and half axes (it ends in a cliff just behind the entrance).
const CRAG_C: Vector2 = Vector2(178.0, -72.0)
const CRAG_R: Vector2 = Vector2(31.0, 19.5)
## Every such hill: the first cave's and Deepdelve's.
const CRAGS: Array[Vector4] = [Vector4(178.0, -72.0, 31.0, 19.5), Vector4(-448.0, -68.0, 31.0, 19.5)]

## The main road first (south to north), then the side paths to the places.
const PATHS: Array[Array] = [
	[Vector2(30, 566), Vector2(22, 540), Vector2(36, 506), Vector2(28, 474), Vector2(38, 440), Vector2(24, 404), Vector2(32, 372), Vector2(26, 342), Vector2(34, 310), Vector2(20, 276), Vector2(18, 246), Vector2(22, 214), Vector2(12, 184), Vector2(20, 152),
		Vector2(14, 124), Vector2(12, 102), Vector2(8, 82), Vector2(10, 62), Vector2(4, 44), Vector2(6, 28), Vector2(3, 16),
		Vector2(-4, 4), Vector2(-6, -12), Vector2(2, -30), Vector2(-4, -50), Vector2(-14, -66),
		Vector2(-22, -82), Vector2(-30, -100), Vector2(-34, -124),
		Vector2(-28, -150), Vector2(-38, -182), Vector2(-30, -214), Vector2(-36, -246),
		Vector2(-24, -278), Vector2(-34, -310), Vector2(-28, -342)],
	[Vector2(10, 62), Vector2(28, 64), Vector2(46, 58), Vector2(60, 50), Vector2(62.3, 47.3)],  # the encampment's gate
	[Vector2(-34, -124), Vector2(-66, -130), Vector2(-104, -120), Vector2(-134, -108), Vector2(-150, -116)],  # wolves
	[Vector2(-28, -150), Vector2(4, -158), Vector2(40, -148), Vector2(72, -146), Vector2(94, -150), Vector2(96.8, -158)],  # ruins
	[Vector2(46, 58), Vector2(62, 22), Vector2(88, -6), Vector2(122, -14), Vector2(154, -18), Vector2(176, -30), Vector2(178, -38)],  # cave
	[Vector2(12, 184), Vector2(50, 176), Vector2(92, 184), Vector2(134, 194), Vector2(168, 188), Vector2(172, 177)],  # shrine
	[Vector2(-6, -12), Vector2(-38, -10), Vector2(-84, -2), Vector2(-122, 12), Vector2(-152, 30), Vector2(-168, 26)],  # bears
	[Vector2(8, 82), Vector2(-28, 100), Vector2(-72, 104), Vector2(-108, 122), Vector2(-138, 130)],  # the mire
	[Vector2(20, 152), Vector2(-8, 162), Vector2(-34, 182), Vector2(-50, 182)],  # bandits
	[Vector2(-150, -116), Vector2(-172, -110), Vector2(-202, -134), Vector2(-236, -164), Vector2(-261, -187)],  # the witches
	[Vector2(72, -146), Vector2(68, -180), Vector2(94, -206), Vector2(140, -222), Vector2(192, -236), Vector2(235, -253)],  # the battlefield
	[Vector2(140, -222), Vector2(147, -236), Vector2(141, -248), Vector2(140, -258)],  # into the Corrupted Forest
	[Vector2(168, 188), Vector2(196, 206), Vector2(222, 230), Vector2(246, 251)],  # the hamlet
	[Vector2(-152, 30), Vector2(-182, 46), Vector2(-214, 62), Vector2(-246, 84), Vector2(-270, 97)],  # the serpent
	[Vector2(154, -18), Vector2(196, 4), Vector2(236, 22), Vector2(264, 34)],  # Mirror Tarn
	[Vector2(-138, 130), Vector2(-134, 160), Vector2(-164, 186), Vector2(-206, 212), Vector2(-236, 242)],  # Heron Water
	[Vector2(-36, -246), Vector2(-70, -262), Vector2(-104, -266), Vector2(-124, -276)],  # Frost Mere
	[Vector2(252, 248), Vector2(262, 204), Vector2(266, 152), Vector2(262, 104), Vector2(264, 62)],  # from the hamlet to the tarn
	# The new lands: round the south, up the west and the east side, joined to the old roads.
	[Vector2(28, 474), Vector2(0, 482), Vector2(-40, 470), Vector2(-90, 478), Vector2(-140, 470), Vector2(-188, 478)],  # Blackroot Shrine
	[Vector2(-232, 476), Vector2(-270, 466), Vector2(-310, 460), Vector2(-350, 456), Vector2(-390, 452), Vector2(-404, 451)],  # Ashford
	[Vector2(-432, 423), Vector2(-440, 390), Vector2(-452, 350), Vector2(-450, 300), Vector2(-440, 260), Vector2(-436, 228)],  # Field of Crows
	[Vector2(-440, 173), Vector2(-452, 140), Vector2(-462, 100), Vector2(-460, 60), Vector2(-452, 20), Vector2(-449, -18)],  # Deepdelve
	[Vector2(-452, 20), Vector2(-412, -6), Vector2(-402, -60), Vector2(-410, -110), Vector2(-420, -160), Vector2(-432, -200), Vector2(-438, -226)],  # Fallen Spires
	[Vector2(-306, 104), Vector2(-340, 112), Vector2(-380, 120), Vector2(-420, 128), Vector2(-452, 140)],  # from the serpent west
	[Vector2(-261, -187), Vector2(-296, -204), Vector2(-330, -212), Vector2(-370, -226), Vector2(-416, -244)],  # from the witches west
	[Vector2(28, 474), Vector2(60, 476), Vector2(88, 470)],  # Cutthroat Camp
	[Vector2(132, 474), Vector2(170, 482), Vector2(210, 490), Vector2(250, 486), Vector2(290, 484), Vector2(330, 480), Vector2(370, 482), Vector2(397, 480)],  # Crone's Bog
	[Vector2(424, 457), Vector2(436, 420), Vector2(448, 382), Vector2(452, 344)],  # Adder Stones
	[Vector2(456, 296), Vector2(464, 260), Vector2(458, 220), Vector2(450, 180), Vector2(442, 130)],  # Grizzly Dell
	[Vector2(442, 90), Vector2(452, 50), Vector2(456, 10), Vector2(452, -30), Vector2(450, -70), Vector2(447, -98)],  # Moonfang Den
	[Vector2(236, 22), Vector2(276, 14), Vector2(316, 12), Vector2(352, 24), Vector2(390, 40), Vector2(420, 52), Vector2(452, 50)],  # from the tarn east
	[Vector2(276, 276), Vector2(320, 284), Vector2(360, 296), Vector2(400, 310), Vector2(428, 318)],  # from the hamlet east
	[Vector2(268, -244), Vector2(310, -228), Vector2(356, -202), Vector2(398, -170), Vector2(430, -138)],  # from the battlefield east
]

## The roads of the Corrupted Forest: on from Thorngate, and from the end of the main road.
const BLIGHT_PATHS: Array[Array] = [
	[Vector2(140, -258), Vector2(141, -276), Vector2(139, -296), Vector2(141, -313), Vector2(138, -330), Vector2(148, -350), Vector2(172, -366), Vector2(192, -382), Vector2(204, -396)],  # to the pools
	[Vector2(148, -350), Vector2(130, -372), Vector2(104, -384), Vector2(82, -390), Vector2(66, -396)],  # to the Hollow Giant
	[Vector2(204, -410), Vector2(190, -432), Vector2(160, -446), Vector2(126, -440), Vector2(104, -456), Vector2(74, -462), Vector2(44, -480), Vector2(8, -474), Vector2(-22, -482), Vector2(-40, -498)],  # to the Guardian
	[Vector2(62, -400), Vector2(40, -412), Vector2(24, -436), Vector2(8, -474)],
	[Vector2(208, -418), Vector2(228, -440), Vector2(222, -468), Vector2(240, -490), Vector2(254, -502)],  # to the circle
	[Vector2(-28, -342), Vector2(-44, -360), Vector2(-74, -368), Vector2(-100, -380), Vector2(-116, -388)],  # to the bones
	[Vector2(-124, -396), Vector2(-150, -410), Vector2(-160, -434), Vector2(-190, -448), Vector2(-212, -464)],  # to Thornheart
	[Vector2(-160, -434), Vector2(-132, -456), Vector2(-104, -462), Vector2(-78, -484), Vector2(-52, -490), Vector2(-40, -498)],
]


## Up the plateau's two ramps (ForestTerrain.RAMPS); last, so the other paths keep their places in the list.
const RAMP_PATHS: Array[Array] = [
	[Vector2(-6, -12), Vector2(-3.5, -13.5), Vector2(5, -18.6), Vector2(14, -23.8), Vector2(24, -30)],  # by the village
	[Vector2(88, -6), Vector2(82, -18), Vector2(76, -23.2), Vector2(64, -26.8), Vector2(52, -30.5)],  # from the cave's path
]


static func paths() -> Array[PackedVector2Array]:
	var out: Array[PackedVector2Array] = []
	for p: Array in PATHS + BLIGHT_PATHS + RAMP_PATHS:
		out.append(PackedVector2Array(p))
	return out


static func centre(id: String) -> Vector2:
	return PLACES[id]["at"]


## The place whose layout, ground and folk this one has (itself, or the one it copies).
static func original(id: String) -> String:
	return PLACES[id].get("copy", id)


## An offset of the original's layout as it lies in this place (mirrored for a flipped copy).
static func offset(id: String, off: Vector2) -> Vector2:
	return Vector2(-off.x, off.y) if PLACES[id].get("flip", false) else off


## Id of the place a point lies in (with `margin` metres round its clearing), "" = none.
## Places added later ("late": the mines) stood on free ground: the passes that laid out the rest (small finds, camps,
## chests, bands) don't see them, so that nothing of it moved; the names, the map and what happens later do (`late`).
static func at(p: Vector2, margin: float = 4.0, late: bool = false) -> String:
	for id: String in PLACES:
		if not late and PLACES[id].get("late", false):
			continue
		if p.distance_to(PLACES[id]["at"]) < float(PLACES[id]["radius"]) + margin:
			return id
	return ""
