from show import kinds,val; import re,pickle,collections
b=open('common_catch.cba','rb').read(); L=[]; g={}
for e,T,t,c in kinds(b):
    if t and t['name']=='BBallPlayerSignatureMovesAsset':
        v=val(e,T,t,c,32); L.append(v); G=v['__guid']; g[(G['Data1'],G['Data2'])]=v['__name']
import struct
print(len(L))
raw={struct.pack('<IHH',*[v['__guid'][k] for k in('Data1','Data2','Data3')])+bytes(v['__guid']['Data4']):v for v in L}
raw.update({struct.pack('>IHH',*[v['__guid'][k] for k in('Data1','Data2','Data3')])+bytes(v['__guid']['Data4']):v for v in L})
for e,T,t,c in kinds(b):
    if not t or t['name']=='BBallPlayerSignatureMovesAsset': continue
    h=[(c.find(k),v) for k,v in raw.items() if k in c]
    if h:
        print(t['name'],len(c),len(h),[(F['name'],T[F['ty']]['name'] if F['ty'] in T else F['ty'],F['off'],F['arr']) for F in t['fields']]); h.sort(key=lambda x:x[0]); 
        if len(h)>5: 
            for i,(o,v) in enumerate(h): print(i,o,v['__name'][16:],v['ShotsProxyBankName'][10:],v['DribbleProxyBankName'][10:],sep='|',end='; ')
            print(c[:80].hex()); open('siglist.bin','wb').write(c)
