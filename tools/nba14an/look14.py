import sys; from show import *; import collections
U='/mnt/user-data/uploads/nba-live-14/lab14/an/x14/common_clip.cba'
c=collections.Counter()
for e,T,t,b in kinds(open(U,'rb').read()): c[t['name'] if t else '?']+=1
print(c.most_common(50))
