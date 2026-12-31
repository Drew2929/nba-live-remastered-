"""Every man of the season who has a jump shot of his own in LIVE 19 or 18."""
import compose,collections; from compose import *; import pickle,json,unicodedata,traceback
norm=lambda s:re.sub('[^a-z]','',re.sub(r"\b(jr|iii|iv|ii)\b\.?",'',unicodedata.normalize('NFKD',s.lower()).encode('ascii','ignore').decode().replace("'",'')))
ALIAS={'hidayetturkoglu':'hedo','ogananuby':'oganunoby','alancrabbe':'allencrabbe','dennissmith':'dennissmith','markeiffmorris':'markieffmorris','ishmaelsmith':'ishsmith','russelwestbrook':'russellwestbrook','dougmcdermot':'dougmcdermott','wiggins':'andrewwiggins','dwaynewade':'dwyanewade','jabari':'jabariparker','marreesespeights':'marreesespeights','lucmbahamoute':'lucmbahamoute','ntum':'nicolasbatum','jjredick':'jjredick','kylekorver':'kylekorver'}
U='/mnt/user-data/uploads/nba-live-14/lab14/'
P14=json.load(open(U+'sig14.json')); S19={(f+' '+l).strip():c for f,l,c,o,t in json.load(open(U+'sig19.json')) if 0<=t<=29}
CODE=pickle.load(open('codes.pk','rb'))
banks={}
for d in('s18','s19'):
    for f in os.listdir(d):
        b=f[15:-4]; k=ALIAS.get(b.replace('_jumpshot_only',''),norm(b.replace('_jumpshot_only','')))
        if d=='s18' and b.endswith('_jumpshot_only') or k not in banks or d=='s19': banks[k]=(d,b)
own={norm(v['__name'][16:]):k for k,v in CODE.items()}; own.update({'lebronjames':74,'dwyanewade':23,'alhorford':81,'isaiahthomas':91,'jeremylin':83,'manuginobili':47})
if __name__=='__main__':
    J={}
    for pc,n,c,o,t in P14:
        k=norm(n)
        if k in banks and t!=40: J.setdefault(k,[n,[],o]); J[k][1].append((pc,c,t)); J[k][2]=max(o,J[k][2])
    have={k:own[k] for k in J if k in own}; new=[k for k in J if k not in own]
    print(len(banks),'banks',len(J),'men with a shot of their own;',len(have),'with a slot of their own,',len(new),'new'); print('no bank, best men:',sorted([(o,n) for pc,n,c,o,t in P14 if norm(n) not in banks and 0<=t<=29],reverse=True)[:40])
    os.makedirs('out5',exist_ok=True); [os.remove(f) for f in glob.glob('out5/*')]; T={}; S=[]; used=set(); bad=collections.Counter() if 'collections' in globals() else {}
    ex=1000; USE=collections.Counter(bs for f in os.listdir('s19') for bs in cands('s19',f[15:-4])); print('shared most',USE.most_common(12))
    for k in sorted(J,key=lambda k:-J[k][2]):
        n=J[k][0]; code=own.get(k)
        nm=None
        if code is None:
            code=S19.get(n,0)
            if code<=164 or code in used: code=ex; ex+=1
            nm='n%d'%code
        used.add(code)
        res=None
        opt=[]
        for q_,(d,b) in enumerate(dict.fromkeys([banks[k],('s18',banks[k][1]),('s18',banks[k][1]+'_jumpshot_only')])):
            for bs in cands(d,b):
                w_=[x for x in re.sub(r'[^a-z ]','',n.lower()).split() if len(x)>2]; mine=(w_[-1] in bs.replace('_','')) if w_ else False
                if not mine and k in('klaythompson',) and 'klay' in bs: mine=True
                opt.append((0 if mine else 1,0 if mine and '2019' in bs else 1,USE[bs],q_,d,b,bs))
        if n=='Andrew Wiggins': opt=[o for o in opt if o[4]=='s18']
        for o_ in sorted(opt):
            compose.SRC=o_[4]
            try: r=shot18(o_[5],o_[6])
            except Exception as x: print('  ',n,o_[4:],repr(x)[:90]); continue
            if r:
                lz_=leaves(full18(r[0])['RightBallAux.weight'])
                if 2<=lz_<=45: res=(o_[4],o_[5])+r; break
        if res is None: print('  nothing for',n,banks[k]); continue
        d,b,z,cn,how=res
        if len(z.q)>100 and how=='whole': z=join(z,part(z,np.arange(0,len(z.q),2))); how+=' halved'
        lz=leaves(full18(z)['RightBallAux.weight'])
        if lz<2 or lz>45: print('  odd release',n,cn,lz); continue
        if nm is None:
            nm=CODE[code]['ShotsProxyBankName']; nm={92:'klayThompson',91:'isaiahThomas'}.get(code) or (nm.replace('proxyBank_shot_','') if 'default' not in nm else None)
            if nm is None: nm={93:'mikeConley',95:'lanceStephenson',97:'darrenCollison'}[code]
        z.name=n; q=shoot('joejohnson',z,'out5','L'+k,nm,S); T[k]=dict(name=n,code=code,bank=nm,rows=[p[0] for p in J[k][1]],clip=cn,how=how,src=d+'/'+b,**q)
    pickle.dump((T,[(a,None) for a,_ in S]),open('league.pk','wb')); print(len(T),'made; leaves wrong:',[(v['name'],v['l14'],v['leaves']) for v in T.values() if abs(v['l14']-v['leaves'])>1]); print('high feet',[(v['name'],round(v['foot'],1)) for v in T.values() if v['foot']>2.4 or v['foot']<.7]); print('same clip',[(c,n) for c,n in __import__('collections').Counter(v['clip'] for v in T.values()).most_common(25)])
    for i in range(0,len(S),14): sheet(S[i:i+14],range(0,64,6),'l%d.png'%(i//14))
