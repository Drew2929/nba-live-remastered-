import sys; from enc import *
for f in sys.argv[1:]:
    d=open(f,'rb').read(); keep={}
    def ch(v):
        q,V,fl=decode(v); r=encode(q,V,fl); keep[v['__name']]=(q,V,fl,sum(v['FrameBlockSizes'])); return r
    n=rewrite(d,ch); open('/tmp/n.cba','wb').write(n)
    same=rewrite(d,lambda v:None); print(f,len(d),len(n),'untouched copy equal',same==d)
    import vbr
    for v in vbr.clips('/tmp/n.cba'):
        q,V,fl=decode(v); a=keep[v['__name']]; dq=2*np.degrees(np.arccos(np.clip(abs(np.sum(q*a[0],axis=2)),0,1))); print('  ',v['__name'],'worst joint error %.3f deg'%dq.max(),'worst place %.4f'%abs(V-a[1]).max(),'float %.4f'%abs(fl-a[2]).max(),a[3],sum(v['FrameBlockSizes']))
