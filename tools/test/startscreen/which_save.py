#!/usr/bin/env python3
"""Which save did the game load?  Boots are driven to PoyPoy Cup CHARACTER SELECT and the
Cup profile is read from RAM (read-only), with a screenshot.

  tools/test/startscreen/which_save.py PORT OUT.png
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
from bot.client import Client
from bot.nav import Nav
from bot import card, ram

port = int(sys.argv[1]); out = sys.argv[2]
c = Client(port); n = Nav(c)
n.cup_character_select()
p = card.decode_profile(c.read(ram.PROFILE, 0x18))
c.shot(out)
print('frame', c.frame(), 'CLASS', p['class'], 'MONEY', p['money_shown'], 'GLOVES', len(p['glove_ids']))
