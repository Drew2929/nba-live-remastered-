import sys; from build import *
g=pick18(sys.argv[1]); c8,n8=g[0]; l8=leaves(full18(c8)['RightBallAux.weight'])
for b in sys.argv[2:]:
    f='s14/proxybank_shot_%s.cba'%b; olds={c.name:c for c in load(f,A)}; done=[]
    def ch(v):
        c=olds[v['__name']]
        if 'RightBallAux.weight' not in c.by or 'Dribble' in c.name: return
        l4=leaves(c.by['RightBallAux.weight']); s=max(0,l8-l4); q,V,fl,m=fit(c,c8,s); done.append((c.name,s,len(q))); return encode(q,V,fl)
    d=rewrite(open(f,'rb').read(),ch); open('outt/proxybank_shot_%s.cba'%b,'wb').write(d); print(b,done)
