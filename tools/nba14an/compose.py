"""LIVE 18 keeps a jump shot in two halves: a rise whose first pictures are stretched (the game speeds them up as it likes) and a landing that
begins where the ball leaves. Here: LIVE 14's own gather, the rise at its real speed, the landing in one clip; and banks of its own for every star."""
from build import *; from gd import kinds; import hashlib,struct
class C0: pass
JC=np.array([-1,-1,-1,1.])
def part(c,idx):
    """pictures idx (may lie between) of a clip, all channels"""
    idx=np.asarray(idx,float); i=np.clip(np.floor(idx).astype(int),0,len(c.q)-1); j=np.minimum(i+1,len(c.q)-1); w=idx-i; r={}
    for k,v in c.by.items():
        a,b=v[i],v[j]; W=w.reshape((-1,)+(1,)*(v.ndim-1))
        if str(k).endswith('.q') and v.ndim==2 and v.shape[1]==4: b=np.where((a*b).sum(-1,keepdims=True)<0,-b,b); y=a+(b-a)*W; y/=np.linalg.norm(y,axis=-1,keepdims=True)
        else: y=a+(b-a)*W
        r[k]=y
    return r
def join(c,r1,r2=None):
    z=C0(); z.G=c.G; z.name=c.name
    if r2 is None: z.by=dict(r1)
    else: # the landing goes on where the rise stands
        q1,t1=r1['AITrajectory.q'][-1],r1['AITrajectory.t'][-1]; dq=qm(q1,r2['AITrajectory.q'][0]*JC); n=len(r2['AITrajectory.q']); r2=dict(r2); D=np.tile(dq,(n,1))
        r2['AITrajectory.t']=qr(D,r2['AITrajectory.t']-r2['AITrajectory.t'][0])+t1; r2['AITrajectory.q']=qm(D,r2['AITrajectory.q']); z.by={k:np.concatenate([r1[k][:-1],r2[k]]) for k in r1 if k in r2}
    n=len(z.by['AITrajectory.t']); z.q=np.zeros((n,1,4)); z.V=np.zeros((n,1,3)); z.f=np.zeros((n,0)); return z
def posed(c): return np.stack([c.by[j+'.q'] for j in('LeftArm','LeftForeArm','RightArm','RightForeArm','LeftUpLeg','LeftLeg','RightUpLeg','RightLeg','Spine','Hips')],1)
from dof import table
try: C19=table('r19.pk')
except Exception as x: C19=None
SRC='s18'
PREFER={'lonzoball':'000_FINGER','alhorford':'WideLeg','kylelowry':'SideSwipe','shaunlivingston':'Livingston'}
import functools,collections
@functools.lru_cache(None)
def cands(src,bank):
    """the jump shots of a bank: short name -> its halves"""
    f='%s/proxybank_shot_%s.cba'%(src,bank)
    if not os.path.exists(f): return {}
    N=names(f); R={}
    for c in load(f,C19 if src=='s19' else B):
        n=' '.join(N.get(c.key,[])).split(' ')[0]; m=n.lower()
        if 'Hips.q' not in c.by or 'RightPalmAux.t' not in c.by or re.search('counter|1on1|dribble|loco_|fade|lean|pullup|shot_standing_base|driv|spot_?up.*move|hop',m) or not re.search('jumper|jumpshot|standing_0|straightup',m): continue
        if len(c.q)<40 and 'timewarp' not in m: continue
        base=re.sub('__p0?1$|_(timewarp(ed)?|dyn(a)?miclanding|landing|2f|2ft|jumpedited|fingerbroke|editedformomentum)','',re.sub('_+','_',m)); base=re.sub('__p0?1$|_(timewarp(ed)?|dyn(a)?miclanding|landing|2f|2ft|000|00)(?=_|$)','',base).strip('_')
        kind='W' if 'timewarp' in m else 'L' if 'landing' in m else 'J'; R.setdefault(base,{})[kind]=(c,n)
    return {b:r for b,r in R.items() if set(r)-{'L'}}
def shot18(bank,want=None):
    f=None; R=cands(SRC,bank)
    if not R: return None
    k=want if want in R else next(iter(R)); r=R[k]; W=r.get('W',(None,))[0]; L=r.get('L',(None,))[0]; J=r.get('J',(None,))[0]; S=None; nm=(r.get('J') or r.get('W'))[1]
    if J is not None: W=None
    if W is None:
        c=J or S
        if c is None: return None
        return join(c,part(c,np.arange(len(c.q)))),nm.split()[0],'whole'
    fk(W); h=np.linalg.norm(np.diff(np.hstack([W.P['Hips'],W.P['RightHand']]),axis=0),axis=1); base=np.median(h[2:20]); k=next((i for i in range(12,40) if h[i]>1.8*base+.01),25); fast=np.median(h[k:k+4]); m=max(2,int(round(h[:k].sum()/fast)))
    l=leaves(full18(W)['RightBallAux.weight']); idx=list(np.linspace(0,k,m,endpoint=False)); r1=np.array(idx+list(range(k,len(W.q))))
    if L is None: return join(W,part(W,r1)),nm.split()[0],'rise %d->%d'%(k,m)
    pw,pl=posed(W),posed(L); d=[np.degrees(2*np.arccos(np.clip(abs((pw[i]*pl[0]).sum(-1)),0,1))).mean() for i in range(len(pw))]; u=min(k,max(0,l-3)); i=max(k,u+int(np.argmin(d[u:min(len(d),l+9)]))); r1=np.array(idx+list(range(k,i+1)))
    return join(W,part(W,r1),part(L,np.arange(len(L.q)))),nm.split()[0],'rise %d->%d, landing at %d (%.0f deg)'%(k,m,i,d[i])
def clone(d,new,tag):
    """a bank of the same build with identities and a name of its own"""
    own=[]
    for e,T,t,b in kinds(d):
        F=[f for f in t['fields'] if f['name']=='__guid'][0]; own.append(b[32+F['off']:48+F['off']])
    for g in set(own): d=d.replace(g,hashlib.md5(g+tag.encode()).digest())
    m=re.search(rb'proxyBank_shot_[A-Za-z]+',d); n=('proxyBank_shot_'+new).encode()
    if len(n)<=len(m.group()): d=d[:m.start()]+n.ljust(len(m.group()),b'\0')+d[m.end():]
    return d
def shoot(tmpl,z,out,tag=None,name=None,sheets=None):
    f='s14/proxybank_shot_%s.cba'%tmpl; olds={c.name:c for c in load(f,A)}; r=full18(z); lz=leaves(r['RightBallAux.weight']); done=[]
    def ch(v):
        c=olds[v['__name']]
        if not re.search(r'(_jumper_000|_straightUp_000)',c.name) or not c.name.startswith('sig_shot'): return
        l4=leaves(c.by['RightBallAux.weight']); s=l4-lz; F=len(c.q); q,V,fl=c.q.copy(),c.V.copy(),c.f.copy(); nq,nv=q.shape[1],V.shape[1]; a=max(0,s); n=min(F-a,len(z.q)-(a-s)); src=np.arange(n)+(a-s); t=np.arange(n)+a
        w=np.clip((np.arange(n)+1)/(6 if s>0 else 5),0,1); w=w*w*(3-2*w)
        if a+n<F: w[-12:]*=1-ease(12)
        aq,at=c.by['AITrajectory.q'],c.by['AITrajectory.t']; tq,tt=r['AITrajectory.q'][src],r['AITrajectory.t'][src]; D=np.tile(qm(aq[a],tq[0]*JC),(n,1)); nt=qr(D,tt-tt[0])+at[a]; nq_=qm(D,tq)
        for i,d in enumerate(c.ids):
            nm=c.G[0][d].split('.',1)[1]
            if nm.startswith('AngleOfInterest'): continue
            x=nq_ if nm=='AITrajectory.q' else nt if nm=='AITrajectory.t' else r.get(nm)
            if x is None: continue
            if nm not in('AITrajectory.q','AITrajectory.t'): x=x[src]
            if i<nq: q[t,i]=mixq(q[t,i],x,w)
            elif i<nq+nv: V[t,i-nq]+=(x-V[t,i-nq])*w[:,None]
            else: fl[t,i-nq-nv]+=(x-fl[t,i-nq-nv])*w
        done.append((c,l4,lz,s,n,F)); return encode(q,V,fl)
    d=rewrite(open(f,'rb').read(),ch)
    if not done: return None
    if tag: d=clone(d,name,tag)
    p=out+'/proxybank_shot_%s.cba'%(name or tmpl).lower(); open(p,'wb').write(d); c,l4,lz,s,n,F=done[0]; x=[x for x in load(p,A) if x.name==c.name][0]
    if sheets is not None: sheets.append((os.path.basename(p)+' '+z.name,x))
    fk(x); return dict(l14=l4,lz=lz,shift=s,used=n,of=F,leaves=leaves(x.by['RightBallAux.weight']),jump=float(max(np.degrees(2*np.arccos(np.clip(abs((x.q[1:]*x.q[:-1]).sum(-1)),0,1))).max(0))),foot=float(np.minimum(x.P['LeftFoot'][:,1],x.P['RightFoot'][:,1]).max()))
if __name__=='__main__':
    os.makedirs('out3',exist_ok=True); S=[]
    for s in ['jaysontatum','giannisantetokounmpo','jamesharden_jumpshot_only','kevindurant_jumpshot_only','deaaronfox','jimmybutler','kristapsporzingis','andredrummond','kawhileonard','klaythompson']:
        z,n,how=shot18(s); z.name=s; print(s,n,how,len(z.q),shoot('joejohnson',z,'out3',s,s[:9],S))
    sheet(S[:5],range(0,64,4),'c1.png'); sheet(S[5:],range(0,64,4),'c2.png')
