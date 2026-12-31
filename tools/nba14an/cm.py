"""partners by movement for the clips without a partner by name"""
import pickle,glob,numpy as np,collections,re
L4={};L8={}
for f in glob.glob('ft/14_*.pk'): L4.update(pickle.load(open(f,'rb')))
for f in glob.glob('ft/18_*.pk'): L8.update(pickle.load(open(f,'rb')))
print(len(L4),len(L8)); N8=list(L8); n8=np.array([L8[k]['n'] for k in N8]); P=np.stack([L8[k]['pose'] for k in N8]); W=np.stack([L8[k]['way'] for k in N8]); Y=np.stack([L8[k]['yaw'] for k in N8]); hb=np.array([L8[k]['ball'] is not None for k in N8]); Bw=np.stack([L8[k]['bw'] if L8[k]['bw'] is not None else np.full(9,9.) for k in N8])
out=[]; near=collections.Counter()
for n,x in L4.items():
    r=n8/x['n']; I=np.flatnonzero((r>.75)&(r<1.35))
    way=np.linalg.norm(np.diff(x['way'],axis=0),axis=1).sum(); far=np.linalg.norm(W[I]-x['way'],axis=2); dy=np.abs(Y[I]-x['yaw']); ok=(far.max(1)<max(1.2,.2*way))&(dy.max(1)<30)&(far[:,-1]<max(1.,.15*way))&(dy[:,-1]<15); I=I[ok]
    if not len(I): near['no one goes that way']+=1; continue
    a=np.degrees(2*np.arccos(np.clip(np.abs((P[I]*x['pose']).sum(-1)),0,1))).mean(2)  # clip, sample
    m=a.mean(1); s=np.maximum(a[:,0],a[:,-1]); c=m+.5*s; k=int(np.argmin(c)); near['%d-%d deg'%(int(m[k]//5)*5,int(m[k]//5)*5+5)]+=1
    out.append((n,N8[I[k]],float(m[k]),float(a[k,0]),float(a[k,-1]),x['n'],int(n8[I[k]])))
print(near.most_common()); out.sort(key=lambda o:o[2]); pickle.dump(out,open('cm.pk','wb'))
g=[o for o in out if o[2]<18 and max(o[3],o[4])<26]; print(len(g),'close; same take <4:',sum(o[2]<4 for o in g)); print(collections.Counter('_'.join(o[0].split('_')[:2]).lower() for o in g if o[2]>=4).most_common(50))
for o in [o for o in g if o[2]>=4][::12]: print([round(v,1) if isinstance(v,float) else v for v in o])
