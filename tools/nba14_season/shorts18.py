"""shorts.txt: every season player's shorts by name, all on the user's own default (length 48, fit 40). Lines already changed by hand are kept."""
import json,os,sys
P=json.load(open('out/plan.json')); old={}
if len(sys.argv)>1 and os.path.exists(sys.argv[1]):
    for l in open(sys.argv[1],encoding='utf8'):
        q=l.split(None,1)
        if q and q[0].isdigit() and len(q)>1: old[int(q[0])]=q[1].split('#')[0].strip()
T=json.load(open('teams.json')) if os.path.exists('teams.json') else {}
o='''# Shorts of every player. Change a line, start the game again.
# Ready-made: extra-short above-knee knee below-knee baggy slim rolled high-waist
# Or eight numbers instead of the name:
#   length (0 middle of the thigh .. 100 below the knee; above-knee is 48, the 2013 look 72)
#   fit (0 slim .. 100 baggy; above-knee is 40, the 2013 look 75)
#   opening of the left leg, of the right leg (as fit), flare (0 .. 100)
#   waist higher by inches (0 .. 3), slit at the sides in inches (0 .. 4), waistband rolled by inches (0 .. 3)
# Line 0 is everybody who is not in the list.
'''+f"0 {old.get(0,'above-knee')} # everybody else\n"
for p in sorted(P,key=lambda p:(p['team'],p['name'])): o+=f"{p['head']} {old.get(p['head'],'above-knee')} # {p['name']}{', '+T[str(p['team'])] if str(p['team']) in T else ''}\n"
open('out/shorts.txt','w',encoding='utf8').write(o); print(len(P),'players')
