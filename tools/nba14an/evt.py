from dq import *
def ballworld(c):
    q=c.by['AITrajectory.q'];t=c.by['AITrajectory.t']; return t+move_qr(q,c.by['BallEffectorAux.t'])
from fk import qr as move_qr
J_=np.array([-1,-1,-1,1.])
def rel0(c,p): q=c.by['AITrajectory.q'][0]; return move_qr(np.tile(q*J_,(len(p),1)),p-c.by['AITrajectory.t'][0]*np.array([1,0,1]))
def events(c):
    on=hold(c); F=len(on); con=[i for i in range(F) if on[i] and (i==0 or not on[i-1]) and on[min(i+1,F-1)]]
    h=c.by['BallEffectorAux.t'][:,1]; b=[]
    for i in range(F):
        if h[i]<.9 and h[i]==h[max(0,i-3):i+4].min() and (not b or i-b[-1]>5): b.append(i)
    return con,b,on
if __name__=='__main__':
    from bo import *
    cnt=0; E1=[];
    for n in [n for n in names if '_Stop_' in n][:14]:
        c=clip(Dd[A14[n][0][0]],A); T=tags(X,W,n); con,b,on=events(c); P=rel0(c,ballworld(c)); 
        print(n[8:50],'L',T[0][0],'F',len(c.q),'seqs',len(T),'con',con,'bounce',b); 
        for t in sorted(T[0][1],key=lambda t:t[2] or 0):
            v=X.v(bytes.fromhex(t[6])); us=len(W[bytes.fromhex(t[6])])
            if t[0]=='BBallBoneMarkerTag': f=min(int(round(t[2]/2)),len(P)-1); print('   ',v['MarkerID'],t[2]/2,'pos',[round(v['Pos'][k],2) for k in 'xyz'],'mine',P[f].round(2).tolist(),'users',us)
            elif cnt<3: print('   ',t[0],t[2],t[3],t[5],{k:v[k] for k in('Hand','Distance','Height','Angle','ReachIndex','DeltaIndex','Orientation','IKActive') if k in v},'users',us)
        cnt+=1
