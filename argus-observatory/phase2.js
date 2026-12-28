'use strict';
const views={overview:'Live energy overview',solar:'Solar generation',home:'Household consumption',battery:'Battery storage & autonomy',grid:'Grid import & export',economics:'Economics & tariff performance',almanac:'Energy almanac'};
const cycling=location.pathname.startsWith('/cycle');
const defaults={interval:60,included:Object.keys(views),shift:true,dim:false,dimStart:23,dimEnd:7,brightness:35,restEvery:0,restSeconds:30};
let prefs={...defaults};try{prefs={...defaults,...JSON.parse(localStorage.getItem('argus.display.v2')||'{}')}}catch(e){}
function clean(p){const clamp=(v,min,max,fallback)=>Number.isFinite(Number(v))?Math.max(min,Math.min(max,Number(v))):fallback;return {...p,interval:clamp(p.interval,10,3600,60),included:Array.isArray(p.included)&&p.included.some(k=>views[k])?p.included.filter(k=>views[k]):Object.keys(views),shift:p.shift===true,dim:p.dim===true,dimStart:clamp(p.dimStart,0,23,23),dimEnd:clamp(p.dimEnd,0,23,7),brightness:clamp(p.brightness,10,100,35),restEvery:clamp(p.restEvery,0,1440,0),restSeconds:clamp(p.restSeconds,5,300,30)}}
prefs=clean(prefs);
let view=new URLSearchParams(location.search).get('view')||'overview';if(!views[view])view='overview';
let paused=!cycling,latest=null,rotated=Date.now(),lastInput=Date.now(),lastRest=Date.now(),restUntil=0,chartKey='',requestBusy=false;
document.body.classList.toggle('cycling',cycling);
function fitTelevision() {
 const frame = $('display-frame');
 if (!cycling || window.innerWidth <= 800) {
  frame.style.transform = '';
  return;
 }
 // Leave space for every position in the three-pixel shift sequence.
 const inset = 4;
 const width = frame.offsetWidth;
 const height = frame.offsetHeight;
 const scale = Math.min((window.innerWidth - 2 * inset) / width,
                        (window.innerHeight - 2 * inset) / height);
 const left = (window.innerWidth - width * scale) / 2;
 frame.style.transform = `translate(${left}px, ${inset}px) scale(${scale})`;
}
if (cycling) window.addEventListener('resize', fitTelevision);
$('view').innerHTML=Object.entries(views).map(([k,v])=>'<option value="'+k+'">'+v+'</option>').join('');$('view').value=view;
$('selection').innerHTML=Object.entries(views).map(([k,v])=>'<label><input type="checkbox" value="'+k+'"> '+v+'</label>').join('');
function fillPrefs(){for(const k of ['interval','shift','dim','dimStart','dimEnd','brightness','restEvery','restSeconds']){const el=$(k);if(el.type==='checkbox')el.checked=prefs[k];else el.value=prefs[k]}$('selection').querySelectorAll('input').forEach(e=>e.checked=prefs.included.includes(e.value))}
fillPrefs();
$('save').onclick=()=>{const p={...prefs};for(const k of ['interval','shift','dim','dimStart','dimEnd','brightness','restEvery','restSeconds'])p[k]=$(k).type==='checkbox'?$(k).checked:Number($(k).value);p.included=[...$('selection').querySelectorAll('input:checked')].map(e=>e.value);prefs=clean(p);try{localStorage.setItem('argus.display.v2',JSON.stringify(prefs))}catch(e){}fillPrefs();$('preferences').hidden=true;rotated=Date.now();lastRest=Date.now()};
$('settings').onclick=()=>{$('preferences').hidden=!$('preferences').hidden;wake()};$('close').onclick=()=>{$('preferences').hidden=true;wake()};
$('full').onclick=async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen()}catch(e){$('full').textContent='Use browser full screen'}};
if(!document.documentElement.requestFullscreen)$('full').hidden=true;
function setView(v){view=views[v]?v:'overview';$('view').value=view;history.replaceState(null,'',location.pathname+'?view='+view);rotated=Date.now();chartKey='';if(latest)draw(latest);else $('title').textContent=views[view]}
function step(n){const list=prefs.included;let i=list.indexOf(view);setView(list[(i+n+list.length)%list.length])}
$('view').onchange=e=>setView(e.target.value);$('previous').onclick=()=>step(-1);$('next').onclick=()=>step(1);
function pauseLabel(){$('pause').textContent=paused?'Resume rotation':'Pause rotation'}pauseLabel();$('pause').onclick=()=>{paused=!paused;rotated=Date.now();pauseLabel()};
function wake(){lastInput=Date.now();restUntil=0;lastRest=Date.now();document.body.classList.add('controls-visible');$('rest').hidden=true}
for(const ev of ['pointermove','pointerdown','touchstart','keydown'])document.addEventListener(ev,wake,{passive:true});
document.addEventListener('keydown',e=>{if(/INPUT|SELECT|BUTTON/.test(e.target.tagName))return;if(e.key==='ArrowRight')step(1);if(e.key==='ArrowLeft')step(-1);if(e.key===' '){e.preventDefault();$('pause').click()}});
const kpis=rows=>'<div class="focus-kpis">'+rows.map(([k,v])=>'<div class="metric"><span>'+esc(k)+'</span><b>'+esc(v)+'</b></div>').join('')+'</div>';
const box=(title,body)=>'<section class="panel"><h2>'+esc(title)+'</h2>'+body+'</section>';
const rows=arr=>'<div class="metrics">'+arr.map(([k,v])=>'<div class="metric"><span>'+esc(k)+'</span><b>'+esc(v)+'</b></div>').join('')+'</div>';
const note=t=>'<p class="focus-note">'+esc(t)+'</p>';
const table=(head,body)=>'<div class="focus-tablewrap"><table class="focus-table"><thead><tr>'+head.map(h=>'<th>'+esc(h)+'</th>').join('')+'</tr></thead><tbody>'+body.map(r=>'<tr>'+r.map(c=>'<td>'+esc(c)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
function totals(d,key){return table(['Recorded energy','Today','Week','Month','Year'],[[views[key]||key,...Object.values(d.almanac).map(p=>fmt(p[key]))],['Coverage',...Object.values(d.almanac).map(p=>f(p.coverage*100,1,'%'))]])}
function plot(id='focus-chart',soc=false){return '<svg class="focus-plot" id="'+id+'" viewBox="0 0 900 '+(soc?140:240)+'" role="img" aria-label="Recorded '+(soc?'state of charge':'power')+' history"></svg>'}
function tariffTable(d){const t=d.daily[new Date(d.generated).toLocaleDateString('en-CA',{timeZone:'Europe/London'})]?.tariff;return t?table(['Tariff period','House kWh','Import kWh','Export kWh','Import cost'],Object.entries(t).map(([k,v])=>[k,fmt(v.home),fmt(v.import_energy),fmt(v.export_energy),v.rate_seconds>0?money(v.cost):'—'])):note('Tariff-period history is not yet available for this day. Previous archived totals remain preserved.')}
function dayKey(d){return new Date(d.generated).toLocaleDateString('en-CA',{timeZone:'Europe/London'})}
function dailyTable(d,key){return table(['Date','Recorded '+key,'Coverage'],Object.entries(d.daily).sort((a,b)=>b[0].localeCompare(a[0])).slice(0,cycling?7:undefined).map(([date,v])=>[date,key==='cost'?v.cost_covered?money(v.cost):'—':fmt(v[key]),f((date===dayKey(d)?d.almanac.Today.coverage:v.covered/v.duration)*100,1,'%')]))}
function draw(d){latest=d;const l=d.live||{},t=d.almanac.Today||{},day=d.daily[dayKey(d)]||{},idx={solar:1,home:2,battery:4,grid:3};
 $('title').textContent=views[view];$('connection').textContent=l.status==='ok'?'● LIVE':'● TELEMETRY UNAVAILABLE';$('updated').textContent='Updated '+clock(l.updated);
 const coverage='Recorded coverage today '+f(t.coverage*100,1,'%')+' · Cost coverage '+f(t.cost_coverage*100,1,'%')+' · Gaps excluded. Partial totals are not whole-period totals.';
 let out='',indexes=null,soc=false;
 if(view==='overview'){
 out=kpis([['Solar',fmt(l.solar,'kW')],['House',fmt(l.home,'kW')],['Battery',fmt(l.battery,'%',1)],['Grid (+ import)',fmt(l.grid,'kW')],['Usable above reserve',fmt(l.usable)],['Import energy cost est.',t.cost_coverage>0?money(t.cost):'—']])+box('Live energy bus',flowDiagram(l))+'<div class="overview-links">'+Object.keys(views).filter(v=>v!=='overview').map(v=>'<a href="/analytics?view='+v+'">'+esc(views[v])+' ↗</a>').join('')+'</div>';
 }else if(view==='solar'||view==='home'){
 const solar=view==='solar',v=solar?l.solar:l.home,key=view;indexes=[idx[view]];
 out=kpis([[solar?'Current generation':'Current demand',fmt(v,'kW')],['Today recorded',fmt(t[key])],['Peak today',fmt(t[solar?'peak_solar':'peak_home'],'kW')]])+'<div class="focus-grid '+(solar?'':'reverse')+'">'+box('Instrument',powerGauge(solar?'SOLAR GENERATION':'HOUSE DEMAND',v,colors[solar?0:1],solar?'0–1.5–5 kW':'0–2–10 kW',view)+rows(solar?[['Solar retained est.',fmt(t.solar_retained,'%',1)],['Direct house use est.',fmt(t.solar_direct)],['Live irradiance',f(l.irradiance,0,' W/m²')]]:[['Mean over recorded time',fmt(t.covered>0?t.home/(t.covered/3600):null,'kW')],['00:00–05:00 baseload',fmt(d.night_baseload,'kW')]]))+box('Power profile · last 24 hours',plot()+note(solar?'Solar retained cannot be source-attributed during battery export. Irradiance correlation is unavailable: historical weather readings have no verified freshness pairing.':'Baseload is the time-weighted mean of observed midnight–05:00 demand, not a measured appliance breakdown.'))+'</div>'+box('Calendar totals',totals(d,key))+(solar?'':box('Demand by recorded tariff period',tariffTable(d)));
 }else if(view==='battery'){
 const hrs=l.next_cheap?Math.max(0,(Date.parse(l.next_cheap)-Date.parse(d.generated))/3600000):null;
 const reserve=valid(hrs)&&valid(l.stored)&&valid(l.home)?Math.max(0,l.stored-l.home*hrs)/27*100:null;
 indexes=[4];soc=true;
 out=kpis([['State of charge',fmt(l.battery,'%',1)],['Stored / usable',f(l.stored,1)+' / '+fmt(l.usable)],['Autonomy at current load',hours(l.autonomy)]])+'<div class="focus-grid reverse">'+box('Battery instrument',gauge('BATTERY SOC',l.battery,'%',0,100,colors[3],'Linear 0–100%')+rows([['Charging',fmt(valid(l.battery_power)?Math.max(-l.battery_power,0):null,'kW')],['Discharging',fmt(valid(l.battery_power)?Math.max(l.battery_power,0):null,'kW')],['Configured reserve',fmt(l.reserve,'%',0)],['Projected SOC at cheap window',fmt(reserve,'%',1)],['Next cheap window',clock(l.next_cheap)],['Recorded equivalent full cycles',f(Object.values(d.daily).reduce((a,v)=>a+v.discharge,0)/27,2)]]))+box('Charge / discharge history',plot()+plot('soc-chart',true)+note('Positive power = discharge. Projected SOC assumes constant current house demand, no solar or grid charging, no losses; it is not a forecast. Autonomy stops at configured reserve; SOC projection may fall below it. Capacity assumed 27 kWh. Equivalent cycles = recorded discharge / 27 kWh, not lifetime cycles.'))+'</div>'+box('Battery history',table(['Period','Charge kWh','Discharge kWh','Coverage'],Object.entries(d.almanac).map(([k,v])=>[k,fmt(v.charge),fmt(v.discharge),f(v.coverage*100,1,'%')]))+rows([['Round-trip efficiency estimate',d.efficiency?fmt(d.efficiency.percent,'%',1)+' on '+d.efficiency.date:'No matched complete day']])+note('Efficiency compares charge and discharge on a ≥98% covered day with starting/ending SOC within 2 percentage points; does not correct residual stored energy.'));
 }else if(view==='grid'){
 indexes=[3];out=kpis([['Current flow (+ import)',fmt(l.grid,'kW')],['Today imported',fmt(t.import)],['Today exported',fmt(t.export)]])+'<div class="focus-grid">'+box('Centre-zero grid instrument',gauge('GRID FLOW',l.grid,'kW',-10,10,colors[2],'− export / + import · first 1 kW = half each side')+rows([['Peak import',fmt(day.peak_import,'kW')],['Peak export',fmt(day.peak_export,'kW')],['Import energy cost est.',t.cost_coverage>0?money(t.cost):'—']]))+box('Import / export history',plot()+note('Negative = export. No verified export payment rate: export revenue is unavailable.'))+'</div>'+box('Tariff breakdown',tariffTable(d))+box('Calendar imports',totals(d,'import'))+box('Calendar exports',totals(d,'export'));
 }else if(view==='economics'){
 const fullCost=t.cost_coverage>0&&valid(l.standing)?t.cost+l.standing:null;
 out=kpis([['Today cost incl. standing est.',money(fullCost)],['Standing charge / day',money(l.standing)],['All-grid energy comparison',t.cost_coverage>0?money(t.avoidance):'—']])+'<div class="focus-grid reverse">'+box('Tariff performance',tariffTable(d)+rows([['Current import rate',fmt(valid(l.rate)?l.rate*100:null,'p/kWh')],['Next rate',fmt(valid(l.next_rate)?l.next_rate*100:null,'p/kWh')],['Yesterday supplier cost',money(l.previous_cost)]]))+box('Savings and assumptions',rows([['Battery arbitrage savings','Not separately attributable'],['Solar savings','Not separately attributable'],['Export revenue','No verified payment rate']])+note('All-grid comparison = recorded house energy at contemporaneous import rates minus recorded grid import cost. Standing charge cancels in that comparison. Changes in battery stored energy affect it: it is not isolated battery or solar savings. Today includes one current standing charge; historical energy costs below exclude standing charges, credits and export revenue.'))+'</div>'+box('Calendar economics',table(['Period','Import energy est.','All-grid energy est.','Difference','Cost coverage'],Object.entries(d.almanac).map(([k,v])=>[k,v.cost_coverage>0?money(v.cost):'—',v.cost_coverage>0?money(v.baseline):'—',v.cost_coverage>0?money(v.avoidance):'—',f(v.cost_coverage*100,1,'%')])));
 }else{
 out=box('Calendar almanac',table(['Period','Solar kWh','House kWh','Import kWh','Export kWh','Coverage'],Object.entries(d.almanac).map(([k,v])=>[k,f(v.solar,2),f(v.home,2),f(v.import,2),f(v.export,2),f(v.coverage*100,1,'%')])))+box(cycling?'Latest recorded days':'Daily archive',dailyTable(d,'home'));
 }
 const selectedProfile=$('profile-date')?.value;
 $('content').innerHTML=out;
 if(cycling){const extra=[...$('content').children].filter(e=>e.classList.contains('panel'));if(view==='battery')extra.forEach(e=>e.remove());if(view==='grid')extra.slice(1).forEach(e=>e.remove());if(view==='home'&&extra.length>1)extra[0].remove();}
$("footnote").textContent=coverage;
 if(indexes){chart('focus-chart',d.chart,indexes,[colors[view==='solar'?0:view==='home'?1:view==='grid'?2:3]],false,d.generated);if(soc)chart('soc-chart',d.chart,[5],[colors[3]],true,d.generated)}
 if(!cycling&&['solar','home','grid'].includes(view)){
 const section=document.createElement('section');section.className='panel';section.innerHTML='<h2>Historical daily profiles</h2><label>Date <select id="profile-date"></select></label>'+plot('history-chart')+note('Five-minute recorder samples, retained in memory for up to 11 days. Daily energy rollups survive recorder expiry; detailed profiles do not.');$('content').append(section);
 const keys=Object.keys(d.profiles||{}).sort().reverse();$('profile-date').innerHTML=keys.map(k=>'<option>'+esc(k)+'</option>').join('');
 if(selectedProfile&&keys.includes(selectedProfile))$('profile-date').value=selectedProfile;
 const renderProfile=()=>{const key=$('profile-date').value,points=d.profiles[key]||[];const end=points.length?(points[points.length-1][0]+300)*1000:Date.parse(d.generated);chart('history-chart',points,[idx[view]],[colors[view==='solar'?0:view==='home'?1:2]],false,new Date(end).toISOString())};$('profile-date').onchange=renderProfile;renderProfile();
 }
 if(!cycling&&['solar','home','grid','economics'].includes(view)){const section=document.createElement('section');section.className='panel';section.innerHTML='<h2>Daily recorded totals</h2>'+dailyTable(d,view==='economics'?'cost':view==='grid'?'import':view);$('content').append(section)}
 fitTelevision();
}
async function refreshFocus(){if(requestBusy)return;requestBusy=true;try{const r=await fetch('/api/observatory'+(!cycling?'?profiles=1':''),{cache:'no-store'});if(!r.ok)throw Error('HTTP');draw(await r.json())}catch(e){$('connection').textContent='● CONNECTION LOST';$('updated').textContent='Retrying in 15 seconds';latest=null;$('content').innerHTML=note('Current and historical readings unavailable. Waiting for a verified response.');$('footnote').textContent='No current data';}finally{requestBusy=false;setTimeout(refreshFocus,15000)}}
setInterval(()=>{const n=Date.now();if(cycling&&!paused&&$('preferences').hidden&&n-rotated>=prefs.interval*1000)step(1);if(cycling){document.body.classList.toggle('controls-visible',n-lastInput<6000||!$('preferences').hidden);const hour=Number(new Date().toLocaleString('en-GB',{hour:'2-digit',hour12:false,timeZone:'Europe/London'}));const dimmed=prefs.dim&&(prefs.dimStart<prefs.dimEnd?hour>=prefs.dimStart&&hour<prefs.dimEnd:hour>=prefs.dimStart||hour<prefs.dimEnd);$('stage').style.opacity=dimmed?prefs.brightness/100:1;const phase=Math.floor(n/60000)%9;$('stage').style.transform=prefs.shift?'translate('+((phase%3)-1)*3+'px,'+(Math.floor(phase/3)-1)*3+'px)':'';if(prefs.restEvery>0&&!restUntil&&n-lastRest>=prefs.restEvery*60000){restUntil=n+prefs.restSeconds*1000;lastRest=n}if(restUntil&&n>=restUntil){restUntil=0;lastRest=n}$('rest').hidden=!restUntil;}},1000);
setView(view);refreshFocus();
