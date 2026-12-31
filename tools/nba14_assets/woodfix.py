import sys,os,re; H_=os.path.expanduser('~/'); sys.path[:0]=[H_+'w19/conv',H_+'w19','new']
import get,gnf,numpy as np; from outfit import *; from uniform import pic7; import courtmake as C
S14=get.index('l14.tsv',r'gameexplorer/stadium_(\w+)_bigfile\.big$'); I19=get.index('l19.tsv',r'gameexplorer/([\w\-\. ]+\.(?:gnf|mcd))$')
for t,e in S14.items():
    if t in('front_end','tutorial','allstar_west','allstar_east','super_star','default'): continue
    big=get.read(get.G14,e[0])
    for n,o,s in entries(big):
        k=n.lower()
        if 'wood' in k and 'court' in k and k.endswith('.gnf') and os.path.exists('season18/loose/'+k) and not re.search('norm|spec|^lm_',k):
            q=k
            for a,b in C.TEAM.get(t,[]): q=re.sub(a,b,q)
            y=unchunk(get.read(get.G19,max(I19[q],key=lambda e:get.R19.get(e[0],-1)))); a14=gnf.load(unchunk(big[o:o+s]))[0]; f=C.wood(gnf.load(y)[0],a14); open('season18/loose/'+k,'wb').write(pic7(f)); print(t,k,[round(float(z)) for z in a14[...,:3].reshape(-1,3).mean(0)],[round(float(z)) for z in f[...,:3].reshape(-1,3).mean(0)],flush=True)
