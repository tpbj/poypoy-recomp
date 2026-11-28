"""Command line for the bot.  The instance is chosen with PSX_DBG_PORT (default 4370).

  python3 -m bot status
  python3 -m bot steps STEP...        start cross:6 up+left:10 wait:120 shot:/path.png  p2/cross
  python3 -m bot lobby pos | goto X Z | zone NAME
  python3 -m bot objs                 live objects of a match
  python3 -m bot cup junior|senior|master [--assist] [--retries N --slot S]
  python3 -m bot round [--assist]     play the current round only
  python3 -m bot buy ID...            glove shop (ids 0..41)
  python3 -m bot tune ID...           tune-up shop (glove ID becomes ID+14)
  python3 -m bot shady                Shady Guy (one glove per lobby visit)
  python3 -m bot save                 lobby save terminal
"""
import json
import os
import sys
import tempfile

from . import card, ram
from .client import Client
from .cup import CupDriver
from .nav import Nav, ZONES
from .observe import observe
from .policy import Policy
from .runner import Assist, play_round

SHOTS = os.environ.get("PP_SHOTS", os.path.join(os.environ.get("POYPOY_SCRATCH") or os.path.join(tempfile.gettempdir(), "poypoy-test"), "shots"))


def steps(c, args):
    """drive.py-style step script; waits are guest frames."""
    for step in args:
        name, _, arg = step.partition(":")
        if name == "wait":
            c.wait(int(arg))
        elif name == "shot":
            p = arg if os.sep in arg else os.path.join(SHOTS, arg + ("" if arg.endswith(".png") else ".png"))
            print(c.shot(p), "frame", c.frame())
        else:
            port = 1
            if name.startswith("p2/"):
                port, name = 2, name[3:]
            c.press(name, int(arg) if arg else 6, 6, port=port)


def status(c):
    n = Nav(c)
    s = n.scene()
    print("frame %d  scene %d (%s) step %d sub-step %d" % (c.frame(), s[0], ram.SCENES.get(s[0], "?"), s[1], s[2]))
    p = card.decode_profile(c.read(ram.PROFILE, 0x18))
    print("profile: class %s  money $%d  gloves %d: %s" %
          (p["class"], p["money_shown"], len(p["glove_ids"]), ", ".join(p["gloves"])))
    if s[0] == 5:
        w = observe(c)
        print("match: phase %d  time %d  arena %d  cup %d stage %d  scores %s  hits %s" %
              (w.phase, w.time_left, w.stage, w.cup, w.cup_stage, w.scores, w.hits))
        for pl in w.players:
            print("  P%d hp %d/%d psy %d/%d state %d pos (%d, %d) yaw %d %s" %
                  (pl.index + 1, pl.hp, pl.hp_max, pl.psy, pl.psy_max, pl.state, pl.x, pl.z, pl.yaw,
                   "human" if pl.human else "cpu state %d" % pl.cpu_state))
    elif s[0] == 7:
        print("lobby: x %d z %d room %d zone %d" % n.lobby_pos())


def main(argv):
    if not argv:
        sys.exit(__doc__)
    cmd, args = argv[0], argv[1:]
    c = Client()
    n = Nav(c)
    if cmd == "status":
        status(c)
    elif cmd == "steps":
        steps(c, args)
    elif cmd == "lobby":
        if args[0] == "goto":
            print(n.lobby_goto(int(args[1]), int(args[2])))
        elif args[0] == "zone":
            if args[1] not in ZONES:
                sys.exit("zones: " + " ".join(ZONES))
            print(n.lobby_zone(args[1]))
        print("x %d z %d room %d zone %d" % n.lobby_pos(), "step", n.scene()[1])
    elif cmd == "objs":
        w = observe(c)
        for o in w.players + w.items:
            print("#%2d type %2d state %2d pos (%6d,%6d,%6d) yaw %4d weight %5d flags %04X held %08X" %
                  (o.index, o.type, o.state, o.x, o.y, o.z, o.yaw, o.weight, o.flags, o.held))
    elif cmd in ("cup", "round"):
        assist = "--assist" in args
        fac = (lambda stage, rnd: Assist(c, keep_my_hp=True, drain_foes=15)) if assist else None
        if cmd == "round":
            print(play_round(c, Policy(), fac(None, 0) if fac else None))
            return
        retries = int(args[args.index("--retries") + 1]) if "--retries" in args else 0
        slot = int(args[args.index("--slot") + 1]) if "--slot" in args else None
        d = CupDriver(c, assist_factory=fac)
        d.start_cup(args[0])
        r = d.run(retry_slot=slot, max_retries=retries)
        print(json.dumps({k: v for k, v in r.items() if k != "rounds"}))
    elif cmd == "buy":
        print(n.shop_buy([int(a) for a in args]))
    elif cmd == "tune":
        print(n.tuneup([int(a) for a in args]))
    elif cmd == "shady":
        print(n.shady_buy())
    elif cmd == "save":
        print(n.save_at_terminal())
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
