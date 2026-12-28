'use strict';
const wbTime=v=>v?clock(v):'—';
const wbPct=v=>f(v,0,'%');
const wbKwh=v=>fmt(v,'kWh',1);
const wbRate=v=>f(valid(v)?v*100:null,2,'p/kWh');
const wbStat=v=>v&&v!=='unknown'&&v!=='unavailable'?v.replaceAll('_',' '):'—';
function wbMetrics(id,rows){$(id).innerHTML=rows.map(([k,v,c])=>'<div class="wb-metric"><span>'+esc(k)+'</span><b class="'+esc(c||'')+'">'+esc(v)+'</b></div>').join('')}
function wbClock(){const d=new Date();$('wall-clock').textContent=d.toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit',timeZone:'Europe/London'});$('wall-date').textContent=d.toLocaleDateString('en-GB',{weekday:'short',day:'numeric',month:'short',year:'numeric',timeZone:'Europe/London'})}
wbClock();setInterval(wbClock,1000);
const full=$('fullscreen');
if(!document.documentElement.requestFullscreen)full.hidden=true;
full.addEventListener('click',async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen()}catch(e){full.textContent='Use browser full screen'}});
document.addEventListener('fullscreenchange',()=>{full.textContent=document.fullscreenElement?'Exit full screen':'Full screen'});
function wbPlot(id,points,indexes,clrs,soc,generated){
 const W=640,H=soc?94:150,L=37,R=12,T=9,B=19,end=Date.parse(generated)/1000,start=end-86400;
 const vals=points.flatMap(p=>indexes.map(i=>p[i])).filter(valid);
 const lo=soc?0:Math.floor(Math.min(0,...vals)),hi=soc?100:Math.ceil(Math.max(1,...vals));
 const x=t=>L+(t-start)/86400*(W-L-R),y=v=>T+(hi-v)/(hi-lo)*(H-T-B);
 let out='';
 const ticks=soc?[0,50,100]:Array.from({length:4},(_,i)=>lo+(hi-lo)*i/3);
 for(const v of ticks){let yy=y(v);out+='<path d="M'+L+' '+yy+'H'+(W-R)+'" stroke="#344149"/><text x="'+(L-5)+'" y="'+(yy+3)+'" font-size="11" text-anchor="end" fill="#9aa8ad">'+(soc?v:v.toFixed(1))+'</text>'}
 if(!soc&&lo<0&&hi>0)out+='<path d="M'+L+' '+y(0)+'H'+(W-R)+'" stroke="#53616a" stroke-dasharray="3 4"/>';
 for(let i=0;i<=4;i++){let t=start+86400*i/4;out+='<text x="'+x(t)+'" y="'+(H-4)+'" text-anchor="'+(i===0?'start':i===4?'end':'middle')+'" fill="#9aa8ad" font-size="11">'+wbTime(t*1000)+'</text>'}
 indexes.forEach((idx,j)=>{let d='',last=null;for(const p of points){if(!valid(p[idx])){last=null;continue}d+=(last!==null&&p[0]-last<=310?'L':'M')+x(p[0]).toFixed(1)+' '+y(p[idx]).toFixed(1)+' ';last=p[0]}out+='<path d="'+d+'" stroke="'+clrs[j]+'" stroke-width="1.6" fill="none" vector-effect="non-scaling-stroke"/>'});
 if(!vals.length)out+='<text x="320" y="'+H/2+'" fill="#9aa8ad" text-anchor="middle" font-size="12">No recorded data</text>';
 $(id).innerHTML=out
}
$('wb-legend').innerHTML=['Solar','House','Grid','Battery'].map((s,i)=>'<span><svg viewBox="0 0 10 10"><circle cx="5" cy="5" r="4" fill="'+colors[i]+'"/></svg> '+s+'</span>').join('');
function wbFlow(l){
 const label=(x,y,name,v,color)=>'<rect x="'+(x-57)+'" y="'+(y-19)+'" width="114" height="38" rx="4" fill="#141c21" stroke="#344149"/><text x="'+x+'" y="'+(y-5)+'" font-size="10" text-anchor="middle" fill="#9aa8ad">'+name+'</text><text x="'+x+'" y="'+(y+11)+'" font-size="15" font-weight="600" text-anchor="middle" fill="'+color+'">'+esc(v)+'</text>';
 const active=v=>valid(v)&&Math.abs(v)>.01;
 const path=(d,v,c,reverse=false)=>'<path d="'+d+'" fill="none" stroke="'+(active(v)?c:'#48555b')+'" stroke-width="'+(active(v)?2.5:1.2)+'" '+(active(v)?(reverse?'marker-start':'marker-end')+'="url(#wbArrow)"':'stroke-dasharray="4 4"')+'/>';
 return '<svg viewBox="0 0 440 110" role="img" aria-label="Live net energy flow"><defs><marker id="wbArrow" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="4" markerHeight="4" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" fill="#b7c1bf"/></marker></defs>'+path('M120 29H200V55H215',l.solar,colors[0])+path('M320 29H240V55H225',l.grid,colors[2],l.grid<0)+path('M120 82H200V59H215',l.battery_power,colors[3],l.battery_power<0)+path('M225 55H240V82H320',l.home,colors[1])+label(63,29,'SOLAR',fmt(l.solar,'kW'),colors[0])+label(377,29,'GRID',valid(l.grid)?fmt(Math.abs(l.grid),'kW',1)+(l.grid>.01?' IN':l.grid<-.01?' OUT':''):'—',colors[2])+label(63,82,'BATTERY',valid(l.battery_power)?fmt(Math.abs(l.battery_power),'kW',1)+(l.battery_power>.01?' OUT':l.battery_power<-.01?' IN':''):'—',colors[3])+label(377,82,'HOUSE',fmt(l.home,'kW'),colors[1])+'<circle cx="220" cy="57" r="5" fill="#d6bc82"/></svg>';
}
function wbRender(data){
 const l=data.live||{},t=data.almanac.Today||{},good=l.status==='ok',g=l.grid,b=l.battery_power;
 const pointTime=Date.parse(data.generated)/1000;
 const recent=data.chart.filter(p=>p[0]>=pointTime-1800&&valid(p[2]));
 const avg=recent.length>=4?recent.reduce((a,p)=>a+p[2],0)/recent.length:null;
 const avgRun=valid(l.usable)&&valid(avg)&&avg>.05?l.usable/avg:null;
 const cheap=l.next_cheap?Math.max(0,(Date.parse(l.next_cheap)-Date.parse(data.generated))/3600000):null;
 const predicted=valid(avgRun)&&valid(cheap)?avgRun>=cheap:null;
 $('connection').textContent=good?'● LIVE':'● UNAVAILABLE';$('connection').className=good?'':'fault';
 $('updated').textContent=l.updated?'Updated '+clock(l.updated):'No current reading';
 $('wb-source').textContent=good?(l.source==='netzero'?'NetZero via HA':'Local Powerwall via HA'):'No verified source';
 $('instruments').innerHTML=[powerGauge('SOLAR GENERATION',l.solar,colors[0],valid(t.peak_solar)?'Peak today '+fmt(t.peak_solar,'kW'):'Generation','solar'),powerGauge('HOUSE DEMAND',l.home,colors[1],valid(avg)?'30 min mean '+fmt(avg,'kW'):'Consumption','home'),gauge('BATTERY RESERVE',l.battery,'%',0,100,colors[3],valid(b)?fmt(Math.abs(b),'kW')+' '+(b>.01?'discharge':b<-.01?'charge':'idle'):'State of charge'),gauge('GRID FLOW',g,'kW',-10,10,colors[2],valid(g)?g>.01?'Importing':g<-.01?'Exporting':'Balanced':'Unavailable')].join('');
 $('flow').innerHTML=wbFlow(l);
 wbMetrics('wb-storage',[['Stored energy',wbKwh(l.stored)],['Above reserve',wbKwh(l.usable)],['Reserve floor',wbPct(l.reserve)],['Headroom',wbKwh(valid(l.stored)?Math.max(0,27-l.stored):null)],['At current load',hours(l.autonomy)],['At 30 min mean',hours(avgRun),predicted===true?'wb-positive':predicted===false?'wb-warn':''],['Import rate',wbRate(l.rate)],['Next rate',wbRate(l.next_rate)],['Cheap window',wbTime(l.next_cheap)],['Time to cheap rate',hours(cheap)],['Standing charge/day',money(l.standing)],['Yesterday supplier cost',money(l.previous_cost)]]);
 wbMetrics('wb-efficiency',[['Self-sufficiency est.',wbPct(t.self_sufficiency)],['Solar retained est.',wbPct(t.solar_retained)],['Round-trip est.',f(data.efficiency?.percent,0,'%')],['All-grid comparison',money(t.avoidance)],['EV charger',wbStat(l.ev_status)],['EV charging power',fmt(l.ev_power,'kW',1)],['Solar irradiance',f(l.irradiance,0,' W/m²')],['Yesterday grid import',wbKwh(l.previous_import)]]);
 $('wb-coverage').textContent='Coverage '+f(t.coverage*100,1,'%');
 wbMetrics('wb-today',[['Solar generated',wbKwh(t.solar)],['House used',wbKwh(t.home)],['Grid import',wbKwh(t.import)],['Grid export',fmt(t.export,'kWh',2)],['Battery charged',wbKwh(t.charge)],['Battery discharged',wbKwh(t.discharge)],['Peak solar',fmt(t.peak_solar,'kW',2)],['Peak demand',fmt(t.peak_home,'kW',2)],['00–05h mean demand',fmt(data.night_baseload,'kW',2)],['Import cost estimate',t.cost_coverage>0?money(t.cost):'—']]);
 $('wb-almanac').innerHTML=[['Solar','solar'],['House','home'],['Import','import'],['Export','export'],['Charge','charge'],['Discharge','discharge'],['Cost est.','cost'],['Coverage','coverage']].map(([label,key])=>'<tr><td>'+label+'</td>'+['Week','Month','Year'].map(period=>{const a=data.almanac[period]||{};return '<td>'+esc(key==='coverage'?f(a[key]*100,1,'%'):key==='cost'?(a.cost_coverage>0?money(a[key]):'—'):f(a[key],1))+'</td>'}).join('')+'</tr>').join('');
 wbPlot('wb-power',data.chart,[1,2,3,4],colors,false,data.generated);wbPlot('wb-soc',data.chart,[5],[colors[3]],true,data.generated);
 const dial=l.dials&&!Object.values(l.dials).includes(null)?Object.values(l.dials).filter(Boolean).length+'/4':'—';
 $('wb-health').textContent='GAUGES '+dial+'  ·  VIGIL '+(l.vigil||'—').toUpperCase()+'  ·  LOCAL PW '+(l.local_available===true?'AVAILABLE':l.local_available===false?'UNAVAILABLE':'—')+'  ·  SOURCE AGE '+(valid(l.age)?l.age+'s':'—');
}
async function wbRefresh(){try{const r=await fetch('/api/observatory',{cache:'no-store'});if(!r.ok)throw Error('HTTP');wbRender(await r.json())}catch(e){wbRender({live:{status:'fault'},almanac:{Today:{}},chart:[],generated:new Date().toISOString()});$('connection').textContent='● CONNECTION LOST';$('updated').textContent='Retrying…'}finally{setTimeout(wbRefresh,15000)}}
wbRefresh();
