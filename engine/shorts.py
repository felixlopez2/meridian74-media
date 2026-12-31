# Meridian 74 Shorts, English. python3 shorts.py day.json OUT ten|a|b [check]
import sys,os,json,math,subprocess,html,wave,glob,datetime
from multiprocessing import Process
import cairocffi as C,numpy as np,cv2,pangocffi as pg,pangocairocffi as pc
W,H,F,R=1080,1920,30,44100
INK=(.043,.145,.172);PAP=(.95,.937,.90);SIG=(1,.36,.22);RED=(.75,.20,.09);SAN=(.93,.74,.36);MUT=(.62,.73,.74);GRY=(.33,.42,.44)
UI={'en':dict(n='English',nx='Subscribe for tomorrow’s 10',ns='Subscribe: 3 world stories a day',fo='Follow: 10 more tomorrow',nu='Comment the number',nb='Tell us in the comments',tg='#worldnews #news #shorts',st={'confirmed':'CONFIRMED','developing':'DEVELOPING','disputed':'DISPUTED'},dp=['WHAT HAPPENED','WHY IT REACHES YOU','WHAT TO WATCH'],th="TODAY'S THREAD",ai='Made with AI from the linked sources. See an error? Tell us.')}
raw=json.load(open(sys.argv[1],encoding='utf-8'));out=sys.argv[2];MODE=sys.argv[3];chk=len(sys.argv)>4;D=raw['date'];bad=[];TEN=MODE=='ten'
E=lambda q:{'en':q}
def two(v):
    if not v:return v
    v=dict(v);k=v['type'];d=v.get('data',[])
    if k in('bars','line'):v['data']=[[q[0],q[0],q[1],q[2]] for q in d]
    if k in('steps','sides'):v['data']=[[q[0],q[0],q[1],q[1]] for q in d]
    if k=='count':v['label']=[v['label']]*2
    return v
if TEN:
    day=dict(raw['ten'],date=D)
    for k in('title','hook','tease','ask','pin','deep','thread'):day[k]=E(day.get(k,''))
    X=sorted([dict(x,t=E(x['t']),v=two(x.get('v') or {'type':'map'})) for x in day['items']],key=lambda x:-x['rank']);day['deep_v']=[two(v) for v in day.get('deep_v') or [None]*3]
    if [x['rank'] for x in X]!=list(range(10,0,-1)):sys.exit('need ranks 1 to 10 once each')
else:
    day=dict(raw['stories'][MODE],date=D);SH=[dict(q,v=two(q.get('v'))) for q in day['shots']]
    for k in('title','hook','tease','ask','pin'):day[k]=E(day.get(k,''))
    INK={'ink':INK,'plum':(.16,.07,.17),'forest':(.05,.17,.11),'navy':(.05,.09,.24)}[day.get('theme','ink')];X=[dict(day,rank=1,v={'type':'map'})]*10
    if not 5<=len(SH)<=8:bad.append('a story needs 5 to 8 shots')
    if len({q['v']['type'] for q in SH if q['v']})<3:bad.append('a story needs at least 3 different visuals')
    if not day.get('src') or not all(u.startswith('https://') for u in day.get('urls') or ['x']):bad.append('source missing')
    if day.get('status') not in UI['en']['st']:bad.append('status missing')
VT=('map','bars','line','count','steps','sides');LI=dict(en=0,es=1)
if TEN:
    for x in X:
        k='#%d '%x['rank'];v=x.setdefault('v',{'type':'map'})
        if not x.get('src') or not x.get('urls') or not all(u.startswith('https://') for u in x['urls']):bad.append(k+'source missing')
        if x.get('status') not in UI['en']['st']:bad.append(k+'status must be confirmed, developing or disputed')
        if v.get('type') not in VT:bad.append(k+'unknown visual')
        if v['type']=='line' and len(v.get('data',[]))<3:bad.append(k+'a line needs 3 or more points: use bars for two')
        if x.get('status')=='disputed' and v['type']!='sides':bad.append(k+'a disputed story must show both sides (visual "sides")')
        for l in UI:
            if len([s for s in x['t'].get(l,[]) if s])!=2:bad.append(k+l+' text missing')
    if len({x['v'].get('type') for x in X})<4:bad.append('use at least 4 different visuals')
    if any(a['v']['type']==b['v']['type']==c['v']['type'] for a,b,c in zip(X,X[1:],X[2:])):bad.append('same visual three times in a row')
    for l in UI:
        if len(day['deep'][l])!=3 or not day['thread'][l]:bad.append('deep (3 lines) or thread missing')
for k,m in(('title',85),('hook',60),('tease',62),('ask',70),('pin',200)):
    q=day[k]['en']
    if not q or len(q)>m:bad.append(f'{k} missing or over {m} characters ({len(q)})')
if bad:sys.exit('\n'.join(bad))
wk=f'{out}/work_{MODE}/';os.makedirs(wk,exist_ok=True)
SC=[('hook',0,4)]+[('item',i,6) for i in range(10)]+[('deep',i,5) for i in range(3)]+[('thread',0,5),('end',0,5)] if TEN else [('hook',0,4)]+[('shot',i,max(5,min(8,round(3+(len(q['t'])+sum(len(str(z)) for w in (q['v'] or {}).get('data',[]) for z in w[1:]))/22)))) for i,q in enumerate(SH)]+[('end',0,5)]
ST=np.cumsum([0]+[s[2] for s in SC]).tolist();TOT=ST[-1]
def land():
    t=json.load(open(glob.glob('**/land-50m.json',recursive=True)[0]));(sx,sy),(tx,ty)=t['transform']['scale'],t['transform']['translate'];A=[]
    for a in t['arcs']:
        x=y=0;p=[]
        for dx,dy in a:x+=dx;y+=dy;p.append((x*sx+tx,y*sy+ty))
        A.append(p)
    for g in t['objects']['land']['geometries']:
        for poly in(g['arcs'] if g['type']=='MultiPolygon' else [g['arcs']]):
            for ring in poly:
                r=[]
                for i in ring:a=A[i] if i>=0 else A[~i][::-1];r+=a[1:] if r else a
                yield r
def arr(s):s.flush();return np.frombuffer(s.get_data(),np.uint8).reshape(s.get_height(),s.get_width(),4)
def surf(w,h,c0):s=C.ImageSurface(C.FORMAT_ARGB32,w,h);c=C.Context(s);c.set_source_rgb(*c0);c.paint();return s,c
def on(a):return C.Context(C.ImageSurface.create_for_data(a,C.FORMAT_ARGB32,W,H,W*4))
TW,TH=4096,2048
def texture():
    s,c=surf(TW,TH,(.06,.20,.24))
    for r in land():
        q=[];o=0;px=None
        for x,y in r:
            if px is not None and abs(x-px)>180:o+=360 if x<px else -360
            px=x;q.append((x+o,y))
        if abs(o)>1:q+=[(q[-1][0],-90),(q[0][0],-90)]
        for sh in((-360,0,360) if any(abs(a[0])>180.01 for a in q) else (0,)):
            for i,(x,y) in enumerate(q):(c.line_to if i else c.move_to)((x+sh+180)/360*TW,(90-y)/180*TH)
            c.close_path()
    c.set_source_rgb(.27,.50,.53);c.fill();return arr(s)[:,:,:3].copy()
TX=texture()
def globe(im,cx,cy,r,lon,lat):
    y,x=np.mgrid[-r:r+1,-r:r+1].astype(np.float32)/r;rr=x*x+y*y;z=np.sqrt(np.clip(1-rr,0,1));p=math.radians(lat)
    Y=-y*math.cos(p)+z*math.sin(p);Z=z*math.cos(p)+y*math.sin(p);u=(((np.degrees(np.arctan2(x,Z))+lon+180)%360)/360*TW).astype(np.float32);v=((90-np.degrees(np.arcsin(np.clip(Y,-1,1))))/180*TH).astype(np.float32)
    g=cv2.remap(TX,u,v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)*(.45+.6*z[...,None]);a=np.clip((1-np.sqrt(rr))*r,0,1)[...,None];q=im[cy-r:cy+r+1,cx-r:cx+r+1,:3];q[:]=(q*(1-a)+np.clip(g,0,255)*a).astype(np.uint8)
def proj(lo,la,cx,cy,r,l0,p0):a,b,p=map(math.radians,(lo-l0,la,p0));return cx+math.cos(b)*math.sin(a)*r,cy-(math.cos(p)*math.sin(b)-math.sin(p)*math.cos(b)*math.cos(a))*r,math.sin(p)*math.sin(b)+math.cos(p)*math.cos(b)*math.cos(a)
def text(c,x,y,s,z,col=PAP,big=True,al=1,an='l',mw=None):
    c.select_font_face('Archivo Black' if big else 'Inter',C.FONT_SLANT_NORMAL,C.FONT_WEIGHT_NORMAL if big else C.FONT_WEIGHT_BOLD);c.set_font_size(z);w=c.text_extents(s)[4]
    if mw and w>mw:c.set_font_size(z*mw/w);w=mw
    c.set_source_rgba(*col,al);c.move_to(x-{'l':0,'c':w/2,'r':w}[an],y);c.show_text(s);return w
def dot(c,x,y,r,al=1,col=SIG):c.new_path();c.set_source_rgba(*col,al);c.arc(x,y,r,0,7);c.fill()
def box(c,x,y,w,h,col,al=1):c.new_path();c.set_source_rgba(*col,al);c.rectangle(x,y,w,h);c.fill()
def logo(c,x,y,r,p=1,ring=PAP):
    c.new_path();c.save();c.translate(x,y);c.set_line_width(r*.11);c.set_source_rgb(*ring);c.arc(0,0,r,-math.pi/2,-math.pi/2+2*math.pi*p);c.stroke();c.save();c.scale(.46,1);c.arc(0,0,r,math.pi/2,math.pi/2+math.pi*p);c.restore();c.set_source_rgb(*SIG);c.set_line_width(r*.165);c.stroke()
    if p>.8:a=math.radians(220);c.arc(.46*r*math.cos(a),r*math.sin(a),r*.165,0,7);c.set_source_rgb(*SAN);c.fill()
    c.restore()
def ease(t):t=max(0,min(1,t));return 1-(1-t)**3
def put(c,x,y,s,z,w,col,mh,heavy=True,al='l',bx=None,tag=None):
    while 1:
        L=pc.create_layout(c);d=pg.FontDescription();d.family='Inter Display, Inter';d.weight=pg.Weight.HEAVY if heavy else pg.Weight.BOLD;d.size=pg.units_from_double(z*.75);L.font_description=d;L.width=pg.units_from_double(w);L.wrap=pg.WrapMode.WORD_CHAR;L.alignment=pg.Alignment.CENTER if al=='c' else pg.Alignment.LEFT;L.text=s;h=pg.units_to_double(L.get_size()[1])
        if h<=mh or z<=20:break
        z-=1
    if z<(34 if tag else 28) and chk:print(f'SHORTEN ({z}px): {s}')
    if bx:box(c,x-28,y-22,w+56,h+44,bx)
    c.new_path();c.set_source_rgb(*col);c.move_to(x,y);pc.show_layout(c,L);return h
DV=day['deep_v'][:3] if TEN else [q['v'] for q in SH]
def light(i):return X[i]['v']['type'] in('bars','line','steps')
def pale(i):return bool(SH[i]['v']) and SH[i]['v']['type'] in('bars','line','steps')
def vis(c,v,t,l,lt):
    n=LI[l];k=v['type'];fg=INK if lt else PAP;hi=RED if lt else SIG;so=GRY if lt else MUT;x0,y0,w,h=80,465,860,400
    if k=='bars':
        d=v['data'][:4];m=max(r[2] for r in d);rh=h/len(d)
        for i,r in enumerate(d):
            p=ease((t-.4-i*.25)/.9);y=y0+i*rh;last=i==len(d)-1;bh=min(74,rh-62);text(c,x0,y+34,r[n],34,fg,False);box(c,x0,y+50,max(4,(w-250)*r[2]/m*p),bh,hi if last else (.45,.57,.58));text(c,x0+(w-250)*r[2]/m*p+16,y+50+bh*.5+17,r[3],46,hi if last else fg,al=p,mw=230)
    elif k=='line':
        d=v['data'];ys=[r[2] for r in d];lo,hi2=min(ys),max(ys);sp=(hi2-lo) or 1;P=[(x0+30+(w-170)*i/(len(d)-1),y0+h-70-(q-lo)/sp*(h-150)) for i,q in enumerate(ys)];p=ease((t-.4)/1.8)*(len(d)-1);c.new_path();c.set_line_width(3);c.set_source_rgba(*so,.5);c.move_to(x0,y0+h-45);c.line_to(x0+w,y0+h-45);c.stroke();c.move_to(*P[0]);q=P[0]
        for i in range(1,len(P)):
            f=max(0,min(1,p-i+1))
            if f>0:q=(P[i-1][0]+(P[i][0]-P[i-1][0])*f,P[i-1][1]+(P[i][1]-P[i-1][1])*f);c.line_to(*q)
        c.set_line_width(13);c.set_line_join(C.LINE_JOIN_ROUND);c.set_source_rgb(*hi);c.stroke();dot(c,*q,19,1,hi)
        for i in range(len(d)):
            if p>=i-.05:
                if i in(0,len(d)-1) or len(d)<5:text(c,P[i][0],P[i][1]-36,d[i][3],44,hi if i==len(d)-1 else fg,an='c' if i else 'l')
                text(c,P[i][0]-(0 if i else 30),y0+h,d[i][n],28,so,False,an='c' if i else 'l',mw=(w-60)/len(d))
    elif k=='count':
        N=min(100,v['of']);cols=min(N,max(5,math.ceil(math.sqrt(N*w/h))));rows=math.ceil(N/cols);g=min(w/cols,(h-50)/rows)
        for i in range(N):p=ease((t-.4-i*1.4/N)/.3);dot(c,x0+g*(i%cols+.5),y0+g*(i//cols+.5),max(.1,g*.36*p),1,SIG if i<v['n'] else (.25,.38,.41))
        text(c,x0,y0+h+6,v['label'][n],32,MUT,False,mw=w)
    elif k=='steps':
        d=v['data'][:3];rh=h/len(d);c.new_path();c.set_line_width(6);c.set_source_rgb(*so);c.move_to(x0+22,y0+30);c.line_to(x0+22,y0+30+(h-rh)*ease((t-.4)/1.5));c.stroke()
        for i,r in enumerate(d):
            if t>.4+i*.5:y=y0+i*rh;dot(c,x0+22,y+30,20,1,hi if i==len(d)-1 else (.45,.57,.58));LB[(l,id(v),i)](c,x0+74,y)
    elif k=='sides':
        for i,r in enumerate(v['data'][:2]):
            p=ease((t-.3-i*.6)/.5);x=x0+i*(w/2+10)
            if p>0:c.push_group();box(c,x,y0,w/2-10,h-10,(.10,.25,.29));box(c,x,y0,w/2-10,10,SAN if i else SIG);LB[(l,id(v),i)](c,x+28,y0+44);c.pop_group_to_source();c.paint_with_alpha(p)
LB={}
def label(l,v):
    n=LI[l]
    for i,r in enumerate(v.get('data',[])[:3]):
        if v['type']=='steps':LB[(l,id(v),i)]=lambda c,x,y,r=r:put(c,x,y+put(c,x,y+4,r[n],34,780,RED,44),r[n+2],36,780,INK,78,False)
        if v['type']=='sides':LB[(l,id(v),i)]=lambda c,x,y,r=r,i=i:put(c,x,y+18+put(c,x,y,r[n],42,364,SAN if i else SIG,110),r[n+2],38,364,PAP,200,False)
S0=X[9]['lon']+50
def aim(x):
    v=x['v'];return (x['lat'],x['lon']) if not v.get('to') else ((x['lat']+v['to'][0])/2,x['lon']+((v['to'][1]-x['lon']+180)%360-180)/2)
def cam(i,t):
    b=aim(X[i]);a=aim(X[i-1]) if i else (10,S0);d=(b[1]-a[1]+180)%360-180;e=max(0,min(1,t/1.1));e=e*e*(3-2*e);return a[1]+d*e+max(0,t-1.1)*.5,(a[0]+(b[0]-a[0])*e)*.7
BC={}
def base(l,j):
    k,i,_=SC[j];u=UI[l];lt=k=='item' and light(i) or k=='deep' and i==1 or k=='thread' or k=='shot' and pale(i);s,c=surf(W,H,SAN if k=='thread' else PAP if lt else INK);fg=INK if lt else PAP;so=GRY if lt else MUT
    if k!='end':logo(c,104,128,24,1,fg);text(c,144,140,'MERIDIAN 74',30,fg);fo=k=='item' and X[i]['rank'] in day.get('follow',[]);text(c,940,140,u['fo'] if fo else D,30,INK if k=='thread' else (RED if lt else SAN) if fo else so,False,an='r')
    if k=='hook':put(c,80,215,day['hook'][l],88,860,PAP,320,tag=1);put(c,80,1432,day['tease'][l],52,860,SAN,124,tag=1)
    if k=='item':
        x=X[i];a,b=x['t'][l];h=put(c,80,1035,a,62,860,fg,225,tag=1);put(c,108,1077+h,b,42,804,PAP if lt else INK,min(170,381-h),False,bx=INK if lt else PAP,tag=1);text(c,80,1526,x['src'],28,so,False,mw=850)
        s_=u['st'][x['status']];col={'confirmed':(.10,.42,.40),'developing':(.55,.36,.05),'disputed':RED}[x['status']];c.select_font_face('Inter',0,1);c.set_font_size(27);w=c.text_extents(s_)[4];box(c,940-w-36,206,w+36,50,col);text(c,958-w-36,241,s_,27,(1,1,1),False)
    if k=='deep':text(c,80,300,'1',150,RED if lt else SIG);text(c,185,292,u['dp'][i],44,RED if lt else SAN,mw=750);put(c,80,370,day['deep'][l][i],76,860,fg,470,tag=1);text(c,80,1526,X[9]['src'],28,so,False,mw=850)
    if k=='shot':
        q=SH[i];text(c,80,262,q.get('k','').upper(),44,RED if lt else SAN,mw=600);put(c,80,330,q['t'],74,860,fg,500,tag=1);text(c,80,1526,q.get('src') or day['src'],28,so,False,mw=850)
        s_=u['st'][day['status']];col={'confirmed':(.10,.42,.40),'developing':(.55,.36,.05),'disputed':RED}[day['status']];c.select_font_face('Inter',0,1);c.set_font_size(27);w=c.text_extents(s_)[4]
        if i==0:box(c,940-w-36,222,w+36,50,col);text(c,958-w-36,257,s_,27,(1,1,1),False)
    if k=='thread':text(c,80,300,u['th'],44,INK);put(c,80,370,day['thread'][l],76,860,INK,470,tag=1)
    if k=='end':put(c,90,300,day['ask'][l],84,900,PAP,330,al='c',tag=1);text(c,540,740 if TEN else 1060,u['nu'] if TEN else u['nb'],62,SAN,an='c',mw=880);text(c,540,1270,u['nx'] if TEN else u['ns'],60,PAP,an='c',mw=880);put(c,140,1400,u['ai'],32,800,MUT,110,False,al='c')
    return arr(s).copy()
def frame(l,T):
    j=max(0,min(len(SC)-1,int(np.searchsorted(ST,T+1e-6,side='right'))-1));k,i,_=SC[j];t=T-ST[j]
    if (l,j) not in BC:BC[(l,j)]=base(l,j)
    a=BC[(l,j)].copy()
    if k=='hook':
        L=S0-(ST[1]-T)*25;globe(a,540,980,400,L,8);c=on(a)
        for x in X:
            u,v,z=proj(x['lon'],x['lat'],540,980,400,L,8)
            if z>.05:dot(c,u,v,26,.3);dot(c,u,v,11)
        q=1+.18*(1-ease(t/.35));c.save();c.translate(540,1040);c.scale(q,q);c.select_font_face('Archivo Black',0,0);z=230;c.set_font_size(z);w=c.text_extents(X[9]['num'])[4];z*=min(1,860/w);c.set_font_size(z);w=c.text_extents(X[9]['num'])[4];c.move_to(-w/2,0);c.text_path(X[9]['num']);c.set_source_rgba(*INK,.9);c.set_line_width(34);c.set_line_join(C.LINE_JOIN_ROUND);c.stroke_preserve();c.set_source_rgb(*SAN);c.fill();c.restore()
    elif k=='item':
        x=X[i];v=x['v'];lt=light(i);m=v['type']=='map'
        if m:lo,la=cam(i,t);globe(a,620,570,310,lo,la)
        c=on(a);fg=INK if lt else PAP
        for n in range(10):box(c,80+n*86,170,78*(min(1,t/6) if n==i else 1),8,(RED if lt else SIG) if n<=i else (.6,.68,.68),1 if n<=i else .35)
        text(c,66-20*(1-ease(t/.4)),420,str(x['rank']),260 if x['rank']<10 else 215,RED if lt else SIG,al=ease(t/.4));text(c,78,1000,x['num'],130 if not m else 150,RED if lt else SAN,mw=850,al=ease((t-.3)/.5))
        if m:
            u,w,z=proj(x['lon'],x['lat'],620,570,310,lo,la)
            if v.get('to') and t>1.1:
                P=[proj(x['lon']+((v['to'][1]-x['lon']+180)%360-180)*q,x['lat']+(v['to'][0]-x['lat'])*q,620,570,310*(1+.18*math.sin(math.pi*q)),lo,la) for q in np.linspace(0,ease((t-1.1)/1.4),30)];c.new_path()
                for q in P:c.line_to(q[0],q[1])
                c.set_source_rgb(*SAN);c.set_line_width(8);c.stroke();dot(c,P[-1][0],P[-1][1],13,1,SAN)
            if z>.05 and t>.5:q=(t*.7)%1;c.new_path();c.set_source_rgba(*SIG,1-q);c.set_line_width(5);c.arc(u,w,14+q*70,0,7);c.stroke();dot(c,u,w,14)
        else:vis(c,v,t,l,lt)
    elif k=='shot':
        v=DV[i];x=dict(X[0]);m=not v or v['type']=='map'
        if v and v['type']=='map' and v.get('at'):x['lat'],x['lon']=v['at']
        if m:
            to=(v or {}).get('to');b=((x['lat']+to[0])/2,x['lon']+((to[1]-x['lon']+180)%360-180)/2) if to else (x['lat'],x['lon']);lo=b[1]+(1-ease(t/2))*(35 if i%2 else -35)+t;la=b[0]*.7;globe(a,540,1130,300,lo,la)
        c=on(a)
        if m:
            u,w,z=proj(x['lon'],x['lat'],540,1130,300,lo,la)
            if to and t>.8:
                P=[proj(x['lon']+((to[1]-x['lon']+180)%360-180)*q,x['lat']+(to[0]-x['lat'])*q,540,1130,300*(1+.18*math.sin(math.pi*q)),lo,la) for q in np.linspace(0,ease((t-.8)/1.6),30)];c.new_path()
                for q in P:c.line_to(q[0],q[1])
                c.set_source_rgb(*SAN);c.set_line_width(8);c.stroke();dot(c,P[-1][0],P[-1][1],13,1,SAN)
            if z>.05 and t>.4:q=(t*.7)%1;c.new_path();c.set_source_rgba(*SIG,1-q);c.set_line_width(5);c.arc(u,w,14+q*70,0,7);c.stroke();dot(c,u,w,14)
        else:c.save();c.translate(0,450);vis(c,v,t,l,pale(i));c.restore()
        box(c,80,1465,860,8,(.6,.68,.68),.35);box(c,80,1465,860*(T-ST[1])/(ST[-2]-ST[1]),8,RED if pale(i) else SIG)
    elif k in('deep','thread'):
        v=DV[i] if k=='deep' else None;x=X[9]
        if k=='deep' and not v:lo=x['lon']+(1-ease(t/2))*30*(1 if i else -1)+t;la=x['lat']*.7;globe(a,540,1150,250,lo,la)
        c=on(a)
        if v:c.save();c.translate(0,470);vis(c,v,t,l,i==1);c.restore()
        elif k=='deep':u,w,z=proj(x['lon'],x['lat'],540,1150,250,lo,la);q=(t*.7)%1;c.new_path();c.set_source_rgba(*SIG,1-q);c.set_line_width(5);c.arc(u,w,14+q*70,0,7);c.stroke();dot(c,u,w,14)
        else:
            for m,q in enumerate(day.get('thread_ranks',[])[:4]):
                if t>.4+m*.45:p=ease((t-.4-m*.45)/.4);x=X[10-q];y=990+m*115;text(c,80-30*(1-p),y,str(q),92,RED,al=p);text(c,215,y-6,x['num'],62,INK,al=p,mw=700)
        box(c,80,1440,860*min(1,t/5),10,RED if k=='thread' or i==1 else SIG)
    else:
        c=on(a);e=ease(t/1);logo(c,540,1150 if TEN else 830,44 if TEN else 130,e)
        for n in range(10 if TEN else 0):
            p=ease((t-.15-n*.06)/.35);x_,y_=172+(n%5)*184,860+(n//5)*150
            if p>0:dot(c,x_,y_,(66+(5*math.sin(t*5) if n==int(t*2.5)%10 else 0))*p,1,SIG if n==int(t*2.5)%10 else (.16,.33,.37));text(c,x_,y_+21,str(n+1),58,PAP,an='c',al=p)
    if j and t<.3:
        if (l,'p',j) not in BC:BC[(l,'p',j)]=frame(l,ST[j]-.02)
        q=int(W*(1-ease(t/.3)));p=BC[(l,'p',j)];return np.concatenate([p[:,W-q:],a[:,:W-q,:]],1) if q else a
    return a
def still(l,j):return frame(l,ST[j]+(SC[j][2]-1.2))[:,:,:3]
for l in UI:
    for v in [x['v'] for x in X]+[v for v in DV if v]:label(l,v)
if chk:
    for l in UI:
        v=[cv2.resize(still(l,j),(360,640),interpolation=cv2.INTER_AREA) for j in range(len(SC))]+[np.zeros((640,360,3),np.uint8)]*(-len(SC)%8);cv2.imwrite(f'{out}/check_{MODE}.jpg',np.vstack([np.hstack(v[q:q+8]) for q in range(0,len(v),8)]))
    print(TOT,'seconds');sys.exit('CHECK image written')
def music():
    q=datetime.date.fromisoformat(D).toordinal()+'ten a b'.split().index(MODE)*2;key=(q*5)%7-3;pt=[[0,1,2,3],[0,2,1,3],[3,2,1,0],[0,3,1,2],[2,0,3,1]][q%5];calm=day.get('mood')=='calm';B=np.zeros(((TOT+6)*R,2));fq=lambda m:440*2**((m+key-69)/12);sp=lambda d:np.arange(int(d*R))/R;tau=2*np.pi
    def add(x,t,g,p=0):i=int(t*R);B[i:i+len(x)]+=x[:,None]*g*np.array([1-max(p,0),1+min(p,0)])
    def pad(m,d):t=sp(d);return sum(np.sin(tau*fq(m)*(1+q)*k*t+q*900)/k**2 for q in(-.0025,0,.003) for k in(1,2,3))*np.minimum(t/.6,1)*np.minimum((d-t)/.8,1)
    def pluck(m):t=sp(.8);return sum(np.sin(tau*fq(m)*k*t)*np.exp(-t*(4+3*k))/k**1.4 for k in(1,2,3,4))*np.minimum(t/.004,1)
    t=sp(.35);kick=np.sin(tau*(48*t+3.6*(1-np.exp(-t*28))))*np.exp(-t*11);t=sp(2);boom=np.sin(tau*(38*t+4*(1-np.exp(-t*6))))*np.exp(-t*2.4);CH=[[(57,60,64),(53,57,60),(48,55,64),(55,59,62)],[(57,60,64),(55,59,62),(53,57,60),(52,55,59)],[(50,57,65),(53,57,60),(48,55,64),(57,60,64)]][q%3]
    for n in range(TOT//3+1):
        ch=CH[n%4] if n*3<ST[-3] else CH[0];add(pad(ch[0]-24,3.5),n*3,.1)
        for m in ch:add(pad(m,3.7),n*3,.05,(m%3-1)*.4)
        for k in range(12):
            u=n*3+k/4
            if u<ST[-2]:
                if not calm or k%2==0:add(pluck([*ch,ch[1]+12][pt[k%4]]+12),u,.12,.5 if k%2 else -.5)
                if k%2==0 and not calm and u<(ST[11] if TEN else ST[-3]):add(kick,u,.15 if k%4 else .34)
    for h in ST[:-1]:add(boom,h,.25 if calm else .45)
    B=B[:TOT*R];t=np.arange(TOT*R)/R;B=np.tanh(B*(np.clip((TOT-t)/2,0,1)*np.clip(t/.02,0,1))[:,None]*1.1);B/=abs(B).max()*1.1;w=wave.open(wk+'m.wav','wb');w.setparams((2,2,R,0,'NONE',''));w.writeframes((B*32767).astype('<i2').tobytes());w.close()
def render(l):
    cv2.setNumThreads(1)
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgra','-s',f'{W}x{H}','-r',str(F),'-i','-','-i',wk+'m.wav','-af','loudnorm=I=-15:TP=-1.5','-c:v','libx264','-preset','veryfast','-crf','19','-threads','2','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-ar','44100','-t',str(TOT),'-movflags','+faststart',f'{out}/{MODE}.mp4'],stdin=subprocess.PIPE)
    for q in range(TOT*F):p.stdin.write(np.ascontiguousarray(frame(l,q/F)).tobytes())
    p.stdin.close();assert p.wait()==0
music();J=[Process(target=render,args=(l,)) for l in UI];[p.start() for p in J];[p.join() for p in J]
if any(p.exitcode for p in J):sys.exit('RENDER FAILED')
u=UI['en'];Y=X[::-1] if TEN else [];src=[(f"{x['rank']}. {x['src']}",x['urls']) for x in Y] or [(day['src'],day['urls'])]
body='\n'.join(f"{x['rank']}. [{u['st'][x['status']]}] {x['t']['en'][0]}" for x in Y) or ' '.join(q['t'] for q in SH)
desc=f"{day['hook']['en']}\n\n{body}\n\nSources\n"+'\n'.join(a+': '+' '.join(b) for a,b in src)+f"\n\n{u['ai']}\n\n{u['tg']} {day.get('hash','')}"
json.dump(dict(title=day['title']['en'],description=desc.strip().replace('<','').replace('>',''),tags=day.get('tags',[]),pin=day['pin']['en'],seconds=TOT),open(f'{out}/{MODE}.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
if len(desc)>4900:print('DESCRIPTION TOO LONG',len(desc))
subprocess.run(['rm','-rf',wk]);print('DONE',MODE,TOT)
