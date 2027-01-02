"""The quest lists of the proposal: docs/quests/QUESTS.md (every quest: who, where, steps, rewards, the whole
dialogue) and docs/quests/NPCS.md (every quest giver: look, voice, lines). Written from quest_plan.py.
Run from the project folder:  python3 tools/quests/quest_docs.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import build_quests as B  # noqa: E402
import quest_plan as Q  # noqa: E402

KIND_CZ = {"kill": "zabít", "gather": "nasbírat", "go": "dojít", "talk": "promluvit", "find": "najít", "use": "použít (E)", "build": "postavit",
           "craft": "vyrobit", "night": "počkat na noc", "follow": "doprovodit", "enchant": "očarovat"}


def step(o):
    k = o[0]
    lab = B.label(o)
    if k == "kill":
        return "%s ×%d%s" % (lab, o[2], (" · " + o[3]) if o[3] else "")
    if k in ("gather", "craft"):
        return "%s %s ×%d" % ("Gather" if k == "gather" else "Make", o[1], o[2])
    if k == "build":
        return "%s ×%d" % (lab, o[2])
    if k == "go":
        return "Go to %s" % o[1]
    if k == "talk":
        return "Speak with %s" % Q.NPCS[o[1]]["name"]
    if k in ("find", "use"):
        return "%s · %s" % (lab, o[2])
    if k == "follow":
        return "Walk with %s to %s" % (o[1], o[2])
    if k == "settle":
        return "Give %s a place in the camp" % Q.NPCS[o[1]]["name"]
    if k == "station":
        return o[-1]["label"] if isinstance(o[-1], dict) else lab
    return "Wait for nightfall"


def rewards(r):
    out = []
    if r.get("xp"):
        out.append("%d XP" % r["xp"])
    if r.get("coin"):
        out.append("%d coins" % r["coin"])
    out += ["%s ×%d" % (k, v) for k, v in r.get("items", {}).items()]
    return ", ".join(out)


def quests_md():
    md = ["# Side quests – the whole list (proposal)", "",
          "Written by `tools/quests/quest_docs.py` from `tools/quests/quest_plan.py`. %d quests, %d quest givers. "
          "In-game text is English. The order is by quest giver, then the order they give them in." % (len(Q.QUESTS), len(Q.NPCS)), ""]
    md += ["| # | Quest | Giver | Lv | Steps | Rewards | Opens after |", "|---|---|---|---|---|---|---|"]
    n = 0
    for nid, npc in Q.NPCS.items():
        for qid in npc["quests"]:
            q = Q.QUESTS[qid]
            n += 1
            md.append("| %d | **%s** | %s | %d | %s | %s | %s |" % (n, q["name"], npc["name"], q["level"], "<br>".join(step(o) for o in q["objectives"]),
                                                                    rewards(q["rewards"]), " + ".join(Q.QUESTS[c]["name"] for c in q["chain"].split("+")) if q.get("chain") else "" + (" · " + q["needs"] if q.get("needs") else "")))
    md += ["", "---", "", "## Every quest with its dialogue", ""]
    for nid, npc in Q.NPCS.items():
        md += ["### %s – %s" % (npc["name"], npc["title"]), ""]
        for qid in npc["quests"]:
            q = Q.QUESTS[qid]
            md += ["#### %s  (level %d, `%s`)" % (q["name"], q["level"], qid), "", "*%s*" % q["summary"], ""]
            md += ["**Offer**", ""] + ["> %s" % line for line in q["offer"]] + [""]
            for a, b in q.get("ask", []):
                md += ["- *Player:* %s  \n  *%s:* %s" % (a, npc["name"].split()[0], b)]
            md += ["- *Accept:* %s  ·  *Decline:* %s" % (q["accept"], q["decline"]), ""]
            md += ["**Steps:** " + " → ".join(step(o) for o in q["objectives"]), ""]
            md += ["**While waiting:** %s" % q["waiting"], "", "**On hand-in%s:** " % ((" to " + Q.NPCS[q["receiver"]]["name"]) if q.get("receiver") else "") + " ".join(q["done"]), ""]
            if q.get("choice"):
                c = q["choice"]
                md += ["**Choice:** %s" % c["prompt"], ""] + ["- %s → %s (%s)" % (a, cid, rewards(r)) for a, cid, r in c["options"]] + [""]
            md += ["**Journal:** %s" % q["journal"], "", "**Rewards:** %s" % rewards(q["rewards"]), ""]
    return "\n".join(md) + "\n"


def npcs_md():
    md = ["# Quest givers (proposal)", "", "Written by `tools/quests/quest_docs.py`. Pictures: `npc_<id>.jpg` (close), `npc_<id>_home.jpg` (at home), `npc_sheet.jpg` (all together).", ""]
    for nid, n in Q.NPCS.items():
        home, off = n["home"]
        md += ["## %s – %s" % (n["name"], n["title"]), "", "![%s](npc_%s.jpg)" % (n["name"], nid), "",
               ("- **Lives:** on the roads, met now and then" if n.get("trades") else "- **Lives:** %s (%+.0f, %+.0f m)" % (home, off[0], off[1])), "- **Model:** `%s`" % n["model"], "- **Look:** %s" % n["look"], "- **Voice:** %s" % n["voice"],
               "- **Greeting:** *%s*" % n["greeting"], "- **In passing:** " + " · ".join("*%s*" % s for s in n["idle"]),
               "- **Quests:** " + ", ".join("%s (lv %d)" % (Q.QUESTS[q]["name"], Q.QUESTS[q]["level"]) for q in n["quests"]), ""]
    return "\n".join(md) + "\n"


def main():
    d = os.path.join(ROOT, "docs", "quests")
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "QUESTS.md"), "w").write(quests_md())
    open(os.path.join(d, "NPCS.md"), "w").write(npcs_md())
    print("docs/quests/QUESTS.md, NPCS.md written")


if __name__ == "__main__":
    main()
