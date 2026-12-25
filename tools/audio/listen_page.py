"""One page to hear every raw take: tools/audio/raw/listen.html (sounds inside, opens in any browser)."""
import base64, glob, html, json, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(ROOT, "tools/audio/raw")
plan = json.load(open(os.path.join(ROOT, "docs/audio/sound_plan.json"), encoding="utf-8"))


def player(path, label):
    data = base64.b64encode(open(path, "rb").read()).decode()
    return '<label><b>%s</b><audio controls preload="metadata" src="data:audio/mpeg;base64,%s"></audio></label>' % (html.escape(label), data)


def natural(path):
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", os.path.basename(path))]


out = []
for who in plan["voices"]:
    files = sorted(glob.glob(os.path.join(RAW, "voices", who + "_[0-9]*.mp3")), key=natural)
    if files:
        said = " ".join(v["text"] for v in plan["lines"] if v["who"] == who and v["set"] == "B")
        out.append("<section><h2>%s</h2><p>%s</p><div>%s</div></section>" % (who.replace("_", " ").title(), html.escape(said), "".join(player(f, "Hlas %d" % (i + 1)) for i, f in enumerate(files))))
for s in plan["sounds"]:
    files = sorted(glob.glob(os.path.join(RAW, "sfx", s["id"] + "_[0-9]*_t*.mp3")), key=natural)
    if files:
        names = [re.search(r"_(\d+)_t(\d+)\.mp3$", f).groups() for f in files]
        out.append("<section><h2>%s</h2><p>%s</p><div>%s</div></section>" % (html.escape(s["what"]), s["id"], "".join(player(f, n if t == "1" else "%s, pokus %s" % (n, t)) for f, (n, t) in zip(files, names))))
page = """<!DOCTYPE html><html lang="cs"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Wildwood: poslech</title>
<style>body{background:#1b1914;color:#e9dfc8;font:16px/1.5 Georgia,serif;max-width:920px;margin:40px auto;padding:0 20px}h1{font-weight:400}h2{font-size:19px;margin:0}
section{border-top:1px solid #4a4335;padding:16px 0}p{margin:2px 0 10px;color:#a99d84}section div{display:flex;flex-wrap:wrap;gap:12px}label{display:flex;flex-direction:column;gap:4px}audio{width:270px;height:36px}</style>
<h1>Wildwood: poslech</h1>""" + "".join(out) + "</html>"
open(os.path.join(RAW, "listen.html"), "w", encoding="utf-8").write(page)
print(len(out), "groups,", page.count("<audio"), "sounds,", len(page) // 1024, "kB")
