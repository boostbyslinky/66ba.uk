const fs=require('fs'),vm=require('vm'),assert=require('assert');
let n=Date.parse('2026-12-27T14:00:00Z'),timer,classes=new Set(),saved=null;
class Clock extends Date{constructor(...args){super(...(args.length?args:[n]))}static now(){return n}}
const ids={};function el(id){return ids[id]??=( {id,hidden:id==='preferences'||id==='rest',value:'',type:['shift','dim'].includes(id)?'checkbox':'number',style:{},classList:{add:k=>classes.add(k),toggle:(k,v)=>v?classes.add(k):classes.delete(k)},querySelectorAll:()=>[],innerHTML:'',textContent:''})}
const pref={interval:10,included:['solar','grid'],shift:true,dim:true,dimStart:23,dimEnd:7,brightness:35,restEvery:1,restSeconds:5};
const c={window:{addEventListener(){}},Date:Clock,URLSearchParams,console,Number,Math,JSON,Promise,Array,Object,String,location:{pathname:'/cycle',search:'?view=solar'},localStorage:{getItem:()=>JSON.stringify(pref),setItem:(k,v)=>saved=v},history:{replaceState(){}},document:{body:{classList:el('body').classList},addEventListener(){},documentElement:{requestFullscreen(){}},fullscreenElement:null},$:el,esc:String,fetch:()=>new Promise(()=>{}),setTimeout(){},setInterval:fn=>{timer=fn}};
vm.createContext(c);vm.runInContext(fs.readFileSync(__dirname+'/phase2.js','utf8'),c);
assert.equal(el('view').value,'solar');n+=11000;timer();assert.equal(el('view').value,'grid');
el('pause').onclick();n+=11000;timer();assert.equal(el('view').value,'grid');el('pause').onclick();el('previous').onclick();assert.equal(el('view').value,'solar');
n+=61000;timer();assert.equal(el('rest').hidden,false);n+=6000;timer();assert.equal(el('rest').hidden,true);
assert.match(el('stage').style.transform,/translate/);assert.equal(el('stage').style.opacity,1);assert(!classes.has('controls-visible'));
n=Date.parse('2026-12-27T23:30:00Z');timer();assert.equal(el('stage').style.opacity,.35);
vm.runInContext('wake()',c);assert.equal(el('rest').hidden,true);assert(classes.has('controls-visible'));
console.log('PASS: included views, timed rotation, pause/resume, previous, timed black rest/wake, idle controls, pixel shift, overnight dimming');
