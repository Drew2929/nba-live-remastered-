"""LIVE 19 (and 18) partners by movement and by name for every LIVE 14 clip that is still LIVE 14's own"""
import pickle,glob,numpy as np,collections,re
def ld(p):
    L={}
    for f in glob.glob(p): L.update(pickle.load(open(f,'rb')))
    return L
L4={**ld('ft/14_*.pk'),**ld('ft19/14_*.pk')}; L9=ld('ft19/19_*.pk'); L8=ld('ft/18_*.pk'); done=set(sum((pickle.load(open(f,'rb')) for f in('batch1.pk','batch2.pk','batch3.pk')),[]))
if __name__!="__main__": raise SystemExit
print(len(L4),len(L9),len(L8),len(done)); N=list(L9); nn=np.array([L9[k]['n'] for k in N]); P=np.stack([L9[k]['pose'] for k in N]); W=np.stack([L9[k]['way'] for k in N]); Y=np.stack([L9[k]['yaw'] for k in N])
out=[]; c=collections.Counter(); same=[]
for n,x in L4.items():
    if n in done: continue
    r=nn/x['n']; I=np.flatnonzero((r>.72)&(r<1.4)); way=np.linalg.norm(np.diff(x['way'],axis=0),axis=1).sum(); far=np.linalg.norm(W[I]-x['way'],axis=2); dy=np.abs(Y[I]-x['yaw']); ok=(far.max(1)<max(1.2,.2*way))&(dy.max(1)<30)&(far[:,-1]<max(1.,.15*way))&(dy[:,-1]<15); I=I[ok]
    if not len(I): c['nobody goes that way']+=1; continue
    a=np.degrees(2*np.arccos(np.clip(np.abs((P[I]*x['pose']).sum(-1)),0,1))).mean(2); m=a.mean(1); s=np.maximum(a[:,0],a[:,-1]); k=np.argsort(m+.5*s)[:6]
    if m[k[0]]<4 and abs(nn[I[k[0]]]-x['n'])<=2: c['same take in 19']+=1; same.append(n); continue
    c['%d-%d'%(int(m[k[0]]//5)*5,int(m[k[0]]//5)*5+5)]+=1
    out.append((n,[(N[I[j]],float(m[j]),float(a[j,0]),float(a[j,-1]),int(nn[I[j]])) for j in k],x['n']))
pickle.dump((out,same),open('cm19.pk','wb')); print(c.most_common())
g=[o for o in out if o[1][0][1]<18 and max(o[1][0][2:4])<26]; print(len(g),'close',collections.Counter('_'.join(o[0].split('_')[:2]).lower() for o in g).most_common(40))
