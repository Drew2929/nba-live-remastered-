"""Portraits out of the converted scans, for players LIVE 19 has no picture of: head, hair, body and road jersey, studio light, clear ground (512 x 512)"""
import sys,os; sys.path[:0]=['/home/claude/danilenko22/nba-live-19-ps4-port-windows/tools/nba14_assets']
import numpy as np,moderngl; from mcd import Model; from PIL import Image
D='/home/claude/pf/'; ctx=moderngl.create_standalone_context(require=430,backend='egl')
VS='''#version 430
uniform mat4 mvp; in vec3 p; in vec3 n; in vec4 g; in vec2 t; in vec2 u; out vec2 U; out vec3 P; out vec3 N; out vec4 G; out vec2 T; void main(){P=p;N=n;G=g;T=t;U=u;gl_Position=mvp*vec4(p,1);}'''
FS='''#version 430
uniform sampler2D c; uniform sampler2D nm; uniform sampler2D cap; uniform int mode; uniform vec3 eye; uniform vec3 tint; uniform float amb; uniform float cut;
in vec3 P; in vec3 N; in vec4 G; in vec2 T; in vec2 U; out vec4 o;
vec3 lin(vec3 x){return pow(x,vec3(2.2));}
float wrap(vec3 n,vec3 l,float w){return max((dot(n,l)+w)/(1+w),0);}
void main(){
 vec4 a=texture(c,T); vec3 n=normalize(N); vec3 V=normalize(eye-P); float al=1; vec3 col=a.rgb;
 if(mode==5){vec4 q=texture(cap,T); col=q.rgb; al=q.a; if(al<cut)discard;}
 if(mode==1){vec4 q=texture(cap,T); al=clamp(q.g*1.25,0,1); if(al<cut)discard; col=tint*(.75+.5*q.r);}
 if(mode==0||mode==3){ if(dot(G.xyz,G.xyz)>.1){vec3 g=normalize(G.xyz-n*dot(G.xyz,n)); vec3 b=cross(n,g)*(G.w==0?1:sign(G.w)); vec2 m=texture(nm,T).rg*2-1; n=normalize(n+ (g*m.x+b*m.y)*(mode==0?.75:0.));} if(mode==0){vec4 q=texture(cap,U); col=mix(col,q.rgb,q.a);} }
 if(mode==1&&dot(n,V)<0)n=-n;
 col=lin(col); vec3 K=normalize(vec3(-.45,.45,.9)),F=normalize(vec3(.7,.15,.75)),R1=normalize(vec3(.9,.5,-.6)),R2=normalize(vec3(-.9,.5,-.6)),T0=normalize(vec3(0,1,.35));
 float w=mode==0?.35:.15; vec3 L=vec3(1.0,.97,.93)*1.55*wrap(n,K,w)+vec3(.93,.96,1)*.85*wrap(n,F,w)+.45*wrap(n,T0,.2)+vec3(.35)*amb*(.6+.4*n.y)+.35*(wrap(n,R1,0)+wrap(n,R2,0));
 if(mode==0){float sh=smoothstep(5.62,5.42,P.y)*smoothstep(-.35,.1,P.z); L*=1-.38*sh;} if(mode==3||mode==4){float d=length((P-vec3(0,5.45,-.05))*vec3(1.1,1.,1.)); L*=mix(.55,1.,smoothstep(.18,.5,d));}
 vec3 H=normalize(K+V),H2=normalize(F+V); float ks=mode==0?.055:mode==2?.5:mode==1||mode==5?.015:.02,e=mode==0?22:mode==2?220:mode==1?14:10; float s=ks*(pow(max(dot(n,H),0),e)*1.5+pow(max(dot(n,H2),0),e)); float fr=mode==0?.05*pow(1-max(dot(n,V),0),4):0;
 vec3 r=col*L*.62+s+fr; r=r/(1+r*.18); o=vec4(pow(clamp(r,0,1),vec3(1/2.2)),(mode==1||mode==5)&&cut<.1?al:1);}'''
prog=ctx.program(vertex_shader=VS,fragment_shader=FS)
def tex(i,unit,sharp=False):
    t=ctx.texture(i.shape[1::-1],4,np.ascontiguousarray(i).tobytes())
    if sharp: t.filter=(moderngl.LINEAR,moderngl.LINEAR)
    else: t.build_mipmaps(); t.anisotropy=8
    t.use(unit); return t
one=np.full((4,4,4),128,'u1'); none=np.zeros((4,4,4),'u1')
def rd(p): return np.asarray(Image.open(p).convert('RGBA')) if os.path.exists(p) else None
def scene(parts,SS=1536,eye=(0,5.98,6.2),look=(0,5.98,0),f=300*3,shift=0):
    fb=ctx.simple_framebuffer((SS,SS),4,samples=4); fb.use(); fb.depth_mask=True; fb.clear(0,0,0,0); ctx.enable(moderngl.DEPTH_TEST)
    E=np.array(eye,float); z=E-np.array(look,float); z/=np.linalg.norm(z); x=np.cross([0,1,0],z); x/=np.linalg.norm(x); y=np.cross(z,x); V=np.eye(4); V[:3,:3]=[x,y,z]; V[:3,3]=-V[:3,:3]@E
    d=np.linalg.norm(E-np.array(look)); k=2*f*d/SS; n_,f_=1.,20.; Pm=np.array([[k,0,0,0],[0,k,shift,0],[0,0,-(f_+n_)/(f_-n_),-2*f_*n_/(f_-n_)],[0,0,-1,0]]); prog['mvp'].write((Pm@V).T.astype('f4').tobytes()); prog['eye']=tuple(E)
    for a,I,c,nm,cap,mode,tint,cut in [p+(.45,) for p in parts]+[p+(.03,) for p in parts if p[5] in(1,5)]:
        if cut<.1: ctx.enable(moderngl.BLEND); ctx.blend_func=(moderngl.SRC_ALPHA,moderngl.ONE_MINUS_SRC_ALPHA,moderngl.ONE,moderngl.ONE_MINUS_SRC_ALPHA); fb.depth_mask=False
        else: ctx.disable(moderngl.BLEND); fb.depth_mask=True
        prog['cut']=cut
        ts=[tex(c,0),tex(nm if nm is not None else one,1),tex(cap if cap is not None else none,2,mode==1)]; prog['c']=0; prog['nm']=1; prog['cap']=2; prog['mode']=mode; prog['tint']=tint; prog['amb']=1.
        n=len(a['p0']); g=a['g0'] if 'g0' in a else np.zeros((n,4)); g=np.c_[g[:,:3],g[:,3] if g.shape[1]>3 else np.ones(n)]
        vb=ctx.buffer(np.concatenate([a['p0'][:,:3],a['n0'][:,:3],g,a['t0'][:,:2],a['t1'][:,:2] if 't1' in a else a['t0'][:,:2]],1).astype('f4').tobytes()); ctx.vertex_array(prog,[(vb,'3f 3f 4f 2f 2f','p','n','g','t','u')],ctx.buffer(I.astype('u4').tobytes())).render()
    r=ctx.simple_framebuffer((SS,SS),4); ctx.copy_framebuffer(r,fb); return np.frombuffer(r.read(components=4),'u1').reshape(SS,SS,4)[::-1]
def mesh(f): m=Model(open(D+f+'.mcd','rb').read()); return [(m.arrays(k),m.tris(k)) for k in range(len(m.index))]
BODY,JER=mesh('playerbase_bodyupper_lod0_model')[0],mesh('jersey_vneck_avg_lod0_model')[0]
def portrait(src,team,light=False):
    P=[]; H=mesh(f'{src}_head_lod0_model'); col,nm,cap,body=(rd(f'{D}{src}_{x}.png') for x in('head_col','head_norm','haircap_col','body_col')); bc=rd(f'{D}{src}_beardcap_col.png')
    hair=(.03,.025,.022)
    if cap is not None: q=cap[cap[...,3]>120]; hair=tuple(np.median(q[:,:3],0)/255) if len(q) else hair
    if bc is not None: 
        q=np.asarray(Image.fromarray(bc).resize(cap.shape[1::-1])).astype('f4'); a=cap.astype('f4'); al=np.maximum(a[...,3:],q[...,3:]); m=q[...,3:]>a[...,3:]; cap=np.concatenate([np.where(m,q[...,:3],a[...,:3]),al],-1).astype('u1')
    eyes=rd(D+('eyes_brn_sc1_col.png' if light else 'eyes_brndrk_sc1_col.png'))
    for k in(0,1): P.append((H[k][0],H[k][1],eyes,None,None,2,(0,0,0)))
    P.append((H[3][0],H[3][1],col,nm,cap,0,(0,0,0))); P.append((BODY[0],BODY[1],body,None,None,4,(0,0,0))); P.append((JER[0],JER[1],rd(f'{D}{team}_roadjersey.png'),None,None,3,(0,0,0)))
    for w in('hair','beard'):
        if os.path.exists(f'{D}{src}_{w}_lod0_model.mcd'):
            c=rd(f'{D}{src}_{w}cards_sshift.png')
            if c is None: continue
            q=rd(f'{D}{src}_{w}cap_col.png')
            for j,a,I in sorted([(0 if len(I)/len(a['p0'])<1.45 else 1,a,I) for a,I in mesh(f'{src}_{w}_lod0_model')],key=lambda x:-x[0]): # the shell first, then the cards
                if 'n0' in a: P.append((a,I,one,None,c,1,hair) if j==0 else (a,I,one,None,q,5,hair))
    r=scene(P); a=r.astype('f4'); a[...,:3]*=a[...,3:]/255; a=a.reshape(512,3,512,3,4).mean((1,3)); al=a[...,3:]; return np.concatenate([np.where(al>0,a[...,:3]*255/np.maximum(al,1),0),al],-1).clip(0,255).astype('u1')
if __name__=='__main__':
    W=[]
    for s in sys.argv[1:]:
        n,t=s.split(':'); a=portrait(n,t); Image.fromarray(a).save(f'/home/claude/pf/out_{n}.png'); b=a.astype('f4'); W.append((b[...,:3]*b[...,3:]/255+235*(1-b[...,3:]/255)).astype('u1'))
    Image.fromarray(np.concatenate(W,1)).save('/tmp/w.png')
