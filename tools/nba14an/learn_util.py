import numpy as np; from chk import A
FN=[n for n in A[0].values() if n.startswith('FingerPoser.')]
def logq(q):
    q=q*np.where(q[...,3:]<0,-1,1); s=np.linalg.norm(q[...,:3],axis=-1,keepdims=True); return q[...,:3]*np.where(s>1e-8,2*np.arctan2(s,q[...,3:])/np.maximum(s,1e-8),2)
