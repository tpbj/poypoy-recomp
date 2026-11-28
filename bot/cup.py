"""PoyPoy Cup driver: from the usher's desk through a whole cup and back to the lobby.

A cup is 6 stages (W+0x1C4D counts 0..5) of 3 rounds each.  After every stage the
game ranks the four players by score; if player 1 is not first the continue
screen (scene 10) appears.  The driver only presses buttons; which screens exist
and what ends them was learned by running (see completion/PROGRESS.md).
"""
import os
import struct

from . import ram
from .nav import Nav
from .observe import observe
from .policy import Policy
from .runner import play_round, Assist

CUPS = {"junior": 0, "senior": 1, "master": 2}


class CupDriver:
    def __init__(self, client, policy=None, assist_factory=None, log=print, shots=None):
        self.c = client
        self.nav = Nav(client, log)
        self.policy = policy or Policy()
        self.assist_factory = assist_factory      # callable(stage, round) -> Assist or None
        self.log = log
        self.shots = shots
        self.events = []
        self.rounds = []
        self.continues = 0
        self._shot_n = 0
        self.tap_every = 3           # Cross every N polls (6 frames each) on non-match screens

    def shot(self, name):
        if self.shots:
            self._shot_n += 1
            p = os.path.join(self.shots, "%03d-%s.png" % (self._shot_n, name))
            self.c.shot(p)
            return p

    def profile(self):
        d = self.c.read(ram.PROFILE, 0x18)
        money, cls = struct.unpack_from("<II", d, 0)
        return {"money": money, "class": cls & 3, "flags": cls >> 2,
                "gloves": struct.unpack_from("<6H", d, 6), "owned": d[0x14]}

    def start_cup(self, cup):
        """From lobby free walk: go to the usher, pick the cup, walk through the gate."""
        n, c = self.nav, self.c
        idx = CUPS[cup] if isinstance(cup, str) else cup
        n.lobby_to_usher_room()
        if not n.lobby_zone("usher"):
            raise RuntimeError("usher zone did not trigger at %r" % (n.lobby_pos(),))
        n.wait_scene(7, 10, timeout=600)
        for _ in range(200):                      # wait for the choice list
            if n.scene()[2] == 2:
                break
            c.wait(4)
        c.wait(10)
        n.dlg_select(idx)
        self.shot("usher-menu")
        c.press("cross", 4, 10)
        return idx

    def run(self, max_frames=600000, retry_slot=None, max_retries=0):
        """Drive from the usher's acceptance until the lobby (scene 7 free walk) is back.

        retry_slot: framework savestate slot.  When set, a savestate is taken at the first
        tick of every cup stage and a lost stage is replayed from it (up to max_retries
        times) instead of using the game's continue.  After that the continue screen is
        used (REMATCH) like a player would.  Every retry is recorded in self.stages."""
        c, n = self.c, self.nav
        start = c.frame()
        last = None
        rnd = 0
        tap = 0
        cur_stage = None
        self.stages = []
        while c.frame() - start < max_frames:
            s = n.scene()
            if s[:2] != last:
                w = observe(c, with_items=False)
                self.events.append((c.frame(), s, w.phase, w.cup, w.cup_stage, w.stage, w.scores))
                self.log("f%d scene %s phase %d cup %d stage#%d arena %d scores %s" %
                         (c.frame(), s, w.phase, w.cup, w.cup_stage, w.stage, w.scores))
                last = s[:2]
                tap = 0
            if s[0] == 7 and s[1] == 2:
                c.wait(30)
                if n.scene()[:2] == (7, 2):
                    return {"frames": c.frame() - start, "profile": self.profile(),
                            "continues": self.continues, "rounds": self.rounds, "stages": self.stages}
            elif s[0] == 5:
                w = observe(c, with_items=False)
                if w.phase == 1:
                    if cur_stage is None or cur_stage["stage"] != w.cup_stage or cur_stage.get("done"):
                        cur_stage = {"cup": w.cup, "stage": w.cup_stage, "arena": w.stage, "attempts": 1,
                                     "continues": 0, "level": "A", "f": c.frame()}
                        self.stages.append(cur_stage)
                        rnd = 0
                        if retry_slot is not None and sum(w.scores) == 0:
                            self.save_state(retry_slot)
                    rnd += 1
                    a = self.assist_factory(cur_stage, rnd) if self.assist_factory else None
                    if a is not None:
                        cur_stage["level"] = "B"
                    r = play_round(c, self.policy, a, self.log)
                    r.update(cup=w.cup, cup_stage=w.cup_stage, arena=w.stage, f=c.frame())
                    self.rounds.append(r)
                    cur_stage["pokes"] = cur_stage.get("pokes", 0) + r["pokes"]
                    self.log("  round %d: hp %s -> %s  t=%d  hits %s coins %s  %s pokes=%d" %
                             (rnd, r["hp_start"], r["hp_end"], r["time_left"], r["hits"], r["coins"],
                              r["stats"], r["pokes"]))
                    c.wait(120)
                    self.shot("round-end-c%d-s%d-r%d" % (w.cup, w.cup_stage, rnd))
                    if w.cup_stage == 6:
                        # King fight: one round, and a loss does NOT lead to the continue screen
                        # (the ending plays either way), so a retry has to be decided here.
                        cur_stage["king_won"] = r["hp_end"][0] > 0 and r["hp_end"][1] == 0
                        if (not cur_stage["king_won"] and retry_slot is not None
                                and cur_stage["attempts"] <= max_retries):
                            cur_stage["attempts"] += 1
                            self.log("  King fight lost %s: reload savestate, attempt %d" %
                                     (r["hp_end"], cur_stage["attempts"]))
                            self.load_state(retry_slot)
                            rnd = 0
                            last = None
                else:
                    tap += 1
                    if tap % self.tap_every == 0:
                        c.press("cross", 3, 3)
                    else:
                        c.wait(6)
            elif s[0] == 10:
                if cur_stage is not None:
                    cur_stage["scores_lost"] = observe(c, with_items=False).scores
                if retry_slot is not None and cur_stage and cur_stage["attempts"] <= max_retries:
                    cur_stage["attempts"] += 1
                    self.log("  stage lost %s: reload savestate, attempt %d" %
                             (cur_stage.get("scores_lost"), cur_stage["attempts"]))
                    self.load_state(retry_slot)
                    rnd = 0
                    last = None
                else:
                    if cur_stage is not None:
                        cur_stage["continues"] += 1
                    rnd = 0
                    self.handle_continue()
            else:
                if cur_stage is not None and s[0] in (11, 12, 13, 14) and not cur_stage.get("done"):
                    cur_stage["done"] = True
                    cur_stage["scores"] = observe(c, with_items=False).scores
                tap += 1
                if tap == 6:
                    self.shot("scene%d-%d" % (s[0], s[1]))
                if tap % self.tap_every == 0:
                    c.press("cross", 3, 3)
                else:
                    c.wait(6)
        raise TimeoutError("cup did not finish, scene %r" % (n.scene(),))

    def save_state(self, slot):
        import time
        g = self.c.call("savestate_status")["generation"]
        self.c.call("savestate", op="save", slot=slot)
        for _ in range(200):
            st = self.c.call("savestate_status")
            if st["generation"] != g:
                return bool(st["last_ok"])
            time.sleep(0.02)
        return False

    def load_state(self, slot):
        import time
        self.c.release()
        g = self.c.call("savestate_status")["generation"]
        self.c.call("savestate", op="load", slot=slot)
        for _ in range(300):
            st = self.c.call("savestate_status")
            if st["generation"] != g:
                time.sleep(0.2)
                return bool(st["last_ok"])
            time.sleep(0.02)
        return False

    def handle_continue(self):
        """Continue screen (scene 10): REMATCH is the default choice."""
        c, n = self.c, self.nav
        self.continues += 1
        n.wait_scene(10, 1, timeout=900)
        c.wait(30)
        self.shot("continue")
        self.log("  continue screen #%d: REMATCH" % self.continues)
        c.press("cross", 4, 20)
        for _ in range(300):
            if n.scene()[0] != 10:
                return
            c.wait(10)
            if n.scene()[1] == 1:
                c.press("cross", 4, 10)
