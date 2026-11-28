#!/usr/bin/env python3
"""Regression gate on a headless instance (PSX_DBG_PORT) whose card dir holds
completion/06-complete.mcd as card1.mcd:

  boot -> title -> Exhibition match on Flat Land (bot plays until P1 fires a glove special)
  -> soft reset -> PoyPoy Cup CHARACTER SELECT (CLASS KING from the card) -> lobby -> save
  -> dispatch_stats / unknown_dispatch_log must be zero.

No RAM is written.  Usage: PSX_DBG_PORT=4372 MM_SHOTS=dir gate.py [NAME=gate]
Prints GATE PASS / GATE FAIL and exits 0 / 1.
"""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../.."))
sys.path.insert(0, os.path.join(ROOT, "tools/test/headless"))
sys.path.insert(0, ROOT)
import mm, nav, mc
from bot.client import Client
from bot.observe import observe
from bot.actions import Pad
from bot.policy import Policy
from bot.nav import Nav

name = sys.argv[1] if len(sys.argv) > 1 else "gate"
res = {}
shots = []


def shot(tag):
    s = "%s_%s" % (name, tag)
    mm.shot(s); shots.append(s)


mm.wait_until(1350)
nav.to_title()
shot("1_title")
res["title_scene"] = mm.scene()

# --- Exhibition, Flat Land, 1 human; the bot plays until its glove special comes out
m = nav.quick_match(1, ("human", "cpu", "cpu", "cpu"), mode="port")
res["match"] = {k: m[k] for k in ("phase", "stage", "nplayers", "padmap", "human")}
c = Client(int(os.environ.get("PSX_DBG_PORT", "4372")))
pol = Policy()
pol.reset()
pad = Pad(c)
special = None
start = c.frame()
last_tick = None
shot_match = False
while c.frame() - start < 22000:
    w = observe(c)
    if w.scene != 5:
        break
    if w.phase != 1:
        pad.release(); c.wait(4)
        continue
    if not shot_match and c.frame() - start > 300:
        shot("2_match"); shot_match = True
    me = w.players[0]
    if 25 <= me.state <= 42 and special is None:
        special = {"frame": c.frame() - start, "state": me.state, "glove_type": me.glove_type,
                   "psy": me.psy, "psy_max": me.psy_max}
        c.wait(6)
        shot("3_special")
        c.wait(60)
        break
    if w.tick != last_tick:
        last_tick = w.tick
        pad.set(pol.decide(w))
    else:
        time.sleep(0.001)
pad.release(); c.release()
res["special"] = special
res["bot_stats"] = dict(pol.stats)

# --- PoyPoy Cup with the 100 % card
nav.soft_reset()
nav.mode_select(1)
mm.wait(90)
shot("4_cup_character_select")
prof = mm.r32(0x800DB060, 2)
res["profile"] = {"money": prof[0], "class": prof[1] & 3}
print(mc.to_lobby(name))
n = Nav(c, log=lambda *a: None)
try:
    res["save"] = n.save_at_terminal()
except Exception as e:                      # keep going: the counters below still matter
    res["save"] = "EXCEPTION %r" % (e,)
mm.wait(30)
shot("5_after_save")
res["dispatch"] = mm.call("dispatch_stats")
res["unknown"] = mm.call("unknown_dispatch_log")
res["dirty"] = {k: v for k, v in mm.call("dirty_ram_stats").items() if k in ("blocks_run", "insns_run")}
res["frame"] = mm.frame()
ok = (res["match"]["phase"] == 1 and special is not None and res["profile"]["class"] == 3
      and res["dispatch"].get("miss_total") == 0 and res["unknown"].get("total") == 0
      and not str(res["save"]).startswith("EXCEPTION") and res["save"] not in (False, None))
print(json.dumps(res, indent=1, default=str))
print(mm.montage(name + "_sheet", shots, cols=3))
print("GATE PASS" if ok else "GATE FAIL")
sys.exit(0 if ok else 1)
