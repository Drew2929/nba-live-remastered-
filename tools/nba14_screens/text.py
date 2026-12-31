"""The game's words with the new names: NBA LIVE 27, MyCareer, Franchise, NBA on ESPN. text.py eng_us.db OUT"""
import sys,re; sys.path[:0]=[__file__.rsplit('/',2)[0]+'/nba14_season']
from loc import *
d=open(sys.argv[1],'rb').read(); W=words(d); new={}
for k,(v,_) in W.items():
    x=re.sub(r'NBA LIVE 14|NBA Live 14','NBA LIVE 27',v).replace('an NBA Rising Star','an NBA player')
    for a,b in (('RISING STAR','MYCAREER'),('Rising Star','MyCareer'),('DYNASTY','FRANCHISE'),('Dynasty','Franchise'),('dynasty','franchise')): x=x.replace(a,b)
    if x!=v: new[k]=x
new['NBA_SPECIAL_EDITION']='NBA on ESPN'
o=change(d,new); w=words(o); assert len(w)==len(W) and all(w[k][0]==new.get(k,W[k][0]) for k in W); open(sys.argv[2],'wb').write(o); print(len(new),'texts',len(d),len(o))
