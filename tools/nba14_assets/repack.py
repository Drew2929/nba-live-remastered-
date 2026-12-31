import sys,os,json
sys.path[:0]=[os.path.expanduser('~/w19/conv')]
from bigadd import pack_add; from ea import entries
D=os.path.expanduser('~/mnt/e/recomp/nba-live-14/lab/season18/'); n=0
for h,s,_,add in json.load(open(D+'jobs.json')):
    if not add: continue
    p=f'{D}gameexplorer/player_{h}_bigfile.big'; b=open(p,'rb').read(); a={k:b[o:o+c] for k,o,c in entries(b)}; r=pack_add(b,{},True); g={k:r[o:o+c] for k,o,c in entries(r)}; assert a==g,h
    open(p+'.tmp','wb').write(r); os.rename(p,D+f'../old/{h}.prepack'); os.rename(p+'.tmp',p); n+=1
print('packed again',n)
