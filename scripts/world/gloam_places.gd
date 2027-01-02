class_name GloamPlaces
extends RefCounted
## The layout of the Gloamfields on one page: the second land, east of the Wildwood and as big as it. Its great places
## stand in WorldPlaces.PLACES like the forest's ("land": "gloam"); here is the rest: the three ways in, waters, woods,
## and which places the roads join. GloamTerrain shapes the land, GloamLand plants and builds it.

## From the forest's eastern edge to here.
const FROM: float = ForestTerrain.WIDE
const EAST: float = ForestTerrain.EAST
## East of this it lies everywhere.
const MIST_ALL: float = 650.0

## The ways through the rocks: z of each, and the road from the forest's last road to the far side.
const GATES: Array[float] = [-135.0, 45.0, 325.0]
const GATE_ROADS: Array[Array] = [
	[Vector2(447, -98), Vector2(462, -100), Vector2(480, -114), Vector2(502, -124), Vector2(528, -132), Vector2(552, -135), Vector2(576, -135), Vector2(604, -140)],
	[Vector2(452, 50), Vector2(470, 44), Vector2(492, 48), Vector2(512, 42), Vector2(532, 45), Vector2(556, 45), Vector2(580, 45), Vector2(608, 42)],
	[Vector2(452, 344), Vector2(470, 350), Vector2(490, 342), Vector2(510, 332), Vector2(532, 326), Vector2(556, 325), Vector2(580, 325), Vector2(608, 328)],
]
## Where the rocks run (GloamTerrain.ridge_x wanders about it), and how high they stand.
const RIDGE_X: float = 574.0
const RIDGE_HIGH: float = 8.0

## Waters: like WorldPlaces.PONDS.
const PONDS: Array[Dictionary] = [
	{"name": "Otter's End", "at": Vector2(543, 11), "size": Vector2(9, 6.5), "depth": 1.8},
	{"name": "Eel Pond", "at": Vector2(772, 172), "size": Vector2(19, 13), "depth": 2.4},
	{"name": "Widow's Mere", "at": Vector2(966, -112), "size": Vector2(23, 15), "depth": 3.0},
	{"name": "Blackwater", "at": Vector2(966, 336), "size": Vector2(20, 14), "depth": 2.4},
	{"name": "Gallows Pool", "at": Vector2(744, -238), "size": Vector2(16, 11), "depth": 2.0},
	{"name": "Reedmoat", "at": Vector2(1192, 62), "size": Vector2(18, 13), "depth": 2.2},
	{"name": "The Sunken Acre", "at": Vector2(1176, -300), "size": Vector2(24, 16), "depth": 2.0},
	{"name": "Lantern Water", "at": Vector2(1176, 306), "size": Vector2(19, 13), "depth": 2.6},
	{"name": "Mournmere", "at": Vector2(1388, -66), "size": Vector2(22, 15), "depth": 2.8},
	{"name": "Drover's Pond", "at": Vector2(1384, 296), "size": Vector2(17, 12), "depth": 2.2},
	{"name": "Leech Tarn", "at": Vector2(752, -426), "size": Vector2(17, 12), "depth": 2.4},
	{"name": "Bell Water", "at": Vector2(962, -516), "size": Vector2(20, 13), "depth": 2.6},
	{"name": "Miller's Tears", "at": Vector2(1190, 506), "size": Vector2(20, 13), "depth": 2.4},
]

## All the waters of the world, the forest's first (ForestTerrain.pond_levels + GloamTerrain.pond_levels go with them).
static func all_ponds() -> Array[Dictionary]:
	return WorldPlaces.PONDS + PONDS


## Woods with trees of their own; between them lie fields, pastures and copses.
const WOODS: Array[Dictionary] = [
	{"kind": "gloam_spruce", "name": "Shadewood", "at": Vector2(640, 150), "radius": 58.0},
	{"kind": "gloam_spruce", "name": "Candlefir Wood", "at": Vector2(980, -330), "radius": 62.0},
	{"kind": "gloam_spruce", "name": "Hollowpine", "at": Vector2(1190, 440), "radius": 56.0},
	{"kind": "gloam_spruce", "name": "Reeve's Wood", "at": Vector2(1370, -500), "radius": 66.0},
	{"kind": "gloam_oak", "name": "Hangman's Oaks", "at": Vector2(760, -40), "radius": 54.0},
	{"kind": "gloam_oak", "name": "The Faces", "at": Vector2(1190, 190), "radius": 50.0},
	{"kind": "gloam_oak", "name": "Tithe Wood", "at": Vector2(1190, -110), "radius": 50.0},
	{"kind": "gloam_oak", "name": "Harrow Wood", "at": Vector2(1390, 400), "radius": 52.0},
	{"kind": "gloam_yew", "name": "Orla's Yews", "at": Vector2(740, -330), "radius": 70.0},
	{"kind": "gloam_yew", "name": "Gravelight Yews", "at": Vector2(1462, -170), "radius": 70.0},
	{"kind": "gloam_alder", "name": "Eel Carr", "at": Vector2(772, 172), "radius": 46.0},
	{"kind": "gloam_alder", "name": "Blackwater Carr", "at": Vector2(966, 336), "radius": 50.0},
	{"kind": "gloam_alder", "name": "The Sunken Carr", "at": Vector2(1176, -300), "radius": 56.0},
	{"kind": "gloam_alder", "name": "Mournmere Carr", "at": Vector2(1388, -66), "radius": 48.0},
	{"kind": "gloam_alder", "name": "Leech Carr", "at": Vector2(752, -426), "radius": 40.0},
	{"kind": "gloam_witch", "name": "Covenwood", "at": Vector2(660, 500), "radius": 74.0},
	{"kind": "gloam_witch", "name": "Bramblewood", "at": Vector2(1080, -470), "radius": 74.0},
	{"kind": "gloam_dead", "name": "The Withers", "at": Vector2(980, 170), "radius": 46.0},
	{"kind": "gloam_dead", "name": "Ravenstand", "at": Vector2(1370, -260), "radius": 54.0},
	{"kind": "gloam_dead", "name": "Bonewood", "at": Vector2(1520, -330), "radius": 50.0},
	{"kind": "gloam_orchard", "name": "The Old Orchard", "at": Vector2(790, 330), "radius": 40.0},
	{"kind": "gloam_orchard", "name": "Marrow Orchard", "at": Vector2(970, 440), "radius": 38.0},
	{"kind": "gloam_orchard", "name": "Emberwick Orchard", "at": Vector2(1380, 160), "radius": 38.0},
	{"kind": "gloam_orchard", "name": "Crabapple Rows", "at": Vector2(890, -270), "radius": 38.0},
	{"kind": "gloam_thorn", "name": "Hedgemaze", "at": Vector2(1020, 90), "radius": 40.0},
	{"kind": "gloam_thorn", "name": "Thornhide Brakes", "at": Vector2(860, -490), "radius": 44.0},
	{"kind": "gloam_thorn", "name": "Harrow Brakes", "at": Vector2(1500, 370), "radius": 44.0},
]

## Which places the roads join (the first of a pair may be a gate: "0", "1", "2").
const ROADS: Array[Array] = [["0", "howling_lane"], ["1", "fallow_croft"], ["2", "lanternpatch"],
	["howling_lane", "fallow_croft"], ["fallow_croft", "hollowthorpe"], ["fallow_croft", "lanternpatch"], ["lanternpatch", "watching_field"], ["lanternpatch", "coven_dell"],
	["howling_lane", "orlas_kirk"], ["orlas_kirk", "slatecut_quarry"], ["orlas_kirk", "thornhide_pasture"], ["thornhide_pasture", "blackpeat_diggings"],
	["howling_lane", "grindbone_mill"], ["grindbone_mill", "hollowthorpe"], ["hollowthorpe", "watching_field"], ["watching_field", "sackcloth_camp"], ["coven_dell", "sackcloth_camp"],
	["hollowthorpe", "tithe_hold"], ["grindbone_mill", "howe_field"], ["howe_field", "bramblewitch_hollow"], ["thornhide_pasture", "bramblewitch_hollow"], ["tithe_hold", "howe_field"],
	["tithe_hold", "drownstone_kirk"], ["drownstone_kirk", "marrow_farm"], ["marrow_farm", "claybank_pits"], ["sackcloth_camp", "claybank_pits"], ["watching_field", "drownstone_kirk"],
	["tithe_hold", "emberwick"], ["marrow_farm", "old_gourd_farm"], ["drownstone_kirk", "emberwick"], ["emberwick", "widows_mill"], ["widows_mill", "reapers_muster"],
	["reapers_muster", "threshing_floor"], ["bramblewitch_hollow", "reapers_muster"], ["emberwick", "shucks_den"], ["straw_parliament", "shucks_den"], ["old_gourd_farm", "straw_parliament"],
	["straw_parliament", "harrowhorn_pasture"], ["widows_mill", "gravelight_howe"], ["gravelight_howe", "threshing_floor"], ["shucks_den", "gravelight_howe"]]


## Is this one of the great places of the Gloamfields?
static func is_ours(id: String) -> bool:
	return WorldPlaces.PLACES.has(id) and WorldPlaces.PLACES[id].get("land", "") == "gloam"


static func ids() -> PackedStringArray:
	var out: PackedStringArray = []
	for id: String in WorldPlaces.PLACES:
		if WorldPlaces.PLACES[id].get("land", "") == "gloam":
			out.append(id)
	return out


## A random point of the land, `margin` m in (clear of the rocks along its western edge).
static func any_spot(r: RandomNumberGenerator, margin: float) -> Vector2:
	return Vector2(r.randf_range(FROM + 66.0 + margin, EAST - margin), r.randf_range(-ForestTerrain.TOP + margin, ForestTerrain.BOTTOM - margin))
