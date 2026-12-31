"""Coaches out of their suits: LIVE 19's team warm-ups (zip jacket and athletic trousers, Nike 2017-19) in the place of LIVE 14's suit.
outfit(files14, prefix, J, P, tex): files14: the coach's files; J, P: the four models of jacket and trousers; tex: the team's pictures -> changed files."""
import struct,numpy as np,re
from anyone import *
from scipy.spatial import cKDTree
def fit(tmpl,P,N,G,T,I,W,tri):
    """`tmpl` (a garment of LIVE 14, one mesh: place, normal, tangent | picture 2f16, bones 4u8, weights 4f32) with another garment's points."""
    d=bytes(tmpl); m=Model(tmpl); assert len(m.index)==1 and len(m.streams)==2; n=len(P); ed=[]
    a=np.concatenate([P,np.ones((n,1)),N,G],1).astype('<f4').view('u1').reshape(n,40)[:,:m.streams[0][2]] # the far ones have no tangents
    fl=m.fields(m.streams[1][3])[0]; s1=m.streams[1][2]; b=np.zeros((n,s1),'u1'); assert s1==24 and fl['t0'][0]==0,(s1,fl)
    b[:,:4]=T.astype('<f2').view('u1').reshape(n,4); b[:,fl['i0'][0]:fl['i0'][0]+4]=I.astype('u1'); b[:,fl['w0'][0]:fl['w0'][0]+16]=W.astype('<f4').view('u1').reshape(n,16)
    for (p,nn,s,f),x in zip(m.streams,(a,b)): assert s==x.shape[1]; ed.append((p-12,12+nn*s,struct.pack('<III',n,s,f)+x.tobytes()))
    o,c=m.index[0]; ed.append((o-8,4,struct.pack('<I',tri.size))); ed.append((o,c*2,tri.astype('<u2').tobytes()))
    h=[x.start() for x in re.finditer(rb'HSEM\0\0\0\0TSLT',d)]; e=[x.end() for x in re.finditer(rb'MOEG3OEG.{4}[\w]+\0',d,re.S)]; assert len(h)==len(e)==1
    assert struct.unpack_from('<I',d,h[0]+20)[0]==c//3; ed.append((h[0]+20,4,struct.pack('<I',len(tri))))
    old=struct.unpack_from('<6f',d,e[0]); assert np.allclose(old[:3],m.arrays(0)['p0'][:,:3].min(0),atol=.03),old; ed.append((e[0],24,struct.pack('<6f',*P.min(0),*P.max(0))))
    out=bytearray(); at=0
    for o,l,x in sorted(ed): assert o>=at; out+=d[at:o]+x; at=o+l
    out+=d[at:]; g=d.index(b'MOEG'); assert struct.unpack_from('<I',d,g+8)[0]==len(d)-g; struct.pack_into('<I',out,g+8,len(out)-g)
    r=Model(out); q=r.arrays(0); assert np.allclose(q['p0'][:,:3],P,atol=1e-5) and (r.tris(0)==tri).all() and (q['i0']==I).all() and np.allclose(q['w0'],W,atol=1e-4); return bytes(out)
def dress(tmpl,skin,garment,grow=None):
    """The garment on LIVE 14's coach: both stand alike, so every point takes the bones of the suit where it lies."""
    m=Model(garment); assert len(m.index)==1; a=m.arrays(0); P=a['p0'][:,:3].astype('f8'); N=a['n0'].astype('f8')
    if grow: d,j=cKDTree(grow[0]).query(P,k=8); w=1/(d+.02)**2; w/=w.sum(1,keepdims=True); P=P+(grow[1][j]*w[...,None]).sum(1)
    s=Model(skin).arrays(0); q=s['p0'][:,:3].astype('f8'); sn=s['n0'].astype('f8'); t=cKDTree(np.c_[q,sn*.12]); d,j=t.query(np.c_[P,N*.12],k=6); w=1/(d+2e-3)**2; w/=w.sum(1,keepdims=True); full=np.zeros((len(P),256))
    for k in range(6):
        for c in range(4): np.add.at(full,(np.arange(len(P)),s['i0'][j[:,k],c]),s['w0'][j[:,k],c]*w[:,k])
    o=np.argsort(-full,1)[:,:4]; v=np.take_along_axis(full,o,1); v/=v.sum(1,keepdims=True); return fit(tmpl,P,N,a['g0'][:,:3] if 'g0' in a else np.zeros_like(N),a['t0'][:,:2],o,v,m.tris(0).astype('i4')),float(np.median(d)),float(d[:,0].max())
def same(x,fmt=None):
    """A LIVE 19 picture as it is, without the sRGB mark (LIVE 14 does that in its shader)."""
    b=bytearray(x); w,=struct.unpack_from('<I',b,16+4); w&=~(15<<26); struct.pack_into('<I',b,20,w); return bytes(b)
def outfit(d14,J,P,tex,thin=None):
    """thin: the common suit (jacket and trousers models) for a heavy coach: the garment grows as his suit did."""
    new={}; rep=[]; F=d14; q=[re.match(r'(\w+)_suitjacket_(avg|hvy)_lod0_model\.mcd$',k) for k in F]; prefix,size_=[m for m in q if m][0].groups()
    for x,L,t in(('jacket',J,'warmupnike'),('pant',P,'warmup_nikepants')):
        base=f'{prefix}_suit{x}_{size_}'; skin=F[base+'_lod0_model.mcd']; grow=None
        if size_=='hvy' and thin:
            a,b=Model(thin[x]).arrays(0)['p0'][:,:3],Model(skin).arrays(0)['p0'][:,:3]; rep.append(('heavy',x,len(a),len(b)))
            if len(a)==len(b): grow=(a,b-a)
        for k in range(6):
            f=f'{base}_lod{k}_model.mcd'
            if f in F: new[f],md,mx=dress(F[f],skin,L[min(k,3)],grow); rep.append((x,k,round(md,3),round(mx,3)))
        col=im(tex[t+'_col.gnf']); new[base+'_col_texture.gnf']=same(tex[t+'_col.gnf']); assert base+'_col_texture.gnf' in F and base+'_spec.gnf' in F
        n=min(1024,col.shape[0]); s=np.zeros((n,n,4),'f4'); s[...,0]=150; s[...,1]=60; s[...,2]=size(col,(n,n))[...,3]; s[...,3]=255; new[base+'_spec.gnf']=pic7(s)
        g=f'suit{x}_{size_}_norm_texture.gnf'
        if g in F: new[g]=same(tex[t+'_norm.gnf'])
    return new,rep
from uniform import pic7
