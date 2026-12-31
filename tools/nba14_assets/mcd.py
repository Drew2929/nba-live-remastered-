import struct,re,numpy as np
T={'f32':('<f4',4),'f16':('<f2',2),'u8':('u1',1),'u8n':('u1',1)}
class Model:
    """The meshes of a .mcd model of either game: named vertex arrays and triangle lists."""
    def __init__(s,data):
        s.d=bytearray(data); d=bytes(data); g=d.index(b'MOEG'); s.fmt=[]; o=d.index(b'TMFV',g)
        s.fmt=[m[1].decode() for m in re.finditer(rb'TMFV.{4}([\w: ]+)\0',d,re.S)]
        s.streams=[]; s.index=[]; s.mesh=[]
        for m in re.finditer(b'MRTS\0\2\0\0\0',d):
            p=m.start(); n,st,f=struct.unpack('<III',d[p+9:p+21]); s.streams.append((p+21,n,st,f))
        for m in re.finditer(rb'XDNI\0\0\0\0\0(....)61DI',d,re.S):
            n=struct.unpack('<I',m[1])[0]; s.index.append((m.end(),n))
        for m in re.finditer(rb'HSEM\0\0\0\0TSLT(.{36})',d,re.S): s.mesh.append(struct.unpack('<9I',m[1]))
    def fields(s,f):
        r={}; o=0
        for x in s.fmt[f].split():
            a=x.split(':'); c=re.match(r'(\d)(.*)',a[-1]); t,b=T[c[2]]; n=int(c[1]); r[a[0]]=(o,t,n); o+=b*n
        return r,o
    def arrays(s,k):
        """Vertex data of mesh k: name -> (stream, view into the file)."""
        starts=[i for i,(p,n,st,f) in enumerate(s.streams) if i==0 or 'p0' in s.fields(f)[0]]
        a=starts[k]; b=starts[k+1] if k+1<len(starts) else len(s.streams); r={}
        for p,n,st,f in s.streams[a:b]:
            fl,size=s.fields(f); assert size==st,(fl,size,st)
            v=np.frombuffer(memoryview(s.d),'u1',n*st,p).reshape(n,st)
            for nm,(o,t,c) in fl.items():
                r[nm]=np.lib.stride_tricks.as_strided(np.frombuffer(memoryview(s.d),t,c,p+o),(n,c),(st,np.dtype(t).itemsize),writeable=True)
        return r
    def tris(s,k):
        o,n=s.index[k]; return np.frombuffer(memoryview(s.d),'<u2',n,o).reshape(-1,3)
