"""Writes the journal's Collections from tools/collections/collections_plan.py: data/collections/<id>.tres (CollectionSet).
What the game's own data say (names, levels, what a creature leaves, what a herb goes into, where a treasure hides, who
lives in a place) is read from there, so run it again after changing loot, recipes or spawns.
Run from the project folder:  python3 tools/collections/build_collections.py   (then re-import)"""
import glob
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import collections_plan as P  # noqa: E402

MOST = 5  # pictures in the row under an entry
HOME = (4.0, 10.0)  # ForestTerrain.CLEARING_C
RARITY = ["A humble find", "An uncommon find", "A rare find", "A find the songs are about"]
HEADS = {"beasts": ("FELLED", "LEAVES BEHIND"), "herbs": ("PICKED", "GOES INTO"), "treasures": ("FOUND", "WHERE IT HIDES"), "places": ("DISCOVERED", "WAITING THERE")}
OUTSKIRTS = {"bandit": "bandit_chest", "hamlet": "bandit_chest", "ruin": "ancient_chest", "serpent": "ancient_chest", "shrine": "ancient_chest", "battle": "ancient_chest", "witch": "ancient_chest"}


def read(*path):
    return open(os.path.join(ROOT, *path), encoding="utf-8").read()


def field(text, name, default=""):
    m = re.search(r'^%s = (?:"((?:[^"\\]|\\.)*)"|(-?[\d.]+))' % name, text, re.M)
    return default if not m else m.group(1) if m.group(1) is not None else float(m.group(2))


def files(sub):
    return {os.path.basename(f)[:-5]: open(f, encoding="utf-8").read() for f in sorted(glob.glob(os.path.join(ROOT, "data", sub, "*.tres")))}


def loot(text):
    """item ids of a loot table, the surest first."""
    ext = {m.group(2): m.group(1) for m in re.finditer(r'path="res://data/items/([^"]+)\.tres" id="([^"]+)"', text)}
    out = []
    for block in re.split(r"\n\[", text):
        m = re.search(r'^item = ExtResource\("([^"]+)"\)', block, re.M)
        if m and m.group(1) in ext:
            out.append((-float(field(block, "chance", 1.0)), len(out), ext[m.group(1)]))
    seen = []
    for _c, _i, item in sorted(out):
        if item not in seen:
            seen.append(item)
    return seen


ITEMS, ENEMIES, CHESTS, HARVEST, RECIPES, SPAWNS, QUESTS = (files(x) for x in ("items", "enemies", "chests", "harvestables", "recipes", "spawns", "quests"))
PLACES = {}
for line in read("scripts", "world", "world_places.gd").split("const PONDS")[0].splitlines():
    m = re.match(r'\s*"(\w+)": \{"name": "([^"]+)", "at": Vector2\(([-\d.]+), ([-\d.]+)\)(.*)', line)
    if m:
        rest = m.group(5)
        PLACES[m.group(1)] = dict(name=m.group(2), at=(float(m.group(3)), float(m.group(4))), level=int(re.search(r'"level": (\d+)', rest).group(1)),
                                  icon=re.search(r'"icon": "(\w+)"', rest).group(1), copy=(re.search(r'"copy": "(\w+)"', rest) or [None, ""])[1])
SPOTS = re.findall(r'\["(\w+_chest)", "(\w+)"', read("scripts", "treasure", "world_chests_3d.gd") if os.path.exists(os.path.join(ROOT, "scripts/treasure/world_chests_3d.gd")) else read("scripts", "world", "world_chests_3d.gd"))


def direction(at):
    dx, dy = at[0] - HOME[0], at[1] - HOME[1]
    names = ["east", "south-east", "south", "south-west", "west", "north-west", "north", "north-east"]
    way = names[round(math.degrees(math.atan2(dy, dx)) / 45.0) % 8]
    far = math.hypot(dx, dy)
    return ("far to the %s" if far > 380 else "%s of the homestead") % way


def spread(found, most=MOST):
    return found if len(found) <= most else [found[round(i * (len(found) - 1) / (most - 1))] for i in range(most)]


def entry(category, row):
    eid, need, where, words = row[:4]
    hint = row[4] if len(row) > 4 else ""
    counted, head = HEADS[category]
    if category == "beasts":
        t = ENEMIES[eid]
        name = field(t, "display_name")
        where = "Around level %d  ·  %s" % (field(t, "base_level"), where)
        slots = ["item:" + i for i in loot(t)][:MOST]
        hint = hint or "Something you have not met yet. Look for it: %s." % where.split("·  ")[1]
    elif category == "places":
        p = PLACES[eid]
        name = p["name"]
        where = "Around level %d  ·  %s" % (p["level"], direction(p["at"]))
        folk = []
        for t in SPAWNS.values():
            if field(t, "place") == eid:
                ext = {m.group(2): m.group(1) for m in re.finditer(r'path="res://data/enemies/([^"]+)\.tres" id="([^"]+)"', t)}
                folk += [ext[x] for x in re.findall(r'ExtResource\("([^"]+)"\)', re.search(r"^members = .*$", t, re.M).group(0)) if x in ext]
        if eid == "guardian_hollow":
            folk = ["corrupted_guardian"]
        chests = [c for c, at in SPOTS if at == eid]
        if p["copy"]:
            chests += ["ancient_chest" if c == "boss_chest" else c for c, at in SPOTS if at == p["copy"]]
        if p["icon"] in OUTSKIRTS:
            chests.append(OUTSKIRTS[p["icon"]])
        slots = ["creature:" + x for x in dict.fromkeys(folk)] + ["chest:" + x for x in dict.fromkeys(chests)]
        hint = "The map is still blank there. It lies %s." % direction(p["at"])
    else:
        t = ITEMS[eid]
        name = field(t, "display_name")
        words = words or field(t, "description")
        if category == "herbs":
            made = [field(r, "id", rid) for rid, r in RECIPES.items() if re.search(r'path="res://data/items/%s\.tres" id="([^"]+)"' % eid, r)]
            made = [m for m in made if m in ITEMS and m != eid]
            slots = ["item:" + m for m in spread(made)]
            if not slots:
                head = "WANTED BY"
                slots = ["npc:" + g for g in dict.fromkeys(field(q, "giver") for q in QUESTS.values() if '"target": "%s"' % eid in q)][:MOST]
            hint = "Nobody has pressed this one into the book yet. It grows here: %s." % (where[0].lower() + where[1:])
        else:
            where = RARITY[int(field(t, "rarity", 0))]
            slots = ["creature:" + e for e, x in ENEMIES.items() if eid in loot(x)] + ["chest:" + c for c, x in CHESTS.items() if eid in loot(x)]
            kinds = {field(h, "kind") for h in HARVEST.values() if 'path="res://data/items/%s.tres"' % eid in h}
            slots = (["note:stone_pickaxe:Broken from rock"] if "rock" in kinds else []) + (["note:explorers_map:Lying in the woods"] if "loose" in kinds else []) + slots
            slots = slots[:MOST]
            hint = "An empty place on the shelf, and a shape in the dust."
    return dict(id=eid, name=name, need=need, where=where, words=words, hint=hint, counted=counted, head=head if slots else "", slots=slots)


def gd(v):
    if isinstance(v, str):
        return '"%s"' % v.replace("\\'", "'").replace('"', '\\"')
    if isinstance(v, dict):
        return "{%s}" % ", ".join("%s: %s" % (gd(k), gd(x)) for k, x in v.items())
    if isinstance(v, (list, tuple)):
        return "[%s]" % ", ".join(gd(x) for x in v)
    return str(v)


def main():
    out = os.path.join(ROOT, "data", "collections")
    os.makedirs(out, exist_ok=True)
    keep = set()
    for order, st in enumerate(P.SETS):
        xp, item, bonus = st["rewards"]
        assert item in ITEMS, item
        entries = [entry(st["category"], e) for e in st["entries"]]
        text = '[gd_resource type="Resource" script_class="CollectionSet" format=3]\n\n[ext_resource type="Script" path="res://scripts/collections/collection_set.gd" id="1"]\n\n[resource]\nscript = ExtResource("1")\n'
        for k, v in (("id", st["id"]), ("category", st["category"]), ("order", order), ("display_name", st["name"]), ("line", st["line"]), ("whole", st["whole"]), ("xp", xp), ("item", item), ("bonus", bonus)):
            text += "%s = %s\n" % (k, gd(v))
        text += "entries = Array[Dictionary](%s)\n" % gd(entries).replace("}, {", "}, {\n")
        open(os.path.join(out, st["id"] + ".tres"), "w", encoding="utf-8").write(text)
        keep.add(st["id"] + ".tres")
        for e in entries:
            print("%-20s %-22s %-28s %s" % (st["id"], e["id"], e["where"][:28], " ".join(e["slots"])))
    for f in os.listdir(out):
        if f.endswith(".tres") and f not in keep:
            os.remove(os.path.join(out, f))
    print("%d sets, %d entries" % (len(P.SETS), sum(len(x["entries"]) for x in P.SETS)))


if __name__ == "__main__":
    main()
