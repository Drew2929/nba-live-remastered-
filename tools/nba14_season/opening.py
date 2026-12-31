"""LIVE 19's file has the rosters of early July 2018. This puts every player on the team he opened the season with (opening18.txt), with his own number."""
import re,unicodedata
TM='ATL BOS CHA CHI CLE DAL DEN DET GS HOU IND LAC LAL MEM MIA MIL MIN BKN NO NY ORL PHI PHX POR SAC SA OKC TOR UTAH WAS'.split()
ALIAS={'chandlerhutchison':'chandlerhutchinson','wesleyiwundu':'wesiwundu'}
nm=lambda s:re.sub('[^a-z]','',re.sub(r'\b(jr|iii|iv|ii|sr)\b','',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower().replace('.','')))
def apply(PB,path='/home/claude/roster/opening18.txt'):
    by={}
    for p in PB: by.setdefault(nm(p['player_firstname']+' '+p['player_lastname']),[]).append(p)
    pick={}; no=[]
    for l in open(path):
        if l[0]=='#': continue
        t,r=l.split(':',1)
        for x in r.split(','):
            n,w=re.match(r'\s*(\d+) (.*?)(?: \([2i]\))?\s*$',x).groups(); k=nm(w); q=by.get(k) or by.get(ALIAS.get(k,''),[])
            q=[p for p in q if p['overallng']>0]
            if not q: no.append((t,w)); continue
            c=next((p for a in (lambda p:p['team_code']<30,lambda p:p['team_code']==50,lambda p:p['team_code']==9999,lambda p:p['team_code']==40) for p in q if a(p)),None)
            assert c,(w,q[0]['team_code'])
            if c['player_headid']<=0: c['player_headid']=max(p['player_headid'] for p in q)
            pick[c['player_code']]=(TM.index(t),-1 if n=='00' else int(n)); assert len(pick[c['player_code']])==2
    for p in PB:
        c=p['player_code']
        if c in pick and p in PB: p['team_code'],p['player_jerseynumber']=pick[c]
        elif p['team_code']<30: p['team_code']=50
    return pick,no

def starters(PB,pick,path='/home/claude/roster/starters18.txt'):
    """player_code -> place in the team: 0 centre .. 4 point guard, then the bench."""
    of={}
    for p in PB:
        if p['player_code'] in pick: of[(p['team_code'],nm(p['player_firstname']+' '+p['player_lastname']))]=p['player_code']
    r={}
    for l in open(path):
        if l[0]=='#': continue
        t,x=l.split(':',1)
        for k,w in enumerate(x.split(',')): r[of[(TM.index(t),nm(w))]]=4-k
    assert len(r)==150; return r
