"""Main menu as a list over Drew's picture: mainmenu, tilemenuheader, tilemenuitem, background, UI_Styles.xml."""
import sys; sys.path[:0]=['/home/claude/fe','/home/claude/fe/art']
from bar import ddsraw,geo,W; from title import *; from as2 import *; import re,etcpak
import importlib.util
sp=importlib.util.spec_from_file_location('mb','/home/claude/fe/art/menubg.py'); mb=importlib.util.module_from_spec(sp); sp.loader.exec_module(mb)
OUT='/home/claude/fe/out/'; R=lambda n: open('/home/claude/fe/all/'+n,'rb').read()
def best(n):
    for r in('patch','data_boot'):
        p=f'/home/claude/fe/all/{r}/{n}'
        if os.path.exists(p): return open(p,'rb').read()
    return open('/home/claude/fe/raw/data_boot/'+n,'rb').read()
def save(n,d): p=OUT+n; os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'wb').write(d); print(n,len(d))
def bc7(im):
    a=np.asarray(im.convert('RGBA')); H,Wd=a.shape[:2]; b=etcpak.compress_bc7(a.tobytes(),Wd,H,etcpak.BC7CompressBlockParams()); return struct.pack('<8I',542327876,124,659463,H,Wd,Wd*H,1,1)+bytes(44)+struct.pack('<13I',32,4,0x30315844,0,0,0,0,0,0x1000,0,0,0,0)+struct.pack('<5I',98,3,0,1,0)+b
ROWS=[('NBA_MM_PLAY_NOW','PLAY NOW'),('NBA_MM_CAREER_RISING_STAR','MYCAREER'),('NBA_MM_CAREER_DYNASTY','FRANCHISE'),('NBA_MM_TEAM_MANAGEMENT','ROSTERS'),('NBA_MM_EA_TRAX','MUSIC'),('NBA_MM_SETTINGS','SETTINGS'),('NBA_MM_CREDITS','CREDITS')]
def mainmenu():
    d=best('nba/screen/menu/mainmenu.big'); q=files(d); a=Apt(q['0.default'],q['1.const']); D=a.d; C=bytearray(q['1.const'])
    P=max(pools(a),key=lambda x:len(x[1]))[1]; ix=P.index
    def nop(o,n): 
        while n>=2 and n!=3: D[o:o+2]=b'\x73\x17'; o+=2; n-=2
        if n==3: D[o:o+3]=bytes([0xa2,1,0x17])
    def jump(o,to): D[o]=0x99; p=(o+1+7)//8*8; D[o+1:p]=bytes(p-o-1); struct.pack_into('<i',D,p,to-(p+4))
    def is_(o,h): assert D[o:o+len(h)]==h,(hex(o),D[o:o+8].hex())
    is_(0x1e44,b'\xb9\x02\x5a\xb9\x0a\xb2'); nop(0x1e44,7)                      # the home page is not shown
    is_(0x1e7d,b'\xb9\x08\xb9\x09'); D[0x1e7d:0x1e81]=bytes([0xb5,len(ROWS),0xb5,1]) # one column
    for o,to in((0x2134,0x21a6),(0x2234,0x22ac),(0x231a,0x2555)): is_(o,b'\xb9'); jump(o,to) # head to head, ultimate team, live season and hoopsnet need EA's servers
    for o in(0x2585,0x2601): is_(o,b'\xb5\x02'); D[o+1]=1                      # one row high
    for o in(0x270f,0x2716): is_(o,b'\x59\xb9\x01\xa3'); assert D[o+6]==0x5d; nop(o,7)
    is_(0x2604,b'\xb9\x0d'); D[0x2605]=5; is_(0x220d,b'\xb9\x0d'); D[0x220e]=5
    # the names: straight from here, not from the game's word list
    for k,v in ROWS:
        i=ix(k); pat=(bytes([0xa2,i]) if i<256 else b'\xa3'+struct.pack('<H',i))+b'\x5a\xb9\x01\xa2'; o=D.find(pat,0x1e6d,0x26d0); assert o>0,k; assert P[D[o+len(pat)]]=='LocalizeText' and D[o+len(pat)+1]==0x52
        s=o+len(pat)-4; nop(s,len(pat)-(s-o)+2)
        c=bytes(C); z=c.index(b'\0'+k.encode()+b'\0')+1; assert len(v)<=len(k); C[z:z+len(k)]=v.encode().ljust(len(k),b'\0')
    # no description: with one, the name slides away and the description takes its place on the row in focus
    n=0
    for k in P:
        if isinstance(k,str) and k.startswith('NBA_MM_') and k.endswith('_DESC'):
            i=ix(k); pat=(bytes([0xa2,i]) if i<256 else b'\xa3'+struct.pack('<H',i))+b'\x5a\xb9\x01\xa2'; o=D.find(pat,0x1e6d,0x26d0)
            while o>0: assert P[D[o+len(pat)]]=='LocalizeText' and D[o+len(pat)+1]==0x52; D[o]=0x76; nop(o+1,len(pat)+1); n+=1; o=D.find(pat,o+1,0x26d0)
    print('descriptions off',n)
    c=bytes(C); z=c.index(b'\0TILE_MENU\0')+1; C[z:z+9]=b'FEED_INFO'          # a page style of its own
    save('nba/screen/menu/mainmenu.big',pack(d,{'0.default':bytes(D),'1.const':bytes(C)}))
def header():
    d=best('nba/component/tilemenuheader.big'); q=files(d); a=Apt(q['0.default'],q['1.const'])
    i=np.asarray(mb.menubg(3344,1882)).astype('f4'); k=3344/1672; b=i[int(192*k):int(392*k),int(118*k):int(1140*k)]; Y,X=np.mgrid[0:b.shape[0],0:b.shape[1]]
    v=b.max(-1); al=np.clip((v-26)/60,0,1); al=np.maximum(al,0); # the picture behind it is nearly black
    rgb=b/np.maximum(al,.25)[...,None]; im=Image.fromarray(np.dstack([np.clip(np.where(al[...,None]>.99,b,rgb),0,255),al*255]).astype('u1'),'RGBA').resize((2044,400),Image.LANCZOS)
    T=Image.new('RGBA',(2048,512),(0,0,0,0)); T.paste(im,(0,0)); s=2044/255
    im.convert('RGB').resize((1022,200)).save('/home/claude/fe/art/logo.png')
    save('nba/component/tilemenuheader.big',pack(d,{'6.texture':ddsraw(T),'7.default':geo([(5,(s,0,0,s,0,0),[(0,0,255,255*400/2044)],W)])}))
def item():
    d=best('nba/component/tilemenuitem.big'); q=files(d); a=Apt(q['0.default'],q['1.const']); D=a.d; H=69.
    w,h=1024,128; x=np.linspace(0,1,w)[None,:]; y=np.linspace(0,1,h)[:,None]; g=np.stack([10+30*(1-y),70+90*(1-y),190+60*(1-y)],-1)*np.ones((h,w,1)); fade=np.clip(1.15-x*.95,0.12,1); shine=np.exp(-((y-.12)/.07)**2)*.35
    rgb=np.clip(g*fade[...,None]+255*shine[...,None]*fade[...,None]*.6,0,255); al=np.clip(1.1-x*.75,0,1)*np.ones((h,w))*235; rgb[-7:]=[170,215,255]; al[-7:]=255
    im=Image.new('RGBA',(1024,256),(0,0,0,0)); im.paste(Image.fromarray(np.dstack([rgb,al]).astype('u1'),'RGBA'),(0,0))
    for c in(25,): o=a.chars[c]; struct.pack_into('<4f',D,o+0x20,0,0,1024,4)
    n=0
    for c in range(a.nchar):
        if a.info(c)[0]!='sprite': continue
        for fr,o,k in a.controls(c):
            if k!=3: continue
            p=a.place(o)
            if p['name']=='mcBottom': assert p['ch']==19; struct.pack_into('<I',D,o+16,26); n+=1
            if p['name']=='mcBackground': struct.pack_into('<I',D,o+8,p['fl']|8); struct.pack_into('<I',D,o+44,0x00ffffff); n+=1
    assert n==2,n
    save('nba/component/tilemenuitem.big',pack(d,{'0.default':bytes(D),'25.texture':ddsraw(im),'26.default':geo([(24,(1,0,0,h/H,0,h),[(0,-H,1024,0)],W)])}))
def background():
    d=best('nba/screen/persistent/background.big'); q=files(d); a=Apt(q['0.default'],q['1.const']); D=a.d
    big=mb.menubg(3840,2160,logo=False).convert('RGBA'); S=2; cut=lambda x,y,w,h: big.crop((x*S,y*S,(x+w)*S,(y+h)*S))
    def tex(im,w,h): t=Image.new('RGBA',(w,h),(0,0,0,255)); t.paste(im,(0,0)); return bc7(t)
    m=lambda x,y:(S,0,0,S,-x*S,-y*S); new={'35.texture':tex(cut(0,0,1024,1024),2048,2048),'34.texture':tex(cut(1024,0,896,1024),2048,2048),'33.texture':tex(cut(0,1024,1024,56),2048,128),'32.texture':tex(cut(1024,1024,896,56),2048,128)}
    new['36.default']=geo([(34,m(0,0),[(0,0,1024,1024)],W),(33,m(1024,0),[(1024,0,1920,1024)],W),(32,m(0,1024),[(0,1024,1024,1080)],W),(31,m(1024,1024),[(1024,1024,1920,1080)],W)])
    n=0
    for fr,o,k in a.controls(39):
        if k==3:
            p=a.place(o)
            if p['depth'] in(28,10): struct.pack_into('<4f',D,o+20,0,0,0,0); n+=1
    assert n==2; new['0.default']=bytes(D); save('nba/screen/persistent/background.big',pack(d,new))
def styles():
    t=open('/home/claude/fe/styles/patch_ui_styles.xml.un','rb').read().decode('utf8'); nl='\r\n'
    i=t.index('    <style name="FeedInfo">'); j=t.index('    <style name=',i+20); 
    while t[j-2:j]!='\r\n' or t[j:j+4]!='    ' or t[j+4]!='<': j=t.index('    <style name=',j+5)
    t=t[:i]+t[j:]
    P=lambda n,v,k='value',ty='number': f'<property name="{n}" {k}="{v}"'+(f' type="{ty}"' if k=='value' else '')+' />'
    page=f'''    <style name="FeedInfo">
        {P('x',0)}{P('y',0)}
        <style name="header">
            {P('x',112)}{P('y',388)}{P('xScale',395)}{P('yScale',395)}{P('width',1290)}{P('height',30)}{P('padding',55)}
            <style name="labelFocus" use="FONTSTYLE_BOLD_CONDENSED">{P('fontSize',2)}{P('alpha',0)}{P('visible','false','value','boolean')}</style>
            <style name="labelUnfocus" use="labelFocus" />
        </style>
        <style name="panel">{P('x',150)}{P('width',640)}{P('y',470)}{P('height',500)}{P('tilePadding',6)}{P('panelPadding',125)}</style>
    </style>
    <style name="ListItem27" use="TileMenuItem">
        <style name="images"><style name="image0" use="INVISIBLE" /><style name="image1" use="INVISIBLE" /><style name="image2" use="INVISIBLE" /></style>
        <style name="titles"><style name="title0" use="FONTSTYLE_BOLD">{P('fontFace','FONT_FACE_BLENDER_BOLD_ITALIC','link')}{P('forceCaps','true','value','boolean')}{P('x',56)}{P('y',2)}{P('fontSize',46)}</style></style>
        <style name="teamColor" use="INVISIBLE" /><style name="gloss" use="INVISIBLE" /><style name="overlay" use="INVISIBLE" /><style name="description" use="INVISIBLE" /><style name="label" use="INVISIBLE" /><style name="socialInfo" use="INVISIBLE" />
    </style>
'''.replace('\n',nl)
    k=t.index('    <style name="mcTileMenu" use="TileMenu" />'); t=t[:k]+page+t[k:]
    a=t.index('<style name="nba.screen.criticalpath.SelectTeams">')
    for k,y in(('<style name="mcBottomFrame">',853),('<style name="mcConnectPlease" use="BASE_FONT">',870)): # 'Sign in for daily updates' and its bar
        b=t.index(k,a); x=f'<property name="y" value="{y}"'; c=t.index(x,b); assert c-b<420; t=t[:c]+'<property name="y" value="3000"'+t[c+len(x):]
    a=t.index('<style name="CATEGORY_PLAY">',t.index('<style name="nba.screen.menu.MainMenu">')); b=t.index('<style name="CATEGORY_BALLERNET">',a)
    t=t[:a]+'<style name="CATEGORY_PLAY">'+nl+''.join(f'            <style name="{n}" use="ListItem27" />{nl}' for n in('PLAY_NOW_ALT','CAREER_HUB_SUPERSTAR','CAREER_HUB_DYNASTY','TEAM_MANAGEMENT','EA_TRAX','SETTINGS','CREDITS','LIVE_SEASON','ONLINE_HUB','PLAY_ULTIMATE_TEAM'))+'        </style>'+nl+'        '+t[b:]
    import xml.etree.ElementTree as X; X.fromstring(t.encode()); os.makedirs(OUT+'../out_styles',exist_ok=True); open(OUT+'../out_styles/UI_Styles.xml','wb').write(t.encode()); print('styles',len(t))
def fonts():
    """The names on tiles in the bold italic face of the score bar, not Trade Gothic."""
    from as2 import consts
    n='nba/scriptpod/parts.big'; d=best(n); q=files(d); C=bytearray(q['1.const']); a=Apt(q['0.default'],q['1.const']); L=consts(a); t=struct.unpack_from('<2Q',C,0x20)[1]
    i=next(i for i in range(len(L)-1) if L[i:i+2]==['FONT_FACE_BOLD_CONDENSED','FONT_FACE_CONDENSED'] and 'UNFOCUSED_FONT_FACE' in L[i-60:i]); v=struct.unpack_from('<Q',C,t+16*i+8)[0]; w=struct.unpack_from('<Q',C,t+16*i+24)[0]; assert w==v+32,(v,w)
    x=b'FONT_FACE_BLENDER_BOLD_ITALIC\0'; assert len(x)<=32; C[v:v+len(x)]=x; struct.pack_into('<Q',C,t+16*i+24,v); save(n,pack(d,{'1.const':bytes(C)}))
def nosignin():
    """No 'Sign in to EA' (its servers for this game are gone): the shortcut is 'none' instead."""
    n='nba/scriptpod/structs.big'; d=best(n); q=files(d); a=Apt(q['0.default'],q['1.const']); D=a.d; S=max((x for x in pools(a) if 'ONLINE_SHORTCUT_SIGNIN' in x[1]),key=lambda x:len(x[1])); P=S[1]; o=0x488d8
    assert D[o]==0xaf and P[D[o+1]]=='ONLINE_SHORTCUT_SIGNIN'; D[o+1]=P.index('ONLINE_SHORTCUT_NONE')
    for o,to in((0x48554,0x48638),(0x48684,0x4879e)): # neither the hint nor its button
        assert D[o]==0xae and P[D[o+1]]=='online'; p=(o+8)//8*8; D[o:p]=b'\x99'+bytes(p-o-1); struct.pack_into('<i',D,p,to-(p+4))
    save(n,pack(d,{'0.default':bytes(D)}))
    for n in('selectteams','selectjersey','pregamehub'): # and none in the screens before a game
        n=f'nba/screen/criticalpath/{n}.big'; d=best(n); q=files(d); a=Apt(q['0.default'],q['1.const']); D=a.d
        for S in pools(a):
            if '_CanSignIn' not in S[1]: continue
            L=dis(a,S[2],min(S[2]+0x3000,len(D)-64),S[1]); i=next(i for i in range(1,len(L)) if L[i][1].startswith('function2') and L[i-1][1]=="push '_CanSignIn'"); o=L[i+1][0]; assert [t for _,t in L[i+1:i+5]]==['push0']*4; D[o:o+2]=b'\x74\x3e'; save(n,pack(d,{'0.default':bytes(D)})); break
def noea():
    """The turning EA logo in the corner of every screen: empty pictures."""
    n='nba/part/ticker.big'; d=best(n); q=files(d); e=ddsraw(Image.new('RGBA',(4,4),(0,0,0,0))); save(n,pack(d,{k:e for k in q if k.endswith('.texture')}))
    n='nba/screen/persistent/ingameforeground.big'; d=best(n); save(n,pack(d,{'7.texture':e})) # the round one beside "Back"
if __name__=='__main__': fonts(); nosignin(); noea(); mainmenu(); header(); item(); background(); styles()
