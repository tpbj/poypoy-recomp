"""Connection to the runtime's TCP debug server (PSX_DEBUG_SERVER=1).

One persistent socket, one JSON object per line.  Everything else in the bot is
built on the few primitives here: frame counter, RAM read/write, pad override,
screenshot.  No game knowledge lives in this file.
"""
import json
import os
import socket
import struct
import time

BUTTON_BITS = {"select": 0, "l3": 1, "r3": 2, "start": 3, "up": 4, "right": 5, "down": 6,
               "left": 7, "l2": 8, "r2": 9, "l1": 10, "r1": 11, "triangle": 12,
               "circle": 13, "cross": 14, "square": 15}


def mask(names):
    """'cross+up' / ['cross','up'] / '' -> active-low 16-bit PS1 pad mask."""
    if isinstance(names, int):
        return names
    if isinstance(names, str):
        names = [n for n in names.split("+") if n and n != "none"]
    m = 0xFFFF
    for n in names:
        m &= ~(1 << BUTTON_BITS[n])
    return m


class Stalled(RuntimeError):
    """The guest frame counter stopped (runtime exited or hung)."""


class Client:
    def __init__(self, port=None, host="127.0.0.1"):
        self.port = int(port or os.environ.get("PSX_DBG_PORT", "4370"))
        self.host = host
        self.sock = None
        self._buf = b""
        self._id = 0

    # --- transport -------------------------------------------------------
    def _connect(self):
        self.sock = socket.create_connection((self.host, self.port), timeout=30)
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self._buf = b""

    def call(self, cmd, **kw):
        for attempt in (0, 1):
            try:
                if self.sock is None:
                    self._connect()
                self._id += 1
                self.sock.sendall((json.dumps({"id": self._id, "cmd": cmd, **kw}) + "\n").encode())
                while b"\n" not in self._buf:
                    d = self.sock.recv(1 << 20)
                    if not d:
                        raise ConnectionError("debug server closed the connection")
                    self._buf += d
                line, _, self._buf = self._buf.partition(b"\n")
                if not line.strip():          # a few commands end with an extra blank line
                    continue_reading = True
                    while continue_reading:
                        while b"\n" not in self._buf:
                            d = self.sock.recv(1 << 20)
                            if not d:
                                raise ConnectionError("debug server closed the connection")
                            self._buf += d
                        line, _, self._buf = self._buf.partition(b"\n")
                        continue_reading = not line.strip()
                return json.loads(line)
            except (OSError, ConnectionError):
                self.close()
                if attempt:
                    raise

    def close(self):
        if self.sock is not None:
            try:
                self.sock.close()
            except OSError:
                pass
        self.sock = None

    # --- time ------------------------------------------------------------
    def frame(self):
        return self.call("frame")["frame"]

    def wait(self, n):
        """Wait n guest frames (VBlanks).  Headless is unthrottled: never wait on wall time."""
        self.wait_until(self.frame() + n)

    def wait_until(self, target):
        t0 = time.time()
        last = -1
        while True:
            f = self.frame()
            if f >= target:
                return f
            if f != last:
                last, t0 = f, time.time()
            elif time.time() - t0 > 60:
                raise Stalled("frame counter stuck at %d" % f)
            time.sleep(0.002)

    # --- memory ----------------------------------------------------------
    def read(self, addr, n):
        return bytes.fromhex(self.call("read_ram", addr=addr, len=n)["hex"])

    def u8(self, addr):
        return self.read(addr, 1)[0]

    def u16(self, addr):
        return struct.unpack("<H", self.read(addr, 2))[0]

    def s16(self, addr):
        return struct.unpack("<h", self.read(addr, 2))[0]

    def u32(self, addr):
        return struct.unpack("<I", self.read(addr, 4))[0]

    def s32(self, addr):
        return struct.unpack("<i", self.read(addr, 4))[0]

    def write(self, addr, data):
        """RAM poke.  Every use by the bot is logged by the caller (assistance level B/C)."""
        return self.call("write_bulk", addr="0x%08X" % addr, hex=bytes(data).hex())

    def w16(self, addr, v):
        return self.write(addr, struct.pack("<H", v & 0xFFFF))

    def w32(self, addr, v):
        return self.write(addr, struct.pack("<I", v & 0xFFFFFFFF))

    # --- pad -------------------------------------------------------------
    def hold(self, names="", port=1):
        kw = {"port": port} if port != 1 else {}
        return self.call("set_input", buttons=mask(names), **kw)

    def release(self):
        return self.call("clear_input")

    def press(self, names, frames=6, after=6, port=1):
        self.hold(names, port)
        self.wait(frames)
        self.release()
        self.wait(after)

    # --- pictures --------------------------------------------------------
    def shot(self, path):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self.call("screenshot", path=os.path.abspath(path))
        return path
