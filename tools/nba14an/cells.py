"""cells.py <database>: every entry of a context database in words"""
from cdb import *
def cells(name):
    for k in X.R:
        if X.R[k][1]['name']=='ContextDatabaseAsset' and X.v(k).get('__name')==name: break
    else: raise KeyError(name)
    T,t,b,_=X.R[k]; FD=[r[2] for r in ref(X,k,'FieldDescriptionAssets')]; out=[]
    for u,o,v in ref(X,k,'EntryAssets'):
        n,_,q=struct.unpack_from('>IIQ',b,o); q+=32-32; C=[]
        for i in range(n):
            p=struct.unpack_from('>Q',b,q+8*i)[0]; C.append((p+32,struct.unpack_from('>i3f',b,p+32)))
        out.append((X.key(v['Asset']),nm(X.key(v['Asset']))[1] if X.key(v['Asset']) in X.R else '?',C))
    return k,FD,out
if __name__=='__main__':
    for n in sys.argv[1:]:
        k,FD,E=cells(n); print('##',n); print([(d['FieldName'],d['FieldType'],round(d['FloatDefault0'],2),round(d['FloatDefault1'],2)) for d in FD])
        for g,a,C in E: print('%-52s'%a[:52],' | '.join('%d %.2f..%.2f %.2f'%c for _,c in C))
