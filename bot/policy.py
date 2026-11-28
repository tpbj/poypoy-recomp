"""Match policy: decide the pad buttons for one player from a World observation.

`Policy.decide(world, me_index)` returns a set of button names for this game
tick.  It only uses what a player could know (positions, who carries what,
hearts, PSY gauge) and only acts through the pad, so the same object can drive
player 1 from outside (this bot) or be ported into an in-game computer player.

Behaviour, in priority order:
  1. held by an opponent  -> mash to break free
  2. carrying an item     -> turn to the best target, glove special if the PSY
                             gauge allows, else slam (very close) or a throw
                             charged for the distance
  3. something is flying at me / an armed opponent is close -> sidestep
  4. otherwise            -> fetch the best liftable item; with none, keep away
"""
import math

from . import observe as ob
from .actions import dpad_for

LIFT_TYPES = (1, 2, 3, 4)     # rocks (1, 2) and bombs (3, 4): the generic throwables
GRAVITY = 28.0                # per tick^2 (Item_FlyStep)
RELEASE_HEIGHT = 957.0


def charge_for(dist, slow_class=False, drop=650.0):
    """Throw charge (ticks of holding, 0..24) that lands an item `dist` away.
    From Item_Launch 0x800387A8: horizontal speed 288 (256 for items with flag 8),
    vy = 64 - k*224/22 (or -(32 + k*256/22)), k = max(charge-2, 0)."""
    speed = 256.0 if slow_class else 288.0
    t = max(dist / speed, 1.0)
    vy0 = (drop - 0.5 * GRAVITY * t * t) / t
    if slow_class:
        k = (-vy0 - 32.0) * 22.0 / 256.0
    else:
        k = (64.0 - vy0) * 22.0 / 224.0
    if k <= 0:
        return 0
    return int(min(24, round(k + 2)))


class Policy:
    def __init__(self, use_special=True, close_attacks=True, slam_range=820, throw_range=2600,
                 special_min=0.25, log=None):
        self.use_special = use_special
        self.close_attacks = close_attacks    # slam / suplex inside slam_range
        self.slam_range = slam_range
        self.throw_range = throw_range        # lined-up throws are started inside this distance
        self.special_min = special_min        # fraction of the PSY gauge needed to try the special
        self.log = log or (lambda *a: None)
        self.reset()

    def reset(self):
        self.n = 0                 # decisions made
        self.carry_ticks = 0
        self.released = False      # pickup button released since the grab
        self.special_block = 0     # ticks during which the special is not tried
        self.special_tries = 0
        self.target_item = None
        self.item_ticks = 0
        self.last_pos = None
        self.stuck = 0
        self.unstick = 0
        self.unstick_dir = 0
        self.bad_items = {}        # item index -> tick until which it is ignored
        self.stats = {"throws": 0, "specials": 0, "slams": 0, "pickups": 0}

    # --- helpers -----------------------------------------------------------
    def _targets(self, w, me):
        out = []
        for p in w.players:
            if p.index == me.index or not p.alive:
                continue
            out.append(p)
        return out

    def _pick_target(self, w, me):
        best, score = None, None
        for p in self._targets(w, me):
            d = me.dist(p)
            mis = abs(ob.angle_diff(me.bearing(p), me.yaw))
            s = d + mis * 2.0
            if p.state in (ob.ST_KNOCKBACK, ob.ST_THROWN, ob.ST_DROPPED) or p.flags & 2:
                s += 2500          # cannot be hit right now
            if score is None or s < score:
                best, score = p, s
        return best

    def _threat_vector(self, w, me):
        """Unit vector pointing from the most urgent threat to me, or None."""
        best = None
        for it in w.items:
            if it.state != ob.IT_THROWN and it.state < 7:
                continue
            if it.owner == me.index + 1:
                continue
            dx, dz = me.x - it.x, me.z - it.z
            d = math.hypot(dx, dz)
            v = math.hypot(it.vx, it.vz)
            if d > 3000 or v < 20:
                continue
            closing = (dx * it.vx + dz * it.vz) / (d * v + 1e-6)
            if closing > 0.8:
                # perpendicular to the flight line, on the side I am already on
                px, pz = -it.vz / v, it.vx / v
                side = px * dx + pz * dz
                if side < 0:
                    px, pz = -px, -pz
                urgency = 3000 - d
                if best is None or urgency > best[0]:
                    best = (urgency, px, pz)
        for p in self._targets(w, me):
            d = me.dist(p)
            if p.state in (ob.ST_CARRY, ob.ST_CHARGE, ob.ST_THROW) and d < 2600:
                aim = abs(ob.angle_diff(p.bearing(me), p.yaw))
                if aim < 500:
                    dx, dz = me.x - p.x, me.z - p.z
                    a = p.yaw * math.pi / 2048
                    fx, fz = -math.sin(a), -math.cos(a)
                    px, pz = -fz, fx
                    if px * dx + pz * dz < 0:
                        px, pz = -px, -pz
                    urgency = 2600 - d + (500 - aim)
                    if best is None or urgency > best[0]:
                        best = (urgency, px, pz)
            elif p.state == ob.ST_FREE and d < 650 and not me.carrying:
                # an empty-handed opponent this close can grab me
                dx, dz = me.x - p.x, me.z - p.z
                urgency = 900 - d
                if best is None or urgency > best[0]:
                    best = (urgency, dx / (d + 1e-6), dz / (d + 1e-6))
        return best

    def _pick_coin(self, w, me):
        """Nearest worthwhile pickup (type 7): coins score 2 points, hearts heal, PSY refills."""
        best, bd = None, 1800
        for it in w.items:
            if it.type != 7 or it.parent or abs(it.y) > 400:
                continue
            if it.kind in (1, 2):              # status pickups: not wanted
                continue
            if it.kind in (0, 4) and me.hp >= me.hp_max:
                continue
            d = me.dist(it)
            if d < bd:
                best, bd = it, d
        return best

    def _pick_item(self, w, me):
        best, score = None, None
        foes = self._targets(w, me)
        for it in w.items:
            if it.type not in LIFT_TYPES or it.state != ob.IT_REST or it.parent or it.held:
                continue
            if self.bad_items.get(it.index, 0) > self.n:
                continue
            if it.weight > me.strength + 600:
                continue
            if abs(it.y) > 1200:
                continue
            d = me.dist(it)
            s = d
            if it.weight > me.strength:
                s += 1500
            near = min([p.dist(it) for p in foes] or [9999])
            if near < d:
                s += 1200          # somebody else gets there first
            if score is None or s < score:
                best, score = it, s
        return best

    # --- main --------------------------------------------------------------
    def decide(self, w, me_index=0):
        self.n += 1
        me = w.players[me_index]
        cam = w.cam_yaw
        b = set()
        if w.phase != 1 or not me.alive:
            return b
        st = me.state

        if st in (ob.ST_GRABBED, ob.ST_CARRIED):
            return {"cross", "left"} if self.n & 1 else {"square", "right", "triangle"}

        if st != ob.ST_CARRY and st != ob.ST_CHARGE:
            self.carry_ticks = 0
            self.released = False

        if st == ob.ST_CARRY or st == ob.ST_CHARGE:
            self.carry_ticks += 1
            t = self._pick_target(w, me)
            if t is None:
                return b
            d = me.dist(t)
            bearing = me.bearing(t)
            diff = ob.angle_diff(bearing, me.yaw)
            tol = max(90, min(260, int(math.degrees(math.atan2(380, max(d, 1))) * 4096 / 360)))
            item = w.obj_at(me.held)
            slow = bool(item and item.flags & 8)
            if st == ob.ST_CARRY:
                if not self.released:
                    self.released = True       # one tick with the pickup button up
                    return b
                b |= dpad_for(bearing, cam)
                aligned = abs(diff) <= tol
                if self.special_block > 0:
                    self.special_block -= 1
                # 1. glove special: homing / area attacks do not need careful aim
                if (self.use_special and self.special_block == 0 and d < 5000 and abs(diff) < 500
                        and me.psy >= me.psy_max * self.special_min):
                    self.special_tries += 1
                    if self.special_tries > 6:            # the game refused: gauge too low
                        self.special_block, self.special_tries = 150, 0
                    else:
                        return {"r1"} if self.n & 1 else set()
                # 2. close range: slam in front, suplex behind (what the CPU players do)
                if self.close_attacks and d < self.slam_range:
                    if abs(diff) < 560:
                        self.stats["slams"] += 1
                        return {"square"} if self.n & 1 else set()
                    if abs(diff) > 1500:
                        self.stats["suplex"] = self.stats.get("suplex", 0) + 1
                        return {"circle"} if self.n & 1 else set()
                    return b                   # keep turning
                # 3. ranged throw when lined up
                if (aligned and d < self.throw_range) or self.carry_ticks > 150:
                    b.add("cross")
                return b
            # charging
            need = charge_for(d, slow)
            b |= dpad_for(bearing, cam)
            if me.timer >= need and (abs(diff) <= tol or me.timer >= need + 10):
                self.stats["throws"] += 1
                return set()                   # release = throw
            b.add("cross")
            return b

        if st >= ob.ST_GLOVE_FIRST:
            if self.special_tries:
                self.stats["specials"] += 1
            self.special_tries = 0
            return b
        if st in (ob.ST_GRAB, ob.ST_LIFT):
            # keep effort on the lift (heavy items need the button held / mashed)
            return {"cross"} if self.n % 4 else set()
        if st not in (ob.ST_FREE, ob.ST_DUCK, ob.ST_JUMP):
            return b

        # --- free hands ----------------------------------------------------
        if self.last_pos is not None and abs(me.x - self.last_pos[0]) + abs(me.z - self.last_pos[1]) < 8:
            self.stuck += 1
        else:
            self.stuck = 0
        self.last_pos = (me.x, me.z)

        threat = self._threat_vector(w, me)
        if threat and threat[0] > 600:
            ang = ob.angle_to(threat[1], threat[2])
            return dpad_for(ang, cam)

        if self.unstick > 0:
            self.unstick -= 1
            return dpad_for(self.unstick_dir, cam)

        coin = self._pick_coin(w, me)
        if coin is not None:
            return dpad_for(me.bearing(coin), cam)

        it = self._pick_item(w, me)
        if it is None:
            foes = self._targets(w, me)
            if foes:
                near = min(foes, key=me.dist)
                if me.dist(near) < 2500:
                    return dpad_for(ob.angle_to(me.x - near.x, me.z - near.z), cam)
            return b
        if self.target_item != it.index:
            self.target_item, self.item_ticks = it.index, 0
        self.item_ticks += 1
        if self.item_ticks > 240:
            self.bad_items[it.index] = self.n + 400
        d = me.dist(it)
        bearing = me.bearing(it)
        diff = ob.angle_diff(bearing, me.yaw)
        reach = me.extent[2] + it.extent[2] + 110
        if self.stuck > 12 and d > reach:
            # blocked by scenery: walk around it for a moment
            self.unstick = 14
            self.unstick_dir = (bearing + (1024 if (self.n // 50) & 1 else -1024)) & 0xFFF
            self.stuck = 0
            return dpad_for(self.unstick_dir, cam)
        b |= dpad_for(bearing, cam)
        if d < reach and abs(diff) < 420:
            if self.n & 1:
                b.add("cross")
                self.stats["pickups"] += 1
        return b
