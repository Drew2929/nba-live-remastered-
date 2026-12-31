"""Any player of NBA LIVE 19 into any player's place of NBA LIVE 14: face, hair, beard, body picture.
anyone(host, d14, src, d19): the host's files (LIVE 14) and the source's (LIVE 19) -> changed files, report, checks."""
import sys,struct,re,numpy as np
from heads import *
import heads,convert
from scipy.ndimage import gaussian_filter
NOSTRANDS=False # only the solid part of the hair
LIKE=(lambda h:h+bytes(2801920-len(h)))(__import__('base64').b64decode('R05GIPgAAAACAQgAAMEqAAAAAAAIAFAC/8f/AKwP25YA4P8AAAAAAAAAAAAAwCoAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA==')) # header: 2048 x 1024, BC3
def im(x):
    return gnf.load(bytes(x))[0].astype('f4')
def size(q,wh): return np.array(Image.fromarray(np.clip(q,0,255).astype('u1'),'RGBA').resize(wh,Image.LANCZOS)).astype('f4') if q.shape[1::-1]!=wh else q
def materials(x): return [m[1].decode() for m in re.finditer(rb'MOEG3OEG.{4}([\w]+)\0',bytes(x),re.S)]
def write(tmpl,parts):
    """`tmpl` (a hair model of LIVE 14) with other points and triangles in each of its meshes."""
    d=bytes(tmpl); m=Model(tmpl); K=len(m.index); assert len(parts)==K and len(m.streams)==2*K; ed=[]
    hs=[x.start() for x in re.finditer(rb'HSEM\0\0\0\0TSLT',d)]; bs=[x.end() for x in re.finditer(rb'MOEG3OEG.{4}[\w]+\0',d,re.S)]; assert len(hs)==len(bs)==K
    for k,(P,N,G,T,I,W,tri) in enumerate(parts):
        n=len(P); a=np.zeros((n,40),'u1'); a[:,:16]=np.concatenate([P,np.ones((n,1))],1).astype('<f4').view('u1').reshape(n,16); a[:,16:28]=N.astype('<f4').view('u1').reshape(n,12); a[:,28:40]=G.astype('<f4').view('u1').reshape(n,12)
        b=np.zeros((n,28),'u1'); b[:,:16]=T.astype('<f4').view('u1').reshape(n,16); fl=m.fields(m.streams[2*k+1][3])[0]; oi,ow=fl['i0'][0],fl['w0'][0]; assert {oi,ow} in ({16,20},{24,16}); b[:,oi:oi+4]=I.astype('u1'); b[:,ow:ow+8]=W.astype('<f2').view('u1').reshape(n,8) # some models have the weights first
        for (p,nn,s,f),x in zip(m.streams[2*k:2*k+2],(a,b)): assert s==x.shape[1]; ed.append((p-12,12+nn*s,struct.pack('<III',n,s,f)+x.tobytes()))
        o,c=m.index[k]; ed.append((o-8,4,struct.pack('<I',tri.size))); ed.append((o,c*2,tri.astype('<u2').tobytes()))
        assert struct.unpack_from('<I',d,hs[k]+20)[0]==c//3; ed.append((hs[k]+20,4,struct.pack('<I',len(tri))))
        old=struct.unpack_from('<6f',d,bs[k]); p0=m.arrays(k)['p0'][:,:3]; assert np.allclose(old[:3],p0.min(0),atol=.03),(k,old,p0.min(0)); ed.append((bs[k],24,struct.pack('<6f',*P.min(0),*P.max(0))))
    out=bytearray(); at=0
    for o,l,x in sorted(ed): assert o>=at; out+=d[at:o]+x; at=o+l
    out+=d[at:]; g=d.index(b'MOEG'); assert struct.unpack_from('<I',d,g+8)[0]==len(d)-g; struct.pack_into('<I',out,g+8,len(out)-g)
    r=Model(out)
    for k,q in enumerate(parts): c=r.arrays(k); assert np.allclose(c['p0'][:,:3],q[0],atol=1e-5) and (r.tris(k)==q[6]).all() and np.allclose(c['t0'],q[3],atol=1e-5) and (c['i0']==q[4]).all() and np.allclose(c['w0'],q[5],atol=2e-3)
    return bytes(out)
def hide(x):
    m=Model(x)
    for k in range(len(m.index)): m.tris(k)[:]=0
    return bytes(m.d)
def places(P,UV,T,W,H):
    """Where on the head each point of the face picture lies (NaN: nowhere)."""
    o=np.full((H,W,3),np.nan,'f4'); q=UV*[W,H]
    for t in T:
        a,b,c=q[t]; lo=np.maximum(np.floor(np.minimum(np.minimum(a,b),c)-.5).astype(int),0); hi=np.minimum(np.ceil(np.maximum(np.maximum(a,b),c)+.5).astype(int),[W-1,H-1])
        if (hi<lo).any() or (hi-lo).max()>W//2: continue
        x,y=np.meshgrid(np.arange(lo[0],hi[0]+1)+.5,np.arange(lo[1],hi[1]+1)+.5); d=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(d)<1e-9: continue
        u=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/d; v=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/d; w=1-u-v; m=(u>=-.02)&(v>=-.02)&(w>=-.02)
        if m.any(): yy,xx=y[m].astype(int),x[m].astype(int); o[yy,xx]=u[m][:,None]*P[t[0]]+v[m][:,None]*P[t[1]]+w[m][:,None]*P[t[2]]
    return o
def body(b14,b19):
    """Arms and legs of LIVE 19 (muscles, tattoos); hands stay LIVE 14's (another layout there), in his skin's tone; the black band on the thighs goes."""
    H,W=b14.shape[:2]; y,x=np.mgrid[0:H,0:W]; u=(x+.5)/W; v=(y+.5)/H
    leg=((u>.375)&(u<.495)|(u>.86)&(u<.985))&(v>.55)&(v<.92); tone=np.median(b19[leg][:,:3],0)/np.maximum(np.median(b14[leg][:,:3],0),4)
    own=b14.copy(); own[...,:3]=np.clip(own[...,:3]*tone,0,255); e=lambda a,b,z: smooth(a,b,z)
    side=np.maximum(e(.322,.334,u)*e(.528,.518,u),e(.806,.818,u)); k=side*e(.47,.43,v) # hands and thighs
    out=b19*(1-k[...,None])+own*k[...,None]; out[...,3]=255; return out,tone
def anyone(host,d14,src,d19,spare=None,kit=None):
    d14=dict(d14)
    if kit: # his place has no hair model of its own: Kyle Korver's files as the form
        for k,x in kit.items(): d14[f'{host}_{k}']=x
    if spare: # empty pictures of a place nobody finished: another player's, only to have the right form
        for q in ('head_col.gnf','head_norm.gnf','head_spec.gnf','head_tencol.gnf','body_col.gnf'):
            k=f'{host}_{q}'
            if len(d14.get(k,b''))<1000 and q in spare and (k in d14 or q!='head_tencol.gnf'): d14[k]=spare[q]
    d19={host+k[len(src):]:x for k,x in d19.items()}; g14=lambda k:d14[f'{host}_{k}']; g19=lambda k:d19[f'{host}_{k}']; has19=lambda k:f'{host}_{k}' in d19; has14=lambda k:f'{host}_{k}' in d14
    new,rep=heads.convert(host,{k:x for k,x in d14.items() if '_hair_lod' not in k},d19); chk={}
    for k in [k for k in new if '_hair_lod' in k]: del new[k]
    A,B=Model(g14('head_lod0_model.mcd')),Model(g19('head_lod0_model.mcd')); HH=Model(new[f'{host}_head_lod0_model.mcd']); b=B.arrays(3); h=HH.arrays(3)['p0']; a=A.arrays(3)
    _,i,wrong,of=match(A,B); keep=smooth(5.42,5.62,a['p0'][:,1])[:,None]; chk['joined wrong']=wrong; chk['triangles']=of
    h[:,:3]=a['p0'][:,:3]+(b['p0'][i,:3]-a['p0'][:,:3])*keep; new[f'{host}_head_lod0_model.mcd']=bytes(HH.d); rest=h[:,:3]-b['p0'][i,:3]; skin=cKDTree(b['p0'][i,:3])
    chk['largest move, in.']=float(np.linalg.norm(h[:,:3]-a['p0'][:,:3],axis=1).max()*12)
    # Hair and beard: layers of LIVE 19, solid ones together and strands together.
    solid,strand=[],[]
    for part in ('hair','beard'):
        if has19(f'{part}_lod0_model.mcd'):
            m=Model(g19(f'{part}_lod0_model.mcd')); nm=materials(g19(f'{part}_lod0_model.mcd'))
            for k in range(len(m.index)):
                cap='cap' in nm[k].lower() if k<len(nm) else k==len(m.index)-1
                (solid if cap else strand).append((part,m.arrays(k),m.tris(k)))
    if NOSTRANDS and solid: strand=[]
    host2=has14('hair_lod0_model.mcd'); cards14=host2 and len(Model(g14('hair_lod0_model.mcd')).index)==2
    def place(L,sheet):
        P,N,G,T,tri=[],[],[],[],[]; n=0
        for part,v,t in L:
            p=v['p0'][:,:3].astype('f8'); d,j=skin.query(p,k=4); r=1/(d+1e-3); r/=r.sum(1,keepdims=True); p=p+(rest[j]*r[...,None]).sum(1); x,y,w,q=sheet[part]
            uv=np.clip(v['t0'][:,:2],.004,.996); uv=np.stack([x+uv[:,0]*w,y+uv[:,1]*q],1); P.append(p);N.append(v['n0']);G.append(v['g0'][:,:3]);T.append(np.concatenate([uv,uv],1)); tri.append(t.astype('i4')+n); n+=len(p)
        return [np.concatenate(z).astype('f4') for z in (P,N,G,T)]+[np.concatenate(tri)]
    F=Model(g14('head_lod3_model.mcd')); k=int(np.argmax([len(F.arrays(q)['p0']) for q in range(len(F.index))])); f=F.arrays(k); wt=cKDTree(f['p0'][:,:3])
    def weights(p):
        d,j=wt.query(p,k=3); w=1/(d+1e-3)**2; w/=w.sum(1,keepdims=True); full=np.zeros((len(p),256))
        for s in range(3):
            for c in range(f['i0'].shape[1]): np.add.at(full,(np.arange(len(p)),f['i0'][j[:,s],c]),f['w0'][j[:,s],c]*w[:,s])
        o=np.argsort(-full,1)[:,:4]; q=np.take_along_axis(full,o,1); return o,q/q.sum(1,keepdims=True)
    none=(np.zeros((3,3),'f4')+[0,6,0],np.tile([0,1,0],(3,1)).astype('f4'),np.tile([1,0,0],(3,1)).astype('f4'),np.zeros((3,4),'f4'),np.zeros((3,4),'u1'),np.tile([1,0,0,0],(3,1)).astype('f4'),np.zeros((1,3),'i4'))
    HALF={'hair':(0,0,.5,1),'beard':(.5,0,.5,1)}; made=''
    if host2 and (solid or strand):
        tm=g14('hair_lod0_model.mcd'); nm=materials(tm); parts=[]
        for k in range(len(nm)):
            L=(solid if 'cap' in nm[k].lower() else strand) if len(nm)==2 else solid
            if L: P,N,G,T,tri=place(L,HALF); assert len(P)<65536; I,W=weights(P); parts.append((P,N,G,T,I,W,tri))
            else: parts.append(none)
        mdl=write(tm,parts); made=f"hair model: {[(len(p[0]),len(p[6])) for p in parts]}"
        for l in range(6):
            if has14(f'hair_lod{l}_model.mcd'): new[f'{host}_hair_lod{l}_model.mcd']=mdl
        like=LIKE
        def sheet(kind,**d):
            o=np.zeros((1024,2048,4),'f4'); o[...,:3]=d.get('back',0)
            for q,part in enumerate(('hair','beard')):
                if has19(f'{part}{kind}.gnf'): o[:,q*1024:(q+1)*1024]=size(im(g19(f'{part}{kind}.gnf')),(1024,1024))
            return o
        # LIVE 14's shades of hair: the host's own mean, with the new one's pattern
        def tone(q,ref,al):
            r=im(ref); ra=al if al is not None else r[...,3]; m=ra>200; m=m if m.any() else ra>=0; t,s=r[m][:,:3].mean(0),r[m][:,:3].std(0); out=q.copy()
            for c in range(2):
                z=q[:,c*1024:(c+1)*1024]; n=z[...,3]>200
                if n.any(): g=z[...,:3].mean(2); g=(g-g[n].mean())/max(g[n].std(),1); out[:,c*1024:(c+1)*1024,:3]=np.clip(t+g[...,None]*np.minimum(s,40),0,255)
            return out
        if solid and has14('haircap_col.gnf'):
            C=sheet('cap_col'); S=sheet('cap_sshift'); S[...,3]=C[...,3]; r=im(g14('haircap_col.gnf'))[...,3]
            for q,z in (('haircap_col.gnf',C),): new[f'{host}_{q}']=texture(z,like,'')
            if has14('haircap_sshift.gnf'): q=tone(S,g14('haircap_sshift.gnf'),r if im(g14('haircap_sshift.gnf')).shape[:2]==r.shape else None); q[...,3]=C[...,3]; new[f'{host}_haircap_sshift.gnf']=texture(q,like,'')
        if strand and cards14 and has14('haircards_sshift.gnf'): new[f'{host}_haircards_sshift.gnf']=texture(sheet('cards_sshift'),like,'')
    elif host2:
        for l in range(6):
            if has14(f'hair_lod{l}_model.mcd'): new[f'{host}_hair_lod{l}_model.mcd']=hide(g14(f'hair_lod{l}_model.mcd'))
    for part in ('beard',):
        for l in range(6):
            if has14(f'{part}_lod{l}_model.mcd'): new[f'{host}_{part}_lod{l}_model.mcd']=hide(g14(f'{part}_lod{l}_model.mcd'))
    # The face, and the scalp under (or instead of) the hair.
    cc=im(g19('head_col.gnf')); L=[q for q in solid if host2 or True]
    if L:
        W0,H0=512,256; pos=places(h[:,:3].astype('f8'),a['t0'][:,:2].astype('f8'),A.tris(3),W0,H0); ok=~np.isnan(pos[...,0]); full=not host2; amt=np.zeros((H0,W0),'f4'); colr=np.zeros((H0,W0,3),'f4')
        for part,v,t in L:
            if part=='beard' and host2: continue
            P,_,_,T,tri=place([(part,v,t)],{part:(0,0,1,1)}); tex=size(im(g19(f'{part}cap_col.gnf')),(1024,1024)) if has19(f'{part}cap_col.gnf') else None
            if tex is None: continue
            q,_,tt,bb=heads.samples(P.astype('f8'),tri,5); uv=np.einsum('bi,bij->bj',bb,T[tri[tt]][:,:,:2]); s=tex[np.clip((uv[:,1]*1024).astype(int),0,1023),np.clip((uv[:,0]*1024).astype(int),0,1023)]
            d,j=cKDTree(q).query(pos[ok]); al=np.zeros((H0,W0),'f4'); al[ok]=s[j,3]*(d<.05); c=np.zeros((H0,W0,3),'f4'); c[ok]=s[j,:3]; m=al>amt; amt[m]=al[m]; colr[m]=c[m]
        g=size(np.concatenate([gaussian_filter(colr,(1,1,0)),gaussian_filter(amt,1.1)[...,None]],2),(2048,1024)); k=np.clip(g[...,3:]/255,0,1)*(.92 if full else .6)
        grain=1+(cc[...,:3].mean(2,keepdims=True)-gaussian_filter(cc[...,:3].mean(2),6)[...,None])/60; cc[...,:3]=np.clip(cc[...,:3]*(1-k)+g[...,:3]*np.clip(grain,.6,1.5)*k,0,255); made+=' painted hair' if full else ''
    head=g19('head_spec.gnf')[:256]; new[f'{host}_head_col.gnf']=bc7(cc,head)
    if has14('head_tencol.gnf'):
        t=g14('head_tencol.gnf'); W1,H1=gnf.info(t)[2:4]; q=size(cc,(W1,H1)); q[...,3]=255; new[f'{host}_head_tencol.gnf']=texture(q,t,'')
    if has14('body_col.gnf') and has19('body_col.gnf'):
        q,tone=body(size(im(g14('body_col.gnf')),(2048,1024)),size(im(g19('body_col.gnf')),(2048,1024))); new[f'{host}_body_col.gnf']=bc7(q,head); chk['tone of hands']=[round(float(x),2) for x in tone]
    if kit:
        for k in kit: new.setdefault(f'{host}_{k}',d14[f'{host}_{k}'])
    rep.append(made); return new,rep,chk
if __name__=='__main__':
    host,src=sys.argv[1],sys.argv[2]
    big=open(sys.argv[3],'rb').read(); d14={n.lower():unchunk(big[o:o+s]) for n,o,s in entries(big)}; d19={f.lower():unchunk(open(sys.argv[4]+'/'+f,'rb').read()) for f in os.listdir(sys.argv[4])}
    new,rep,chk=anyone(host,d14,src,d19); print(*rep,chk,sep='\n')
    low={n.lower():n for n,_,_ in entries(big)}; out=pack(big,{low[f]:chunk(x) for f,x in new.items() if f in low}); open(sys.argv[5],'wb').write(out)
    got={n.lower():unchunk(out[o:o+s]) for n,o,s in entries(out)}; assert all(got[n]==new.get(n,d14[n]) for n in got) and len(got)==len(d14); print('read back',len(got),len(new),len(out),[f for f in new if f not in low])
