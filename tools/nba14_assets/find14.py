"""find14.py REGEX [OUT]: which LIVE 14 archive holds each part; copies them to OUT"""
import sys,os,re; H=os.path.expanduser('~/'); sys.path[:0]=[H+'w19/conv',H+'w19']
import get; from outfit import *
R=re.compile(sys.argv[1],re.I); I=get.index('l14.tsv',r'gameexplorer/([\w\-\. ]+\.big)$'); O=sys.argv[2] if len(sys.argv)>2 else None
for t,e in I.items():
    if re.match(r'(player|uniform|cyberface|stadium)',t) and not os.environ.get('ALL'): continue
    try: b=get.read(get.G14,e[0]); L=list(entries(b))
    except Exception as x: print(t,repr(x)[:80]); continue
    for n,o,s in L:
        if R.search(n):
            print(t,n,s)
            if O: os.makedirs(O,exist_ok=True); open(O+'/'+n,'wb').write(unchunk(b[o:o+s]))
