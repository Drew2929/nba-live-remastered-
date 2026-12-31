from bo import *
X=g14()
nm=lambda k:(X.R[k][1]['name'],X.v(k).get('__name'))
def show(k,d=0,most=3,seen=None):
    seen=set() if seen is None else seen
    if k in seen: print('  '*d,'(again)',nm(k)); return
    seen.add(k); v=X.v(k); print('  '*d,v['_types'][0],v.get('__name'))
    for f,x in v.items():
        if f in('__guid','__name','__base','_types','__key'): continue
        for y in (x if isinstance(x,list) else [x]):
            if isinstance(y,dict) and 'Data4' in y:
                q=X.key(y)
                if q in X.R:
                    if d<most: print('  '*d,' .',f); show(q,d+1,most,seen)
                    else: print('  '*d,' .',f,'->',nm(q))
            elif isinstance(y,dict) or (y in (0,0.0,'',None) and not isinstance(x,list)): 
                if isinstance(y,dict): print('  '*d,' .',f,str(y)[:200])
            else: print('  '*d,' .',f,'=',str(y)[:160])
if __name__=='__main__':
    import sys
    for k in X.R:
        if X.R[k][1]['name']==sys.argv[1] and re.search(sys.argv[2],X.v(k).get('__name') or '') if (re:=__import__('re')) else 0: show(k,0,int(sys.argv[3])); print('-----')
