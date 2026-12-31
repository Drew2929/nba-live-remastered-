import numpy as np,moderngl,sys,struct
from scene import gl
from PIL import Image
W,H=640,180; ctx=moderngl.create_standalone_context(require=450,backend='egl')
s60=3.23376; t=np.tan(np.radians(30/s60)); kx=t*W/H
# camera 12 ft up-ish, looking a little down, at a ball r=1 ft on a floor 25 ft away
pitch=np.radians(14); ys,xs=np.mgrid[0:H,0:W]; X=((xs+.5)/W*2-1)*kx; Y=-((ys+.5)/H*2-1)*t
D=np.stack([X,Y,np.ones_like(X)],-1) # view space, z forward
c,s=np.cos(pitch),np.sin(pitch); R=np.array([[1,0,0],[0,c,-s],[0,s,c]]) # view->world: y up
Dw=np.stack([D[...,0],D[...,1]*c-D[...,2]*s,D[...,1]*s+D[...,2]*c],-1); E=np.array([0,7.2,0]); B=np.array([0,1.0,26.0]); r=1.0; B2=np.array([1.9,1.6,25.6]); H2=np.array([.5,1.6,.5])
def hit(o,d,tmax=1e9):
    T=np.full(o.shape[:-1],1e9); N=np.zeros(o.shape)
    with np.errstate(all='ignore'):
        q=-o[...,1]/d[...,1]; m=(q>1e-3); T=np.where(m,q,T); N[m]=(0,1,0)
        oc=o-B; b=(oc*d).sum(-1); a=(d*d).sum(-1); cc=(oc*oc).sum(-1)-r*r; k=b*b-a*cc; q=(-b-np.sqrt(k))/a; m=(k>0)&(q>1e-3)&(q<T); T=np.where(m,q,T); N[m]=((o+d*q[...,None])-B)[m]/r
        t1=(B2-H2-o)/d; t2=(B2+H2-o)/d; lo=np.minimum(t1,t2); hi=np.maximum(t1,t2); q=lo.max(-1); m=(q<hi.min(-1))&(q>1e-3)&(q<T); T=np.where(m,q,T); ax=lo.argmax(-1); n=np.zeros(o.shape); np.put_along_axis(n,ax[...,None],-np.sign(np.take_along_axis(d,ax[...,None],-1)),-1); N[m]=n[m]
    return T,N
T,N=hit(np.broadcast_to(E,Dw.shape),Dw); depth=T.astype('f4'); P=E+Dw*T[...,None]
rng=np.random.default_rng(1); ref=np.zeros((H,W)); n=400; R0=1.15
for i in range(n):
    u1,u2=rng.random((2,H,W)); ph=2*np.pi*u1; z=np.sqrt(1-u2); rr=np.sqrt(u2); h=np.where(np.abs(N[...,:1])>.9,[[0,1,0]],[[1,0,0]]); a=np.cross(N,h); a/=np.linalg.norm(a,axis=-1,keepdims=True)+1e-9; b=np.cross(N,a)
    d=a*(np.cos(ph)*rr)[...,None]+b*(np.sin(ph)*rr)[...,None]+N*z[...,None]; q,_=hit(P+N*1e-3,d); fall=np.clip(1.6-1.6*q/R0,0,1); ref+=1-fall
ref/=n
f=gl(sys.argv[1]).replace('o = L14_open','o = L14_open').replace('pow(o, 1.35)','o')
pr=ctx.program(vertex_shader='#version 450\nlayout(location=0) out vec4 a;void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);a=vec4(p,0,0);gl_Position=vec4(p*2.-1.,0,1);}',fragment_shader=f)
tx=ctx.texture((W,H),1,depth.tobytes(),dtype='f4'); tx.filter=(moderngl.NEAREST,)*2; tx.use(0); pr['fs_img0']=0
b=ctx.buffer(struct.pack('<28f',W,H,1/W,1/H,.15,.2,s60,0,.5,.7,*[0]*18)); b.bind_to_storage_buffer(0)
fb=ctx.framebuffer([ctx.texture((W,H),1,dtype='f4')]); fb.use(); ctx.vertex_array(pr,[]).render(vertices=3); o=np.frombuffer(fb.read(components=1,dtype='f4'),'f4').reshape(H,W)
from scipy.ndimage import uniform_filter
o4=uniform_filter(o,5); m=(T<60)
print('mean ref %.3f ours %.3f, mean abs diff %.3f, corr %.3f'%(ref[m].mean(),o4[m].mean(),np.abs(o4-ref)[m].mean(),np.corrcoef(o4[m],ref[m])[0,1]))
Image.fromarray((np.clip(np.concatenate([ref,o4,o],0)[:, :],0,1)*255).astype('u1')).crop((160,0,560,H*3)).resize((1200,H*9)).save('work/ao.png')
