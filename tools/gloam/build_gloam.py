#!/usr/bin/env python3
"""Content of the Gloamfields -> data/: items, enemies, who lives where, what can be gathered, chests.
    python3 tools/gloam/build_gloam.py        (then re-import; new items need item_icons.gd first)
Change it here, never in the .tres files it writes."""
import os, re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
DATA = os.path.join(ROOT, "data")

# ---------------------------------------------------------------- items: id -> (name, words, category, heals)
ITEMS = {
    "bog_iron": ("Bog Iron", "Rust the marsh has pressed into stone.", "material", 0),
    "lead_ore": ("Lead Ore", "Dull, soft and far too heavy.", "material", 0),
    "slate": ("Slate", "Splits clean along the grain.", "material", 0),
    "chalk": ("Chalk", "White on the fingers. Good for circles on floors.", "material", 0),
    "rock_salt": ("Rock Salt", "Keeps meat, and some say worse things, away.", "material", 0),
    "clay": ("Clay", "Cold, wet and willing.", "material", 0),
    "jet": ("Jet", "Wood that has been dead long enough to shine.", "material", 0),
    "peat": ("Peat", "Burns slowly and smells of old rain.", "material", 0),
    "brick": ("Brick", "Fired by people who still meant to build.", "material", 0),
    "bog_iron_ingot": ("Bog Iron Ingot", "Black iron with a grain like wood.", "material", 0),
    "lead_ingot": ("Lead Ingot", "Soft enough to take a thumbprint.", "material", 0),
    "yew_wood": ("Yew Wood", "Bends without a word of complaint.", "material", 0),
    "hawthorn_wood": ("Hawthorn Wood", "Hard, and never to be cut without asking.", "material", 0),
    "apple_wood": ("Apple Wood", "Sweet smoke, close grain.", "material", 0),
    "henbane": ("Henbane", "Sleep, of one kind or the other.", "material", 0),
    "wormwood": ("Wormwood", "Bitter enough to keep a promise by.", "material", 0),
    "yarrow": ("Yarrow", "Closes what a blade has opened.", "material", 0),
    "nettle": ("Nettle", "Stings the hand, feeds the pot.", "material", 0),
    "comfrey": ("Comfrey", "The old folk called it knitbone.", "material", 0),
    "mandrake_root": ("Mandrake Root", "It has a face. It is better not to look for it.", "material", 0),
    "wild_garlic": ("Wild Garlic", "You smell the wood it grows in before you see it.", "material", 0),
    "ghost_pipe": ("Ghost Pipe", "A flower that has never needed the sun.", "material", 0),
    "bluewort": ("Bluewort", "Dyes cloth the colour of evening.", "material", 0),
    "flax": ("Flax", "A shirt, some months early.", "material", 0),
    "hemp": ("Hemp", "Rope that has not been twisted yet.", "material", 0),
    "burlap": ("Burlap", "Sacking. Somebody has cut two holes in it.", "material", 0),
    "barley": ("Barley", "Green for years. It will not ripen.", "food", 1),
    "hops": ("Hops", "The inn has not brewed for a long time.", "material", 0),
    "pumpkin": ("Pumpkin", "Grey-green, dense and sweeter than it looks.", "food", 3),
    "cabbage": ("Cabbage", "The slugs have left you most of it.", "food", 2),
    "turnip": ("Turnip", "Nobody's favourite. Everybody's supper.", "food", 2),
    "crab_apple": ("Crab Apple", "Small, hard and sour to the core.", "food", 2),
    "deer_hide": ("Fallow Hide", "Thin and soft, with faint grey spots.", "material", 0),
    "fallow_antler": ("Fallow Antler", "Broad as an open hand.", "material", 0),
    "hog_hide": ("Hog Hide", "Thick, bristly, hard to ruin.", "material", 0),
    "hound_pelt": ("Hound Pelt", "There is still the mark of a collar in it.", "material", 0),
    "bull_horn": ("Bull Horn", "Bramble has grown into the bone.", "material", 0),
    "wool": ("Matted Wool", "Years of it, with half a hedge inside.", "material", 0),
    "tallow": ("Tallow", "Candles, once somebody finds a wick.", "material", 0),
    "raven_feather": ("Raven Feather", "Black, and blue when it turns.", "material", 0),
    "hexed_sack": ("Hexed Sack", "The hood of a man who still gets up to work.", "material", 0),
    "straw_heart": ("Straw Heart", "A knot of straw. It is warm.", "material", 0),
    "witch_hair_charm": ("Witch-hair Charm", "Nine knots, and you should not undo any.", "material", 0),
    "last_sheaf": ("The Last Sheaf", "What the Reeve sold, and what the land has wanted back ever since.", "material", 0),
}
RARE = {"last_sheaf": 3, "straw_heart": 1, "witch_hair_charm": 1}

# ---------------------------------------------------------------- creatures
# id: name, forest counterpart's (health, damage, level), walk / run clip speed, chase, radius, height, half length, poise, aggro, attack (range, time, hit at, cooldown), loot, more
C = ("coin", 5, 10, 1.0)
ENEMIES = {
    "hexed_farmer": ("Hexed Farmer", (10, 3, 3), .39, 2.24, 3.75, .34, 2.0, 0, .1, 11, (1.9, .95, .5, 1.2), [("coin", 4, 9, .8), ("burlap", 1, 2, .55), ("hexed_sack", 1, 1, .2), ("barley", 1, 2, .3)], {}),
    "hexed_reaper": ("Hexed Reaper", (14, 3, 5), .43, 2.12, 4.05, .38, 2.45, 0, .25, 13, (2.4, 1.14, .5, 1.3), [("coin", 6, 12, .9), ("burlap", 1, 2, .5), ("hexed_sack", 1, 1, .3), ("straw_heart", 1, 1, .08)], {}),
    "hexed_miller": ("Hexed Miller", (48, 6, 9), .41, 1.72, 3.1, .7, 2.7, 0, .8, 13, (2.8, 1.5, .5, 1.6), [("coin", 18, 32, 1), ("hexed_sack", 1, 2, 1), ("bog_iron_ingot", 1, 2, .6), ("burlap", 2, 4, .8), ("primal_essence", 1, 1, .2)],
                     {"elite": True, "special": "shock", "special_anim": "attack", "special_min": 0.0, "special_max": 3.4, "special_damage": 5, "special_time": 1.6, "special_cooldown": 8.0, "special_radius": 3.4}),
    "hedge_witch": ("Hedge Witch", (7, 4, 3), .46, 2.22, 3.4, .32, 1.85, 0, .0, 13, (11.0, 1.15, .5, 2.0), [("coin", 6, 11, .8), ("henbane", 1, 2, .5), ("wormwood", 1, 2, .4), ("witch_hair_charm", 1, 1, .15)],
                    {"attack_kind_3d": "ranged", "attack_anim_3d": "cast", "projectile_speed_3d": 9.5, "projectile_style": "venom", "attack_poison": 3, "keep_distance_3d": 5.0}),
    "witch_matron": ("Witch Matron", (36, 5, 7), .38, 1.99, 3.2, .4, 2.5, 0, .5, 14, (11.0, 1.3, .5, 2.0), [("coin", 16, 28, 1), ("witch_hair_charm", 1, 2, 1), ("ghost_pipe", 1, 3, .7), ("spirit_essence", 1, 1, .4), ("primal_essence", 1, 1, .25)],
                     {"elite": True, "attack_kind_3d": "ranged", "attack_anim_3d": "cast", "projectile_speed_3d": 10.0, "projectile_style": "venom", "attack_poison": 4, "keep_distance_3d": 5.0,
                      "special": "bolt", "special_anim": "cast", "special_min": 2.0, "special_max": 11.0, "special_damage": 3, "special_time": 1.3, "special_cooldown": 7.0, "special_style": "crystal", "special_count": 5}),
    "shroud_walker": ("Shroud Walker", (12, 3, 6), .49, 2.45, 3.5, .34, 1.9, 0, .1, 10, (1.9, .95, .5, 1.2), [("animal_bone", 1, 2, .8), ("coin", 3, 8, .5), ("ancient_fragment", 1, 1, .25), ("lead_ore", 1, 1, .2)], {}),
    "field_scarecrow": ("Field Scarecrow", (30, 5, 10), .57, 2.81, 3.7, .45, 2.4, 0, .35, 8, (2.1, 1.15, .5, 1.3), [("burlap", 1, 3, .9), ("wood", 1, 2, .7), ("straw_heart", 1, 1, .3), ("raven_feather", 1, 2, .3)], {}),
    "harvest_effigy": ("Harvest Effigy", (110, 9, 18), .73, 2.29, 2.7, 1.05, 5.1, 0, 1.0, 13, (3.1, 1.5, .5, 1.5), [("straw_heart", 1, 2, 1), ("hardwood", 2, 4, .8), ("burlap", 2, 5, 1), ("spirit_essence", 1, 1, .5), ("primal_essence", 1, 2, .5)],
                       {"elite": True, "special": "shock", "special_anim": "attack", "special_min": 0.0, "special_max": 4.2, "special_damage": 8, "special_time": 1.7, "special_cooldown": 7.0, "special_radius": 4.0, "special_slow": .5, "special_slow_time": 1.2}),
    "pumpkin_head": ("Pumpkin Head", (46, 6, 15), .80, 3.14, 3.6, .5, 2.5, 0, .5, 12, (2.2, 1.25, .5, 1.4), [("pumpkin", 1, 3, 1), ("straw_heart", 1, 1, .2), ("hardwood", 1, 2, .4), ("spirit_essence", 1, 1, .15)],
                     {"special": "bolt", "special_anim": "attack", "special_min": 3.5, "special_max": 10.0, "special_damage": 5, "special_time": 1.25, "special_cooldown": 5.0, "special_style": "fire", "special_count": 1}),
    "gourd_crawler": ("Gourd Crawler", (22, 3, 7), .73, 2.67, 3.8, .55, 1.15, .45, .35, 10, (1.9, .9, .5, 1.4), [("pumpkin", 1, 2, .7), ("venom_sac", 1, 1, .3), ("monster_essence", 1, 1, .15)],
                      {"attack_poison": 3, "projectile_speed_3d": 11.0, "special": "bolt", "special_anim": "cast", "special_min": 3.5, "special_max": 9.5, "special_damage": 2, "special_time": 1.1, "special_cooldown": 6.0,
                       "special_style": "venom", "special_count": 1, "special_slow": .5, "special_slow_time": 2.0}),
    "mandrake": ("Mandrake", (9, 2, 2), .29, 1.21, 2.7, .28, .85, 0, .0, 8, (1.4, 1.0, .5, 1.5), [("mandrake_root", 1, 1, .7), ("monster_essence", 1, 1, .1)],
                 {"special": "shock", "special_anim": "attack", "special_min": 0.0, "special_max": 3.0, "special_damage": 1, "special_time": 1.0, "special_cooldown": 7.0, "special_radius": 3.0, "special_slow": .5, "special_slow_time": 1.8}),
    "gaunt_hound": ("Gaunt Hound", (10, 2, 2), .0, .0, 5.4, .32, 1.15, .5, .0, 13, (1.6, .85, .5, 1.0), [("raw_meat", 1, 1, .6), ("hound_pelt", 1, 1, .7), ("animal_bone", 1, 1, .4)], {"pastime": "howl"}),
    "black_shuck": ("Black Shuck", (44, 5, 6), .0, .0, 5.7, .55, 1.85, .8, .6, 15, (2.1, .85, .5, 1.1), [("hound_pelt", 2, 3, 1), ("spirit_essence", 1, 1, .5), ("jet", 1, 2, .6), ("primal_essence", 1, 1, .25)],
                    {"elite": True, "pastime": "howl", "special": "howl", "special_anim": "howl", "special_min": 0.0, "special_max": 14.0, "special_time": 2.0, "special_cooldown": 18.0}),
    "bramble_bull": ("Bramble Bull", (30, 5, 8), .0, .0, 4.9, .62, 1.9, .8, .75, 9, (2.4, 1.15, .5, 1.4), [("raw_meat", 2, 4, 1), ("bull_horn", 1, 2, .7), ("animal_hide", 1, 2, .8), ("tallow", 1, 2, .6)], {}),
    "field_hog": ("Field Hog", (16, 3, 4), .0, .0, 4.8, .42, 1.25, .55, .35, 0, (1.75, .8, .5, 1.3), [("raw_meat", 1, 2, 1), ("hog_hide", 1, 1, .9), ("tallow", 1, 1, .5)], {"temper": "neutral", "leash_radius_3d": 30.0, "pastime": "graze"}),
    "black_goat": ("Black Goat", (12, 3, 4), .0, .0, 4.6, .34, 1.6, .45, .2, 0, (1.7, .95, .5, 1.3), [("raw_meat", 1, 2, 1), ("animal_hide", 1, 1, .8), ("bull_horn", 1, 1, .15)], {"temper": "neutral", "leash_radius_3d": 30.0, "pastime": "graze"}),
    "fallow_deer": ("Fallow Deer", (8, 0, 1), .0, .0, 7.4, .36, 1.9, .55, .0, 0, None, [("raw_meat", 1, 2, 1), ("deer_hide", 1, 1, 1), ("fallow_antler", 1, 1, .35)], {"temper": "skittish", "leash_radius_3d": 60.0, "pastime": "graze"}),
    "stray_sheep": ("Stray Sheep", (8, 0, 1), .0, .0, 4.6, .42, 1.2, .5, .0, 0, None, [("wool", 1, 3, 1), ("raw_meat", 1, 1, 1), ("tallow", 1, 1, .4)], {"temper": "skittish", "leash_radius_3d": 45.0, "pastime": "graze"}),
    "black_hare": ("Black Hare", (2, 0, 1), .0, .0, 6.6, .16, .6, .25, .0, 5, None, [("raw_meat", 1, 1, 1), ("small_hide", 1, 1, .8)], {"temper": "timid", "leash_radius_3d": 40.0, "pastime": "graze"}),
    "fog_fox": ("Fog Fox", (14, 0, 8), .0, .0, 7.2, .24, .95, .35, .0, 8, None, [("spirit_essence", 1, 1, 1), ("ghost_pipe", 1, 2, .6)], {"temper": "timid", "leash_radius_3d": 60.0, "pastime": "graze"}),
    "gallows_raven": ("Gallows Raven", (5, 2, 2), .0, .0, 2.6, .25, .7, .2, .0, 0, (1.2, .85, .5, 1.2), [("raven_feather", 1, 3, 1)], {"temper": "neutral", "leash_radius_3d": 20.0, "pastime": "graze"}),
    "hollow_reeve": ("The Hollow Reeve", (420, 14, 28), 1.19, 3.30, 3.6, 1.35, 5.6, 0, 1.0, 17, (4.2, 2.0, .5, 1.3), [("last_sheaf", 1, 1, 1), ("coin", 160, 240, 1), ("straw_heart", 3, 5, 1), ("primal_essence", 2, 3, 1), ("spirit_essence", 3, 5, 1), ("bog_iron_ingot", 3, 5, 1)],
                     {"elite": True, "scene_3d": "res://scenes/enemies/hollow_reeve_3d.tscn", "leash_radius_3d": 40.0}),
}
# Clip speeds of the beasts are measured from their rig (ground speed of a planted foot).
SPEEDS = {"gaunt_hound": (.74, 5.01), "black_shuck": (.93, 5.9), "bramble_bull": (.67, 4.9), "field_hog": (.57, 3.5), "black_goat": (.61, 4.07), "fallow_deer": (.58, 4.5), "stray_sheep": (.46, 2.75),
          "black_hare": (.53, 3.7), "fog_fox": (.5, 3.25), "gallows_raven": (.34, 1.4)}
BASE = 16

# ---------------------------------------------------------------- who lives where: members, habitats, bands, spread, apart, roam, respawn
F, R, W, S, SC = "hexed_farmer", "hexed_reaper", "hedge_witch", "shroud_walker", "field_scarecrow"
SPAWNS = {
    "gl_field_hands": ([F, F, F, F], "field pasture", 42, 5, 40, 0, 200), "gl_patrols": ([R, F, F, F], "road", 34, 3.5, 55, 0, 200), "gl_reapers": ([R, R], "field pasture", 24, 4, 50, 0, 200),
    "gl_processions": ([F, F, F, R, R], "road pasture", 10, 3.5, 90, .5, 260), "gl_wood_hands": ([F, F, R], "wood", 24, 4, 45, 0, 200),
    "gl_scarecrows": ([SC, SC], "field pasture", 36, 5, 42, 0, 220), "gl_lone_scarecrows": ([SC], "road field", 26, 1.5, 40, 0, 220),
    "gl_pumpkin_heads": (["pumpkin_head"], "gloam_witch gloam_dead wood", 20, 2, 60, 0, 240), "gl_effigies": (["harvest_effigy"], "pasture", 4, 2, 200, 0, 420),
    "gl_crawlers": (["gourd_crawler"] * 3, "wood field", 34, 4, 45, 0, 200), "gl_mandrakes": (["mandrake"] * 4, "gloam_yew gloam_witch wood shore", 36, 4, 42, 0, 180),
    "gl_dead": ([S, S, S], "wood gloam_yew gloam_dead", 38, 4, 45, 0, 200), "gl_drowned": ([S, S], "shore gloam_alder", 14, 4, 45, 0, 200),
    "gl_witches": ([W, W], "gloam_witch gloam_spruce wood", 22, 3.5, 60, 0, 240), "gl_witch_and_goat": ([W, "black_goat", "black_goat"], "wood pasture", 10, 4, 90, 0, 240),
    "gl_hounds": (["gaunt_hound"] * 3, "wood gloam_thorn gloam_dead", 42, 4, 42, 0, 180), "gl_hunting_hounds": (["gaunt_hound"] * 4, "wood pasture", 10, 4, 90, .65, 240),
    "gl_bulls": (["bramble_bull"], "pasture gloam_thorn", 30, 2, 50, 0, 220), "gl_hogs": (["field_hog"] * 2, "wood field pasture", 42, 5, 40, 0, 180), "gl_roaming_hogs": (["field_hog"] * 4, "wood pasture", 13, 6, 70, .35, 200),
    "gl_deer": (["fallow_deer"] * 4, "pasture wood", 34, 8, 60, 0, 200), "gl_roaming_deer": (["fallow_deer"] * 5, "pasture wood", 22, 8, 70, .5, 200), "gl_deer_pairs": (["fallow_deer"] * 2, "wood", 22, 6, 45, 0, 200),
    "gl_sheep": (["stray_sheep"] * 5, "pasture", 24, 7, 70, .2, 200), "gl_hares": (["black_hare"] * 2, "pasture field gloam_edge", 66, 6, 26, 0, 150), "gl_foxes": (["fog_fox"], "wood gloam_spruce", 9, 2, 140, .3, 420),
    "gl_ravens": (["gallows_raven"] * 3, "field gloam_dead road", 24, 3, 55, 0, 160), "gl_goats": (["black_goat"] * 3, "pasture gloam_thorn", 12, 6, 80, .2, 200),
}

# ---------------------------------------------------------------- gathering: families, item, min, max, extras, per hectare, patch (min, max), regions, places, more
OPEN = "gloam_pasture gloam_copse gloam_orchard gloam_thorn"
DARK = "gloam_spruce gloam_yew gloam_witch gloam_dead gloam_oak"
GATHER = {
    "ore_bogiron": ("rock", "bog_iron", 2, 3, [("jet", 1, 1, .06)], .5, (1, 3), "", {"blackpeat_diggings": 5, "drownstone_kirk": 1}, {"near_water": True, "max_health": 15, "chip": (.38, .24, .16)}),
    "ore_lead": ("rock", "lead_ore", 2, 3, [("stone", 1, 2, .5)], .5, (1, 3), "", {"slatecut_quarry": 4}, {"max_health": 15, "chip": (.5, .52, .56)}),
    "ore_slate": ("rock", "slate", 2, 4, [], .55, (1, 3), "", {"slatecut_quarry": 6}, {"max_health": 11, "chip": (.36, .4, .44)}),
    "ore_chalk": ("rock", "chalk", 2, 4, [], .32, (1, 2), "gloam_pasture gloam_copse gloam_orchard", {"claybank_pits": 1}, {"max_health": 9, "chip": (.8, .8, .76)}),
    "ore_salt": ("rock", "rock_salt", 2, 3, [], .24, (1, 2), "gloam_pasture gloam_copse gloam_thorn", {"slatecut_quarry": 1}, {"max_health": 11, "chip": (.8, .74, .7)}),
    "ore_clay": ("rock", "clay", 3, 5, [], .35, (1, 3), "", {"claybank_pits": 6}, {"near_water": True, "max_health": 8, "chip": (.5, .36, .28)}),
    "ore_jet": ("rock", "jet", 1, 2, [("coal", 1, 2, .5)], .22, (1, 2), DARK, {"blackpeat_diggings": 2, "slatecut_quarry": 1}, {"max_health": 17, "chip": (.12, .13, .15)}),
    "herb_henbane": ("plant", "henbane", 1, 2, [], .7, (2, 4), OPEN, {"coven_dell": 2, "bramblewitch_hollow": 2}, {}),
    "herb_wormwood": ("plant", "wormwood", 1, 2, [], .8, (2, 5), OPEN, {}, {}),
    "herb_yarrow": ("plant", "yarrow", 1, 2, [], 1.0, (2, 5), OPEN, {}, {}),
    "herb_nettle": ("plant", "nettle", 1, 3, [], 1.1, (2, 5), "", {"fallow_croft": 1, "marrow_farm": 1}, {}),
    "herb_comfrey": ("plant", "comfrey", 1, 2, [], .7, (2, 4), "", {}, {"near_water": True}),
    "herb_mandrake": ("plant", "mandrake_root", 1, 1, [], .25, (1, 3), "gloam_yew gloam_witch gloam_dead", {"orlas_kirk": 1, "coven_dell": 1}, {}),
    "herb_wildgarlic": ("plant", "wild_garlic", 1, 2, [], 1.0, (3, 6), DARK + " gloam_copse gloam_alder", {}, {}),
    "herb_ghostpipe": ("plant", "ghost_pipe", 1, 1, [], .35, (2, 4), "gloam_spruce gloam_yew gloam_witch", {}, {}),
    "fibre_flax": ("plant", "flax", 1, 3, [("bluewort", 1, 1, .15)], .8, (3, 6), OPEN, {}, {}),
    "fibre_hemp": ("plant", "hemp", 1, 3, [], .6, (2, 5), OPEN, {}, {}),
    "food_barley": ("plant", "barley", 1, 3, [], .7, (3, 6), OPEN, {"grindbone_mill": 2, "widows_mill": 2}, {}),
    "food_cabbage": ("plant", "cabbage", 1, 1, [], .4, (2, 5), OPEN, {"fallow_croft": 2, "marrow_farm": 2, "hollowthorpe": 1}, {}),
    "food_crabapple": ("plant", "crab_apple", 1, 3, [], .5, (1, 3), "gloam_orchard gloam_copse gloam_pasture", {}, {}),
    "food_hops": ("plant", "hops", 1, 2, [], .3, (2, 4), OPEN, {"emberwick": 1}, {}),
    "food_pumpkin": ("plant", "pumpkin", 1, 1, [], .5, (2, 4), OPEN, {"lanternpatch": 5, "old_gourd_farm": 5}, {}),
    "food_turnip": ("plant", "turnip", 1, 2, [], .5, (3, 5), OPEN, {"fallow_croft": 1, "marrow_farm": 1}, {}),
    "peat_cut": ("rock", "peat", 2, 4, [], 0, (1, 1), "", {}, {"families": "peat_stack", "max_health": 6, "chip": (.2, .15, .11), "radius": 0.0}),
    "fieldstones": ("rock", "stone", 2, 4, [("flint", 1, 1, .2)], 0, (1, 1), "", {}, {"families": "fieldrock mossrock rockheap", "max_health": 9, "chip": (.5, .5, .47), "radius": 0.0}),
}
WOODS = {
    "gloam_leafwood": ("gloamoak ashtree alder pollard", "wood", 3, 5, [("branch", 1, 2, .6), ("bark", 1, 1, .45)], 10),
    "gloam_conifer": ("gloamspruce blackpine", "wood", 3, 5, [("resin", 1, 1, .35), ("pine_cone", 1, 2, .4)], 10),
    "gloam_yew": ("yew", "yew_wood", 2, 3, [("wood", 1, 2, .6)], 14),
    "gloam_hawthorn": ("haw", "hawthorn_wood", 1, 3, [("branch", 1, 2, .6)], 9),
    "gloam_crabtree": ("crabtree", "apple_wood", 1, 3, [("crab_apple", 1, 3, .8)], 9),
    "gloam_deadwood": ("deadtree hollowtree hangingtree", "wood", 2, 3, [("branch", 1, 3, .8), ("bark", 1, 2, .5)], 8),
    "gloam_sapling": ("youngtree", "branch", 1, 3, [], 3),
}

# ---------------------------------------------------------------- chests: name, half size, glow, guard, experience, refill, loot, treasures, chance
CHESTS = {
    "farm_chest": ("Farmer's Chest", (.5, .32), (1, .78, .48), 0, 24, 900, [("coin", 14, 30, 1), ("barley", 2, 5, 1), ("burlap", 2, 4, 1), ("wool", 1, 3, .5), ("iron_ingot", 1, 2, .4), ("tallow", 1, 3, .5), ("health_potion", 1, 1, .3)],
                   [("ironbark_dagger", .6), ("shadow_scout_boots", .5), ("shadow_scout_gloves", .5), ("ring_of_vitality", .4)], .35),
    "hexed_chest": ("Hexed Chest", (.54, .36), (1, .62, .36), 7, 34, 1200, [("coin", 24, 46, 1), ("hexed_sack", 1, 3, 1), ("bog_iron_ingot", 1, 3, 1), ("leather", 2, 4, .6), ("iron_arrow", 6, 14, .6), ("health_potion", 1, 2, .5)],
                    [("ironbark_sword", .8), ("ironwood_shield", .7), ("stalker_bow", .6), ("guardian_iron_gloves", .4), ("guardian_iron_boots", .4), ("ring_of_vitality", .4)], .6),
    "witch_chest": ("Witch's Chest", (.5, .36), (.7, 1, .62), 6, 34, 1200, [("coin", 18, 36, 1), ("witch_hair_charm", 1, 2, .7), ("ghost_pipe", 1, 3, 1), ("henbane", 2, 4, 1), ("spirit_essence", 1, 2, .5), ("ancient_elixir", 1, 1, .2)],
                    [("ancient_staff", .8), ("storm_wand", .4), ("ancient_druid_hood", .5), ("ancient_druid_gloves", .5), ("ancient_ring", .5), ("forest_amulet", .4)], .6),
    "kirk_chest": ("Kirk Chest", (.6, .36), (1, .86, .62), 6, 36, 1200, [("coin", 26, 50, 1), ("lead_ingot", 1, 3, 1), ("ancient_fragment", 1, 3, 1), ("jet", 1, 2, .5), ("crystal_shard", 1, 3, .5), ("spirit_essence", 1, 1, .4)],
                   [("ancient_ring", .7), ("guardian_iron_helm", .5), ("guardian_iron_pants", .4), ("forest_amulet", .5), ("ironbark_sword", .5)], .65),
    "reeve_chest": ("The Reeve's Tithe", (1.2, .8), (1, .8, .42), 0, 300, 0, [("coin", 220, 320, 1), ("primal_essence", 3, 5, 1), ("spirit_essence", 4, 6, 1), ("straw_heart", 3, 5, 1), ("bog_iron_ingot", 4, 7, 1), ("ancient_elixir", 2, 3, 1)],
                    [("guardian_maul", 1), ("guardian_blade", 1), ("guardian_fang", 1), ("forestheart_bow", 1), ("forestheart_staff", 1), ("forestheart_wand", 1)], 1.0),
}


class Res:
    """One .tres: external resources are named as they are asked for."""

    def __init__(self, cls, script):
        self.cls, self.ext, self.sub, self.body = cls, [], [], []
        self.ref("1_def", "Script", script)

    def ref(self, rid, kind, path):
        line = '[ext_resource type="%s" path="%s" id="%s"]' % (kind, path, rid)
        if line not in self.ext:
            self.ext.append(line)
        return 'ExtResource("%s")' % rid

    def item(self, i):
        assert i in ITEMS or os.path.exists(os.path.join(DATA, "items", i + ".tres")), i
        return self.ref("i_" + i, "Resource", "res://data/items/%s.tres" % i)

    def loot(self, name, lines):
        if not lines:
            return
        self.ref("2_loot", "Script", "res://scripts/items/loot_entry.gd")
        ids = []
        for n, l in enumerate(lines):
            if len(l) == 2:
                l = (l[0], 1, 1, l[1])
            rid = "%s_%d" % (name, n)
            self.sub.append('[sub_resource type="Resource" id="%s"]\nscript = ExtResource("2_loot")\nitem = %s\nmin_amount = %d\nmax_amount = %d\nchance = %s\n' % (rid, self.item(l[0]), l[1], l[2], float(l[3])))
            ids.append('SubResource("%s")' % rid)
        self.body.append('%s = Array[ExtResource("2_loot")]([%s])' % (name, ", ".join(ids)))

    def set(self, **kv):
        for k, v in kv.items():
            if isinstance(v, bool):
                v = "true" if v else "false"
            elif isinstance(v, str) and not v.startswith(("ExtResource", "Packed", "Array", "Vector", "Color", "{", "&")):
                v = '"%s"' % v
            self.body.append("%s = %s" % (k, v))
        return self

    def write(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        text = '[gd_resource type="Resource" script_class="%s" format=3]\n\n%s\n\n%s\n[resource]\nscript = ExtResource("1_def")\n%s\n' % (self.cls, "\n".join(self.ext), "\n".join(self.sub), "\n".join(self.body))
        open(path, "w").write(text)


def packed(words):
    return "PackedStringArray(%s)" % ", ".join('"%s"' % w for w in words.split())


def items():
    for i, (name, words, cat, heals) in ITEMS.items():
        r = Res("ItemDefinition", "res://scripts/items/item_definition.gd")
        r.set(id=i, display_name=name, description=words, icon=r.ref("icon", "Texture2D", "res://assets/icons/%s.png" % i), max_stack=50, category=cat, model_3d="res://assets/source_models/items/%s.gltf" % i, model_scale=1.0)
        if heals:
            r.set(heals=heals)
        if i in RARE:
            r.set(rarity=RARE[i])
        r.write(os.path.join(DATA, "items", i + ".tres"))


def enemies():
    for i, (name, (hp, dmg, lv), walk, run, chase, rad, high, long, poise, aggro, blow, loot, more) in ENEMIES.items():
        base = max(BASE, lv)
        if i in SPEEDS:
            walk, run = SPEEDS[i]
        hp, up = round(hp * (1 + .12 * (base - lv))), 1 + .08 * (base - lv)
        r = Res("EnemyDefinition", "res://scripts/enemies/enemy_definition.gd")
        r.set(id=i, display_name=name, base_level=base, model_3d="res://assets/source_models/creatures/%s.gltf" % i, max_health_3d=hp, body_radius_3d=rad, height_3d=high, body_length_3d=float(long), poise_3d=float(poise),
              aggro_radius_3d=float(aggro), wander_speed_3d=round(max(.5, walk * 1.25), 2), chase_speed_3d=chase, walk_anim_speed_3d=walk, run_anim_speed_3d=run)
        if blow:
            r.set(attack_range_3d=blow[0], attack_damage_3d=round(dmg * up), attack_time_3d=blow[1], attack_hit_at_3d=blow[2], attack_cooldown_3d=blow[3])
        more = dict({"leash_radius_3d": 28.0}, **more)
        for k in ("special_damage", "attack_poison"):
            if k in more:
                more[k] = round(more[k] * up)
        for k in ("special_anim", "attack_anim_3d", "pastime"):
            if k in more:
                more[k] = '&"%s"' % more[k]
        r.set(**more)
        r.loot("loot", loot)
        r.write(os.path.join(DATA, "enemies", i + ".tres"))


def group(i, members, **kv):
    r = Res("SpawnGroup", "res://scripts/enemies/spawn_group.gd")
    r.ref("2_def", "Script", "res://scripts/enemies/enemy_definition.gd")
    refs = [r.ref(m, "Resource", "res://data/enemies/%s.tres" % m) for m in members]
    r.set(id=i, members='Array[ExtResource("2_def")]([%s])' % ", ".join(refs), **kv)
    r.write(os.path.join(DATA, "spawns_gloam", i + ".tres"))


def spawns():
    layouts = open(os.path.join(ROOT, "scripts/world/gloam_layouts.gd")).read()
    beings = {}
    for m in re.finditer(r'\n\t"(\w+)": \{"heart".*?"beings": \[(.*?)\]\],', layouts, re.S):
        beings[m.group(1)] = re.findall(r'\["(\w+)"', m.group(2))
    places = open(os.path.join(ROOT, "scripts/world/world_places.gd")).read()
    n = 0
    for m in re.finditer(r'\n\t"(\w+)": \{([^\n]*"land": "gloam"[^\n]*)\}', places):
        pid, copy = m.group(1), re.search(r'"copy": "(\w+)"', m.group(2))
        if pid == "threshing_floor":
            continue
        group("gl_at_" + pid, beings[copy.group(1) if copy else pid], place=pid, spread=11.0, respawn_time=300.0)
        n += 1
    assert n == 26, n
    for i, (members, where, bands, spread, apart, roam, back) in SPAWNS.items():
        group(i, members, habitats=packed(where), bands=bands, spread=float(spread), apart=float(apart), roam=float(roam), respawn_time=float(back), own_stream=True, max_from_spawn=9999.0)


def gather():
    for i, (kind, item, lo, hi, extra, per, patch, regions, places, more) in GATHER.items():
        r = Res("HarvestableDefinition", "res://scripts/world/harvestable_definition.gd")
        r.set(id=i, kind=kind, max_health=more.get("max_health", 1), drop_item=r.item(item), drop_min=lo, drop_max=hi)
        r.loot("extra_drops", extra)
        r.set(families_3d=packed(more.get("families", i)), destroy_effect="crumble" if kind == "rock" else "pick", chip_color="Color(%s, %s, %s, 1)" % more.get("chip", (.35, .5, .25)),
              patches_per_hectare=float(per), patch_min=patch[0], patch_max=patch[1])
        if kind == "rock":
            r.set(solid_radius=more.get("radius", .85), patch_radius=3.5)
        if regions:
            r.set(regions=packed(regions))
        if more.get("near_water"):
            r.set(near_water=True)
        if places:
            r.set(places="{%s}" % ", ".join('"%s": %d' % kv for kv in places.items()))
        r.write(os.path.join(DATA, "harvestables_gloam", i + ".tres"))
    for i, (families, item, lo, hi, extra, hp) in WOODS.items():
        r = Res("HarvestableDefinition", "res://scripts/world/harvestable_definition.gd")
        r.set(id=i, kind="tree", max_health=hp, drop_item=r.item(item), drop_min=lo, drop_max=hi)
        r.loot("extra_drops", extra)
        r.set(families_3d=packed(families), destroy_effect="fall", chip_color="Color(0.5, 0.38, 0.26, 1)")
        if i != "gloam_sapling":
            r.set(leaves_family_3d="stump")
        r.write(os.path.join(DATA, "harvestables_gloam", i + ".tres"))


def chests():
    for i, (name, half, glow, guard, xp, back, loot, best, chance) in CHESTS.items():
        r = Res("ChestDefinition", "res://scripts/treasure/chest_definition.gd")
        r.set(id=i, display_name=name, icon=r.ref("icon", "Texture2D", "res://assets/icons/%s.png" % i), model_3d="res://assets/source_models/chests/%s.gltf" % i, half_size="Vector2(%s, %s)" % half,
              glow="Color(%s, %s, %s, 1)" % glow, guard_radius=float(guard), experience=xp, refill_time=float(back))
        if i == "reeve_chest":
            r.set(grand=True)
        r.loot("loot", loot)
        r.loot("treasures", best)
        r.set(treasure_count=1, treasure_chance=chance)
        r.write(os.path.join(DATA, "chests", i + ".tres"))


if __name__ == "__main__":
    items(); enemies(); spawns(); gather(); chests()
    print("%d items, %d creatures, %d + 26 groups, %d to gather, %d chests" % (len(ITEMS), len(ENEMIES), len(SPAWNS), len(GATHER) + len(WOODS), len(CHESTS)))
