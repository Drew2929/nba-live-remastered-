from chk import *; import numpy as np
print('rest pose, angle between the two games per joint')
N={v:k for k,v in A[0].items()}; M={v:k for k,v in B[0].items()}
for n in N:
    if n.endswith('.q') and n in M and n.split('.')[0] in('Torso','LArmRig','RArmRig','Head','HipsRig','LLegRig','RLegRig','CenterOfMassRig','LHandAuxRig','BallAuxRig','LIKRig','TrajectoryRig'):
        a,b=A[1].get(N[n]),B[1].get(M[n])
        if a and b: print('%-34s same id %s  %.1f deg'%(n,N[n]==M[n],np.degrees(2*np.arccos(min(1,abs(np.dot(a,b)))))),end=' | ')
print()
for f in ('x18/proxybank_shot_brooklopez.cba','x18/proxybank_shot_stephencurry_jumpshot_only.cba','x18/proxybank_shot_alleniverson.cba'):
    for v,g in zip(clips(f),base(f)):
        k=gid(g['ChannelToDofAsset']); c=B[2].get(k); print(f,v['__name'],v['NumKeys'],[v[x] for x in('QuaternionCount','Vector3Count','FloatCount','ConstQuaternionCount','KeyTimeSize')],k,len(c) if c else None)
        if c and v['QuaternionCount']+v['Vector3Count']+v['FloatCount']>=99: miss=[A[0][i] for i in A[2][(1783791838,44377,52966,(38,29,190,174,185,80,243,239))] if i not in c and 'Finger' not in A[0][i]]; print('  missing:',miss)
