# verify.py PORT OUTDIR : fresh-boot check of a memory card (read-only use of the game).
#   1. PoyPoy Cup CHARACTER SELECT: class and money come from the card
#   2. Exhibition: PLAYER SET UP (SELECT reads the card) -> PLAYER ENTRY -> GLOVE SET UP list
import sys,os,struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
from bot.client import Client
from bot.nav import Nav
from bot import card, ram
port=int(sys.argv[1]); out=sys.argv[2]
os.makedirs(out,exist_ok=True)
c=Client(port); n=Nav(c)
def prof(): return card.decode_profile(c.read(ram.PROFILE,0x18))
def shot(name):
    c.shot(os.path.join(out,name+'.png')); print('shot',name,'frame',c.frame(),'scene',n.scene())
n.cup_character_select()
p=prof(); print('CUP CHARACTER SELECT: class',p['class'],'money',p['money_shown'],'gloves',len(p['glove_ids']))
shot('v1-cup-character-select')
c.press('select',6,10); c.wait(240)
p=prof(); print('after SELECT (card re-read): class',p['class'],'money',p['money_shown'],'gloves',len(p['glove_ids']))
shot('v2-cup-character-select-after-select')
# every selectable character
names=[]
for k in range(16):
    shot('v2c-character-%02d'%k); c.press('down',4,26)
n.cup_enter_lobby(); shot('v3-lobby')
assert n.lobby_zone('exit'); n.wait_scene(3,1,timeout=900); c.wait(40)
n.mode_select(0); n.wait_scene(3,2,timeout=600); c.wait(60); shot('v4-exhibition-player-set-up')
c.press('select',6,10); c.wait(240); shot('v5-exhibition-after-select')
print('scene',n.scene())
c.press('cross',6,10); c.wait(90); shot('v6-player-entry'); print('scene',n.scene())
c.press('cross',6,10); c.wait(90); shot('v7-glove-set-up-00'); print('scene',n.scene(),'cursor',n.mode_cursor())
p=prof(); print('profile in Exhibition glove set up: gloves',len(p['glove_ids']))
# go to the top of the list, then page down
for k in range(120):
    if n.mode_cursor()==0: break
    c.press('up',3,5)
shot('v7-glove-set-up-top'); print(' cursor',n.mode_cursor())
last=0
for page in range(1,12):
    for k in range(9): c.press('down',3,5)
    cur=n.mode_cursor()
    shot('v7-glove-set-up-%02d'%page); print(' cursor',cur)
    if cur==last: break
    last=cur
