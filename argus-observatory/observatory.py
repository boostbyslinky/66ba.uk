#!/usr/bin/env python3
"""Argus Energy Observatory — read-only companion to Vigil."""
import datetime as dt, json, math, os, sys, time, threading, logging
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlencode, urlsplit, parse_qs
from zoneinfo import ZoneInfo
sys.dont_write_bytecode = True
sys.path.insert(0, '/opt/vigil')
import vigil

TZ=ZoneInfo('Europe/London')
UTC=dt.timezone.utc
CAPACITY=27.0
P=vigil.NETZERO_PREFIX
RATE=os.environ.get('OBS_OCTOPUS_RATE_PREFIX','sensor.octopus_energy_electricity_REPLACE_ME_')
RESERVE='number.front_garden_tesla_powerwall_backup_reserve'
HIST={**vigil.NETZERO_ENTITIES,'battery_power':P+'battery_power','stamp':vigil.NETZERO_TIMESTAMP,'rate':RATE+'current_rate','standing':RATE+'current_standing_charge','off_peak':'binary_sensor.'+RATE.removeprefix('sensor.')+'off_peak'}
ARCHIVE=Path(os.environ.get('OBS_STATE','/var/lib/argus-observatory'))/'days.json'
ROOT=Path(__file__).resolve().parent
LOCK=threading.Lock()
LIVE={'status':'starting'}
DAYS={}
CHARTS={}
START=time.monotonic()
LOG=logging.getLogger('observatory')
def now(): return dt.datetime.now(UTC)
def stamp(v):
    try: return dt.datetime.fromisoformat(v.replace('Z','+00:00')).timestamp()
    except (ValueError,TypeError,AttributeError): return None
def num(v):
    try:
        x=float(v)
        return x if math.isfinite(x) else None
    except (ValueError,TypeError): return None
def value(s,unit=None):
    if not s or (unit and s.get('attributes',{}).get('unit_of_measurement')!=unit): return None
    return num(s.get('state'))
def power(s):
    if not s: return None
    u=s.get('attributes',{}).get('unit_of_measurement')
    v=value(s)
    return None if v is None or u not in ('W','kW') else v/(1000 if u=='W' else 1)
def status_unit(name):
    # Read service state without invoking service control.
    import subprocess
    return subprocess.run(['systemctl','is-active',name],capture_output=True,text=True,timeout=3).stdout.strip()
def live_once(ha,cfg):
    states={s['entity_id']:s for s in ha.states()}
    class Cached:
        def states(self): return list(states.values())
    source, readings, detail=vigil.source_snapshot(Cached(),cfg)
    vals={r:(None if isinstance(v,vigil.Fault) else v[0]) for r,v in readings.items()}
    bp=power(states.get(P+'battery_power' if source=='netzero' else vigil.POWERWALL_PREFIX+'battery_power')) if source!='fault' else None
    if source=='local' and bp is not None:
        age=vigil.report_age(states[vigil.POWERWALL_PREFIX+'battery_power'])
        if age is None or age>cfg.get('max_age_seconds',300) or age< -30: bp=None
    reserve=value(states.get(RESERVE),'%')
    if reserve is not None and not 0<=reserve<=100: reserve=None
    soc=vals['battery']
    usable=max(0,(soc-reserve)*CAPACITY/100) if soc is not None and reserve is not None else None
    rate=value(states.get(RATE+'current_rate'),'GBP/kWh')
    next_rate=value(states.get(RATE+'next_rate'),'GBP/kWh')
    nxt=states.get(RATE+'next_rate',{}).get('attributes',{}).get('start')
    cheap=states.get('binary_sensor.'+RATE.removeprefix('sensor.')+'off_peak',{}).get('attributes',{}).get('next_start')
    try:
        visible={d['uid'].lower() for d in vigil.VU(cfg['vu_key']).list()}
        dials={r:d['uid'].lower() in visible for r,d in cfg['dials'].items()}
    except vigil.Fault: dials={r:None for r in cfg['dials']}
    t=now()
    age= None
    if source=='netzero':
        st=stamp(states.get(vigil.NETZERO_TIMESTAMP,{}).get('state'))
        if st is not None: age=round(t.timestamp()-st)
    elif source=='local':
        ages=[vigil.report_age(states[d['entity']],t) for d in cfg['dials'].values()]
        known=[a for a in ages if a is not None]
        if known: age=round(min(known))
    return dict(status='ok' if source!='fault' else 'fault',source=source,detail=detail,updated=t.isoformat(),age=age,
        **vals,battery_power=bp,reserve=reserve,stored=soc*CAPACITY/100 if soc is not None else None,usable=usable,
        autonomy=usable/vals['home'] if usable is not None and vals['home'] is not None and vals['home']>0.05 else None,
        rate=rate,next_rate=next_rate,next_rate_at=nxt,next_cheap=cheap,standing=value(states.get(RATE+'current_standing_charge'),'GBP'),
        previous_cost=value(states.get(RATE+'previous_accumulative_cost'),'GBP'),
        previous_import=value(states.get(RATE+'previous_accumulative_consumption'),'kWh'),
        export_mode=states.get('select.front_garden_tesla_powerwall_energy_exports',{}).get('state'),
        local_available=all(states.get(d['entity'],{}).get('state') not in (None,'unknown','unavailable') for d in cfg['dials'].values()),
        dials=dials,vigil=status_unit('vigil'),vu=status_unit('vudials'),uptime=round(time.monotonic()-START),
        grid_status=states.get(P+'grid_status',{}).get('state') if source=='netzero' else ('active' if states.get('binary_sensor.'+vigil.POWERWALL_PREFIX.removeprefix('sensor.')+'grid_status',{}).get('state')=='on' else None),
        ev_power=power(states.get('sensor.ohme_epod_power_2')),
        ev_status=states.get('sensor.ohme_epod_status_2',{}).get('state'),
        irradiance=value(states.get('sensor.istrat291_solar_radiation'),'W/m²') if (stamp(states.get('sensor.istrat291_solar_radiation',{}).get('last_reported')) or 0)>t.timestamp()-900 else None)
def day_bounds(day):
    a=dt.datetime.combine(day,dt.time.min,TZ)
    return a, a+dt.timedelta(days=1)
def get_history(ha, start, end):
    path='/api/history/period/'+start.isoformat()+'?'+urlencode({'filter_entity_id':','.join(HIST.values()),'end_time':end.isoformat(),'minimal_response':'','no_attributes':''})
    raw=ha.get(path)
    inverse={v:k for k,v in HIST.items()}
    events=[]
    for series in raw:
        if not series: continue
        role=inverse.get(series[0].get('entity_id'))
        if not role: continue
        for r in series:
            t=stamp(r.get('last_changed') or r.get('last_updated'))
            v=(stamp(r.get('state')) if role=='stamp' else (1 if r.get('state')=='on' else 0 if r.get('state')=='off' else None) if role=='off_peak' else num(r.get('state')))
            if t is not None: events.append((t,role,v))
    return events

def integrate(events,start,end):
    # Step integration over recorder changes. Never bridge stale NetZero timestamps.
    a,b=start.timestamp(),end.timestamp()
    events=sorted(events,key=lambda x:x[0])
    state={}; totals={k:0.0 for k in ('solar','home','import','export','charge','discharge','cost','baseline','solar_direct','grid_home_est')}
    covered=cost_covered=0.; peak_solar=peak_home=None; night_energy=night_time=0.; export_ambiguous=False
    tariff={k:dict(seconds=0,home=0.,import_energy=0.,export_energy=0.,cost=0.,rate_seconds=0) for k in ('cheap','peak','unknown')}
    peak_import=peak_export=0.
    chart=[]; last=a; next_chart=a; soc_start=soc_end=None; last_good=None
    i=0
    while i<len(events) and events[i][0]<=a:
        _,k,v=events[i]; state[k]=v; i+=1
    while last<b:
        stop=min(b,events[i][0] if i<len(events) else b)
        if stop<last: stop=last
        s=state.get('stamp')
        core=all(state.get(k) is not None for k in ('solar','home','grid','battery','battery_power'))
        valid=core and s is not None and -30<=last-s<=180 and 0<=state['battery']<=100 and state['solar']>=0 and state['home']>=0
        good_end=min(stop,s+180) if valid else last
        seconds=max(0,good_end-last)
        if seconds:
            covered+=seconds; h=seconds/3600
            so,ho,g,bp=(state[k]/1000 for k in ('solar','home','grid','battery_power'))
            peak_import=max(peak_import,max(g,0)); peak_export=max(peak_export,max(-g,0))
            bucket=tariff['cheap' if state.get('off_peak')==1 else 'peak' if state.get('off_peak')==0 else 'unknown']
            bucket['seconds']+=seconds; bucket['home']+=ho*h; bucket['import_energy']+=max(g,0)*h; bucket['export_energy']+=max(-g,0)*h
            if state.get('rate') is not None:
                bucket['cost']+=max(g,0)*h*state['rate']; bucket['rate_seconds']+=seconds
            imp,exp=max(g,0),max(-g,0); charge,dis=max(-bp,0),max(bp,0)
            for k,v in [('solar',so),('home',ho),('import',imp),('export',exp),('charge',charge),('discharge',dis),('solar_direct',min(so,ho)),('grid_home_est',min(ho,max(0,imp-charge)))]: totals[k]+=v*h
            if exp>0.05 and dis>0.05: export_ambiguous=True
            peak_solar=so if peak_solar is None else max(peak_solar,so)
            peak_home=ho if peak_home is None else max(peak_home,ho)
            if dt.datetime.fromtimestamp(last,TZ).hour<5: night_energy+=ho*h; night_time+=seconds
            if soc_start is None: soc_start=state['battery']
            soc_end=state['battery']; last_good=good_end
            if state.get('rate') is not None:
                totals['cost']+=imp*h*state['rate']; totals['baseline']+=ho*h*state['rate']; cost_covered+=seconds
        while next_chart<stop:
            if next_chart>=last:
                chart.append([round(next_chart),*([round(state[k]/1000,3) for k in ('solar','home','grid','battery_power')]+[round(state['battery'],2)] if valid and next_chart<good_end else [None]*5)])
            next_chart+=300
        last=stop
        while i<len(events) and events[i][0]<=last:
            _,k,v=events[i]; state[k]=v; i+=1
    return dict(**{k:round(v,4) for k,v in totals.items()},covered=round(covered),duration=round(b-a),cost_covered=round(cost_covered),
        peak_solar=peak_solar,peak_home=peak_home,night_baseload=night_energy/(night_time/3600) if night_time else None,
        tariff=tariff,peak_import=peak_import if covered else None,peak_export=peak_export if covered else None,analytics_version=2,
        export_ambiguous=export_ambiguous,soc_start=soc_start,soc_end=soc_end,standing=state.get('standing'),last_good=last_good),chart

def save_days():
    ARCHIVE.parent.mkdir(parents=True,exist_ok=True)
    temp=ARCHIVE.with_suffix('.tmp'); temp.write_text(json.dumps(DAYS,allow_nan=False)); temp.replace(ARCHIVE)
def refresh_day(ha,day):
    a,b=day_bounds(day); b=min(b,now())
    data,chart=integrate(get_history(ha,a,b),a,b)
    with LOCK:
        key=day.isoformat()
        if key not in DAYS or data['covered']>=DAYS[key].get('covered',0)-60:
            DAYS[key]=data; save_days()
        if day>=now().astimezone(TZ).date()-dt.timedelta(days=10):
            CHARTS[key]=chart
def live_loop(ha,cfg):
    global LIVE
    while True:
        try: data=live_once(ha,cfg)
        except Exception as e:
            LOG.warning('live read failed: %s',type(e).__name__); data={'status':'fault','updated':now().isoformat(),'detail':'HA or health read failed'}
        with LOCK: LIVE=data
        time.sleep(15)
def history_loop(ha):
    last_backfill=None
    while True:
        today=now().astimezone(TZ).date()
        for day in (today,today-dt.timedelta(days=1)):
            try: refresh_day(ha,day)
            except Exception as e: LOG.warning('history %s: %s',day,type(e).__name__)
        if last_backfill!=today:
            for n in range(2,11):
                day=today-dt.timedelta(days=n)
                try:
                    if day.isoformat() not in DAYS or DAYS[day.isoformat()].get('analytics_version')!=2 or day.isoformat() not in CHARTS: refresh_day(ha,day)
                except Exception as e: LOG.warning('backfill %s: %s',day,type(e).__name__)
                time.sleep(1)
            last_backfill=today
        time.sleep(300)
def summarize(start,end,today):
    selected=[v for k,v in DAYS.items() if start<=dt.date.fromisoformat(k)<=end and v['covered']>0]
    wanted=sum((min(day_bounds(start+dt.timedelta(days=i))[1].timestamp(),now().timestamp())-day_bounds(start+dt.timedelta(days=i))[0].timestamp()) for i in range((min(end,today)-start).days+1))
    covered=sum(d['covered'] for d in selected); cost_covered=sum(d['cost_covered'] for d in selected)
    out={k:round(sum(d[k] for d in selected),3) if selected else None for k in ('solar','home','import','export','charge','discharge','cost','baseline','solar_direct','grid_home_est')}
    out.update(coverage=min(1,covered/wanted) if wanted>0 else 0,cost_coverage=min(1,cost_covered/wanted) if wanted>0 else 0,days=len(selected),covered=covered)
    if selected:
        out['peak_solar']=max((d['peak_solar'] for d in selected if d['peak_solar'] is not None),default=None)
        out['peak_home']=max((d['peak_home'] for d in selected if d['peak_home'] is not None),default=None)
        out['self_sufficiency']=max(0,min(100,100*(1-out['grid_home_est']/out['home']))) if out['home']>0 else None
        out['solar_retained']=max(0,min(100,100*(1-out['export']/out['solar']))) if out['solar']>0 and not any(d['export_ambiguous'] for d in selected) else None
        out['avoidance']=out['baseline']-out['cost'] if cost_covered else None
    return out
def payload(include_profiles=False):
    t=now(); today=t.astimezone(TZ).date()
    with LOCK:
        live=dict(LIVE)
        if stamp(live.get('updated')) is None or t.timestamp()-stamp(live.get('updated'))>45:
            live={'status':'fault','detail':'Observatory sampler stale'}
        periods={'Today':today,'Week':today-dt.timedelta(days=today.weekday()),'Month':today.replace(day=1),'Year':today.replace(month=1,day=1)}
        almanac={k:summarize(v,today,today) for k,v in periods.items()}
        points=sorted([p for c in CHARTS.values() for p in c if p[0]>=t.timestamp()-86400])
        day=DAYS.get(today.isoformat(),{})
        cycles=[(k,v) for k,v in DAYS.items() if k<today.isoformat() and v['covered']>=.98*v['duration'] and v['soc_start'] is not None and v['soc_end'] is not None and abs(v['soc_start']-v['soc_end'])<=2 and v['charge']>=5 and v['discharge']>0 and v['discharge']<=v['charge']]
        cycle=max(cycles,default=None,key=lambda x:x[0])
        efficiency={'date':cycle[0],'percent':100*cycle[1]['discharge']/cycle[1]['charge'],'soc_delta':cycle[1]['soc_end']-cycle[1]['soc_start']} if cycle else None
        return {'live':live,'almanac':almanac,'chart':points,'daily':{k:v for k,v in DAYS.items() if v['covered']>0},'night_baseload':day.get('night_baseload'),'efficiency':efficiency,'profiles':dict(CHARTS) if include_profiles else {},'generated':t.isoformat()}
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path=urlsplit(self.path).path
        if path=='/api/observatory':
            body=json.dumps(payload(parse_qs(urlsplit(self.path).query).get('profiles')==['1']),allow_nan=False).encode(); mime='application/json'
        elif path in ('/analytics','/analytics/','/cycle','/cycle/','/phase2.js','/phase2.css'):
            file='phase2.js' if path.endswith('.js') else 'phase2.css' if path.endswith('.css') else 'analytics.html'
            body=(ROOT/file).read_bytes(); mime={'.html':'text/html; charset=utf-8','.js':'text/javascript','.css':'text/css'}[Path(file).suffix]
        elif path in ('/','/wallboard','/wallboard/','/app.js','/style.css','/wallboard.js','/wallboard.css'):
            file={'/':'index.html','/wallboard':'wallboard.html','/wallboard/':'wallboard.html','/app.js':'app.js','/style.css':'style.css','/wallboard.js':'wallboard.js','/wallboard.css':'wallboard.css'}[path]
            body=(ROOT/file).read_bytes(); mime={'.html':'text/html; charset=utf-8','.js':'text/javascript','.css':'text/css'}[Path(file).suffix]
        else: self.send_error(404); return
        self.send_response(200); self.send_header('Content-Type',mime); self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header('Referrer-Policy','no-referrer'); self.end_headers(); self.wfile.write(body)
    def log_message(self,*args): pass
if __name__=='__main__':
    logging.basicConfig(level=logging.INFO)
    cfg=vigil.load(vigil.CONFIG); ha=vigil.HA(cfg)
    try: DAYS.update(json.loads(ARCHIVE.read_text()))
    except FileNotFoundError: pass
    except Exception: LOG.warning('Archive unreadable; reconstructing from recorder')
    threading.Thread(target=live_loop,args=(ha,cfg),daemon=True).start()
    threading.Thread(target=history_loop,args=(ha,),daemon=True).start()
    ThreadingHTTPServer(('0.0.0.0',8080),Handler).serve_forever()
