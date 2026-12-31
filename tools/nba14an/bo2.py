import pickle,collections,numpy as np
R=pickle.load(open('bo.pk','rb')); 
def bo(T): return {x[5]:(x[2],x[3],x[4]) for q in T[:1] for x in q[1] if 'BranchOut' in x[0] and x[5]}
g=collections.defaultdict(list)
for n,m,d,s,a,b,t4,t8 in R:
    if d>=4 or not t4 or not t8: continue
    A,B=bo(t4),bo(t8); k='_'.join(n.split('_')[:2]).lower() if not n.lower().startswith(('rec','11rec','10_rec')) else 'REC'
    for c in set(A)&set(B): g[(k,c)].append((A[c][0],B[c][0],t4[0][0] or 0,a,b,A[c][2],B[c][2],n))
print('exit moments (60ths of a second) for the same take: LIVE 14 / LIVE 18')
for (k,c),v in sorted(g.items(),key=lambda x:-len(x[1]))[:46]:
    a=np.array([x[0] for x in v]);b=np.array([x[1] for x in v]); L=np.array([x[2] for x in v]); print('%-26s %-22s %4d  14: %5.1f  18: %5.1f  of %5.1f  earlier in %3d later in %3d same %3d'%(k,c,len(v),a.mean(),b.mean(),L.mean(),(b<a-1).sum(),(b>a+1).sum(),(abs(b-a)<=1).sum()))
for n in ('rec_stand2run_','PhysDrb_FirstStep_MdSkill_MdGrd'):
    for r in R:
        if r[0].lower().startswith(n.lower()) and r[2]<4: print(r[0],r[4],r[5],bo(r[6]),'\n   18:',bo(r[7])); break
