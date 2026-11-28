# usage: t3.py PORT CUP SHOTDIR MODE [retries]   MODE: A | B | A-then-B
import os,sys,time,json
WORK=os.environ.get('POYPOY_CUP_WORK', 'cup-work')   # private build copy and card folder of the run
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
from bot.client import Client
from bot.cup import CupDriver
from bot.runner import Assist
port,cup,shots,mode=int(sys.argv[1]),sys.argv[2],sys.argv[3],sys.argv[4]
retries=int(sys.argv[5]) if len(sys.argv)>5 else 0
c=Client(port)
def fac(stage, rnd):
    if mode=='B' or (mode=='A-then-B' and stage['attempts']>retries):
        return Assist(c, keep_my_hp=True, drain_foes=15)
    return None
import os
from bot.policy import Policy
pol=Policy(close_attacks=False) if os.environ.get('POLICY')=='v1' else Policy()
d=CupDriver(c, policy=pol, assist_factory=fac, shots=WORK+'/shots/'+shots)
print('profile before', d.profile())
d.start_cup(cup)
try:
    r=d.run(max_frames=900000, retry_slot=(3 if port==4370 else 4) if mode!='B' else None, max_retries=retries+ (1 if mode=='A-then-B' else 0))
    print({k:v for k,v in r.items() if k!='rounds'})
except TimeoutError as e: print(e)
print(json.dumps(d.stages))
