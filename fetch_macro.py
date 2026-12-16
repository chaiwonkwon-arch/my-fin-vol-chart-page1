"""Barbell v4: date-aware collection; no fabricated fallback observations."""
import argparse, json, os, sys, math
from pathlib import Path
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from urllib.request import urlopen
from urllib.parse import urlencode
import pandas as pd
ROOT=Path(__file__).resolve().parent
CACHE=ROOT/'data_cache'
FRED={'walcl':'WALCL','tga':'WDTGAL','rrp':'RRPONTSYD','ust10y':'DGS10','ust2y':'DGS2','hySpread':'BAMLH0A0HYM2','bei10y':'T10YIE','nfci':'NFCI','real10y':'DFII10','sofr':'SOFR','iorb':'IORB'}
YF={'sp500':'^GSPC','dxy':'DX-Y.NYB','wti':'CL=F','vix':'^VIX','move':'^MOVE'}
OPTIONAL={'naaim':'naaim.csv','putCallRaw':'put_call.csv','earningsYield':'forward_earnings_yield.csv','hyArchive':'hy_oas.csv'}
# Conservative estimated availability, NOT a vintage database.
LAG={k:2 for k in FRED}
LAG.update({'nfci':5,'rrp':1})
MAXAGE={'netLiquidity':12,'netLiquidityAbs':12,'nfci':15,'naaim':14,'earningsYield':45,'erp':45}
def finite(v):
    try: return math.isfinite(float(v))
    except (ValueError,TypeError): return False
def atomic(path,obj):
    tmp=path.with_suffix(path.suffix+'.tmp'); tmp.write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,separators=(',',':')),encoding='utf-8'); tmp.replace(path)
def clean(s):
    s=pd.to_numeric(s,errors='coerce'); s.index=pd.to_datetime(s.index).tz_localize(None).normalize()
    s=s[s.map(finite)]; return s[~s.index.duplicated(keep='last')].sort_index()
def cached(key,fetch,start,full,errors):
    CACHE.mkdir(exist_ok=True); p=CACHE/(key+'.csv')
    old=pd.Series(dtype=float)
    if p.exists(): old=clean(pd.read_csv(p,index_col='date')['value'])
    since=start if full or old.empty or old.index.min()>start+pd.Timedelta(days=35) else max(start,old.index.max()-pd.Timedelta(days=35))
    try:
        new=clean(fetch(since))
        if new.empty: raise ValueError('empty source')
        merged=clean(pd.concat([old,new])); merged=merged[merged.index>=start]; merged.rename('value').to_csv(p,index_label='date')
        return merged
    except Exception as e:
        # Exception text can contain credential-bearing URLs; never print it.
        errors[key]=type(e).__name__
        return old[old.index>=start] if len(old) else old
def fred(code,start):
    key=os.environ.get('FRED_API_KEY')
    if not key: raise RuntimeError('FRED_API_KEY required')
    q=urlencode(dict(series_id=code,api_key=key,file_type='json',observation_start=start.strftime('%Y-%m-%d'),limit=100000))
    with urlopen('https://api.stlouisfed.org/fred/series/observations?'+q,timeout=30) as r: obs=json.load(r)['observations']
    return pd.Series({o['date']:o['value'] for o in obs},dtype=object)
def yahoo(code,start):
    import yfinance as yf
    df=yf.download(code,start=start.date().isoformat(),interval='1d',auto_adjust=False,progress=False,threads=False,timeout=25)
    if df.empty: return pd.Series(dtype=float)
    c=df['Close']; return c.iloc[:,0] if isinstance(c,pd.DataFrame) else c
def align(s,idx,lag=0,maxage=7,available=None):
    if s.empty: return pd.DataFrame({'value':float('nan'),'obs':pd.NaT,'available':pd.NaT},index=idx)
    s=clean(s); dates=s.index
    avail=dates+pd.offsets.BDay(lag) if available is None else pd.DatetimeIndex(available)
    a=pd.DataFrame({'value':s.values,'obs':dates,'available':avail}).sort_values('available').drop_duplicates('available',keep='last')
    out=pd.merge_asof(pd.DataFrame({'date':idx}),a,left_on='date',right_on='available',direction='backward').set_index('date')
    out.loc[(out.index-out['obs']).dt.days>maxage,'value']=float('nan')
    return out
def read_optional(path):
    # Source-provided availability is mandatory; never assume survey/estimate publication dates.
    d=pd.read_csv(path); required={'date','available_date','value'}
    if not required<=set(d): raise ValueError('CSV requires date, available_date, value')
    d['date']=pd.to_datetime(d['date']).dt.normalize(); d['available_date']=pd.to_datetime(d['available_date']).dt.normalize()
    d['value']=pd.to_numeric(d['value'],errors='raise')
    if (d.available_date<d.date).any() or not d.value.map(finite).all() or d.date.duplicated().any(): raise ValueError('invalid dates/values')
    d=d.sort_values('date')
    return pd.Series(d.value.values,index=d.date),pd.DatetimeIndex(d.available_date)
def build(raw, optional, errors, years, end=None):
    # exclude current US session, even after close; guarantees no partial-day close.
    end=pd.Timestamp(end or datetime.now(ZoneInfo('America/New_York')).date())
    sp=raw['sp500']; idx=sp.index[sp.index<end]
    if len(idx)<60: raise ValueError('insufficient SP500 observations')
    aligned={}
    for k,s in raw.items():
        if k in ['walcl','tga','rrp']: continue
        aligned[k]=align(s,idx,LAG.get(k,0),MAXAGE.get(k,7))
    # Wednesday stock + Wednesday stock + overnight observation; publish conservatively Friday.
    if all(len(raw[k]) for k in ['walcl','tga','rrp']):
        weekly=pd.concat([raw['walcl'].rename('assets'),raw['tga'].rename('tga'),raw['rrp'].rename('rrp')],axis=1).reindex(raw['walcl'].index)
        nl=((weekly.assets-weekly.tga-weekly.rrp*1000)/1e6).dropna()
        previous=nl.reindex(nl.index-pd.Timedelta(days=28)); previous.index=nl.index
        change=(nl/previous-1)*100
        aligned['netLiquidityAbs']=align(nl,idx,2,12)
        aligned['netLiquidity']=align(change.dropna(),idx,2,12)
    for k,(s,a) in optional.items():
        if k=='hyArchive':
            archived=align(s,idx,available=a,maxage=7)
            base=aligned['hySpread']; aligned['hySpread']=base.combine_first(archived)
        elif k=='putCallRaw':
            # average actual observations, not forward-filled daily values; publication date=max of inputs
            avail=pd.Series(a,index=s.index)
            dates=pd.Series(avail.index,index=avail.index)
            smooth=s.rolling(5,min_periods=5).mean().dropna()
            for dt in smooth.index:
                window=avail.loc[:dt].tail(5)
                if (dt-window.index[0]).days>10: smooth.loc[dt]=float('nan')
            smooth=smooth.dropna()
            av=[avail.loc[:dt].tail(5).max() for dt in smooth.index]
            aligned['putCall']=align(smooth,idx,available=av,maxage=7)
        else: aligned[k]=align(s,idx,available=a,maxage=MAXAGE.get(k,7))
    def derive(key,a,b,op):
        if a not in aligned or b not in aligned:return
        x,y=aligned[a],aligned[b]
        z=x.copy(); z['value']=op(x.value,y.value); z['obs']=pd.concat([x.obs,y.obs],axis=1).min(axis=1); z['available']=pd.concat([x.available,y.available],axis=1).max(axis=1)
        aligned[key]=z
    derive('curve10y2y','ust10y','ust2y',lambda a,b:(a-b)*100)
    derive('erp','earningsYield','ust10y',lambda a,b:a-b)
    derive('fundingSpread','sofr','iorb',lambda a,b:(a-b)*100)
    keys=['sp500','netLiquidity','netLiquidityAbs','ust10y','ust2y','curve10y2y','hySpread','dxy','wti','bei10y','vix','move','naaim','putCall','erp','nfci','real10y','fundingSpread']
    def fmt(t): return t.strftime('%Y-%m-%d') if not pd.isna(t) else None
    rows=[]
    cutoff=idx.max()-pd.DateOffset(years=years)
    for dt in idx[idx>=cutoff]:
        vals={}; meta={}
        for k in keys:
            if k not in aligned:continue
            r=aligned[k].loc[dt]
            if finite(r.value): vals[k]=round(float(r.value),6);meta[k]=[fmt(r.obs),fmt(r.available)]
        rows.append({'date':fmt(dt),'v':vals,'m':meta})
    return {'schema':4,'mode':'collected','updated':datetime.now(timezone.utc).isoformat(),'requestedYears':years,'availability':'Conservative business-day lag estimates; revised historical observations, not ALFRED vintages. Optional CSV uses actual supplied dates.','errors':errors,'rows':rows,'sources':{**FRED,**YF,'netLiquidity':'WALCL-WDTGAL-RRPONTSYD','putCall':'CBOE actual CSV 5 observations','naaim':'licensed CSV','erp':'point-in-time earnings yield CSV minus DGS10','fundingSpread':'SOFR-IORB'}}
def publish(payload,out):
    atomic(out,payload)
    # External JS fallback allows offline/file:// operation without fetch.
    js=out.with_suffix('.js'); tmp=js.with_suffix('.js.tmp'); tmp.write_text('window.MACRO_DATA='+json.dumps(payload,ensure_ascii=False,allow_nan=False,separators=(',',':'))+';\n',encoding='utf-8');tmp.replace(js)
def main():
    p=argparse.ArgumentParser();p.add_argument('--years',type=int,default=10);p.add_argument('--full',action='store_true');p.add_argument('--output',type=Path,default=ROOT/'macro_data.json');p.add_argument('--allow-licensed-publish',action='store_true',help='Only after checking data redistribution rights');a=p.parse_args()
    if not 1<=a.years<=20:p.error('years must be 1–20')
    if not os.environ.get('FRED_API_KEY'):p.error('FRED_API_KEY not configured; existing snapshot preserved')
    start=pd.Timestamp(datetime.now(ZoneInfo('America/New_York')).date())-pd.DateOffset(years=a.years)-pd.Timedelta(days=400)
    errors={};raw={}
    for k,c in FRED.items():raw[k]=cached(k,lambda s,c=c:fred(c,s),start,a.full,errors)
    for k,c in YF.items():raw[k]=cached(k,lambda s,c=c:yahoo(c,s),start,a.full,errors)
    optional={}
    if a.allow_licensed_publish:
        for k,f in OPTIONAL.items():
            path=ROOT/'inputs'/f
            if path.exists():optional[k]=read_optional(path)
    if errors.get('sp500') or raw['sp500'].empty:sys.exit('SP500 collection failed: existing dashboard preserved')
    if len(raw['vix'])==0 or errors.get('vix'):sys.exit('VIX collection failed: existing dashboard preserved')
    if sum(len(raw[k])>0 for k in ['walcl','tga','ust10y','ust2y','dxy','wti','bei10y','nfci'])<6:sys.exit('Macro collection inadequate; existing dashboard preserved')
    payload=build(raw,optional,errors,a.years)
    if len(payload['rows'])<60:sys.exit('History insufficient')
    if a.output.exists():
        prev=json.loads(a.output.read_text()); old=prev.get('rows',[])
        if prev.get('mode')=='collected' and old and (payload['rows'][-1]['date']<old[-1]['date'] or payload['rows'][0]['date']>old[0]['date'] and a.years>=prev.get('requestedYears',a.years) and len(payload['rows'])<len(old)-10):sys.exit('History regression; existing dashboard preserved')
    publish(payload,a.output)
    print(f"{len(payload['rows'])} trading days, {payload['rows'][0]['date']} .. {payload['rows'][-1]['date']}; errors: {errors}")
if __name__=='__main__':main()
