"""LIVE 18's own jump shots for stars LIVE 14 never had: each takes the signature slot (bank file + code) of a player who is not in the season."""
from build import *; import contextlib,io
STAR=['kawhileonard','giannisantetokounmpo','karlanthonytowns','devinbooker','jaysontatum','jimmybutler','nikolajokic','kristapsporzingis','gordonhayward','draymondgreen','andredrummond','deandrejordan','hassanwhiteside','deaaronfox','lonzoball','dangelorussell','brandoningram','markellefultz','aarongordon','wiggins','dennisschroder','jonasvalanciunas','tristanthompson','terranceross','dejountemurray','pattymills','vincecarter','jamesharden_jumpshot_only','jamesharden','klaythompson','isaiahthomas','kevindurant_jumpshot_only','kevindurant','austinrivers','coryjoseph','imanshumpert','shaunlivingston','delonwright','demarrecarroll','dewaynededmon','dougmcdermot','jabari','patrickpatterson','normanpowell','justinholiday','jonathansimmons','wesleyjohnson','raymondfelton','zazapachulia','courtneylee','lucmbahamoute','marcgasol','kylelowry','demarderozan','alhorford','bradleybeal','victoroladipo','kembawalker_jumpshot_only','kembawalker','kyrieirving_jumpshot_only','kyrieirving','brooklopez','demarcuscousins']
SLOT={1:'amare',3:'bogut',7:'diaw',12:'billups',32:'richardhamilton',36:'joejohnson',38:'joshsmith',40:'kmart',47:'manu',50:'glendavis',53:'naterobinson',58:'rashardlewis',60:'metta',67:'tprince',77:'pierce',113:'royhibbert',117:'abargnani',118:'aaronafflalo',120:'andersonvarejao',122:'billlambier',127:'davidthompson',128:'davidwest',136:'geraldwallace',146:'sidneymoncrief',154:'jrich',155:'jterry'}
if __name__=='__main__':
    for s in STAR:
        try: g=pick18(s)
        except Exception as x: print(s,'ERR',repr(x)[:80]); continue
        if not g: 
            N=names('s18/proxybank_shot_%s.cba'%s); print(s,'NO',[n[0][:60] for n in N.values()][:5]); continue
        c,n=g[0]; r=full18(c); w=r['RightBallAux.weight']; f=np.minimum(c.by['LeftFoot.height'],c.by['RightFoot.height']) if 'LeftFoot.height' in c.by else None
        print(s,len(g),n[:50],'len',len(c.q),'leaves',leaves(w),'feet at start',None if f is None else np.round(f[:3].min(),2))
    print(); 
    for k,b in SLOT.items():
        o=[c for c in load('s14/proxybank_shot_%s.cba'%b,A)]; j=[c for c in o if re.search(r'(_jumper_000|_straightUp_000)',c.name) and c.name.startswith('sig_shot')]
        print(k,b,len(o),[(c.name[9:40],len(c.q),leaves(c.by['RightBallAux.weight'])) for c in j])
