"""Every picture of LIVE 14's front end that shows the EA sign: matched by shape at many sizes. easign.py L14TSV GAMEDIR TEMPLATEBIG OUT SECONDS (goes on where it stopped)"""
import sys,os,re,time,json,numpy as np,cv2
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import feb,dds
tsv,G,tb,OUT,T=sys.argv[1:6]; t0=time.time(); G=os.path.expanduser(G)
def rgb(x): a,_=dds.load(x); a=a.astype('f4'); k=a[...,3:4]/255; return (a[...,:3]*k+90*(1-k)).astype('u1')[...,::-1].copy()
t=rgb(feb.files(open(tb,'rb').read())['21.texture'])[14:114,14:114]; core=t[14:86,14:86] # the letters
TT=[(s,cv2.cvtColor(cv2.resize(core,(s,s),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY)) for s in (16,20,26,34,44,56,72,92,118,150)]
P=OUT+'.json'; R=json.load(open(P)) if os.path.exists(P) else {}
for l in open(tsv):
    f,o,z,s,n=l.rstrip('\n').split('\t'); k=f+'|'+n
    if '/fe/' not in n or not n.endswith('.big') or 'swappables' in n or k in R: continue
    if time.time()-t0>float(T): print('time',len(R)); break
    h=open(os.path.join(G,f),'rb'); h.seek(int(o)); hit=[]
    try: r=feb.files(h.read(int(s)))
    except Exception as e: R[k]=['ERR '+repr(e)[:80]]; continue
    for m,x in r.items():
        if x[:4]!=b'DDS ': continue
        try: a=rgb(x)
        except Exception as e: hit.append((m,'bad '+repr(e)[:40])); continue
        if min(a.shape[:2])<24: continue
        q=min(1,1024/max(a.shape[:2])); g=cv2.cvtColor(a if q==1 else cv2.resize(a,None,fx=q,fy=q,interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY); best=(0,)
        for s_,c in TT:
            if s_>min(g.shape): continue
            v=cv2.matchTemplate(g,c,cv2.TM_CCOEFF_NORMED); _,mx,_,p=cv2.minMaxLoc(v)
            if mx>best[0]: best=(round(mx,3),s_,p[0],p[1])
        if best[0]>.55: hit.append((m,)+best+(a.shape[1],a.shape[0]))
    R[k]=hit
json.dump(R,open(P,'w')); print(len(R)); 
