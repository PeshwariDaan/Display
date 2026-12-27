"""Draws the Kindle 4 home display screens. 800x600 landscape, 16 greys."""
import io, math, os, datetime as dt
from PIL import Image, ImageDraw, ImageFont, ImageOps
from zoneinfo import ZoneInfo
W,H,S=800,600,3
F=os.path.join(os.path.dirname(os.path.abspath(__file__)),'fonts','')
def font(sz,w='Medium',disp=False): return ImageFont.truetype(F+('InterDisplay-' if disp else 'Inter-')+w+'.otf',sz)
BLACK,DARK,MID,WHITE=0,68,136,255

def icon(kind,size):
    n=size*S; im=Image.new('L',(n,n),255); d=ImageDraw.Draw(im); u=n/100; lw=int(6*u)
    def sun(cx,cy,r):
        for a in range(0,360,45):
            c,s=math.cos(math.radians(a)),math.sin(math.radians(a))
            d.line([(cx+c*r*1.4)*u,(cy+s*r*1.4)*u,(cx+c*r*1.85)*u,(cy+s*r*1.85)*u],fill=0,width=lw)
        d.ellipse([(cx-r)*u,(cy-r)*u,(cx+r)*u,(cy+r)*u],fill=255,outline=0,width=lw)
    def cloud(y):
        def blob(g,col):
            for cx,cy,r in((30,58,17),(50,45,23),(71,57,18)):
                d.ellipse([(cx-r-g)*u,(cy+y-r-g)*u,(cx+r+g)*u,(cy+y+r+g)*u],fill=col)
            d.rounded_rectangle([(13-g)*u,(50+y-g)*u,(89+g)*u,(75+y+g)*u],radius=(12+g)*u,fill=col)
        blob(0,0); blob(-6,221)
    def moon(cx,cy,r):
        d.ellipse([(cx-r)*u,(cy-r)*u,(cx+r)*u,(cy+r)*u],fill=0)
        d.ellipse([(cx-r*.35)*u,(cy-r*1.25)*u,(cx+r*1.5)*u,(cy+r*.6)*u],fill=255)
    if kind is None: pass
    elif kind=='sun': sun(50,50,22)
    elif kind=='moon': moon(48,50,32)
    elif kind=='partly-night': moon(66,30,22); cloud(10)
    elif kind=='fog':
        cloud(-14)
        for y in(74,88): d.line([18*u,y*u,82*u,y*u],fill=0,width=lw)
    elif kind=='thunder':
        cloud(-14); d.polygon([(x*u,y*u) for x,y in((54,62),(38,82),(49,82),(43,98),(63,76),(52,76),(60,62))],fill=0)
    elif kind=='partly': sun(66,32,15); cloud(10)
    elif kind=='cloud': cloud(0)
    elif kind=='rain':
        cloud(-14)
        for x in(30,50,70): d.line([x*u,70*u,(x-7)*u,90*u],fill=0,width=int(7*u))
    elif kind=='snow':
        cloud(-14)
        for x,y in((28,74),(50,74),(72,74),(39,90),(61,90)): d.ellipse([(x-4.5)*u,(y-4.5)*u,(x+4.5)*u,(y+4.5)*u],fill=0)
    return im.resize((size,size),Image.LANCZOS)

class Screen:
    def __init__(s): s.im=Image.new('L',(W,H),255); s.d=ImageDraw.Draw(s.im)
    def t(s,x,y,txt,f,fill=0,a='ls'): s.d.text((x,y),txt,font=f,fill=fill,anchor=a)
    def fit(s,txt,maxw,sz,w):
        low=max(22,int(sz*.8))
        while font(sz,w).getlength(txt)>maxw and sz>low: sz-=1
        f=font(sz,w)
        if f.getlength(txt)>maxw:
            while f.getlength(txt+'…')>maxw: txt=txt[:-1]
            txt+='…'
        return txt,f
    def footer(s,mid,l='Day before',r='Next day'):
        s.d.line([0,540,W,540],fill=0,width=2); f=font(23,'Medium')
        y=570
        s.d.polygon([(32,y),(48,y-10),(48,y+10)],fill=0); s.t(60,y,l,f,a='lm')
        s.d.polygon([(768,y),(752,y-10),(752,y+10)],fill=0); s.t(740,y,r,f,a='rm')
        w=f.getlength(mid); x=(W-w-30)/2
        s.d.rounded_rectangle([x,y-10,x+20,y+10],radius=4,fill=0); s.t(x+32,y,mid,f,a='lm')
    def png(s,rotate=0):
        im=s.im.point(lambda v:round(v/17)*17)
        if rotate: im=im.rotate(rotate,expand=True)
        b=io.BytesIO(); im.save(b,'PNG'); return b.getvalue()

def clock(t): return t.strftime('%I:%M').lstrip('0'), t.strftime('%p').lower()
NOWX=dict(icon=None,text='No weather',temp='–',hi='–',lo='–')
def when(t): return 'All day' if t is None else t.strftime('%I:%M').lstrip('0')+' '+t.strftime('%p').lower()

def today(now,wx,events,nz,phone,empty='Nothing on'):
    wx=wx or NOWX; nz=nz or NOWX
    """now: UK time with timezone. nz: Rotorua weather. phone: list of (count, one, many)."""
    s=Screen(); tm,ap=clock(now); f=font(136,'Bold',True)
    # left: home
    s.t(30,136,tm,f); s.t(30+f.getlength(tm)+10,136,ap,font(40,'SemiBold'))
    n,g=s.fit(f'{now:%A} {now.day} {now:%B}',466,42,'Bold'); s.t(34,200,n,g)
    s.d.line([34,226,486,226],fill=MID,width=2)
    s.im.paste(icon(wx['icon'],112),(30,232))
    f=font(98,'Bold',True); big=f"{wx['temp']}°"; s.t(166,328,big,f)
    x=max(366,166+f.getlength(big)+20); g=font(27,'Medium')
    s.t(x,284,f"High {wx['hi']}°",g); s.t(x,322,f"Low {wx['lo']}°",g)
    n,g=s.fit(wx['text'],452,34,'SemiBold'); s.t(34,380,n,g)
    # right: New Zealand
    s.d.rectangle([520,0,W,399],fill=0); cx=660
    s.t(cx,50,'Rotorua',font(38,'Bold'),fill=255,a='ms'); s.t(cx,82,'Bay of Plenty, NZ',font(24,'Medium'),fill=255,a='ms')
    n=now.astimezone(ZoneInfo('Pacific/Auckland')); tm,ap=clock(n); f=font(76,'Bold',True); g=font(30,'SemiBold')
    x=cx-(f.getlength(tm)+6+g.getlength(ap))/2
    s.t(x,170,tm,f,fill=255); s.t(x+f.getlength(tm)+6,170,ap,g,fill=255)
    s.t(cx,212,f'{n:%A}',font(30,'SemiBold'),fill=255,a='ms')
    s.d.line([556,234,764,234],fill=MID,width=2)
    s.im.paste(ImageOps.invert(icon(nz['icon'],100)),(552,240))
    s.t(712,318,f"{nz['temp']}°",font(66,'Bold',True),fill=255,a='ms')
    n,g=s.fit(nz['text'],240,28,'SemiBold'); s.t(cx,370,n,g,fill=255,a='ms')
    s.d.line([0,400,W,400],fill=0,width=2)
    # small today list | phone
    s.d.line([430,418,430,524],fill=MID,width=2); h=font(22,'Bold')
    s.t(34,438,'Today',h)
    if len(events)>2: s.t(410,438,f'+{len(events)-2} more',font(22,'Medium'),a='rs')
    if not events: s.t(34,476,empty,font(26,'Medium'))
    for i,(t,e) in enumerate(events[:2]):
        y=476+i*38; f=font(26,'Bold'); s.t(34,y,when(t),f); e,g=s.fit(e,250,26,'Medium'); s.t(158,y,e,g)
    s.t(456,438,'Your phone',h)
    if phone:
        for i,(c,one,many) in enumerate(phone[:2]):
            y=476+i*38; s.d.ellipse([456,y-24,486,y+6],fill=0); s.t(471,y-9,str(c) if c<10 else '9+',font(20 if c<10 else 16,'Bold'),fill=255,a='mm')
            s.t(498,y,one if c==1 else many,font(26,'SemiBold'))
    elif phone is None: s.t(456,476,'Not connected',font(26,'Medium'))
    else: s.t(456,476,'No new notifications',font(26,'Medium'))
    s.footer('Week'); return s

def day(date,label,wx,events):
    wx=wx or NOWX
    s=Screen(); s.t(34,72,label,font(54,'Bold')); s.t(34,116,f'{date:%A} {date.day} {date:%B}' if label in('Tomorrow','Yesterday','Today') else f'{date.day} {date:%B}',font(32,'Medium'))
    s.im.paste(icon(wx['icon'],104),(500,16)); s.t(766,66,f"{wx['hi']}°",font(56,'Bold',True),a='rs')
    s.t(766,108,wx['text'],font(26,'SemiBold'),a='rs')
    s.d.line([34,144,766,144],fill=0,width=3)
    if not events: s.t(34,230,'Nothing on',font(48,'Bold'))
    for i,(t,n) in enumerate(events[:4]):
        y=214+i*88; f=font(42,'Bold'); s.t(34,y,when(t),f); n,g=s.fit(n,500,42,'Medium'); s.t(262,y,n,g)
        if i<min(len(events),4)-1: s.d.line([34,y+30,766,y+30],fill=MID,width=1)
    if len(events)>4: s.t(766,522,f'+{len(events)-4} more',font(24,'Medium'),a='rs')
    s.footer('Back to today'); return s

def week(start,days,today_):
    s=Screen(); rh=540/len(days)
    for i,(wx,ev) in enumerate(days):
        wx=wx or NOWX
        y=i*rh; c=y+rh/2; dte=start+dt.timedelta(i); inv=dte==today_
        if inv: s.d.rectangle([0,y,W,y+rh],fill=0)
        elif i>0: s.d.line([34,y,766,y],fill=MID,width=1)
        col=255 if inv else 0
        s.t(34,c,'Today' if inv else f'{dte:%a} {dte.day}',font(34,'Bold'),fill=col,a='lm')
        ic=icon(wx['icon'],64)
        if inv: s.d.rounded_rectangle([184,c-35,254,c+35],radius=10,fill=255)
        s.im.paste(ic,(187,int(c-32)))
        s.t(334,c,f"{wx['hi']}°",font(34,'Bold'),fill=col,a='rm')
        if ev:
            t,n=ev[0]; txt=f'{when(t)}  {n}'+(f'  +{len(ev)-1}' if len(ev)>1 else ''); txt,g=s.fit(txt,398,30,'SemiBold'); s.t(368,c,txt,g,fill=col,a='lm')
        else: s.t(368,c,'–',font(30,'Medium'),fill=col,a='lm')
    s.footer('Back to today','Week before','Next week'); return s

