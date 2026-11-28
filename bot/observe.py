"""Observation: one consistent picture of a match read from RAM.

`observe(client)` returns a `World` with the players, the items / hazards, the
match phase and the HUD values.  Two bulk reads per call (the match struct W and
the actor pool), so it is cheap enough to call every game tick (2 video frames).

Coordinates are the game's own: +x right, +z "up" (away from the default
camera), y negative = above ground.  Angles are 0..4095; an object facing angle
`a` looks along (-sin a, -cos a), i.e. 0 = -z (down), 1024 = -x (left),
2048 = +z (up), 3072 = +x (right).
"""
import math
import struct
from dataclasses import dataclass, field

from . import ram

# player action states (table 0x80078FE8, index chr+0x42)
ST_FREE, ST_GRAB, ST_LIFT, ST_CARRY, ST_CHARGE, ST_THROW = 0, 1, 2, 3, 4, 5
ST_KNOCKBACK, ST_DUCK, ST_GRABBED, ST_CARRIED = 6, 7, 8, 9
ST_DROPPED, ST_THROWN, ST_SUPLEX_P, ST_BREAKFREE, ST_JUMP = 10, 11, 12, 13, 14
ST_GLOVE_FIRST = 25

# item states (generic table 0x8007926C)
IT_REST, IT_CARRIED, IT_THROWN, IT_DROPPED, IT_DELIVERED, IT_SLIDE, IT_EXPLODE = 0, 1, 2, 3, 4, 5, 6


def angle_to(dx, dz):
    """Facing angle (0..4095) that looks along (dx, dz)."""
    return int(round(math.atan2(-dx, -dz) * 2048 / math.pi)) & 0xFFF


def angle_diff(a, b):
    """Signed smallest difference a-b in -2048..2047."""
    return ((a - b + 2048) & 0xFFF) - 2048


@dataclass
class Obj:
    index: int
    addr: int
    x: int
    y: int
    z: int
    yaw: int
    anim: int
    parent: int           # object address of the carrier while carried, else 0
    held: int             # players: carried object address; items: carrier address
    extent: tuple         # collision extents (obj+0x64..0x6A)
    owner: int            # obj+0x6D thrower index + 1 of a flying item
    chr: int              # actor address (0 = slot empty)
    type: int = 0         # chr+0x0C item type
    flags: int = 0        # chr+0x0E
    flags_b: int = 0      # chr+0x4A
    state: int = 0        # chr+0x42
    phase: int = 0        # chr+0x44
    timer: int = 0        # chr+0x50 (throw charge in state 4)
    vx: float = 0.0       # chr+0x24.. velocity per game tick (units)
    vy: float = 0.0
    vz: float = 0.0
    weight: int = 0       # 0x800DCBB4 + 4*index
    kind: int = 0         # chr+0x64: pickup kind for type 7 (0/4 heal, 1/2 status, 3 PSY, 5 coin)

    def dist(self, o):
        return math.hypot(o.x - self.x, o.z - self.z)

    def bearing(self, o):
        return angle_to(o.x - self.x, o.z - self.z)


@dataclass
class Player(Obj):
    hp: int = 0
    hp_max: int = 0
    speed: int = 0
    strength: int = 0
    psy: int = 0
    psy_max: int = 0
    status_timer: int = 0
    char: int = 0
    glove_type: int = 0    # player state the glove special triggers (25..42)
    glove_level: int = 0
    human: bool = False
    cpu_state: int = -1

    @property
    def alive(self):
        return self.hp > 0 and self.chr != 0

    @property
    def carrying(self):
        return self.held != 0 and self.state in (ST_CARRY, ST_CHARGE, ST_LIFT)


@dataclass
class World:
    frame: int
    tick: int
    scene: int
    step: int
    phase: int            # W+0x3C: 0 intro / between rounds, 1 playing, 2 round over
    time_left: int        # ticks, 30 per second
    stage: int
    stage_flags: int
    cam_yaw: int
    n_players: int
    players: list = field(default_factory=list)
    items: list = field(default_factory=list)
    scores: tuple = ()
    cup: int = 0
    cup_stage: int = 0
    winner: int = 0
    mode: int = 0
    btn_rows: tuple = ()
    hits: tuple = ()      # W+0x1C58[p]: hits landed this round (1 point each)
    coins: tuple = ()     # W+0x1C5C[p]: coins picked up this round (2 points each)
    order: tuple = ()     # W+0x1C50[p]: knock-out order bonus (-1 while still in)
    continued: bool = False   # W+0x38 bit 7: a continue was used in this cup

    @property
    def me(self):
        return self.players[0]

    def opponents(self, alive=True):
        return [p for p in self.players[1:] if (p.alive or not alive)]

    def obj_at(self, addr):
        if addr < ram.OBJ:
            return None
        i = (addr - ram.OBJ) // ram.OBJ_SIZE
        if i < len(self.players):
            return self.players[i]
        for it in self.items:
            if it.index == i:
                return it
        return None


_W_LEN = 0x1D00
_G_OFF = ram.SCENE - 0x800CE4A8          # read the camera record and scene words together


def _s32(b, o):
    return struct.unpack_from("<i", b, o)[0]


def _u32(b, o):
    return struct.unpack_from("<I", b, o)[0]


def _s16(b, o):
    return struct.unpack_from("<h", b, o)[0]


def _u16(b, o):
    return struct.unpack_from("<H", b, o)[0]


def observe(c, with_items=True):
    g = c.read(0x800CE4A8, 0x1A0)
    w = c.read(ram.W, _W_LEN)
    frame = c.frame()
    scene, step = _s32(g, ram.SCENE - 0x800CE4A8), _s32(g, ram.STEP - 0x800CE4A8)
    n = w[0x39]
    world = World(frame=frame, tick=_u32(g, ram.TICK - 0x800CE4A8), scene=scene, step=step,
                  phase=_u16(w, 0x3C), time_left=_s32(w, 0x48), stage=_s32(w, 0x50),
                  stage_flags=_u32(w, 0x54), cam_yaw=_s32(g, 0x24) & 0xFFF, n_players=n,
                  scores=struct.unpack_from("<4H", w, 0x1C60), cup=w[0x1C4C], cup_stage=w[0x1C4D],
                  winner=w[0x1CD5], mode=w[0x1C4C],
                  btn_rows=tuple(struct.unpack_from("<4H", w, r * 8) for r in range(7)),
                  hits=tuple(w[0x1C58:0x1C5C]), coins=tuple(w[0x1C5C:0x1C60]),
                  order=struct.unpack_from("<4b", w, 0x1C50), continued=bool(w[0x38] & 0x80))
    count = (4 + ram.N_ITEMS) if with_items else 4
    recs = []
    lo, hi = None, None
    for i in range(count):
        o = (ram.OBJ - ram.W) + i * ram.OBJ_SIZE
        ch = _u32(w, o + 0x54)
        if 0x80000000 <= ch < 0x80200000 - 0x70:
            lo = ch if lo is None else min(lo, ch)
            hi = ch if hi is None else max(hi, ch)
        else:
            ch = 0
        recs.append((i, o, ch))
    pool = b""
    if lo is not None:
        if hi - lo > 0x20000:              # stray pointer: fall back to per-actor reads
            pool = None
        else:
            pool = c.read(lo, hi - lo + 0x70)
    for i, o, ch in recs:
        if i >= 4 and not ch:
            continue
        base = dict(index=i, addr=ram.OBJ + i * ram.OBJ_SIZE, x=_s32(w, o + 0x18), y=_s32(w, o + 0x1C),
                    z=_s32(w, o + 0x20), yaw=_u16(w, o + 0x5A) & 0xFFF, anim=w[o + 0x61],
                    parent=_u32(w, o + 0x48), held=_u32(w, o + 0x78),
                    extent=struct.unpack_from("<4h", w, o + 0x64), owner=w[o + 0x6D], chr=ch,
                    weight=_s16(w, (ram.WEIGHT - ram.W) + 4 * i))
        if ch:
            a = pool[ch - lo:ch - lo + 0x70] if pool is not None else c.read(ch, 0x70)
            base.update(type=_s16(a, 0x0C), flags=_u16(a, 0x0E), flags_b=_u16(a, 0x4A),
                        state=_s16(a, 0x42), phase=_s16(a, 0x44), timer=_s16(a, 0x50),
                        vx=_s32(a, 0x24) / 65536.0, vy=_s32(a, 0x28) / 65536.0, vz=_s32(a, 0x2C) / 65536.0,
                        kind=_s32(a, 0x64))
        if i < 4:
            s = (ram.STAT - ram.W) + i * ram.STAT_SIZE
            k = (ram.CTL - ram.W) + i * 0x14
            world.players.append(Player(
                **base, hp=_s16(w, s + 4), hp_max=_s16(w, s + 2), speed=_s16(w, s + 8),
                strength=_s16(w, s + 0x0A), psy=_s16(w, s + 0x0E), psy_max=_s16(w, s + 0x0C),
                status_timer=w[s + 0x14], char=struct.unpack_from("<b", w, s + 0x15)[0],
                glove_type=w[s + 0x16], glove_level=w[s + 0x17],
                human=_s16(w, k + 6) == -1, cpu_state=_s16(w, k + 6)))
        else:
            world.items.append(Obj(**base))
    world.players = world.players[:max(n, 1)] if n else world.players
    return world
