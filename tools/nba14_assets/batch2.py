"""All jobs: LIVE 19 face into its place, checked, written to the mods folder. Resumes where it stopped."""
import sys,os,json,time,traceback
os.environ['OMP_NUM_THREADS']='1'; os.nice(10)
sys.path[:0]=[os.path.expanduser('~/w19/conv')]; sys.path.append(os.path.expanduser('~/w19'))
import get
from anyone import *
import anyone as A_
from bigadd import pack_add
OUT=os.path.expanduser('~/mnt/e/recomp/nba-live-14/lab/season18-v2/gameexplorer'); LOG=os.path.expanduser('~/mnt/e/recomp/nba-live-14/lab/season18-v2/faces.log')
FAILED=set(l.split('\t')[2].split(' -> ')[1] for l in open(LOG) if l.startswith('FAILED')) if os.path.exists(LOG) else set()
files=lambda n:{k.lower():unchunk(b[o:o+s]) for b in [get.read(get.G14,get.big14(n))] for k,o,s in entries(b)}
SPARE={n[len('hardenjames_'):]:x for n,x in files('hardenjames').items() if n.endswith('.gnf')}
KIT={n[len('korverkyle_'):]:x for n,x in files('korverkyle').items() if n.startswith('korverkyle_hair')}; assert len(KIT)==9,list(KIT)
SHIRTS='davisanthony cousinsdemarcus tatumjayson balllonzo gibsontaj clarksonjordan johnsonjames hensonjohn curryseth kiddgilchristmichael kaminskyfrank hezonjamario perkinskendrick muscalamike'.split()
CAPS=get.index('l19.tsv',r'gameexplorer/(cap_male_\d+)_[a-z0-9_]+\.(?:mcd|gnf)$')
def cap(src):
    """One of LIVE 19's created-player faces, with hair style 1, 2 or none, under the names of a real player's files."""
    n,_,h=src.partition('-h'); h,_,tint=h.partition('-'); A_.NOSTRANDS=h.endswith('c'); h=h.rstrip('c'); b={}
    for e in sorted(CAPS[n],key=lambda e:get.R19.get(e[0],-1)):
        k=e[3][len(n)+1:].lower()
        if k in ('head_lod0_model.mcd','head_col.gnf','head_norm.gnf','head_spec.gnf','body_col.gnf'): b[k]=e
        elif h:
            for a,z in ((f'hair{h}_lod0_model.mcd','hair_lod0_model.mcd'),(f'haircap{h}_col.gnf','haircap_col.gnf'),(f'haircap{h}_sshift.gnf','haircap_sshift.gnf'),(f'haircards{h}_sshift.gnf','haircards_sshift.gnf')):
                if k==a: b[z]=e
    r={f'{src}_{k}':unchunk(get.read(get.G19,e)) for k,e in b.items()}; k=f'{src}_haircap_col.gnf'
    if tint and k in r:
        x=size(im(r[k]),(2048,1024)); m=x[...,3]>128; w=np.array([int(tint[i:i+2],16) for i in(0,2,4)],'f4'); g=x[...,:3].mean(2); g=g/max(g[m].mean(),1); x[...,:3]=np.clip(w*np.clip(.45+.55*g,0,2.2)[...,None],0,255); r[k]=texture(x,LIKE,'')
    return r
def one(j):
    A_.NOSTRANDS=False
    host,src,name,add=(j+[False])[:4]; dst=f'{OUT}/player_{host}_bigfile.big'
    if host=='jameslebron' or os.path.exists(dst) or host in FAILED: return
    t=time.time()
    try:
        big=get.read(get.G14,get.big14(host)); d14={n.lower():unchunk(big[o:o+s]) for n,o,s in entries(big)}
        d19=cap(src) if src.startswith('cap_male') else {k:unchunk(get.read(get.G19,e)) for k,e in get.set19(src).items()}
        if src in SHIRTS:
            import undress; d19=undress.undress(src,d19)
        new,rep,chk=anyone(host,d14,src,d19,SPARE,KIT if add else None); low={n.lower():n for n,_,_ in entries(big)}
        new={f:x for f,x in new.items() if f in low or (add and '_hair' in f)}
        out=(pack_add if add else pack)(big,{low.get(f,f):chunk(x) for f,x in new.items()})
        got={n.lower():unchunk(out[o:o+s]) for n,o,s in entries(out)}; assert all(got[n]==new.get(n,d14.get(n)) for n in got) and set(got)==set(d14)|set(new)
        assert chk['joined wrong']==0,chk
        open(dst+'.tmp','wb').write(out); os.rename(dst+'.tmp',dst); r='OK'
    except Exception as e: r='FAILED '+repr(e)+' '+traceback.format_exc().splitlines()[-2].strip(); chk={}; rep=['']
    open(LOG,'a').write(f'{r}\t{name}\t{src} -> {host}\t{time.time()-t:.0f} s\t{chk}\t{rep[-1]}\n')
if __name__=='__main__':
    J=json.load(open(os.path.expanduser('~/w19/conv/todo.json'))); w,n=int(sys.argv[1]),int(sys.argv[2])
    T=time.time()
    for j in J[w::n]:
        if time.time()-T>float(sys.argv[3]): break
        one(j)
