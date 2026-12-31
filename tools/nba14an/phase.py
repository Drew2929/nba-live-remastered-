from cmpc import *
R=pickle.load(open('bo.pk','rb')); out=collections.defaultdict(list)
def ball(c,f,L=False):
    h=c.by['BallEffectorAux.t'][:,1]; f=min(max(int(round(f)),0),len(h)-1); g=min(f+1,len(h)-1); 
    p=(min(np.linalg.norm(c.by[s+'PalmAux.t'][f]) for s in('Left','Right'))) if 'LeftPalmAux.t' in c.by else 9
    return h[f],(h[g]-h[max(f-1,0)])/2*30 if not L else (h[g]-h[f])*30,p
for r in R:
    if not r[0].startswith('PhysDrb'): continue
    a=D4.get(A14[r[0]][0][0]); b=D8.get(B18[r[1]][0][0])
    if not a or not b: continue
    x,y=clip(a,A),clip(b,B); k='_'.join(r[0].split('_')[1:2])
    if 'BallEffectorAux.t' not in x.by or 'BallEffectorAux.t' not in y.by: continue
    E=lambda T:[t[2] for t in T[0][1] if 'BranchOut' in t[0] and t[5]=='End'] if T else []
    e4,e8=E(r[6]),E(r[7])
    out[k,'start'].append((*ball(x,0),*ball(y,0)))
    if e4 and e8: out[k,'exit'].append((*ball(x,e4[0]/2),*ball(y,e8[0]/2)))
for k,v in sorted(out.items()): v=np.array(v); print(k,len(v),' LIVE 14 ball height %.1f+-%.1f going %5.1f+-%4.1f hand %.1f |  18: %.1f+-%.1f going %5.1f+-%4.1f hand %.1f'%(v[:,0].mean(),v[:,0].std(),v[:,1].mean(),v[:,1].std(),np.median(v[:,2]),v[:,3].mean(),v[:,3].std(),v[:,4].mean(),v[:,4].std(),np.median(v[:,5])))
