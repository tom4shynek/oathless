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
          "corrupted_guardian": "Corrupted Guardian"}
THINGS = {"banner": "the torn war banner", "biscuit": "Biscuit the dog", "black_seed": "the black seed", "broken_blade": "the broken blade",
          "cub": "the lost bear cub", "fenwick_lines": "Fenwick's fishing lines", "gideon_box": "Gideon's tin box", "grimble_goat": "Grimble's goat",
          "hobb_strongbox": "Hobb's strongbox", "lissa_ribbon": "Lissa's ribbon", "maud_ring": "Maud's wedding ring", "moonfang_skull": "the skull of Moonfang",
          "pell": "a lost page of Pell's diary", "rook_stash": "Rook's hidden stash", "scarecrow_hat": "the scarecrow's hat", "smoking_camp": "the smoking camp",
          "twelfth_stone": "the twelfth stone", "company_banner": "the Company's old banner"}
USES = {"acorn_bed": "Plant acorns", "bram_chest": "Open Bram's old chest", "adder_stone": "Touch the adder stone", "beacon": "Light the beacon", "bell_rope": "Ring the old bell",
        "bram_bench": "Sit on Bram's bench", "coil": "Burn the serpent coil", "deep_pool": "Look into the deep pool", "grave": "Tend a grave",
        "grave_marker": "Raise a grave marker", "heron_nest": "Mend the heron's nest", "hex_doll": "Burn a hex doll", "pool_cleanse": "Cleanse the pool",
        "ruin_bell": "Toll the ruin bell", "rune": "Read a rune stone", "shrine_blackroot": "Pray at the Blackroot shrine", "shrine_candles": "Light the shrine candles",
        "shrine_oak": "Pray at the Elder Oak", "shrine_stones": "Pray at the Serpent Stones", "standard": "Raise the standard", "trap": "Check a trap",
        "vigil_stone": "Keep vigil at the stone", "warden_door": "Open the Warden's door", "watch_post": "Keep watch at the post",
        "burnt_haystack": "Look over the burnt haystack", "burnt_cart": "Look over the burnt cart", "goblin_tracks": "Follow the tracks in the ash",
        "war_totem": "Bring down a war totem", "waystone_tune": "Tune the Waystone with Bram"}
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
        return "Build the " + t.replace("_", " ").title().replace("Builder Bench", "Builder's Bench")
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
    if nid == "lantern_man":
        out += "ghost = true\n"
    out += "look = %s\nvoice = %s\ngreeting = %s\nidle_lines = %s\nquests = %s\n" % (s(n["look"]), s(n["voice"]), s(n["greeting"]), arr(n["idle"]), arr(n["quests"]))
    return out


def quest(qid, q):
    objs = []
    for o in q["objectives"]:
        k = o[0]
        d = {"kind": k, "target": o[1], "count": 1, "place": "", "model": "", "label": label(o)}
        if k == "kill":
            d.update(count=o[2], place=o[3])
        elif k in ("gather", "craft", "build"):
            d.update(count=o[2])
        elif k in ("find", "use"):
            d.update(place=o[2], model=o[3])
        elif k == "follow":
            d.update(place=o[2])
        objs.append(d)
    out = '[gd_resource type="Resource" script_class="QuestDefinition" format=3]\n\n'
    out += '[ext_resource type="Script" path="res://scripts/quests/quest_definition.gd" id="1"]\n\n[resource]\nscript = ExtResource("1")\n'
    r = q["rewards"]
    qa = [x for pair in q.get("ask", []) for x in pair]
    if q.get("main"):
        out += "main = true\n"
    if q.get("keep"):
        out += "keep_items = true\n"
    out += "id = %s\ngiver = %s\ndisplay_name = %s\nlevel = %d\narea = %s\nafter = %s\nneeds = %s\n" % (
        s(qid), s(q["giver"]), s(q["name"]), q["level"], s(q["kind"]), s(q.get("chain", "")), s(q.get("needs", "")))
    out += "objectives = Array[Dictionary](%s)\n" % gd(objs)
    out += "xp = %d\ncoins = %d\nitems = Dictionary[String, int](%s)\n" % (r.get("xp", 0), r.get("coin", 0), gd(r.get("items", {})))
    out += "offer = %s\nquestions = %s\naccept = %s\ndecline = %s\nwaiting = %s\ndone = %s\njournal = %s\nsummary = %s\n" % (
        arr(q["offer"]), arr(qa), s(q["accept"]), s(q["decline"]), s(q["waiting"]), arr(q["done"]), s(q["journal"]), s(q["summary"]))
    if q.get("choice"):
        c = q["choice"]
        out += "choice = %s\n" % gd({"prompt": c["prompt"], "options": [[a, b, rw] for a, b, rw in c["options"]]})
    return out


def main():
    for sub in ("npcs", "quests"):
        os.makedirs(os.path.join(ROOT, "data", sub), exist_ok=True)
    for nid, n in Q.NPCS.items():
        open(os.path.join(ROOT, "data", "npcs", nid + ".tres"), "w").write(npc(nid, n))
    for qid, q in Q.QUESTS.items():
        open(os.path.join(ROOT, "data", "quests", qid + ".tres"), "w").write(quest(qid, q))
    print("%d people and %d quests written" % (len(Q.NPCS), len(Q.QUESTS)))


if __name__ == "__main__":
    main()
