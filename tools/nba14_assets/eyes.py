"""The eyes' colour of every player with a LIVE 19 face, as LIVE 19 has it, in LIVE 14's Common_Character_Vault.bin.
A head's model lists its materials (class a38c9015, key) beside their names (<Who>_Eye_Left_MaterialSG): the face moved into another
player's place and kept that one's eyes. Only the keys of the two eyes change, on every level of detail.
  eyes.py <folder: Common_Character_Vault.*, plan.json> <LIVE 19 gc_jumbo_vault without extension> <out.bin>"""
import struct,sys,re,json,bisect,os
from collections import Counter,defaultdict
sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)),'/home/claude/l19']
from insp import L; from vault import blocks
import numpy as np
D,J,OUT=sys.argv[1:4]
K14={'BluHzl_Sc1':(0x0726abea,0xb6d60dcf),'BluLte_Sc1':(0x87053e16,0xf4cdc119),'Blu_Sc1':(0xbe034ad4,0x912be83b),'BrnDrk_Sc1':(0x7ed1f4e3,0x433400ad),'BrnDrk_Sc2':(0x49339e2b,0x749f00fb),'BrnDrk_Sc3':(0xa63a7ac4,0x226842ec),
 'BrnLte_Sc1':(0x2c3c4b06,0x56b4d97b),'Brn_Sc1':(0x28a83ab5,0x84853272),'Brn_Sc2':(0xdff95ed0,0x9aa3556d),'Brn_Sc3':(0xcf4d4bf6,0xdc29219f),'GrnHzl_Sc1':(0x964923bd,0xd3756fa3),'GrnHzl_Sc2':(0x2e55b342,0x598c6ed4),'Grn_Sc1':(0xcd968de3,0xfc5aa04d),'Gry_Sc1':(0x2f5f9120,0x38c7199b)}
LIKE={'GrnBrn_Sc1':'GrnHzl_Sc1','BrnLte_Sc2':'BrnLte_Sc1','BrnLte_Sc3':'BrnLte_Sc1'} # LIVE 14 has no such picture: the nearest
def heads14(a):
    """who -> [(place of the left key, place of the right key)]"""
    r=defaultdict(dict)
    for side in ('Left','Right'):
        pos={m.start():m[1].decode().lower() for m in re.finditer(rb'(\w+)_Eyes?_%s_\w+\0'%side.encode(),a.b[:a.se])}
        for q,t in a.PB.items():
            if t not in pos: continue
            p=q
            while struct.unpack_from('<I',a.b,p-4)[0]!=8: p-=8
            n=next((n for n in [struct.unpack_from('<I',a.b,p-8)[0]&0xffff]+list(range(1,7)) if struct.unpack_from('<I',a.b,p-12-16*n)[0]==16 and struct.unpack_from('<I',a.b,p-16-16*n)[0]&0xffff==n),0)
            if (q-p)//8<n: r[pos[t]].setdefault(side,[]).append(p-8-16*n+16*((q-p)//8)+4)
    return r
def heads19(D):
    v=open(D+'.vlt','rb').read(); b=open(D+'.bin','rb').read(); o,n=blocks(v)['PtrN']; raw=np.frombuffer(v,np.dtype([('f','<u4'),('t','<u2'),('i','<u2'),('q','<u4'),('p','<u4')]),(n-8)//16,o+8); SE=blocks(b)['StrE'][1]; PB={}; cur=0
    for f,t,i,q in zip(raw['f'].tolist(),raw['t'].tolist(),raw['i'].tolist(),raw['q'].tolist()):
        if t==2: cur=i
        elif t==3 and cur==1: PB[f]=q
    S=lambda o:b[o:b.index(b'\0',o)].decode('latin1'); name={}; r={}
    pos={m.start():m[1].decode() for m in re.finditer(rb'Eye_Left_(\w+)_Material\0',b[:SE+8])}
    for q,t in PB.items():
        if t in pos: name[struct.unpack_from('<Q',b,q-16)[0]]=pos[t]
    pos={m.start():m[1].decode().lower() for m in re.finditer(rb'(\w+)_Eyes?_Left_MaterialSG1?\0',b[:SE+8])}
    for q,t in PB.items():
        if t not in pos: continue
        p=q
        while struct.unpack_from('<I',b,p-4)[0]!=8: p-=8
        n=struct.unpack_from('<I',b,p-8)[0]&0xffff; s=p-8-24*n
        if struct.unpack_from('<I',b,s-4)[0]!=24: continue
        r.setdefault(pos[t],Counter())[name.get(struct.unpack_from('<Q',b,s+24*((q-p)//8)+8)[0])]+=1
    return r,name
if __name__=='__main__':
    a=L('Common_Character_Vault',D+'/'); H=heads14(a); E,nm=heads19(J); d=bytearray(a.b); P=json.load(open(D+'/plan.json')); back={k:c for c,x in K14.items() for k in x}; C=Counter(); log=[]
    print(len(H),'heads of LIVE 14,',len(E),'of LIVE 19,',len(nm),'colours')
    for p in P:
        h=H.get(p['host']); s=p['src']
        if not s: C['a stand-in, stays']+=1; continue
        if not h or not h.get('Left'): C['host not found']+=1; log.append((p['name'],p['host'],'?')); continue
        e=E.get(s.lower()) or E.get(s.lower()+'_g') or E.get(re.sub(r'-h.*','',s.lower())) or Counter({'BrnDrk_Sc1':1}) # made-up heads: their own; nothing known: dark brown, as two of three have
        if not e or not e.most_common(1)[0][0]: C['not found in LIVE 19']+=1; log.append((p['name'],s,'not in LIVE 19')); continue
        c=e.most_common(1)[0][0]; c=LIKE.get(c,c)
        if c not in K14: C['colour?']+=1; log.append((p['name'],c)); continue
        was=back.get(struct.unpack_from('<I',a.b,h['Left'][0])[0]); C['right already' if was==c else 'changed']+=1
        if was!=c: log.append((p['name'],was,c))
        for q in h['Left']: struct.pack_into('<I',d,q,K14[c][0])
        for q in h.get('Right',[]): struct.pack_into('<I',d,q,K14[c][1])
    print(dict(C)); open(OUT,'wb').write(bytes(d)); json.dump(log,open(OUT+'.log.json','w'),indent=0); print([x for x in log if len(x)==3 and x[2] in('?','not in LIVE 19')][:40]); print([x for x in log if x[0] in('Kevin Durant','LeBron James','Stephen Curry','Kyrie Irving','James Harden','Luka Doncic','Klay Thompson','Draymond Green','Kawhi Leonard','Blake Griffin')])
    print(Counter((x[1] or '?').split('_')[0]+'>'+x[2].split('_')[0] for x in log if len(x)==3 and '_' in x[2]).most_common(20))
