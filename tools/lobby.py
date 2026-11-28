#!/usr/bin/env python3
"""Walk the PoyPoy Cup lobby player to a trigger zone using RAM position feedback.

Usage: tools/lobby.py pos | goto X Z | zone NAME
Zones: shop tuneup terminal shady exit backdoor usher  (zone3 = shady, the old name)

This is now a thin wrapper over bot/nav.py (`python3 -m bot lobby ...`), which holds the zone
table, the walking loop and the dialogs (shop, tune-up, Shady Guy, save terminal, usher).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bot.client import Client       # noqa: E402
from bot.nav import Nav, ZONES      # noqa: E402

_n = Nav(Client())
ZONES = dict(ZONES, zone3=ZONES["shady"])


def pos():
    x, z, room, zone = _n.lobby_pos()
    return x, z, room, zone, _n.scene()[1]


def goto(tx, tz, tol=60, limit=1500):
    return _n.lobby_goto(tx, tz, tol, limit)


def zone(name):
    return _n.lobby_zone("shady" if name == "zone3" else name)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "goto":
        print(goto(int(sys.argv[2]), int(sys.argv[3])))
    elif cmd == "zone":
        print(zone(sys.argv[2]))
    print("x %d z %d room %d zone %d state %d" % pos())
