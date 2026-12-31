"""rookies.py <db in> <meta> <db out>: MyCareer's first game (Draft Showcase) and its draft go by `rookierank`: the class of 2018 gets its picks, the class of 2013 gives them back;
nameless places (NBA_NA, team 39) stand for the picks nobody in the game has, as in LIVE 14."""
import sys; from t3db import *
D=DB(sys.argv[1],sys.argv[2]); T='wwe_nba_player'; F={f[0]:f for f in D.t[T]['f']}; R=D.rows(T); have={}
def put(i,n,v): assert D.put(T,i,F[n],v),(i,n,v)
for i,p in enumerate(R):
    if p['player_draftyear']==2018 and 1<=p['player_overalldraftposition']<=60 and p['team_code']<51:
        o=p['player_overalldraftposition']; assert o not in have,(p['player_lastname'],have[o]); have[o]=p['player_lastname']; put(i,'rookierank',o)
    elif p['player_draftyear']==2013 and p['rookierank']: put(i,'rookierank',0)
# Draft Showcase: `team_code_original_team` 47 = East, 48 = West (11 and 12 men; the user's man makes 12), 39 = the rest of the class, as LIVE 14 has it for 2013
EAST=[7,36,4,25,9,12,3,17,19,5,23]; WEST=[1,6,2,27,30,14,29,10,18,8,11,24]
for i,p in enumerate(R):
    o=p['player_overalldraftposition']; inn=p['player_draftyear']==2018 and p['team_code']<51 and 1<=o<=60
    if inn: put(i,'team_code_original_team',47 if o in EAST else 48 if o in WEST else 39)
    elif p['player_draftyear']!=2018 and p['player_lastname']!='NBA_NA_LASTNAME' and p['team_code_original_team'] in(39,47,48) and p['team_code']!=39: put(i,'team_code_original_team',p['team_code'] if p['team_code']<30 else 50)
holes=[o for o in range(1,61) if o not in have]; na=[i for i,p in enumerate(R) if p['player_lastname']=='NBA_NA_LASTNAME' and p['team_code']==39]
print(len(have),'rookies, no man for',holes,'nameless places',len(na))
for o,i in zip(holes,na):
    for n,v in(('rookierank',o),('player_draftyear',2018),('player_overalldraftposition',o),('player_draftround',1 if o<=30 else 2),('player_draftplace',o if o<=30 else o-30)): put(i,n,v)
# the calendar: LIVE 14's 82 games stand under 2013-14; in 2018 they were all over before the career began
S='scheduleseason'; G={f[0]:f for f in D.t[S]['f']}; n=0
for i,g in enumerate(D.rows(S)):
    if 20130000<g['date']<20150000: assert D.put(S,i,G['date'],g['date']+50000); n+=1
print(n,'games moved by five years')
D.save(sys.argv[3])
E=DB(sys.argv[3],sys.argv[2]); A=D.rows(T); Q=E.rows(T); assert A==Q; print('changed rows',sum(a!=b for a,b in zip(R,Q)),'fields',{k for a,b in zip(R,Q) for k in a if a[k]!=b[k]}); print({c:[(x['player_lastname'],x['playercourtposition_code_primary']) for x in Q if x['team_code_original_team']==c] for c in(47,48)}); print(sorted(x['rookierank'] for x in Q if x['player_draftyear']==2018 and x['rookierank'])==list(range(1,61)))
