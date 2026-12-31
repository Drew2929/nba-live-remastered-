"""NBA LIVE 14's league as the 2018-19 season of NBA LIVE 19 -> out/database/nba_ng_db.db, out/plan.json"""
import os,json,sys,re,unicodedata,shutil
exec(open('/home/claude/roster/slots.py').read())
import opening; pick,no=opening.apply(PB); ST=opening.starters(PB,pick); print('opening night:',len(pick),'left out (not in LIVE 19, or without ratings):',no)
from collections import Counter,defaultdict
O='/home/claude/roster/out'; os.makedirs(O+'/database',exist_ok=True); os.makedirs(O+'/attribdb',exist_ok=True)
asc=lambda s: unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode()
D=load('14'); K=lambda t:{r['player_code']:i for i,r in enumerate(D.rows(t))}
F={t:{f[0]:f for f in D.t[t]['f']} for t in D.t}
teams=range(30)
usable_={h for h,x in V.items() if 0<h<0x10000 and x['asset'].split('_')[0].lower() in INV['14'] and 'head_lod0_model.mcd' in INV['14'][x['asset'].split('_')[0].lower()]}
# 15 a team: the best by overall, but every starter
tgt=[]
for t in teams:
    T=sorted((p for p in PB if p['team_code']==t),key=lambda p:-p['overallng']); tgt+=T[:15]
have={p['player_code']:p for p in PA}; rowof=K('wwe_nba_player')
keep=[p for p in tgt if p['player_code'] in have]; new=[p for p in tgt if p['player_code'] not in have]; kc={p['player_code'] for p in keep}
# rows for the new ones: those who are on a team in LIVE 14 but not in this season, then free agents, then the retired
out=[p for p in PA if p['team_code'] in teams and p['player_code'] not in kc]
rows=[p['player_code'] for p in out]+[p['player_code'] for p in PA if p['team_code'] in (50,) and p['player_code'] not in kc]
# heads: each one a place of his own in LIVE 14 that LIVE 19's face goes into (host); 3D hair needs a host with a hair model
HO=json.load(open('/mnt/user-data/uploads/e/recomp/nba-live-14/lab/assets/hosts.json')); f_=lambda s:re.sub('[^a-z]','',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower())
# LIVE 19 has no scan of these: one of its own created-player faces of the same skin tone (nobody's real face), hair style 1 or 2 where it fits
CAP={'Lauri Markkanen': '1-h1-5f4e37', 'Kevin Huerter': '1-h1-64381f', 'Donte DiVincenzo': '1-h1-4a3022', 'Moritz Wagner': '11-h1c-3c2e24', 'Grayson Allen': '1-h1-3c2e24', 'Sviatoslav Mykhailiuk': '1-h1-503f30', 'Boban Marjanovic': '11-h1c-2a2019', 'Alex Abrines': '11-h1c-503f30', 'Cedi Osman': '11-h1c-2a2019', 'Rodions Kurucs': '1-h1-503f30', 'Dzanan Musa': '11-h1c-3c2e24', 'Maxi Kleber': '1-h1-5f4e37', 'Georges Niang': '11-h1c-3c2e24', 'Raul Neto': '19-h2', 'Salah Mejri': '19-h2', 'Cristiano Felicio': '19-h2', 'Shai Gilgeous-Alexander': '14-h1-1c1512', 'Landry Shamet': '14-h1-3c2e24', 'Nemanja Bjelica': '11-h1c-3c2e24', 'Isaiah Hartenstein': '1-h1-3c2e24', 'Ryan Arcidiacono': '11-h1c-3c2e24', 'Luke Kornet': '1-h1-3c2e24', 'alex caruso': '28', "De'Anthony Melton": '14-h1-1c1512', 'Chimezie Metu': '16-h1-100d0b', 'Tim Frazier': '3-h1-100d0b', 'Brad Wanamaker': '3-h1-100d0b', 'Hamidou Diallo': '16-h1-100d0b', 'Edmond Sumner': '3-h1-100d0b', 'Tyrone Wallace': '3-h1-100d0b', 'Darius Miller': '16-h1-100d0b', 'Daniel Hamilton': '3-h1-100d0b', 'Alfonzo McKinnie': '16-h1-100d0b', 'torrey craig': '3-h1-100d0b', 'John Holland': '16-h1-100d0b', 'Robert Williams': '16-h1-100d0b', 'Jacob Evans': '3-h1-100d0b', 'Melvin Frazier': '16-h1-100d0b', 'Ray Spalding': '3-h1-100d0b', 'Thomas Bryant': '3-h1-100d0b', 'Jarred Vanderbilt': '16-h1-100d0b', 'Keita Bates-Diop': '16-h1-100d0b', 'Damian Jones': '2-h1-100d0b', 'Chandler Hutchinson': '3-h1-100d0b', 'Aaron Holiday': '16-h1-100d0b', 'Khyri Thomas': '3-h1-100d0b'} # (the last part is the colour of the hair)
CAP={k:'cap_male_'+v for k,v in CAP.items()}
for v in CAP.values(): INV['19'][v]=['head_lod0_model.mcd']+(['hair_lod0_model.mcd','haircap_col.gnf','haircap_sshift.gnf','haircards_sshift.gnf'] if '-h' in v else [])
S19=[n for n,v in INV['19'].items() if 'head_lod0_model.mcd' in v and not re.search(r'\d',n)]
BY={'Nene':'hilarionene','Dennis Schroder':'schroederdennis','Damian Jones':None,'CJ Williams':None,'Lauri Markkanen':None} # Markkanen: LIVE 19 has his head model but no pictures of his face
def face19(p):
    who=(p['player_firstname']+' '+p['player_lastname']).strip()
    if who in CAP: return CAP[who]
    if who in BY: return BY[who]
    full=f_(p['player_lastname']); l=f_(re.sub(r'\b(Jr\.?|III|IV|II|Sr\.?)$','',p['player_lastname']).strip()); fn=f_(p['player_firstname'])
    for x in (full+fn,l+fn,fn+l):
        if x in S19: return x
    c=[n for n in S19 if (n.startswith(l) or n.startswith(full)) and fn and n[len(l):][:1]==fn[:1]]; return c[0] if len(c)==1 else None
hid={x['asset'][:-7].lower():h for h,x in V.items() if 0<h<0x10000 and x['asset'].endswith('_Player')}
host={n:x for n,x in HO.items() if n in hid and x['need'] and x['head'][2] in (3157,3285)}
special={p['player_headid'] for p in PA if p['team_code'] in (32,40)}-{have[p['player_code']]['player_headid'] for p in keep}
pool={n for n in host if hid[n] not in special and n!='jameslebron'}; generic=sorted(n for n in pool if 'generic' in n); pool-=set(generic)
hair3=lambda n: any(k in INV['19'][n] for k in ('hair_lod0_model.mcd','beard_lod0_model.mcd'))
strands=lambda n: any('cards' in k for k in INV['19'][n])
order=sorted(tgt,key=lambda p:-p['overallng']); src={p['player_code']:face19(p) for p in tgt}; at={}
ownhost={p['player_code']:next((n for n in host if hid[n]==have[p['player_code']]['player_headid']),None) for p in keep}
at[1121]='jameslebron'
# no scan in either game: a little-known face of LIVE 14 of the same skin, kept as it is (a stand-in)
row14={}
for p in PA:
    if p['player_headid']>0 and p['player_code'] not in kc: row14.setdefault(p['player_headid'],p)
quiet=sorted((n for n in pool if hid[n] in row14 and row14[hid[n]]['overallng']<72 and not re.search(r'\d',n)),key=lambda n:row14[hid[n]]['overallng'])
for p in order:
    c=p['player_code']
    if src[c] or c in at: continue
    q=ownhost.get(c); s_=RB[c]['skincolor_code']
    h=q if q in pool else min(quiet,key=lambda n:(abs(RA[row14[hid[n]]['player_code']]['skincolor_code']-s_),abs(row14[hid[n]]['player_height']-p['player_height']),row14[hid[n]]['overallng']))
    at[c]=h; pool.discard(h); quiet=[x for x in quiet if x!=h]
for want in (2,1): # strands first, then plain caps
    for p in order:
        c=p['player_code']; n=src[c]
        if c in at or not n or not hair3(n) or (want==2)!=strands(n): continue
        q=ownhost.get(c)
        if q in pool and host[q]['hair']==2: at[c]=q; pool.discard(q); continue
        left=[h for h in pool if host[h]['hair']==2 and h not in {ownhost.get(x['player_code']) for x in order if x['player_code'] not in at and src[x['player_code']] and hair3(src[x['player_code']])}] or [h for h in pool if host[h]['hair']==2]
        if left: at[c]=sorted(left)[0]; pool.discard(at[c])
for p in order:
    c=p['player_code']
    if c in at: continue
    if src[c]:
        q=ownhost.get(c); h=q if q in pool else sorted(pool,key=lambda n:(host[n]['hair']==2,n))[0]; at[c]=h; pool.discard(h)
gs={n:RA_ for n,RA_ in ((n,skin_) for n,skin_ in ((n,next((RA[p['player_code']]['skincolor_code'] for p in PA if p['player_headid']==hid[n]),5)) for n in generic))}
for p in order:
    c=p['player_code']
    if c in at: continue
    s_=RB[c]['skincolor_code']; q=ownhost.get(c)
    if q in pool: at[c]=q; pool.discard(q); continue
    if generic: h=min(generic,key=lambda n:(abs(gs[n]-s_),n)); generic.remove(h)
    else: h=sorted(pool)[0]; pool.discard(h)
    at[c]=h
# places that did not take the head (checked when converted): a spare one instead
MOVE=json.load(open('/home/claude/roster/move.json')) if os.path.exists('/home/claude/roster/move.json') else {}
bad=set(MOVE.get('bad',[])); 
for c in [c for c in at if at[c] in bad]: at[c]=None
spare=[n for n in sorted(pool) if n not in bad and host[n]['head'][2]==3157]
for c in sorted((c for c in at if at[c] is None),key=lambda c:-next(p['overallng'] for p in tgt if p['player_code']==c)): at[c]=spare.pop(0); pool.discard(at[c])
# places already converted stay as they are; whoever has none yet: the closest little-known face of his skin
if os.path.exists('/home/claude/roster/pin.json'):
    PIN={int(k):v for k,v in json.load(open('/home/claude/roster/pin.json')).items()}; used={v for k,v in PIN.items() if k in at}; OLD=json.load(open('/home/claude/roster/keep/out-v1/plan.json')); conv={m['host'] for m in OLD if m['src']} # places of those who left are free again; a place whose face was replaced only takes a new face
    code14={p['player_code']:p['team_code'] for p in PA if p['player_code']==p['player_absolutecode']}
    free=[n for n in host if n not in used and n not in bad and code14.get(hid[n],99) in set(teams)|{50} and hid[n] not in special and not re.search(r'\d',n)]
    for c in at:
        if c in PIN: at[c]=PIN[c]; continue
        if src[c]: h=sorted((n for n in free if host[n]['head'][2]==3157),key=lambda n:(n not in conv,(host[n]['hair']==2)!=bool(hair3(src[c])),n))[0]
        else:
            s_=RB[c]['skincolor_code']; ht=next(p['player_height'] for p in tgt if p['player_code']==c)
            h=min((n for n in free if n not in conv and hid[n] in row14 and row14[hid[n]]['overallng']<79),key=lambda n:(abs(RA[row14[hid[n]]['player_code']]['skincolor_code']-s_),abs(row14[hid[n]]['player_height']-ht)))
        print('place',c,src[c],'->',h,'hair model',host[h]['hair']); at[c]=h; free.remove(h)
print('target',len(tgt),'kept',len(keep),'new',len(new),'with LIVE 19 face',sum(bool(x) for x in src.values()),'3D hair hosts',sum(host[at[c]]['hair']==2 for c in at if src.get(c) and hair3(src[c]) and at[c] in host),'of',sum(bool(n) and hair3(n) for n in src.values()),'hosts left',len(pool))
plan=[]
for p in order:
    c=p['player_code']; k=c in kc; h_=hid.get(at[c],1121); plan.append(dict(id=c,row=h_,head=h_, # the game finds number and gear in the row with the head's own code
        host=at[c],src=src[c],new=not k))
assert len({m['head'] for m in plan})==len(plan)
# what may be copied: plain numbers always; numbers that name something only if LIVE 14 uses that one itself
KEEPOWN={'player_code','player_headid','player_assetid','player_portraitid','player_speechid','player_absolutecode','synergyid','template_playercode','player_poseid','player_gtmmoviename','libraryid','pref_len','deleted','scratch1','scratch2','scratch3'}
known={t:{f:{r[f] for r in A.rows(t)} for f in F[t]} for t in ('wwe_nba_player','wwe_nba_player_rendering')}
named=lambda f:f.endswith('_code') or 'movegroup' in f or 'signature' in f or f.endswith('_code_left_bicep') or '_code_' in f
rep=Counter()
def copy(t,row,src,own):
    for f,d in F[t].items():
        if f in own or f not in src: continue
        x=src[f]
        if named(f) and x not in known[t][f]: rep[(t,f,'not in LIVE 14')]+=1; continue
        if isinstance(x,str): x=asc(x)
        if not D.put(t,row,d,x): rep[(t,f,'does not fit')]+=1
src19={t:{r['player_code']:r for r in B.rows(t)} for t in ('wwe_nba_playercareer','wwe_nba_ls_playercareer','wwe_nba_ratings_original','wwe_nba_synergy','wwe_nba_synergy_original','wwe_nba_synergy_template')}
idx={t:K(t) for t in list(src19)+['wwe_nba_player','wwe_nba_player_rendering']}
P19={p['player_code']:p for p in PB}
row14all={t:{r['player_code']:r for r in A.rows(t)} for t in idx}
for m in plan:
    if m['id'] in have and m['row']!=m['id']: # a player of LIVE 14 who moves takes all of his own along
        for t in idx:
            r=row14all[t].get(m['id'])
            if r and m['row'] in idx[t]:
                for f,d in F[t].items():
                    if f in ('player_code','player_absolutecode','deleted','synergyid','template_playercode','libraryid'): continue
                    D.put(t,idx[t][m['row']],d,r[f])
    p=P19[m['id']]; i=idx['wwe_nba_player'][m['row']]; copy('wwe_nba_player',i,p,KEEPOWN)
    put=lambda f,x: D.put('wwe_nba_player',i,F['wwe_nba_player'][f],x)
    put('player_headid',m['head']); assert put('player_absolutecode',m['head']) # the game finds a player's head and body by this number, not by the head id
    if m['new']:
        for f,x in (('player_assetid',-1),('player_portraitid',-1),('player_speechid',-1),('player_poseid',0)): 
            if not put(f,x): rep[('player',f,'no empty value')]+=1
    copy('wwe_nba_player_rendering',idx['wwe_nba_player_rendering'][m['row']],dict(RB[m['id']],**({'playerheadaccessory_code':0} if (m['src'] or '').startswith('cap_') else {})),{'player_code','player_headmodel','playerskin_texture','face_code','deleted'}) # a created face's hair does not leave room for a headband
    D.put('wwe_nba_player_rendering',idx['wwe_nba_player_rendering'][m['row']],F['wwe_nba_player_rendering']['player_headmodel'],m['head'])
    for t,q in src19.items():
        if m['id'] in q and m['row'] in idx[t]:
            for f,d in F[t].items():
                if f not in('player_code','deleted','synergyid') and f in q[m['id']] and not isinstance(q[m['id']][f],str): D.put(t,idx[t][m['row']],d,q[m['id']][f])
    m.update(name=f"{p['player_firstname']} {p['player_lastname']}".strip(),team=p['team_code'],number=p['player_jerseynumber'],height=p['player_height'],weight=p['player_weight'],overall=p['overallng'])
taken={m['row'] for m in plan}
# the same person elsewhere (all-star teams) gets the same head; others whose head is somebody else's now get the game's plain one
occ={m['head'] for m in plan}; byabs={m['id']:m['head'] for m in plan}
plain=next(p['player_absolutecode'] for p in PA if p['player_headid']==-1 and p['player_absolutecode'] not in V and p['team_code'] in teams)
for i,p in enumerate(A.rows('wwe_nba_player')):
    if p['player_code'] in taken: continue
    h=byabs.get(p['player_absolutecode'],-1 if p['player_absolutecode'] in occ else None)
    if h is not None:
        D.put('wwe_nba_player',i,F['wwe_nba_player']['player_headid'],h); D.put('wwe_nba_player',i,F['wwe_nba_player']['player_absolutecode'],h if h>0 else plain)
        if p['player_code'] in idx['wwe_nba_player_rendering']: D.put('wwe_nba_player_rendering',idx['wwe_nba_player_rendering'][p['player_code']],F['wwe_nba_player_rendering']['player_headmodel'],max(h,0))
twice={m['id'] for m in plan}-taken # rows whose man plays from another row now: parked with the game's own spare copies, not signable
for p in PA:
    c=p['player_code']
    if c in taken: continue
    if c in twice: D.put('wwe_nba_player',rowof[c],F['wwe_nba_player']['team_code'],2010)
    elif p['team_code'] in teams: D.put('wwe_nba_player',rowof[c],F['wwe_nba_player']['team_code'],50)
print('parked',len(twice))
T19={t['team_code']:t for t in B.rows('wwe_nba_team')}
for i,t in enumerate(A.rows('wwe_nba_team')):
    if t['team_code'] in teams:
        for f in ('team_cityname','team_teamname','team_uniquename','team_abbreviation','team_primarycolor','team_secondarycolor','team_tertiarycolor','team_ratingoverall','playbook_code'):
            x=T19[t['team_code']][f]
            if f=='playbook_code' and x not in {q['playbook_code'] for q in A.rows('wwe_nba_team')}: continue
            if f=='team_abbreviation' and t['team_code'] not in (2,): continue
            D.put('wwe_nba_team',i,F['wwe_nba_team'][f],asc(x) if isinstance(x,str) else x)
# every team's places 0..14, the season's own order, starters first; no number twice in a team
fp=F['wwe_nba_player']; now=D.rows('wwe_nba_player')
for t in teams:
    T=[(i,p) for i,p in enumerate(now) if p['team_code']==t and p['player_code'] in taken]
    own={m['row']:ST.get(m['id'],9) for m in plan}
    for n,(i,p) in enumerate(sorted(T,key=lambda q:(own[q[1]['player_code']],-q[1]['overallng']))): assert D.put('wwe_nba_player',i,fp['playerrosterposition_code'],n)
# the season's coaches: LIVE 19 says who; those LIVE 14 has keep their row, the others take the row (and the converted file, tools/nba14_assets/coaches.py) of one who is gone
HOST={'Kerr':8109,'Hoiberg':9015,'Lue':9020,'Walton':9027,'Atkinson':8100,'Fizdale':8077,'Donovan':9025,'Snyder':8000,'Pierce':9016,'Bickerstaff':9029,'Nurse':8107,'McMillan':8081,'Borrego':8007,'Kokosov':8032}
CB={c['coach_code']:c for c in B.rows('wwe_nba_coach')}; CA={c['coach_code']:(i,c) for i,c in enumerate(D.rows('wwe_nba_coach'))}; fc={f[0]:f for f in D.t['wwe_nba_coach']['f']}; ft={f[0]:f for f in D.t['wwe_nba_coach_coaches_team']['f']}
now={r['team_code']:i for i,r in enumerate(D.rows('wwe_nba_coach_coaches_team'))}; used={}
for r in B.rows('wwe_nba_coach_coaches_team'):
    if not 0<=r['team_code']<30: continue
    c=CB[r['coach_code']]; code=HOST.get(c['coach_lastname'],r['coach_code']); i,_=CA[code]
    if c['coach_lastname'] in HOST:
        for f in ('coach_firstname','coach_lastname','coach_height','coach_weight','skincolor_code','ethnicity_code','eyewear_code','eyecolor_code'): assert D.put('wwe_nba_coach',i,fc[f],{'Kokosov':'Kokoskov'}.get(c[f],c[f])),f
    used[r['team_code']]=code; assert D.put('wwe_nba_coach_coaches_team',now[r['team_code']],ft['coach_code'],code)
assert len(used)==30==len(set(used.values()))
fw=[f for f in D.t['wwe_nba_coach_wired_clips']['f'] if f[0]=='coach_code'][0]
for i,r in enumerate(D.rows('wwe_nba_coach_wired_clips')): # what the old ones said into their microphones is not the new ones'
    if r['coach_code'] in HOST.values(): assert D.put('wwe_nba_coach_wired_clips',i,fw,9014)
# last season's figures are 2017-18: the teams' own (record, scoring) from LIVE 19, and that year for everybody (the port moves the game's calendar by season.txt)
TC={r['team_code']:r for r in B.rows('wwe_nba_teamcareer') if r['teamcareer_year']==2017 and r['team_code']<30}
for t,own in (('wwe_nba_teamcareer','teamcareer_year'),('wwe_nba_ls_teamcareer','teamcareer_year'),('wwe_nba_playercareer','playercareer_year'),('wwe_nba_ls_playercareer','playercareer_year')):
    fl={f[0]:f for f in D.t[t]['f']}
    for i,r in enumerate(D.rows(t)):
        if t=='wwe_nba_teamcareer' and r['team_code'] in TC:
            for f,d in fl.items():
                if f not in ('teamcareer_code','team_code',own) and f in TC[r['team_code']]:
                    if not D.put(t,i,d,TC[r['team_code']][f]): D.put(t,i,d,0); rep[(t,f,'does not fit')]+=1
        assert D.put(t,i,fl[own],2017)
open(O+'/season.txt','w').write('2018\n# the year this season starts: the calendar, ages, contracts and "last season" follow it\n')
D.save(O+'/database/nba_ng_db.db'); shutil.copy('/home/claude/roster/db/14_patch.big_nba_ng_db-meta.xml',O+'/database/nba_ng_db-meta.xml')
json.dump(plan,open(O+'/plan.json','w'),indent=0)
print({k:v for k,v in rep.most_common(40)})
q=DB(O+'/database/nba_ng_db.db',O+'/database/nba_ng_db-meta.xml'); r=q.rows('wwe_nba_player'); print(Counter(Counter(p['team_code'] for p in r if p['team_code'] in teams).values()), len(q.d)==len(A.d))
for t in (12,15): print(T19[t]['team_teamname'],[(p['player_lastname'],p['player_jerseynumber'],p['overallng'],p['playerrosterposition_code'],p['playercourtposition_code_primary']) for p in r if p['team_code']==t])

# bodies: LIVE 19's own numbers; without them, those of the most alike by size (marked as an estimate)
sys.path.insert(0,'/home/claude/l19'); from vlt import h32
import numpy as np, struct
NM=J['names']; order=sorted(range(24),key=lambda i:h32(NM[i])); B19={int(k):[x for x in v if x['body']] for k,v in J['19'].items()}
P19h={p['player_headid']:p for p in PB if p['team_code']<30}
pool=[(h,P19h[h]['player_height'],P19h[h]['player_weight'],B19[h][0]['body']) for h in B19 if B19[h] and h in P19h and h>0]
body={h:(x['body'],'LIVE 14') for h,x in V.items() if x['body']}
for m in plan:
    p=P19[m['id']]; h=p['player_headid']
    if h>0 and B19.get(h): body[m['head']]=(B19[h][0]['body'],'LIVE 19'); m['body']='LIVE 19'; m['scale']=B19[h][0]['scale']
    else:
        q=sorted(pool,key=lambda x:abs(x[1]-p['player_height'])*6+abs(x[2]-p['player_weight']))[:4]; body[m['head']]=(np.mean([x[3] for x in q],0).round(4).tolist(),'like players of his size'); m['body']='estimate'; m['scale']=None
with open(O+'/bodies.txt','w') as f:
    f.write('# head id, then 24 numbers in the order: '+' '.join(NM[i] for i in order)+'\n')
    nm={m['head']:m['name'] for m in plan}
    for h,(b,w) in sorted(body.items()): f.write(f'{h} '+' '.join('%.4f'%b[i] for i in order)+f"  # {nm.get(h,V[h]['asset'][:-7] if h in V else '')} ({w})\n")
print('bodies',Counter(w for b,w in body.values()),Counter(m['body'] for m in plan))
b=bytearray(open('/home/claude/bodies/v/vault/common_character_vault.bin','rb').read()); n=0
for h,x in V.items():
    if 0<h<0x10000 and h in body:
        for a in x['at']: assert struct.unpack_from('<I',b,a-4)[0]==0xd0d7d536; struct.pack_into('<I',b,a,0xb0d00000|h); n+=1
# hair models for those whose place in LIVE 14 has none
import glob; [os.remove(f) for f in glob.glob(O+'/attribdb/*')]
import hairslots as HS
for m in plan: m['addhair']=bool(m['src'] and hair3(m['src']) and HO[m['host']]['hair']==0 and m['host']!='jameslebron')
CV=HS.AV(open('/home/claude/bodies/v/vault/common_character_vault.vlt','rb').read(),bytes(b)); vv,bb,res=HS.hairslots([m['host'] for m in plan if m['addhair']],CV)
# coaches without a suit of their own get slots for the team's warm-ups (tools/nba14_assets/coachwear.py)
from coachslots import coachslots
NOSUIT='stevensbrad malonemike johnsonavery shawbrian budenholzermike wittmanrandy gentryalvin cliffordsteve brownbrett skilesscott stottsterry joergerdave hornacekjeff delnegrovinny'.split()
vv,bb=coachslots(NOSUIT,HS.AV(vv,bytes(bb)))
open(O+'/attribdb/Common_Character_Vault.bin','wb').write(bb); open(O+'/attribdb/Common_Character_Vault.vlt','wb').write(vv)
for N_,x,y in res.values(): open(f'{O}/attribdb/{N_}_Player.vlt','wb').write(x); open(f'{O}/attribdb/{N_}_Player.bin','wb').write(y)
print('hair models added',len(res)); print('character data: ',n,'references')
json.dump(plan,open(O+'/plan.json','w'),indent=0)
json.dump([[m['host'],m['src'],m['name'],m['addhair']] for m in plan if m['src']],open(O+'/jobs.json','w'))
# the uniforms' tables (tools/nba14_assets/plan_uni.py)
for f in glob.glob('/home/claude/uni/out/attribdb/*'): shutil.copy(f,O+'/attribdb/')
print('tables',len(os.listdir(O+'/attribdb')))
