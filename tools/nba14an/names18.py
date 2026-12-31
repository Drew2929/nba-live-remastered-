import glob,os,pickle; from chk import *
def names(path):
    r={}
    for e,T,t,b in kinds(open(path,'rb').read()):
        if t and t['name']=='ClipControllerAsset':
            v=val(e,T,t,b,32); a=v.get('Anim')
            if a: r.setdefault('%016x'%(a['Data1']&(2**64-1)),[]).append(v['__name'])
    return r
if __name__=='__main__':
    N={os.path.basename(f)[15:-4]:names(f) for f in glob.glob('s18/*.cba')}; pickle.dump(N,open('n18.pk','wb'))
    for b in sorted(N):
        j=[(k,n) for k,n in N[b].items() if any('jumper' in x.lower() or 'jumpshot' in x.lower() for x in n)]
        print(b,len(N[b]),[(k[:6],n[0][:58]) for k,n in j][:3])
