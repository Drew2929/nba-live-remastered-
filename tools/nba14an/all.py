import sys; from chk import *
bad=0;n=0
for f in sys.argv[1:]:
    G=A if '/14_' in f or 'x14' in f else B
    for v,g in zip(clips(f),base(f)):
        try: q,V,fl=decode(v)
        except Exception as x: print('FAIL',v['__name'],repr(x)[:100]); bad+=1; continue
        c=G[2].get(gid(g['ChannelToDofAsset'])); L=abs(np.linalg.norm(q,axis=2)-1).max(); used=all(a==b for a,b in v['_used']); n+=1
        print(f.split('_')[-1][:14],v['__name'][:44],'frames',len(q),'end',g['EndFrame'],'len err %.4f'%L,used,'channels',q.shape[1]+V.shape[1]+fl.shape[1],len(c) if c else None)
print(n,'read',bad,'bad')
