class_name WorldPlaces
extends RefCounted
## The layout of Wildwood on one page: every named place, pond, path and wood
## with a character of its own. ForestTerrain levels the ground and paths here,
## ForestLocations builds the places from LocationLayouts, the spawn groups and
## the maps refer to a place by its id.
## Danger grows outwards: meadows and goblin camps round the Clearing, wolves,
## bears and bandits beyond them, then the cave, the ruins and the shrine; in the outermost
## ring the battlefield, the witches, the robbers' hamlet and the serpent's stones. All the north is
## the Corrupted Forest (ForestBlight); at its end waits the Guardian, and behind its gate lies the Ancient Grove (GuardianHollow3D).

## id -> name, centre (x, z), radius of the levelled clearing, map icon (level_of = as high as that place).
## The goblin encampment has its own builder (ForestSettlement) and keeps its constants in ForestTerrain.
const PLACES: Dictionary = {
	"wolf_territory": {"name": "Wolf Territory", "at": Vector2(-152.0, -128.0), "radius": 12.0, "icon": "wolf"},
	"ancient_ruins": {"name": "Ancient Ruins", "at": Vector2(98.0, -168.0), "radius": 13.5, "icon": "ruin"},
	"forest_cave": {"name": "Forest Cave", "at": Vector2(178.0, -44.0), "radius": 12.5, "icon": "cave"},
	"ancient_forest_shrine": {"name": "Ancient Forest Shrine", "at": Vector2(172.0, 166.0), "radius": 13.5, "icon": "shrine"},
	"bear_territory": {"name": "Bear Territory", "at": Vector2(-172.0, 18.0), "radius": 10.5, "icon": "bear"},
	"bandit_hideout": {"name": "Bandit Hideout", "at": Vector2(-52.0, 172.0), "radius": 11.0, "icon": "bandit"},
	"old_battlefield": {"name": "Old Battlefield", "at": Vector2(248.0, -262.0), "radius": 15.0, "icon": "battle"},
	"witch_hollow": {"name": "Witches' Hollow", "at": Vector2(-272.0, -196.0), "radius": 12.5, "icon": "witch"},
	"forsaken_hamlet": {"name": "Forsaken Hamlet", "at": Vector2(258.0, 262.0), "radius": 15.0, "icon": "hamlet"},
	"serpent_stones": {"name": "Serpent Stones", "at": Vector2(-282.0, 104.0), "radius": 13.0, "icon": "serpent"},
	"blight_gate": {"name": "Thorngate", "at": Vector2(140.0, -276.0), "radius": 20.0, "icon": "blight"},
	"wardens_rest": {"name": "Wardens' Rest", "at": Vector2(140.0, -313.0), "radius": 15.0, "icon": "blight", "level_of": "blight_gate"},
	# Beyond the old northern edge: the Corrupted Forest, at its end the Guardian, behind its gate the Ancient Grove.
	"weeping_pools": {"name": "Weeping Pools", "at": Vector2(208.0, -404.0), "radius": 16.0, "icon": "blight"},
	"hollow_giant": {"name": "The Hollow Giant", "at": Vector2(62.0, -410.0), "radius": 18.0, "icon": "blight"},
	"bone_glade": {"name": "Glade of Bones", "at": Vector2(-120.0, -392.0), "radius": 15.0, "icon": "blight"},
	"thornheart": {"name": "Thornheart", "at": Vector2(-220.0, -470.0), "radius": 17.0, "icon": "blight"},
	"withered_circle": {"name": "Withered Circle", "at": Vector2(256.0, -508.0), "radius": 15.0, "icon": "blight"},
	"guardian_hollow": {"name": "Guardian's Hollow", "at": Vector2(-40.0, -516.0), "radius": 20.0, "icon": "guardian"},
	"ancient_grove": {"name": "Ancient Grove", "at": Vector2(-40.0, -553.0), "radius": 15.0, "icon": "grove", "level_of": "guardian_hollow"},
}

## Ponds: name, centre, half axes, how deep the hollow is.
const PONDS: Array[Dictionary] = [
	{"name": "Still Pond", "at": Vector2(-20.0, 14.0), "size": Vector2(12.0, 8.5), "depth": 2.8},
	{"name": "Black Mire", "at": Vector2(-164.0, 140.0), "size": Vector2(17.0, 11.0), "depth": 2.0},
	{"name": "Silver Lake", "at": Vector2(-84.0, -184.0), "size": Vector2(23.0, 15.0), "depth": 3.2},
	{"name": "Frost Mere", "at": Vector2(-152.0, -290.0), "size": Vector2(22.0, 14.0), "depth": 3.0},
	{"name": "Mirror Tarn", "at": Vector2(290.0, 44.0), "size": Vector2(18.0, 13.0), "depth": 2.8},
	{"name": "Heron Water", "at": Vector2(-262.0, 262.0), "size": Vector2(20.0, 13.0), "depth": 2.2},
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
]

## The rocky hill the cave opens in: centre and half axes (it ends in a cliff just behind the entrance).
const CRAG_C: Vector2 = Vector2(178.0, -72.0)
const CRAG_R: Vector2 = Vector2(31.0, 19.5)

## The main road first (south to north), then the side paths to the places.
const PATHS: Array[Array] = [
	[Vector2(26, 342), Vector2(34, 310), Vector2(20, 276), Vector2(18, 246), Vector2(22, 214), Vector2(12, 184), Vector2(20, 152),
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


static func paths() -> Array[PackedVector2Array]:
	var out: Array[PackedVector2Array] = []
	for p: Array in PATHS + BLIGHT_PATHS:
		out.append(PackedVector2Array(p))
	return out


static func centre(id: String) -> Vector2:
	return PLACES[id]["at"]


## Id of the place a point lies in (with `margin` metres round its clearing), "" = none.
static func at(p: Vector2, margin: float = 4.0) -> String:
	for id: String in PLACES:
		if p.distance_to(PLACES[id]["at"]) < float(PLACES[id]["radius"]) + margin:
			return id
	return ""
