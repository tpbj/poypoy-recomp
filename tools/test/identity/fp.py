#!/usr/bin/env python3
"""fp.py PORT SCRIPT LO HI OUT.json: frame-exact identity run on a freshly started instance.

Loads SCRIPT ("FRAME BUTTONS" lines, '-' releases) into the debug server's input route before
the first event and starts it at that exact guest frame, so two instances get the same pad
word on every VBlank from boot.  At frame LO it starts tracing player 1's action-state
field; after frame HI it saves the per-frame guest-write fingerprints of [LO, HI], the state
writes, the mod counters and the dispatch statistics."""
import json, os, sys, time
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from bot.client import Client
from bot.client import mask
port, script, lo, hi, out = int(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
watch = True
c = Client(port)
ev = []
for line in open(script):
    line = line.split("#")[0].split()
    if line:
        ev.append((int(line[0]), 0xFFFF if line[1] == "-" else mask(line[1].lower().replace("x", "cross") if line[1] == "X" else line[1].lower())))
while True:
    try:
        f = c.frame(); break
    except OSError:
        time.sleep(0.3)
assert f < ev[0][0] - 20, "connected too late (frame %d)" % f
c.call("input_route_clear")
steps = 0
for (f0, w), nxt in zip(ev, ev[1:] + [(ev[-1][0] + 2, 0xFFFF)]):
    if nxt[0] > f0:
        r = c.call("input_route_append", buttons=w, frames=nxt[0] - f0); steps += 1
        assert r.get("ok"), r
r = c.call("input_route_start", at_frame=ev[0][0])
assert r.get("ok") and r["start_frame"] == ev[0][0], r
OBJ = 0x800DB164
states = []
if watch:
    c.wait_until(lo)
    ch = c.u32(OBJ + 0x54)
    c.call("wtrace_clear"); c.call("wtrace_range", lo="0x%08X" % (ch + 0x42), hi="0x%08X" % (ch + 0x44))
marks, last, t_lo = [], None, None       # scene / step / match phase / round clock changes, sampled
import struct, time as _t
while True:
    f = c.frame()
    if f >= hi + 2:
        break
    sc, st, ph, tick = c.u32(0x800CE62C), c.u32(0x800CE634), c.u16(0x800DB0CC), c.u32(0x800CE624)
    if t_lo is None and f >= lo:
        t_lo = (f, tick)
    if (sc, st, ph) != last:
        last = (sc, st, ph)
        marks.append({"frame": f, "scene": sc, "step": st, "phase": ph, "tick": tick,
                      "hearts": list(struct.unpack("<4h", b"".join(c.read(0x800DCB64 + 0x18 * i + 4, 2) for i in range(4))))})
    _t.sleep(0.05)
t_hi = (c.frame(), c.u32(0x800CE624))
rows = []
f = lo
while f <= hi:
    r = c.call("frame_fingerprint", count=1024, frame_lo=f, frame_hi=min(hi, f + 1023))
    rows += r.get("entries") or r.get("frames") or []
    f += 1024
if watch:
    r = c.call("wtrace_dump", addr_lo="0x%08X" % (ch + 0x42), addr_hi="0x%08X" % (ch + 0x44), count=2048)
    states = [(e["frame"], int(e["new"], 16)) for e in r["entries"]]

res = {"lo": lo, "hi": hi, "rows": rows, "states": states, "marks": marks, "tick_lo": t_lo, "tick_hi": t_hi,
       "counters": c.call("mod_counters").get("counters"),
       "dispatch": c.call("dispatch_stats"), "unknown": c.call("unknown_dispatch_log"),
       "dirty": c.call("dirty_ram_stats")}
json.dump(res, open(out, "w"))
print(out, len(rows), "frames;", "states:", " ".join("%d:%d" % (a, b) for a, b in states[:60]), "..." if len(states) > 60 else "")
print("scene marks:", " ".join("%d:s%d.%d/p%d" % (m["frame"], m["scene"], m["step"], m["phase"]) for m in marks))
if t_lo:
    print("game ticks per guest frame over the window: %.4f" % ((t_hi[1] - t_lo[1]) / max(1, t_hi[0] - t_lo[0])))
print("dispatch:", {k: v for k, v in res["dispatch"].items() if "miss" in k}, "unknown:", res["unknown"].get("total"))
print("counters:", [(x["name"], x["count"]) for x in res["counters"] or []])
