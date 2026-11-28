"""Menus and navigation: boot -> any mode, the Cup lobby, shops, save terminal.

Everything here is closed-loop on RAM (scene id, scene step, lobby position,
dialog message id), never on wall time.  Waits are guest frames.
"""
import struct

from . import ram

# Lobby zones.  (room, x, z, facing) from the tables the game copies out of
# 0x80010CB8 / 0x80010D08 (lobby, zone check 0x80052F28) and 0x80010D14 (usher
# room, 0x80053204).  A zone fires only while the player stands inside its circle
# and faces within +-512 (of 4096) of the zone angle.
# Facing: 0 down, 1024 left, 2048 up, 3072 right; +x right, +z up.
ZONES = {
    "shop": (1, -1550, -550, 2048),       # zone 0: glove shop, always open
    "tuneup": (1, 1100, -750, 3072),      # zone 1: needs class >= Senior
    "terminal": (1, 1350, -3350, 3072),   # zone 2: save terminal
    "shady": (1, -1200, -3350, 1536),     # zone 3: needs class >= Master
    "exit": (1, -2150, -2200, 1024),      # leaves to MODE SELECT
    "backdoor": (1, 200, 1950, 2048),     # to the usher room
    "usher": (2, -1260, 345, 1706),
}
ZONE_ID = {"shop": 0, "tuneup": 1, "terminal": 2, "shady": 3}
_FACE_KEYS = {0: "down", 1024: "left", 2048: "up", 3072: "right", 1536: "up+left", 1706: "up"}
_APPROACH = {0: (0, 150), 1024: (150, 0), 2048: (0, -150), 3072: (-150, 0),
             1536: (110, -110), 1706: (0, -420)}   # usher: come from below his desk

L_WALK, L_DIALOG, L_USHER_WALK, L_USHER_DIALOG = 2, 4, 8, 10


class Nav:
    def __init__(self, client, log=print):
        self.c = client
        self.log = log

    # --- scene state -------------------------------------------------------
    def scene(self):
        """(scene id, step, substep)"""
        d = struct.unpack("<6i", self.c.read(ram.SCENE, 0x18))
        return d[0], d[2], d[4]

    def wait_scene(self, scene=None, step=None, timeout=3000, poll=4, press=None, every=30):
        """Wait until the scene (and step) match.  Optionally tap `press` every `every` frames."""
        c = self.c
        end = c.frame() + timeout
        n = 0
        while True:
            s = self.scene()
            if (scene is None or s[0] == scene or (isinstance(scene, (tuple, list, set)) and s[0] in scene)) \
                    and (step is None or s[1] == step or (isinstance(step, (tuple, list, set)) and s[1] in step)):
                return s
            if c.frame() > end:
                raise TimeoutError("scene %r step %r not reached, at %r" % (scene, step, s))
            if press and n % max(1, every // poll) == 0:
                c.press(press, 4, 2)
            else:
                c.wait(poll)
            n += 1

    # --- boot / title ------------------------------------------------------
    def to_title(self):
        """From boot (FMV, logo) or the attract demo to the title screen ("PRESS START")."""
        c = self.c
        while c.frame() < 1300:
            c.wait(20)
        for _ in range(40):
            s = self.scene()
            if s[0] == 1 and s[1] == 1:
                return
            if s[0] == 6:          # attract demo: any button returns to the title
                c.press("start", 4, 30)
            else:
                c.wait(30)
        raise TimeoutError("title not reached: %r" % (self.scene(),))

    def to_mode_select(self):
        """Title -> MODE SELECT (scene 3 step 1: Exhibition / PoyPoy Cup / Options)."""
        c = self.c
        for _ in range(40):
            s = self.scene()
            if s[0] == 3 and s[1] == 1:
                c.wait(30)
                return
            if s[0] in (0, 1, 6):
                self.to_title()
                c.press("start", 6, 40)
            else:
                c.wait(30)
        raise TimeoutError("MODE SELECT not reached: %r" % (self.scene(),))

    def mode_cursor(self):
        """Cursor of the current scene-3 menu node ([W+0x1C48]+0x58): on MODE SELECT
        0 Exhibition, 1 PoyPoy Cup, 2 Options."""
        node = self.c.u32(ram.W + 0x1C48)
        return self.c.u8(node + 0x58) if 0x80000000 < node < 0x80200000 else -1

    def mode_select(self, index):
        c = self.c
        self.to_mode_select()
        for _ in range(8):
            cur = self.mode_cursor()
            if cur == index:
                break
            c.press("down" if (index - cur) % 3 == 1 else "up", 4, 12)
        c.press("cross", 6, 30)

    def cup_character_select(self):
        """MODE SELECT -> PoyPoy Cup -> CHARACTER SELECT (scene 3 step 8)."""
        self.mode_select(1)
        self.wait_scene(3, 8, timeout=900)
        self.c.wait(60)

    def cup_enter_lobby(self):
        """CHARACTER SELECT -> Cross -> lobby free walk."""
        self.c.press("cross", 6, 10)
        self.wait_scene(7, L_WALK, timeout=1500)
        self.c.wait(20)

    # --- lobby -------------------------------------------------------------
    def lobby_pos(self):
        o = self.c.read(ram.LOBBY_PLAYER, 0x80)
        x, z = struct.unpack_from("<i", o, 0x18)[0], struct.unpack_from("<i", o, 0x20)[0]
        room = struct.unpack_from("<h", o, 0x66)[0]
        zone = struct.unpack_from("<i", o, 0x74)[0]
        return x, z, room, zone

    def lobby_goto(self, tx, tz, tol=40, limit=1500):
        """Walk with the D-pad (24 units per frame) until within tol of (tx, tz).
        Moves along the longer axis first; when a wall blocks it, tries the other axis."""
        c = self.c
        end = c.frame() + limit
        last, blocked = None, None
        while c.frame() < end:
            if self.scene()[1] not in (L_WALK, L_USHER_WALK):
                c.release()
                return False
            x, z, _, _ = self.lobby_pos()
            dx, dz = tx - x, tz - z
            if abs(dx) <= tol and abs(dz) <= tol:
                c.release()
                c.wait(2)
                return True
            axis = "x" if abs(dx) > abs(dz) else "z"
            if last == (x, z, axis):          # no progress on this axis: wall
                blocked = axis
            if blocked == axis:
                axis = "z" if axis == "x" else "x"
                if abs(dx if axis == "x" else dz) <= tol:   # nothing to gain: give up
                    c.release()
                    return False
            last = (x, z, axis)
            if axis == "x":
                key, dist = ("right" if dx > 0 else "left"), abs(dx)
            else:
                key, dist = ("up" if dz > 0 else "down"), abs(dz)
            c.hold(key)
            c.wait(max(1, min(12, dist // 30)))
        c.release()
        return False

    def lobby_zone(self, name):
        """Walk to a zone and face it; returns True when its dialog (or door) triggered."""
        c = self.c
        room, x, z, face = ZONES[name]
        walk = L_WALK if room == 1 else L_USHER_WALK
        for attempt in range(4):
            off = _APPROACH[face]
            k = 1 + attempt * 0.5
            tx, tz = int(x + off[0] * k), int(z + off[1] * k)
            px, pz, proom, _ = self.lobby_pos()
            if room == 1 and proom == 1 and (abs(px - tx) > 300 or abs(pz - tz) > 300):
                # the counters block straight lines: use the free corridor around x = 200
                self.lobby_goto(200, pz)
                self.lobby_goto(200, tz)
            self.lobby_goto(tx, tz)
            c.hold(_FACE_KEYS[face])
            for _ in range(6):
                c.wait(3)
                step = self.scene()[1]
                if step != walk:
                    c.release()
                    want = {"exit": (13,), "backdoor": (6, 7, 8), "usher": (9, 10)}.get(name, (3, 4))
                    if step not in want:
                        self.log("lobby_zone(%s): wrong trigger, lobby step %d" % (name, step))
                        return False
                    return True
            c.release()
        return False

    def lobby_to_usher_room(self):
        if self.lobby_pos()[2] == 2:
            return
        self.lobby_goto(200, 1700)
        self.c.hold("up")
        self.wait_scene(7, L_USHER_WALK, timeout=900)
        self.c.release()
        self.c.wait(10)

    def msg(self):
        return self.c.u8(ram.DLG_MSG)

    def dlg_cursor(self):
        return self.c.u8(ram.DLG_CURSOR)

    def dlg_select(self, index, key_down="down", key_up="up"):
        """Move a lobby dialog cursor to `index` by feedback, without confirming."""
        c = self.c
        for _ in range(12):
            cur = self.dlg_cursor()
            if cur == index:
                return True
            c.press(key_down if cur < index else key_up, 3, 5)
        return False

    # --- lobby dialogs -------------------------------------------------------
    def substep(self):
        return self.c.s32(ram.SUBSTEP)

    def wait_substep(self, values, timeout=600, press=None):
        if isinstance(values, int):
            values = (values,)
        c = self.c
        end = c.frame() + timeout
        k = 0
        while c.frame() < end:
            v = self.substep()
            if v in values:
                return v
            k += 1
            if press and k % 6 == 0:
                c.press(press, 3, 3)
            else:
                c.wait(4)
        raise TimeoutError("dialog step %r not reached (at %d, msg 0x%X)" % (values, self.substep(), self.msg()))

    def leave_dialog(self):
        """Triangle (Cancel) until the lobby is back in free walk."""
        c = self.c
        for _ in range(60):
            if self.scene()[1] in (L_WALK, L_USHER_WALK):
                c.wait(10)
                return True
            c.press("triangle", 3, 12)
        return False

    def gloves_owned(self):
        rows = struct.unpack("<6H", self.c.read(ram.P_GLOVES, 12))
        return [r * 14 + b for r in range(6) for b in range(14) if rows[r] >> b & 1]

    def money(self):
        return self.c.u32(ram.P_MONEY)

    def _list_move(self, target, step_lr=7):
        """Move a shop list cursor (W+0x1CE4) to `target`: left/right jump 7, up/down 1."""
        c = self.c
        for _ in range(80):
            cur = self.dlg_cursor()
            if cur == target:
                return True
            d = target - cur
            if d >= step_lr:
                key = "right"
            elif d <= -step_lr:
                key = "left"
            else:
                key = "down" if d > 0 else "up"
            c.press(key, 3, 5)
            if self.dlg_cursor() == cur:      # edge of the list: fall back to single steps
                c.press("down" if d > 0 else "up", 3, 5)
        return self.dlg_cursor() == target

    def shop_buy(self, glove_ids):
        """Glove Shop (zone 0): buy the listed gloves (ids 0..41).  Returns the ids bought.
        Dialog steps (0x800CE63C): 1 window opens, 3 "Buy Glove / Exit", 7 list, 9 "Are you sure?"."""
        c = self.c
        if not self.lobby_zone("shop"):
            raise RuntimeError("shop zone did not trigger")
        self.wait_substep(3, press="cross")
        c.wait(10)
        self.dlg_select(0)
        c.press("cross", 3, 10)
        self.wait_substep(7)
        c.wait(20)
        bought = []
        for gid in glove_ids:
            if gid in self.gloves_owned():
                continue
            if not self._list_move(gid):
                self.log("shop: cursor did not reach %d" % gid)
                continue
            before = self.money()
            c.press("cross", 3, 10)
            try:
                self.wait_substep(9, timeout=120)
            except TimeoutError:
                self.log("shop: glove %d refused, message 0x%X" % (gid, self.msg()))
                continue
            c.wait(10)
            c.press("cross", 3, 10)           # "Yes" is the default
            self.wait_substep(7, timeout=300)
            c.wait(10)
            if gid in self.gloves_owned():
                bought.append(gid)
                self.log("shop: bought glove %d for %d, money %d" % (gid, before - self.money(), self.money()))
        self.leave_dialog()
        return bought

    def save_at_terminal(self):
        """Save terminal (zone 2).  "Do you want to save?" (dialog step 2, cursor 0 = Save)
        -> Cross -> "Now accessing" / "Now Saving" -> either "Data saved successfully."
        (0x36) or, when a save exists, the overwrite question (0x10, Yes is the default).
        Returns True when the game showed message 0x36."""
        c = self.c
        if not self.lobby_zone("terminal"):
            raise RuntimeError("terminal zone did not trigger")
        self.wait_scene(7, L_DIALOG, timeout=600)
        self.wait_substep(2, timeout=600)
        c.wait(30)
        self.dlg_select(0)
        c.press("cross", 3, 10)
        ok = False
        seen = []
        stable = 0
        for _ in range(600):
            if self.scene()[1] == L_WALK:
                break
            m = self.msg()
            if not seen or seen[-1] != m:
                seen.append(m)
                stable = 0
            stable += 1
            if m == 0x36:
                ok = True
                if stable > 8:
                    c.press("cross", 3, 10)
            elif m in (0x10, 0x11, 0x12) and stable > 10:
                self.dlg_select(0)
                c.press("cross", 3, 10)
                stable = 0
            elif m in (0x03, 0x06, 0x09, 0x0B, 0x13) and stable > 10:
                self.log("terminal: card problem, message 0x%02X" % m)
                break
            c.wait(4)
        self.log("terminal messages: %s" % " ".join("%02X" % m for m in seen))
        self.leave_dialog()
        return ok

    def tuneup(self, glove_ids):
        """Glove Tune-Up Shop (zone 1, class Senior or better).  Tuning glove N costs
        price[N+14] - price[N], REMOVES glove N and gives glove N+14 (the next tier).
        The list shows the owned gloves in id order; the cursor is an index into it."""
        c = self.c
        if not self.lobby_zone("tuneup"):
            raise RuntimeError("tune-up zone did not trigger (class Junior?)")
        self.wait_substep(3, press="cross")
        c.wait(10)
        self.dlg_select(0)
        c.press("cross", 3, 10)
        self.wait_substep(7)
        c.wait(20)
        done = []
        for gid in glove_ids:
            owned = self.gloves_owned()
            if gid not in owned or gid + 14 in owned:
                self.log("tune-up: skip %d (owned=%s, next owned=%s)" % (gid, gid in owned, gid + 14 in owned))
                continue
            if not self._list_move(owned.index(gid)):
                self.log("tune-up: cursor did not reach %d" % gid)
                continue
            before = self.money()
            c.press("cross", 3, 10)
            try:
                self.wait_substep(9, timeout=120)
            except TimeoutError:
                self.log("tune-up: glove %d refused, message 0x%X" % (gid, self.msg()))
                continue
            c.wait(10)
            c.press("cross", 3, 10)
            self.wait_substep(7, timeout=300)
            c.wait(10)
            if gid + 14 in self.gloves_owned():
                done.append(gid)
                self.log("tune-up: %d -> %d for %d, money %d" % (gid, gid + 14, before - self.money(), self.money()))
        self.leave_dialog()
        return done

    def shady_buy(self):
        """Shady Guy (zone 3, class Master or better, once per lobby visit): pays 5730 for
        the glove he picks.  Returns the glove id received, or None."""
        c = self.c
        before = set(self.gloves_owned())
        if not self.lobby_zone("shady"):
            return None
        self.wait_scene(7, L_DIALOG, timeout=600)
        self.wait_substep(2, timeout=600)
        c.wait(30)
        self.dlg_select(0)
        c.press("cross", 3, 10)
        for _ in range(100):
            if self.msg() in (0x2A, 0x27, 0x2B) or self.scene()[1] == L_WALK:
                break
            c.wait(4)
        m = self.msg()
        c.wait(40)
        for _ in range(60):
            if self.scene()[1] == L_WALK:
                break
            c.press("cross", 3, 12)
        new = set(self.gloves_owned()) - before
        self.log("shady guy: message 0x%02X, new glove %s, money %d" % (m, sorted(new), self.money()))
        return new.pop() if new else None

    def lobby_reenter(self):
        """Leave through the exit door to MODE SELECT and come straight back (same profile
        in RAM).  The Shady Guy sells one glove per lobby visit."""
        if not self.lobby_zone("exit"):
            raise RuntimeError("exit zone did not trigger")
        self.wait_scene(3, 1, timeout=900)
        self.c.wait(40)
        self.cup_character_select()
        self.cup_enter_lobby()
