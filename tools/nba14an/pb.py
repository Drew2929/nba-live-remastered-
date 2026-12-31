from show import kinds,val
b=open('common_catch.cba','rb').read(); seen=0
for e,T,t,c in kinds(b):
    if t and b'proxyBank_shot_' in c:
        print(t['name'],len(c),[(F['name'],T[F['ty']]['name'] if F['ty'] in T else F['ty'],F['off'],F['cnt'],F['arr']) for F in t['fields']]); 
        try: print(str(val(e,T,t,c,32))[:6000])
        except Exception as x: print(x)
        import re; print([m.decode() for m in re.findall(rb'proxyBank_[A-Za-z_0-9]+',c)][:400]); seen+=1
        open('pbank_%d.bin'%seen,'wb').write(c)
        if seen>4: break
