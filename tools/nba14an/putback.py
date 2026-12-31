"""takes named clips back to LIVE 14's own records"""
import struct,pickle,sys; from cmpc import *
from gd import refl
BAD=['nis_wired_huddle_01__C01','Shot_sig_kIrving_2F_straightUp_000__P01','ps_stnd1hdfarbnce45','loco_noBall_idlePivot_defGrd_offBall_R045','ps_standbounce90r','ps_outofjumpshotfar45r','loco_noBall_firstStep_hiStance_mdSkill_highIntensity_veer_hiStam_L135_jog','rec_pivot_180R_13073_1','loco_noBall_firstStep_hiStance_mdSkill_loIntensity_veer_hiStam_000_jog_v1','loco_noBall_turn_hiStance_mdSkill_strafe_R090_to000_jog','loco_noBall_turn_hiStance_mdSkill_strafe_R090_to000_run']
K={bytes.fromhex(A14[n][0][0]) for n in BAD}
def recs(d):
    p=0
    while p<len(d) and d[p:p+7]==b'GD.STRM':
        tot,x=struct.unpack_from('>II',d,p+8); q=p+16; H={}; yield ('S',d[p:p+8],x)
        while q<p+tot:
            z,_=struct.unpack_from('>II',d,q+8); r=d[q:q+z]; q+=z
            if r[:7]==b'GD.REFL': T=refl(r[16:],'>'); H={t['hash']:t for t in T.values()}; yield ('R',r,None); continue
            b=r[16:]; h=[struct.unpack_from('>I',b,k)[0] for k in range(0,40,4)]; t=next((H[y] for y in h if y in H and y>255),None); g=None
            if t and t['name']=='VbrAnimationAsset': f=[f for f in t['fields'] if f['name']=='__guid'][0]; g=b[32+f['off']:48+f['off']]
            yield ('D',r,g)
        p+=tot
O={g:r for k,r,g in recs(open(U+'x14/common_clip.cba','rb').read()) if k=='D' and g in K}; print(len(K),len(O))
out=[];S=b'';head=None;n=0; parts=[]
for k,r,g in recs(open('b2/common_clip.cba','rb').read()):
    if k=='S':
        if head: parts.append((head,b''.join(out)))
        head=(r,g); out=[]; continue
    if g in O: r=O[g]; n+=1
    out.append(r)
parts.append((head,b''.join(out)))
open('b2/common_clip3.cba','wb').write(b''.join(h+struct.pack('>II',len(s)+16,x)+s for (h,x),s in parts)); print(n,'put back',sum(len(s) for _,s in parts))
