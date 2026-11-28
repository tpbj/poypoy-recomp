#!/usr/bin/env python3
"""Fake SCPH-1070 multitap on console port 2 at the PsyQ pad-buffer level.

Why: this build is compiled with PSX_MAX_PLAYERS=4, and the runtime's multitap code is
`#if PSX_MAX_PLAYERS >= 5`, so no multitap can be presented over SIO (see REPORT.md).
To still exercise the GAME's 3/4-player logic, this writes what the BIOS pad driver would
have put in the port-2 buffer (0x800DCECE) if a multitap were attached:
    +0 status, +1 0x80 (multitap id), then 4 x 8 bytes {status 0, id 0x41, buttons lo, hi, ...}
and switches the game's port-2 handler index (g+0x32A = 0x800CE5D6) to 3 (multitap decoder
0x800133EC).  Requires that port 2 was NEVER driven with set_input port=2 in this run (a pad
plugged into port 2 makes the BIOS rewrite bytes 0..3 every frame).
The game then maps P1 = port 1 pad, P2/P3/P4 = tap pads A/B/C on port 2 (pad slots 4,5,6).
"""
import mm

B = 0x800DCECE


def arm(npads=3):
    rec = bytes([0x00, 0x41, 0xFF, 0xFF, 0, 0, 0, 0])
    none = bytes([0xFF, 0xFF, 0xFF, 0xFF, 0, 0, 0, 0])
    mm.wb(B + 1, bytes([0x80]) + rec * npads + none * (4 - npads))
    mm.w16(0x800CE5D6, 3)


def tap_hold(sub, names):
    """sub 0..3 = tap pad A..D (player 2..5 in this mapping)."""
    m = mm.mask(names)
    mm.wb(B + 2 + 8 * sub + 2, bytes([m & 0xFF, m >> 8]))


def tap_release(sub=None):
    for s in ([sub] if sub is not None else range(4)):
        mm.wb(B + 2 + 8 * s + 2, b"\xff\xff")


def tap_press(sub, names, n=6, after=8):
    tap_hold(sub, names); mm.wait(n); tap_release(sub); mm.wait(after)


if __name__ == "__main__":
    arm()
    mm.wait(10)
    print(mm.rawpad()[1], mm.r16(0x800CE5D4, 2))
    print(mm.padtab())
