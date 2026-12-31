"""Which LIVE 19 uniform goes into which LIVE 14 uniform; cuts, number places; writes the small tables. -> out/"""
import sys,json,os,glob,re; sys.path.insert(0,'/home/claude/l19')
from insp import *; from garment import vertexmap,picture
import numpy as np
C=json.load(open('sets19.json')); PL=json.load(open('place19.json')); OUT='/home/claude/uni/out'; os.makedirs(OUT+'/attribdb',exist_ok=True)
N14={'hornets':'bobcats','pelicans':'hornets'}; have={os.path.basename(f)[:-4] for f in glob.glob('uni14v/*.vlt')}
u=L('common_uniforminfo_vault'); 
import bisect
def strs(a,ck,d=0,seen=None):
    seen=seen if seen is not None else set(); 
    if ck in seen or d>4: return []
    seen.add(ck); e=a.col[ck]; r=[]; sub=[]; todo=[('v',q,o) for q,o in a.PV.items() if e[3]<=q<e[3]+e[2]]; done=set()
    while todo:
        s_,q0,o=todo.pop(0)
        if o<a.se: r.append((ck,s_,q0,a.S(o))); continue
        if o in done: continue
        done.add(o); s0,s1=pieces(a,a.bounds,o)
        for q in range(s0,s1-3,4):
            if q in a.PB: todo.append(('b',q,a.PB[q]))
            elif q+8<=s1:
                w=struct.unpack_from('<II',a.b,q)
                if w in a.col: sub.append(w)
    for w in sub: r+=strs(a,w,d+1,seen)
    return r
U={}
for ck in u.col:
    if ck[0]!=0xd640990b: continue
    r=strs(u,ck); n=[x for c,s,q,x in r if x.startswith('Uniform_')]
    if n: U[n[0][8:].lower()]=r
print(len(U),'uniforms of LIVE 14')
# the pairs
pairs={}
for t in C:
    t14=N14.get(t,t); s=C[t]; mine=[n for n in U if n.startswith(t14+'_') and n in have]
    sleeve={n for n in mine if any('SS_' in x[3] or 'JerseySleeve' in x[3] for x in U[n])}
    want=[('home_side','home'),('roadjersey','road')]; rest=['alt1','alt2']
    if t=='lakers': want=[('home_side','road'),('roadjersey','alt1')]; rest=['home','alt2']
    order=['secondhome','secondaway','secondroad','hardwoodclassic2','xmas','pride','nochelatina','stpatricksday','hardwoodclassic3','whitehot','hardwoodclassic4']
    free=[f'{t14}_{o}' for o in order if f'{t14}_{o}' in mine and f'{t14}_{o}' not in sleeve]; hw=f'{t14}_hardwoodclassic'
    if 'classic' in s and hw in mine and hw not in sleeve: want.append(('hardwoodclassic','classic'))
    elif hw in mine and hw not in sleeve: free.append(hw)
    for a,b_ in want:
        if f'{t14}_{a}' in mine and b_ in s: pairs[f'{t14}_{a}']=(t,b_)
    for b_ in rest+(['classic'] if 'classic' in s else []):
        if b_ in s and (t,b_) not in pairs.values() and free: pairs[free.pop(0)]=(t,b_)
print(len(pairs)); lost=[(t,k) for t in C for k in C[t] if (t,k) not in pairs.values()]; print('no place for',lost)
cut=lambda jm: 'Crew' if 'crew' in jm.lower() else 'Wishbone' if 'wishbone' in jm.lower() else 'VNeck'
MAP={}
def mp(c):
    if c not in MAP: MAP[c]=vertexmap(f'14/jersey_{c.lower()}_avg_lod0_model.mcd',f'need/{c.lower()}nikeneck_pbrmaterial_template_lod0_model.mcd')
    return MAP[c]
PIC={}
def inv(c,u19,v19):
    if c not in PIC: PIC[c]=picture(*mp(c),512,1024)
    m=PIC[c]; d=(m[...,0]-u19)**2+(m[...,1]-v19)**2; y,x=np.unravel_index(np.nanargmin(d),d.shape); y0,y1,x0,x1=max(y-14,0),min(y+14,1023),max(x-14,0),min(x+14,511)
    while np.isnan(m[y0,x,1]): y0+=1
    while np.isnan(m[y1,x,1]): y1-=1
    while np.isnan(m[y,x0,0]): x0+=1
    while np.isnan(m[y,x1,0]): x1-=1
    return (x+.5)/512,(y+.5)/1024,(x1-x0)/512/(m[y,x1,0]-m[y,x0,0]),(y1-y0)/1024/(m[y1,x,1]-m[y0,x,1])
PARENT={}
for ck,e in u.col.items():
    if ck[0]==0xc5c7ac60:
        p_,=struct.unpack_from('<I',u.v,e[3]+8)
        for c_,s_,q_,x_ in strs(u,ck,4):
            if x_.endswith('_Model.mcd') and p_: PARENT.setdefault(x_,p_)
newptr=[]; sid={u.S(o):o for o in set(list(u.PV.values())+list(u.PB.values())) if o<u.se}; jobs=[]; miss=set()
for n,(t,k) in pairs.items():
    x=C[t][k][0]; c=cut(x['jm']); p=PL[f'{t}/{k}']; a=L(n)
    # cut of the jersey and shorts
    for ck,s_,q,name in U[n]:
        m=re.match(r'Jersey_\w+_Avg_(LOD\d_Model.mcd)',name); w=f'Jersey_{c}_Avg_{m[1]}' if m else None
        m2=re.match(r'Shorts_\w+_Avg_(LOD\d_Model.mcd)',name) or re.match(r'.*_Shorts_(LOD\d_Model.mcd)',name); w=f'Shorts_VCut_Avg_{m2[1]}' if m2 else w
        if w and w!=name:
            p0,=struct.unpack_from('<I',u.v,u.col[ck][3]+8)
            if not p0: continue # a mesh of the uniform's own
            if w in sid: newptr.append((s_,q,sid[w],w)); struct.pack_into('<I',u.v,u.col[ck][3]+8,PARENT[w]) # the mesh's part names come from the parent
            else: miss.add(w)
    # places
    cells={}
    for ck,e in a.col.items():
        if ck[0] not in (0x402681b4,0xd9824c29): continue
        for h,z in attrs(a,e).items():
            if len(z[0])==1 and z[0][0]>=a.se:
                o=z[0][0]; q=struct.unpack_from('<HHI',a.b,o)
                if q[:2]==(4,4) and h in(0x9c452ffa,0xca2dea95,0x288a1036,0xfaff3795): cells.setdefault(h,set()).add(o)
                if q[:2]==(2,2) and h in(0xb8bc1976,0x07112485): cells.setdefault(h,set()).add(o)
    val=lambda h:struct.unpack_from('<4f',a.b,min(cells[h])+8)
    def put(h,v): [struct.pack_into('<%df'%len(v),a.b,o+8,*v) for o in cells.get(h,())]
    if len([h for h in (0x9c452ffa,0xca2dea95,0x288a1036,0xfaff3795) if h in cells])<4: print('  incomplete places',n,[hex(h) for h in cells]); 
    def rect(r,sign):
        U_,V_,du,dv=inv(c,.5+r[0],.5+sign*r[1]); return [U_-.5,sign*(V_-.5),r[2]*du,r[3]*dv]
    log={}
    if 0x9c452ffa in cells: put(0x9c452ffa,rect(p['logo'],1) if 'logo' in p else [4.,4.,.07,.07]) # none on some throwbacks
    if 0xca2dea95 in cells: log['name']=(val(0xca2dea95),rect(p['name'],1)); put(0xca2dea95,rect(p['name'],1))
    A,Bk=rect(p['front'],-1),rect(p['back'],-1)
    for h,s2 in ((0x288a1036,0xb8bc1976),(0xfaff3795,0x07112485)):
        if h not in cells: continue
        fr=val(h)[0]<0; r,sp=(A,p['fs']) if fr else (Bk,p['bs']); log['front' if fr else 'back']=(val(h),r); put(h,r)
        if s2 in cells: put(s2,[sp[0]])
    # another colour on the chest than on the back: a picture of its own
    cols=[z for z in x['num'] if re.search('_col',z,re.I)]; two=len(cols)>1 and cols[0]!=cols[1]; extra=''
    if two:
        T1,T2=(0x9ecb4893,0x63e348f5,0x688bd10b),(0xe24cbe9e,0x5eb899d0,0xd8f8adf3); fA=val(0x288a1036)[0]<0; tr=T1 if fA else T2; old=None
        for ck,e in list(a.col.items()):
            if ck[0] in (0x402681b4,0xd9824c29):
                z=attrs(a,e)
                if tr[0] in z and len(z[tr[0]][0])==1: o=z[tr[0]][0][0]; cl,k0=struct.unpack_from('<II',a.b,o); old=(cl,k0); fr_at=[o]+[y for y in cells.get('t',[])]; cells.setdefault('t',[]).append(o)
        nk=h32(n+' chest number'); 
        for o in cells['t']: struct.pack_into('<I',a.b,o+4,nk)
        if old in a.col:
            names_=[]; av,ab=grow(a,[(a,old[0],old[1],nk,{old[1]:nk},lambda s_:(names_.append(s_),re.sub('(?i)num','NumF',s_,count=1))[1])]); a.v,a.b=av,ab; extra=re.sub('(?i)num','NumF',names_[0],count=1).lower()+'.gnf'
        else: print('  no own number record',n)
    nm=u and [x_ for ck,s_,q,x_ in U[n] if not x_.startswith('Uniform')][0]
    open(f'{OUT}/attribdb/{n}.vlt','wb').write(a.v); open(f'{OUT}/attribdb/{n}.bin','wb').write(a.b); jobs.append(dict(slot=n,chest=extra,team=t,kind=k,cut=c,**{q:x[q] for q in('jt','st','jtex','stex','num','ft','font')}))
    if t in('lakers','celtics','warriors','bucks'): print(n,k,c,{q:[[round(float(y),3) for y in w] for w in z] for q,z in log.items()})
print('strings missing',miss,'pointers',len(newptr))
# the common table: cuts
o_,l_=u.B['PtrN']; cur=None; want={(s_,q):d for s_,q,d,w in newptr}; done=0
for i,p in enumerate(u.ptr):
    if p[1]==2: cur='b' if p[2]==1 else 'v'
    elif p[1]==3 and (cur,p[0]) in want: struct.pack_into('<I',u.v,o_+8+12*i+8,want[(cur,p[0])]); done+=1
print('changed',done); open(OUT+'/attribdb/Common_UniformInfo_Vault.vlt','wb').write(u.v); open(OUT+'/attribdb/Common_UniformInfo_Vault.bin','wb').write(u.b)
S=vertexmap('14/shorts_vcut_avg_lod0_model.mcd','19/lakers_1819_icon_highcutshorts_lod0_model.mcd')
np.savez(OUT+'/maps.npz',**{f'{c}_{q}':z for c in MAP for q,z in zip('tTu',MAP[c])},**{f'shorts_{q}':z for q,z in zip('tTu',S)}); json.dump(jobs,open(OUT+'/unijobs.json','w'),indent=0); print(len(jobs),'jobs')
