# LIVE 19's created hair style 11 with its strands (they had been left out while strands were still drawn wrong). Only the hair files change.
import sys,os,time,shutil,json; H=os.path.expanduser('~/'); sys.path[:0]=[H+'w19/conv',H+'w19']
import batch2; from batch2 import *; from convert import pack; from bigadd import pack_add; from convert import texture; from mcd import Model
D='season18/gameexplorer/'; K='old/hair11-before/'; os.makedirs(K,exist_ok=True); jobs={j[0]:j for j in json.load(open('season18/jobs.json'))}
for l in open('new/cards.txt',encoding='utf8'):
    f=l.rstrip('\n').split('\t'); h=f[0]
    if not f[1].startswith('cap_male_11-h1c'): continue
    if sys.argv[1:] and h not in sys.argv[1:]: continue
    try:
        p=D+f'player_{h}_bigfile.big'; old=K+f'player_{h}_bigfile.big'
        if not os.path.exists(old): shutil.copyfile(p,old)
        b=open(old,'rb').read(); E={q.lower():(q,b[o:o+s]) for q,o,s in entries(b)}; src=f[1].replace('h1c','h2')
        big=get.read(get.G14,get.big14(h)); d14={n.lower():unchunk(big[o:o+s]) for n,o,s in entries(big)}; add=(jobs.get(h,[0,0,0,False])+[False])[3]
        tint=src.split('-')[2]; A_.NOSTRANDS=False; d19=cap(src); short=cap('cap_male_1-h1-'+tint); A_.NOSTRANDS=False
        d19={k:x for k,x in d19.items() if '_hair' not in k}; d19.update({k.replace('cap_male_1-h1-'+tint,src):x for k,x in short.items() if '_hair' in k})
        new,rep,chk=anyone(h,d14,src,dict(d19),SPARE,KIT if add else None)
        new={k.lower():x for k,x in new.items() if '_hair' in k}; mdl=bytearray(new[f'{h}_hair_lod0_model.mcd']); m=Model(mdl); mt=materials(bytes(mdl)); k0=[i for i,x in enumerate(mt) if 'cap' not in x.lower()]; print(f[2],mt,[len(m.arrays(k)['p0']) for k in range(len(m.index))],add,end=' ')
        if len(k0)==1:
            T=m.arrays(k0[0])['t0']; Z=[]
            for part,x0 in (('hair',0.),('beard',.5)):
                g=d19.get(f'{src}_{part}_lod0_model.mcd')
                if g is None: continue
                q=Model(g); nm=materials(g)
                for k in range(len(q.index)):
                    if 'cap' in nm[k].lower(): continue
                    z=np.clip(q.arrays(k)['t0'].astype('f4'),.004,.996); Z.append(np.stack([x0+z[:,2]*.5,z[:,3]],1))
            Z=np.concatenate(Z); assert len(Z)==len(T),(len(Z),len(T)); T[:,2:4]=Z; mdl=bytes(m.d)
            for l in range(6):
                if f'{h}_hair_lod{l}_model.mcd' in new: new[f'{h}_hair_lod{l}_model.mcd']=mdl
            a=im(new[f'{h}_haircards_sshift.gnf']).copy(); W=a.shape[1]//2
            for z in (0,1): x=a[:,z*W:(z+1)*W]; s=x[...,0].copy() if x[...,3].min()>=250 else x[...,3].copy(); x[...,0]=x[...,1]=0; x[...,2]=x[...,3]=s
            new[f'{h}_haircards_sshift.gnf']=texture(a,LIKE,'')
        miss=[k for k in new if k not in E]; out=(pack_add if miss else pack)(b,{(E[k][0] if k in E else k):chunk(x) for k,x in new.items()}); got={q.lower():unchunk(out[o:o+s]) for q,o,s in entries(out)}; assert all(got[k]==(new[k] if k in new else unchunk(E[k][1])) for k in got) and set(got)==set(E)|set(new)
        open(p+'.part','wb').write(out); os.replace(p+'.part',p); print('OK',miss)
    except Exception as e: print(f[2],'FAILED',repr(e)[:300])
