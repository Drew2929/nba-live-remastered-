from drb import *
rows=pickle.load(open('drbrows.pk','rb')); 
def settle(c,b,e):
    y=yaw(c); v=speed(c); s=lambda i:v[max(0,i-2):i+3].mean(0); i=min(int(round(e)),len(y)-1); a,z=s(b),s(i)
    na,nz=np.linalg.norm(a),np.linalg.norm(z); dirn=np.degrees(np.arccos(np.clip(a@z/(na*nz+1e-6),-1,1))) if min(na,nz)>2 else 0
    return abs(np.degrees(y[b]-y[i])),dirn,abs(na-nz)
if __name__!="__main__": rows=[]
new={}; tot=collections.defaultdict(list)
for n,e,B_,L,ea,g,near in rows:
    c=clip(Dd[A14[n][0][0]],A); k=n.split('_')[1]
    if near is None or abs(e-near)>8: tot[k].append((e,e)); continue
    pick=e; off=e-near
    for b in B_:
        if b<14 or b>=near-3: continue
        dy,dd,dv=settle(c,b,e)
        if dy<22 and dd<25 and dv<4: pick=b+off; break
    tot[k].append((e,pick))
    if pick<e: new[n]=(g,e*2,pick*2)
for k,v in tot.items(): v=np.array(v); print(k,len(v),'%.2f -> %.2f s'%(v[:,0].mean()/30,v[:,1].mean()/30),'moved',(v[:,1]<v[:,0]).sum())
if __name__=="__main__": pickle.dump(new,open('drbnew.pk','wb'))
