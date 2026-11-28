#!/usr/bin/env python3
"""Host-time profile of a running instance, by function.
Usage: PSX_DBG_PORT=4372 tools/hostprof.py <path/to/PoyPoy_Recompiled> [top_n]
Uses the debug server's `host_profile` sampler and `nm` for symbols."""
import bisect, collections, json, os, socket, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
from dbg import call

exe = sys.argv[1]; top_n = int(sys.argv[2]) if len(sys.argv) > 2 else 15
syms = []
for line in subprocess.run(["nm", "-C", "--defined-only", exe], capture_output=True, text=True).stdout.splitlines():
    p = line.split(None, 2)
    if len(p) == 3 and p[1] in "tTwW":
        syms.append((int(p[0], 16), p[2].strip()))
syms.sort(); addrs = [a for a, _ in syms]
d = call("host_profile")
by = collections.Counter()
for addr, n in d["top"]:
    i = bisect.bisect_right(addrs, int(addr, 16)) - 1
    by[syms[i][1] if i >= 0 else "?"] += n
shown = sum(by.values())
print(f"samples={d['samples']} (top-PC list covers {100*shown/max(d['samples'],1):.0f}%)")
for name, n in by.most_common(top_n):
    print(f"{100*n/d['samples']:5.1f}%  {name[:90]}")
