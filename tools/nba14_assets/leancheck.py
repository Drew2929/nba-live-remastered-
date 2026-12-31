"""Every record that leans on another (word 2 of its body) comes after it."""
import sys; sys.path.insert(0,'/home/claude/l19')
from avault import *
def check(a):
    seen=set(); bad=[]
    for e in a.exp:
        k,c,p=struct.unpack_from('<3I',a.v,e[3])
        if p and (c,p) in a.col and (c,p) not in seen: bad.append((hex(c),hex(k),hex(p)))
        if p and (c,p) not in a.col: bad.append(('elsewhere',hex(c),hex(k),hex(p)))
        seen.add((c,k))
    return bad
if __name__=='__main__':
    for d in sys.argv[1:]:
        b=check(AV(open(d+'.vlt','rb').read(),open(d+'.bin','rb').read())); print(d,len(b),b[:4])
