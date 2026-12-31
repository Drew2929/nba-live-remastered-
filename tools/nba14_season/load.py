import sys; sys.path.insert(0,'/home/claude/roster')
from t3db import *
def load(g):
    p={'14':'/home/claude/roster/db/14_patch.big_nba_ng_db','19':'/home/claude/roster/db/19_fe_fix_demo.big_nba_ng_db'}[g]; return DB(p+'.db',p+'-meta.xml')
A,B=load('14'),load('19'); PA=A.rows('wwe_nba_player'); PB=B.rows('wwe_nba_player')
ab={t['team_code']:t['team_abbreviation'] for t in B.rows('wwe_nba_team')}
