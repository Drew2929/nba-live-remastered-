from bo import *
def ref(X,k,field,b0=None):
    """follow an embedded pointer field: list of (type, values)"""
    T,t,b,p=X.R[k]; F=[f for f in t['fields'] if f['name']==field][0]; o=32+F['off']; out=[]
    def at(q):
        if not 0<q<len(b)-16: return None
        hs=struct.unpack_from(X.e+'8I',b,q); u=next((x for x in T.values() if x['hash'] in hs and x['hash']>255),None)
        return (u,q+32,val(X.e,T,u,b,q+32)) if u else None
    if F['arr']:
        n,_,q=struct.unpack_from(X.e+'IIQ',b,o); return [at(struct.unpack_from(X.e+'Q',b,q+8*i)[0]) for i in range(n)]
    return at(struct.unpack_from(X.e+'Q',b,o)[0])
if __name__=='__main__':
    X=g14(); W=users(X)
    n='PhysDrb_Stop_BigMdSkill_MdGrd_Veer_000_Walk__P01'; k=X.by[('ClipControllerAsset',n)]; u=[*W[k]][0]; w=[*W[u]][0]; z=[*W[w]][0]
    r=ref(X,z,'WarpAsset'); print(r[0]['name'],{a:(b if not isinstance(b,(list,tuple)) else (len(b),b[:6])) for a,b in r[2].items()}); print([ (f['name'],f['arr']) for f in r[0]['fields']])
    k=[k for k,(T,t,b,p) in X.R.items() if t['name']=='ContextDatabaseAsset' and X.v(k).get('__name')=='Cdb_PhysDrb_Stop'][0]
    for f in('FieldDescriptionAssets','EntryAssets'):
        R=ref(X,k,f); print(f,len(R)); 
        for r in R[:3]: print('  ',r and (r[0]['name'],str(r[2])[:700]))
