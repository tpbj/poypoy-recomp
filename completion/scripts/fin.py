# fin.py : three Shady Guy purchases (one per lobby visit), a 4th visit for his "nothing left" line,
# then the final save.  Real instance 4370; only pad input.
import os
import sys,shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
from bot.client import Client
from bot.nav import Nav
from bot import card, ram
R=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '')
c=Client(4370); n=Nav(c)
for k in range(1,5):
    n.lobby_reenter()
    f=c.frame(); m=n.money()
    if k==1: c.shot(R+'shots/06-lobby-before-shady.png')
    # open the dialog by hand for the screenshot, then let nav finish it
    got=n.shady_buy()
    print('visit',k,'frame',f,'money',m,'->',n.money(),'glove',got, card.GLOVES[got] if got is not None else None, 'message 0x%02X'%n.msg(), flush=True)
    c.shot(R+'shots/06-shady-visit-%d.png'%k)
print('owned',len(n.gloves_owned()),'money',n.money(),'class',c.u32(ram.P_CLASS)&3)
