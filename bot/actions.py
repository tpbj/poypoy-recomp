"""Actions: what a player (human pad or bot) can ask for on one guest frame.

An action is a set of button names.  `Pad` sends it to the runtime as the PS1
active-low pad word for one controller port; the game reads it exactly as it
would read a real controller, so nothing here bypasses game code.

Direction helpers convert a world heading into D-pad buttons.  The game turns
D-pad input by the camera yaw (0x800CE4CC), so `dpad_for` takes it as input.
"""
from .client import mask
from .observe import angle_diff

# D-pad button sets and the facing angle each produces with camera yaw 0
# (observed: up -> +z / facing 2048, right -> +x / 3072, down -> 0, left -> 1024).
DPAD8 = [
    (0, ("down",)), (512, ("down", "left")), (1024, ("left",)), (1536, ("up", "left")),
    (2048, ("up",)), (2560, ("up", "right")), (3072, ("right",)), (3584, ("down", "right")),
]

# Stock button meanings for a human player with layout B (the default; rows at W+0x00..0x30).
PICKUP = "cross"        # also duck when nothing is in reach
THROW = "cross"         # hold = charge (chr+0x50, max 24 ticks), release = throw
JUMP = "triangle"       # with empty hands (also circle / square)
SLAM = "square"         # while carrying
SUPLEX = "circle"       # while carrying: backward throw
SPECIAL = "r1"          # while carrying: glove special (also triangle)


def dpad_for(angle, cam_yaw=0):
    """D-pad buttons whose facing is closest to `angle` (0..4095, world)."""
    rel = (angle - cam_yaw) & 0xFFF
    best = min(DPAD8, key=lambda e: abs(angle_diff(e[0], rel)))
    return set(best[1])


def dpad_angle(buttons, cam_yaw=0):
    """World facing produced by a D-pad set, or None."""
    b = {x for x in buttons if x in ("up", "down", "left", "right")}
    for a, keys in DPAD8:
        if set(keys) == b:
            return (a + cam_yaw) & 0xFFF
    return None


class Pad:
    """One controller port.  `set(buttons)` only talks to the runtime when the word changes."""

    def __init__(self, client, port=1):
        self.c = client
        self.port = port
        self.last = None

    def set(self, buttons=()):
        m = mask(list(buttons))
        if m != self.last:
            kw = {"port": self.port} if self.port != 1 else {}
            self.c.call("set_input", buttons=m, **kw)
            self.last = m

    def release(self):
        self.set(())
