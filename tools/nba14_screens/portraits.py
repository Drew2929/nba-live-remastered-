"""LIVE 19's portraits (players, coaches) for LIVE 14's screens. The number in the player's record is the number of the picture; DXT5 512x512 as LIVE 14 has them."""
import sys,os,json,ctypes,struct; sys.path[:0]=['/home/claude/fe','/home/claude/roster']
from heads import *; from t3db import DB; import etcpak
from concurrent.futures import ThreadPoolExecutor
L=ctypes.CDLL('/home/claude/fe/c/rp.so')
def rp(x):
    o=ctypes.create_string_buffer(len(x)+len(x)//50+64); n=L.rp_pack(x,len(x),o); r=o.raw[:n]; assert refpack(r)==x; return r
HEAD=Heads('l14_playerheads').raw(259)[:128]
MADE='/home/claude/pf/' # portrait_render.py's, for scans without a picture
def tex(h,i):
    im=Image.open(i).convert('RGBA') if isinstance(i,str) else pic(h.raw(i)); assert im.size==(512,512); a=np.asarray(im)
    return HEAD+etcpak.compress_bc3(a.tobytes(),512,512)
def pack2(d,new):
    es=big(d); first=min(e[0]<<sh for _,e,sh,_ in es); out=bytearray(d[:first]); left=dict(new)
    for k,(nm,e,sh,fl) in sorted(enumerate(es),key=lambda x:x[1][1][0]):
        al=1<<sh; out+=b'\0'*(-len(out)%al); o=len(out)
        if nm in left: x,full=left.pop(nm); out+=x; struct.pack_into('>3I',out,48+16*k,o>>sh,len(x),full)
        else: x=d[e[0]<<sh:(e[0]<<sh)+(e[1] or e[2])]; out+=x; struct.pack_into('>3I',out,48+16*k,o>>sh,e[1],e[2])
    assert not left; out+=b'\0'*(-len(out)%16); struct.pack_into('>Q',out,24,len(out)); return bytes(out)
def build(old,new,jobs,out):
    q={}
    for slot,i in jobs.items(): x=tex(new,i); q[f'{slot}.texture']=(rp(x),len(x))
    d=pack2(old.d,q); open(out,'wb').write(d); print(out,len(old.d),'->',len(d),len(q))
def season(outdir,dbp='/home/claude/roster/out/database/nba_ng_db'):
    """players and coaches of the season; writes the new numbers into the database"""
    R_='/home/claude/roster/'; D=DB(dbp+'.db',dbp+'-meta.xml'); B=DB(R_+'db/19_fe_fix_demo.big_nba_ng_db.db',R_+'db/19_fe_fix_demo.big_nba_ng_db-meta.xml'); pl=json.load(open(R_+'out/plan.json'))
    # 5200 (John Holland) carries Ekpe Udoh's number in LIVE 19: no picture rather than the wrong man
    old=Heads('l14_playerheads'); new=Heads('l19_playerheads'); P=D.rows('wwe_nba_player'); ix={r['player_code']:i for i,r in enumerate(P)}; P19={r['player_code']:r for r in B.rows('wwe_nba_player')}
    F={f[0]:f for f in D.t['wwe_nba_player']['f']}; rows={m['row'] for m in pl}; A=DB(R_+'db/14_patch.big_nba_ng_db.db',R_+'db/14_patch.big_nba_ng_db-meta.xml'); own={r['player_code']:r['player_portraitid'] for r in A.rows('wwe_nba_player')} # LIVE 14's own number of each man
    keep={r['player_portraitid'] for r in P if r['player_code'] not in rows}|{0}|{own[m['id']] for m in pl if own.get(m['id'],0)>0 and (P19[m['id']]['player_portraitid']<=0 or P19[m['id']]['player_portraitid']>=len(new.b) or m['id']==5200)}; jobs={}; todo=[]; none=[]
    for m in pl:
        i=P19[m['id']]['player_portraitid']
        if i<=0 or i>=len(new.b) or m['id']==5200: none.append(m['name']); continue
        s=own.get(m['id'],0)
        if s>0 and s not in jobs: jobs[s]=i; assert D.put('wwe_nba_player',ix[m['row']],F['player_portraitid'],s)
        else: todo.append((m,i))
    free=[k for k in range(len(old.b)-1,0,-1) if k not in keep and k not in jobs]
    for m,i in todo: s=free.pop(0); jobs[s]=i; assert D.put('wwe_nba_player',ix[m['row']],F['player_portraitid'],s)
    left=[]
    for n in none:
        m=next(x for x in pl if x['name']==n); f=f"{MADE}out_{m['src']}.png"
        if own.get(m['id'],0)<=0 and m['src'] and os.path.exists(f): s=free.pop(0); jobs[s]=f; assert D.put('wwe_nba_player',ix[m['row']],F['player_portraitid'],s); continue
        left.append(n); assert D.put('wwe_nba_player',ix[m['row']],F['player_portraitid'],own.get(m['id'],0))
    build(old,new,jobs,outdir+'/playerheads.big'); print('no portrait in LIVE 19:',len(none),'without any:',len(left))
    oc=Heads('l14_coachheads'); nc=Heads('l19_coachheads'); cb={r['coach_code']:r for r in B.rows('wwe_nba_coach')}; tb={r['team_code']:cb[r['coach_code']] for r in B.rows('wwe_nba_coach_coaches_team') if r['coach_code'] in cb}
    C=D.rows('wwe_nba_coach'); ci={r['coach_code']:i for i,r in enumerate(C)}; fa=[f for f in D.t['wwe_nba_coach']['f'] if f[0]=='coach_assetid'][0]; cj={}
    for r in D.rows('wwe_nba_coach_coaches_team'):
        if r['team_code']<30 and r['coach_code'] in ci:
            i=tb[r['team_code']]['coach_assetid']; k=ci[r['coach_code']]
            if i: s=C[k]['coach_assetid']; cj[s]=i
            else: assert D.put('wwe_nba_coach',k,fa,0); print('no picture:',C[k]['coach_lastname'])
    build(oc,nc,cj,outdir+'/coachheads.big')
    return D
def mips(im,n):
    """compressed picture with n sizes"""
    o=b''; W,H=im.size
    # colour of see-through parts must not bleed in when shrinking
    a=np.asarray(im).astype('f4'); p=a.copy(); p[...,:3]*=a[...,3:]/255
    for k in range(max(n,1)):
        w,h=max(W>>k,1),max(H>>k,1); q=p
        if k: q=np.dstack([np.asarray(Image.fromarray(p[...,c]).resize((w,h),Image.BOX)) for c in range(4)])
        al=q[...,3:]; r=np.where(al>0,q[...,:3]*255/np.maximum(al,1e-3),0 if k else a[...,:3]); r=np.concatenate([r,al],-1).clip(0,255).round().astype('u1')
        r=np.pad(r,((0,-h%4),(0,-w%4),(0,0)),'edge'); o+=etcpak.compress_bc3(np.ascontiguousarray(r).tobytes(),r.shape[1],r.shape[0])
    return o
def fitted(im,most=432):
    """wide marks a little smaller: on the score bar they would touch the letters"""
    b=im.getchannel('A').point(lambda v:255*(v>40)).getbbox(); k=most/(b[2]-b[0])
    if k>=1: return im
    p=np.asarray(im).astype('f4').copy(); p[...,:3]*=p[...,3:]/255; W,H=im.size; w,h=round(W*k),round(H*k); q=np.dstack([np.asarray(Image.fromarray(p[...,c]).resize((w,h),Image.LANCZOS)) for c in range(4)]); q[...,:3]*=255/np.maximum(q[...,3:],1); o=np.zeros((H,W,4),'u1'); o[(H-h)//2:(H-h)//2+h,(W-w)//2:(W-w)//2+w]=q.clip(0,255).round(); return Image.fromarray(o,'RGBA')
def logos(outdir):
    """today's team marks (LIVE 19's flat set) in both logo sets; places 0-29 are the teams, 30-33 and 37-40 conferences and playoffs, 41 the league"""
    new=Heads('l19_teamlogos')
    for w in('teamlogos','teamlogos3d'):
        old=Heads('l14_'+w); q={}
        for i in list(range(30))+[30,31,32,33,36,37,38,39,40,41]:
            h=old.raw(i); W,H,f,m,o=D_.dds(h); im=fitted(pic(new.raw(i)).resize((W,H),Image.LANCZOS)) if i<30 else pic(new.raw(i)).resize((W,H),Image.LANCZOS); x=h[:128]+mips(im,m); assert f=='DXT5' and len(x)==len(h),(i,len(x),len(h)); q[f'{i}.texture']=(rp(x),len(x))
        d=pack2(old.d,q); open(f'{outdir}/{w}.big','wb').write(d); print(w,len(old.d),len(d))
CITY='hawks celtics nets bobcats bulls cavaliers mavericks nuggets pistons warriors rockets pacers clippers lakers grizzlies heat bucks timberwolves hornets knicks thunder magic 76ers suns trailblazers spurs kings raptors jazz wizards'.split() # LIVE 19's picture order; LIVE 14 names Charlotte bobcats and New Orleans hornets
WHERE={'home_side':0,'roadjersey':1,'secondhome':2,'secondaway':3,'nochelatina':4,'stpatricksday':5,'hardwoodclassic':6,'christmas':9,'hardwoodclassic2':10,'pride':11}
def jerseys(outdir,log,gear):
    """the picture of each converted uniform; gear: (LIVE 14 team name, jersey code) -> number of the picture"""
    old=Heads('l14_teamjerseys'); new=Heads('l19_teamjerseys'); q={}; miss=[]
    for l in open(log):
        _,a,b=l.rstrip('\n').split('\t'); t,s=a.split('_',1); 
        if s=='secondroad': s='secondaway'
        i=gear.get((t,WHERE[s])); c=b.lower(); k=6 if 'classic' in c or 'hwc' in c else 3 if 'alt2' in c else 2 if 'alt1' in c or 'stmt' in c else 1 if 'road' in c or 'icon' in c else 0
        j=1+21*CITY.index(t)+k; im=pic(new.raw(j)); u=np.asarray(im)[200:800:20,100:400:20,:3].reshape(-1,3).mean(0); ph=u[0]>200 and u[1]<60 and u[2]>200
        if not i or i>=len(old.b) or ph: miss.append((a,b,i,j,'no picture in LIVE 19' if ph else 'no place in LIVE 14')); continue
        h=old.raw(i); W,H,f,m,o=D_.dds(h); x=h[:128]+mips(im.resize((W,H),Image.LANCZOS),m); assert len(x)==len(h); 
        if f'{i}.texture' in q: miss.append((a,b,i,j,'same place twice')); continue
        q[f'{i}.texture']=(rp(x),len(x))
    d=pack2(old.d,q); open(f'{outdir}/teamjerseys.big','wb').write(d); print('teamjerseys',len(q),len(old.d),len(d)); [print('  ',m) for m in miss]
    return set(q)

def gear(D,A):
    nm={r['team_code']:r['team_teamname'].lower().replace(' ','') for r in A.rows('wwe_nba_team') if r['team_code']<30}; return {(({'pelicans':'hornets'}.get(nm[r['team_code']],nm[r['team_code']])),r['teamgearjersey_code']):r['teamgearjersey_imageid'] for r in D.rows('wwe_nba_teamgear') if r['team_code']<30}
if __name__=='__main__': # out folder: fe/swappables files; the database of the season gets the pictures' numbers
    o='/home/claude/fe/out/sw'; D=season(o); D.save('/home/claude/roster/out/database/nba_ng_db.db'); A=DB('/home/claude/roster/db/14_patch.big_nba_ng_db.db','/home/claude/roster/db/14_patch.big_nba_ng_db-meta.xml')
    logos(o); jerseys(o,U.replace('assets/','new/')+'uniforms.tsv',gear(D,A))
