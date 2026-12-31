# Strands of hair and beards, made right: (1) every card gets its own place on the strand sheet (LIVE 19's second pair of coordinates; the head's map had
# been taken for both), (2) the strands' shape goes into alpha and blue, where LIVE 14 reads it. Always from the files kept in old/cards-before.
import sys,os,time,shutil; H=os.path.expanduser('~/'); sys.path[:0]=[H+'w19/conv',H+'w19']; w,n,sec=int(sys.argv[1]),int(sys.argv[2]),float(sys.argv[3]); only=sys.argv[4:]
import batch2; from batch2 import *; from convert import pack,texture; from mcd import Model; import gnf
D='season18/gameexplorer/'; K='old/cards-before/'; LOG='new/cards2.txt'; end=time.time()+sec
done=set(l.split('\t')[0] for l in open(LOG)) if os.path.exists(LOG) else set(); rows=[l.rstrip('\n').split('\t') for l in open('new/cards.txt',encoding='utf8') if 'a255-255' in l]
def one2(h,src):
    p=D+f'player_{h}_bigfile.big'; old=K+f'player_{h}_bigfile.big'
    if not os.path.exists(old): shutil.copyfile(p,old)
    b=open(old,'rb').read(); E={q.lower():(q,b[o:o+s]) for q,o,s in entries(b)}; g=lambda k:unchunk(E[f'{h}_{k}'][1]); new={}
    batch2.A_.NOSTRANDS=False; d19=cap(src) if src.startswith('cap_male') else {k:unchunk(get.read(get.G19,e)) for k,e in get.set19(src).items()}
    mdl=bytearray(g('hair_lod0_model.mcd')); m=Model(mdl); k0=[i for i,x in enumerate(materials(mdl)) if 'cap' not in x.lower()]
    if len(k0)!=1 or len(m.index)!=2: return 'other model',''
    T=m.arrays(k0[0])['t0']; X=[]; Z=[]
    for part,x0 in (('hair',0.),('beard',.5)):
        f=d19.get(f'{src}_{part}_lod0_model.mcd')
        if f is None: continue
        q=Model(f); nm=materials(f)
        for k in range(len(q.index)):
            if 'cap' in nm[k].lower() if k<len(nm) else k==len(q.index)-1: continue
            t=q.arrays(k)['t0']; assert t.shape[1]==4; z=np.clip(t.astype('f4'),.004,.996); X.append(np.stack([x0+z[:,0]*.5,z[:,1]],1)); Z.append(np.stack([x0+z[:,2]*.5,z[:,3]],1))
    X=np.concatenate(X); Z=np.concatenate(Z)
    if len(X)!=len(T) or not np.allclose(T[:,:2],X,atol=1e-4): return 'other strands',f'{len(X)} {len(T)}'
    T=m.arrays(k0[0])['t0']; T[:,2:4]=Z; mdl=bytes(m.d)
    a=im(g('haircards_sshift.gnf')).copy(); W=a.shape[1]//2; assert a.shape==(1024,2048,4)
    for z in (0,1):
        x=a[:,z*W:(z+1)*W]; s=x[...,0].copy() if x[...,3].min()>=250 else x[...,3].copy(); x[...,0]=x[...,1]=0; x[...,2]=x[...,3]=s
    new={E[f'{h}_haircards_sshift.gnf'][0]:chunk(texture(a,LIKE,''))}
    for l in range(6):
        f=f'{h}_hair_lod{l}_model.mcd'
        if f in E: assert unchunk(E[f][1])==g('hair_lod0_model.mcd'); new[E[f][0]]=chunk(mdl)
    out=pack(b,new); got={q.lower():unchunk(out[o:o+s]) for q,o,s in entries(out)}; assert set(got)==set(E) and all(got[q]==(mdl if '_hair_lod' in q else unchunk(E[q][1])) for q in got if not q.endswith('haircards_sshift.gnf'))
    open(p+'.part','wb').write(out); os.replace(p+'.part',p); return 'OK',f'{len(T)} points, {len(b)}->{len(out)}'
for f in rows[w::n]:
    if (f[0] in done and not only) or (only and f[0] not in only): continue
    if time.time()>end: print('more'); break
    t=time.time()
    try: r,x=one2(f[0],f[1])
    except Exception as e: r,x='FAILED',repr(e)[:200]
    open(LOG,'a').write(f'{f[0]}\t{f[2]}\t{r}\t{x}\n')
    if only or r!='OK': print(f[2],r,x,round(time.time()-t,1),flush=True)
