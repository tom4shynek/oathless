"""When each line of a voice proposal is said (ElevenLabs tells it: forced alignment of the recording with its words), so that
tools/audio/prepare.py can cut the greeting and the words in passing out of it. Costs about 4 credits a recording; asked once for each.
  python3 tools/audio/cut_voices.py [--only bram] --go     -> tools/audio/raw/voices/<npc>_<n>.cut.json"""
import json, os, sys, urllib.error, urllib.request, uuid
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import elevenlabs as el

VOICES = os.path.join(el.RAW, "voices")


def said(plan):
    out = {}
    for v in plan["lines"]:
        if v["set"] == "B":
            out.setdefault(v["who"], []).append(v)
    return out


def words_of(lines):
    text = " ".join(v["text"] for v in lines)
    while len(text) < 100:  # as elevenlabs.py asked for it
        text += " " + lines[0]["text"]
    return text


def align(mp3, text):
    mark = uuid.uuid4().hex
    body = b"".join([b'--%s\r\nContent-Disposition: form-data; name="text"\r\n\r\n%s\r\n' % (mark.encode(), text.encode()),
                     b'--%s\r\nContent-Disposition: form-data; name="file"; filename="a.mp3"\r\nContent-Type: audio/mpeg\r\n\r\n' % mark.encode(),
                     open(mp3, "rb").read(), b"\r\n--%s--\r\n" % mark.encode()])
    req = urllib.request.Request(el.API + "/v1/forced-alignment", body, {"xi-api-key": el.key(), "Content-Type": "multipart/form-data; boundary=" + mark})
    try:
        return json.loads(urllib.request.urlopen(req, timeout=120).read())
    except urllib.error.HTTPError as e:
        sys.exit("refused: %d %s" % (e.code, e.read().decode("utf-8", "replace")[:300]))


def cut(job):
    who, n, lines = job
    text = words_of(lines)
    got = align(os.path.join(VOICES, "%s_%d.mp3" % (who, n)), text)
    chars = got["characters"]
    assert "".join(c["text"] for c in chars) == text, (who, n, "other letters came back")
    spans, at = [], 0
    for v in lines:
        spoken = [chars[i] for i in range(at, at + len(v["text"])) if v["text"][i - at].isalnum()]
        spans.append([v["id"], spoken[0]["start"], spoken[-1]["end"]])
        at += len(v["text"]) + 1
    after = [c["start"] for c in chars[at:] if c["text"].isalnum()]
    json.dump({"loss": got.get("loss"), "spans": spans, "after": after[0] if after else None}, open(os.path.join(VOICES, "%s_%d.cut.json" % (who, n)), "w"))
    return who, n, got.get("loss"), spans


if __name__ == "__main__":
    plan = json.load(open(os.path.join(el.ROOT, "docs/audio/sound_plan.json"), encoding="utf-8"))
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else []
    jobs = [(w, n, l) for w, l in said(plan).items() for n in (1, 2, 3) if (not only or w in only)
            and os.path.exists(os.path.join(VOICES, "%s_%d.mp3" % (w, n))) and not os.path.exists(os.path.join(VOICES, "%s_%d.cut.json" % (w, n)))]
    print(len(jobs), "recordings to align")
    if "--go" in sys.argv:
        before = el.account()["left"]
        with ThreadPoolExecutor(el.AT_ONCE) as pool:
            for r in pool.map(cut, jobs):
                print(r[0], r[1], "loss %.3f" % (r[2] or 0), [(s[0].split("_", 1)[1], round(s[1], 2), round(s[2], 2)) for s in r[3]])
        print("credits:", before, "->", el.account()["left"])
