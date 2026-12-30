"""Everything the player builds with: one table here writes, for each piece,
  data/items/<id>.tres     the piece as an item (what the builder's bench makes, what the build menu spends)
  data/recipes/<id>.tres   its recipe at the builder's bench
  data/build/<id>.tres     BuildPieceDefinition: which kit model, which tab of the build menu, how it snaps, light
and the building hammer (item + weapon). Change pieces here, never in the .tres.

  python3 tools/build/build_pieces.py     (then re-import in Godot)
Icons: assets/icons/<id>.png from tools/render/build_icons.gd (run this again afterwards so the items name them)."""
import math
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "quests"))
import quest_plan as Q  # noqa: E402  (the people of the camp: their oaths, what they teach)

# The building materials (Enshrouded's way): the Builder's Bench makes them by the ten, the shapes of the
# Foundations, Walls, Roofs and Fences tabs are built of them (each takes so many), furniture is made piece by piece.
# id, kit model of its icon, name, description, recipe {item: n} for AMOUNT
AMOUNT = 10
# The shapes take only this part of the numbers in PIECES (rounded up): building is meant to tempt, not to be saved up for.
SHARE = 0.5
MATERIALS = [
    ("block_wood", "build_block_01", "Wood Block", "Logs cut to length. Log walls, plank floors, posts, fences.", {"wood": 4}),
    ("block_stone", "build_block_02", "Stone Block", "Dressed stone. Stone walls, flagstones, cobbles, pillars, steps.", {"stone": 5}),
    ("block_timber", "build_block_03", "Timber and Plaster", "Oak beams and lime plaster. Timbered walls and gables.", {"wood_plank": 2, "stone": 2, "dry_grass": 2}),
    ("block_thatch", "build_block_04", "Thatch Bundle", "Bound straw and reed. Thatched roofs.", {"dry_grass": 6, "plant_fiber": 1}),
    ("block_shingle", "build_block_05", "Shingles", "Split oak shingles. Shingle roofs.", {"wood_plank": 3, "resin": 1}),
    ("block_wattle", "build_block_06", "Wattle and Daub", "Hazel rods and clay with straw. Wattle walls.", {"wood": 2, "dry_grass": 2, "plant_fiber": 1}),
    ("block_fieldstone", "build_block_07", "Fieldstones", "Round stones off the fields, and lime. Fieldstone walls.", {"stone": 4}),
    ("block_boards", "build_block_08", "Boards", "Sawn boards and battens. Board walls and board roofs.", {"wood_plank": 4}),
    ("block_blackstone", "build_block_09", "Blackstone Block", "Dark stone from the old keeps. Blackstone walls.", {"stone": 5, "coal": 1}),
    ("block_willow", "build_block_10", "Living Willow", "Willow rods cut green: they take root and leaf. Willow walls.", {"wood": 2, "greenleaf": 2, "plant_fiber": 1}),
    ("block_slate", "build_block_11", "Slates", "Thin split slate. Slate roofs.", {"stone": 4, "wood_plank": 1}),
    ("block_turf", "build_block_12", "Turf", "Sods of grass on birch bark. Turf roofs.", {"dry_grass": 3, "greenleaf": 2, "bark": 1}),
]

# The crafting stations, in the order they come (name, words and what they cost: data/stations); BY_HAND = made anywhere, the rest at the Workbench.
STATIONS = ["campfire", "workbench", "builder_bench", "furnace", "tanning_rack", "weapon_station", "cooking_station", "armor_station", "alchemy_table", "enchanting_table", "arcane_station"]
BY_HAND = ("campfire", "workbench")

# id, kit model, name, description, tab, snap, item category, recipe {item: n} or (building material, how many), extra
# snap: floor | wall | gable | pillar | roof | ridge | small | door | gate | fence | free | wall_mount
# extra: half = a half-width wall (1.5 m, two on an edge), top = height (m) where it is not the snap's own,
#        small = "lean" (half a cell) or "corner" (a quarter) for the small roofs,
#        size = (along, deep) in metres where the piece is not a whole 3 m one (half floors, narrow and short roofs)
PIECES = [
    # ---- foundations
    ("floor_boards", "build_floor_01", "Plank Floor", "A floor of oak boards on a stone footing. Walls stand on its edges.", "Foundations", "floor", "build", ("block_wood", 8)),
    ("floor_flagstone", "build_floor_02", "Flagstone Floor", "Big flat stones on a footing.", "Foundations", "floor", "build", ("block_stone", 8)),
    ("floor_cobble", "build_floor_03", "Cobbled Floor", "Rough cobbles, for a yard or a workshop.", "Foundations", "floor", "build", ("block_stone", 6)),
    ("stone_steps", "build_steps_01", "Stone Steps", "Three steps up to a floor.", "Foundations", "free", "build", ("block_stone", 6), {"turn": 90.0, "solid": False}),
    # ---- walls
    ("wall_log", "build_wall_log_01", "Log Wall", "Logs laid one on another.", "Walls", "wall", "build", ("block_wood", 12)),
    ("wall_log_window", "build_wall_log_02", "Log Wall, Window", "Logs with a shuttered window.", "Walls", "wall", "build", ("block_wood", 10)),
    ("wall_log_door", "build_wall_log_03", "Log Wall, Doorway", "Logs round a doorway. A door can hang in it.", "Walls", "wall", "build", ("block_wood", 10), {"doorway": True}),
    ("wall_log_low", "build_wall_log_04", "Low Log Wall", "Waist-high, for a porch or a pen.", "Walls", "wall", "build", ("block_wood", 6)),
    ("wall_stone", "build_wall_stone_01", "Stone Wall", "Cut stone in courses.", "Walls", "wall", "build", ("block_stone", 12)),
    ("wall_stone_window", "build_wall_stone_02", "Stone Wall, Window", "Cut stone with a barred window.", "Walls", "wall", "build", ("block_stone", 10)),
    ("wall_stone_door", "build_wall_stone_03", "Stone Wall, Archway", "An arched doorway in cut stone. A door can hang in it.", "Walls", "wall", "build", ("block_stone", 10), {"doorway": True}),
    ("wall_stone_low", "build_wall_stone_04", "Low Stone Wall", "Waist-high cut stone with a cap.", "Walls", "wall", "build", ("block_stone", 6)),
    ("wall_timber", "build_wall_timber_01", "Timbered Wall", "An oak frame filled with lime plaster.", "Walls", "wall", "build", ("block_timber", 12)),
    ("wall_timber_window", "build_wall_timber_02", "Timbered Wall, Window", "Oak and plaster with a shuttered window.", "Walls", "wall", "build", ("block_timber", 10)),
    ("wall_timber_door", "build_wall_timber_03", "Timbered Wall, Doorway", "Oak and plaster round a doorway. A door can hang in it.", "Walls", "wall", "build", ("block_timber", 10), {"doorway": True}),
    ("wall_timber_low", "build_wall_timber_04", "Low Timbered Wall", "A low frame on a stone sill.", "Walls", "wall", "build", ("block_timber", 6)),
    ("pillar_oak", "build_pillar_01", "Oak Post", "A squared post with braces, for a corner or a porch.", "Walls", "pillar", "build", ("block_wood", 4)),
    ("pillar_stone", "build_pillar_02", "Stone Pillar", "A pillar of cut stone.", "Walls", "pillar", "build", ("block_stone", 4)),
    ("door_plank", "build_door_01", "Plank Door", "Hangs in a doorway. E opens and shuts it.", "Walls", "door", "build", {"wood_plank": 4, "iron_ingot": 1}),
    ("door_iron", "build_door_02", "Iron-bound Door", "Dark oak and iron. Hangs in a doorway.", "Walls", "door", "build", {"wood_plank": 5, "iron_ingot": 3}),
    # ---- roofs
    ("roof_thatch", "build_roof_thatch_01", "Thatched Roof", "One slope of thatch over a cell, from the eave up.", "Roofs", "roof", "build", ("block_thatch", 10)),
    ("ridge_thatch", "build_ridge_thatch_01", "Thatched Ridge", "Both slopes over one cell, with a bound ridge.", "Roofs", "ridge", "build", ("block_thatch", 12)),
    ("roof_shingle", "build_roof_shingle_01", "Shingle Roof", "One slope of split oak shingles.", "Roofs", "roof", "build", ("block_shingle", 10)),
    ("ridge_shingle", "build_ridge_shingle_01", "Shingle Ridge", "Both slopes of shingles over one cell.", "Roofs", "ridge", "build", ("block_shingle", 12)),
    ("gable_log", "build_gable_log_01", "Log Gable", "Closes the end of a roof slope. R turns it.", "Walls", "gable", "build", ("block_wood", 6)),
    ("gable_stone", "build_gable_stone_01", "Stone Gable", "Closes the end of a roof slope. R turns it.", "Walls", "gable", "build", ("block_stone", 6)),
    ("gable_timber", "build_gable_timber_01", "Timbered Gable", "Closes the end of a roof slope. R turns it.", "Walls", "gable", "build", ("block_timber", 6)),
    ("peak_log", "build_peak_log_01", "Log Peak Gable", "Closes the end of a ridge roof.", "Walls", "gable", "build", ("block_wood", 8)),
    ("peak_stone", "build_peak_stone_01", "Stone Peak Gable", "Closes the end of a ridge roof.", "Walls", "gable", "build", ("block_stone", 8)),
    ("peak_timber", "build_peak_timber_01", "Timbered Peak Gable", "Closes the end of a ridge roof.", "Walls", "gable", "build", ("block_timber", 8)),
    # ---- the second set: half walls, walls of half height, new wall materials
] + [
    (mid + suffix, model, name, desc, "Walls", "wall", "build", (block, cost), extra)
    for (mid, block, word) in (("wall_log", "block_wood", "Log"), ("wall_stone", "block_stone", "Stone"), ("wall_timber", "block_timber", "Timbered"))
    for (suffix, model, name, desc, cost, extra) in (
        ("_half", "build_half_%s_01" % mid[5:], "Half %s Wall" % word, "Half as wide: two fill an edge.", 6, {"half": True}),
        ("_half_window", "build_half_%s_02" % mid[5:], "Half %s Wall, Window" % word, "Half as wide, with a narrow window.", 5, {"half": True}),
        ("_short", "build_half_%s_03" % mid[5:], "%s Wall, Half Height" % word, "Half as tall: two make a whole wall.", 6, {"top": 1.5}),
    )
] + [
    ("wall_" + mat + suffix, "build_wall_%s_%s" % (mat, v), name % word, desc, "Walls", "wall", "build", (block, cost), extra)
    for (mat, block, word, what) in (
        ("wattle", "block_wattle", "Wattle", "Hazel woven between stakes and daubed with clay."),
        ("field", "block_fieldstone", "Fieldstone", "Round fieldstones laid in lime."),
        ("boards", "block_boards", "Board", "Upright boards and battens, tarred at the foot."),
        ("dark", "block_blackstone", "Blackstone", "Big dark blocks of an old keep."),
        ("willow", "block_willow", "Willow", "Living willow woven in a lattice: it leafs."),
    )
    for (suffix, v, name, desc, cost, extra) in (
        ("", "01", "%s Wall", what, 12, {}),
        ("_window", "02", "%s Wall, Window", what, 10, {}),
        ("_door", "03", "%s Wall, Doorway", what + " A door can hang in it.", 10, {"doorway": True}),
        ("_low", "04", "Low %s Wall", "Waist-high.", 6, {"top": 1.2}),
        ("_half", "05", "Half %s Wall", "Half as wide: two fill an edge.", 6, {"half": True}),
        ("_short", "06", "%s Wall, Half Height", "Half as tall: two make a whole wall.", 6, {"top": 1.5}),
    )
] + [
    # ---- the second set: roof shapes (corners, valleys, small roofs, ridge ends, pyramids) and new roof materials
    (id_ % mat, model % (fam, v), name % word, desc, "Roofs", snap, "build", (block, cost), extra)
    for (mat, fam, block, word, basics) in (
        ("thatch", "roofs_thatch", "block_thatch", "Thatched", False), ("shingle", "roofs_shingle", "block_shingle", "Shingle", False),
        ("slate", "roof_slate", "block_slate", "Slate", True), ("turf", "roof_turf", "block_turf", "Turf", True), ("boards", "roof_boards", "block_boards", "Board", True),
    )
    for (id_, model, v, name, desc, snap, cost, extra) in (
        ([("roof_%s", "build_%s_%s", "01", "%s Roof", "One slope over a cell, from the eave up.", "roof", 10, {}),
          ("ridge_%s", "build_%s_%s", "02", "%s Ridge", "Both slopes over one cell, steep, with a ridge.", "ridge", 12, {})] if basics else [])
        + [("roof_%s_corner", "build_%s_%s", "03" if basics else "01", "%s Roof Corner", "The outer corner of a hipped roof: four make a pyramid over four cells. R turns it.", "roof", 8, {}),
           ("roof_%s_valley", "build_%s_%s", "04" if basics else "02", "%s Roof Valley", "Where two roofs meet in a corner going in. R turns it.", "roof", 10, {}),
           ("roof_%s_small", "build_%s_%s", "05" if basics else "03", "Small %s Roof", "Half a cell deep, against a wall: over a door, a porch, a lean-to.", "small", 5, {"small": "lean"}),
           ("roof_%s_small_corner", "build_%s_%s", "06" if basics else "04", "Small %s Roof Corner", "Turns a small roof round the corner of a house.", "small", 3, {"small": "corner"}),
           ("roof_%s_small_valley", "build_%s_%s", "07" if basics else "05", "Small %s Roof Valley", "A small roof's corner going in.", "small", 3, {"small": "corner"}),
           ("ridge_%s_end", "build_%s_%s", "08" if basics else "06", "%s Ridge End", "Ends a ridge roof in a hip instead of a gable.", "ridge", 10, {})]
        + ([] if basics else [("roof_%s_pyramid", "build_%s_%s", "07", "%s Pyramid Roof", "Four steep slopes to a point over one cell: for a tower, a well, a hut.", "ridge", 14, {})])
    )
]+ [
    # ---- the third set: gables of every wall material (in the Walls tab), half gables, half floors, narrow and short roofs
    ("gable_" + mat + suffix, "build_gable_%s_%s" % (mat, v), name % word, desc, "Walls", "gable", "build", (block, cost), extra)
    for (mat, block, word) in (("wattle", "block_wattle", "Wattle"), ("field", "block_fieldstone", "Fieldstone"), ("boards", "block_boards", "Board"),
                               ("dark", "block_blackstone", "Blackstone"), ("willow", "block_willow", "Willow"))
    for (suffix, v, name, desc, cost, extra) in (
        ("", "01", "%s Gable", "Closes the end of a roof slope. R turns it.", 6, {}),
        ("_peak", "02", "%s Peak Gable", "Closes the end of a ridge roof.", 8, {}),
        ("_half", "03", "Half %s Gable", "Closes the end of a slope on a half wall (1.5 m). R turns it.", 3, {"half": True, "top": 1.0}),
    )
] + [
    ("gable_%s_half" % mat, "build_halfgable_%s_01" % mat, "Half %s Gable" % word, "Closes the end of a slope on a half wall (1.5 m). R turns it.", "Walls", "gable", "build", (block, 3), {"half": True, "top": 1.0})
    for (mat, block, word) in (("log", "block_wood", "Log"), ("stone", "block_stone", "Stone"), ("timber", "block_timber", "Timbered"))
] + [
    ("floor_boards_half", "build_halffloor_01", "Half Plank Floor", "Oak boards over half a cell (3 x 1.5 m). R turns it.", "Foundations", "floor", "build", ("block_wood", 4), {"size": (3.0, 1.5)}),
    ("floor_flagstone_half", "build_halffloor_02", "Half Flagstone Floor", "Flagstones over half a cell (3 x 1.5 m). R turns it.", "Foundations", "floor", "build", ("block_stone", 4), {"size": (3.0, 1.5)}),
    ("floor_cobble_half", "build_halffloor_03", "Half Cobbled Floor", "Cobbles over half a cell (3 x 1.5 m). R turns it.", "Foundations", "floor", "build", ("block_stone", 3), {"size": (3.0, 1.5)}),
] + [
    (id_ % mat, "build_halfroof_%s_%s" % (mat, v), name % word, desc, "Roofs", snap, "build", (block, cost), extra)
    for (mat, block, word) in (("thatch", "block_thatch", "Thatched"), ("shingle", "block_shingle", "Shingle"), ("slate", "block_slate", "Slate"),
                               ("turf", "block_turf", "Turf"), ("boards", "block_boards", "Board"))
    for (id_, v, name, desc, snap, cost, extra) in (
        ("roof_%s_narrow", "01", "Narrow %s Roof", "A slope 1.5 m wide along the eave: closes a house 4.5 m long.", "roof", 5, {"size": (1.5, 3.0)}),
        ("roof_%s_short", "02", "Short %s Roof", "A slope over half a cell, half as high: for a house 4.5 m deep.", "roof", 5, {"size": (3.0, 1.5)}),
        ("ridge_%s_narrow", "03", "Narrow %s Ridge", "Both slopes of a ridge, 1.5 m long.", "ridge", 6, {"size": (1.5, 3.0)}),
    )
] + [
    # ---- fences
    ("fence_rail", "build_fence_01", "Rail Fence", "Split rails between posts.", "Fences", "fence", "build", ("block_wood", 3)),
    ("palisade", "build_fence_02", "Palisade", "Sharpened stakes bound together.", "Fences", "fence", "build", ("block_wood", 6)),
    ("gateway_rail", "build_gate_01", "Fence Gateway", "Posts for a gate in a rail fence.", "Fences", "fence", "build", ("block_wood", 3), {"gateway": True}),
    ("gateway_palisade", "build_gate_02", "Palisade Gateway", "A gateway in a palisade, under antlers and a banner.", "Fences", "fence", "build", ("block_wood", 6), {"gateway": True}),
] + [
    ("gate_rail", "build_gate_leaf_01", "Rail Gate", "Hangs in a fence gateway. E opens it.", "Fences", "gate", "build", ("block_wood", 3)),
    ("gate_palisade", "build_gate_leaf_02", "Palisade Gate", "Hangs in a palisade gateway. E opens it.", "Fences", "gate", "build", {"wood": 5, "plant_fiber": 2}),
    # ---- furniture
    ("table", "furn_table_01", "Kitchen Table", "A square table, a meal on it.", "Furniture", "free", "furniture", {"wood_plank": 4}),
    ("long_table", "furn_table_02", "Long Table", "A trestle table for a whole household.", "Furniture", "free", "furniture", {"wood_plank": 7}),
    ("chair", "furn_chair_01", "Chair", "A plain chair.", "Furniture", "free", "furniture", {"wood_plank": 2}),
    ("armchair", "furn_chair_02", "Carved Armchair", "A high seat with a fur thrown over it.", "Furniture", "free", "furniture", {"wood_plank": 4, "wolf_pelt": 1}),
    ("bench", "furn_bench_01", "Log Bench", "A split log on stake legs.", "Furniture", "free", "furniture", {"wood": 2, "wood_plank": 1}),
    ("stool", "furn_stool_01", "Stool", "Three legs and a round seat.", "Furniture", "free", "furniture", {"wood_plank": 1}),
    ("bed", "furn_bed_01", "Bed", "Straw mattress, a pillow, a woollen blanket.", "Furniture", "free", "furniture", {"wood_plank": 5, "dry_grass": 4, "plant_fiber": 3}),
    ("fur_bed", "furn_bed_02", "Fur Pallet", "A low pallet heaped with furs.", "Furniture", "free", "furniture", {"wood": 2, "wood_plank": 2, "animal_hide": 3}),
    ("wall_shelf", "furn_shelf_01", "Wall Shelf", "Two shelves of jars and herbs on a wall.", "Furniture", "wall_mount", "furniture", {"wood_plank": 2, "plant_fiber": 1}),
    ("bookcase", "furn_bookcase_01", "Bookcase", "Shelves full of old books.", "Furniture", "free", "furniture", {"wood_plank": 5, "leather": 2}),
    ("dresser", "furn_cupboard_01", "Dresser", "Doors below, plates and jugs above.", "Furniture", "free", "furniture", {"wood_plank": 5, "iron_ingot": 1}),
    ("storage_chest", "furn_chest_01", "Storage Chest", "Keeps 24 stacks of what you don't want to carry. Can be taken up again when it is empty.", "Furniture", "free", "furniture", {"wood": 10, "plant_fiber": 4}, {"storage": 24, "at": ("npc_bram", "workbench")}),
    ("wardrobe", "furn_wardrobe_01", "Wardrobe", "Tall, dark, antlers carved on its crown.", "Furniture", "free", "furniture", {"wood_plank": 6, "iron_ingot": 1}),
    ("desk", "furn_desk_01", "Writing Desk", "Books, ink, a quill and two candles.", "Furniture", "free", "furniture", {"wood_plank": 4, "leather": 1}),
    # ---- lights
    ("candelabra", "lamp_candelabra_01", "Candlestand", "Iron, five candles.", "Lights", "free", "light", {"iron_ingot": 2, "resin": 1}, {"light": (0.0, 1.62, 0.0), "energy": 1.6, "range": 7.0}),
    ("candles", "lamp_candles_01", "Candles on a Stone", "Candles melted onto a flat stone.", "Lights", "free", "light", {"stone": 1, "resin": 2}, {"light": (0.0, 0.35, 0.0), "energy": 1.0, "range": 4.5, "solid": False}),
    ("wall_torch", "lamp_torch_01", "Wall Torch", "A torch in an iron bracket.", "Lights", "wall_mount", "light", {"wood": 1, "resin": 1, "iron_ingot": 1}, {"light": (0.0, 1.95, 0.32), "energy": 2.2, "range": 8.0}),
    ("lantern_post", "lamp_post_01", "Lantern Post", "A lantern hung from a post, for a path or a gate.", "Lights", "free", "light", {"wood": 2, "iron_ingot": 1, "resin": 1}, {"light": (0.0, 1.93, 0.62), "energy": 2.0, "range": 9.0}),
    ("brazier", "lamp_brazier_01", "Brazier", "An iron bowl of coals.", "Lights", "free", "light", {"iron_ingot": 2, "coal": 2}, {"light": (0.0, 1.0, 0.0), "energy": 2.6, "range": 9.0}),
    ("candle_wheel", "lamp_chandelier_01", "Wheel of Candles", "Hangs under the roof on three chains.", "Lights", "free", "light", {"wood_plank": 2, "iron_ingot": 1, "resin": 2}, {"light": (0.0, 2.4, 0.0), "energy": 2.4, "range": 9.0, "solid": False}),
    ("fireplace", "lamp_fireplace_01", "Fireplace", "Fieldstone, a chimney, a pot on the hook.", "Lights", "free", "light", {"stone": 12, "iron_ingot": 1}, {"light": (0.0, 0.5, 0.25), "energy": 3.2, "range": 10.0}),
    ("fire_pit", "lamp_firepit_01", "Fire Pit", "A ring of stones round a fire.", "Lights", "free", "light", {"stone": 6, "wood": 2}, {"light": (0.0, 0.45, 0.0), "energy": 2.8, "range": 9.0}),
    # ---- decor
    ("rug_woven", "deco_rug_01", "Woven Rug", "Madder, indigo and weld.", "Decor", "free", "decoration", {"plant_fiber": 6, "wild_berry": 2}, {"solid": False}),
    ("rug_runner", "deco_rug_02", "Long Runner", "A narrow rug for a hall.", "Decor", "free", "decoration", {"plant_fiber": 6}, {"solid": False}),
    ("bear_skin", "deco_rug_03", "Bear Skin", "A bear, spread out, head and all.", "Decor", "free", "decoration", {"bear_hide": 1}, {"solid": False}),
    ("banner_red", "deco_banner_01", "Red Banner", "A long banner for a wall.", "Decor", "wall_mount", "decoration", {"plant_fiber": 4, "wild_berry": 3, "wood": 1}),
    ("banner_green", "deco_banner_02", "Green Banner", "A long banner for a wall.", "Decor", "wall_mount", "decoration", {"plant_fiber": 4, "greenleaf": 2, "wood": 1}),
    ("barrels", "deco_barrels_01", "Barrels", "Barrels stood and laid.", "Decor", "free", "decoration", {"wood_plank": 4, "iron_ingot": 1}),
    ("crates", "deco_crates_01", "Crates", "Crates, one full of apples.", "Decor", "free", "decoration", {"wood_plank": 4}),
    ("sacks", "deco_sacks_01", "Sacks", "Tied sacks of grain.", "Decor", "free", "decoration", {"plant_fiber": 5}),
    ("woodpile", "deco_firewood_01", "Woodpile", "Split wood under a little roof.", "Decor", "free", "decoration", {"wood": 8}),
    ("antler_trophy", "deco_trophy_01", "Stag Trophy", "A skull and antlers on a board.", "Decor", "wall_mount", "decoration", {"animal_bone": 4, "wood_plank": 1}),
    ("wolf_trophy", "deco_trophy_02", "Wolf Trophy", "A wolf's skull hung with teeth.", "Decor", "wall_mount", "decoration", {"animal_bone": 3, "wolf_pelt": 1}),
    ("weapon_rack", "deco_weapon_rack_01", "Weapon Rack", "Spears, swords and a shield.", "Decor", "free", "decoration", {"wood_plank": 3, "iron_ingot": 2}),
    ("crossed_shields", "deco_shields_01", "Crossed Shields", "Two shields and a sword for a wall.", "Decor", "wall_mount", "decoration", {"wood_plank": 3, "iron_ingot": 2}),
    ("clay_pots", "deco_pots_01", "Clay Pots", "Pots and jars.", "Decor", "free", "decoration", {"stone": 2, "water": 1}),
    ("herb_rack", "deco_herb_rack_01", "Drying Rack", "Herbs, garlic and mushrooms hung to dry.", "Decor", "free", "decoration", {"wood": 2, "plant_fiber": 2, "greenleaf": 2}),
    ("cauldron", "deco_cauldron_01", "Cauldron", "Something green, on a tripod over a fire.", "Decor", "free", "decoration", {"iron_ingot": 3, "wood": 2}, {"light": (0.0, 0.25, 0.0), "energy": 1.2, "range": 5.0, "tint": "#a8ff7c"}),
    ("potted_fern", "deco_plant_01", "Potted Fern", "A fern in a big clay pot.", "Decor", "free", "decoration", {"stone": 1, "greenleaf": 1}),
    ("flower_box", "deco_plant_02", "Flower Box", "Daisies, poppies and violets.", "Decor", "free", "decoration", {"wood_plank": 1, "white_blossom": 2}, {"solid": False}),
    ("statue", "deco_statue_01", "Stone Guardian", "A hooded figure resting on a sword.", "Decor", "free", "decoration", {"stone": 15}),
    ("vegetable_bed", "deco_garden_01", "Vegetable Bed", "Cabbages and carrots in a raised bed.", "Decor", "free", "decoration", {"wood": 3, "wild_berry": 2}, {"solid": False}),
    ("scarecrow", "deco_scarecrow_01", "Scarecrow", "Straw, a sack for a head, an old hat.", "Decor", "free", "decoration", {"wood": 2, "dry_grass": 3, "plant_fiber": 2}),
    ("trough", "deco_trough_01", "Water Trough", "A hollowed log on two stones.", "Decor", "free", "decoration", {"wood": 3, "stone": 2}),
    ("training_dummy", "deco_dummy_01", "Training Dummy", "Straw on a post, cut many times.", "Decor", "free", "decoration", {"wood": 2, "dry_grass": 4}),
]

# The Wonders: one glowing thing for each finished collection of the journal (tools/collections names them as rewards). They are
# never made at a bench. Their models are their own (tools/blender/wonders.py -> assets/source_models/wonders/wonder_<id>.gltf).
# Short lights: many of them stand in one room, and it is the overlapping of lights that costs (14 ms for all at 6.5 m).
# id, name, description, snap, collection, light at (x, height, forward), colour, energy, range, extra
WONDERS = [
    ("antler_lights", "Antler Lights", "Grown, not hung. A small flame sits on every point and burns nothing.", "free", "hoof_and_paw", (0.0, 1.15, 0.15), "#6ff0d0", 2.0, 3.6),
    ("warband_skull", "The Chief's Last Word", "He always wanted to be looked up to. The coins are still not his.", "free", "goblin_warband", (0.0, 1.25, 0.25), "#a8f03c", 2.2, 3.6),
    ("dream_web", "Dream Web", "Hung over a bed it catches the bad ones. The spider sleeps better, too.", "wall_mount", "restless_dark", (0.0, 1.6, 0.35), "#a586ff", 1.8, 3.2),
    ("quiet_ember", "The Quiet Ember", "What burned in the treants. In here it only keeps you warm.", "free", "children_of_blight", (0.0, 0.8, 0.3), "#ff8a34", 3.0, 4.0),
    ("howling_moon", "Moon of the First Wolf", "It rises when the lamp goes out. So does he.", "free", "living_legends", (0.0, 0.85, 0.5), "#9cc0ff", 2.3, 3.8),
    ("healing_spring", "Healer's Spring", "Nobody carries the water in. Nobody carries it out.", "free", "healers_meadow", (0.0, 0.95, 0.0), "#5cf0c0", 2.0, 3.4),
    ("night_garden", "Night Garden under Glass", "Opens after dusk. Please do not lift the glass, it is shy.", "free", "night_garden", (0.0, 0.85, 0.35), "#76b4ff", 1.9, 3.4),
    ("whisper_bells", "Whispering Bells", "They ring for each other. If you hear your name, you are tired.", "free", "rare_and_whispering", (0.0, 1.05, 0.25), "#ff8ac4", 1.9, 3.4),
    ("promise_orrery", "Orrery of Five Promises", "Five lights that go round and never meet, and never leave.", "free", "lost_keepsakes", (0.0, 1.0, 0.3), "#ffcf70", 2.4, 3.8),
    ("dreaming_geode", "The Dreaming Stone", "Tor swears it was an ordinary boulder until somebody was nice to it.", "free", "miners_shelf", (0.0, 0.75, 0.5), "#8fb0ff", 2.3, 3.6),
    ("owl_of_the_hunt", "Owl of the Last Hunt", "It keeps the quiver. It has seen where every arrow went.", "free", "hunters_table", (0.0, 1.25, 0.35), "#ffb45a", 2.2, 3.6),
    ("heart_tree", "Little Heart Tree", "Sit by it long enough and you both breathe out at the same time.", "free", "hearts_of_forest", (0.0, 0.85, 0.35), "#dcf06a", 2.7, 4.0),
    ("hollow_house", "The Hollow House", "Somebody is at home. You never see who, only that the kettle is on.", "free", "dens_and_hollows", (0.0, 0.45, 0.5), "#ffb85a", 2.3, 3.4),
    ("star_stones", "Circle of the Old Star", "Six stones no higher than a knee, and the same star above them.", "free", "old_stones", (0.0, 0.95, 0.0), "#7fa8ff", 2.3, 3.8),
    ("unnamed_sword", "Sword of the Unnamed", "Nobody came for it. The poppies did.", "free", "what_the_war_left", (0.0, 0.6, 0.35), "#ff5a3c", 2.0, 3.4),
    ("bottled_wisps", "Bottled Wisps", "They wanted to show you something over the bog. Now they show you the room.", "free", "bad_company", (0.0, 1.1, 0.25), "#e0c0ff", 2.0, 3.6),
    ("other_wood", "Gate to the Other Wood", "The same wood, as it was before. You can't go in. It is good to know it is there.", "free", "heart_of_blight", (0.0, 1.0, 0.45), "#9cf0c0", 2.7, 4.2),
]

TEACHER = {sid: nid for nid, n in Q.NPCS.items() for sid in n.get("teaches", ())}
CRAFT_WORDS = {
    "bram": "Two old hands and yours. Enough for a chest.", "joan": "Measure twice. Then hit it.", "maud": "First the hearth, then the talking.", "tor": "Fire and iron. Hm.",
    "edric": "Good knots, clean cuts, no hurry.", "wren": "A table for things that bubble!", "ingrith": "Gently. GENTLY.",
}

HEADER_ITEM = '[gd_resource type="Resource" script_class="ItemDefinition" format=3]\n\n[ext_resource type="Script" path="res://scripts/items/item_definition.gd" id="1"]\n'


def icon_line(id_):
    return os.path.exists(os.path.join(ROOT, "assets", "icons", id_ + ".png"))


def write(rel, text):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(text)


def esc(s):
    return s.replace("\\", "\\\\").replace('"', '\\"')


def item(id_, name, desc, category, stack, weapon=None):
    out = HEADER_ITEM
    if icon_line(id_):
        out += '[ext_resource type="Texture2D" path="res://assets/icons/%s.png" id="icon"]\n' % id_
    if weapon:
        out += '[ext_resource type="Resource" path="res://data/weapons/%s.tres" id="weapon"]\n' % weapon
    out += '\n[resource]\nscript = ExtResource("1")\nid = "%s"\ndisplay_name = "%s"\ndescription = "%s"\n' % (id_, esc(name), esc(desc))
    if icon_line(id_):
        out += 'icon = ExtResource("icon")\n'
    out += 'max_stack = %d\ncategory = "%s"\n' % (stack, category)
    if weapon:
        out += 'weapon = ExtResource("weapon")\n'
    write("data/items/%s.tres" % id_, out)


def recipe(id_, order, ingredients, amount=1, at="builder_bench"):
    at = '", "'.join([at] if isinstance(at, str) else at)
    out = '[gd_resource type="Resource" script_class="RecipeDefinition" format=3]\n\n'
    out += '[ext_resource type="Script" path="res://scripts/crafting/recipe_definition.gd" id="1"]\n'
    out += '[ext_resource type="Script" path="res://scripts/items/item_definition.gd" id="2"]\n'
    out += '[ext_resource type="Resource" path="res://data/items/%s.tres" id="result"]\n' % id_
    for m in ingredients:
        assert os.path.exists(os.path.join(ROOT, "data", "items", m + ".tres")), m
        out += '[ext_resource type="Resource" path="res://data/items/%s.tres" id="%s"]\n' % (m, m)
    out += '\n[resource]\nscript = ExtResource("1")\nid = "%s"\norder = %d\nstations = PackedStringArray("%s")\nresult = ExtResource("result")\namount = %d\n' % (id_, order, at, amount)
    out += 'ingredients = Dictionary[ExtResource("2"), int]({\n' + ",\n".join('ExtResource("%s"): %d' % (m, n) for m, n in ingredients.items()) + "\n})\nexperience = 1\n"
    write("data/recipes/%s.tres" % id_, out)


def piece(id_, model, tab, snap, extra, order, material=None, cost=0):
    out = '[gd_resource type="Resource" script_class="BuildPieceDefinition" format=3]\n\n'
    out += '[ext_resource type="Script" path="res://scripts/building/build_piece_definition.gd" id="1"]\n'
    out += '[ext_resource type="Resource" path="res://data/items/%s.tres" id="item"]\n' % id_
    if material:
        out += '[ext_resource type="Resource" path="res://data/items/%s.tres" id="material"]\n' % material
    out += '\n[resource]\nscript = ExtResource("1")\nid = "%s"\nitem = ExtResource("item")\nmodel = "%s"\ntab = "%s"\nsnap = "%s"\nmenu_order = %d\n' % (id_, model, tab, snap, order)
    if material:
        out += 'material = ExtResource("material")\ncost = %d\n' % cost
    for k in ("station", "scene", "collection", "npc"):
        if k in extra:
            out += '%s = "%s"\n' % (k, extra[k])
    if "storage" in extra:
        out += "storage = %d\n" % extra["storage"]
    if extra.get("half"):
        out += "half = true\n"
    if "top" in extra:
        out += "top = %.2f\n" % extra["top"]
    if "small" in extra:
        out += 'small = "%s"\n' % extra["small"]
    if "size" in extra:
        out += "size = Vector2(%.2f, %.2f)\n" % extra["size"]
    if "turn" in extra:
        out += "turn_step = %.1f\n" % extra["turn"]
    if extra.get("solid", True) is False:
        out += "solid = false\n"
    if extra.get("doorway"):
        out += "doorway = true\n"
    if extra.get("gateway"):
        out += "gateway = true\n"
    if "light" in extra:
        out += "light_at = Vector3(%.2f, %.2f, %.2f)\nlight_energy = %.2f\nlight_range = %.1f\n" % (extra["light"] + (extra["energy"], extra["range"]))
        if "tint" in extra:
            h = extra["tint"].lstrip("#")
            out += "light_color = Color(%.3f, %.3f, %.3f, 1)\n" % tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    write("data/build/%s.tres" % id_, out)


def main():
    for k, (id_, model, name, desc, ingredients) in enumerate(MATERIALS):
        item(id_, name, desc, "build", 500)
        recipe(id_, 590 + k, ingredients, AMOUNT)
    ids = set()
    for k, entry in enumerate(PIECES):
        id_, model, name, desc, tab, snap, cat, ingredients = entry[:8]
        extra = entry[8] if len(entry) > 8 else {}
        assert id_ not in ids, id_
        ids.add(id_)
        assert os.path.exists(os.path.join(ROOT, "assets", "source_models", "wildwood", model + ".gltf")), model
        item(id_, name, desc, cat, 50)
        if isinstance(ingredients, tuple):  # built of a material: no recipe of its own
            stale = os.path.join(ROOT, "data", "recipes", id_ + ".tres")
            if os.path.exists(stale):
                os.remove(stale)
            piece(id_, model, tab, snap, extra, 600 + k, ingredients[0], math.ceil(ingredients[1] * SHARE))
        else:
            recipe(id_, 600 + k, ingredients, at=extra.get("at", "builder_bench"))
            piece(id_, model, tab, snap, extra, 600 + k)
    for k, (id_, name, desc, snap, collection, at, tint, energy, reach) in enumerate(WONDERS):
        id_ = "wonder_" + id_
        scene = "assets/source_models/wonders/%s.gltf" % id_
        assert os.path.exists(os.path.join(ROOT, scene)), scene
        item(id_, name, desc, "decoration", 5)
        piece(id_, "", "Wonders", snap, {"scene": "res://" + scene, "collection": collection, "light": at, "energy": energy, "range": reach, "tint": tint}, 850 + k)
    # The crafting stations: made like any other thing, carried, put up as pieces of the tab "Stations".
    for k, id_ in enumerate(STATIONS):
        text = open(os.path.join(ROOT, "data", "stations", id_ + ".tres")).read()
        name = re.search(r'^display_name = "(.*)"', text, re.M).group(1)
        desc = re.search(r'^description = "(.*)"', text, re.M).group(1)
        cost = {m: int(n) for m, n in re.findall(r'"(\w+)": (\d+)', re.search(r"build_cost = .*?\((\{.*?\})\)", text, re.S).group(1))}
        item(id_, name, desc, "station", 5)
        recipe(id_, 20 + k, cost, at="hand" if id_ in BY_HAND else ("npc_" + TEACHER[id_], "workbench") if id_ in TEACHER else "workbench")
        piece(id_, "", "Stations", "free", {"station": id_}, 900 + k)
    # The people of the camp: each swears an oath, a token that is put up like a piece; there they stand from then on.
    for k, (nid, n) in enumerate((i, x) for i, x in Q.NPCS.items() if x.get("oath")):
        id_, first = "oath_" + nid, n["name"].replace("Old ", "").replace("Captain ", "").replace("Brother ", "").split(" ")[0]
        item(id_, n["oath"], "%s swore to stand by you. Put the token down in your camp, and there %s will be." % (n["name"], first), "oath", 1)
        text = open(os.path.join(ROOT, "data", "items", id_ + ".tres")).read()
        write("data/items/%s.tres" % id_, text.rstrip("\n") + '\nmodel_3d = "res://assets/source_models/items/%s.gltf"\n' % id_)
        piece(id_, "", "", "free", {"npc": nid, "solid": True}, 950 + k)
        craft = os.path.join(ROOT, "data", "crafting", "npc_%s.tres" % nid)
        if n.get("teaches"):  # what is made with them
            icon = '[ext_resource type="Texture2D" path="res://assets/icons/%s.png" id="icon"]\n' % id_ if icon_line(id_) else ""
            write("data/crafting/npc_%s.tres" % nid, '[gd_resource type="Resource" script_class="StationDefinition" format=3]\n\n'
                  '[ext_resource type="Script" path="res://scripts/crafting/station_definition.gd" id="1"]\n' + icon + '\n[resource]\nscript = ExtResource("1")\n'
                  'id = "npc_%s"\ndisplay_name = "%s"\ndescription = "%s"\nverb = "Make"\n' % (nid, n["name"], esc(CRAFT_WORDS[nid])) + ('icon = ExtResource("icon")\n' if icon else ""))
        elif os.path.exists(craft):
            os.remove(craft)
    # The building hammer: the tool that opens building mode.
    write("data/weapons/building_hammer.tres", '[gd_resource type="Resource" script_class="WeaponDefinition" format=3]\n\n'
          '[ext_resource type="Script" path="res://scripts/combat/weapon_definition.gd" id="1"]\n\n[resource]\nscript = ExtResource("1")\n'
          'id = "building_hammer"\ndisplay_name = "Building Hammer"\nkind = "tool"\nmove_multiplier = 0.6\nharvest_damage = {}\n'
          'model_3d = "res://assets/source_models/tools/building_hammer.gltf"\ndamage_3d = 1\n')
    item("building_hammer", "Building Hammer", "Take it in hand to build: walls, roofs, furniture. Pieces are made at the Builder's Bench.", "tool", 1, "building_hammer")
    print("%d pieces, %d wonders and %d building materials written" % (len(PIECES), len(WONDERS), len(MATERIALS)))


if __name__ == "__main__":
    main()
