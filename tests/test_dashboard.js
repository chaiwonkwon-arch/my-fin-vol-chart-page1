// DOM contract smoke test only: no browser rendering claim.
const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
const R=require('../regime'),data=require('../macro_data.json');
function elem(){let o={innerHTML:'',textContent:'',value:'',style:{},dataset:{},onclick:null,getBoundingClientRect:()=>({width:1100,height:350,left:0}),querySelectorAll:()=>[],getContext:()=>new Proxy({}, {get:(t,k)=>t[k]||(()=>{}),set:(t,k,v)=>(t[k]=v,true)}),classList:{toggle:()=>{}},showModal:()=>{},close:()=>{},click:()=>{},scrollIntoView:()=>{}};return o}
const el=new Map();const get=id=>{if(!el.has(id))el.set(id,elem());return el.get(id)};
const context={window:{Regime:R,MACRO_DATA:data,devicePixelRatio:1,addEventListener:()=>{}},document:{getElementById:get,body:elem()},localStorage:{getItem:()=>null,setItem:()=>{}},getComputedStyle:()=>({getPropertyValue:()=> '#617386'}),console,Number,Date,JSON,Math,Array,Object,Map,String,Set,clearTimeout,setTimeout};
vm.runInNewContext(fs.readFileSync(require('path').join(__dirname,'../dashboard.js'),'utf8'),context);
assert(get('coverage').textContent.includes('501'));
assert(get('notice').textContent.includes('제한 검증본'));
assert(get('regime').textContent.includes('방어'));
assert(get('metrics').innerHTML.includes('미확보'));
assert(get('freq').textContent.includes('501'));
get('selectedDate').value=0;get('selectedDate').onchange({target:{value:0}});
assert(get('regime').textContent.includes('판정 보류'));
get('latest').onclick();assert(get('regime').textContent.includes('방어'));
get('indicator').value='putCall';get('indicator').onchange();
console.log('Dashboard DOM contract smoke test passed (not visual browser).');
