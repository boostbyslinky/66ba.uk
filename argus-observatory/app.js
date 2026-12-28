'use strict';
const $=id=>document.getElementById(id), valid=v=>typeof v==='number'&&Number.isFinite(v);
const f=(v,n=2,s='')=>valid(v)?v.toFixed(n)+s:'—';
const hours=v=>valid(v)?Math.floor(v)+'h '+Math.floor(v%1*60)+'m':'—';
const clock=v=>v?new Date(v).toLocaleString('en-GB',{hour:'2-digit',minute:'2-digit',timeZone:'Europe/London'}):'—';
const fmt=(v,u='kWh',n=2)=>f(v,n,' '+u);
const money=v=>valid(v)?'£'+v.toFixed(2):'—';
const colors=['#d6bc82','#83b2d5','#e18d7e','#80bea6'];
const esc=s=>String(s??'—').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function metrics(id,rows){$(id).innerHTML=rows.map(([k,v])=>'<div class="metric"><span>'+esc(k)+'</span><b>'+esc(v)+'</b></div>').join('')}
// Scale breakpoints and graduations from Vigil 0.1.8 on Argus.
const powerScales={
 solar:{max:5,mid:1.5,major:[0,.5,1,1.5,2,3,4,5],minor:[.25,.75,1.25,1.75,2.5,3.5,4.5]},
 home:{max:10,mid:2,major:[0,.5,1,1.5,2,4,6,8,10],minor:[.25,.75,1.25,1.75,3,5,7,9]}
};
function powerFraction(value,scale){
 const v=Math.max(0,Math.min(scale.max,value));
 return v<=scale.mid?.5*v/scale.mid:.5+.5*(v-scale.mid)/(scale.max-scale.mid);
}
function powerGauge(name,v,c,detail,role){
 const scale=powerScales[role],p=valid(v)?powerFraction(v,scale):null;
 const cx=90,cy=83,angle=value=>Math.PI+Math.PI*powerFraction(value,scale);
 const point=(a,r)=>[cx+r*Math.cos(a),cy+r*Math.sin(a)];
 function tick(value,major){
  const a=angle(value),[x1,y1]=point(a,major?61:65),[x2,y2]=point(a,72),[tx,ty]=point(a,81);
  return '<line x1="'+x1+'" y1="'+y1+'" x2="'+x2+'" y2="'+y2+'" stroke="'+(major?'#9ba8ad':'#65737a')+'" stroke-width="'+(major?1.2:.8)+'"/>'+(major?'<text x="'+tx+'" y="'+(ty+3)+'" text-anchor="middle" font-size="8.5" fill="#b9c1c4">'+value+'</text>':'');
 }
 const marks=scale.minor.map(v=>tick(v,false)).join('')+scale.major.map(v=>tick(v,true)).join('');
 const [nx,ny]=point(Math.PI+Math.PI*(p??0),55);
 const over=valid(v)&&(v<0||v>scale.max);
 return '<div class="instrument"><h3>'+name+'</h3><svg viewBox="0 -8 180 100" aria-hidden="true"><path d="M32 83 A58 58 0 0 1 148 83" fill="none" stroke="#44535a" stroke-width="5"/>'+marks+(p===null?'':'<path d="M32 83 A58 58 0 0 1 148 83" fill="none" stroke="'+c+'" stroke-width="3" pathLength="100" stroke-dasharray="'+p*100+' 100"/><line x1="90" y1="83" x2="'+nx+'" y2="'+ny+'" stroke="#e2e0d8" stroke-width="2"/>')+'<circle cx="90" cy="83" r="4" fill="#bca57a"/></svg><div class="reading">'+f(v,2)+' <span>kW</span></div><small>'+esc(over?'Over range · '+detail:detail)+'</small></div>';
}
function gauge(name,v,unit,lo,hi,c,detail){
 const gridFraction=x=>{const a=Math.min(10,Math.abs(x));return .5+Math.sign(x)*.5*(a<=1?.5*a:.5+.5*(a-1)/9)},p=valid(v)?(lo<0?gridFraction(v):Math.min(1,Math.max(0,(v-lo)/(hi-lo)))):null, angle=Math.PI+(p??0)*Math.PI;
 let ticks='';for(let i=0;i<=10;i++){let a=Math.PI+i*Math.PI/10;ticks+='<line x1="'+(80+59*Math.cos(a))+'" y1="'+(75+59*Math.sin(a))+'" x2="'+(80+66*Math.cos(a))+'" y2="'+(75+66*Math.sin(a))+'" stroke="#65737a"/>'}
 if(lo<0)ticks=[-10,-5,-1,0,1,5,10].map(x=>{const a=Math.PI+Math.PI*gridFraction(x);return '<line x1="'+(80+57*Math.cos(a))+'" y1="'+(75+57*Math.sin(a))+'" x2="'+(80+66*Math.cos(a))+'" y2="'+(75+66*Math.sin(a))+'" stroke="#9ba8ad"/><text x="'+(80+74*Math.cos(a))+'" y="'+(78+74*Math.sin(a))+'" text-anchor="middle" font-size="7" fill="#b9c1c4">'+x+'</text>'}).join('');
 return '<div class="instrument"><h3>'+name+'</h3><svg viewBox="-6 -6 172 100" aria-hidden="true"><path d="M24 75 A56 56 0 0 1 136 75" fill="none" stroke="#44535a" stroke-width="5"/>'+ticks+(p===null?'':'<path d="M24 75 A56 56 0 0 1 136 75" fill="none" stroke="'+c+'" stroke-width="3" pathLength="100" stroke-dasharray="'+(lo<0?Math.abs(p-.5)*100:p*100)+' 100" stroke-dashoffset="'+(lo<0?-Math.min(p,.5)*100:0)+'"/><line x1="80" y1="75" x2="'+(80+50*Math.cos(angle))+'" y2="'+(75+50*Math.sin(angle))+'" stroke="#e2e0d8" stroke-width="2"/>')+'<circle cx="80" cy="75" r="4" fill="#bca57a"/><text x="11" y="88" font-size="8" fill="#9aa8ad">'+lo+'</text><text x="149" y="88" text-anchor="end" font-size="8" fill="#9aa8ad">'+hi+'</text></svg><div class="reading">'+f(v,unit==='%'?1:2)+' <span>'+unit+'</span></div><small>'+esc(detail)+'</small></div>'
}
function chart(id,points,indexes,clrs,fixed,generated){
 const svg=$(id),W=900,H=id==='soc-chart'?140:240,L=47,R=13,T=12,B=24,end=Date.parse(generated)/1000,start=end-86400;
 let vals=points.flatMap(p=>indexes.map(i=>p[i])).filter(valid),lo=fixed?0:Math.min(0,...vals),hi=fixed?100:Math.max(1,...vals); if(!fixed){lo=Math.floor(lo);hi=Math.ceil(hi)}
 const x=t=>L+(t-start)/(end-start)*(W-L-R),y=v=>T+(hi-v)/(hi-lo)*(H-T-B);
 let out='';for(let i=0;i<=4;i++){let v=lo+(hi-lo)*i/4,yy=y(v);out+='<path d="M'+L+' '+yy+'H'+(W-R)+'" stroke="#344149"/><text x="'+(L-7)+'" y="'+(yy+4)+'" fill="#9aa8ad" font-size="11" text-anchor="end">'+v.toFixed(fixed?0:1)+'</text>'}
 for(let i=0;i<=4;i++){let t=start+(end-start)*i/4;out+='<text x="'+x(t)+'" y="'+(H-6)+'" text-anchor="'+(i===0?'start':i===4?'end':'middle')+'" fill="#9aa8ad" font-size="11">'+clock(t*1000)+'</text>'}
 indexes.forEach((idx,j)=>{let d='',last=null;for(const p of points){if(!valid(p[idx])){last=null;continue}d+=(last!==null&&p[0]-last<=310?'L':'M')+x(p[0]).toFixed(1)+' '+y(p[idx]).toFixed(1)+' ';last=p[0]}out+='<path d="'+d+'" stroke="'+clrs[j]+'" stroke-width="1.8" fill="none" vector-effect="non-scaling-stroke"/>'});
 if(!vals.length)out+='<text x="450" y="'+H/2+'" fill="#9aa8ad" text-anchor="middle">Awaiting recorded history</text>';svg.innerHTML=out
}
function flowDiagram(l){
 const node=(x,y,label,v,c)=>'<rect x="'+(x-75)+'" y="'+(y-26)+'" width="150" height="52" rx="7" fill="#141c21" stroke="#344149"/><text x="'+x+'" y="'+(y-5)+'" font-size="10" letter-spacing="1.1" text-anchor="middle" fill="#9aa8ad">'+label+'</text><text x="'+x+'" y="'+(y+14)+'" text-anchor="middle" font-size="17" fill="'+c+'">'+esc(v)+'</text>';
 const line=(d,v,c,reverse=false)=>'<path d="'+d+'" fill="none" stroke="'+(valid(v)&&Math.abs(v)>.01?c:'#48555b')+'" stroke-width="'+(valid(v)&&Math.abs(v)>.01?3:1.5)+'" '+(valid(v)&&Math.abs(v)>.01?(reverse?'marker-start':'marker-end')+'="url(#arrow)"':'stroke-dasharray="4 5"')+'/>';
 return '<svg viewBox="0 0 700 200" role="img" aria-label="Live net energy flows"><defs><marker id="arrow" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" fill="#b7c1bf"/></marker></defs>'+line('M165 49H350V91',l.solar,colors[0])+line('M535 49H350V91',l.grid,colors[2],l.grid<0)+line('M165 153H350V109',l.battery_power,colors[3],l.battery_power<0)+line('M350 100H535',l.home,colors[1])+node(90,49,'SOLAR',fmt(l.solar,'kW'),colors[0])+node(610,49,'GRID',valid(l.grid)?fmt(Math.abs(l.grid),'kW')+' '+(l.grid>.01?'IN':l.grid<-.01?'OUT':''): '—',colors[2])+node(90,153,'BATTERY',valid(l.battery_power)?fmt(Math.abs(l.battery_power),'kW')+' '+(l.battery_power>.01?'OUT':l.battery_power<-.01?'IN':''):'—',colors[3])+node(610,100,'HOUSE',fmt(l.home,'kW'),colors[1])+'<circle cx="350" cy="100" r="8" fill="#d6bc82" stroke="#141c21" stroke-width="3"/><text x="350" y="190" text-anchor="middle" fill="#9aa8ad" font-size="11">Net power at the common energy bus</text></svg>';
}
function render(data){
 const l=data.live,t=data.almanac.Today??{},good=l.status==='ok',g=l.grid,b=l.battery_power;
 $('connection').textContent=good?'● LIVE':'● TELEMETRY UNAVAILABLE';$('connection').className=good?'':'fault';
 $('updated').textContent=l.updated?'Updated '+clock(l.updated):'No current reading';
 $('source').textContent=good?(l.source==='netzero'?'NetZero via HA':'Local Powerwall via HA'):'No verified source';
 $('instruments').innerHTML=[powerGauge('SOLAR GENERATION',l.solar,colors[0],'Generation','solar'),powerGauge('HOUSE DEMAND',l.home,colors[1],'Consumption','home'),gauge('BATTERY RESERVE',l.battery,'%',0,100,colors[3],'State of charge'),gauge('GRID FLOW',g,'kW',-10,10,colors[2],valid(g)?(g>0.01?'Importing':g<-.01?'Exporting':'Balanced'):'Unavailable')].join('');
 $('flow').innerHTML=flowDiagram(l);
 metrics('storage',[['Stored energy',fmt(l.stored)],['Available above reserve',fmt(l.usable)],['Backup reserve',fmt(l.reserve,'%',0)],['At current house demand',hours(l.autonomy)],['Import rate',fmt(valid(l.rate)?100*l.rate:null,'p/kWh',2)],['Next rate',fmt(valid(l.next_rate)?100*l.next_rate:null,'p/kWh',2)+' · '+clock(l.next_rate_at)],['Next cheap window',clock(l.next_cheap)],['Daily standing charge',money(l.standing)]]);
 $('autonomy-note').textContent='Autonomy uses nominal 27 kWh capacity and current house demand, assuming no solar, losses or load changes.'+(l.next_cheap&&valid(l.autonomy)?' At this load, '+(l.autonomy>=(Date.parse(l.next_cheap)-Date.parse(data.generated))/3600000?'reserve should last to the next cheap window.':'reserve may not last to the next cheap window.'):'');
 metrics('today',[['Generated',fmt(t.solar)],['House consumption',fmt(t.home)],['Grid imported',fmt(t.import)],['Grid exported',fmt(t.export)],['Peak solar',fmt(t.peak_solar,'kW')],['Peak demand',fmt(t.peak_home,'kW')],['00:00–05:00 mean load',fmt(data.night_baseload,'kW')],['Estimated import energy cost',t.cost_coverage>0?money(t.cost):'—']]);
 $('coverage').textContent='Recorded coverage: '+f(t.coverage*100,1,'%')+' · Cost coverage: '+f(t.cost_coverage*100,1,'%')+' · Partial totals are not whole-period totals.';
 $('legend').innerHTML=['Solar','House','Grid (+ import)','Battery (+ discharge)'].map((s,i)=>'<span><svg width="10" height="10"><circle cx="5" cy="5" r="4" fill="'+colors[i]+'"/></svg> '+s+'</span>').join('');
 chart('power-chart',data.chart,[1,2,3,4],colors,false,data.generated);chart('soc-chart',data.chart,[5],[colors[3]],true,data.generated);
 const labels=[['Solar generated','solar'],['House consumption','home'],['Grid imported','import'],['Grid exported','export'],['Battery charged','charge'],['Battery discharged','discharge'],['Estimated import energy cost','cost','money'],['Recorded coverage','coverage','percent']];
 $('almanac').innerHTML=labels.map(([label,key,type])=>'<tr><td>'+label+'</td>'+Object.values(data.almanac).map(a=>'<td>'+((type==='money'&&a.cost_coverage===0)?'—':type==='money'?money(a[key]):type==='percent'?f(a[key]*100,1,'%'):fmt(a[key]))+'</td>').join('')+'</tr>').join('');
 metrics('efficiency',[['Estimated solar retained',fmt(t.solar_retained,'%',1)],['Estimated self-sufficiency',fmt(t.self_sufficiency,'%',1)],['Import vs all-grid comparison',money(t.avoidance)],['Previous day billed import',fmt(l.previous_import)],['Previous day supplier cost',money(l.previous_cost)],['Solar forecast','Not available'],['Export revenue','Not verified'],['Approx. round-trip efficiency',data.efficiency?fmt(data.efficiency.percent,'%',1)+' · '+data.efficiency.date:'Needs matched charge cycle']]);
 metrics('health',[['Telemetry source',l.source??'—'],['Source age at collection',valid(l.age)?l.age+' s':'—'],['Local Powerwall',l.local_available===true?'Available':l.local_available===false?'Unavailable':'—'],['Vigil service',l.vigil??'—'],['VU1 service',l.vu??'—'],['Gauges detected',l.dials?Object.values(l.dials).some(v=>v===null)?'Unknown':Object.values(l.dials).filter(Boolean).length+'/4':'—'],['Observatory uptime',hours(valid(l.uptime)?l.uptime/3600:null)],['Grid status',l.grid_status??'—'],['Export setting',l.export_mode??'—']]);
 $('detail').textContent=l.detail??'Awaiting first reading';
}
async function refresh(){try{const r=await fetch('/api/observatory',{cache:'no-store'});if(!r.ok)throw Error('HTTP');render(await r.json())}catch(e){$('connection').textContent='● CONNECTION LOST';$('connection').className='fault';$('instruments').innerHTML=[powerGauge('SOLAR GENERATION',null,colors[0],'Unavailable','solar'),powerGauge('HOUSE DEMAND',null,colors[1],'Unavailable','home'),gauge('BATTERY RESERVE',null,'%',0,100,colors[3],'Unavailable'),gauge('GRID FLOW',null,'kW',-10,10,colors[2],'Unavailable')].join('');for(const id of ['flow','storage','today','efficiency','health','almanac'])$(id).replaceChildren();$('source').textContent='No current telemetry';$('updated').textContent='Connection lost';$('coverage').textContent='Historical and current totals unavailable';$('autonomy-note').textContent='';$('detail').textContent='Retrying connection';$('power-chart').replaceChildren();$('soc-chart').replaceChildren()}finally{setTimeout(refresh,15000)}}if(!['wallboard','analytics'].includes(document.body.dataset.mode))refresh();
// Stable delegated navigation survives live instrument refreshes.
document.addEventListener('click',e=>{const a=e.target.closest('[data-gauge]');if(a)location.href='/analytics?view='+a.dataset.gauge});
const instrumentObserver=new MutationObserver(()=>{document.querySelectorAll('#instruments .instrument').forEach((el,i)=>{el.dataset.gauge=['solar','home','battery','grid'][i];el.setAttribute('role','link');el.tabIndex=0;el.setAttribute('aria-label','Open '+el.dataset.gauge+' analytics')})});
if($('instruments'))instrumentObserver.observe($('instruments'),{childList:true});
document.addEventListener('keydown',e=>{if(e.target.matches('[data-gauge]')&&(e.key==='Enter'||e.key===' ')){e.preventDefault();e.target.click()}});
