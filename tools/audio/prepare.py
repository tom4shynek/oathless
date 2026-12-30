"""Makes the raw takes ready for the game: cuts the silence off, one loudness for all, no click at the ends, loops without a seam.
Reads tools/audio/raw (the last take of each), writes assets/audio/sfx/<id>_<n>.wav and data/audio/sound_bank.tres
(which sounds there are, how loud, how far they carry, and which of them a creature, a station or a thing makes).
Cuts the voices too: what each NPC says out of the chosen proposal (docs/audio/voice_takes.json: TAKES, else the one whose
words came out clearest) by the times of tools/audio/cut_voices.py -> assets/audio/voices/<npc>_greeting.wav, <npc>_idle_1.wav ...
Run (needs numpy, Blender's Python has it): <blender python> tools/audio/prepare.py ; then re-import in Godot."""
import glob, json, os, re, subprocess, tempfile, wave
from concurrent.futures import ThreadPoolExecutor
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(ROOT, "tools/audio/raw")
OUT = os.path.join(ROOT, "assets/audio/sfx")
RATE = 32000
LOUD = -17.0   # dB: the loudest tenth of a second of every sound
SPEECH = -16.0  # dB: the loudest tenth of a second of a spoken line
# Of sounds made to choose from: the variants the author kept (the rest stays in raw/).
CHOSEN = {"crow_call": [2], "wing_burst": [4], "thunder_roll": [1], "night_wolves": [1, 3], "night_owl": [1, 2], "night_owl_call": [2],
          "night_fox": [2], "night_stag": [2], "night_creak": [2]}
TAKES = {"bram": 3, "grimble": 3}  # proposals the author of the game chose himself
SEAM = 0.25    # s: the end of a loop melts into its beginning

# Loudness in the game (dB) and how far it carries (m; 0 = not from a place): by group of the plan, then by id.
GROUPS = {"Boj": (-7, 40), "Hráč": (-10, 30), "Kroky": (-21, 16), "Dovednosti": (-5, 60), "Těžba": (-8, 45), "Předměty": (-10, 25),
          "Výroba": (-10, 25), "Stavění": (-9, 30), "Zvířata": (-7, 45), "Příšery": (-7, 45), "Strážce": (-2, 90),
          "Kouzlo": (-6, 60), "Prostředí": (-20, 0), "Les": (-18, 90), "Menu": (-14, 0)}
OWN = {"wolf_howl": (-5, 120), "tree_fall": (-4, 80), "chief_roar": (-3, 80), "treant_wake": (-4, 70), "fire_loop": (-13, 15),
       "furnace_loop": (-14, 13), "hero_effort": (-14, 25), "bow_draw": (-15, 20), "equip_weapon": (-16, 20), "coins": (-13, 20),
       "ui_open": (-18, 0), "ui_close": (-20, 0), "pickup": (-25, 0), "skill_ready": (-21, 0),
       "heal": (-17, 0), "amb_night": (-29, 0), "amb_blight": (-19, 0), "amb_cave": (-19, 0), "crow_call": (-6, 160), "wing_burst": (-8, 40), "thunder_roll": (0, 0),
       "night_wolves": (-13, 120), "night_owl": (-16, 70), "night_owl_call": (-19, 50), "night_fox": (-19, 80), "night_stag": (-16, 110),
       "night_twig": (-19, 16), "night_creak": (-20, 28), "beacon_lit": (-3, 90), "stag_appear": (-6, 90)}

W = {"notice": "wolf_growl", "attack": "wolf_bite", "hurt": "wolf_hurt", "death": "wolf_death", "howl": "wolf_howl"}
B = {"notice": "bear_notice", "attack": "bear_attack", "hurt": "bear_hurt", "death": "bear_death"}
G = {"notice": "goblin_notice", "attack": "goblin_attack", "hurt": "goblin_hurt", "death": "goblin_death"}
R = {"notice": "bandit_notice", "attack": "bandit_attack", "hurt": "bandit_hurt", "death": "bandit_death"}
T = {"notice": "treant_wake", "attack": "treant_attack", "hurt": "treant_hurt", "death": "treant_death", "body": "wood"}
K = {"notice": "guardian_roar", "attack": "guardian_claw", "hurt": "guardian_hurt", "death": "guardian_death", "body": "wood"}
# creature -> what it says when, "body" = what a blade meets in it, "pitch" = its size
CREATURES = {
    "wolf": W, "alpha_wolf": dict(W, pitch=0.82), "bear": B, "giant_bear": dict(B, pitch=0.8),
    "wild_boar": {"notice": "boar_attack", "attack": "boar_attack", "hurt": "boar_hurt", "death": "boar_death"},
    "deer": {"notice": "deer_alarm", "death": "deer_death"}, "white_stag": {"death": "stag_vanish"},
    "rabbit": {"hurt": "rabbit_hurt", "death": "rabbit_hurt"},
    "giant_spider": {"notice": "spider_notice", "attack": "spider_attack", "death": "spider_death"},
    "forest_goblin": G, "goblin_mage": dict(G, attack="goblin_cast"), "goblin_shaman": dict(G, attack="goblin_cast", pitch=0.92), "goblin_foreman": dict(G, pitch=0.84),
    "goblin_chief": {"notice": "chief_roar", "attack": "goblin_attack", "hurt": "goblin_hurt", "death": "chief_death", "pitch": 0.75, "own": ["chief_roar", "chief_death"]},
    "forest_bandit": R, "bandit_captain": dict(R, pitch=0.88), "garrick_vane": dict(R, pitch=0.84),
    "forest_skeleton": {"notice": "skeleton_notice", "attack": "skeleton_attack", "death": "skeleton_death", "body": "bone"},
    "forest_slime": {"notice": "slime_move", "attack": "slime_attack", "hurt": "slime_move", "death": "slime_death"},
    "blighted_treant": dict(T, pitch=1.12), "corrupted_treant": T, "elder_treant": dict(T, pitch=0.82),
    "ancient_guardian": dict(K, pitch=1.15), "corrupted_guardian": K,
    # the Gloamfields borrow the forest's voices, at their own pitch, until they get theirs
    "hexed_farmer": dict(R, pitch=0.86), "hexed_reaper": dict(R, pitch=0.76), "hexed_miller": dict(R, pitch=0.62),
    "hedge_witch": dict(G, attack="goblin_cast", pitch=0.86), "witch_matron": dict(G, attack="goblin_cast", pitch=0.74),
    "shroud_walker": {"notice": "skeleton_notice", "attack": "skeleton_attack", "death": "skeleton_death", "body": "bone", "pitch": 0.88},
    "field_scarecrow": dict(T, pitch=1.3), "harvest_effigy": dict(T, pitch=0.86), "pumpkin_head": dict(T, pitch=1.18),
    "gourd_crawler": {"notice": "spider_notice", "attack": "spider_attack", "death": "spider_death", "pitch": 0.88},
    "mandrake": {"notice": "rabbit_hurt", "attack": "goblin_attack", "hurt": "rabbit_hurt", "death": "goblin_death", "pitch": 1.35},
    "gaunt_hound": dict(W, pitch=1.08), "black_shuck": dict(W, pitch=0.74), "bramble_bull": dict(B, pitch=0.9),
    "field_hog": {"notice": "boar_attack", "attack": "boar_attack", "hurt": "boar_hurt", "death": "boar_death", "pitch": 0.94},
    "black_goat": {"notice": "deer_alarm", "attack": "boar_attack", "hurt": "boar_hurt", "death": "deer_death", "pitch": 1.15},
    "fallow_deer": {"notice": "deer_alarm", "death": "deer_death", "pitch": 1.06}, "stray_sheep": {"notice": "deer_alarm", "death": "deer_death", "pitch": 1.25},
    "black_hare": {"hurt": "rabbit_hurt", "death": "rabbit_hurt", "pitch": 0.92}, "fog_fox": {"death": "stag_vanish", "pitch": 1.2},
    "gallows_raven": {"notice": "crow_call", "hurt": "crow_call", "death": "wing_burst"}, "hollow_reeve": dict(K, pitch=0.86)}
STATIONS = {"hand": "craft_wood", "workbench": "craft_wood", "builder_bench": "craft_wood", "furnace": "craft_furnace", "weapon_station": "craft_metal",
            "armor_station": "craft_metal", "campfire": "craft_cook", "cooking_station": "craft_cook", "alchemy_table": "craft_alchemy",
            "tanning_rack": "craft_leather", "enchanting_table": "enchant_ok", "arcane_station": "enchant_ok"}
# How the name of a quest thing begins -> what it sounds like when it is used.
THINGS = {"oath_stone": "oath_stone", "waystone_tune": "waystone_arrive", "war_totem": "totem_fall", "company_beacon": "beacon_lit", "beacon": "beacon_lit",
          "watch_fire": "beacon_lit", "company_colours": "banner_raise", "bram_chest": "chest_wood", "chronicle_page": "page_read"}


def last_takes():
    """{(id, n): file}: of each sound the last take made."""
    best = {}
    for f in glob.glob(os.path.join(RAW, "sfx", "*.mp3")) + glob.glob(os.path.join(RAW, "signs", "*.wav")):
        m = re.match(r"(.+)_(\d+)_t(\d+)\.\w+$", os.path.basename(f))
        k = (m.group(1), int(m.group(2)))
        if k not in best or best[k][0] < int(m.group(3)):
            best[k] = (int(m.group(3)), f)
    kept = {}
    for (name, n), (_, f) in best.items():
        if name not in CHOSEN:
            kept[name, n] = f
        elif n in CHOSEN[name]:
            kept[name, CHOSEN[name].index(n) + 1] = f
    return kept


def read(path):
    with tempfile.TemporaryDirectory() as d:
        wav = os.path.join(d, "a.wav")
        subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16@%d" % RATE, "-c", "1", path, wav], check=True, capture_output=True)
        with wave.open(wav) as w:
            return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768


def level(s):
    n = min(len(s), RATE // 10)
    e = np.convolve(s * s, np.ones(n) / n, "valid")
    return 10 * np.log10(max(e.max(), 1e-12))


def trimmed(s, one_step):
    """From just before it begins to where it has died away; of a step only the first one."""
    n = RATE // 200
    env = np.array([np.abs(s[i:i + n]).max() for i in range(0, len(s), n)])
    top = env.max()
    first = int(np.argmax(env > top * 0.06))
    last = len(env) - int(np.argmax(env[::-1] > top * 0.012))
    if one_step:
        last = min(last, first + 60)  # 0.3 s
    a, b = max(0, first * n - RATE // 200), min(len(s), last * n + RATE // 50)
    s = s[a:b].copy()
    i, o = min(64, len(s) // 4), min(RATE // (12 if one_step else 25), len(s) // 3)
    s[:i] *= np.linspace(0, 1, i)
    s[-o:] *= np.linspace(1, 0, o) ** 1.5
    return s


def without_calls(s):
    """The night loop without the owl that hooted in it every few seconds (NightVoices has a better one): below 1600 Hz the calls
    are laid over with the quiet air from between them, the crickets above stay as they are."""
    f = np.fft.rfftfreq(len(s), 1 / RATE)
    low = np.fft.irfft(np.fft.rfft(s) / (1 + (f / 1600) ** 8), len(s))
    n = RATE // 20
    env = np.array([np.sqrt((low[i:i + n] ** 2).mean()) for i in range(0, len(s), n)])
    loud = env > np.percentile(env, 30) * 1.6
    loud = np.convolve(loud, np.ones(13), "same") > 0  # 0.3 s round each
    best, start = (0, 0), 0
    for i, x in enumerate(list(loud) + [True]):  # the longest quiet stretch
        if x:
            best, start = max(best, (i - start, start)), i + 1
    air, fill, k = low[best[1] * n:(best[1] + best[0]) * n], np.zeros(len(s) + len(low)), RATE // 2
    ramp = np.sqrt(np.clip(np.minimum(np.arange(len(air)), np.arange(len(air))[::-1]) / k, 0, 1))
    for at in range(0, len(s), len(air) - k):
        fill[at:at + len(air)] += (air * ramp)[:len(fill) - at]
    w = np.convolve(np.repeat(loud, n)[:len(s)].astype(float), np.hanning(RATE // 5) / np.hanning(RATE // 5).sum(), "same").clip(0, 1)
    print("night loop: %.1f s of calls laid over with %.1f s of quiet air" % (loud.sum() / 20, len(air) / RATE))
    return s - low + low * np.sqrt(1 - w) + fill[:len(s)] * np.sqrt(w)


def seamless(s):
    n = int(SEAM * RATE)
    k = np.linspace(0, 1, n)
    head = s[:n] * np.sqrt(k) + s[-n:] * np.sqrt(1 - k)
    return np.concatenate([head, s[n:-n]])


def voices(plan):
    """Cuts every spoken line out; {npc: {words: file name}}."""
    out, takes, folder = {}, {}, os.path.join(ROOT, "assets/audio/voices")
    os.makedirs(folder, exist_ok=True)
    words = {v["id"]: v for v in plan["lines"]}
    for who in sorted({v["who"] for v in plan["lines"] if v["set"] == "B"}):
        cuts = {n: json.load(open(f)) for n in (1, 2, 3) for f in [os.path.join(RAW, "voices/%s_%d.cut.json" % (who, n))] if os.path.exists(f)}
        if not cuts:
            print("no voice:", who)
            continue
        n = TAKES.get(who) or min(cuts, key=lambda k: cuts[k]["loss"])
        takes[who] = {"proposal": n, "voice": json.load(open(os.path.join(RAW, "voices/%s.json" % who)))["ids"][n - 1]}
        s = read(os.path.join(RAW, "voices/%s_%d.mp3" % (who, n)))
        spans = cuts[n]["spans"]
        for i, (name, a, b) in enumerate(spans):
            before = spans[i - 1][2] if i else 0.0
            after = spans[i + 1][1] if i + 1 < len(spans) else cuts[n]["after"] or len(s) / RATE
            a, b = max(a - 0.12, before + (a - before) * 0.6 if i else 0.0), min(b + 0.35, b + (after - b) * 0.6)
            line = s[int(a * RATE):int(b * RATE)].copy()
            line[:320] *= np.linspace(0, 1, 320)
            line[-1600:] *= np.linspace(1, 0, 1600)
            write(os.path.join(folder, name + ".wav"), line)
            out.setdefault(who, {})[words[name]["text"]] = name
    json.dump(takes, open(os.path.join(ROOT, "docs/audio/voice_takes.json"), "w"), indent=1)
    return out


def write(path, s, loud=None):
    s = s * 10 ** (((SPEECH if loud is None else loud) - level(s)) / 20)
    if np.abs(s).max() > 0.8:  # a sharp crack: rounded off, not cut
        s = np.where(np.abs(s) > 0.6, np.sign(s) * (0.6 + 0.35 * np.tanh((np.abs(s) - 0.6) / 0.35)), s)
    with wave.open(path, "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", ""))
        w.writeframes((s * 32767).astype("<i2").tobytes())
    return s


def tres(v):
    if isinstance(v, dict):
        return "{" + ", ".join("%s: %s" % (tres(k), tres(x)) for k, x in v.items()) + "}"
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(tres(x) for x in v) + "]"
    return ("true" if v else "false") if isinstance(v, bool) else json.dumps(v)


def main():
    whole = json.load(open(os.path.join(ROOT, "docs/audio/sound_plan.json"), encoding="utf-8"))
    plan = {s["id"]: s for s in whole["sounds"]}
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(os.path.join(ROOT, "data/audio"), exist_ok=True)
    files = last_takes()

    def make(job):
        (name, n), path = job
        s = read(path)
        if name == "amb_night":
            s = without_calls(s)
        s = seamless(s) if plan[name]["loop"] else trimmed(s, name.startswith("step_"))
        s = write(os.path.join(OUT, "%s_%d.wav" % (name, n)), s, LOUD)
        return name, n, len(s) / RATE, level(s)

    with ThreadPoolExecutor(6) as pool:
        made = list(pool.map(make, sorted(files.items())))
    spoken = voices(whole)
    print("%d voices, %d lines" % (len(spoken), sum(len(v) for v in spoken.values())))
    bank = {}
    for name, n, _, _ in made:
        db, far = OWN.get(name) or next(v for k, v in GROUPS.items() if plan[name]["group"].startswith(k))
        bank.setdefault(name, {"count": 0, "db": float(db), "far": float(far), "loop": plan[name]["loop"]})["count"] += 1
    used = {x for c in CREATURES.values() for k, x in c.items() if k not in ("body", "pitch", "own")} | set(STATIONS.values()) | set(THINGS.values())
    assert not used - set(bank), used - set(bank)
    text = '[gd_resource type="Resource" script_class="SoundBank" format=3]\n\n[ext_resource type="Script" path="res://scripts/audio/sound_bank.gd" id="1"]\n\n[resource]\nscript = ExtResource("1")\n'
    for key, value in (("sounds", bank), ("creatures", CREATURES), ("stations", STATIONS), ("things", THINGS), ("voices", spoken)):
        text += "%s = {\n%s\n}\n" % (key, ",\n".join("%s: %s" % (tres(k), tres(v)) for k, v in value.items()))
    open(os.path.join(ROOT, "data/audio/sound_bank.tres"), "w").write(text)
    size = sum(os.path.getsize(f) for f in glob.glob(OUT + "/*.wav"))
    print("%d sounds, %d files, %.0f s, %.1f MB" % (len(bank), len(made), sum(m[2] for m in made), size / 1e6))
    print("too quiet still:", [(m[0], m[1], round(m[3])) for m in made if m[3] < LOUD - 3])
    print("very short:", [(m[0], m[1], round(m[2], 2)) for m in made if m[2] < 0.08 and not m[0].startswith("ui_")])


if __name__ == "__main__":
    main()
