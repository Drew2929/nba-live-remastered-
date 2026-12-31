"""The path of a move as LIVE 14's warp keeps it: a place and a turn for every picture, and the stretches in which it may be bent."""
from sub import *
def warp(X,W,n):
    """[(guid of the warp record, offsets, values)] of the clip's sequences"""
    out=[]
    k=X.by[('ClipControllerAsset',n)]
    for u in W[k]:
        for w in W[u]:
            for z in W[w]:
                if X.R[z][1]['name']!='WarpControllerAsset': continue
                T,t,b,p=X.R[z]; F=[f for f in t['fields'] if f['name']=='WarpAsset'][0]; q,=struct.unpack_from('>Q',b,32+F['off']); 
                if not 0<q<len(b): continue
                wt=[x for x in T.values() if x['name']=='WarpAsset'][0]; ws=[x for x in T.values() if x['name']=='WarpSegment'][0]; h=b.find(struct.pack('>I',wt['hash']),q-16,q+64); O={f['name']:h+20+f['off'] for f in wt['fields']}
                if h<0: continue
                v={}
                for f in wt['fields']:
                    nm=T[f['ty']]['name']
                    if not f['arr'] and nm in PR: v[f['name']]=struct.unpack_from('>'+PR[nm][0],b,O[f['name']])[0]
                pn,_,pp=struct.unpack_from('>IIQ',b,O['Pose']); v['Pose']=[struct.unpack_from('>4f',b,pp+16*i) for i in range(pn)]; tn,_,tp=struct.unpack_from('>IIQ',b,O['TouchTimes']); v['TouchTimes']=struct.unpack_from('>%df'%tn,b,tp) if tn else ()
                sn,_,sp=struct.unpack_from('>IIQ',b,O['Segments']); S=[]
                for i in range(sn):
                    r,=struct.unpack_from('>Q',b,sp+8*i); r=b.find(struct.pack('>I',ws['hash']),r-16,r+64)+12-32; d={}
                    for f in ws['fields']: d[f['name']]=struct.unpack_from('>'+PR[T[f['ty']]['name']][0],b,r+32+f['off'])[0]
                    S.append((r+32,d))
                v['Segments']=S; out.append((z,O,pp,v,ws,X.v(u).get('Length'),X.v(u).get('__name')))
    return out
if __name__=='__main__':
    from evt import *
    X=g14(); W=users(X)
    for n in ('PhysDrb_Stop_BigMdSkill_MdGrd_Veer_000_Walk__P01','PhysDrb_Stop_BigMdSkill_MdGrd_Strafe_R090_Jog__P01'):
        c=clip(Dd[A14[n][0][0]],A)
        for z,O,pp,v,ws,L,nm in warp(X,W,n):
            print(nm,L,{a:(round(b,3) if isinstance(b,float) else b) for a,b in v.items() if a not in('Pose','Segments')}); P=np.array(v['Pose']); t=c.by['AITrajectory.t']; y=np.unwrap(2*np.arctan2(c.by['AITrajectory.q'][:,1],c.by['AITrajectory.q'][:,3]))
            for i in (0,1,2,10,30): print('   pose',P[i].round(3),'clip',(t[i]-t[0]).round(3),'yaw %.3f'%y[i])
            for r,s in v['Segments']: print('   seg',{a:round(b,3) for a,b in s.items()})
            vv=speed(c)[:,[0,2]]; print('   speed',np.linalg.norm(vv,axis=1)[::5].round(1),'dir',np.arctan2(vv[:,1],vv[:,0])[::5].round(2))
