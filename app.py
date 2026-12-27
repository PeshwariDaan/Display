"""Mum's Kindle display - made by Danielogic.

Collects weather, calendar and phone counts, and draws them for a sideways Kindle 4.
Settings come from environment variables (see README.md). Nothing private is in this code.
"""
import datetime as dt, hmac, os, threading, time
from zoneinfo import ZoneInfo
import icalendar, recurring_ical_events, requests
from flask import Flask, Response, abort, request
import screens

HOME=ZoneInfo('Europe/London')
PLACES={'home':(55.83,-4.05),'wellington':(-41.29,174.78)}   # Viewpark; Wellington NZ
PASSWORD=os.environ.get('DISPLAY_PASSWORD','')
CALENDAR_URL=os.environ.get('CALENDAR_URL','')
PHONE_LABELS={'calls':('missed call','missed calls'),'messages':('new message','new messages'),
              'whatsapp':('WhatsApp','WhatsApps'),'other':('other alert','other alerts')}
PHONE_TIMEOUT=60*60
app=Flask(__name__); app.config['MAX_CONTENT_LENGTH']=2048

class Cached:
    """Keeps the last good answer for a while if the internet drops."""
    def __init__(s,load,fresh,keep): s.load,s.fresh,s.keep=load,fresh,keep; s.value=None; s.good=s.tried=0; s.lock=threading.Lock()
    def get(s):
        with s.lock:
            now=time.time()
            if now-s.good>s.fresh and now-s.tried>60:
                s.tried=now
                try: s.value=s.load(); s.good=now
                except Exception as e: app.logger.warning('refresh failed: %s',type(e).__name__)  # never log addresses
            return s.value if s.good and now-s.good<s.keep else None

def describe(code,day=True):
    for codes,icon,text in (((0,),'sun','Sunny'),((1,),'sun','Mostly sunny'),((2,),'partly','Sunny spells'),((3,),'cloud','Cloudy'),
        ((45,48),'fog','Fog'),((51,53,55,56,57),'rain','Drizzle'),((61,66),'rain','Light rain'),((63,),'rain','Rain'),((65,67),'rain','Heavy rain'),
        ((71,73,75,77),'snow','Snow'),((80,81),'rain','Showers'),((82,),'rain','Heavy showers'),((85,86),'snow','Snow showers'),((95,96,97,99),'thunder','Thunder')):
        if code in codes:
            if not day: icon,text={0:('moon','Clear'),1:('moon','Mostly clear'),2:('partly-night','Some cloud')}.get(code,(icon,text))
            return icon,text
    return 'cloud','Cloudy'

def load_weather(place):
    lat,lon=PLACES[place]
    r=requests.get('https://api.open-meteo.com/v1/forecast',timeout=15,params=dict(latitude=lat,longitude=lon,timezone='auto',past_days=7,forecast_days=14,
        current='temperature_2m,weather_code,is_day',daily='weather_code,temperature_2m_max,temperature_2m_min'))
    r.raise_for_status(); return parse_weather(r.json())
def parse_weather(j):
    n=lambda v:'–' if v is None else int(v+(.5 if v>=0 else -.5))
    c=j['current']; i,t=describe(c['weather_code'],bool(c['is_day'])); days={}; d=j['daily']
    for day,code,hi,lo in zip(d['time'],d['weather_code'],d['temperature_2m_max'],d['temperature_2m_min']):
        if code is None: continue
        a,b=describe(code); days[dt.date.fromisoformat(day)]=dict(icon=a,text=b,hi=n(hi),lo=n(lo),temp=n(hi))
    return dict(now=dict(icon=i,text=t,temp=n(c['temperature_2m'])),days=days)

def load_calendar():
    r=requests.get(CALENDAR_URL,timeout=15); r.raise_for_status(); return icalendar.Calendar.from_ical(r.content)

weather={p:Cached(lambda p=p:load_weather(p),15*60,3*3600) for p in PLACES}
calendar=Cached(load_calendar,3*60,24*3600)
phone={'at':0,'counts':{}}

def events_on(cal,date):
    """[(start time or None for all day, title, end)] in order."""
    if cal is None: return []
    start=dt.datetime.combine(date,dt.time(),HOME); stop=dt.datetime.combine(date+dt.timedelta(1),dt.time(),HOME); out=[]
    for e in recurring_ical_events.of(cal,skip_bad_series=True).between(start,stop):
        if str(e.get('STATUS','')).upper()=='CANCELLED': continue
        a=e['DTSTART'].dt; b=e['DTEND'].dt if 'DTEND' in e else a; name=' '.join(str(e.get('SUMMARY','')).split()) or 'Busy'
        if not isinstance(a,dt.datetime): out.append((start,None,name,stop)); continue
        a,b=[(x if x.tzinfo else x.replace(tzinfo=HOME)).astimezone(HOME) for x in (a,b)]
        if b<=start and a<start: continue
        out.append((a,None if a<start else a.time(),name,b))
    out.sort(key=lambda x:(x[1] is not None,x[0],x[2])); return [(t,n,b) for _,t,n,b in out]

def render(view,offset,now):
    today=now.date(); home=weather['home'].get(); days=home['days'] if home else {}; cal=calendar.get() if CALENDAR_URL else None
    ev=lambda d:[(t,n) for t,n,_ in events_on(cal,d)]
    if view=='week':
        s=today+dt.timedelta(7*offset)
        return screens.week(s,[(days.get(s+dt.timedelta(i)),ev(s+dt.timedelta(i))) for i in range(7)],today)
    if view=='day' and offset:
        d=today+dt.timedelta(offset); return screens.day(d,{1:'Tomorrow',-1:'Yesterday'}.get(offset,f'{d:%A}'),days.get(d),ev(d))
    every=events_on(cal,today); left=[(t,n) for t,n,end in every if end>now or t is None]
    nz=weather['wellington'].get()
    wx=dict(days.get(today) or screens.NOWX,**home['now']) if home else None
    fresh=time.time()-phone['at']<PHONE_TIMEOUT
    counts=[(phone['counts'][k],*PHONE_LABELS[k]) for k in PHONE_LABELS if phone['counts'].get(k)] if fresh else None
    empty='Calendar not connected' if cal is None else 'Nothing else today' if every else 'Nothing on'
    return screens.today(now,wx,left,nz and nz['now'],counts,empty)

@app.before_request
def check():
    if request.path=='/healthz': return
    if len(PASSWORD)<12: abort(503,'Set DISPLAY_PASSWORD to at least 12 characters.')
    a=request.authorization
    if not(a and a.type=='basic' and hmac.compare_digest((a.password or '').encode(),PASSWORD.encode())):
        return Response('Password needed',401,{'WWW-Authenticate':'Basic realm="display"'})

@app.get('/healthz')
def healthz(): return 'ok'

@app.get('/screen.png')
def screen():
    view=request.args.get('view','today'); offset=request.args.get('offset',0,type=int); rotate=request.args.get('rotate',0,type=int)
    if view not in('today','day','week') or rotate not in(0,90,270): abort(400)
    lim=8 if view=='week' else 60; offset=max(-lim,min(lim,offset))
    png=render(view,offset,dt.datetime.now(HOME)).png(rotate)
    return Response(png,mimetype='image/png',headers={'Cache-Control':'no-store'})

@app.post('/phone')
def phone_update():
    """Accepts counts only, e.g. {"messages":2,"calls":1}. Names and message text are refused."""
    j=request.get_json(silent=True)
    if not isinstance(j,dict) or any(k not in PHONE_LABELS or type(v) is not int or not 0<=v<=999 for k,v in j.items()): abort(400)
    phone.update(at=time.time(),counts=j); return '',204

@app.get('/')
def preview():
    return '''<!doctype html><meta name=viewport content="width=device-width"><title>Mum's Kindle</title>
<style>body{margin:0;background:#3a3a3a;color:#fff;font:18px system-ui;text-align:center;padding:16px}img{width:min(100%,800px);aspect-ratio:4/3;background:#fff}button{font:inherit;padding:12px 20px;margin:12px 4px}</style>
<img id=i alt="Kindle screen"><br><button onclick="go(-1)">&#9664;</button><button onclick="mid()">Middle button</button><button onclick="go(1)">&#9654;</button><p>Preview - made by Danielogic
<script>let v='today',o=0;const show=()=>i.src=`/screen.png?view=${v}&offset=${o}&t=${Date.now()}`;
function go(n){o+=n;if(v!='week')v=o?'day':'today';show()}function mid(){if(v=='today')v='week';else v='today';o=0;show()}show();setInterval(show,60000)</script>'''
