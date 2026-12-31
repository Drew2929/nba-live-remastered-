"""features of all LIVE 19 clips and of the LIVE 14 clips that had a partner -> ft19/"""
from cache2 import *; from dof import table
if __name__=='__main__':
    os.makedirs('ft19',exist_ok=True); C19=table('r19.pk'); A19=pickle.load(open(U+'c19.pk','rb')); b=set(sum((pickle.load(open(f,'rb')) for f in('batch1.pk','batch2.pk','batch3.pk')),[]))
    w9={v[0][0]:n for n,v in A19.items() if not SKIP.match(n)}; w4={v[0][0]:n for n,v in A14.items() if n in M and not SKIP.match(n)}
    print(len(A19),len(w9),len(w4),flush=True); L=[(U+'x19/common_clip%d.cba'%i,w9,C19,'ft19/19_%d.pk'%i) for i in range(10)]+[(U+'x14/%s.cba'%n,w4,A,'ft19/14_%s.pk'%n) for n in('common_clip','common')]
    with mp.Pool(2) as p:
        for r in p.imap_unordered(work2,L[::-1]): print(r,flush=True)
