from dof import table; from chk import A,B; import numpy as np
C=table('r19.pk')
def rest(G):
    inv={v.split('.',1)[1]:k for k,v in reversed(list(G[0].items())) if '.' in v}; R={}
    for n,p in G[3]: R[n]=(G[1].get(inv.get(n+'.t')),G[1].get(inv.get(n+'.q')),G[3][p][0] if p>=0 else None)
    return R
a,b,c=rest(A),rest(B),rest(C)
if __name__=='__main__':
    W=['Hips','Spine','Spine1','Spine2','Spine3','Neck','Head','LeftShoulder','LeftArm','LeftForeArm','LeftHand','LeftUpLeg','LeftLeg','LeftFoot','LeftToeBase','RightShoulder','RightArm','RightForeArm','RightHand','RightUpLeg','RightLeg','RightFoot']
    f=lambda x:None if x is None else np.round(np.array(x,float),3).tolist()
    for w in W: print('%-13s'%w,'14',f(a.get(w,(None,)*3)[0]),a.get(w,(0,0,'-'))[2],'| 19',f(c.get(w,(None,)*3)[0]),c.get(w,(0,0,'-'))[2],'| rot',f(a.get(w,(None,)*3)[1]),f(c.get(w,(None,)*3)[1]))
