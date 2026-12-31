"""The trim of neck and arms is ribbed cloth, not a sewn-on sign: its shine as the cloth's. trimspec.py <worker> <of> <seconds>"""
import sys,os,time; os.nice(19); os.environ['OMP_NUM_THREADS']='1'; W=os.path.expanduser('~/w19'); sys.path[:0]=[W+'/uni',W+'/conv',W]
from uniform import *; from bigadd import pack_add; from scipy.ndimage import label
L=os.path.expanduser('~/mnt/e/recomp/nba-live-14/lab/'); D=L+'neck20/gameexplorer/'; O=L+'neck21/gameexplorer/'; os.makedirs(O,exist_ok=True); T=time.time()
def trim(s): # s: spec picture; red = cloth, green = sign, both 0 = nothing there
    sign=s[...,1]>90; none=(s[...,0]<60)&(s[...,1]<60); q,n=label(sign|none); touch=np.zeros(n+1,bool); touch[np.unique(q[none])]=1; touch[0]=0; m=touch[q]&sign; s=s.copy(); w=distance_transform_edt(~m)<2.5; w&=touch[q]|(s[...,1]<120); w&=~none; s[w,0]=255; s[w,1]=0; return s,m.mean()
if __name__=='__main__':
    for f in sorted(os.listdir(D))[int(sys.argv[1])::int(sys.argv[2])]:
        if not f.endswith('.big') or os.path.exists(O+f): continue
        if time.time()-T>float(sys.argv[3]): break
        b=open(D+f,'rb').read(); n,o,z=next(e for e in entries(b) if e[0].endswith('uniform_spec_texture.gnf')); q,m=trim(im(unchunk(b[o:o+z]))); x=pic7(q); out=pack_add(b,{n:chunk(x)})
        g={k:unchunk(out[a:a+c]) for k,a,c in entries(out)}; h={k:unchunk(b[a:a+c]) for k,a,c in entries(b)}; assert set(g)==set(h) and g[n]==x and all(g[k]==h[k] for k in h if k!=n)
        open(O+f+'.tmp','wb').write(out); os.rename(O+f+'.tmp',O+f); print(f,'%.3f'%m,flush=True)
