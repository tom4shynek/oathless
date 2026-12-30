"""Writes the gear in four tiers into data/: weapons, shields, armour sets, their items and recipes, the arrows and the
materials they ask for. Change a number here and run it again, never in those files:
  python3 tools/gear/build_gear.py      (any Python; then Godot --import)
A tier is made from the one before it. Weapons and shields are made at the weapon station (the main story's Chapter I
builds it), armour at the armor station, everything epic at
the arcane station."""
import os

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data")
STATION = {"weapon": "weapon_station", "armor": "armor_station"}
XP = (2, 5, 8, 11)
M = {"W": "wood", "F": "plant_fiber", "L": "leather", "H": "animal_hide", "B": "animal_bone", "Cu": "copper_ingot", "Fe": "iron_ingot", "Hw": "hardwood", "S": "spider_silk",
     "Mo": "mooncap", "Bl": "forest_bloom", "P": "primal_essence", "A": "ancient_bark", "Fl": "flint", "Fe_": "feather"}

# ---------------------------------------------------------------- weapons
# line: kind, what all four share, then a tier each: id, name, words, damage, seconds, more, materials
CUT = dict(harvest_damage={"rock": 1, "tree": 1}, anim_3d="slash")
CAST = dict(harvest_damage={"rock": 0, "tree": 0}, reach_m=1.0, arc_degrees_3d=60.0, hit_at_3d=0.45, anim_3d="zap", ranged_3d=True)
WEAPONS = {
    "club": ("club", dict(CUT, arc_degrees_3d=120.0, move_multiplier=0.6, stun_3d=0.9), [
        ("wooden_club", "Wooden Club", "A root that fits the hand.", 8, 0.78, dict(reach_m=1.95, knockback_3d=6.0, stun_chance_3d=0.2), {"W": 6, "F": 1}),
        ("reinforced_club", "Reinforced Club", "Bone makes the argument heavier.", 10, 0.77, dict(reach_m=1.95, knockback_3d=6.5, stun_chance_3d=0.25), {"W": 3, "B": 2}),
        ("bonecrusher", "Bonecrusher", "Named by those who heard it.", 13, 0.76, dict(reach_m=2.0, knockback_3d=7.2, stun_chance_3d=0.3), {"Hw": 3, "B": 2, "L": 1}),
        ("guardian_maul", "Guardian Maul", "Every blow is a door closing.", 16, 0.74, dict(reach_m=2.1, knockback_3d=8.0, stun_chance_3d=0.4), {"Fe": 2, "A": 2, "P": 1})]),
    "sword": ("sword", dict(CUT, arc_degrees_3d=135.0), [
        ("copper_sword", "Copper Sword", "The first honest blade.", 6, 0.5, dict(reach_m=2.0, knockback_3d=3.5), {"W": 4, "Cu": 5, "L": 1}),
        ("forged_copper_sword", "Forged Copper Sword", "Folded twice, and it shows.", 7, 0.5, dict(reach_m=2.05, knockback_3d=3.8), {"Cu": 2, "L": 2}),
        ("ironbark_sword", "Ironbark Sword", "Iron, with the patience of a tree.", 9, 0.5, dict(reach_m=2.1, knockback_3d=4.3), {"Fe": 4, "Hw": 2}),
        ("guardian_blade", "Guardian Blade", "The forest lends it to one at a time.", 12, 0.48, dict(reach_m=2.2, knockback_3d=4.8), {"Fe": 3, "A": 2, "Bl": 2})]),
    "dagger": ("dagger", dict(CUT, arc_degrees_3d=100.0), [
        ("copper_dagger", "Copper Dagger", "Small enough to be forgotten until too late.", 4, 0.35, dict(reach_m=1.65, knockback_3d=2.0), {"W": 2, "Cu": 3, "L": 1}),
        ("forged_copper_dagger", "Forged Copper Dagger", "Keener than it looks.", 5, 0.35, dict(reach_m=1.65, knockback_3d=2.0), {"Cu": 1, "L": 1}),
        ("ironbark_dagger", "Ironbark Dagger", "A thorn of dark iron.", 6, 0.34, dict(reach_m=1.7, knockback_3d=2.2), {"Fe": 2, "Hw": 1}),
        ("guardian_fang", "Guardian Fang", "It finds the gap by itself.", 8, 0.32, dict(reach_m=1.75, knockback_3d=2.4), {"Fe": 2, "A": 1, "Bl": 1})]),
    "bow": ("bow", dict(harvest_damage={"rock": 0, "tree": 0}, reach_m=1.0, arc_degrees_3d=60.0, hit_at_3d=0.6, anim_3d="shoot", ranged_3d=True, move_multiplier=0.6, knockback_3d=2.0), [
        ("hunting_bow", "Hunting Bow", "Bent ash and a patient hand. Needs arrows.", 6, 0.85, dict(range_3d=17.0, projectile_speed_3d=30.0), {"W": 8, "F": 2, "H": 2}),
        ("reinforced_bow", "Reinforced Bow", "Silk in the string, bone in the back. Needs arrows.", 7, 0.83, dict(range_3d=18.0, projectile_speed_3d=32.0), {"Hw": 3, "S": 2}),
        ("stalker_bow", "Stalker Bow", "Heard only by the one it hits. Needs arrows.", 9, 0.8, dict(range_3d=19.5, projectile_speed_3d=35.0), {"Fe": 2, "S": 2, "Fe_": 2}),
        ("forestheart_bow", "Forestheart Bow", "It remembers being a branch. Needs arrows.", 12, 0.76, dict(range_3d=21.0, projectile_speed_3d=38.0), {"A": 3, "Bl": 3, "S": 2})]),
    "wand": ("wand", dict(CAST, knockback_3d=1.5, move_multiplier=0.8), [
        ("wooden_wand", "Wooden Wand", "A twig that learned to spark.", 4, 0.52, dict(range_3d=14.0, projectile_speed_3d=27.0), {"W": 4, "F": 2, "Mo": 1}),
        ("reinforced_wand", "Reinforced Wand", "Bound in silk, so the light keeps its way.", 5, 0.5, dict(range_3d=15.0, projectile_speed_3d=28.0), {"S": 2, "Mo": 2}),
        ("wildwood_wand", "Wildwood Wand", "It has put out leaves again.", 7, 0.48, dict(range_3d=16.0, projectile_speed_3d=30.0), {"Hw": 2, "Bl": 2, "S": 2}),
        ("forestheart_wand", "Forestheart Wand", "Something beats in it.", 9, 0.45, dict(range_3d=17.5, projectile_speed_3d=33.0), {"A": 2, "P": 3, "Bl": 2})]),
    "staff": ("staff", dict(CAST, knockback_3d=2.0, move_multiplier=0.75), [
        ("wooden_staff", "Wooden Staff", "Good for walking, better for thunder.", 4, 0.62, dict(splash_3d=2.0, range_3d=15.0, projectile_speed_3d=27.0), {"W": 6, "F": 2, "Mo": 2}),
        ("runed_staff", "Runed Staff", "The signs were there before the knife.", 6, 0.62, dict(splash_3d=2.2, range_3d=15.5, projectile_speed_3d=27.0), {"S": 3, "Mo": 2}),
        ("ancient_staff", "Ancient Staff", "Older than the path you walk on.", 9, 0.61, dict(splash_3d=2.5, range_3d=16.0, projectile_speed_3d=28.0), {"Hw": 3, "Bl": 2, "S": 3}),
        ("forestheart_staff", "Forestheart Staff", "The whole forest leans on it.", 12, 0.58, dict(splash_3d=3.0, range_3d=17.0, projectile_speed_3d=30.0), {"A": 3, "P": 4, "Bl": 3})]),
}
SHIELDS = [
    ("bone_shield", "Bone Shield", "Ribs of something that stood its ground.", 8, {}, "wood", {"W": 4, "B": 4, "L": 2}),
    ("reinforced_bone_shield", "Reinforced Bone Shield", "More bone than wood by now.", 11, {"block": 0.03}, "wood", {"B": 3, "L": 2}),
    ("ironwood_shield", "Ironwood Shield", "Axes give up on it.", 15, {"block": 0.06}, "wood", {"Fe": 3, "Hw": 2}),
    ("guardian_shield", "Guardian Shield", "Nothing has passed it yet.", 20, {"block": 0.1, "thorns": 0.1}, "metal", {"Fe": 3, "A": 2, "Bl": 2}),
]

# ---------------------------------------------------------------- armour
SLOTS = (("head", 0.2), ("chest", 0.33), ("legs", 0.22), ("feet", 0.14), ("hands", 0.11))
# line: material, names of the pieces (as in the models), defense of all five by tier, extra bonus of a piece by tier, then the sets:
# id, name, words, names of the pieces, set bonus, materials of head, chest, legs and feet, hands
ARMOR = {
    "heavy": ("metal", ("helm", "chestplate", "pants", "boots", "gloves"), (30, 37, 45, 55),
              {"chest": ("health", (1, 2, 3, 4)), "feet": ("knockback", (0.04, 0.06, 0.1, 0.15)), "hands": ("melee_damage", (0.02, 0.03, 0.05, 0.07))}, [
        ("iron_armor", "Iron Armor", "Plain iron over plain leather.", ("Iron Helm", "Iron Chestplate", "Iron Greaves", "Iron Boots", "Iron Gauntlets"), {},
         ({"Cu": 3, "L": 2}, {"Cu": 5, "L": 3}, {"Cu": 3, "L": 2}, {"Cu": 2, "L": 1})),
        ("reinforced_iron", "Reinforced Iron", "Hardwood under the plates takes what they let through.", ("Reinforced Iron Helm", "Reinforced Iron Chestplate", "Reinforced Iron Greaves", "Reinforced Iron Boots", "Reinforced Iron Gauntlets"),
         {"defense": 4.0, "block": 0.05}, ({"Cu": 2, "Hw": 2}, {"Cu": 3, "Hw": 2}, {"Cu": 2, "Hw": 2}, {"Cu": 2, "Hw": 1})),
        ("guardian_iron", "Guardian Iron", "Black iron of the old wardens.", ("Guardian Iron Helm", "Guardian Iron Chestplate", "Guardian Iron Greaves", "Guardian Iron Boots", "Guardian Iron Gauntlets"),
         {"defense": 12.0, "block": 0.1, "melee_damage": 0.1, "move_speed": -0.08}, ({"Fe": 3, "Hw": 2}, {"Fe": 4, "Hw": 3}, {"Fe": 3, "Hw": 2}, {"Fe": 2, "Hw": 1})),
        ("forest_guardian", "Forest Guardian", "The bear has not gone. It stands where you stand.", ("Forest Guardian Helm", "Forest Guardian Chestplate", "Forest Guardian Greaves", "Forest Guardian Boots", "Forest Guardian Gauntlets"),
         {"defense": 18.0, "block": 0.15, "melee_damage": 0.16, "move_speed": -0.05}, ({"Fe": 2, "A": 2, "Bl": 1}, {"Fe": 3, "A": 3, "Bl": 2}, {"Fe": 2, "A": 2, "Bl": 1}, {"Fe": 2, "A": 1, "Bl": 1}))]),
    "light": ("leather", ("hood", "tunic", "pants", "boots", "gloves"), (20, 24, 29, 35),
              {"head": ("crit_chance", (0.02, 0.02, 0.03, 0.04)), "chest": ("health", (1, 1, 1, 2)), "feet": ("move_speed", (0.02, 0.03, 0.04, 0.05)), "hands": ("melee_speed", (0.02, 0.03, 0.05, 0.07))}, [
        ("scout_armor", "Scout Armor", "Soft leather, quiet seams.", ("Scout Hood", "Scout Tunic", "Scout Trousers", "Scout Boots", "Scout Gloves"), {},
         ({"L": 2, "F": 2}, {"L": 4, "F": 2}, {"L": 2, "F": 2}, {"L": 2, "F": 1})),
        ("reinforced_scout", "Reinforced Scout", "Spider silk where the leather used to tear.", ("Reinforced Scout Hood", "Reinforced Scout Tunic", "Reinforced Scout Trousers", "Reinforced Scout Boots", "Reinforced Scout Gloves"),
         {"move_speed": 0.05, "crit_chance": 0.04}, ({"L": 2, "S": 2}, {"L": 2, "S": 2}, {"L": 2, "S": 2}, {"L": 1, "S": 2})),
        ("shadow_scout", "Shadow Scout", "The colour of the hour when nobody looks.", ("Shadow Scout Hood", "Shadow Scout Tunic", "Shadow Scout Trousers", "Shadow Scout Boots", "Shadow Scout Gloves"),
         {"move_speed": 0.1, "crit_chance": 0.1}, ({"Hw": 2, "S": 2, "Mo": 1}, {"Hw": 3, "S": 2, "Mo": 1}, {"Hw": 2, "S": 2, "Mo": 1}, {"Hw": 1, "S": 2, "Mo": 1})),
        ("forest_stalker", "Forest Stalker", "The trees look away when it passes.", ("Forest Stalker Hood", "Forest Stalker Tunic", "Forest Stalker Trousers", "Forest Stalker Boots", "Forest Stalker Gloves"),
         {"move_speed": 0.14, "crit_chance": 0.14, "dodge": 0.08}, ({"A": 2, "Bl": 2}, {"A": 3, "S": 3, "Bl": 2}, {"A": 2, "Bl": 2}, {"A": 1, "Bl": 1}))]),
    "magic": ("cloth", ("hood", "robe", "pants", "boots", "gloves"), (14, 17, 21, 26),
              {"head": ("ranged_damage", (0.02, 0.03, 0.05, 0.07)), "chest": ("ranged_damage", (0.04, 0.06, 0.08, 0.11)), "legs": ("regeneration", (0.04, 0.06, 0.1, 0.15)),
               "feet": ("forage_yield", (0.04, 0.07, 0.1, 0.15)), "hands": ("ranged_speed", (0.02, 0.03, 0.05, 0.08))}, [
        ("druid_armor", "Druid Armor", "Wool, dew and a few good words.", ("Druid Hood", "Druid Robe", "Druid Trousers", "Druid Boots", "Druid Wraps"), {},
         ({"L": 2, "F": 2, "Mo": 1}, {"L": 3, "F": 3, "Mo": 2}, {"L": 2, "F": 2, "Mo": 1}, {"L": 1, "F": 2, "Mo": 1})),
        ("wildwood_druid", "Wildwood Druid", "Moss has settled in the folds and will not leave.", ("Wildwood Hood", "Wildwood Robe", "Wildwood Trousers", "Wildwood Boots", "Wildwood Wraps"),
         {"ranged_damage": 0.07, "regeneration": 0.1}, ({"S": 2, "Mo": 2}, {"S": 3, "Mo": 2}, {"S": 2, "Mo": 2}, {"S": 2, "Mo": 1})),
        ("ancient_druid", "Ancient Druid", "Woven when the stones still answered.", ("Ancient Druid Hood", "Ancient Druid Robe", "Ancient Druid Trousers", "Ancient Druid Boots", "Ancient Druid Wraps"),
         {"ranged_damage": 0.15, "regeneration": 0.2}, ({"Hw": 2, "Bl": 2, "S": 2}, {"Hw": 3, "Bl": 2, "S": 2}, {"Hw": 2, "Bl": 2, "S": 2}, {"Hw": 1, "Bl": 1, "S": 2})),
        ("forestheart_druid", "Forestheart Druid", "It grows a little every night.", ("Forestheart Crown", "Forestheart Robe", "Forestheart Trousers", "Forestheart Boots", "Forestheart Wraps"),
         {"ranged_damage": 0.22, "regeneration": 0.35, "ranged_speed": 0.08}, ({"A": 2, "P": 2, "Bl": 2}, {"A": 3, "P": 3, "Bl": 2}, {"A": 2, "P": 2, "Bl": 2}, {"A": 1, "P": 2, "Bl": 1}))]),
}

# ---------------------------------------------------------------- materials, arrows
MATERIALS = [("hardwood", "Hardwood", "The dark heart of an old tree. Saws complain about it.", 1), ("mooncap", "Mooncap", "Shines on as long as nobody speaks.", 1),
             ("forest_bloom", "Forest Bloom", "Opens once in a tree's life.", 2), ("primal_essence", "Primal Essence", "What the forest was before it was a forest.", 2)]
# id, name, words, more damage, poison, how many, of what
ARROWS = [("wooden_arrow", "Wooden Arrow", "Sharpened, straight enough.", 0, 10, {"W": 2, "Fe_": 2}), ("stone_arrow", "Stone Arrow", "Flint bites deeper.", 1, 10, {"W": 2, "Fl": 3, "Fe_": 2}),
          ("iron_arrow", "Iron Arrow", "It does not ask about armour.", 3, 10, {"Fe": 2, "W": 2, "Fe_": 2})]
# These come from beasts and old chests, and are put together at the weapon station too.
MOVED = ("bone_dagger", "bone_spear", "bear_claw_dagger", "forest_staff", "shaman_wand")


def val(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return '"%s"' % v
    if isinstance(v, dict):
        return "{\n%s\n}" % ",\n".join('"%s": %s' % (k, val(x)) for k, x in v.items())
    return repr(v)


def write(path, kind, exts, subs, props):
    out = ['[gd_resource type="Resource" script_class="%s" format=3]\n' % kind]
    out += ['[ext_resource type="%s" path="res://%s" id="%s"]' % e for e in exts]
    for name, pp in subs:
        out.append('\n[sub_resource type="Resource" id="%s"]' % name)
        out += ["%s = %s" % p for p in pp]
    out.append("\n[resource]")
    out += ["%s = %s" % p for p in props]
    open(os.path.join(ROOT, path), "w").write("\n".join(out) + "\n")


def item(id_, name, words, rarity, category, model, stack=1, scale=1.0, weapon=False, worn=None, set_id=None, arrow=None):
    ex = [("Script", "scripts/items/item_definition.gd", "1"), ("Texture2D", "assets/icons/%s.png" % id_, "icon")]
    subs, props = [], [("script", 'ExtResource("1")'), ("id", val(id_)), ("display_name", val(name)), ("description", val(words)), ("icon", 'ExtResource("icon")'),
                       ("max_stack", stack), ("category", val(category)), ("model_3d", val("res://assets/source_models/%s.gltf" % model)), ("model_scale", scale), ("rarity", rarity)]
    if weapon:
        ex.append(("Resource", "data/weapons/%s.tres" % id_, "weapon"))
        props.append(("weapon", 'ExtResource("weapon")'))
    if worn:
        slot, material, bonus = worn
        ex.append(("Script", "scripts/items/equipment_definition.gd", "eqs"))
        pp = [("script", 'ExtResource("eqs")'), ("slot", val(slot)), ("material", val(material)), ("bonus", val(bonus))]
        if set_id:
            ex.append(("Resource", "data/sets/%s.tres" % set_id, "set"))
            pp.append(("set_bonus", 'ExtResource("set")'))
        subs.append(("worn", pp))
        props.append(("equipment", 'SubResource("worn")'))
    if arrow:
        ex.append(("Script", "scripts/items/arrow_definition.gd", "ars"))
        subs.append(("arrow", [("script", 'ExtResource("ars")')] + list(arrow.items())))
        props.append(("arrow", 'SubResource("arrow")'))
    write("items/%s.tres" % id_, "ItemDefinition", ex, subs, props)


def recipe(id_, order, station, needs, xp, amount=1):
    things = [id_] + [n for n in needs if n != id_]
    ex = [("Script", "scripts/crafting/recipe_definition.gd", "1"), ("Script", "scripts/items/item_definition.gd", "2")] + [("Resource", "data/items/%s.tres" % t, t) for t in things]
    write("recipes/%s.tres" % id_, "RecipeDefinition", ex, [], [("script", 'ExtResource("1")'), ("id", val(id_)), ("order", order), ("stations", "PackedStringArray(%s)" % ", ".join('"%s"' % s for s in ((station,) if isinstance(station, str) else station))), ("result", 'ExtResource("%s")' % id_),
          ("amount", amount), ("ingredients", 'Dictionary[ExtResource("2"), int]({\n%s\n})' % ",\n".join('ExtResource("%s"): %d' % n for n in needs.items())), ("experience", xp)])


def needs_of(short, before=None):
    out = {before: 1} if before else {}
    out.update({M[k]: n for k, n in short.items()})
    return out


def main():
    for id_, name, words, rarity in MATERIALS:
        item(id_, name, words, rarity, "material", "items/" + id_, 50)
    for k, (id_, name, words, more, count, needs) in enumerate(ARROWS):
        item(id_, name, words, min(k, 1), "ammo", "weapons/" + id_, 99, 1.0, arrow={"damage": more})
        recipe(id_, 44 + k, ("workbench", "npc_edric") if k < 2 else "workbench", needs_of(needs), 2, count)
    order = 50
    for line, (kind, shared, tiers) in WEAPONS.items():
        for t, (id_, name, words, damage, time, more, needs) in enumerate(tiers):
            pp = dict(shared, id=id_, display_name=name, kind=kind, swing_time_3d=time, damage_3d=damage, model_3d="res://assets/source_models/weapons/%s.gltf" % id_, **more)
            write("weapons/%s.tres" % id_, "WeaponDefinition", [("Script", "scripts/combat/weapon_definition.gd", "1")], [],
                  [("script", 'ExtResource("1")')] + [(k, ("&" if k == "anim_3d" else "") + val(v)) for k, v in pp.items()])
            item(id_, name, words, t, "weapon", "weapons/" + id_, weapon=True)
            recipe(id_, order, "arcane_station" if t == 3 else "weapon_station" if t == 2 else "weapon_station", needs_of(needs, tiers[t - 1][0] if t else None), XP[t])
            order += 1
    for t, (id_, name, words, defense, more, material, needs) in enumerate(SHIELDS):
        item(id_, name, words, t, "equipment", "weapons/" + id_, scale=0.7, worn=("shield", material, dict({"defense": float(defense)}, **more)))
        recipe(id_, order + t, "arcane_station" if t == 3 else "weapon_station" if t == 2 else "weapon_station", needs_of(needs, SHIELDS[t - 1][0] if t else None), XP[t])
    order = 100
    for line, (material, words_, defense, extra, sets) in ARMOR.items():
        for t, (sid, name, words, names, bonus, needs) in enumerate(sets):
            ids = ["%s_%s" % (sid, w) for w in words_]
            if bonus:
                write("sets/%s.tres" % sid, "EquipmentSet", [("Script", "scripts/items/equipment_set.gd", "1")], [],
                      [("script", 'ExtResource("1")'), ("id", val(sid)), ("display_name", val(name)), ("pieces", "PackedStringArray(%s)" % ", ".join(map(val, ids))), ("bonus", val(bonus))])
            for k, (slot, share) in enumerate(SLOTS):
                b = {"defense": float(round(defense[t] * share))}
                if slot in extra:
                    b[extra[slot][0]] = float(extra[slot][1][t])
                item(ids[k], names[k], words, t, "equipment", "chests/wooden_chest", scale=0.4, worn=(slot, material, b), set_id=sid if bonus else None)
                need = needs[(0, 1, 2, 2, 3)[k]]
                recipe(ids[k], order, "arcane_station" if t == 3 else "armor_station", needs_of(need, "%s_%s" % (sets[t - 1][0], words_[k]) if t else None), XP[t])
                order += 1
    for k, id_ in enumerate(MOVED):
        p = os.path.join(ROOT, "recipes", id_ + ".tres")
        lines = open(p).read().split("\n")
        lines = ["order = %d" % (90 + k) if ln.startswith("order = ") else 'stations = PackedStringArray("weapon_station")' if ln.startswith("stations = ") else ln for ln in lines]
        open(p, "w").write("\n".join(lines))
    print("gear written: %d weapons, %d pieces of armour" % (sum(len(w[2]) for w in WEAPONS.values()) + 4, sum(len(a[4]) * 5 for a in ARMOR.values())))


if __name__ == "__main__":
    main()
