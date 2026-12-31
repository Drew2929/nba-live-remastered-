import sys
from dof import *; from vbr import *; from show import *
A=table('r14.pk'); B=table('r18.pk'); print(len(A[0]),len(B[0]))
def base(path):
    for e,T,t,b in kinds(open(path,'rb').read()):
        if t['name']=='VbrAnimationAsset':
            F=[f for f in t['fields'] if f['name']=='__base'][0]; o,=struct.unpack_from(e+'Q',b,32+F['off']); a=[x for x in T.values() if x['name']=='AnimationAsset'][0]; yield val(e,T,a,b,o+32)
if __name__=='__main__':
    g=next(base('x/14_proxybank_shot_brooklopez.cba')); print(g)
    g8=next(base('x/19_proxybank_shot_brooklopez.cba')); print(g8)
    c14=A[2].get(gid(g['ChannelToDofAsset'])); print(len(c14)); print([(i,A[0].get(i)) for i in c14[:57]]); print([A[0].get(i) for i in c14[57:]])
