"""LIVE 14: change the moments of the tags in common.cba, in place."""
import struct,re,collections,pickle,sys; from bo import *
class Edit:
    def __init__(s,path):
        s.d=bytearray(open(path,'rb').read()); s.at={}; p=0; d=s.d
        while p<len(d) and d[p:p+7]==b'GD.STRM':
            tot,x=struct.unpack_from('>II',d,p+8); q=p+16; H={}
            while q<p+tot:
                z,_=struct.unpack_from('>II',d,q+8)
                if d[q:q+7]==b'GD.REFL': T=refl(bytes(d[q+16:q+z]),'>'); H={t['hash']:t for t in T.values()}
                else:
                    b=d[q+16:q+min(z,64)]; h=[struct.unpack_from('>I',b,k)[0] for k in range(0,40,4) if k+4<=len(b)]; t=next((H[y] for y in h if y in H and y>255),None)
                    if t:
                        f=next((f for f in t['fields'] if f['name']=='__guid'),None)
                        if f: g=bytes(d[q+16+32+f['off']:q+16+48+f['off']]); s.at[g]=(q+16,T,t)
                q+=z
            p+=tot
        s.n=0
    def field(s,g,name):
        """offset of a float field, looked for down the bases too"""
        o,T,t=s.at[g]; base=32
        for _ in range(6):
            for f in t['fields']:
                if f['name']==name: return o+base+f['off']
            F=[f for f in t['fields'] if f['name']=='__base']
            if not F: return None
            q,=struct.unpack_from('>Q',s.d,o+base+F[0]['off'])
            hs=struct.unpack_from('>8I',s.d,o+q); u=next((x for x in T.values() if x['hash'] in hs and x['hash']>255),None)
            if not u: return None
            t=u; base=q+32
    def get(s,g,name): a=s.field(g,name); return struct.unpack_from('>f',s.d,a)[0]
    def set(s,g,name,v): struct.pack_into('>f',s.d,s.field(g,name),float(v)); s.n+=1
