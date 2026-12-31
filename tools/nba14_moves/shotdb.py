"""signature codes of the new shots into a copy of the roster"""
import t3db,json,shutil,os,sys
src,dst=sys.argv[1:3]; os.makedirs(dst,exist_ok=True)
for f in os.listdir(src): shutil.copyfile(src+'/'+f,dst+'/'+f)
W=json.load(open('shotcodes.json')); D=t3db.DB(dst+'/nba_ng_db.db',dst+'/nba_ng_db-meta.xml'); T='wwe_nba_player'; F=[f for f in D.t[T]['f'] if f[0]=='signature_moves'][0]; seen=set()
for k,r in enumerate(D.rows(T)):
    n=(r['player_firstname']+' '+r['player_lastname']).strip()
    if n in W: assert D.put(T,k,F,W[n]) is not False; seen.add(n)
print(len(seen),'players; not found',set(W)-seen); 
open(dst+'/nba_ng_db.db','wb').write(D.d) if not hasattr(D,'save') else D.save(dst+'/nba_ng_db.db')
