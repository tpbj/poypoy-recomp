# shop.py PORT [--dry]: buy as much of the full glove set as the money allows, in the cheapest order.
# Uses only the game's own shop / tune-up dialogs (bot.nav).  Prints what was done.
import os
import sys,struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
from bot.client import Client
from bot.nav import Nav
from bot.card import GLOVES
port=int(sys.argv[1]); dry='--dry' in sys.argv
c=Client(port); n=Nav(c)
base=0x80170000
cat=base+c.u32(base+0x40)
price=struct.unpack('<75H',c.read(cat,150))
owned=set(n.gloves_owned()); money=n.money()
print('money',money,'owned',len(owned), sorted(owned))
# Per family f: target = {f, 14+f, 28+f, 42+f, 56+f}.  Tuning N -> N+14 consumes N.
# Simulate purchases greedily, family by family, tier by tier, and build visit batches.
def need_cost(owned):
    return sum(price[i] for i in range(70) if i not in owned)
print('cost of the missing normal gloves', need_cost(owned), '+ secrets', sum(price[i] for i in (71,72,73) if i not in owned))
plan=[]   # list of ('buy'|'tune', id)
sim=set(owned); m=money
def buy(i):
    global m
    if i in sim or m<price[i]: return False
    m-=price[i]; sim.add(i); plan.append(('buy',i)); return True
def tune(i):
    global m
    cost=price[i+14]-price[i]
    if i not in sim or i+14 in sim or m<cost: return False
    m-=cost; sim.discard(i); sim.add(i+14); plan.append(('tune',i)); return True
for rnd in range(4):
    n0=len(plan)
    for i in range(42): buy(i)                          # shop round
    for f in range(14):                                 # tune-up round
        l3,t4,t5=28+f,42+f,56+f
        if t4 in sim and t5 not in sim: tune(t4)
        if l3 in sim and t4 not in sim: tune(l3)
        if t4 in sim and t5 not in sim: tune(t4)
    if len(plan)==n0: break
print('plan: %d steps, money after %d, owned after %d of 70 normal'%(len(plan),m,len([i for i in sim if i<70])))
if dry: sys.exit()
# execute in batches of consecutive same-kind steps
i=0
while i<len(plan):
    kind=plan[i][0]; j=i
    while j<len(plan) and plan[j][0]==kind: j+=1
    ids=[p[1] for p in plan[i:j]]
    done=(n.shop_buy if kind=='buy' else n.tuneup)(ids)
    print(kind, [GLOVES[x] for x in ids], '-> done', len(done), 'money', n.money(), flush=True)
    if len(done)!=len(ids):
        print('STOP: not every step succeeded'); break
    i=j
print('owned now', len(n.gloves_owned()), n.gloves_owned(), 'money', n.money())
