import re,sys
s=open(sys.argv[1]).read()
s=s[s.index('void main'):]
s=s.replace('precise ','')
# legacy mul: ((a==0||b==0)?0:x) -> x
s=re.sub(r'\(\(\((\S+) == 0\.0\) \|\| \((\S+) == 0\.0\)\) \? 0\.0 : (\w+)\)',r'\3',s)
s=re.sub(r'uintBitsToFloat\((ssbo_\d+)(?:_\d+)?\.data\[(\d+)u\]\)',r'\1[\2]',s)
s=re.sub(r'3\.40282346638528859811704183484[0-9]*e\+38','FMAX',s)
L=s.split('\n'); 
s='\n'.join(L)

F=r'(?:isnan\(FMAX\) \? \(-FMAX\) : \(isnan\(-FMAX\) \? FMAX : min\(-FMAX, FMAX\)\))'
s=re.sub(r'^.* = '+F+r';\n','',s,flags=re.M)
s=re.sub(r'\(isnan\((\w+)\) \|\| \(isnan\(-FMAX\) \|\| isnan\(FMAX\)\)\) \? .*;',r'\1;',s)
s=re.sub(r'\(\((\S+) == 0\.0\) \|\| \((\S+) == 0\.0\)\) \? 0\.0 : (.*);',r'\3;',s)
s=re.sub(r'isnan\((\S+)\) \? \1 : \(isnan\(\1\) \? \1 : max\(\1, \1\)\)',r'\1',s)
s=re.sub(r'isnan\((\S+)\) \? 0\.0 : \(isnan\(0\.0\) \? \1 : max\(0\.0, \1\)\)',r'max(0.0, \1)',s)
s=re.sub(r'isnan\((\S+)\) \? 1\.0 : \(isnan\(1\.0\) \? \1 : min\(1\.0, \1\)\)',r'min(1.0, \1)',s)
s=re.sub(r'uintBitsToFloat\(subgroupQuadBroadcast\((\w+), 1u\)\) - uintBitsToFloat\(subgroupQuadBroadcast\(\1, 0u\)\)',r'ddx(\1)',s)
s=re.sub(r'uintBitsToFloat\(subgroupQuadBroadcast\((\w+), 2u\)\) - uintBitsToFloat\(subgroupQuadBroadcast\(\1, 0u\)\)',r'ddy(\1)',s)
s=s.replace('uvec4','uvec4').replace('fs_in_attr','A').replace('ssbo_','S')
s=re.sub(r'texture\(sampler2D\(fs_img(\d+), fs_samp\d+\), vec2\((.*?)\)\);',r'tex\1(\2);',s)
s=re.sub(r'uint (_\d+) = floatBitsToUint\((\S+)\);',r'float \1 = \2;',s)
s=re.sub(r'\((-?[\w\.\[\]]+)\)',lambda m:'('+m[1]+')',s)
# iterative inline

for _ in range(400):
    ch=False
    for m in list(re.finditer(r'^[ \t]*(?:float|uint|bool|int|vec[234]) (_\d+) = (.*);\n',s,re.M)):
        k,v=m[1],m[2]
        n=len(re.findall(r'\b'+k+r'\b',s))-1
        if n<0 or m[0] not in s: continue
        if (n==1 and len(v)<int(sys.argv[2])) or re.fullmatch(r'-?[\w\.\[\]]+',v):
            if len(re.findall(r'^[ \t]*'+k+r' = ',s,re.M)): continue
            s=s.replace(m[0],'',1)
            r=v if re.fullmatch(r'[\w\.\[\]]+(\([^()]*\))?',v) else '('+v+')'
            s=re.sub(r'\b'+k+r'\b',lambda _:r,s); ch=True
    if not ch:break
print(s)
