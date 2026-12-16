const assert=require('node:assert/strict');
const R=require('../regime');
const seed=require('../macro_data.json');
assert.equal(R.stage('vix',26,R.config()),2);
assert.equal(R.stage('putCall',.7,R.config()),2);
assert.equal(R.stage('naaim',undefined,R.config()),null);
assert.throws(()=>R.validate({vix:[30,20,40]}));
assert.throws(()=>R.validate({vix:[20,Infinity,40]}));
let r=R.replay(seed.rows);
assert.equal(r.length,seed.rows.length);assert.equal(r[0].id,0);assert(r.slice(59).some(x=>x.id!==0));
if(seed.mode==='legacy-preview'){assert.equal(r.length,501);assert(r.every(x=>x.evals.naaim===null&&x.evals.putCall===null&&x.evals.erp===null&&x.evals.netLiquidity===null));}
assert.deepEqual(R.replay(seed.rows.slice(0,250)),r.slice(0,250)); // no future leakage from engine
assert.deepEqual(R.replay(seed.rows),r);
let rows=Array.from({length:90},(_,i)=>({date:new Date(Date.UTC(2020,0,1+i)).toISOString().slice(0,10),v:{sp500:100+i,ust10y:3,netLiquidity:1,dxy:99,wti:60,bei10y:2.1,hySpread:3,vix:15,move:90}}));
rows[65].v.vix=40; rows[66].v.vix=38;rows[67].v.vix=31;
let x=R.replay(rows);
assert.equal(x[64].id,1);assert.equal(x[65].id,3);assert.equal(x[67].id,4);
const no=rows.map(r=>({...r,v:{sp500:r.v.sp500,vix:r.v.vix}}));assert(R.replay(no).every(x=>x.id===0));
let long=Array.from({length:2600},(_,i)=>({date:new Date(Date.UTC(2016,0,1+i)).toISOString().slice(0,10),v:{sp500:100+i/10,ust10y:3,netLiquidity:1,dxy:99,wti:60,bei10y:2.1,nfci:-.3,vix:15,move:90}}));assert.equal(R.replay(long).length,2600);
const c={};r.forEach(x=>c[x.id]=(c[x.id]||0)+1);console.log('Regime tests passed; snapshot counts:',c);
