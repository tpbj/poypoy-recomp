#!/usr/bin/env python3
"""Multitap checks on a headless instance (PSX_DBG_PORT), through the runtime's SIO pad path.

Seats are injected with the debug server's `set_input port=N` (N = 1..4; seats 3 and 4 need
patches/0002-debug-input-seats-3-plus.patch).  Nothing here writes pad data into guest RAM.

  mt.py status                     port buffers, pad map, pad_status
  mt.py match N [STAGE]            Exhibition with N humans (1..4): PLAYER SET UP, each human picks
                                   his own character with his own pad, glove, stage (0 Practice)
  mt.py isolate N NAME             in a match: one pad at a time, position deltas of all players
"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../headless"))
import mm, nav

PADMAP = 0x800DCCD4


def plug(n):
    """A pad is 'plugged in' from its first injection on; do it before PLAYER SET UP."""
    for seat in range(2, n + 1):
        mm.hold("none", port=seat)
    mm.wait(20)


def status():
    out = {"port1": mm.ram(0x800DCEAC, 0x22).hex(), "port2": mm.ram(0x800DCECE, 0x22).hex(),
           "padmap": mm.r8(PADMAP, 4), "handler": mm.r16(0x800CE5D4, 2),
           "padtab": mm.padtab()}
    print(json.dumps(out))
    return out


def press(seat, names, n=6, after=10):
    mm.hold(names, port=seat) if seat > 1 else mm.hold(names)
    mm.wait(n)
    mm.hold("none", port=seat) if seat > 1 else mm.release(1)
    mm.wait(after)


def chars():
    """Character chosen by each player (stats byte W+0x1AE9 + 0x18*p see docs/GAME_INTERNALS.md)."""
    return [mm.r8(mm.W + 0x1AD4 + p * 0x18 + 0x15)[0] for p in range(4)]


def match(n, stage=0, name="mt"):
    plug(n)
    nav.to_player_setup()
    kinds = ["human"] * n + ["cpu"] * (4 - n)
    for row in range(4):
        nav.set_slot(row, kinds[row])
    got = nav.humans()
    print("humans", got, "padmap", mm.r8(PADMAP, 4))
    mm.shot(name + "_setup")
    nav.move_cursor(4)
    mm.press("cross", 6, after=90)
    # PLAYER ENTRY: every human moves his own cursor a different number of steps, then confirms
    print("entry scene", mm.scene())
    for seat in range(1, n + 1):
        for _ in range(seat - 1):
            press(seat, "down", 6, 24)
    mm.wait(20)
    mm.shot(name + "_entry")
    for step in range(8):
        if mm.scene()["step"] >= 6:
            break
        for seat in range(1, n + 1):
            press(seat, "cross", 6, 10)
        mm.wait(90)
        if step == 0:
            mm.shot(name + "_glove")
    mm.wait(30)
    m = nav.pick_stage(stage)
    mm.wait(200)
    mm.shot(name + "_match")
    print("match", m)
    return got


def isolate(n, name):
    dirs = ["right", "left", "up", "down"]
    ok = True
    shots = []
    for seat in range(1, n + 1):
        for d in (dirs[(seat - 1) % 4], dirs[(seat + 1) % 4]):
            a = mm.players()
            mm.hold(d, port=seat) if seat > 1 else mm.hold(d)
            mm.wait(40)
            mm.hold("none", port=seat) if seat > 1 else mm.release(1)
            mm.wait(20)
            b = mm.players()
            delta = [(b[i][0] - a[i][0], b[i][2] - a[i][2]) for i in range(4)]
            moved = [i + 1 for i in range(4) if abs(delta[i][0]) + abs(delta[i][1]) > 50]
            rec = {"pad": seat, "dir": d, "delta_xz": delta, "moved_players": moved,
                   "only_own": moved == [seat]}
            ok &= rec["only_own"]
            print(json.dumps(rec))
        s = "%s_p%d" % (name, seat)
        mm.shot(s); shots.append(s)
    print("ALL_ISOLATED", ok)
    print(mm.montage(name + "_sheet", shots, cols=4))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "status":
        status(); print(json.dumps(mm.call("pad_status")))
    elif a[0] == "match":
        match(int(a[1]), int(a[2]) if len(a) > 2 else 0, a[3] if len(a) > 3 else "mt%s" % a[1])
    elif a[0] == "isolate":
        isolate(int(a[1]), a[2])
