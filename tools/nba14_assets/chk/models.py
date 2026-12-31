"""Every player model of a mod folder against rules a broken one breaks: check bones, weights, places, triangles."""
import sys,os,glob,re,numpy as np
sys.path.insert(0,os.path.dirname(__file__))
from ea import *; from mcd import Model
def look(x,name):
    r=[]; m=Model(x); d=bytes(x)
    for k in range(len(m.index)):
        t=m.tris(k); a=m.arrays(k); p=a['p0'][:,:3]
        if not len(t) or (t==0).all(): continue
        u=np.unique(t); w=a.get('w0'); i=a.get('i0')
        s=dict(mesh=k,n=len(p),tri=len(t),maxidx=int(t.max()),nan=int((~np.isfinite(p)).sum()),lo=p[u[u<len(p)]].min(0).round(2).tolist(),hi=p[u[u<len(p)]].max(0).round(2).tolist())
        if i is not None and w is not None:
            ww=w[u[u<len(p)]].astype('f8'); ii=i[u[u<len(p)]]; s['bones']=sorted(set(ii[ww>0].tolist())); s['wsum']=(float(np.nanmin(ww.sum(1))),float(np.nanmax(ww.sum(1)))); s['wnan']=int((~np.isfinite(ww)).sum()); s['unused']=int(ii.max())
        for q in ('n0','g0','t0'):
            if q in a: s[q]=int((~np.isfinite(a[q][u[u<len(p)]].astype('f8'))).sum())
        r.append(s)
    return r
if __name__=='__main__':
    old,new=sys.argv[1],sys.argv[2]; pick=sys.argv[3:] 
    for f in sorted(glob.glob(new+'/player_*_bigfile.big')) if not pick else [f'{new}/player_{p}_bigfile.big' for p in pick]:
        b=open(f,'rb').read(); host=re.search('player_(.*)_bigfile',f)[1]
        o=glob.glob(f'{old}/[Pp]layer_{host}_*'); 
        for g in os.listdir(old):
            if g.lower()==os.path.basename(f).lower(): o=[old+'/'+g]
        ob=open(o[0],'rb').read() if o else b''; oe={n.lower():(a,s) for n,a,s in entries(ob)} if ob else {}
        for n,a,s in entries(b):
            if not n.endswith('.mcd') or not re.search('_(hair|headband|beard)_lod0|head_lod[03]',n): continue
            print(host,n,'NEW',look(unchunk(b[a:a+s]),n)) 
            if n.lower() in oe: a,s=oe[n.lower()]; print(host,n,'OLD',look(unchunk(ob[a:a+s]),n))
