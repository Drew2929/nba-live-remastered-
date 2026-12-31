import moderngl,numpy as np
from PIL import Image
ctx=moderngl.create_standalone_context(require=430,backend='egl')
VS='''#version 430
uniform mat4 m; in vec3 p; in vec3 n; in vec2 t; out vec3 N; out vec2 T; void main(){N=n;T=t;gl_Position=m*vec4(p,1);}'''
FS='''#version 430
uniform sampler2D c; uniform int mode; in vec3 N; in vec2 T; out vec4 o; void main(){vec4 a=texture(c,T); if(mode==1&&a.a<.35)discard; vec3 n=normalize(N); float l=.25+.75*max(dot(n,normalize(vec3(-.5,.5,.75))),0.)+.3*max(dot(n,normalize(vec3(.8,.2,.4))),0.); vec3 k=a.rgb*a.rgb*l*2.2; o=vec4(sqrt(k),1);}'''
prog=ctx.program(vertex_shader=VS,fragment_shader=FS)
def draw(parts,yaw,S=900,center=(0,5.86,0),h=.95):
    fb=ctx.simple_framebuffer((S,S),4); fb.use(); fb.clear(.16,.17,.19); ctx.enable(moderngl.DEPTH_TEST)
    c,s=np.cos(yaw),np.sin(yaw); R=np.array([[c,0,s],[0,1,0],[-s,0,c]]); k=2/h
    M=np.eye(4); M[:3,:3]=np.diag([k,k,-k*.4])@R; M[:3,3]=-M[:3,:3]@np.array(center); prog['m'].write(M.T.astype('f4').tobytes())
    for P,N,T,I,img,mode in parts:
        t=ctx.texture((img.shape[1],img.shape[0]),4,img.tobytes()); t.build_mipmaps(); t.use(0); prog['mode']=mode
        vb=ctx.buffer(np.concatenate([P[:,:3],N[:,:3],T[:,:2]],1).astype('f4').tobytes())
        ctx.vertex_array(prog,[(vb,'3f 3f 2f','p','n','t')],ctx.buffer(I.astype('u4').tobytes())).render()
    return np.frombuffer(fb.read(components=3),'u1').reshape(S,S,3)[::-1]
