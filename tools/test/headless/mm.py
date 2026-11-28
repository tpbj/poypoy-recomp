#!/usr/bin/env python3
"""Helpers for the headless tests (debug port from PSX_DBG_PORT, default 4374)."""
import json, os, socket, struct, sys, tempfile, time

PORT = int(os.environ.get("PSX_DBG_PORT", "4374"))
SCR = os.environ.get("MM_SHOTS", os.path.join(os.environ.get("POYPOY_SCRATCH") or os.path.join(tempfile.gettempdir(), "poypoy-test"), "shots"))
BITS = {"select": 0, "l3": 1, "r3": 2, "start": 3, "up": 4, "right": 5, "down": 6,
        "left": 7, "l2": 8, "r2": 9, "l1": 10, "r1": 11, "triangle": 12,
        "circle": 13, "cross": 14, "square": 15}
G = 0x800CE2AC          # system struct
W = 0x800DB090          # match struct
OBJ = 0x800DB164
PADTAB = 0x800CE530     # 20 bytes per slot (slot = port*4 + tap sub-port)
RAWPAD = (0x800DCEAC, 0x800DCECE)


def call(cmd, **kw):
    s = socket.create_connection(("127.0.0.1", PORT), timeout=30)
    s.sendall((json.dumps({"id": 1, "cmd": cmd, **kw}) + "\n").encode())
    buf = b""
    while not buf.endswith(b"\n"):
        d = s.recv(1 << 20)
        if not d:
            break
        buf += d
    s.close()
    return json.loads(buf)


def frame():
    return call("frame")["frame"]


def wait(n):
    target = frame() + n
    t0 = time.time()
    while frame() < target:
        if time.time() - t0 > 180:
            raise SystemExit("frame counter stalled")
        time.sleep(0.004)


def wait_until(f):
    while frame() < f:
        time.sleep(0.01)


def mask(names):
    m = 0xFFFF
    if names in ("", "none"):
        return m
    for b in names.split("+"):
        m &= ~(1 << BITS[b])
    return m


def hold(names, port=1):
    kw = {"port": port} if port != 1 else {}
    return call("set_input", buttons="0x%04X" % mask(names), **kw)


def release(port=0):
    return call("clear_input", **({"port": port} if port else {}))


def press(names, n=6, port=1, after=8):
    hold(names, port)
    wait(n)
    release(port)
    wait(after)


def shot(name):
    os.makedirs(SCR, exist_ok=True)
    p = os.path.join(SCR, name + ".png")
    call("screenshot", path=p)
    return p


def ram(addr, n):
    r = call("read_ram", addr=addr, len=n)
    for k in ("hex", "data", "bytes"):
        if k in r:
            return bytes.fromhex(r[k])
    raise SystemExit("read_ram: %r" % (str(r)[:300],))


def r32(a, c=1): return list(struct.unpack("<%dI" % c, ram(a, 4 * c)))
def r16(a, c=1): return list(struct.unpack("<%dH" % c, ram(a, 2 * c)))
def r8(a, c=1): return list(ram(a, c))
def s32(v): return v - (1 << 32) if v & 0x80000000 else v
def s16(v): return v - (1 << 16) if v & 0x8000 else v


def wb(addr, data):
    return call("write_bulk", addr="0x%08X" % addr, hex=bytes(data).hex())


def w8(a, v): return wb(a, bytes([v & 0xFF]))
def w16(a, v): return wb(a, struct.pack("<H", v & 0xFFFF))
def w32(a, v): return wb(a, struct.pack("<I", v & 0xFFFFFFFF))


def scene():
    g = r32(G + 0x380, 6)
    return {"scene": g[0], "step": g[2], "sub": g[4]}


def match():
    ph, st = r16(W + 0x3C)[0], r16(W + 0x40)[0]
    return {"phase": ph, "step": st, "timer": s32(r32(W + 0x48)[0]), "stage": r32(W + 0x50)[0],
            "nplayers": r8(W + 0x39)[0], "mode": r8(W + 0x1C4C)[0],
            "padmap": r8(W + 0x1C44, 4), "score": r16(W + 0x1C60, 4),
            "hearts": [s16(r16(W + 0x1AD4 + p * 0x18 + 4)[0]) for p in range(4)],
            "human": [s16(r16(W + 0x1BF4 + p * 20 + 6)[0]) for p in range(4)]}


def players():
    d = ram(OBJ, 0x80 * 4)
    out = []
    for n in range(4):
        w = struct.unpack_from("<32I", d, n * 0x80)
        out.append((s32(w[6]), s32(w[7]), s32(w[8])))
    return out


def padtab(slots=range(8)):
    d = ram(PADTAB, 20 * 8)
    return {s: struct.unpack_from("<I", d, 20 * s)[0] & 0xFFFF for s in slots}


def rawpad():
    return [ram(a, 0x22).hex() for a in RAWPAD]


def montage(out, names, cols=3):
    from PIL import Image
    ims = [Image.open(os.path.join(SCR, n + ".png")).convert("RGB") for n in names]
    w = max(i.size[0] for i in ims); h = max(i.size[1] for i in ims)
    rows = (len(ims) + cols - 1) // cols
    m = Image.new("RGB", (w * cols, h * rows))
    for k, i in enumerate(ims):
        m.paste(i.resize((w, h)), ((k % cols) * w, (k // cols) * h))
    p = os.path.join(SCR, out + ".png")
    m.save(p)
    return p


def route(steps):
    """drive.py-style steps; pN/btn:frames presses on port N; shot:name; wait:N"""
    shots = []
    for step in steps:
        name, _, arg = step.partition(":")
        if name == "wait":
            wait(int(arg))
        elif name == "until":
            wait_until(int(arg))
        elif name == "shot":
            shot(arg); shots.append(arg)
        elif name == "hold":
            hold(arg)
        elif name == "release":
            release()
        else:
            port = 1
            if name[:1] == "p" and name[2:3] == "/":
                port, name = int(name[1]), name[3:]
            press(name, int(arg) if arg else 6, port)
    if len(shots) > 1:
        print(montage("m_" + shots[0], shots, cols=min(4, len(shots))))
    elif shots:
        print(os.path.join(SCR, shots[0] + ".png"))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "route":
        route(a[1:])
    elif a[0] == "state":
        print(frame(), scene(), match()); print(players()); print(padtab())
    elif a[0] == "r32":
        ws = r32(int(a[1], 0), int(a[2], 0) if len(a) > 2 else 8)
        print(" ".join("%08X" % w for w in ws))
    elif a[0] == "r8":
        print(ram(int(a[1], 0), int(a[2], 0) if len(a) > 2 else 16).hex())
    else:
        kw = {}
        for x in a[1:]:
            k, v = x.split("=", 1)
            try: v = int(v, 0)
            except ValueError: pass
            kw[k] = v
        print(json.dumps(call(a[0], **kw)))
