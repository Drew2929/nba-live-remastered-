# The joints of the face (eyes, lids, brows, lips, cheeks) go where LIVE 19 has them on this head. They had stayed where the head it replaced had them:
# eyeballs came out of their holes when somebody looked aside, lids and lips folded in the wrong place.
import sys,os; H=os.path.expanduser('~/'); sys.path[:0]=[H+'w19/conv',H+'w19']
import batch2; from batch2 import *
def sk(x): a=x.index(b'NTKS'); return a,struct.unpack_from('<I',x,a+8)[0]
def names(x,a):
    n=struct.unpack_from('<I',x,a+16)[0]; o=a+24; r=[]
    for i in range(n): e=x.index(b'\0',o); r.append(bytes(x[o:e]).decode()); o=e+5
    return r,o-4
def table(x):
    a,l=sk(x); r,o=names(x,a); n=len(r); return r,o,np.frombuffer(bytes(x[o:o+64*n]),'<f4').reshape(n,4,4)
from convert import pack
import glob,time
D='season18/gameexplorer/'; K='old/heads-before-joints/'; LOG='new/joints.txt'
inv=lambda M:np.linalg.inv(M)[3,:3]
def face14():
    """the joints that differ from head to head in LIVE 14 itself"""
    T=[]
    for h in ('amundsonlouis','hardenjames','pittmandexter','jameslebron'):
        b=get.read(get.G14,get.big14(h)); a={q.lower():b[o:o+s] for q,o,s in entries(b)}; n,_,A=table(unchunk(a[f'{h}_head_lod0_model.mcd'])); T.append(A)
    return n,[i for i in range(len(n)) if any(not np.allclose(T[0][i],x[i],atol=1e-6) for x in T[1:])]
def offs(x):
    a=x.index(b'FOPF'); n=struct.unpack_from('<I',x,a+16)[0]; o=a+24; r={}
    for i in range(n): e=x.index(b'\0',o); r[bytes(x[o:e]).decode()]=(e+1,np.frombuffer(bytes(x[e+1:e+13]),'<f4').astype('f8')); o=e+21
    return r
PARENT={}
def one3(h,src,N,F):
    p=[f for f in FILES if os.path.basename(f).lower()==f'player_{h}_bigfile.big'][0]; b=open(p,'rb').read(); E={q.lower():(q,b[o:o+s]) for q,o,s in entries(b)}; new={}; keep={}; moved=[]
    batch2.A_.NOSTRANDS=False; d=cap(src) if src.startswith('cap_male') else {k:unchunk(get.read(get.G19,e)) for k,e in get.set19(src).items()}
    n19,_,B=table(d[f'{src}_head_lod0_model.mcd']); at={n:inv(B[i].astype('f8')) for i,n in enumerate(n19)}
    was=np.load(K+h+'.npz') if os.path.exists(K+h+'.npz') else None
    for l in range(6):
        f=f'{h}_head_lod{l}_model.mcd'
        if f not in E: continue
        x=bytearray(was[f].tobytes() if was is not None and f in was else unchunk(E[f][1])); x0=bytes(x)
        if b'NTKS' not in x: continue
        n,o,A=table(x); assert n==N; A=A.astype('f8').copy(); P=np.array([inv(A[i]) for i in F]); Q=np.array([at.get(N[i],[np.nan]*3) for i in F]); ok=~np.isnan(Q[:,0]); assert ok.sum()>50
        for k in np.where(~ok)[0]: w=1/(np.linalg.norm(P[ok]-P[k],axis=1)+.02)**2; w/=w.sum(); Q[k]=P[k]+(w[:,None]*(Q-P)[ok]).sum(0)
        assert np.linalg.norm(Q-P,axis=1).max()<.35,(h,np.linalg.norm(Q-P,axis=1).max())
        for i,q in zip(F,Q): A[i][3,:3]=-q@A[i][:3,:3]
        x[o:o+64*len(n)]=A.astype('<f4').tobytes()
        # and where the game's own bones put them: their place as seen from the bone they hang on
        A0=table(x0)[2].astype('f8')
        for k,(w0,v) in offs(x0).items():
            i=N.index(k); at0=np.r_[inv(A0[i]),1]
            if k not in PARENT: er=[np.abs((at0@A0[j])[:3]-v).max() if j!=i else 9 for j in range(len(N))]; PARENT[k]=int(np.argmin(er))
            j=PARENT[k]; assert np.abs((at0@A0[j])[:3]-v).max()<2e-4,(h,k,N[j],np.abs((at0@A0[j])[:3]-v).max())
            x[w0:w0+12]=(np.r_[inv(A[i]),1]@A[j])[:3].astype('<f4').tobytes()
        new[E[f][0]]=chunk(bytes(x)); keep[f]=x0; moved=np.linalg.norm(Q-P,axis=1)*12
    if was is None: np.savez_compressed(K+h+'.npz',**{k:np.frombuffer(v,'u1') for k,v in keep.items()})
    out=pack(b,new); got={q.lower():out[o:o+s] for q,o,s in entries(out)}; assert set(got)==set(E) and all(got[k]==E[k][1] for k in got if k not in keep)
    open(p+'.part','wb').write(out); os.replace(p+'.part',p); return f'{len(new)} models, joints moved {np.median(moved):.2f} (most {moved.max():.2f}) inches'
if __name__=='__main__':
    os.makedirs(K,exist_ok=True); FILES=glob.glob(D+'*'); w,n,sec=int(sys.argv[1]),int(sys.argv[2]),float(sys.argv[3]); only=sys.argv[4:]; end=time.time()+sec; N,F=face14(); print(len(F),'joints')
    done=set(l.split('\t')[0] for l in open(LOG)) if os.path.exists(LOG) else set()
    for l in [l.rstrip('\n').split('\t') for l in open('new/cards.txt',encoding='utf8')][w::n]:
        if l[0] in done or (only and l[0] not in only): continue
        if time.time()>end: print('more'); break
        try: r='OK\t'+one3(l[0],l[1],N,F)
        except Exception as e: r='FAILED\t'+repr(e)[:200]
        open(LOG,'a').write(f'{l[0]}\t{l[2]}\t{r}\n')
        if only or r[0]=='F': print(l[2],r)
