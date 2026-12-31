"""The whole head of NBA LIVE 19 for NBA LIVE 14: face (heads.py), haircut and beard.
LIVE 14 has one hair model a player; the haircut, the beard's solid layer and its strands go into it
together, over one picture. Each point moves with the skin below it (the weights of LIVE 14's own model)."""
import sys
from heads import *
import heads
from scipy.ndimage import gaussian_filter
def write_hair(tmpl,P,N,G,T,I,W,tri):
    """A model like `tmpl` (LIVE 14's hair) with other points and triangles."""
    m=Model(tmpl); d=bytes(tmpl); assert len(m.index)==1 and len(m.streams)==2
    n=len(P); a=np.zeros((n,40),'u1'); a[:,:16]=np.concatenate([P,np.ones((n,1))],1).astype('<f4').view('u1').reshape(n,16)
    a[:,16:28]=N.astype('<f4').view('u1').reshape(n,12); a[:,28:40]=G.astype('<f4').view('u1').reshape(n,12)
    b=np.zeros((n,28),'u1'); b[:,:16]=T.astype('<f4').view('u1').reshape(n,16); b[:,16:20]=I.astype('u1'); b[:,20:28]=W.astype('<f2').view('u1').reshape(n,8)
    (p1,n1,s1,f1),(p2,n2,s2,f2)=m.streams; assert (s1,s2)==(40,28)
    ip,ic=m.index[0]; mesh=d.index(b'HSEM')
    out=bytearray(d[:p1-12])+struct.pack('<III',n,40,f1)+a.tobytes()
    out+=d[p1+n1*40:p2-12]+struct.pack('<III',n,28,f2)+b.tobytes()
    out+=d[p2+n2*28:ip-8]+struct.pack('<I',tri.size)+d[ip-4:ip]+tri.astype('<u2').tobytes()
    tail=bytearray(d[ip+ic*2:]); k=tail.index(b'HSEM'); assert struct.unpack_from('<I',tail,k+20)[0]==ic//3; struct.pack_into('<I',tail,k+20,len(tri))
    k=tail.index(b'MOEG3OEG'); ln=struct.unpack_from('<I',tail,k+8)[0]; q=k+12+ln+1
    old=struct.unpack_from('<6f',tail,q); p0=m.arrays(0)['p0'][:,:3]; assert np.allclose(old[:3],p0.min(0),atol=.02) and np.allclose(old[3:],p0.max(0),atol=.02),(old,p0.min(0),p0.max(0))
    struct.pack_into('<6f',tail,q,*P.min(0),*P.max(0)); out+=tail
    g=0x30; assert out[g:g+4]==b'MOEG' and struct.unpack_from('<I',d,g+8)[0]==len(d)-g
    struct.pack_into('<I',out,g+8,len(out)-g); r=Model(out); c=r.arrays(0); assert np.allclose(c['p0'][:,:3],P,atol=1e-6) and (r.tris(0)==tri).all() and np.allclose(c['t0'],T)
    return bytes(out)
def full(name,d14,d19,bare=False):
    g14=lambda k:d14[f'{name}_{k}']; g19=lambda k:d19[f'{name}_{k}']
    new,rep=heads.convert(name,d14,d19)
    for k in [k for k in new if '_hair_lod' in k]: del new[k]
    # The face again without LIVE 14's scalp tucked and painted: the haircut is LIVE 19's now.
    A,B=Model(g14('head_lod0_model.mcd')),Model(g19('head_lod0_model.mcd')); H=Model(new[f'{name}_head_lod0_model.mcd'])
    b=B.arrays(3); h=H.arrays(3)['p0']; a=A.arrays(3)
    _,i,_,_=match(A,B); keep=smooth(5.42,5.62,a['p0'][:,1])[:,None]
    h[:,:3]=a['p0'][:,:3]+(b['p0'][i,:3]-a['p0'][:,:3])*keep; new[f'{name}_head_lod0_model.mcd']=bytes(H.d)
    rest=h[:,:3]-b['p0'][i,:3]; skin=cKDTree(b['p0'][i,:3])
    # Weights: LIVE 14's far model of the same head has them for each point of the skin.
    F=Model(g14('head_lod3_model.mcd')); k=int(np.argmax([len(F.arrays(q)['p0']) for q in range(len(F.index))])); f=F.arrays(k); wt=cKDTree(f['p0'][:,:3])
    def weights(p):
        d,j=wt.query(p,k=3); w=1/(d+1e-3)**2; w/=w.sum(1,keepdims=True); full=np.zeros((len(p),256))
        for s in range(3):
            for c in range(f['i0'].shape[1]): np.add.at(full,(np.arange(len(p)),f['i0'][j[:,s],c]),f['w0'][j[:,s],c]*w[:,s])
        o=np.argsort(-full,1)[:,:4]; v=np.take_along_axis(full,o,1); return o,v/v.sum(1,keepdims=True)
    parts=[('hair_lod0_model.mcd',0,(0,0,.5,1))]
    bm=Model(g19('beard_lod0_model.mcd')) if f'{name}_beard_lod0_model.mcd' in d19 else None
    if bm: parts+=[('beard_lod0_model.mcd',1,(.5,0,.5,.5)),('beard_lod0_model.mcd',0,(.5,.5,.5,.5))]
    V=[[],[],[],[],[]]; tri=[]; base=0; sep=[]
    for fn,k,(x,y,w,q) in parts:
        m=Model(g19(fn)); v=m.arrays(k); p=v['p0'][:,:3].astype('f8'); d,j=skin.query(p,k=4); r=1/(d+1e-3); r/=r.sum(1,keepdims=True)
        p=p+(rest[j]*r[...,None]).sum(1); uv=np.clip(v['t0'][:,:2],0.004,.996); uv=np.stack([x+uv[:,0]*w,y+uv[:,1]*q],1)
        V[0].append(p);V[1].append(v['n0']);V[2].append(v['g0'][:,:3]);V[3].append(np.concatenate([uv,uv],1)); tri.append(m.tris(k).astype('i4')+base); base+=len(p); sep.append((len(p),len(m.tris(k))))
    P,N,G,T=[np.concatenate(V[q]).astype('f4') for q in range(4)]; tri=np.concatenate(tri); assert len(P)<65536
    I,W=weights(P); rep.append(f'hair model: haircut, beard, strands = {sep} (points, triangles)')
    mdl=write_hair(g14('hair_lod0_model.mcd'),P,N,G,T,I,W,tri)
    for l in range(6):
        if f'{name}_hair_lod{l}_model.mcd' in d14: new[f'{name}_hair_lod{l}_model.mcd']=mdl
    if bare: # no headband: its triangles have no size, so nothing of it is drawn (nor its shadow)
        for l in range(6):
            q=f'{name}_headband_lod{l}_model.mcd'
            if q in new:
                m=Model(new[q])
                for k in range(len(m.index)): m.tris(k)[:]=0
                new[q]=bytes(m.d)
        rep.append('headband taken off')
    # Pictures: colour and shift of LIVE 14's kind, one sheet: haircut | beard over strands.
    def im(x,size=None):
        open('/tmp/x.gnf','wb').write(x); q=gnf.load('/tmp/x.gnf')[0]
        return np.array(Image.fromarray(q,'RGBA').resize(size,Image.LANCZOS) if size and q.shape[:2]!=(size[1],size[0]) else q).astype('f4')
    def solid(q,al): m=al>200; return q[m][:,:3].mean(0),q[m][:,:3].std(0)
    c14,s14=im(g14('haircap_col.gnf')),im(g14('haircap_sshift.gnf')); cm,_=solid(c14,c14[...,3]); sm,ss=solid(s14,c14[...,3]); rep.append(f'LIVE 14 hair colour {cm.round()}, shift {sm.round()}')
    C=np.zeros((1024,2048,4),'f4'); S=C.copy(); C[...,:3]=cm; S[...,:3]=sm
    def put(col,shift,alpha,X,Y,w,q,boost=1.):
        g=col[...,:3].mean(2); m=alpha>200; g=g/max(g[m].mean(),1); g=np.clip(1+(g-1)*boost,.35,2.6); C[Y:Y+q,X:X+w,:3]=np.clip(cm[None,None]*g[...,None],0,255); C[Y:Y+q,X:X+w,3]=alpha
        z=shift; z=(z-z[m].mean())/max(z[m].std(),1); S[Y:Y+q,X:X+w,:3]=np.clip(sm+z[...,None]*ss,0,255); S[Y:Y+q,X:X+w,3]=alpha
    hc=im(g19('haircap_col.gnf'),(1024,1024)); put(hc,im(g19('haircap_sshift.gnf'),(1024,1024))[...,0],hc[...,3],0,0,1024,1024)
    if bm:
        bc=im(g19('beardcap_col.gnf'),(1024,512)); put(bc,im(g19('beardcap_sshift.gnf'),(1024,512))[...,0],bc[...,3],1024,0,1024,512,2.6)
        cd=im(g19('beardcards_sshift.gnf'),(1024,512)); st=np.clip(cd[...,0]*1.15,0,255); put(np.repeat((30+cd[...,:1]*.12+np.linspace(26,0,512)[:,None,None]),4,2),cd[...,0],st,1024,512,1024,512,1.6) # tips lighter than roots
    like=g14('head_norm.gnf'); new[f'{name}_haircap_col.gnf']=texture(C,like,''); new[f'{name}_haircap_sshift.gnf']=texture(S,like,'')
    # The scalp under the haircut, a little darker, as thick hair shades it.
    import moderngl
    cc=im(g19('head_col.gnf')); W0,H0=512,256; ctx=moderngl.create_standalone_context(require=430,backend='egl')
    pr=ctx.program(vertex_shader='#version 430\nin vec3 p;in vec2 t;out vec3 q;void main(){q=p;gl_Position=vec4(t*2.-1.,0,1);}',fragment_shader='#version 430\nin vec3 q;out vec4 o;void main(){o=vec4(q,1);}')
    fb=ctx.framebuffer([ctx.texture((W0,H0),4,dtype='f4')]); fb.use(); fb.clear(0,0,0,0)
    ctx.vertex_array(pr,[(ctx.buffer(np.concatenate([h[:,:3],a['t0']],1).astype('f4').tobytes()),'3f 2f','p','t')],ctx.buffer(A.tris(3).astype('u4').tobytes())).render()
    pos=np.frombuffer(fb.read(components=4,dtype='f4'),'f4').reshape(H0,W0,4)
    nh=sep[0][0]; q,_,t,bb=heads.samples(P[:nh].astype('f8'),tri[:sep[0][1]],5); uv=np.einsum('bi,bij->bj',bb,T[:nh][tri[t]][:,:,:2]); al=C[np.clip((uv[:,1]*1024).astype(int),0,1023),np.clip((uv[:,0]*2048).astype(int),0,2047),3]
    d,j=cKDTree(q).query(pos[...,:3].reshape(-1,3)); m=(al[j]*(d<.03)).reshape(H0,W0)*(pos[...,3]>0); m=np.array(Image.fromarray(gaussian_filter(m,1.2).astype('f4')).resize((2048,1024),Image.BICUBIC))/255
    m=np.clip(m,0,1)[...,None]*.6; cc[...,:3]=cc[...,:3]*(1-m)+cm*m; new[f'{name}_head_col.gnf']=bc7(cc,g19('head_spec.gnf')[:256])
    return new,rep
if __name__=='__main__':
    name=sys.argv[1]
    d14={os.path.basename(f):open(f,'rb').read() for f in glob.glob('c14/*')}; d19={os.path.basename(f):open(f,'rb').read() for f in glob.glob('c19/*')}
    new,rep=full(name,d14,d19,'--no-headband' in sys.argv); print('\n'.join(map(str,rep)))
    for f in d14: open('n14/'+f,'wb').write(new.get(f,d14[f]))
    big=open(f'a14/player_{name}_bigfile.big','rb').read(); out=pack(big,{f:chunk(x) for f,x in new.items()}); open('mods/Player_JamesLebron_Bigfile.big','wb').write(out)
    got={n:unchunk(out[o:o+s]) for n,o,s in entries(out)}; assert all(got[n]==new.get(n,d14[n]) for n in got) and len(got)==len(d14); print('read back: all',len(got),'files right;',len(big),'->',len(out))
