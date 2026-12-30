#!/usr/bin/env python3
"""The tip cards (how a thing works, each shown once): words, picture, keys -> data/tips/<id>.tres. When each comes and what
puts it away = scripts/tips/tip_watch.gd. Then re-import. Run: python3 tools/tips/build_tips.py

(id, part, title, words, picture, [([keys], what they do), ...], extras)
  keys: an action of the game (drawn as it is set in the Settings), "lmb" / "rmb" = the mouse, else the letters themselves
  extras: stay = seconds on the screen, fight = True: shown in a fight too
  pressing = True: about what he does right now, takes the place of a card that can wait"""
import os, json

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "data", "tips")

TIPS = [
    ("move", "First steps", "On Your Feet", "There is a sword in the ground beside the stone. Go to it and take it.", "short_sword",
     [(["move_up", "move_left", "move_down", "move_right"], "Run"), (["interact"], "Take, open, talk")], dict(stay=120)),
    ("fight", "First steps", "Steel and Feet", "Strike, then get out of the way. While you roll, nothing can bite you.", "crossed_shields",
     [(["attack"], "Strike, or hold"), (["dodge"], "Roll aside")], dict(stay=60, fight=True, pressing=True)),
    ("crafting", "First steps", "Crafting by Hand", "Some things need no station. You make them with your own hands, anywhere.", "workbench",
     [(["toggle_crafting"], "Open Crafting")], dict(stay=120, pressing=True)),
    ("place", "First steps", "Put It Up", "What you made is in your backpack. Right click it there, choose Build, then pick a spot.", "backpack",
     [(["toggle_backpack"], "Open the backpack"), (["R", "Q"], "Turn it"), (["lmb"], "Put it down")], dict(stay=90, pressing=True)),
    ("talents", "First steps", "Skill Points", "Each new level gives you two points. Spend them on what you want to be good at.", "talent_book",
     [(["toggle_talents"], "Open Talents")], {}),
    ("food", "First steps", "Eat Something", "Food and potions heal you. Keep them on the action bar and press the number over them.", "roasted_meat",
     [(["1 \u2013 0"], "Use what lies there")], {}),
    ("oath", "The camp", "An Oath in Your Hands", "Whoever swore to you lives where you put their token down. Right click it in the backpack and choose Build.", "oath_joan",
     [(["toggle_backpack"], "Open the backpack")], dict(stay=90, pressing=True)),
    ("camp", "The camp", "People of the Camp", "Everyone here knows a craft. Talk to them, choose Craft, and make their station together.", "builder_bench",
     [(["interact"], "Talk")], dict(stay=60)),
    ("hammer", "The camp", "The Building Hammer", "Choose a piece on the shelf below and set it down. The blocks for it are made at the Builder's Bench.", "building_hammer",
     [(["Tab"], "Next page"), (["R", "Q"], "Turn it"), (["lmb"], "Put it down")], dict(stay=60, pressing=True)),
    ("take_down", "The camp", "Nothing Is Forever", "With the hammer in hand you can take down whatever you put up, and move people too. All of it comes back to you.", "block_wood",
     [(["X"], "Take down")], {}),
    ("chest", "The camp", "A Place for Things", "Drag things across, or send a whole stack over with Shift and a click.", "storage_chest",
     [(["interact"], "Open the chest")], {}),
    ("gear", "Out in the wood", "Something to Wear", "Right click it in the backpack and choose Wear. The card beside it says what it changes.", "forest_stalker_tunic",
     [(["toggle_backpack"], "Open the backpack")], {}),
    ("skill", "Out in the wood", "Your First Skill", "It waits left of the action bar. Each skill needs a rest after you use it.", "talent_book",
     [(["skill_1", "skill_2", "skill_3"], "Use a skill")], {}),
    ("map", "Out in the wood", "Far from Home", "The map shows where you have been, and where your quests lead.", "explorers_map",
     [(["toggle_map"], "Open the map"), (["Wheel"], "Zoom")], {}),
    ("waystone", "Out in the wood", "The Way Home", "The Waystone knows you now. Click its sign on the map and it takes you home from anywhere.", "explorers_map",
     [(["toggle_map"], "Open the map")], dict(stay=60)),
    ("enchant", "Out in the wood", "A Stone of Light", "Drop it on a weapon in the backpack. The weapon grows stronger, up to nine times.", "enchanting_stone",
     [(["toggle_backpack"], "Open the backpack")], dict(stay=60)),
    ("collection", "Out in the wood", "A Whole Collection", "You found all of it. Your reward waits in the journal, under Collections.", "quest_journal",
     [(["lmb"], "The journal is bottom right")], dict(stay=60)),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    icons = os.path.join(HERE, "..", "..", "assets", "icons")
    for f in os.listdir(OUT):
        if f.endswith(".tres") and f[:-5] not in [t[0] for t in TIPS]:
            os.remove(os.path.join(OUT, f))
    q = lambda v: json.dumps(v, ensure_ascii=False)
    for n, (tid, part, title, words, picture, keys, extra) in enumerate(TIPS):
        assert os.path.exists(os.path.join(icons, picture + ".png")) or os.path.exists(os.path.join(OUT, "..", "items", picture + ".tres")), "no icon " + picture
        rows = ", ".join("[PackedStringArray(%s), %s]" % (", ".join(q(k) for k in ks), q(what)) for ks, what in keys)
        with open(os.path.join(OUT, tid + ".tres"), "w") as f:
            f.write('[gd_resource type="Resource" script_class="TipDefinition" format=3]\n\n'
                    '[ext_resource type="Script" path="res://scripts/tips/tip_definition.gd" id="1"]\n\n[resource]\nscript = ExtResource("1")\n'
                    'id = %s\norder = %d\npart = %s\ntitle = %s\nwords = %s\npicture = %s\nkeys = [%s]\nstay = %.1f\nin_fight = %s\npressing = %s\n'
                    % (q(tid), n, q(part), q(title), q(words), q(picture), rows, extra.get("stay", 45), "true" if extra.get("fight") else "false", "true" if extra.get("pressing") else "false"))
    print(len(TIPS), "tips written")


main()
