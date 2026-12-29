"""Writes the looks from tools/cosmetics/cosmetics_plan.py and the models' own cards (assets/source_models/cosmetics/<id>.json):
data/cosmetics/<id>.tres (CosmeticDefinition) – the pieces and the companions; data/cosmetic_themes/ (CosmeticTheme) – the themes of the journal.
Run from the project folder:  python3 tools/cosmetics/build_cosmetics.py   (then re-import)"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import cosmetics_plan as P  # noqa: E402

MODELS = os.path.join(ROOT, "assets", "source_models", "cosmetics")
OUT = os.path.join(ROOT, "data", "cosmetics")
THEMES = os.path.join(ROOT, "data", "cosmetic_themes")
SLOTS = ["head", "shoulders", "back", "body", "weapon", "bow", "shield"]
COUNT = ["first", "second", "third", "fourth", "fifth", "sixth"]


def srgb(c):
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def hexed(c):
    return "Color(%s, 1)" % ", ".join("%.4f" % (int(c[i:i + 2], 16) / 255) for i in (1, 3, 5))


def gd(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return '"%s"' % v.replace("\\", "\\\\").replace('"', '\\"')
    if isinstance(v, dict):
        return "{%s}" % ", ".join("%s: %s" % (gd(k), gd(x)) for k, x in v.items())
    if isinstance(v, (list, tuple)):
        return "[%s]" % ", ".join(gd(x) for x in v)
    return repr(v)


def strings(v):
    return "PackedStringArray(%s)" % ", ".join(gd(x) for x in v)


def foe(eid):
    return re.search(r'^display_name = "([^"]+)"', open(os.path.join(ROOT, "data", "enemies", eid + ".tres")).read(), re.M).group(1)


def source(src):
    """(kind, of, number, the boss who gives it at once, how it is earned in words)"""
    k = src[0]
    if k == "shop":
        return k, [], src[1], "", "Silas Wick, the wandering merchant, has it some days for %d coins." % src[1]
    if k == "fell":
        foes, called, boss = P.FOES[src[1]]
        for e in foes:
            foe(e)
        n = src[2]
        if foes == ["white_stag"]:
            how = "Fell the White Stag for the %s time." % COUNT[n - 1]
        else:
            how = "Fell %d %s." % (n, called) if n > 1 else "Fell an %s." % called[:-1]
        if boss:
            how += " The %s gives one at once." % foe(boss)
        return k, foes, n, boss, how
    raise ValueError(k)


def write(pid, fields):
    text = '[gd_resource type="Resource" script_class="CosmeticDefinition" format=3]\n\n[ext_resource type="Script" path="res://scripts/cosmetics/cosmetic_definition.gd" id="1"]\n\n[resource]\nscript = ExtResource("1")\nid = %s\n' % gd(pid)
    for k, v in fields:
        text += "%s = %s\n" % (k, v)
    open(os.path.join(OUT, pid + ".tres"), "w", encoding="utf-8").write(text)


def main():
    os.makedirs(OUT, exist_ok=True)
    cards = {f[:-5]: json.load(open(os.path.join(MODELS, f))) for f in os.listdir(MODELS) if f.endswith(".json")}
    assert set(cards) == set(P.LOOKS), set(cards) ^ set(P.LOOKS)
    assert {c["theme"] for c in cards.values()} == set(P.THEMES)
    assert not set(sum(P.KINDS.values(), [])) - set(P.LOOKS)
    keep = set()
    order = 0
    for pid, card in sorted(cards.items(), key=lambda c: (SLOTS.index(c[1]["slot"]), c[1]["order"], c[0])):
        src, line = P.LOOKS[pid]
        kind, of, number, boss, how = source(src)
        kinds = [k for k, who in P.KINDS.items() if pid in who]
        assert bool(kinds) == (card["slot"] in ("weapon", "bow")), pid
        write(pid, [("slot", gd(card["slot"])), ("order", order), ("display_name", gd(card["title"])), ("theme", gd(card["theme"])), ("line", gd(line)),
                    ("model", gd("res://assets/source_models/cosmetics/%s.gltf" % pid)),
                    ("light", "Color(%.4f, %.4f, %.4f, 1)" % tuple(srgb(c) for c in card["light"])),
                    ("lights_at", "PackedVector3Array(%s)" % ", ".join("%.4f, %.4f, %.4f" % (a[0], a[2], -a[1]) for a in card["at"])),
                    ("power", card["power"]), ("hides", strings(card["hides"])), ("kinds", strings(kinds)),
                    ("source", gd(kind)), ("of", strings(of)), ("number", float(number)), ("boss", gd(boss)), ("how", gd(how))])
        keep.add(pid)
        order += 1
    for pid, (name, creature, size, light, theme, pieces, line) in P.COMPANIONS.items():
        if pieces is None:
            pieces = [p for p, c in cards.items() if c["theme"] == theme]
        titles = [cards[p]["title"] for p in pieces]
        how = "Own every look of the %s (%d pieces)." % (theme, len(pieces)) if theme else "Own %s." % " and ".join([", ".join(titles[:-1]), titles[-1]])
        write(pid, [("slot", '"companion"'), ("order", order), ("display_name", gd(name)), ("theme", gd(theme or "Curiosities")), ("line", gd(line)),
                    ("model", gd("res://assets/source_models/creatures/%s.gltf" % creature)), ("size", float(size)),
                    ("light", hexed(light)),
                    ("source", '"pieces"'), ("of", strings(sorted(pieces, key=lambda p: SLOTS.index(cards[p]["slot"])))), ("how", gd(how))])
        keep.add(pid)
        order += 1
    for f in os.listdir(OUT):
        if f.endswith(".tres") and f[:-5] not in keep:
            os.remove(os.path.join(OUT, f))
    os.makedirs(THEMES, exist_ok=True)
    for i, (name, (place, line)) in enumerate(P.THEMES.items()):
        assert os.path.exists(os.path.join(ROOT, "assets", "journal", "places", place + ".webp")), place
        open(os.path.join(THEMES, name.lower().replace(" ", "_") + ".tres"), "w", encoding="utf-8").write(
            '[gd_resource type="Resource" script_class="CosmeticTheme" format=3]\n\n[ext_resource type="Script" path="res://scripts/cosmetics/cosmetic_theme.gd" id="1"]\n\n[resource]\nscript = ExtResource("1")\n'
            'id = %s\norder = %d\nplace = %s\nline = %s\n' % (gd(name), i, gd(place), gd(line)))
    print("%d looks, %d companions" % (len(cards), len(P.COMPANIONS)))


if __name__ == "__main__":
    main()
