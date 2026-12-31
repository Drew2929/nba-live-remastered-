import struct,pickle; from show import kinds,val
def table():
    c=open('siglist.bin','rb').read(); K=struct.unpack_from('>164I',c,0x68) ; return K
if __name__=='__main__':
    L=[]
    b=open('common_catch.cba','rb').read(); N={}
    for e,T,t,x in kinds(b):
        if t and t['name']=='BBallPlayerSignatureMovesAsset':
            v=val(e,T,t,x,32); G=v['__guid']; N[struct.pack('>IHH',G['Data1'],G['Data2'],G['Data3'])+bytes(G['Data4'])]=v
    c=open('siglist.bin','rb').read(); print(c[96:120].hex()); K=table(); K2=struct.unpack_from('<164I',c,0x68); print(K[:10],K2[:10])
    for i in range(164): L.append((K[i],N[c[760+16*i:776+16*i]]))
    L.sort(key=lambda x:x[0]); pickle.dump(L,open('sigtable.pk','wb'))
    print([(k,v['__name'][16:]) for k,v in L])
