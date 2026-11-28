#!/usr/bin/env python3
"""fpcmp.py A.json B.json: compare two fp.py dumps on the judge columns of every frame."""
import json, sys
a, b = (json.load(open(p)) for p in sys.argv[1:3])
JUDGE = ("cyc", "wc", "ws", "mmio", "mc", "sp", "sc", "qc")
ka = {r.get("frame", r.get("f")): r for r in a["rows"]}
kb = {r.get("frame", r.get("f")): r for r in b["rows"]}
frames = sorted(set(ka) & set(kb))
bad = [f for f in frames if any(ka[f].get(k) != kb[f].get(k) for k in JUDGE)]
print("frames compared: %d (%s..%s), columns %s" % (len(frames), frames[0] if frames else None,
                                                   frames[-1] if frames else None, ",".join(JUDGE)))
print("differing frames: %d%s" % (len(bad), "" if not bad else "  first %s: %s | %s" % (
    bad[0], {k: ka[bad[0]].get(k) for k in JUDGE}, {k: kb[bad[0]].get(k) for k in JUDGE})))
top = min(a["hi"], b["hi"])               # compare the state writes inside the common window only
sa = [x for x in a["states"] if x[0] <= top]
sb = [x for x in b["states"] if x[0] <= top]
print("player 1 state writes equal:", sa == sb, "(%d / %d)" % (len(sa), len(sb)))
for d in (a, b):
    print("  counters %s  dispatch misses %s  unknown dispatches %s" % (
        [(x["name"], x["count"]) for x in d["counters"] if x["name"].startswith("poypoy")],
        d["dispatch"].get("miss_total"), d["unknown"].get("total")))
sys.exit(1 if bad or not frames or sa != sb else 0)
