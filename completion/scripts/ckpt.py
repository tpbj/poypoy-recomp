# usage: ckpt.py NAME   -> saves at the lobby terminal (game's own save screen), copies the card
import sys,shutil,subprocess,os
WORK=os.environ.get('POYPOY_CUP_WORK', 'cup-work')   # private build copy and card folder of the run
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
from bot.client import Client
from bot.nav import Nav
from bot import card
name=sys.argv[1]
R=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '')
c=Client(4370); n=Nav(c)
print('scene',n.scene(),'frame',c.frame(),'money',n.money(),'class',c.u32(0x800DCD00)&3,'gloves',n.gloves_owned())
c.shot(R+'shots/%s-lobby.png'%name)
ok=n.save_at_terminal()
print('saved:',ok,'frame',c.frame())
c.wait(60)
shutil.copyfile(WORK+'/saves/card1.mcd', R+name+'.mcd')
s=card.read_save(R+name+'.mcd'); p=s['profile']
print(name, 'class',p['class'],'money',p['money_shown'],'gloves',p['gloves'], 'checksum ok', s['checksum_byte']==s['sum_1ff'])
