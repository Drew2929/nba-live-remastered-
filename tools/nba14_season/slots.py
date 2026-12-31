"""Who of the 2018-19 season sits where in LIVE 14. -> slots.json"""
import json,sys; sys.path.insert(0,'/home/claude/roster')
from t3db import *
from collections import Counter,defaultdict
exec(open('/tmp/cmp.py').read())
J=json.load(open('/home/claude/bodies/bodies.json')); INV=json.load(open('/mnt/user-data/uploads/e/recomp/nba-live-14/lab/assets/inventory.json'))
V={int(k):x for k,x in J['14'].items()}
RA={r['player_code']:r for r in A.rows('wwe_nba_player_rendering')}; RB={r['player_code']:r for r in B.rows('wwe_nba_player_rendering')}
