"""changes single numbers of single assets in common.cba: tun.py <in> <out> Type:Name:Field=value ..."""
import sys,struct; from gd import *; from show import val
src=bytearray(open(sys.argv[1],'rb').read()); W=[]
for a in sys.argv[3:]: l,v=a.rsplit('=',1); t,n,f=l.split(':'); W.append((t,n,f,float(v)))
ks=[(t['name'],T,t,b) for e,T,t,b in kinds(bytes(src)) if t and t['name'] in {w[0] for w in W}]; bs=bytes(src)
for t,n,f,v in W:
    for tn,T,ty,b in ks:
        if tn==t and (n=='*' or val('>',T,ty,b,32).get('__name')==n):
            F=[x for x in ty['fields'] if x['name']==f][0]; p=bs.find(b); assert bs.count(b)==1; k=T[F['ty']]['name']; o=p+32+F['off']; fm={'Float':'>f','Int32':'>i','UInt32':'>I','Bool':'>B','UInt8':'>B'}[k]; print(t,f,struct.unpack_from(fm,src,o)[0],'->',v); struct.pack_into(fm,src,o,v if k=='Float' else int(v))
open(sys.argv[2],'wb').write(src)
