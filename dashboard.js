(function(){
'use strict';
const R=window.Regime,$=id=>document.getElementById(id),num=(v,d=2)=>Number.isFinite(v)?v.toLocaleString('en-US',{maximumFractionDigits:d,minimumFractionDigits:d}):'—',esc=s=>String(s??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]));
const stages=['안정','주의','경계','극단'],stageColors=['#268366','#bf8b25','#d16d33','#c34d55'];
let config=R.config();try{config=R.validate(JSON.parse(localStorage.getItem('barbell-v4-config')))}catch(e){}
let data,rows=[],results=[],selected=0,years=0,detailYears=0,editing='',bounds=null;
function save(){try{localStorage.setItem('barbell-v4-config',JSON.stringify(config))}catch(e){}}
function visibleBy(y){
  if(!y)return results;
  let end=new Date(results.at(-1).date+'T00:00:00Z');
  end.setUTCFullYear(end.getUTCFullYear()-y);
  let from=end.toISOString().slice(0,10);
  return results.filter(r=>r.date>=from);
}
function visible(){return visibleBy(years);}
function renderPeriods(){
  const list=[[1,'1Y'],[3,'3Y'],[5,'5Y'],[10,'10Y'],[0,'ALL']];
  $('periods').innerHTML=list.map(([y,t])=>'<button data-y="'+y+'" class="'+(years===y?'active':'')+'">'+t+'</button>').join('');
  $('periods').querySelectorAll('button').forEach(b=>b.onclick=()=>{years=+b.dataset.y;renderPeriods();renderCharts()});
  if($('detailPeriods')){
    $('detailPeriods').innerHTML=list.map(([y,t])=>'<button data-dy="'+y+'" class="'+(detailYears===y?'active':'')+'">'+t+'</button>').join('');
    $('detailPeriods').querySelectorAll('button').forEach(b=>b.onclick=()=>{detailYears=+b.dataset.dy;renderPeriods();drawDetail()});
  }
}
function initialize(payload){if(payload?.schema!==4||!Array.isArray(payload.rows)||!payload.rows.length)throw Error('v4 JSON 데이터 형식 오류');
 const ok=payload.rows.every((r,i)=>/^\d{4}-\d{2}-\d{2}$/.test(r.date)&&r.v&&(!i||payload.rows[i-1].date<r.date)&&Number.isFinite(r.v.sp500));if(!ok)throw Error('데이터 날짜/지수 검증 실패');
 data=payload;rows=payload.rows;selected=rows.length-1;results=R.replay(rows,config);$('selectedDate').innerHTML=rows.map((r,i)=>'<option value="'+i+'">'+esc(r.date)+'</option>').reverse().join('');
 $('coverage').textContent=rows[0].date+' ~ '+rows.at(-1).date+' / '+rows.length.toLocaleString()+' 거래일 · 요청 '+(payload.requestedYears||10)+'년 · 수집/첨부 '+String(payload.updated||'').slice(0,16);
 $('notice').textContent=(data.mode==='legacy-preview'?'첨부 v3 데이터 기반 제한 검증본: 약 2년만 표시. 수정된 순유동성과 실제 NAAIM·Put/Call·선행 E/P는 미확보이며 판정에서 제외. 10년 수집은 GitHub Actions 실행 후 반영.':'수집된 데이터 기준 · 실제 이용가능일은 추정 또는 공급자가 제공한 날짜. 결측·오류 자료는 판정에서 제외(선택일 미발행 시 직전 최신 발행분 표시).')+' '+(Object.keys(payload.errors||{}).length?'수집 실패: '+Object.keys(payload.errors).join(', '):'');
 const keys=Object.keys(R.defs);$('indicator').innerHTML=keys.map(k=>'<option value="'+k+'">'+esc(R.defs[k][0])+'</option>').join('');$('indicator').value='vix';
 renderPeriods();renderSelected();renderCharts();}
function choose(i){selected=Math.max(0,Math.min(rows.length-1,i));renderSelected();renderCharts();}
function renderSelected(){
 let r=results[selected],m=rows[selected].m||{},id=r.id;
 $('selectedDate').value=selected;$('regime').textContent=id+' · '+R.labels[id];$('regime').style.color=R.colors[id];$('reason').textContent=r.reason;$('quality').textContent='거시 '+r.known+'/6 · 경계 '+r.high+' · 과열 조건 '+r.heat+' · 자료 '+r.quality+(r.panicType?' · '+r.panicType:'');
 $('price').textContent=num(r.v.sp500,0);$('market').textContent='VIX '+num(r.v.vix,1)+' · MOVE '+num(r.v.move,1)+' · 20일 수익률 '+num(r.v.momentum20,1)+'%';$('credit').textContent=r.credit+' / VIX 20일 고점 대비 하락 '+num(r.fall,1)+'%';
 let w=R.weights[id];$('alloc').textContent=w?w.join(' / ')+'%':'목표 비중 미정';$('allocbar').innerHTML=w?[85,...w.map(x=>x*.15)].map((n,i)=>'<span style="width:'+n+'%;background:'+['#597184','#36a576','#4e83bd','#d8b354'][i]+'"></span>').join(''):'';$('allocnote').textContent=w?'전체 Core 85% 고정 가정 · 전술 비중 모델값 (실행 아님)':'중립·판정 보류: 신규 목표 비중 부여하지 않음';
 $('metrics').innerHTML=Object.entries(R.defs).filter(([k,d])=>d[2].length||['nfci','real10y','fundingSpread','netLiquidityAbs','ema50Dist','legacyNetLiquidityAbs'].includes(k)).filter(([k])=>k!=='legacyNetLiquidityAbs'||data.mode==='legacy-preview').map(([k,d])=>{
 let s=r.evals[k],v=r.v[k],date=m[k],isFallback=false;
 if(!Number.isFinite(v)){
   for(let j=selected-1;j>=0;j--){
     if(Number.isFinite(results[j].v[k])){
       v=results[j].v[k];
       date=rows[j].m?.[k];
       s=results[j].evals[k];
       isFallback=true;
       break;
     }
   }
 }
 return '<article class="metric"><div class="row"><strong>'+esc(d[0])+'</strong><span class="pill" style="color:'+(s===null?'var(--muted)':stageColors[s])+'">'+(s===null?(Number.isFinite(v)?'참고':'미확보'):s+' '+stages[s])+'</span></div><div class="val">'+num(v,k==='sp500'?0:2)+' <small class="muted">'+esc(d[1])+'</small></div><div class="desc">'+esc(d[5])+'</div><div class="muted">'+(date?'관측 '+esc(date[0])+' / 이용 '+esc(date[1])+(isFallback?' (직전 최신치 표시)':''):k==='momentum20'&&Number.isFinite(v)?'해당일 지수에서 산출':'자료 없음')+'</div><div class="muted">'+(Number.isFinite(r.relative[k])?'과거 252일 백분위 '+num(r.relative[k],0)+'%':'')+'</div><div class="row">'+(config[k]?'<button data-edit="'+k+'">임계치 '+config[k].join(' / ')+'</button>':'')+'<button data-chart="'+k+'">차트</button></div></article>'}).join('');
 $('metrics').querySelectorAll('[data-edit]').forEach(b=>b.onclick=()=>openEdit(b.dataset.edit));$('metrics').querySelectorAll('[data-chart]').forEach(b=>b.onclick=()=>{$('indicator').value=b.dataset.chart;drawDetail();$('detailChart').scrollIntoView({behavior:'smooth',block:'center'})});
 $('sourceStatus').innerHTML='<table><thead><tr><th>지표</th><th>관측일</th><th>상태</th></tr></thead><tbody>'+Object.entries(R.defs).filter(([k,d])=>d[2].length).map(([k,d])=>'<tr><td>'+esc(d[0])+'</td><td>'+esc(m[k]?.[0]||'—')+'</td><td>'+(Number.isFinite(r.v[k])?'있음':'미확보')+'</td></tr>').join('')+'</tbody></table>';
}
function canvas(id){let el=$(id),rect=el.getBoundingClientRect(),w=Math.max(250,rect.width),h=rect.height||250,dpr=Math.min(2,window.devicePixelRatio||1);el.width=w*dpr;el.height=h*dpr;let c=el.getContext('2d');c.scale(dpr,dpr);return {el,c,w,h,ink:getComputedStyle(document.body).getPropertyValue('--muted').trim()};}
function plot(id,a,key,main){
 const {c,w,h,ink}=canvas(id),x0=57,y0=15,x1=w-15,y1=h-37;let vs=a.map(r=>r.v[key]).filter(Number.isFinite),thresholds=main?[]:config[key]||[];
 if(!vs.length){c.fillStyle=ink;c.font='14px system-ui';c.fillText('선택 기간에 확보된 데이터가 없습니다.',20,50);return}
 let min=Math.min(...vs,...thresholds),max=Math.max(...vs,...thresholds),pad=(max-min)*.08||1;min-=pad;max+=pad;
 const dx=(x1-x0)/Math.max(1,a.length-1),X=i=>x0+i*dx,Y=v=>y1-(v-min)/(max-min)*(y1-y0);
 if(main){bounds={a,x0,x1,dx};a.forEach((r,i)=>{c.fillStyle=R.colors[r.id]+'28';c.fillRect(Math.max(x0,X(i)-dx/2),y0,Math.min(x1,X(i)+dx/2)-Math.max(x0,X(i)-dx/2),y1-y0);c.fillStyle=R.colors[r.id];c.fillRect(Math.max(x0,X(i)-dx/2),y1+5,Math.max(1,dx),7);});}
 c.font='11px system-ui';c.textAlign='right';c.fillStyle=ink;
 for(let j=0;j<=4;j++){let y=y0+(y1-y0)*j/4;c.strokeStyle=ink+'35';c.beginPath();c.moveTo(x0,y);c.lineTo(x1,y);c.stroke();c.fillText(num(max-(max-min)*j/4,main?0:2),x0-5,y+4);}
 thresholds.forEach((v,i)=>{c.strokeStyle=stageColors[i+1];c.setLineDash([5,4]);c.beginPath();c.moveTo(x0,Y(v));c.lineTo(x1,Y(v));c.stroke();c.setLineDash([]);});
 c.strokeStyle=main?'#2b6ea4':'#25866c';c.lineWidth=1.8;c.beginPath();let started=false;a.forEach((r,i)=>{let v=r.v[key];if(!Number.isFinite(v)){started=false;return}if(started)c.lineTo(X(i),Y(v));else{c.moveTo(X(i),Y(v));started=true}});c.stroke();
 let chosen=a.findIndex(r=>r.date===results[selected].date);if(chosen>=0){c.strokeStyle=ink;c.setLineDash([3,3]);c.beginPath();c.moveTo(X(chosen),y0);c.lineTo(X(chosen),y1);c.stroke();c.setLineDash([]);if(Number.isFinite(a[chosen].v[key])){c.fillStyle='#2b6ea4';c.beginPath();c.arc(X(chosen),Y(a[chosen].v[key]),4,0,Math.PI*2);c.fill();}}
 c.fillStyle=ink;c.textAlign='center';let n=w<500?3:6;for(let j=0;j<n;j++){let i=Math.round((a.length-1)*j/(n-1));c.fillText(a[i].date.slice(0,7),X(i),h-5);}
}
function drawDetail(){plot('detailChart',visibleBy(detailYears),$('indicator').value,false);}
function renderCharts(){if(!results.length)return;let a=visible();plot('historyChart',a,'sp500',true);drawDetail();
 let counts=R.labels.map((_,id)=>a.filter(r=>r.id===id).length),sw=a.slice(1).filter((r,i)=>r.id!==a[i].id).length;
 $('freq').textContent=a.length+' 거래일 · '+a[0].date+' ~ '+a.at(-1).date+' · 전환 '+sw+'회';
 $('dist').innerHTML=R.labels.map((l,i)=>'<div style="margin:8px 0"><div class="row" style="justify-content:space-between"><span>'+esc(l)+'</span><span>'+counts[i]+'일 · '+(counts[i]/a.length*100).toFixed(1)+'%</span></div><div class="bars" style="height:8px;background:var(--line)"><span style="width:'+counts[i]/a.length*100+'%;background:'+R.colors[i]+'"></span></div></div>').join('');
}
function openEdit(k){editing=k;$('editTitle').textContent=R.defs[k][0];$('editInfo').textContent=R.defs[k][5]+' · '+(R.defs[k][3]===1?'높을수록 단계 상승':'낮을수록 단계 상승');$('fields').innerHTML=config[k].map((v,i)=>'<label class="field">'+(i+1)+'단계 임계치<input id="threshold'+i+'" type="number" step="any" value="'+v+'"></label>').join('');$('editError').textContent='';$('edit').showModal();}
function updateConfig(c){config=R.validate(c);save();results=R.replay(rows,config);renderSelected();renderCharts();}
$('apply').onclick=()=>{try{let a=[0,1,2].map(i=>{let e=$('threshold'+i);return e.value.trim()===''?NaN:Number(e.value)});updateConfig({...config,[editing]:a});$('edit').close()}catch(e){$('editError').textContent=e.message}};
$('reset').onclick=()=>{if(confirm('모든 사용자 임계치를 기본값으로 복원합니까?'))updateConfig(R.config())};
$('download').onclick=()=>{let a=document.createElement('a'),u=URL.createObjectURL(new Blob([JSON.stringify({schema:4,thresholds:config},null,2)],{type:'application/json'}));a.href=u;a.download='barbell_v4_thresholds.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)};
$('upload').onclick=()=>$('import').click();$('import').onchange=async e=>{try{let f=e.target.files[0];if(!f)return;let j=JSON.parse(await f.text());if(j.schema!==4||!j.thresholds)throw Error('v4 임계치 파일 필요');updateConfig(j.thresholds)}catch(err){alert(err.message)}finally{e.target.value=''}};
$('theme').onclick=()=>{document.body.classList.toggle('dark');renderCharts()};$('indicator').onchange=drawDetail;$('selectedDate').onchange=e=>choose(+e.target.value);$('latest').onclick=()=>choose(rows.length-1);
$('historyChart').onclick=e=>{if(!bounds)return;let x=e.clientX-$('historyChart').getBoundingClientRect().left;let i=Math.max(0,Math.min(bounds.a.length-1,Math.round((x-bounds.x0)/bounds.dx)));choose(results.findIndex(r=>r.date===bounds.a[i].date))};
$('refresh').onclick=async()=>{try{let r=await fetch('./macro_data.json?t='+Date.now(),{cache:'no-store'});if(!r.ok)throw Error('HTTP '+r.status);initialize(await r.json())}catch(e){$('notice').textContent+=' · 최신 JSON 로드 실패: 현재 파일 유지.'}};
$('legend').innerHTML=R.labels.map((l,i)=>'<span><i class="dot" style="background:'+R.colors[i]+'"></i>'+l+'</span>').join('');
$('playbook').innerHTML=['자료·준비구간 부족','20·60일선 상회 + 거시 경계 없음','과열 조건 2개 이상 + 상승 추세','거시 극단/경계 다수 또는 변동성 스트레스','방어 이력 + VIX 고점 대비 하락 + 가격 회복','혼재·추세 불확실'].map((s,i)=>'<tr><td style="color:'+R.colors[i]+'">'+i+' · '+R.labels[i]+'</td><td>'+s+'</td><td>'+(R.weights[i]?.join(' / ')||'미정')+'</td></tr>').join('');
let resize;window.addEventListener('resize',()=>{clearTimeout(resize);resize=setTimeout(renderCharts,80)});
try{initialize(window.MACRO_DATA)}catch(e){$('notice').textContent='데이터 로드 오류: '+e.message}
})();
