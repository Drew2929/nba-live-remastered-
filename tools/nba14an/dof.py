"""Names of the movement channels: DofId -> 'Rig.Joint.q', and each game's rest pose."""
import pickle,struct
def gid(g): return g['Data1'] if len(g)==1 else (g['Data1'],g['Data2'],g['Data3'],tuple(g['Data4']))
def table(f):
    R=pickle.load(open(f,'rb')); L={gid(v.get('__guid') or v['__key']):v for p,n,v,b,e in R if 'Slots' in v}
    rig=[v for p,n,v,b,e in R if n=='RigAsset' and v['__name']=='Player_Antrig'][0]; N={}
    ix=list(rig['DofSetIdIndices'])+[len(rig['DofIds'])]
    for k,s in enumerate(rig['RigDofSets']):
        a=L.get(gid(s))
        if a is None: print('no layout for',k,ix[k:k+2]); continue
        for j,sl in enumerate(a['Slots']):
            if ix[k]+j<ix[k+1]: N[rig['DofIds'][ix[k]+j]]=a['__name']+'.'+sl['Name']
    rest={}
    inv={v:k for k,v in N.items()}
    for key in ('DefaultVector4Values','DefaultVector3Values','DefaultFloatValues'):
        for q in rig[key]:
            i=q.get('DofId') if 'DofId' in q else inv.get(q['DofName']); v=q['Value']; rest[i]=tuple(v.values()) if isinstance(v,dict) else v
    ctd={gid(v.get('__guid') or v['__key']):v['DofIds'] for p,n,v,b,e in R if n=='ChannelToDofAsset'}
    sk=[v for p,n,v,b,e in R if n=='SkeletonAsset' and (len(v['Joints']) in(248,300) or v['__name']=='Player_Skeleton' and len(v['Joints'])==284)][0]
    return N,rest,ctd,[(j['JointName'],j['ParentIndex']) for j in sk['Joints']]
