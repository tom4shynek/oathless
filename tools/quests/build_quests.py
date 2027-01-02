"""Writes the side quests and their people from tools/quests/quest_plan.py:
data/npcs/<id>.tres (NpcDefinition) and data/quests/<id>.tres (QuestDefinition).
Run from the project folder:  python3 tools/quests/build_quests.py   (then re-import)"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import quest_plan as Q  # noqa: E402

SCALE = {"tansy": 0.74, "mother_elm": 1.14, "grimble": 1.0, "hobb": 0.97}

# ---------------------------------------------------------------- which stations a side quest needs
# A side quest is offered only once the stations its things are made at stand (in the main story they are built one by
# one), and its level is at least the level at which the story builds them. The stations' levels come from the story's
# people (the level of the quest that wins the one who teaches them); stations the story does not build yet stand at LATER.
LATER = {"arcane_station": 20}
FIRST = ("campfire", "workbench", "builder_bench")


def _recipes():
    import glob
    import re
    rec = {}
    for f in glob.glob(os.path.join(ROOT, "data", "recipes", "*.tres")):
        t = open(f).read()
        ext = {m.group(2): m.group(1) for m in re.finditer(r'path="res://data/items/([^"]+)\.tres" id="([^"]+)"', t)}
        res = re.search(r'result = ExtResource\("([^"]+)"\)', t)
        st = re.search(r'stations = PackedStringArray\(([^)]*)\)', t)
        if not res or ext.get(res.group(1)) is None:
            continue
        ing = [ext.get(a, a) for a, _n in re.findall(r'ExtResource\("([^"]+)"\): (\d+)', t)]
        rec.setdefault(ext[res.group(1)], []).append((re.findall(r'"([^"]+)"', st.group(1)) if st else [], ing))
    raw = set()
    for sub in ("harvestables", "enemies"):  # what chests may hold is no sure way to get it
        for f in glob.glob(os.path.join(ROOT, "data", sub, "*.tres")):
            raw.update(re.findall(r'path="res://data/items/([^"]+)\.tres"', open(f).read()))
    return rec, raw


def met_at(nid):
    """The level at which one of the camp's people is won (0 = at home from the start)."""
    for q in Q.QUESTS.values():
        gives = [o[-1].get("gives", {}) for o in q["objectives"] if isinstance(o[-1], dict)] + [rw.get("items", {}) for _a, _b, rw in q.get("choice", {}).get("options", [])]
        if any("oath_" + nid in g for g in gives):
            return q["level"]
    return 0


def station_levels():
    lv = {sid: 1 for sid in FIRST}
    for nid, n in Q.NPCS.items():  # what they teach is known from the day they swear
        for sid in n.get("teaches", ()):
            lv[sid] = min(lv.get(sid, 99), met_at(nid))
    for sid, l in LATER.items():
        lv.setdefault(sid, l)
    return lv


def needed_stations(q, rec, raw, lv):
    """(stations, level): the stations the cheapest way to everything the quest asks for is made at."""
    def get(item, seen):
        if item in raw or item not in rec or item in seen:
            return 0, set()
        best = None
        for sts, ing in rec[item]:
            at = min(sts, key=lambda x: lv.get(x, 99)) if sts else None
            level, need = (lv.get(at, 99), {at}) if at else (0, set())
            for i in ing:
                l2, n2 = get(i, seen | {item})
                level = max(level, l2)
                need |= n2
            if best is None or level < best[0]:
                best = (level, need)
        return best
    need, level = set(), 0
    for o in q["objectives"]:
        if o[0] in ("gather", "craft", "build"):
            l2, n2 = get(o[1], frozenset())
            need |= n2
            level = max(level, l2)
    return sorted(x for x in need if x not in FIRST), level


# Ore a quest asks for is pointed to its mine (WorldPlaces), unless the quest names another place.
ORE_MINES = {"copper_ore": "copper_mine", "iron_ore": "iron_mine", "coal": "coal_mine"}


def s(v):
    return '"%s"' % str(v).replace("\\", "\\\\").replace('"', '\\"')


def arr(v):
    return "PackedStringArray(%s)" % ", ".join(s(x) for x in v)


def gd(v):
    """A plain value as Godot's text resource writes it."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, str):
        return s(v)
    if isinstance(v, dict):
        return "{%s}" % ", ".join("%s: %s" % (s(k), gd(x)) for k, x in v.items())
    if isinstance(v, (list, tuple)):
        return "[%s]" % ", ".join(gd(x) for x in v)
    raise ValueError(v)


# How each step reads in the tracker and journal (the game counts "3 / 5" itself).
PLURAL = {"wolf": "Wolves", "alpha_wolf": "Alpha Wolves", "wild_boar": "Wild Boars", "forest_goblin": "Goblins", "goblin_shaman": "Goblin Shamans",
          "goblin_chief": "Goblin Chief", "forest_skeleton": "Skeletons", "forest_slime": "Slimes", "giant_spider": "Giant Spiders", "forest_bandit": "Bandits",
          "corrupted_treant": "Corrupted Treants", "blighted_treant": "Blighted Treants", "elder_treant": "Elder Treant", "giant_bear": "Giant Bear",
          "corrupted_guardian": "Corrupted Guardian", "bandit_captain": "Garrick Vane", "goblin_foreman": "the Foreman"}
THINGS = {"banner": "the torn war banner", "biscuit": "Biscuit the dog", "black_seed": "the black seed", "broken_blade": "the broken blade",
          "cub": "the lost bear cub", "fenwick_lines": "Fenwick's fishing lines", "gideon_box": "Gideon's tin box", "grimble_goat": "Grimble's goat",
          "hobb_strongbox": "Hobb's strongbox", "lissa_ribbon": "Lissa's ribbon", "maud_ring": "Maud's wedding ring", "moonfang_skull": "the skull of Moonfang",
          "pell": "a lost page of Pell's diary", "rook_stash": "Rook's hidden stash", "scarecrow_hat": "the scarecrow's hat", "smoking_camp": "the smoking camp",
          "twelfth_stone": "the twelfth stone", "company_banner": "the Company's old banner", "chronicle_page": "a page of the chronicle", "oath_scroll": "the Oath in Vane's chest"}
USES = {"acorn_bed": "Plant acorns", "bram_chest": "Open Bram's old chest", "adder_stone": "Touch the adder stone", "beacon": "Light the beacon", "bell_rope": "Ring the old bell",
        "bram_bench": "Sit on Bram's bench", "coil": "Burn the serpent coil", "deep_pool": "Look into the deep pool", "grave": "Tend a grave",
        "grave_marker": "Raise a grave marker", "heron_nest": "Mend the heron's nest", "hex_doll": "Burn a hex doll", "pool_cleanse": "Cleanse the pool",
        "ruin_bell": "Toll the ruin bell", "rune": "Read a rune stone", "shrine_blackroot": "Pray at the Blackroot shrine", "shrine_candles": "Light the shrine candles",
        "shrine_oak": "Pray at the Elder Oak", "shrine_stones": "Pray at the Serpent Stones", "standard": "Raise the standard", "trap": "Check a trap",
        "vigil_stone": "Keep vigil at the stone", "warden_door": "Open the Warden's door", "watch_post": "Keep watch at the post",
        "burnt_haystack": "Look over the burnt haystack", "burnt_cart": "Look over the burnt cart", "goblin_tracks": "Follow the tracks in the ash",
        "war_totem": "Bring down a war totem", "waystone_tune": "Tune the Waystone with Bram",
        "company_grave": "Read a grave of the Company", "oath_stone": "Listen to an oath stone", "watch_fire": "Light the watch fire, wait for the dark",
        "vision_fire": "Touch the cold ashes", "vision_tent": "Look into the captain's tent", "vision_table": "Touch the map table",
        "old_blade": "Take the old sword", "edric_fire": "Look over Edric's camp", "blood": "Look at the trail", "field_fire": "Put out a burning haystack",
        "tor_cage": "Unlock the cage", "joan_ladder": "Put the ladder back", "stag_track": "Look at the shining tracks", "oath_leaf": "Touch the stone with the leaf", "oath_hand": "Touch the stone with the hand",
        "oath_flame": "Touch the stone with the flame", "camp_evening": "Light a fire by Aldous, wait for the dark", "grimble_notice": "Put up Grimble's notice",
        "company_colours": "Raise the Company's colours", "company_beacon": "Light the beacon for the forty-one"}
MAKES = {"any_armor": "Make any pieces of armour", "any_rare": "Make a rare weapon or piece of armour"}
BUILDS = {"fence_rail": "a fence", "gate_rail": "a gate", "pillar_stone": "a stone pillar", "stone_steps": "stone steps"}


def base(t):
    return t[:-2] if t[-2:-1] == "_" and t[-1].isdigit() else t


def label(o):
    k, t = o[0], o[1]
    if k == "kill":
        return "Defeat " + (PLURAL.get(t, t) if o[2] > 1 else PLURAL.get(t, t).rstrip("s").replace("Wolve", "Wolf"))
    if k == "find":
        return "Find " + THINGS.get(base(t), t.replace("_", " "))
    if k == "use":
        return USES.get(base(t), USES.get(t, "Use " + t.replace("_", " ")))
    if k == "station":
        return "Make and place the " + t.replace("_", " ").title().replace("Builder Bench", "Builder's Bench")
    if k == "craft":
        return MAKES.get(t, "")
    if k == "enchant":
        return "Lay the stone's light into a weapon"
    if k == "build":
        return "Build " + (t if t[0].isupper() else BUILDS.get(t, t.replace("_", " ")))
    return ""


def npc(nid, n):
    home, off = n["home"]
    out = '[gd_resource type="Resource" script_class="NpcDefinition" format=3]\n\n'
    out += '[ext_resource type="Script" path="res://scripts/quests/npc_definition.gd" id="1"]\n\n[resource]\nscript = ExtResource("1")\n'
    out += "id = %s\ndisplay_name = %s\ntitle = %s\nhome = %s\noffset = Vector2(%s, %s)\nmodel = %s\nscale = %s\n" % (
        s(nid), s(n["name"]), s(n["title"]), s(home), off[0], off[1], s(n["model"]), SCALE.get(nid, 1.0))
    if n.get("at_door"):
        out += "at_door = true\n"
    if n.get("trades"):
        out += "trades = true\nstops = %s\n" % arr(n["stops"])
    if n.get("oath"):
        out += "oath = %s\nteaches = %s\ntalk = %s\n" % (s(n["oath"]), arr(n["teaches"]), arr(n["talk"]))
    if nid == "lantern_man":
        out += "ghost = true\n"
    out += "look = %s\nvoice = %s\ngreeting = %s\nidle_lines = %s\nquests = %s\n" % (s(n["look"]), s(n["voice"]), s(n["greeting"]), arr(n["idle"]), arr(n["quests"]))
    return out


def quest(qid, q, stations=()):
    objs = []
    for o in q["objectives"]:
        k = o[0]
        d = {"kind": k, "target": o[1], "count": 1, "place": "", "model": "", "label": label(o)}
        if k == "build":  # it counts only near the one who asked
            name = Q.NPCS[q["giver"]]["name"]  # "Maud", but "Old Bram"
            first = name.split(" ")[0]
            d["label"] += " by " + (name if first in ("Old", "Brother", "Sister", "Mother", "Captain", "The") else first)
        if k == "kill":
            d.update(count=o[2], place=o[3])
        elif k in ("gather", "craft", "build"):
            d.update(count=o[2])
            if len(o) > 3 and isinstance(o[3], str):  # where it is to be had: the map shows it
                d.update(place=o[3])
            elif k == "gather" and o[1] in ORE_MINES:  # ore: its mine
                d.update(place=ORE_MINES[o[1]])
        elif k in ("find", "use"):
            d.update(place=o[2], model=o[3])
        elif k == "follow":
            d.update(place=o[2])
        if isinstance(o[-1], dict):  # where exactly, turned how, does it stay
            d.update(o[-1])
        objs.append(d)
    out = '[gd_resource type="Resource" script_class="QuestDefinition" format=3]\n\n'
    out += '[ext_resource type="Script" path="res://scripts/quests/quest_definition.gd" id="1"]\n\n[resource]\nscript = ExtResource("1")\n'
    r = q["rewards"]
    qa = [x for pair in q.get("ask", []) for x in pair]
    if q.get("main"):
        out += "main = true\n"
    if q.get("keep"):
        out += "keep_items = true\n"
    if q.get("any_order"):
        out += "any_order = true\n"
    if q.get("auto"):
        out += "auto = true\n"
    if q.get("people"):
        out += "people = %s\n" % gd(q["people"])
    if q.get("shares"):
        out += "shares = %s\n" % s(q["shares"])
    out += "id = %s\ngiver = %s\ndisplay_name = %s\nlevel = %d\narea = %s\nafter = %s\nneeds = %s\n" % (
        s(qid), s(q["giver"]), s(q["name"]), q["level"], s(q["kind"]), s(q.get("chain", "")), s(q.get("needs", "")))
    if q.get("stays"):
        out += "stays = %s\n" % s(q["stays"])
    if q.get("receiver"):
        out += "receiver = %s\n" % s(q["receiver"])
    if stations:
        out += "stations = %s\n" % arr(stations)
    out += "objectives = Array[Dictionary](%s)\n" % gd(objs)
    out += "xp = %d\ncoins = %d\nitems = Dictionary[String, int](%s)\n" % (r.get("xp", 0), r.get("coin", 0), gd(r.get("items", {})))
    out += "offer = %s\nquestions = %s\naccept = %s\ndecline = %s\nwaiting = %s\ndone = %s\njournal = %s\nsummary = %s\n" % (
        arr(q["offer"]), arr(qa), s(q["accept"]), s(q["decline"]), s(q["waiting"]), arr(q["done"]), s(q["journal"]), s(q["summary"]))
    for part in ("reads", "visions"):
        if q.get(part):
            out += "%s = %s\n" % (part, gd(q[part]))
    if q.get("dressing"):
        out += "dressing = %s\n" % gd(q["dressing"])
    if q.get("choice"):
        c = q["choice"]
        out += "choice = %s\n" % gd({"prompt": c["prompt"], "options": [[a, b, rw] for a, b, rw in c["options"]]})
    return out


def main():
    for sub in ("npcs", "quests"):
        os.makedirs(os.path.join(ROOT, "data", sub), exist_ok=True)
    for f in os.listdir(os.path.join(ROOT, "data", "quests")):  # quests that are no more
        if f.endswith(".tres") and f[:-5] not in Q.QUESTS:
            os.remove(os.path.join(ROOT, "data", "quests", f))
    for nid, n in Q.NPCS.items():
        open(os.path.join(ROOT, "data", "npcs", nid + ".tres"), "w").write(npc(nid, n))
    rec, raw = _recipes()
    lv = station_levels()
    levels = {}

    def level_of(qid):  # a side quest is never below what it needs or what it follows
        if qid not in levels:
            q = Q.QUESTS[qid]
            levels[qid] = q["level"]
            if not q.get("main"):
                before = max(level_of(c) for c in q["chain"].split("+")) if q.get("chain") else 0
                levels[qid] = max(q["level"], met_at(q["giver"]), needed_stations(q, rec, raw, lv)[1], before)
        return levels[qid]
    for qid, q in Q.QUESTS.items():
        stations = []
        if not q.get("main"):
            stations = needed_stations(q, rec, raw, lv)[0]
            level = level_of(qid)
            if level > q["level"]:
                print("  %s (needs %s; after %s): level %d -> %d" % (qid, ", ".join(stations) or "-", q.get("chain", "-"), q["level"], level))
                q = dict(q, level=level)
        open(os.path.join(ROOT, "data", "quests", qid + ".tres"), "w").write(quest(qid, q, stations))
    print("%d people and %d quests written" % (len(Q.NPCS), len(Q.QUESTS)))


if __name__ == "__main__":
    main()
