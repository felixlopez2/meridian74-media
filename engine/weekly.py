import sys,os,json,math,subprocess,wave
from multiprocessing import Process
import cairocffi as C,numpy as np,cv2,pangocffi as pg,pangocairocffi as pc
W,H,F,R=1920,1080,30,44100
INK=(.043,.145,.172);PAP=(.95,.937,.90);SIG=(1,.36,.22);RED=(.75,.20,.09);SAN=(.93,.74,.36);MUT=(.62,.73,.74);GRY=(.33,.42,.44);TEAL=(.45,.57,.58);CARD=(.10,.25,.29)
J=json.load(open(sys.argv[1],encoding='utf-8'));OUT=sys.argv[2];MODE=(sys.argv[3:]+['full'])[0];os.makedirs(OUT,exist_ok=True)
S=J['shots']+[{'k':'end','t':{'en':'A new story explained every week','es':'Una historia nueva explicada cada semana'}}];LS=('en',);NAME={'en':'English','es':'Spanish'}
KINDS='chapter title text map scene line bars dots big list sides steps know end'.split();LIGHT=('line','bars','list')
def dur(s):
    k=s['k'];x=max(len(s['t'][l]) for l in LS)
    for r in s.get('items',[])+s.get('sides',[])+s.get('rows',[]):x+=max(len(str(v)) for v in r)
    return 3.0 if k=='chapter' else 6.0 if k=='title' else 9.0 if k=='end' else round(max(6,3+x/13),1)
D=[dur(s) for s in S];ST=[0]
for d in D:ST.append(round(ST[-1]+d,3))
TOT=ST[-1];CHAP=[];n=0;last=None
for s in S:
    if s['k']=='chapter':n+=1;last=s
    CHAP.append((n,last))
WARN=set()
def arr(s):s.flush();return np.frombuffer(s.get_data(),np.uint8).reshape(s.get_height(),s.get_width(),4)
def surf(w,h,q):s=C.ImageSurface(C.FORMAT_ARGB32,w,h);c=C.Context(s);c.set_source_rgb(*q);c.paint();return s,c
def on(a):return C.Context(C.ImageSurface.create_for_data(a,C.FORMAT_ARGB32,W,H,W*4))
def ease(t):t=max(0,min(1,t));return 1-(1-t)**3
def sm(t):t=max(0,min(1,t));return t*t*(3-2*t)
def text(c,x,y,s,z,col=PAP,big=True,al=1,an='l',mw=None):
    c.select_font_face('Archivo Black' if big else 'Inter',0,0 if big else 1);c.set_font_size(z);w=c.text_extents(s)[4]
    if mw and w>mw:c.set_font_size(z*mw/w);w=mw
    c.set_source_rgba(*col,al);c.move_to(x-{'l':0,'c':w/2,'r':w}[an],y);c.show_text(s);return w
def lay(c,s,z,w,hv,al):
    L=pc.create_layout(c);f=pg.FontDescription();f.family='Inter Display, Inter';f.weight=pg.Weight.HEAVY if hv else pg.Weight.BOLD;f.size=pg.units_from_double(z*.75);L.font_description=f;L.width=pg.units_from_double(w);L.wrap=pg.WrapMode.WORD;L.alignment=pg.Alignment.CENTER if al=='c' else pg.Alignment.LEFT;L.text=s;return L,pg.units_to_double(L.get_size()[1])
def put(c,x,y,s,z,w,col,mh=9999,hv=True,al='l',mid=False):
    z0=z
    while 1:
        L,h=lay(c,s,z,w,hv,al)
        if h<=mh or z<28:break
        z-=1
    if z<z0*.72:WARN.add('SHORTEN: '+s)
    c.new_path();c.set_source_rgb(*col);c.move_to(x,y-h/2 if mid else y);pc.show_layout(c,L);return h
def dot(c,x,y,r,col=SIG,al=1):c.new_path();c.set_source_rgba(*col,al);c.arc(x,y,max(r,.1),0,7);c.fill()
def box(c,x,y,w,h,col,al=1):c.new_path();c.set_source_rgba(*col,al);c.rectangle(x,y,w,h);c.fill()
def poly(c,pts,col,al=1,lw=0,close=True):
    c.new_path();[c.line_to(*p) for p in pts];c.set_source_rgba(*col,al);c.set_line_join(C.LINE_JOIN_ROUND)
    if lw:c.set_line_width(lw);c.stroke()
    else:c.close_path();c.fill()
def lab(c,x,y,s,z=36,col=PAP):c.select_font_face('Inter',0,1);c.set_font_size(z);w=c.text_extents(s)[4];c.new_path();c.move_to(x-w/2,y);c.text_path(s);c.set_source_rgba(*INK,.85);c.set_line_width(9);c.set_line_join(C.LINE_JOIN_ROUND);c.stroke_preserve();c.set_source_rgb(*col);c.fill();return w
def logo(c,x,y,r,p=1,ring=PAP):
    c.new_path();c.save();c.translate(x,y);c.set_line_width(r*.11);c.set_source_rgb(*ring);c.arc(0,0,r,-math.pi/2,-math.pi/2+2*math.pi*p);c.stroke();c.save();c.scale(.46,1);c.arc(0,0,r,math.pi/2,math.pi/2+math.pi*p);c.restore();c.set_source_rgb(*SIG);c.set_line_width(r*.165);c.stroke()
    if p>.8:a=math.radians(220);dot(c,.46*r*math.cos(a),r*math.sin(a),r*.165,SAN)
    c.restore()
G={};MAP={};K=1.12
def geo(res):
    if res in G:return G[res]
    t=json.load(open(f'package/countries-{res}.json'));(sx,sy),(tx,ty)=t['transform']['scale'],t['transform']['translate'];A=[];o=[]
    for a in t['arcs']:q=np.cumsum(np.array(a,float),0);A.append(np.c_[q[:,0]*sx+tx,q[:,1]*sy+ty])
    for g in t['objects']['countries']['geometries']:
        for ring in(g['arcs'] if g['type']=='MultiPolygon' else [g['arcs']]) if 'arcs' in g else []:o.append((g['properties']['name'],np.concatenate([A[i] if i>=0 else A[~i][::-1] for i in ring[0]])))
    G[res]=o;return o
def pj(b):sc=W*K/(b[2]-b[0]);f=math.cos(math.radians(min(70,abs(b[1]+.28*(b[2]-b[0])))));return lambda lo,la:((lo-b[0])*sc,H*K-(la-b[1])*sc/f)
def mapbase(s):
    key=json.dumps([s['box'],s.get('hi',[])])
    if key not in MAP:
        b=s['box'];p=pj(b);z,c=surf(int(W*K),int(H*K),(.03,.105,.13));g=geo('10m' if b[2]-b[0]<30 else '50m')
        for h in s.get('hi',[]):
            if h not in {q[0] for q in g}:WARN.add('COUNTRY NAME NOT IN MAP: '+h)
        for ps in(0,1):
            for nm,q in g:
                x,y=p(q[:,0],q[:,1])
                if x.max()<-50 or x.min()>W*K+50 or y.max()<-50 or y.min()>H*K+50 or np.ptp(q[:,0])>350:continue
                c.new_path();[c.line_to(*v) for v in zip(x,y)];c.close_path()
                if ps==0:c.set_source_rgb(.12,.28,.32);c.set_line_width(16);c.stroke()
                else:c.set_source_rgb(*((.46,.44,.27) if nm in s.get('hi',[]) else (.20,.36,.38)));c.fill_preserve();c.set_source_rgb(*INK);c.set_line_width(2);c.stroke()
        MAP[key]=arr(z).copy()
    return MAP[key]
def panelbox(c,s,l):h=lay(c,s['t'][l],54,1130,True,'l')[1]+76;return 80,960-h,1210,h
def drawmap(l,s,t,d):
    m=mapbase(s);z=(1/K)*(1+.07*sm(t/d));ox=(W-W*K*z)/2;oy=(H-H*K*z)/2;a=cv2.warpAffine(m,np.float32([[z,0,ox],[0,z,oy]]),(W,H),flags=cv2.INTER_LINEAR);c=on(a);p=pj(s['box']);pt=lambda lo,la:tuple(v*z+o for v,o in zip(p(lo,la),(ox,oy)));n=LS.index(l);px,py,pw,ph=panelbox(c,s,l)
    for i,f in enumerate(s.get('flows',[])):
        q=[pt(*v) for v in f['path']];e=ease((t-.8-i*.6)/1.6)
        if len(q)==2:A,B=map(np.array,q);M=(A+B)/2+np.array([0,-.18*abs(B[0]-A[0])]);q=[tuple((1-u)**2*A+2*u*(1-u)*M+u*u*B) for u in np.linspace(0,1,40)]
        L=[0]+list(np.cumsum([math.dist(*v) for v in zip(q,q[1:])]));g=[v for v,u in zip(q,L) if u<=e*L[-1]];w=f.get('w',10);poly(c,g,INK,.8,w+8);c.set_dash([28,14],-t*60);poly(c,g,SAN,1,w);c.set_dash([])
        if e>.97:dot(c,*q[-1],15,SAN)
    for i,q in enumerate(s.get('pins',[])):
        x,y=pt(*q[:2]);r=(t*.6)%1;c.new_path();c.set_source_rgba(*SIG,1-r);c.set_line_width(6);c.arc(x,y,18+r*70,0,7);c.stroke();dot(c,x,y,17);lab(c,x,y+(66 if len(q)<5 or q[4]=='below' else -40),q[2+n],42,SAN)
    for q in [(*v[:4],0) for v in s.get('labels',[])]+[(*v[:4],1) for v in s.get('pins',[])]:
        x,y=pt(*q[:2])
        if not q[4]:w=lab(c,x,y,q[2+n])/2
        else:w=30
        if px-20<x+w and x-w<px+pw+20 and py-20<y<py+ph+90 or x-w<10 or x+w>W-10 or y<130 or y>H-30:WARN.add(f"MAP LABEL HIDDEN: {q[2+n]} in shot '{s['t'][l][:40]}'")
    return a,c
def src(s,l):v=s.get('src','');return v if isinstance(v,str) else v[l]
def panel(c,s,l,t):
    x,y,w,h=panelbox(c,s,l);p=ease(t/.5);box(c,x,y,w*p,h,INK,.95);box(c,x,y,12,h,SIG)
    if p>.6:put(c,128,y+34,s['t'][l],54,1130,PAP)
    q=src(s,l)
    if q:c.select_font_face('Inter',0,1);c.set_font_size(26);v=c.text_extents(q)[4];box(c,80,978,v+48,48,INK,.9);text(c,104,1011,q,26,MUT,False)
def visual(c,s,t,l):
    k=s['k'];n=LS.index(l);x0,y0,w,h=880,215,930,690;num=lambda v:v if l=='en' else v.replace('.',',')
    def card(i,gap,st,fn):
        p=ease((t-st-i*gap)/.6)
        if p>0:c.push_group();fn();c.pop_group_to_source();c.paint_with_alpha(p)
    if k=='line':
        P=s['pts'];lo,hi=s['y'];xa,xb=P[0][0],s.get('xmax',P[-1][0]);u=s.get('unit',['','']);X=lambda v:x0+100+(v-xa)/(xb-xa)*(w-160);Y=lambda v:y0+h-60-(v-lo)/(hi-lo)*(h-120)
        for i in range(5):v=lo+(hi-lo)*i/4;box(c,x0+90,Y(v),w-90,2,GRY,.25);text(c,x0+75,Y(v)+9,num(u[0]+f'{v:g}'+u[1]),26,GRY,False,an='r')
        for q in s.get('ticks',[]):text(c,X(q[0]),y0+h,q[1+n],28,GRY,False,an='c')
        a,b=s.get('from',0),s.get('to',len(P)-1);p=a+(b-a)*sm((t-.8)/2.6);g=[(X(P[0][0]),Y(P[0][1]))]
        for i in range(1,len(P)):
            f=min(1,p-i+1)
            if f>0:g.append((X(P[i-1][0]+(P[i][0]-P[i-1][0])*f),Y(P[i-1][1]+(P[i][1]-P[i-1][1])*f)))
        if s.get('forecast'):c.set_dash([22,14])
        poly(c,g,RED,1,9);c.set_dash([]);dot(c,*g[-1],14,RED)
        for m in s.get('mark',[]):
            if p>=m-.02:
                x,y=X(P[m][0]),Y(P[m][1]);up=(m==0 or P[m][1]>=P[m-1][1]) and (m==len(P)-1 or P[m][1]>=P[m+1][1]) or m in(0,len(P)-1);dot(c,x,y,17,INK);dot(c,x,y,9,SAN);text(c,min(max(x,x0+170),x0+w-80),y+(-38 if up else 74),num(P[m][2]),54,INK,an='c')
    elif k=='bars':
        d=s['rows'];m=max(r[2] for r in d);rh=min(250,620/len(d));text(c,x0,y0+30,s['unit'][n],32,GRY,False,mw=w)
        for i,r in enumerate(d):p=ease((t-.7-i*.6)/1.2);y=y0+100+i*rh;text(c,x0,y,r[n],38,INK,False,mw=w);bw=(w-250)*r[2]/m*p;bh=min(110,rh-90);box(c,x0,y+20,max(5,bw),bh,RED if i==len(d)-1 else TEAL);text(c,x0+bw+22,y+20+bh*.5+22,num(r[3]),min(64,bh),RED if i==len(d)-1 else INK,al=p,mw=225)
    elif k=='dots':
        for i in range(s['of']):p=ease((t-.5-i*.018)/.4);dot(c,x0+130+(i%10)*68,y0+40+(i//10)*68,24*p,SIG if i<s['n'] else (.17,.31,.34))
    elif k=='big':p=ease((t-.5)/.8);text(c,x0+w/2,y0+h/2+60,num(s['num']),250,SAN,an='c',al=p,mw=w);box(c,x0+w/2-200*p,y0+h/2+120,400*p,10,SIG)
    elif k=='sides':
        for i,r in enumerate(s['sides']):
            X=x0-30+i*495
            def f():box(c,X,y0+20,470,600,CARD);box(c,X,y0+20,470,14,SAN if i else SIG);put(c,X+34,y0+70,r[n],50,410,SAN if i else SIG,125);put(c,X+34,y0+210,r[2+n],42,404,PAP,390,False)
            card(i,2.6,1.2,f)
    elif k=='list':
        rh=min(205,680/len(s['items']))
        for i,r in enumerate(s['items']):
            y=y0+70+i*rh
            def f():dot(c,x0+50,y+60,46,RED);text(c,x0+50,y+81,str(i+1),58,PAP,an='c');put(c,x0+140,y+60,r[n],52,w-150,INK,rh-20,mid=True)
            card(i,1.2,1,f)
    elif k=='steps':
        d=s['items'];rh=min(235,700/len(d));bh=rh-85
        for i,r in enumerate(d):
            y=y0+i*rh;cur=i==s.get('now',-1);p=ease((t-.5-i*.5)/.6);box(c,x0+80,y,(w-160)*p,bh,SIG if cur else (.16,.33,.37));text(c,x0+w/2,y+bh/2+20,r[n],56,INK if cur else PAP,an='c',al=p,mw=w-220)
            if i<len(d)-1 and p>.9:
                for j in range(3):q=(t*.6+j/3)%1;v=y+bh+6+q*52;poly(c,[(x0+w/2-26,v),(x0+w/2,v+18),(x0+w/2+26,v)],SAN,math.sin(q*math.pi),8)
UI={'en':dict(w='THE WEEK EXPLAINED',e='Every source is linked in the description. See an error? Tell us in the comments and we will correct it.',a='Made with AI from the linked sources. This is news, not advice.',k=['KNOWN','CLAIMED','UNKNOWN'],h=['TITLE','DESCRIPTION','CHAPTERS','SOURCES','TAGS','COMMENT TO PIN'],i='Intro'),'es':dict(w='LA SEMANA EXPLICADA',e='Todas las fuentes están en la descripción. ¿Ves un error? Dilo en los comentarios y lo corregimos.',a='Hecho con ayuda de IA. Una persona aprueba cada video. Esto es información, no un consejo.',k=['SE SABE','SE AFIRMA','NO SE SABE'],h=['TÍTULO','DESCRIPCIÓN','CAPÍTULOS','FUENTES','ETIQUETAS','COMENTARIO PARA FIJAR'],i='Introducción')}
BC={}
def frame(l,T,j=None):
    if j is None:j=max(0,min(len(S)-1,int(np.searchsorted(ST,T+1e-6,side='right'))-1))
    s=S[j];k=s['k'];t=T-ST[j];d=D[j];lt=k in LIGHT;n=LS.index(l);u=UI[l];x=s['t'][l];full=k in('map','scene');fg=INK if lt else PAP
    if k=='map':a,c=drawmap(l,s,t,d);panel(c,s,l,t)
    elif k=='scene':import scenes;a=np.zeros((H,W,4),np.uint8);a[:]=255;c=on(a);box(c,0,0,W,H,INK);c.save();getattr(scenes,s['fn'])(c,t,d,l);c.restore();panel(c,s,l,t)
    else:
        if (l,j) not in BC:
            BC.clear();z,c=surf(W,H,SIG if k=='chapter' else PAP if lt else INK)
            if k=='text':put(c,210,H/2,x,96,1500,PAP,620,mid=True)
            elif k in('line','bars','dots','big','list','sides','steps'):put(c,110,560,x,62,680,fg,640,mid=True)
            BC[(l,j)]=arr(z).copy()
        a=BC[(l,j)].copy();c=on(a)
        if k=='chapter':q=ease(t/.7);text(c,190-60*(1-q),760,str(CHAP[j][0]),640,INK,al=q);put(c,760,H/2,x,150,1080,INK,500,mid=True);return a
        if k=='title':logo(c,300,400,150,ease(t));put(c,560,250,x,108,1230,PAP,430);text(c,566,790,u['w'],50,SAN,al=ease((t-1)/.6));text(c,566,860,J['date'][l],38,MUT,False,al=ease((t-1.4)/.6))
        elif k=='end':logo(c,W/2,300,130,ease(t));text(c,W/2,560,'MERIDIAN 74',110,an='c');put(c,260,600,x,52,1400,SAN,al='c');put(c,260,740,u['e'],38,1400,PAP,hv=False,al='c');put(c,260,900,u['a'],32,1400,MUT,hv=False,al='c')
        elif k=='know':
            put(c,110,150,x,60,1700,PAP,170)
            for i,r in enumerate(s['rows']):
                q=ease((t-1.5-i*3.4)/.7);Y=340+i*215
                if q>0:c.push_group();box(c,110,Y,1700,190,CARD);box(c,110,Y,400,190,[(.10,.42,.40),(.55,.36,.05),(.35,.39,.41)][i]);text(c,310,Y+112,u['k'][i],44,PAP,an='c',mw=360);put(c,560,Y+95,r[n],48,1200,PAP,160,False,mid=True);c.pop_group_to_source();c.paint_with_alpha(q)
        else:visual(c,s,t,l)
    if full:g=C.LinearGradient(0,0,0,150);g.add_color_stop_rgba(0,*INK,.85);g.add_color_stop_rgba(1,*INK,0);c.set_source(g);c.rectangle(0,0,W,150);c.fill()
    logo(c,92,72,24,1,fg);text(c,134,84,'MERIDIAN 74',30,fg);q=CHAP[j]
    if q[0]:text(c,1828,84,f"{q[0]}  {q[1]['t'][l]}",30,RED if lt else SAN,an='r')
    if src(s,l) and not full:text(c,110,1010,src(s,l),28,GRY if lt else MUT,False,mw=1700)
    box(c,0,H-10,W,10,(.5,.58,.58),.35);box(c,0,H-10,W*T/TOT,10,SIG)
    if t<.35 and j and S[j-1]['k']!='chapter':box(c,0,0,W,H,PAP if lt else INK,(1-ease(t/.35))*.9)
    return a
def music(fn):
    N=int((TOT+6)*R);B=np.zeros((N,2),np.float32);sp=lambda d:np.arange(int(d*R))/R;tau=2*np.pi;fq=lambda m:440*2**((m-69)/12);C1={};C2={};rg=np.random.default_rng(int(J['seed']));calm=J.get('mood')=='calm'
    def add(x,t,g,p=0):i=int(t*R);x=x[:max(0,N-i)];B[i:i+len(x),0]+=x*g*(1-max(p,0));B[i:i+len(x),1]+=x*g*(1+min(p,0))
    def pad(m):
        if m not in C1:t=sp(5);C1[m]=sum(np.sin(tau*fq(m)*(1+q)*k*t+q*900)/k**2.2 for q in(-.0025,0,.003) for k in(1,2,3))*np.minimum(t/1.1,1)*np.minimum((5-t)/1.2,1)
        return C1[m]
    def pluck(m):
        if m not in C2:t=sp(1.4);C2[m]=sum(np.sin(tau*fq(m)*k*t)*np.exp(-t*(2.6+2.4*k))/k**1.5 for k in(1,2,3,4))*np.minimum(t/.004,1)
        return C2[m]
    t=sp(.4);kick=np.sin(tau*(46*t+3.4*(1-np.exp(-t*26))))*np.exp(-t*10);t=sp(2.6);boom=np.sin(tau*(37*t+4*(1-np.exp(-t*6))))*np.exp(-t*1.9);key=int(rg.integers(-3,4));minor=[(50,57,65),(46,53,62),(53,57,60),(48,55,64),(45,52,60),(55,58,62)];major=[(53,57,60),(48,55,64),(50,57,65),(55,59,62),(57,60,64)];nc=CHAP[-1][0];prog=[[(minor if q<nc else major)[i] for i in rg.permutation(5)[:4]] for q in range(nc+1)];x=0;i=0
    while x<TOT-3:
        ch=CHAP[int(np.searchsorted(ST,x+1e-6,side='right'))-1][0];q=[m+key for m in prog[ch][i%4]];en=1 if calm else [1,2,3,2,4,2,3,2,3][ch%9];add(pad(q[0]-12),x,.10);[add(pad(m),x,.045,(m%3-1)*.4) for m in q];st=[0,2,1,.5,.5][en]
        for z in range(int(4/st)):
            if (z*7+i*3)%5<en:add(pluck([*q,q[1]+12][(z*(1+i%3))%4]+12),x+z*st,.10,.5 if z%2 else -.5)
        if en>2 and x<TOT-12:[add(kick,x+z,.20) for z in range(4)]
        x+=4;i+=1
    [add(boom,ST[j],.3 if calm else .6) for j,s in enumerate(S) if s['k'] in('chapter','title')]
    B=B[:int(TOT*R)];v=np.arange(len(B))/R;B=np.tanh(B*np.minimum(np.minimum(v/.5,1),(TOT-v)/4)[:,None]*1.1);B/=abs(B).max()*1.1;w=wave.open(fn,'wb');w.setparams((2,2,R,0,'NONE',''));w.writeframes((B*32767).astype('<i2').tobytes());w.close()
def render(l):
    cv2.setNumThreads(1);f=f'{OUT}/The Week Explained {NAME[l]}.mp4';p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgra','-s',f'{W}x{H}','-r',str(F),'-i','-','-i','m.wav','-af','loudnorm=I=-15:TP=-1.5:LRA=11','-c:v','libx264','-preset','veryfast','-crf','20','-threads','1','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-ar','48000','-t',str(TOT),'-movflags','+faststart',f+'.tmp.mp4'],stdin=subprocess.PIPE)
    for q in range(int(TOT*F)):p.stdin.write(np.ascontiguousarray(frame(l,q/F)).tobytes())
    p.stdin.close();assert p.wait()==0;os.rename(f+'.tmp.mp4',f)
def thumb(l):
    m=J['thumb'];s={'box':m['box'],'hi':m.get('hi',[]),'t':{'en':'','es':''}};a=cv2.warpAffine(mapbase(s),np.float32([[1/K,0,0],[0,1/K,0]]),(W,H));c=on(a)
    if m.get('fn'):import scenes;c.save();getattr(scenes,m['fn'])(c,4,8,l);c.restore()
    g=C.LinearGradient(0,0,1500,0);[g.add_color_stop_rgba(p,*INK,q) for p,q in((0,.97),(.6,.9),(1,0))];c.set_source(g);c.paint();b=m['text'][l];text(c,90,390,b[0],330,SAN,mw=1150);[text(c,96,640+i*200,v,160,mw=1050) for i,v in enumerate(b[1:3])];logo(c,150,985,42);text(c,215,1004,'MERIDIAN 74',50);cv2.imwrite(f'{OUT}/Thumbnail {NAME[l]}.jpg',cv2.resize(a[:,:,:3],(1280,720),interpolation=cv2.INTER_AREA),[1,92])
def words(l):
    u=UI[l];y=J['yt'][l];h=u['h'];ch=['0:00 '+u['i']]+[f"{int(ST[j])//60}:{int(ST[j])%60:02} {s['t'][l]}" for j,s in enumerate(S) if s['k']=='chapter']
    if len(y['title'])>100:WARN.add('YOUTUBE TITLE OVER 100: '+y['title'])
    so='\n'.join(f'{a}: {b}' for a,b in J['sources']);open(f'{OUT}/Upload text {NAME[l]}.txt','w',encoding='utf-8').write(f"{h[0]}\n{y['title']}\n\n{h[1]}\n{y['intro']}\n\n{h[2]}\n"+'\n'.join(ch)+f"\n\n{h[3]}\n{so}\n\n{u['e']}\n{u['a']}\n\n{h[4]}\n{y['tags']}\n\n{h[5]}\n{y['pin']}\n")
bad=[f"shot {i+1}: unknown kind {s['k']}" for i,s in enumerate(S) if s['k'] not in KINDS]+[f"shot {i+1}: no source" for i,s in enumerate(S[:-1]) if s['k'] not in('chapter','title') and not s.get('src')]
if bad:sys.exit('\n'.join(bad))
for l in LS:thumb(l);words(l)
if MODE=='check':
    for l in LS:
        v=[cv2.resize(frame(l,ST[j]+D[j]*.88,j)[:,:,:3],(480,270),interpolation=cv2.INTER_AREA) for j in range(len(S))]
        while len(v)%5:v.append(v[-1]*0)
        g=[np.hstack(v[i:i+5]) for i in range(0,len(v),5)]
        for i in range(0,len(g),5):cv2.imwrite(f'check_{l}_{i//5+1}.jpg',np.vstack(g[i:i+5]))
    print(f'{len(S)} shots, {TOT/60:.2f} minutes. Aim for 8 to 10 minutes.');print('\n'.join(sorted(WARN)) or 'No layout warnings.')
else:
    music('m.wav');P=[Process(target=render,args=(l,)) for l in LS];[p.start() for p in P];[p.join() for p in P];sys.exit('RENDER FAILED') if any(p.exitcode for p in P) else print('DONE',TOT)
