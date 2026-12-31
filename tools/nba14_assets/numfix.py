"""The number's box lies over the lower half of the name, and the game adds the colour of both (LIVE 14's jersey shader): the empty rows above and below the digits must be black (some names stand under the number). python3 numfix.py look | <worker> <of> <seconds>"""
import sys,os,json,time
os.environ['OMP_NUM_THREADS']='1'; os.nice(19); W=os.path.expanduser('~/w19'); sys.path[:0]=[W+'/uni',W+'/conv',W]
import get; from uniform import *; from bigadd import pack_add
LAB=os.path.expanduser('~/mnt/e/recomp/nba-live-14/lab/'); SRC=LAB+'season18/gameexplorer/'; OUT=LAB+'num22/gameexplorer/'; os.makedirs(OUT,exist_ok=True); I19={}
for l in open(LAB+'assets/l19.tsv',encoding='latin1'):
    p=l.rstrip('\n').split('\t'); n=os.path.basename(p[4]).lower(); r=get.R19.get(p[0],-1)
    if n.endswith('.gnf') and r>=I19.get(n,(-2,))[0]: I19[n]=(r,(p[0],int(p[1]),int(p[3])))
f19=lambda n:unchunk(get.read(get.G19,I19[n.lower()][1])); PL=json.load(open(LAB+'nmplace.json')); J=json.load(open(W+'/uni/nkjobs.json'))
def digits(j):
    c=[x for x in j['num'] if re.search('_col',x,re.I)]; nc=im(f19(c[-1]+'.gnf')); a=nc[...,3]; top=int(np.argmax((a>40).any(1))); H=a.shape[0]
    return nc,top,H,PL[j['slot']]['fr']*H
def one(j):
    f='uniform_%s.big'%j['slot']; dst=OUT+f
    if os.path.exists(dst): return
    nc,top,H,low=digits(j); a=nc[...,3]; nc[...,:3]=bleed(nc[...,:3],a>160); keep=max(top-max(3,int(H*.03)),0); keep=min(keep,max(int(np.ceil(low))+2,keep-int(H*.05))) if low<top else keep
    end=H-int(np.argmax((a[::-1]>40).any(1)))+8; nc[:keep]=0; nc[end:]=0; x=pic7(nc); big=open(SRC+f,'rb').read(); E={n:unchunk(big[o:o+s]) for n,o,s in entries(big)}; K=[k for k in E if k.endswith('num_col_texture.gnf')]; assert K and all(len(E[k])==len(x) for k in K),(K,len(x),[len(E[k]) for k in K])
    o={k:x for k in K}; out=pack_add(big,{k:chunk(z) for k,z in o.items()}); g={n:unchunk(out[q:q+s]) for n,q,s in entries(out)}; assert all(g[k]==(o[k] if k in o else E[k]) for k in E) and set(g)==set(E)
    open(dst+'.tmp','wb').write(out); os.rename(dst+'.tmp',dst); open(LAB+'num22/log.txt','a').write(f"OK\t{j['slot']}\t{K}\ttop {top}\tblack to {keep} and from {end}\tname to {low:.0f}\tof {H}\n")
if sys.argv[1]=='look':
    for j in J:
        nc,top,H,low=digits(j); print(j['slot'],'digits from',top,'name to',round(low),'of',H,'' if low<top-2 else '  <<< name over the digits')
else:
    T=time.time()
    for j in J[int(sys.argv[1])::int(sys.argv[2])]:
        if time.time()-T>float(sys.argv[3]): break
        try: one(j)
        except Exception as e: open(LAB+'num22/log.txt','a').write(f"FAILED\t{j['slot']}\t{e!r}\n")
