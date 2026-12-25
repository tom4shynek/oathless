"""Makes the sounds and voices of docs/audio/sound_plan.json at ElevenLabs. Nothing is spent without --go.

  python3 tools/audio/elevenlabs.py check                      what the plan allows and how much is left (free)
  python3 tools/audio/elevenlabs.py sfx [--only a,b] [--go]    sound effects of the first wave, one take each
  python3 tools/audio/elevenlabs.py voices [--only bram] [--go]   proposals of a voice for each NPC, saying his own lines
  python3 tools/audio/elevenlabs.py pick bram 2 --go           keeps proposal 2 as Bram's voice (takes a voice slot)
  python3 tools/audio/elevenlabs.py lines [--only bram] [--go] greetings and words in passing (set B) in the kept voices

  python3 tools/audio/elevenlabs.py music --only night [--go]  a song of the plan (about 750 credits a minute)

What exists is never made again (--again makes one more take). Raw files: tools/audio/raw/ (not in git).
The key is the only line of .elevenlabs_key in the project folder (not in git)."""
import argparse, base64, json, os, re, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
API = "https://api.elevenlabs.io"
KEY = os.path.join(ROOT, ".elevenlabs_key")
RAW = os.path.join(ROOT, "tools/audio/raw")
KEPT = os.path.join(ROOT, "docs/audio/voices.json")  # npc -> voice id
SFX_MODEL, DESIGN_MODEL, SPEECH_MODEL, MUSIC_MODEL = "eleven_text_to_sound_v3", "eleven_ttv_v4", "eleven_v4", "music_v2_5"
RESERVE = 500  # credits never touched
AT_ONCE = 4  # requests side by side


def key():
    k = open(KEY).read().strip() if os.path.exists(KEY) else ""
    if not re.fullmatch(r"[A-Za-z0-9_-]{20,}", k):
        sys.exit("No key yet: put it as the only line into " + KEY)
    return k


def call(path, body=None, tries=5):
    req = urllib.request.Request(API + path, json.dumps(body).encode() if body is not None else None,
                                 {"xi-api-key": key(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=580) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        if e.code == 429 and tries > 1:  # too many at once: a little later
            time.sleep(3 * (6 - tries))
            return call(path, body, tries - 1)
        sys.exit("ElevenLabs refused %s: %d %s" % (path.split("?")[0], e.code, e.read().decode("utf-8", "replace")[:500]))


def account():
    s = json.loads(call("/v1/user/subscription"))
    s["left"] = s["character_limit"] - s["character_count"]
    return s


def save(name, data):
    path = os.path.join(RAW, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def takes(name, again):
    """Files still to be made for `name`: the first take, or with `again` the next one."""
    n = 1
    while os.path.exists(os.path.join(RAW, "%s_t%d.mp3" % (name, n))):
        n += 1
    return ["%s_t%d.mp3" % (name, n)] if n == 1 or again else []


def run(jobs, go):
    """jobs: [(name, credits, make)]. Shows the cost; with `go` makes them while there are credits."""
    cost = sum(j[1] for j in jobs)
    print("%d to make, about %d credits" % (len(jobs), cost))
    if not go or not jobs:
        print("Nothing was made (add --go)." if jobs else "All there already.")
        return
    s = account()
    if s["tier"] == "free":
        sys.exit("The account is on the free plan: sounds made now may not be used commercially.")
    before = left = s["left"]
    if cost > left - RESERVE:
        sys.exit("Only %d credits left: choose fewer with --only." % left)
    for i in range(0, len(jobs), 20):  # in portions: the real price may differ from the guess
        part = jobs[i:i + 20]
        if i > 0 and account()["left"] < RESERVE + sum(j[1] for j in part):
            print("Stopped: too few credits left.")
            break
        with ThreadPoolExecutor(AT_ONCE) as pool:
            for name, done in [(j[0], pool.submit(j[2])) for j in part]:
                done.result()
                print("  " + name, flush=True)
    print("Really spent: %d credits, %d left" % (before - account()["left"], account()["left"]))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["check", "sfx", "voices", "pick", "lines", "music"])
    p.add_argument("rest", nargs="*")
    p.add_argument("--only", default="")
    p.add_argument("--wave", type=int, default=1)
    p.add_argument("--set", default="B")
    p.add_argument("--again", action="store_true")
    p.add_argument("--go", action="store_true")
    a = p.parse_args()
    plan = json.load(open(os.path.join(ROOT, "docs/audio/sound_plan.json"), encoding="utf-8"))
    kept = json.load(open(KEPT)) if os.path.exists(KEPT) else {}
    only = [x for x in a.only.split(",") if x]
    said = {}
    for v in plan["lines"]:
        if v["set"] == a.set:
            said.setdefault(v["who"], []).append(v)
    unknown = set(only) - {s["id"] for s in plan["sounds"]} - set(plan["voices"]) - {m["id"] for m in plan["music"]}
    if unknown:
        sys.exit("Not in the plan: " + ", ".join(sorted(unknown)))
    jobs = []

    if a.what == "check":
        s = account()
        print("Plan %s, %d of %d credits left, voice slots %d of %d" % (s["tier"], s["left"], s["character_limit"], s["voice_slots_used"], s["voice_limit"]))
        models = {m["model_id"] for m in json.loads(call("/v1/models"))}
        print("Speech model %s: %s" % (SPEECH_MODEL, "there" if SPEECH_MODEL in models else "MISSING, there are " + ", ".join(sorted(models))))
        return

    if a.what == "sfx":
        for s in plan["sounds"]:
            if s["source"] != "E" or (s["id"] not in only if only else s["wave"] != a.wave):
                continue
            secs = max(s["seconds"], 0.5)
            body = {"text": s["prompt"], "duration_seconds": secs, "loop": s["loop"], "prompt_influence": 0.5, "model_id": SFX_MODEL}
            for n in range(1, s["variants"] + 1):
                for f in takes("sfx/%s_%d" % (s["id"], n), a.again):
                    jobs.append((f, secs * 40, lambda f=f, body=body: save(f, call("/v1/sound-generation?output_format=mp3_44100_128", body))))

    if a.what == "music":
        if not only:
            sys.exit("Say which with --only: " + ", ".join(m["id"] for m in plan["music"]))
        for m in plan["music"]:
            if m["id"] in only:
                body = {"prompt": m["prompt"], "music_length_ms": m["seconds"] * 1000, "model_id": MUSIC_MODEL, "force_instrumental": True}
                for f in takes("music/" + m["id"], a.again):
                    jobs.append((f, m["seconds"] * 750 // 60, lambda f=f, body=body: save(f, call("/v1/music?output_format=mp3_48000_192", body))))

    if a.what == "voices":
        for who, lines in said.items():
            f = "voices/%s.json" % who
            if (only and who not in only) or (os.path.exists(os.path.join(RAW, f)) and not a.again):
                continue
            text = " ".join(v["text"] for v in lines)
            while len(text) < 100:  # the least a proposal must say
                text += " " + lines[0]["text"]
            body = {"voice_description": plan["voices"][who] + ". Fantasy game character, clean studio recording.", "text": text, "model_id": DESIGN_MODEL}

            def make(who=who, body=body, f=f):
                got = json.loads(call("/v1/text-to-voice/design?output_format=mp3_44100_128", body))["previews"]
                for i, v in enumerate(got):
                    save("voices/%s_%d.mp3" % (who, i + 1), base64.b64decode(v["audio_base_64"]))
                save(f, json.dumps({"description": body["voice_description"], "ids": [v["generated_voice_id"] for v in got]}).encode())
            jobs.append(("voices/" + who, len(text), make))

    if a.what == "pick":
        who, n = a.rest[0], int(a.rest[1])
        got = json.load(open(os.path.join(RAW, "voices/%s.json" % who)))
        if not 1 <= n <= len(got["ids"]):
            sys.exit("%s has proposals 1 to %d" % (who, len(got["ids"])))
        print("%s: proposal %d" % (who, n))
        if a.go:
            s = account()
            if s["voice_slots_used"] >= s["voice_limit"]:
                sys.exit("No free voice slot (%d of %d)." % (s["voice_slots_used"], s["voice_limit"]))
            v = json.loads(call("/v1/text-to-voice", {"voice_name": "Wildwood " + who, "voice_description": got["description"], "generated_voice_id": got["ids"][n - 1]}))
            kept[who] = v["voice_id"]
            json.dump(kept, open(KEPT, "w"), indent=1, sort_keys=True)
        return

    if a.what == "lines":
        for who, lines in said.items():
            if only and who not in only:
                continue
            if who not in kept:
                print("  %s has no voice yet" % who)
                continue
            for v in lines:
                for f in takes("lines/" + v["id"], a.again):
                    body = {"text": v["text"], "model_id": SPEECH_MODEL}
                    jobs.append((f, len(v["text"]), lambda f=f, body=body, who=who: save(f, call("/v1/text-to-speech/%s?output_format=mp3_44100_128" % kept[who], body))))
    run(jobs, a.go)


if __name__ == "__main__":
    main()
