"""Run a policy against the live game: the observe -> decide -> act loop.

Assistance levels (recorded by the caller in completion/PROGRESS.md):
  A  pad input only (this loop with assist=None)
  B  pad input plus pokes to in-match state that only make winning easier;
     the game's own round / match / cup result code still runs
"""
import struct
import time

from . import ram
from .actions import Pad
from .observe import observe
from .policy import Policy


class Assist:
    """Level B helpers.  Each poke is counted so the run can be reported honestly."""

    def __init__(self, client, keep_my_hp=True, drain_foes=0, refill_psy=False):
        self.c = client
        self.keep_my_hp = keep_my_hp      # write my hearts back to maximum every tick
        self.drain_foes = drain_foes      # hearts removed from every opponent per second
        self.refill_psy = refill_psy
        self.pokes = 0
        self._acc = 0.0
        self._last_tl = None

    def apply(self, w):
        c = self.c
        me = w.me
        if self.keep_my_hp and 0 < me.hp < me.hp_max:
            c.w16(ram.STAT + 4, me.hp_max)
            self.pokes += 1
        if self.refill_psy and me.psy < me.psy_max:
            c.w16(ram.STAT + 0x0E, me.psy_max)
            self.pokes += 1
        if self.drain_foes and w.phase == 1:
            if self._last_tl is not None and self._last_tl > w.time_left:
                self._acc += (self._last_tl - w.time_left) * self.drain_foes / 30.0
            self._last_tl = w.time_left
            n = int(self._acc)
            if n > 0:
                self._acc -= n
                for p in w.players[1:]:
                    # leave the last heart to the game: a real hit must finish the player,
                    # so the knock-out and ranking code runs normally
                    if p.hp > 1:
                        c.w16(ram.STAT + p.index * ram.STAT_SIZE + 4, max(1, p.hp - n))
                        self.pokes += 1


def play_round(c, policy=None, assist=None, log=print, max_frames=20000, trace=None):
    """Play until the current round is over (phase leaves 1).  Returns a summary dict."""
    policy = policy or Policy()
    policy.reset()
    pad = Pad(c)
    start = c.frame()
    w = observe(c)
    # wait for the round to start
    while w.scene == 5 and w.phase != 1:
        if c.frame() - start > 3000:
            break
        c.wait(4)
        w = observe(c)
    hp0 = [p.hp for p in w.players]
    last_tick = None
    last_w = None
    hits = coins = ()
    while w.scene == 5 and w.phase == 1 and c.frame() - start < max_frames:
        if w.tick != last_tick:
            last_tick = w.tick
            if assist:
                assist.apply(w)
            pad.set(policy.decide(w))
            last_w = w
            if trace is not None:
                trace.append(w)
        else:
            time.sleep(0.001)
        w = observe(c)
    pad.release()
    c.release()
    if last_w is not None:
        hits, coins = last_w.hits, last_w.coins
    res = {"frames": c.frame() - start, "hp_start": hp0, "hp_end": [p.hp for p in w.players],
           "time_left": w.time_left, "scores": w.scores, "stats": dict(policy.stats),
           "pokes": assist.pokes if assist else 0, "hits": hits, "coins": coins}
    return res
