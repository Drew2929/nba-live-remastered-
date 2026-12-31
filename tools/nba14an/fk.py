"""Skeleton of the players: joint places in the world from a clip (both games have the same body)."""
import numpy as np
from chk import A,B,gid,base,clips,decode
def qm(a,b):
    x1,y1,z1,w1=np.moveaxis(a,-1,0); x2,y2,z2,w2=np.moveaxis(b,-1,0)
    return np.stack([w1*x2+x1*w2+y1*z2-z1*y2,w1*y2-x1*z2+y1*w2+z1*x2,w1*z2+x1*y2-y1*x2+z1*w2,w1*w2-x1*x2-y1*y2-z1*z2],-1)
def qr(q,v):
    t=2*np.cross(q[...,:3],v); return v+q[...,3:]*t+np.cross(q[...,:3],t)
class Clip: pass
def load(path,G):
    for v,g in zip(clips(path),base(path)):
        c=Clip(); c.name=v['__name']; c.key='%016x'%(v['__key']['Data1']&(2**64-1)) if '__key' in v else ''; c.q,c.V,c.f=decode(v); c.ids=list(G[2].get(gid(g['ChannelToDofAsset'])) or []); c.trim=g['TrimOffset']; c.end=g['EndFrame']; c.G=G; nq=c.q.shape[1]; nv=c.V.shape[1]
        c.ch={}
        for i,d in enumerate(c.ids): c.ch[d]=c.q[:,i] if i<nq else c.V[:,i-nq] if i<nq+nv else c.f[:,i-nq-nv]
        c.by={G[0].get(d,d).split('.',1)[1] if isinstance(G[0].get(d,d),str) else d:x for d,x in c.ch.items()}
        yield c
def fk(c,world=True):
    G=c.G; inv={v:k for k,v in G[0].items()}; short={}
    for n,k in inv.items(): short.setdefault(n.split('.',1)[1],k) if '.' in n else 0
    F=len(c.q); P={};Q={}
    for i,(n,p) in enumerate(G[3]):
        q=c.by.get(n+'.q'); t=c.by.get(n+'.t')
        if q is None: r=G[1].get(short.get(n+'.q')); q=np.tile(r if r else (0,0,0,1),(F,1)).astype(float)
        if t is None: r=G[1].get(short.get(n+'.t')); t=np.tile(r if r else (0,0,0),(F,1)).astype(float)
        if p<0: P[i],Q[i]=t,q
        else: P[i]=P[p]+qr(Q[p],t); Q[i]=qm(Q[p],q)
    c.P={G[3][i][0]:P[i] for i in P}; c.Q={G[3][i][0]:Q[i] for i in Q}; return c.P
