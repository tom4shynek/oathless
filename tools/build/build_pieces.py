"""Everything the player builds with: one table here writes, for each piece,
  data/items/<id>.tres     the piece as an item (what the builder's bench makes, what the build menu spends)
  data/recipes/<id>.tres   its recipe at the builder's bench
  data/build/<id>.tres     BuildPieceDefinition: which kit model, which tab of the build menu, how it snaps, light
and the building hammer (item + weapon). Change pieces here, never in the .tres.

  python3 tools/build/build_pieces.py     (then re-import in Godot)
Icons: assets/icons/<id>.png from tools/render/build_icons.gd (run this again afterwards so the items name them)."""
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

# id, kit model, name, description, tab, snap, item category, recipe {material: n}, extra
# snap: floor | wall | gable | pillar | roof | door | gate | fence | free | wall_mount
PIECES = [
    # ---- foundations
    ("floor_boards", "build_floor_01", "Plank Floor", "A floor of oak boards on a stone footing. Walls stand on its edges.", "Foundations", "floor", "build", {"wood_plank": 4, "stone": 4}),
    ("floor_flagstone", "build_floor_02", "Flagstone Floor", "Big flat stones on a footing.", "Foundations", "floor", "build", {"stone": 9}),
    ("floor_cobble", "build_floor_03", "Cobbled Floor", "Rough cobbles, for a yard or a workshop.", "Foundations", "floor", "build", {"stone": 7}),
    ("stone_steps", "build_steps_01", "Stone Steps", "Three steps up to a floor.", "Foundations", "free", "build", {"stone": 5}, {"turn": 90.0, "solid": False}),
    # ---- walls
    ("wall_log", "build_wall_log_01", "Log Wall", "Logs laid one on another.", "Walls", "wall", "build", {"wood": 6}),
    ("wall_log_window", "build_wall_log_02", "Log Wall, Window", "Logs with a shuttered window.", "Walls", "wall", "build", {"wood": 5, "wood_plank": 1}),
    ("wall_log_door", "build_wall_log_03", "Log Wall, Doorway", "Logs round a doorway. A door can hang in it.", "Walls", "wall", "build", {"wood": 5}, {"doorway": True}),
    ("wall_log_low", "build_wall_log_04", "Low Log Wall", "Waist-high, for a porch or a pen.", "Walls", "wall", "build", {"wood": 3}),
    ("wall_stone", "build_wall_stone_01", "Stone Wall", "Cut stone in courses.", "Walls", "wall", "build", {"stone": 9, "wood": 1}),
    ("wall_stone_window", "build_wall_stone_02", "Stone Wall, Window", "Cut stone with a barred window.", "Walls", "wall", "build", {"stone": 8, "iron_ingot": 1}),
    ("wall_stone_door", "build_wall_stone_03", "Stone Wall, Archway", "An arched doorway in cut stone. A door can hang in it.", "Walls", "wall", "build", {"stone": 8}, {"doorway": True}),
    ("wall_stone_low", "build_wall_stone_04", "Low Stone Wall", "Waist-high cut stone with a cap.", "Walls", "wall", "build", {"stone": 4}),
    ("wall_timber", "build_wall_timber_01", "Timbered Wall", "An oak frame filled with lime plaster.", "Walls", "wall", "build", {"wood_plank": 3, "stone": 3, "dry_grass": 2}),
    ("wall_timber_window", "build_wall_timber_02", "Timbered Wall, Window", "Oak and plaster with a shuttered window.", "Walls", "wall", "build", {"wood_plank": 4, "stone": 2, "dry_grass": 2}),
    ("wall_timber_door", "build_wall_timber_03", "Timbered Wall, Doorway", "Oak and plaster round a doorway. A door can hang in it.", "Walls", "wall", "build", {"wood_plank": 3, "stone": 2, "dry_grass": 1}, {"doorway": True}),
    ("wall_timber_low", "build_wall_timber_04", "Low Timbered Wall", "A low frame on a stone sill.", "Walls", "wall", "build", {"wood_plank": 2, "stone": 2}),
    ("pillar_oak", "build_pillar_01", "Oak Post", "A squared post with braces, for a corner or a porch.", "Walls", "pillar", "build", {"wood": 3, "stone": 1}),
    ("pillar_stone", "build_pillar_02", "Stone Pillar", "A pillar of cut stone.", "Walls", "pillar", "build", {"stone": 6}),
    ("door_plank", "build_door_01", "Plank Door", "Hangs in a doorway. E opens and shuts it.", "Walls", "door", "build", {"wood_plank": 4, "iron_ingot": 1}),
    ("door_iron", "build_door_02", "Iron-bound Door", "Dark oak and iron. Hangs in a doorway.", "Walls", "door", "build", {"wood_plank": 5, "iron_ingot": 3}),
    # ---- roofs
    ("roof_thatch", "build_roof_thatch_01", "Thatched Roof", "One slope of thatch over a cell, from the eave up.", "Roofs", "roof", "build", {"dry_grass": 6, "wood": 2}),
    ("ridge_thatch", "build_ridge_thatch_01", "Thatched Ridge", "Both slopes over one cell, with a bound ridge.", "Roofs", "ridge", "build", {"dry_grass": 7, "wood": 2, "plant_fiber": 1}),
    ("roof_shingle", "build_roof_shingle_01", "Shingle Roof", "One slope of split oak shingles.", "Roofs", "roof", "build", {"wood_plank": 4, "resin": 1}),
    ("ridge_shingle", "build_ridge_shingle_01", "Shingle Ridge", "Both slopes of shingles over one cell.", "Roofs", "ridge", "build", {"wood_plank": 5, "resin": 1}),
    ("gable_log", "build_gable_log_01", "Log Gable", "Closes the end of a roof slope. R turns it.", "Roofs", "gable", "build", {"wood": 4}),
    ("gable_stone", "build_gable_stone_01", "Stone Gable", "Closes the end of a roof slope. R turns it.", "Roofs", "gable", "build", {"stone": 6}),
    ("gable_timber", "build_gable_timber_01", "Timbered Gable", "Closes the end of a roof slope. R turns it.", "Roofs", "gable", "build", {"wood_plank": 2, "stone": 2, "dry_grass": 1}),
    ("peak_log", "build_peak_log_01", "Log Peak Gable", "Closes the end of a ridge roof.", "Roofs", "gable", "build", {"wood": 4}),
    ("peak_stone", "build_peak_stone_01", "Stone Peak Gable", "Closes the end of a ridge roof.", "Roofs", "gable", "build", {"stone": 6}),
    ("peak_timber", "build_peak_timber_01", "Timbered Peak Gable", "Closes the end of a ridge roof.", "Roofs", "gable", "build", {"wood_plank": 2, "stone": 2, "dry_grass": 1}),
    # ---- fences
    ("fence_rail", "build_fence_01", "Rail Fence", "Split rails between posts.", "Fences", "fence", "build", {"wood": 3}),
    ("palisade", "build_fence_02", "Palisade", "Sharpened stakes bound together.", "Fences", "fence", "build", {"wood": 6, "plant_fiber": 2}),
    ("gateway_rail", "build_gate_01", "Fence Gateway", "Posts for a gate in a rail fence.", "Fences", "fence", "build", {"wood": 2}, {"gateway": True}),
    ("gateway_palisade", "build_gate_02", "Palisade Gateway", "A gateway in a palisade, under antlers and a banner.", "Fences", "fence", "build", {"wood": 5, "plant_fiber": 2, "leather": 1}, {"gateway": True}),
    ("gate_rail", "build_gate_leaf_01", "Rail Gate", "Hangs in a fence gateway. E opens it.", "Fences", "gate", "build", {"wood_plank": 3, "plant_fiber": 1}),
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
    ("storage_chest", "furn_chest_01", "Iron-bound Chest", "A heavy chest for a corner.", "Furniture", "free", "furniture", {"wood_plank": 3, "iron_ingot": 2}),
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


def recipe(id_, order, ingredients):
    out = '[gd_resource type="Resource" script_class="RecipeDefinition" format=3]\n\n'
    out += '[ext_resource type="Script" path="res://scripts/crafting/recipe_definition.gd" id="1"]\n'
    out += '[ext_resource type="Script" path="res://scripts/items/item_definition.gd" id="2"]\n'
    out += '[ext_resource type="Resource" path="res://data/items/%s.tres" id="result"]\n' % id_
    for m in ingredients:
        assert os.path.exists(os.path.join(ROOT, "data", "items", m + ".tres")), m
        out += '[ext_resource type="Resource" path="res://data/items/%s.tres" id="%s"]\n' % (m, m)
    out += '\n[resource]\nscript = ExtResource("1")\nid = "%s"\norder = %d\nstations = PackedStringArray("builder_bench")\nresult = ExtResource("result")\namount = 1\n' % (id_, order)
    out += 'ingredients = Dictionary[ExtResource("2"), int]({\n' + ",\n".join('ExtResource("%s"): %d' % (m, n) for m, n in ingredients.items()) + "\n})\nexperience = 1\n"
    write("data/recipes/%s.tres" % id_, out)


def piece(id_, model, tab, snap, extra):
    out = '[gd_resource type="Resource" script_class="BuildPieceDefinition" format=3]\n\n'
    out += '[ext_resource type="Script" path="res://scripts/building/build_piece_definition.gd" id="1"]\n'
    out += '[ext_resource type="Resource" path="res://data/items/%s.tres" id="item"]\n' % id_
    out += '\n[resource]\nscript = ExtResource("1")\nid = "%s"\nitem = ExtResource("item")\nmodel = "%s"\ntab = "%s"\nsnap = "%s"\n' % (id_, model, tab, snap)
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
    ids = set()
    for k, entry in enumerate(PIECES):
        id_, model, name, desc, tab, snap, cat, ingredients = entry[:8]
        extra = entry[8] if len(entry) > 8 else {}
        assert id_ not in ids, id_
        ids.add(id_)
        assert os.path.exists(os.path.join(ROOT, "assets", "source_models", "wildwood", model + ".gltf")), model
        item(id_, name, desc, cat, 50)
        recipe(id_, 600 + k, ingredients)
        piece(id_, model, tab, snap, extra)
    # The building hammer: the tool that opens building mode.
    write("data/weapons/building_hammer.tres", '[gd_resource type="Resource" script_class="WeaponDefinition" format=3]\n\n'
          '[ext_resource type="Script" path="res://scripts/combat/weapon_definition.gd" id="1"]\n\n[resource]\nscript = ExtResource("1")\n'
          'id = "building_hammer"\ndisplay_name = "Building Hammer"\nkind = "tool"\nmove_multiplier = 0.6\nharvest_damage = {}\n'
          'model_3d = "res://assets/source_models/tools/building_hammer.gltf"\ndamage_3d = 1\n')
    item("building_hammer", "Building Hammer", "Take it in hand to build: walls, roofs, furniture. Pieces are made at the Builder's Bench.", "tool", 1, "building_hammer")
    print("%d pieces written" % len(PIECES))


if __name__ == "__main__":
    main()
