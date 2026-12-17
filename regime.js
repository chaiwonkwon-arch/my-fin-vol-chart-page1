/* Deterministic sequential rule engine, shared by UI and tests. No future observations. */
(function(root){
const defs={
 netLiquidity:['순유동성 4주 변화율','%',[-0,-1,-2.2],-1,'macro','WALCL − WDTGAL − RRP, 전년 아닌 28일 전 대비'],
 ust10y:['미 국채 10년물','%',[4.25,4.5,4.75],1,'macro','명목 장기 할인율'],
 curve10y2y:['10Y–2Y 금리차','bp',[40,65,90],1,'context','기울기만으로 위기판정하지 않음; 10Y/2Y 변화의 방향 참고'],
 hySpread:['하이일드 OAS','%',[3.5,4.2,5],1,'macro','신용 스프레드; 장기 데이터 제한'],
 dxy:['달러 인덱스','pt',[102,103.5,105],1,'macro','달러 강세 수준'],
 wti:['WTI 선물','$/bbl',[78,85,95],1,'macro','에너지 비용 압력'],
 bei10y:['10년 BEI','%',[2.35,2.55,2.75],1,'macro','인플레이션 보상'],
 nfci:['Chicago Fed NFCI','',[0,.25,.5],1,'credit','HY OAS 미확보 구간의 대체 금융여건 지표; 서로 다른 단위'],
 vix:['VIX','pt',[20,26,32],1,'stress','주식 옵션 내재 변동성'],
 move:['MOVE','pt',[100,115,130],1,'stress','국채 옵션 내재 변동성'],
 naaim:['NAAIM 실제 노출도','%',[85,93,98],1,'heat','실제 주간 조사 CSV만 허용'],
 putCall:['실제 Put/Call 5일 평균','배',[.76,.70,.64],-1,'heat','CBOE 실제 거래비율 CSV; 지표 범주 고정'],
 erp:['선행 E/P − 10Y','%p',[1.2,.85,.55],-1,'heat','시점별 선행 이익수익률 입력 필요; ERP 자체는 아님'],
 momentum20:['S&P 500 20일 수익률','%',[4,7,10],1,'heat','실측 지수 기반 모멘텀; 투자자 포지션으로 명명하지 않음'],
 real10y:['10년 실질금리','%',[],1,'context','DFII10'],
 fundingSpread:['SOFR − IORB','bp',[],1,'context','자금시장 진단'],
 netLiquidityAbs:['순유동성 규모','$T',[],1,'context','동일 수요일 잔액'],
 legacyNetLiquidityAbs:['기존 혼합기준 유동성 (참고)','$T',[],1,'context','v3 자료; 판정 제외'],
 vtsRatio:['변동성 기간구조(VTS)','비율',[0.95,1.0,1.05],1,'stress','^VIX / ^VIX3M (1.05 초과 시 단기 투매 백워데이션)'],
 csad:['섹터 CSAD','%',[0.45,0.35,0.28],-1,'heat','미국 11개 섹터 일간 절대편차 (급락 시 급감하면 동조화 쏠림)'],
 amihudIlliq:['Amihud 비유동성','지수',[0.5,0.8,1.2],1,'stress','SPY 20일 이동평균 (×10^12), 상승 시 호가 공백 경고'],
 volTargetLev:['Vol-Target 레버리지','x',[1.3,1.6,1.85],1,'heat','min(2.0, 0.10 / 20일 실현변동성)'],
 ema50Dist:['EMA50 이격도','%',[],1,'context','^GSPC의 50일 지수이동평균 대비 괴리율(%)']
};
const labels=['판정 보류','추세 형성','과열 정점','방어·수축','반전 후보','중립·혼재'];
const colors=['#8996a5','#268366','#c58a19','#c34d55','#317dc1','#787e98'];
const weights={1:[70,20,10],2:[20,40,40],3:[0,30,70],4:[60,30,10],5:null,0:null};
const finite=x=>typeof x==='number'&&Number.isFinite(x);
function config(){return Object.fromEntries(Object.entries(defs).filter(([k,d])=>d[2].length).map(([k,d])=>[k,[...d[2]]]));}
function validate(c){const out=config();for(const k in out){if(c&&Object.hasOwn(c,k)){let a=c[k],dir=defs[k][3];if(!Array.isArray(a)||a.length!==3||!a.every(finite)||!((a[1]-a[0])*dir>0&&(a[2]-a[1])*dir>0))throw Error(k+' 임계치 순서 오류');out[k]=[...a];}}return out;}
function stage(k,v,c){let a=c[k];if(!finite(v)||!a)return null;let dir=defs[k][3];return a.reduce((n,t)=>n+((v-t)*dir>=0?1:0),0);}
function replay(rows,custom){
 const c=validate(custom);let result=[],prev=0,pending=0,days=0,panicStart=-1,reverseStart=-1;
 for(let i=0;i<rows.length;i++){
  let row=rows[i],v={...row.v},p=v.sp500,older=rows[i-20]?.v.sp500;
  if(finite(p)&&finite(older)&&older>0)v.momentum20=(p/older-1)*100;
  let evals={},relative={};for(let k in defs){
   evals[k]=stage(k,v[k],c);
   // Compare only against preceding values; report diagnostic percentile, not a calibrated threshold.
   let hist=rows.slice(Math.max(0,i-252),i).map(r=>r.v[k]).filter(finite);
   if(hist.length>=120&&finite(v[k]))relative[k]=100*(hist.filter(x=>x<v[k]).length+.5*hist.filter(x=>x===v[k]).length)/hist.length;
  }
  let macro=['netLiquidity','ust10y','dxy','wti','bei10y',finite(v.hySpread)?'hySpread':'nfci'];let known=macro.filter(k=>evals[k]!==null);
  let high=known.filter(k=>evals[k]>=2).length,crisis=known.filter(k=>evals[k]===3).length;
  let hiV=evals.vix>=2||evals.move>=2,macroSevere=crisis>=1||high>=2;
  let credit=finite(v.hySpread)?'HY OAS':finite(v.nfci)?'NFCI 대체':'신용자료 없음';
  let ma=(n)=>{let a=rows.slice(i-n+1,i+1).map(x=>x.v.sp500);return a.length===n&&a.every(finite)?a.reduce((s,x)=>s+x,0)/n:null};
  let ma5=ma(5),ma20=ma(20),ma60=ma(60);
  let hasCore=known.length>=4&&finite(v.vix)&&finite(p)&&finite(ma60);
  let heat=['naaim','putCall','erp','momentum20'].filter(k=>evals[k]>=2).length+(finite(v.vix)&&v.vix<=13?1:0);
  let peak=Math.max(...rows.slice(Math.max(0,i-19),i+1).map(x=>x.v.vix).filter(finite));
  let fall=finite(v.vix)&&peak>0?(1-v.vix/peak)*100:null;
  let falling=finite(rows[i-2]?.v.vix)&&v.vix<rows[i-2].v.vix;
  let prior=result[i-1],improving=prior&&high<=prior.high&&crisis<=prior.crisis;
  let potential=panicStart>=0&&i-panicStart<=60&&finite(fall)&&fall>=15&&falling&&v.vix<32&&finite(ma5)&&p>ma5&&improving;
  let holdReverse=prev===4&&i-reverseStart<5&&!hiV&&improving;
  let raw=0,reason='';
  if(!hasCore){reason='필수자료 또는 60일 준비구간 부족';}
  else if((prior?.id===3&&potential)||holdReverse){raw=4;reason='최근 방어 국면 + VIX 고점 대비 15% 이상 하락 + 5일선 회복 + 거시악화 제한';}
  else if(macroSevere||hiV){raw=3;reason='거시 경계 다수 또는 극단 / 변동성 스트레스';}
  else if(heat>=2&&p>ma20){raw=2;reason='독립적으로 명명한 과열 조건 2개 이상 및 상승 추세';}
  else if(p>ma20&&p>ma60&&high===0){raw=1;reason='20·60일선 상회, 거시 경계 없음';}
  else{raw=5;reason='혼재: 추세 또는 과열·반전 확인 부족';}
  // Avoid double-counting VIX and its own transforms; optional heat not manufactured.
  if(raw===0||raw===3||raw===4){prev=raw;pending=raw;days=0;}
  else if(raw===prev){pending=raw;days=0;}
  else{if(raw!==pending){pending=raw;days=1;}else days++;if(days>=2||prev===0||prev===4){prev=raw;days=0;}}
  if(prev===3&&prior?.id!==3)panicStart=i;
  if(prev===4&&prior?.id!==4)reverseStart=i;
  let quality=(!finite(v.netLiquidity)||!finite(v.hySpread)||['naaim','putCall','erp'].some(k=>!finite(v[k])))?'제한':'확장';
  let s1Signal=(finite(v.vtsRatio)&&v.vtsRatio>=1.05)||(finite(relative.csad)&&relative.csad<=15);
   let panicType=prev!==3?null:(macroSevere?'System 2(거시·신용)':s1Signal?'System 1(단기 투매)':'혼합');
  result.push({date:row.date,id:prev,raw,reason:prev===raw?reason:'전환 확인 대기(2거래일): 
  result.push({date:row.date,id:prev,raw,reason:prev===raw?reason:'전환 확인 대기(2거래일): '+reason,v,evals,known:known.length,high,crisis,credit,quality,fall,ma20,ma60,heat,relative,panicType});
 }
 return result;
}
const api={defs,labels,colors,weights,config,validate,stage,replay};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.Regime=api;
})(typeof window!=='undefined'?window:globalThis);

