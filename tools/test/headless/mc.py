#!/usr/bin/env python3
"""Memory-card helpers and the save/load probe used for the card edge cases.

  mc.py info FILE.mcd                  directory listing + Poy Poy save checksum check
  mc.py corrupt IN OUT [offset]        flip one payload byte of the Poy Poy save (default +0x110)
  mc.py blank OUT                      unformatted card: 128 KiB of 0xFF (no "MC" header)
  mc.py full IN OUT                    mark every free directory entry as used by dummy files
  mc.py probe NAME                     on the running instance: PoyPoy Cup -> lobby terminal,
                                       try to save, screenshot every prompt (uses tools/lobby.py)
  mc.py loadprobe NAME                 Exhibition PLAYER SET UP -> Select (card), OK; Cup CHARACTER
                                       SELECT -> Select; screenshots and the Cup money value
Save format (docs/GAME_INTERNALS.md): file BASLUS-00486PoyPoy, 1 block; the 0x200-byte
record starts at block offset 0 (card offset 0x2000 for block 1): payload at +0x100, 8-bit sum of
bytes 0..0x1FE stored in byte 0x1FF."""
import os, subprocess, sys

SIZE = 131072


def xor(frame):
    x = 0
    for b in frame[:127]:
        x ^= b
    return x


def entries(d):
    out = []
    for i in range(1, 16):
        f = d[i * 128:(i + 1) * 128]
        out.append({"block": i, "state": f[0], "size": int.from_bytes(f[4:8], "little"),
                    "next": int.from_bytes(f[8:10], "little"), "name": f[10:31].split(b"\0")[0].decode("ascii", "replace"),
                    "xor_ok": xor(f) == f[127]})
    return out


def info(path):
    d = open(path, "rb").read()
    print(path, len(d), "header", d[:2], "hdr_xor_ok", xor(d[:128]) == d[127])
    for e in entries(d):
        if e["state"] != 0xA0 or e["name"]:
            print("  dir %2d state %02X size %6d next %04X name %-22s xor_ok %s" % (e["block"], e["state"], e["size"], e["next"], e["name"], e["xor_ok"]))
            if "PoyPoy" in e["name"]:
                off = e["block"] * 0x2000
                rec = d[off:off + 0x200]
                # the game's record may not start at the block start (PS1 saves have a 0x80.. header frame)
                for base in (0, 0x80, 0x100, 0x200):
                    r = d[off + base:off + base + 0x200]
                    print("    record@+%03X sum(0..1FE)&FF=%02X stored=%02X title=%r" % (base, sum(r[:0x1FF]) & 0xFF, r[0x1FF], r[:2]))
    return d


def find_save_block(d):
    for e in entries(d):
        if "PoyPoy" in e["name"] and e["state"] == 0x51:
            return e["block"]
    raise SystemExit("no Poy Poy save on this card")


def corrupt(src, dst, off=0x110):
    d = bytearray(open(src, "rb").read())
    b = find_save_block(d)
    pos = b * 0x2000 + off
    d[pos] ^= 0x01
    open(dst, "wb").write(d)
    print("flipped bit 0 of card offset 0x%X (block %d + 0x%X): %02X -> %02X" % (pos, b, off, d[pos] ^ 1, d[pos]))


def blank(dst):
    open(dst, "wb").write(b"\xff" * SIZE)


def full(src, dst):
    d = bytearray(open(src, "rb").read())
    n = 0
    for i in range(1, 16):
        f = bytearray(d[i * 128:(i + 1) * 128])
        if f[0] == 0xA0:
            f[:] = bytes(128)
            f[0] = 0x51
            f[4:8] = (0x2000).to_bytes(4, "little")
            f[8:10] = b"\xff\xff"
            name = ("BASLUS-99999FILL%02d" % i).encode()
            f[10:10 + len(name)] = name
            f[127] = xor(f)
            d[i * 128:(i + 1) * 128] = f
            blk = i * 0x2000
            d[blk:blk + 2] = b"SC"
            n += 1
    open(dst, "wb").write(d)
    print("filled %d free directory entries" % n)


def lobby(*args):
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
    return subprocess.run([sys.executable, os.path.join(root, "tools", "lobby.py"), *args],
                          capture_output=True, text=True, env=dict(os.environ, PSX_DBG_PORT=os.environ.get("PSX_DBG_PORT", "4375"))).stdout.strip()


def to_lobby(name):
    import mm, nav
    nav.mode_select(1)
    mm.wait(60); mm.shot(name + "_charsel")
    mm.press("cross", 6, after=120)
    for _ in range(40):
        if mm.scene()["scene"] not in (3,) and "state 2" in lobby("pos"):
            break
        mm.press("cross", 6, after=60)
    mm.shot(name + "_lobby")
    return mm.scene()


def probe(name):
    import mm
    print(to_lobby(name))
    print(lobby("zone", "terminal"))
    mm.wait(30); mm.shot(name + "_term0")
    shots = [name + "_term0"]
    for i, b in enumerate(["up", "cross", "cross", "cross", "cross"]):
        mm.press(b, 6, after=150)
        s = "%s_term%d_%s" % (name, i + 1, b)
        mm.shot(s); shots.append(s)
        print(b, mm.scene(), lobby("pos"))
    print(mm.montage(name + "_sheet", shots, cols=3))


def loadprobe(name):
    import mm, nav
    nav.to_player_setup()
    mm.shot(name + "_ps0")
    mm.press("select", 6, after=60); mm.shot(name + "_ps1_select")
    nav.move_cursor(4); mm.press("cross", 6, after=240); mm.shot(name + "_ps2_ok")
    print("after OK", mm.scene())
    mm.wait(240); mm.shot(name + "_ps3"); print(mm.scene())
    nav.soft_reset()
    nav.mode_select(1); mm.wait(60); mm.shot(name + "_cs0")
    mm.press("select", 6, after=240); mm.shot(name + "_cs1_select")
    mm.wait(200); mm.shot(name + "_cs2")
    print("cup record", [hex(x) for x in mm.r32(0x800DB060, 6)], "W record", mm.r32(mm.W + 0x1C6C, 2))
    print(mm.montage(name + "_sheet", [name + s for s in ("_ps0", "_ps1_select", "_ps2_ok", "_ps3", "_cs0", "_cs1_select", "_cs2")], cols=4))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "info": info(a[1])
    elif a[0] == "corrupt": corrupt(a[1], a[2], int(a[3], 0) if len(a) > 3 else 0x110)
    elif a[0] == "blank": blank(a[1])
    elif a[0] == "full": full(a[1], a[2])
    elif a[0] == "probe": probe(a[1])
    elif a[0] == "loadprobe": loadprobe(a[1])
