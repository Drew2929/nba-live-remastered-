# every record of a package: kind, name, and the values of its base (for the clips: what the channels drive)
import sys; from show import *
def dump(path,want,n=3):
    k=0
    for e,T,t,b in kinds(open(path,'rb').read()):
        if t and t['name'] in want:
            v=val(e,T,t,b,32); print(t['name'],v.get('__name')); F=[f for f in t['fields'] if f['name']=='__base'][0]
            o,=struct.unpack_from(e+'Q',b,32+F['off']); print('  base at',o,len(b))
            # the base's type id at the head of its record
            print('  ',b[o-16:o+16].hex() if 16<=o<len(b) else '', [ (hex(h),x['name']) for h,x in ((x['hash'],x) for x in T.values()) if struct.pack(e+'I',h) in b[:o+64]][:6]); k+=1
            if k>=n: break
dump(sys.argv[1],sys.argv[2].split(','))
