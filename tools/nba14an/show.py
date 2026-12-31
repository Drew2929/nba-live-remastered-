import sys,struct; from gd import *
PR={'Bool':('B',1),'Int8':('b',1),'UInt8':('B',1),'Int16':('h',2),'UInt16':('H',2),'Int32':('i',4),'UInt32':('I',4),'Int64':('q',8),'UInt64':('Q',8),'Float':('f',4)}
al=lambda u:(u['size']+max(u['align'],1)-1)//max(u['align'],1)*max(u['align'],1)
def val(e,T,t,b,base,depth=0):
    if t['name'] in PR: f,_=PR[t['name']]; return struct.unpack_from(e+f,b,base)[0]
    r={}
    for F in t['fields']:
        u=T.get(F['ty']); o=base+F['off']
        if u is None: r[F['name']]=None; continue
        if F['arr']:
            c,n,_=struct.unpack_from(e+'III',b,o); p,=struct.unpack_from(e+'I',b,o+8); 
            n0,n1,p,x=struct.unpack_from(e+'IIII',b,o)
            if p==0 and n0: p=x
            if u['name'] in PR: v=struct.unpack_from(e+'%d'%n0+PR[u['name']][0],b,p) if n0 and p+n0*PR[u['name']][1]<=len(b) else (n0,n1,p,x)
            else: v=[val(e,T,u,b,p+k*al(u),depth+1) for k in range(min(n0,400))] if depth<3 and p+n0*u['size']<=len(b) else (n0,n1,p,x)
        elif F['cnt']>1: v=[val(e,T,u,b,o+k*al(u),depth+1) for k in range(F['cnt'])]
        elif u['name']=='String': n0,n1,p,x=struct.unpack_from(e+'IIII',b,o); p=p or x; v=b[p:p+n0].split(b'\0')[0].decode('latin1')
        else: v=val(e,T,u,b,o,depth+1)
        r[F['name']]=v
    return r
if __name__=='__main__':
    n=0
    for e,T,t,b in kinds(open(sys.argv[1],'rb').read()):
        if t and t['name']==sys.argv[2]:
            print(t['name'],t['size'],[(F['name'],T[F['ty']]['name'],F['off'],F['cnt'],F['arr'],F['el']) for F in t['fields']]); print(b[:64].hex()); print(len(b)); n+=1
            if n>=int(sys.argv[3]): break
