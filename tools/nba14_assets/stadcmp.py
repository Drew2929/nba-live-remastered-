"""which pictures of LIVE 14's arenas changed by 2018: stadcmp.py SECONDS -> ~/w19/std/<team>.json + thumbs"""
import sys,os,re,json,time; H=os.path.expanduser('~/'); sys.path[:0]=[H+'w19/conv',H+'w19']; T0=time.time()
import numpy as np, get, gnf; from outfit import *
from PIL import Image
S14=get.index('l14.tsv',r'gameexplorer/stadium_(\w+)_bigfile\.big$'); I=get.index('l19.tsv',r'gameexplorer/([\w\-\. ]+\.gnf)$'); D=H+'w19/std/'
done=json.load(open(D+'done.json')) if os.path.exists(D+'done.json') else {}
for t,e in sorted(S14.items()):
    big=None
    for n,o,s in (entries(big:=get.read(get.G14,e[0])) if not done.get('.'+t) else []):
        k=n.lower()
        if k in done or not k.endswith('.gnf') or re.search(r'^lm_|_lm|lightmap|norm|spec|cube|court_|court\.|adboard|stanchion|scratch|_n\.|_s\.|ao\.',k): continue
        if time.time()-T0>float(sys.argv[1]): json.dump(done,open(D+'done.json','w')); print('time',t,len(done)); sys.exit()
        if k not in I: done[k]=[t,'none']; continue
        try:
            a=np.clip(np.asarray(gnf.load(unchunk(big[o:o+s]))[0]),0,255).astype('u1'); b=np.clip(np.asarray(gnf.load(unchunk(get.read(get.G19,max(I[k],key=lambda e:get.R19.get(e[0],-1)))))[0]),0,255).astype('u1')
        except Exception as x: done[k]=[t,'bad '+repr(x)[:40]]; continue
        f=lambda z: np.asarray(Image.fromarray(z[...,:3]).resize((128,128),3)).astype('f4')
        x,y=f(b),f(a); r=[np.corrcoef(x[...,c].ravel()+np.random.rand(16384)*.5,y[...,c].ravel()+np.random.rand(16384)*.5)[0,1] for c in range(3)]
        done[k]=[t,round(float(np.mean(r)),3),round(float(abs(x-y).mean()),1),a.shape[:2],b.shape[:2]]
        if np.mean(r)<.97 and min(a.shape[:2])>=128: W=np.hstack([y,x]).astype('u1'); Image.fromarray(W).save(D+k[:-4]+'.png')
    done['.'+t]=1
json.dump(done,open(D+'done.json','w')); print('all',len(done))
