from v19 import *; import json
T='76ers bucks bulls cavaliers celtics clippers grizzlies hawks heat hornets jazz kings knicks lakers magic mavericks nets nuggets pacers pelicans pistons raptors rockets spurs suns thunder timberwolves trailblazers warriors wizards blazers trailbrazers sixers wolves cavs mavs'.split()
MATC=0x7258e2055366f426; R={}
for o,x in strs:
    l=x.lower()
    if not x.endswith('_Material') or not re.search(r'17_18|1718|1819|18_19|2017|2018',l) or not l.startswith(tuple(T)) or re.search('practice|warm|sock|coach|hood|jacket|pant|shirt|tee|sleeve|crowd|headband|swim',l): continue
    for i in own(x)[:1]:
        t=[]
        for q,j in refs(i):
            for q2,j2 in refs(j): 
                n=names(j2)
                if n: t.append((int(q2),n[0][1]))
        R[x]=t
json.dump(R,open('mats19.json','w'),indent=0); print(len(R))
for x in sorted(R): print(x[:-9],'|',' '.join(dict.fromkeys(n.replace('_Texture','') for q,n in R[x] if re.search('num',n,re.I) and 'COL' in n.upper())))
