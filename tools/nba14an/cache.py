"""Unpack the paired clips of both games once; keep them as arrays."""
import sys,os,pickle,time,struct,multiprocessing as mp; from fk import *; from show import kinds,val
U='/mnt/user-data/uploads/nba-live-14/lab14/an/'
def recs(path):
    for e,T,t,b in kinds(open(path,'rb').read()):
        if t and t['name']=='VbrAnimationAsset':
            F=[f for f in t['fields'] if f['name']=='__base'][0]; o,=struct.unpack_from(e+'Q',b,32+F['off']); a=[x for x in T.values() if x['name']=='AnimationAsset'][0]
            k=val(e,{**T},{**t,'fields':[f for f in t['fields'] if f['name'] in('__guid','__key')]},b,32); g=k.get('__key') or k.get('__guid')
            key='%016x'%(g['Data1']&(2**64-1)) if len(g)==1 else '%08x%04x%04x'%(g['Data1'],g['Data2'],g['Data3'])+bytes(g['Data4']).hex()
            yield key,(e,T,t,b,o,a)
def one(r,G):
    e,T,t,b,o,a=r; v=val(e,T,t,b,32); g=val(e,T,a,b,o+32); q,V,f=decode(v); ids=G[2].get(gid(g['ChannelToDofAsset']))
    return dict(name=v['__name'],q=q.astype('f4'),V=V.astype('f4'),f=f.astype('f4'),ids=list(ids) if ids else None,trim=g['TrimOffset'],end=g['EndFrame'],bytes=len(b),add=g.get('Additive',0))
def work(a):
    path,want,G,out=a; R={}
    for k,r in recs(path):
        if k in want:
            try: R[k]=one(r,G)
            except Exception as x: R[k]=repr(x)[:200]
    pickle.dump(R,open(out,'wb')); return path.split('/')[-1],len(R),sum(isinstance(x,str) for x in R.values())
if __name__=='__main__':
    A14=pickle.load(open(U+'c14.pk','rb')); B18=pickle.load(open(U+'c18.pk','rb')); M=pickle.load(open('pairs.pk','rb')); os.makedirs('ca',exist_ok=True)
    w4={A14[n][0][0] for n in M}; w8={B18[n][0][0] for n in M.values()}; L=[(U+'x18/common_clip%d.cba'%i,w8,B,'ca/18_%d.pk'%i) for i in range(10)]+[(U+'x14/%s.cba'%n,w4,A,'ca/14_%s.pk'%n) for n in('common_clip','common')]
    t=time.time(); print(len(w4),len(w8),flush=True)
    with mp.Pool(2) as p:
        for r in p.imap_unordered(work,L[::-1]): print(r,round(time.time()-t),flush=True)
