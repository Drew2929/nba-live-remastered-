import sys,re,struct; T='/home/claude/live14/tools/nba14_assets/'; sys.path.insert(0,T)
import numpy as np, gnf
from ea import unchunk
from heads import bc7
u=open(T+'uniform.py').read(); H7=open('grizzlies_court_end_logo.gnf','rb').read()[:256]; exec(u[u.index('def head'):u.index('def warpim')])
src=open(T+'courtmake.py').read(); exec(src[src.index('KNOT='):src.index('def wood')])
ref=open('grizzlies_court_end_logo.gnf','rb').read(); q=np.asarray(gnf.load(ref)[0]); assert pic7(q)[:256]==ref[:256],'header'
for n in ('clippers_center_logo.gnf','clippers_end_logo.gnf'):
    a=np.asarray(gnf.load(unchunk(open('ct2/19_'+n,'rb').read()))[0]); f=paint(a); r=pic7(f); open('/mnt/user-data/outputs/lac/'+n,'wb').write(r)
    b=np.asarray(gnf.load(r)[0]); print(n,a.shape,b.shape,len(r),'mean err %.2f'%abs(b.astype('f4')-f).mean(),gnf.info(r))
