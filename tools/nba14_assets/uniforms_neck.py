"""All uniforms: LIVE 19's into LIVE 14's places, checked, into the mods folder. Resumes. python3 uniforms19.py <worker> <of> <seconds>"""
import sys,os,json,time,traceback
os.environ['OMP_NUM_THREADS']='1'; os.nice(19); W=os.path.expanduser('~/w19'); sys.path[:0]=[W+'/uni',W+'/conv',W]
import get; from uniform import *; from garment import picture; from bigadd import pack_add
LAB=os.path.expanduser('~/mnt/e/recomp/nba-live-14/lab/'); OUT=LAB+'neck20/gameexplorer/'; LOG=LAB+'neck20/uniforms.log'
R14={'misc_0_files.big':1,'data_boot.big':0,'patch.big':9,'patch_MS3_SN4.big':10}; I14={}; I19={}
for l in open(LAB+'assets/l14.tsv',encoding='latin1'):
    p=l.rstrip('\n').split('\t'); n=os.path.basename(p[4]).lower()
    if n.startswith('uniform_') and R14.get(p[0],5)>=I14.get(n,(-1,))[0]: I14[n]=(R14.get(p[0],5),(p[0],int(p[1]),int(p[3])))
for l in open(LAB+'assets/l19.tsv',encoding='latin1'):
    p=l.rstrip('\n').split('\t'); n=os.path.basename(p[4]).lower(); r=get.R19.get(p[0],-1)
    if n.endswith(('.gnf','.bmpfont')) and r>=I19.get(n,(-2,))[0]: I19[n]=(r,(p[0],int(p[1]),int(p[3])))
f19=lambda n:unchunk(get.read(get.G19,I19[n.lower()][1]))
Z=np.load(W+'/uni/maps8.npz'); M={}
def m(c):
    if c not in M:
        q=picture(Z[c+'_t'],Z[c+'_T'],Z[c+'_u'],2048,4096)
        if c+'_c' in Z: # past LIVE 19's shoulder seams there is only a blurred border
            v=np.unpackbits(Z[c+'_c']).reshape(2048,1024).astype(bool); ok=~np.isnan(q[...,0]); x=q[ok]; hit=v[np.clip((x[:,1]*2048).astype(int),0,2047),np.clip((x[:,0]*1024).astype(int),0,1023)]; w=np.where(ok); q[w[0][~hit],w[1][~hit]]=np.nan
        M[c]=q
    return M[c]
def one(j):
    dst=f"{OUT}uniform_{j['slot']}.big"
    if os.path.exists(dst): return
    t=time.time()
    try:
        big=get.read(get.G14,I14[f"uniform_{j['slot']}.big"][1]); E={n:unchunk(big[o:o+s]) for n,o,s in entries(big)}
        P=lambda L:{k:f19(next(x for x in L if re.search(rf'_{k}(_Texture)?$',x,re.I))+'.gnf') for k in('COL','NORM','MM','SPEC')}
        lo=lambda d:{k.lower():x for k,x in d.items()}; c=[x for x in j['num'] if re.search('_col',x,re.I)]; q=[x for x in j['num'] if re.search('_norm',x,re.I)]
        back=dict(col=f19(c[-1]+'.gnf'),norm=f19(q[-1]+'.gnf')); o=uniform(E,dict(j=m(j['cut']),s=m('shorts')),lo(P(j['jtex'])),lo(P(j['stex'])),back,f19(j['ft']+'.gnf'),f19(j['font']))
        if j['chest']: z=uniform.numcol(f19(c[0]+'.gnf')); o[j['chest']]=z
        out=pack_add(big,{k:chunk(x) for k,x in o.items()}); g={n:unchunk(out[a:a+s]) for n,a,s in entries(out)}; assert all(g[k]==x for k,x in o.items()) and set(g)==set(E)|set(o)
        open(dst+'.tmp','wb').write(out); os.rename(dst+'.tmp',dst); r='OK'; left=[k for k in E if k not in o]
    except Exception as e: r='FAILED '+repr(e)+' '+traceback.format_exc().splitlines()[-2].strip(); left=''
    open(LOG,'a').write(f"{r}\t{j['slot']}\t{j['jt']}\t{time.time()-t:.0f} s\t{left}\n")
if __name__=='__main__':
    J=json.load(open(W+'/uni/nkjobs.json')); T=time.time()
    for j in J[int(sys.argv[1])::int(sys.argv[2])]:
        if time.time()-T>float(sys.argv[3]): break
        one(j)
