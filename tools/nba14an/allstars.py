from compose import *; import pickle
# LIVE 18's name of the bank -> code (signature slot), bank name; the slots belong to men who are not in the season
CODE=pickle.load(open('codes.pk','rb')); bankof=lambda k:CODE[k]['ShotsProxyBankName'].replace('proxyBank_shot_','')
NEW=dict(zip([1,3,7,12,32,36,38,40,47,50,53,58,60,67,77,113,117,118,120,122,127,128,136,146,154,155,30,112],
 ['kawhileonard','giannisantetokounmpo','karlanthonytowns','devinbooker','jaysontatum','jimmybutler','nikolajokic','kristapsporzingis','gordonhayward','draymondgreen','andredrummond','jonasvalanciunas','hassanwhiteside','deaaronfox','dangelorussell','brandoningram','markellefultz','aarongordon','wiggins','dennisschroder','lonzoball','terranceross','vincecarter','dougmcdermot','jabari','patrickpatterson','pattymills','shaunlivingston']))
OWN={75:'jamesharden_jumpshot_only',92:'klaythompson',91:'isaiahthomas',41:'kevindurant_jumpshot_only',21:'dirk',33:'marcgasol',87:'kembawalker_jumpshot_only',125:'brooklopez',51:'demarcuscousins',129:'demarderozan',157:'kylelowry',81:'alhorford',163:'victoroladipo'}
STR={92:'klayThompson',91:'isaiahThomas'}   # their slots name the common shot: new names in common.cba
if __name__=='__main__':
    os.makedirs('out4',exist_ok=True); [os.remove(f) for f in glob.glob('out4/*')]; S=[]; ok={}
    for k,s in list(NEW.items())+list(OWN.items()):
        r=shot18(s)
        if r is None: print(k,s,'NOTHING'); continue
        z,n,how=r; air=(np.minimum(z.by['LeftFoot.height'],z.by['RightFoot.height']) if 'LeftFoot.height' in z.by else np.zeros(9))>.75; a=int(air.sum()); 
        if len(z.q)>100 and how=='whole': z=join(z,part(z,np.arange(0,len(z.q),2))); how+=' halved'
        z.name=s; nm=STR.get(k) or bankof(k); d=shoot('joejohnson',z,'out4',s,nm,S); print(k,nm,'<-',s,n[8:44],how,'air',a,{x:(round(y,1) if isinstance(y,float) else y) for x,y in d.items()}); ok[k]=(nm,s)
    pickle.dump(ok,open('ok4.pk','wb')); print(len(ok))
    for i in range(0,len(S),10): sheet(S[i:i+10],range(0,64,5),'d%d.png'%(i//10))
