#!/usr/bin/env python3
"""Menu navigation helpers (Exhibition).  All waits in guest frames.
Scene ids (g+0x380): 1 title, 3 pre-match setup (step 1 mode select, 2 player set up,
4 player entry, 5 glove set up, 6 stage select), 5 match, 6 attract demo.
Stages are addressed by stage id (W+0x50), see STAGES."""
import sys
import mm, faketap as ft

HUMAN = mm.W + 0x1BF4  # +20*p +6 : -1 human, 0 CPU, 2 OFF (observed)


def humans():
    return [mm.s16(mm.r16(HUMAN + 20 * p + 6)[0]) for p in range(4)]


def node():
    return mm.r32(0x800DCCD8)[0]


def cursor():
    return mm.s32(mm.r32(node() + 0x58)[0])


def soft_reset():
    """Hold Select, then Start as well, until the scene becomes the title (about 120 frames)."""
    mm.hold("select"); mm.wait(10); mm.hold("select+start")
    for _ in range(40):
        mm.wait(15)
        if mm.scene()["scene"] == 1:
            break
    mm.release(); mm.wait(150)
    return mm.scene()["scene"] == 1


def to_title():
    """From anywhere: get to the title's PRESS START (attract demo: Start; else soft reset)."""
    for _ in range(40):
        s = mm.scene()
        if s["scene"] == 1 and s["step"] == 1:
            return True
        if s["scene"] == 6:
            mm.press("start", 6, after=60)
        elif s["scene"] in (0, 1):
            mm.wait(60)
        else:
            soft_reset()
    return False


def move_cursor(target, lo="up", hi="down"):
    for _ in range(12):
        c = cursor()
        if c == target:
            return True
        mm.press(hi if c < target else lo, 5, after=8)
    raise SystemExit("cursor stuck at %d (wanted %d) in %r" % (cursor(), target, mm.scene()))


def to_mode_select():
    s = mm.scene()
    if s["scene"] == 3 and s["step"] == 1:
        return True
    to_title()
    mm.wait(30)
    for _ in range(10):
        mm.press("start", 6, after=50)
        s = mm.scene()
        if s["scene"] == 3 and s["step"] == 1:
            mm.wait(30)
            return True
    raise SystemExit("mode select not reached: %r" % mm.scene())


def mode_select(item):
    """item: 0 Exhibition, 1 PoyPoy Cup, 2 Options."""
    to_mode_select()
    move_cursor(item)
    mm.press("cross", 6, after=70)


def to_player_setup():
    mode_select(0)
    for _ in range(20):
        s = mm.scene()
        if s["scene"] == 3 and s["step"] == 2:
            return
        mm.wait(15)
    raise SystemExit("player set up not reached: %r" % s)


def set_slot(row, kind):
    """Player row 0..3: 'human' (Left) / 'cpu' / 'off'."""
    move_cursor(row)
    for _ in range(4):
        h = humans()[row]
        # OFF is not a per-player flag: players with index >= W+0x39 (player count) are off
        cur = "off" if row >= mm.r8(mm.W + 0x39)[0] else ("human" if h == -1 else "cpu")
        if cur == kind:
            return True
        order = ["human", "cpu", "off"]
        mm.press("right" if order.index(kind) > order.index(cur) else "left", 5, after=8)
    return False


def setup(kinds):
    """kinds: list of 4 strings for 1P..4P; then OK."""
    for row in (0, 1, 2, 3):
        set_slot(row, kinds[row])
    got = humans()
    move_cursor(4)
    mm.press("cross", 6, after=60)
    return got


def confirm_all(nh, mode="tap", times=1):
    """Every human presses Cross (player entry / glove set up)."""
    for _ in range(times):
        mm.press("cross", 6, after=10)
        for p in range(1, nh):
            if mode == "tap":
                ft.tap_press(p - 1, "cross", 6, 10)
            else:
                mm.hold("cross", port=2); mm.wait(6); mm.hold("none", port=2); mm.wait(10)
        mm.wait(40)


STAGES = {0: "Practice", 6: "Iceberg", 5: "Desert", 4: "Robots", 3: "Park", 2: "Moai Land", 1: "Flat Land"}


def pick_stage(stage_id, wait_frames=560):
    """On STAGE SELECT the highlighted stage id is live in W+0x50 (list order 0,6,5,4,3,2,1):
    Down until it matches, then Cross, Cross."""
    for _ in range(9):
        if mm.r32(mm.W + 0x50)[0] == stage_id:
            break
        mm.press("down", 5, after=12)
    else:
        raise SystemExit("stage %d not reachable" % stage_id)
    mm.press("cross", 6, after=30)
    mm.press("cross", 6, after=30)
    for _ in range(200):
        s = mm.scene(); m = mm.match()
        if s["scene"] == 5 and m["phase"] == 1:
            return m
        mm.wait(20)
    return mm.match()


def quick_match(stage, kinds=("human", "cpu", "cpu", "cpu"), mode="tap"):
    to_player_setup()
    got = setup(list(kinds))
    nh = sum(1 for k in kinds if k == "human")
    for _ in range(6):                       # entry -> glove -> stage select
        mm.wait(90)                          # let the screen transition finish before re-checking
        if mm.scene()["step"] >= 6:
            break
        confirm_all(nh, mode)
    mm.wait(30)
    m = pick_stage(stage)
    if m["stage"] != stage:
        raise SystemExit("wrong stage: wanted id %d, got id %d" % (stage, m["stage"]))
    return m


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "match":
        kinds = a[2].split(",") if len(a) > 2 else ["human", "cpu", "cpu", "cpu"]
        print(quick_match(int(a[1]), kinds, a[3] if len(a) > 3 else "tap"))
    elif a[0] == "title":
        print(to_title(), mm.scene())
