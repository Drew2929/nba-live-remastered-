"""LIVE 18's jump shots into LIVE 14's signature banks."""
import sys,os,glob,re; from move import *; from enc import encode,rewrite; from names18 import names
from stick import sheet
P={'scurry':'stephencurry','lebron':'lebronjames','durant':'kevindurant','westbrook':'russelwestbrook','kirving':'kyrieirving','paulgeorge':'paulgeorge','melo':'carmeloanthony','cpaul':'chrispaul','damianlillard':'damianlillard','dwade':'dwaynewade','klove':'kevinlove','bgriffin':'blakegriffin','jwall':'johnwall','drose':'derrickrose','anthonydavis':'anthonydavis','reddick':'jjredick','dirk':'dirk','aldridge':'lamarcusaldridge','dhoward':'dwighthoward','rondo':'rajonrondo','rgay':'rudygay'}
def pick18(bank):
    f='s18/proxybank_shot_%s.cba'%bank
    if not os.path.exists(f): return None
    N=names(f); C=list(load(f,B)); good=[]
    for c in C:
        n=' '.join(N.get(c.key,[])); 
        if 'jumper' in n.lower() and 'counter' not in n and 'Landing' not in n and 'timewarp' not in n.lower() and 'Hips.q' in c.by and 'RightPalmAux.t' in c.by: good.append((c,n))
    return good
def make(b14,b18,out,sheets=None):
    g=pick18(b18)
    if not g: print(b14,'no clip in LIVE 18'); return
    c8,n8=g[0]; f='s14/proxybank_shot_%s.cba'%b14; done=[]
    l8=leaves(full18(c8)['RightBallAux.weight'])
    olds={c.name:c for c in load(f,A)}
    def ch(v):
        c=olds[v['__name']]
        if not re.search(r'(_jumper_000|_straightUp_000|chrisPaul_000)',c.name) or not c.name.startswith('sig_shot'): return
        l4=leaves(c.by['RightBallAux.weight']); s=max(0,l8-l4); q,V,fl,miss=fit(c,c8,s); done.append((c,s,l4,l8,miss,q,V,fl)); return encode(q,V,fl)
    d=rewrite(open(f,'rb').read(),ch)
    if not done: print(b14,'no jumper in LIVE 14 bank',list(olds)[:3]); return
    open(out+'/proxybank_shot_%s.cba'%b14,'wb').write(d); c,s,l4,l8,miss,q,V,fl=done[0]
    print('%-14s <- %-50s ball leaves 14: %d, 18: %d, from picture %d of %d; length %d; not filled %s'%(b14,n8[:50],l4,l8,s,len(c8.q),len(q),miss))
    if sheets is not None:
        n=[x for x in load(out+'/proxybank_shot_%s.cba'%b14,A) if x.name==c.name][0]; sheets+= [('LIVE 14 '+c.name,c),('new, read back: '+n8[:40],n)]
if __name__=='__main__':
    os.makedirs('out',exist_ok=True); S=[]
    for a,b in P.items():
        try: make(a,b,'out',S)
        except Exception as x: print(a,'ERR',repr(x)[:200])
    sheet(S[:8],range(0,60,4),'new1.png'); sheet(S[8:16],range(0,60,4),'new2.png'); sheet(S[16:24],range(0,60,4),'new3.png')
