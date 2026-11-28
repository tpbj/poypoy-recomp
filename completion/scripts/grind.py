# grind.py PORT MAXCUPS : level-B Master Cups (no continue -> King fight each time) until the money
# covers every missing glove.  Saves at the lobby terminal after each cup.
import os
import sys,json,struct,shutil,time
WORK=os.environ.get('POYPOY_CUP_WORK', 'cup-work')   # private build copy and card folder of the run
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
from bot.client import Client
from bot.cup import CupDriver
from bot.runner import Assist
from bot.nav import Nav
port=int(sys.argv[1]); maxcups=int(sys.argv[2])
c=Client(port); n=Nav(c)
def need():
    base=0x80170000
    price=struct.unpack('<75H',c.read(base+c.u32(base+0x40),150))
    owned=set(n.gloves_owned())
    return sum(price[i] for i in list(range(70))+[71,72,73] if i not in owned)
for k in range(maxcups):
    nd=need(); m=n.money()
    print('cup %d: money %d, still needed %d'%(k+1,m,nd),flush=True)
    if m>=nd: print('enough money'); break
    d=CupDriver(c, assist_factory=lambda stage,rnd: None if (stage['stage']==6 and stage['attempts']<=2) else Assist(c, keep_my_hp=True, drain_foes=40),
                shots=WORK+'/shots/grind%d'%(k+1), log=lambda *a: print(*a,flush=True) if ('King' in str(a) or 'lost' in str(a)) else None)
    f0=c.frame()
    d.start_cup('master')
    r=d.run(max_frames=900000, retry_slot=3, max_retries=3)
    st=r['stages']
    print(' done: frames %d (f%d..%d) money %d continues %d stages %s king=%s pokes %d'%(
        r['frames'],f0,c.frame(),r['profile']['money'],r['continues'],
        [(s['stage']+1,s['attempts'],s.get('scores')) for s in st], [(s['attempts'],s.get('king_won'),s['level']) for s in st if s['stage']==6],
        sum(s.get('pokes',0) for s in st)),flush=True)
    print(' saved:', n.save_at_terminal(), 'frame', c.frame(), flush=True)
    shutil.copyfile(WORK+'/saves/card1.mcd',WORK+'/grind-latest.mcd')
print('final money',n.money(),'needed',need())
