#!/usr/bin/env python3
"""Drive a headless instance from boot to an Exhibition match, waiting on the
game's own scene numbers instead of fixed frame counts (a fixed wait lands in
the attract demo on some runs), and take four screenshots.

  to_match.py PORT OUT_DIR TAG

Writes TAG-1-title.png, TAG-2-mode.png, TAG-3-stage.png, TAG-4-match.png and
prints the scene after each step. Exit code 1 when MODE SELECT is not reached.
The pictures must be looked at: this script does not judge them.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
from bot.client import Client
from bot.nav import Nav

port, out, tag = int(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3]
os.makedirs(out, exist_ok=True)
c = Client(port); n = Nav(c, log=lambda *a: None)


def shot(name):
    c.shot(os.path.join(out, '%s-%s.png' % (tag, name)))
    print('%s-%s: frame %d scene %r' % (tag, name, c.frame(), tuple(n.scene())[:2]), flush=True)


try:
    n.to_title(); shot('1-title')
    n.to_mode_select(); shot('2-mode')
except TimeoutError as e:
    print('FAILED: %s' % e); sys.exit(1)
# Exhibition: Cross x4 -> STAGE SELECT -> Cross -> match (docs/TESTING.md, known routes)
for _ in range(4):
    c.press('cross', 6, 90)
c.wait(60); shot('3-stage')
c.press('cross', 6, 6)
c.wait(900); shot('4-match')
