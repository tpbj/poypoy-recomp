#!/usr/bin/env python3
"""Drive the headless runtime through the debug server with a tiny step script.

Usage: tools/drive.py STEP [STEP ...]
  <button>[+<button>...][:N]  hold the buttons for N guest frames (default 6), release, wait 6
  wait:N                      wait N guest frames
  shot:NAME                   screenshot to $PP_SHOTS/NAME.png (default $POYPOY_SCRATCH/shots)
  p2/<buttons>[:N]            same press on port 2
Buttons: select start up right down left l2 r2 l1 r1 triangle circle cross square
Waits are in guest frames (headless is unthrottled), so routes are repeatable.

This is now a thin wrapper over the bot package (bot/client.py, `python3 -m bot steps ...`);
the functions below keep their old names for scripts that import them.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bot.client import Client, BUTTON_BITS as BITS      # noqa: E402
from bot.__main__ import steps, SHOTS                   # noqa: E402

_c = Client()


def frame():
    return _c.frame()


def wait(n):
    try:
        _c.wait(n)
    except RuntimeError as e:
        raise SystemExit("frame counter stalled (runtime hung or exited): %s" % e)


def press(names, n=6, port=1):
    _c.press(names, n, 6, port=port)


def main():
    os.makedirs(SHOTS, exist_ok=True)
    steps(_c, sys.argv[1:])


if __name__ == "__main__":
    main()
