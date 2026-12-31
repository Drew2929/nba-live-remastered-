import sys; from show import *
skip={'__guid','__key','__base','__name'}
def dump(path,only=None):
    for e,T,t,b in kinds(open(path,'rb').read()):
        if not t or t['name']=='VbrAnimationAsset' or (only and not any(o in t['name'] for o in only)): continue
        F=[f for f in t['fields'] if f['name']=='__base']
        def rec(t,o,ind):
            v=val(e,T,t,b,o); print(ind+t['name'],v.get('__name',''),str({k:x for k,x in v.items() if k not in skip})[:420])
            if F2:=[f for f in t['fields'] if f['name']=='__base']:
                p,=struct.unpack_from(e+'Q',b,o+F2[0]['off'])
                if 0<p<len(b)-32:
                    h=struct.unpack_from(e+'8I',b,p); u=next((x for x in T.values() if x['hash'] in h and x['hash']>255),None)
                    if u and len(ind)<8: rec(u,p+32,ind+'  ')
        rec(t,32,'')
if __name__=='__main__': dump(sys.argv[1],sys.argv[2].split(',') if len(sys.argv)>2 else None)
