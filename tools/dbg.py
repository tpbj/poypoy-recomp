#!/usr/bin/env python3
"""Send one JSON command to the runtime's TCP debug server (PSX_DEBUG_SERVER=1).
Usage: tools/dbg.py <cmd> [key=value ...]   e.g. tools/dbg.py screenshot path=/tmp/a.png"""
import json, os, socket, sys
def call(cmd, tcp_port=int(os.environ.get("PSX_DBG_PORT", "4370")), **kw):
    # the TCP port is tcp_port so that a command argument named "port" (pad port) passes through
    s = socket.create_connection(("127.0.0.1", tcp_port), timeout=10)
    s.sendall((json.dumps({"id": 1, "cmd": cmd, **kw}) + "\n").encode())
    buf = b""
    while not buf.endswith(b"\n"):
        d = s.recv(65536)
        if not d: break
        buf += d
    s.close()
    return json.loads(buf)
if __name__ == "__main__":
    kw = {}
    for a in sys.argv[2:]:
        k, v = a.split("=", 1)
        try: v = int(v, 0)
        except ValueError: pass
        kw[k] = v
    print(json.dumps(call(sys.argv[1], **kw)))
