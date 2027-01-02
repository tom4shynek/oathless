"""The finished people (ours_all/) into the game: assets/source_models/npcs. Pictures that several of them share are kept once, in npc_shared; then re-import.
python3 archive/hero_adventurer/meshy_people/install.py [bram maud ...]      (Grimble stays the forest goblin he was, like the other goblins)"""
import hashlib, json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(HERE + "/../../.."); SRC = HERE + "/ours_all"; OUT = ROOT + "/assets/source_models/npcs"; COMMON = OUT + "/npc_shared"

def import_as(path):
    """Compressed on the graphics card, with smaller copies for a distance."""
    if os.path.exists(path + ".import") and "compress/mode=2" in open(path + ".import").read(): return
    open(path + ".import", "w").write('[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[deps]\n\nsource_file="res://%s"\n\n[params]\n\ncompress/mode=2\ncompress/high_quality=%s\ncompress/normal_map=%d\nmipmaps/generate=true\n'
                                      % (os.path.relpath(path, ROOT), "true" if "albedo" in path else "false", 1 if "normal" in path or path.endswith("_n.png") else 0))

everybody = sorted(f[4:-5] for f in os.listdir(SRC) if f.endswith(".gltf") and "grimble" not in f); who = sys.argv[1:] or everybody; used = {}; sha = {}
for w in everybody:
    for f in os.listdir(f"{SRC}/npc_{w}_textures"): sha[w, f] = hashlib.md5(open(f"{SRC}/npc_{w}_textures/{f}", "rb").read()).hexdigest(); used.setdefault((f, sha[w, f]), []).append(w)
os.makedirs(COMMON, exist_ok=True); shared = set()
for w in who:
    d = json.load(open(f"{SRC}/npc_{w}.gltf")); own = f"{OUT}/npc_{w}_textures"; os.makedirs(own, exist_ok=True); keep = set()
    for im in d["images"]:
        f = os.path.basename(im["uri"]); common = len(used[f, sha[w, f]]) > 1; to = COMMON if common else own
        shutil.copyfile(f"{SRC}/npc_{w}_textures/{f}", f"{to}/{f}"); import_as(f"{to}/{f}"); im["uri"] = ("npc_shared/" if common else f"npc_{w}_textures/") + f; (shared if common else keep).add(f)
    for n in d["nodes"] + d["meshes"] + d["materials"]: n["name"] = n.get("name", "").removesuffix(".001")
    for f in os.listdir(own):
        if f.removesuffix(".import") not in keep: os.remove(f"{own}/{f}")
    shutil.copyfile(f"{SRC}/npc_{w}.bin", f"{OUT}/npc_{w}.bin"); json.dump(d, open(f"{OUT}/npc_{w}.gltf", "w"), separators=(",", ":"))
if who == everybody:
    for f in os.listdir(COMMON):
        if f.removesuffix(".import") not in shared: os.remove(f"{COMMON}/{f}")
print(len(who), "people;", "shared:", sorted(shared))
