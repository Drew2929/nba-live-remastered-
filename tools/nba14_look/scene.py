"""LeBron's head drawn with the game's own compiled shaders, the lamps and the numbers of a captured frame."""
import sys,re,subprocess,struct,numpy as np,moderngl
sys.path.insert(0,'/home/claude/l19'); import os
from PIL import Image
from mcd import Model; import gnf
t=open('/home/claude/light/f.txt').read(); BUF={}
for m in re.finditer(r'  buffer stage 9d4bd28fde15cc09 slot (\d+) at (\w+) size (\d+):\n((?:    \[.*\n?)+)',t):
    BUF[m[1]]=(int(m[3]),[float(x) for l in m[4].split('\n') for x in l.split(']')[-1].split()])
def gl(spv,stage='fs'):
    s=subprocess.run(['spirv-cross','--version','460','--vulkan-semantics',spv],capture_output=True,text=True).stdout
    s=re.sub(r'uintBitsToFloat\(subgroupQuadBroadcast\((\w+), 1u\)\) - uintBitsToFloat\(subgroupQuadBroadcast\(\1, 0u\)\)',r'dFdxFine(uintBitsToFloat(\1))',s)
    s=re.sub(r'uintBitsToFloat\(subgroupQuadBroadcast\((\w+), 2u\)\) - uintBitsToFloat\(subgroupQuadBroadcast\(\1, 0u\)\)',r'dFdyFine(uintBitsToFloat(\1))',s)
    s=re.sub(r'#extension GL_(KHR_shader_subgroup|EXT_shader)[^\n]*\n','',s); s=re.sub(r'#if defined\(GL_ARB_gpu_shader_int64\)[\s\S]*?#endif\n','',s)
    s=re.sub(r'layout\(set = 0, binding = \d+\) uniform sampler \w+;\n','',s); s=re.sub(r'layout\(set = 0, binding = (\d+)\) uniform texture2D',r'uniform sampler2D',s)
    s=re.sub(r'sampler2D\((fs_img\d+), fs_samp\d+\)',r'\1',s).replace('set = 0, ','').replace('layout(push_constant, std430) uniform','layout(binding = 9, std140) uniform')
    assert 'subgroup' not in s,re.findall('[^\n]*subgroup[^\n]*',s)[:3]
    for m in list(re.finditer(r'layout\(binding = \d+, std430\) readonly buffer \w+\n\{\n[^}]*\} (\w+);\n',s)):
        if len(re.findall(r'\b'+m[1]+r'\b',s))==1: s=s.replace(m[0],'')
    return re.sub(r'\buint(?:8|16)_t data','uint data',s).replace('#version 460','#version 450')
ctx=moderngl.create_standalone_context(require=450,backend='egl')
VS='''#version 450
uniform mat4 vp; in vec3 p; in vec3 n; in vec3 g; in vec2 t;
layout(location=0) centroid out vec4 a0; layout(location=1) centroid out vec4 a1; layout(location=2) centroid out vec4 a2; layout(location=3) centroid out vec4 a3; layout(location=4) centroid out vec4 a4;
void main(){a0=vec4(t,0,0);a1=vec4(n,0);a2=vec4(g,0);a3=vec4(p,0);gl_Position=vp*vec4(p,1);a4=gl_Position;}'''
# The names of LeBron's pictures by the shader's order: normal, shine, bounce light, colour, occlusion.
SRC='/home/claude/l19/n14'; T={k:gnf.load(f'{SRC}/jameslebron_head_{k}.gnf')[0] for k in('norm','spec','col')}
def scene(spv,yaw=0.5,sweat=None,S=1000,patch={},eye=2.2,fov=30,at=(6,5.86,8),push=None,lift=0.):
    f=gl(spv); f=f.replace('layout(push_constant','layout(push_constant'); prog=ctx.program(vertex_shader=VS,fragment_shader=f)
    pc=np.zeros(64,'u4'); pc[30]=0 if push is None else push; ub=ctx.buffer(pc.tobytes()); ub.bind_to_uniform_block(9)
    m=Model(open(f'{SRC}/jameslebron_head_lod0_model.mcd','rb').read()); a=m.arrays(3); P=a['p0'][:,:3]+np.array([at[0],0,at[2]])
    c=np.array(at); e=c+eye*np.array([np.sin(yaw),lift,np.cos(yaw)]); z=(e-c)/np.linalg.norm(e-c); x=np.cross([0,1,0],z); x/=np.linalg.norm(x); y=np.cross(z,x)
    V=np.eye(4); V[0,:3],V[1,:3],V[2,:3]=x,y,z; V[:3,3]=-V[:3,:3]@e; k=1/np.tan(np.radians(fov)/2); n,far=.1,500
    Pm=np.array([[k,0,0,0],[0,k,0,0],[0,0,far/(n-far),n*far/(n-far)],[0,0,-1,0]]); prog['vp'].write((Pm@V).T.astype('f4').tobytes())
    def ssbo(i,v,size=None): b=np.asarray(v,'f4').tobytes() if not isinstance(v,bytes) else v; b=b.ljust(size or len(b),b'\0'); q=ctx.buffer(b); q.bind_to_storage_buffer(i); return q
    keep=[]; cam=list(BUF['1'][1]); cam[67],cam[71],cam[75]=e; mat=list(BUF['1002'][1]); sc=list(BUF['3'][1])
    for (s,i),v in patch.items(): {'mat':mat,'scene':sc}[s][i]=v
    lights=np.array(BUF['7'][1],'f4')[:21*24]; N=21
    tile=np.zeros(491520//4,'u4').reshape(-1,2); tile[:,1]=N; lst=np.arange(4096,dtype='u4')%N
    keep+=[ssbo(0,BUF['1000'][1]),ssbo(1,cam,480),ssbo(2,mat,112),ssbo(3,sc,480),ssbo(4,struct.pack('<8f',320,96,0,0,1/5120,1/1440,0,0)),ssbo(5,tile.tobytes()),ssbo(6,lst.tobytes()),ssbo(7,lights,98304)]
    white=np.ones((4,4,4),'f4'); env=white*np.array([.52,.43,.34,1],'f4')
    names=sorted([x for x in prog if x.startswith('fs_img')],key=lambda x:int(re.search(r'fs_img(\d+)',x)[1])); tex=[('norm',T['norm']),('spec',T['spec']),('env',env),('col',T['col']),('ao',white)]
    for u,(nm,(q,im)) in enumerate(zip(names,tex)):
        fl=im.dtype!=np.uint8; tt=ctx.texture((im.shape[1],im.shape[0]),4,im.tobytes(),dtype='f4' if fl else 'f1'); tt.build_mipmaps(); tt.anisotropy=8; tt.use(u); prog[nm]=u; keep.append(tt)
    ms=ctx.framebuffer([ctx.renderbuffer((S,S),4,samples=4,dtype='f4')],ctx.depth_renderbuffer((S,S),samples=4)); fb=ctx.framebuffer([ctx.texture((S,S),4,dtype='f4')]); ms.use(); ms.clear(.012,.012,.014,1); ctx.enable(moderngl.DEPTH_TEST)
    vb=ctx.buffer(np.concatenate([P,a['n0'][:,:3],a['g0'][:,:3],a['t0']],1).astype('f4').tobytes())
    vao=ctx.vertex_array(prog,[(vb,'3f 3f 3f 2f','p','n','g','t')],ctx.buffer(m.tris(3).astype('u4').tobytes())); vao.render(); ctx.copy_framebuffer(fb,ms)
    return np.frombuffer(fb.read(components=3,dtype='f4'),'f4').reshape(S,S,3)[::-1]
def show(im): return (np.sqrt(np.clip(im,0,1))*255).astype('u1')
