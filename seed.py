"""Convert user-supplied v3 snapshot, without pretending it is freshly collected."""
import json,sys
from pathlib import Path
from fetch_macro import publish
d=json.loads(Path(sys.argv[1]).read_text()); ts=d['timeseries']; maps={k:{x['time']:x['value'] for x in a} for k,a in ts.items()}
# Omit contaminated ERP, simulated NAAIM/PCR and mixed-basis net liquidity from signals.
# Only the original net liquidity series is retained separately for visual reference.
keep=['sp500','ust10y','curve10y2y','hySpread','dxy','wti','bei10y','vix','move']
dates=sorted(maps['sp500']); rows=[]
for i,dt in enumerate(dates):
    v={};m={}
    for k in keep:
        lag=2 if k in ['ust10y','curve10y2y','hySpread','bei10y'] else 0
        if i<lag:continue
        obs=dates[i-lag]
        if obs in maps[k]:v[k]=maps[k][obs];m[k]=[obs,dt]
    if dt in maps['netLiquidityAbs']:v['legacyNetLiquidityAbs']=maps['netLiquidityAbs'][dt];m['legacyNetLiquidityAbs']=[dt,dt]
    rows.append({'date':dt,'v':v,'m':m})
publish({'schema':4,'mode':'legacy-preview','updated':d['lastUpdated'],'requestedYears':10,'availability':'User-supplied v3 snapshot; FRED series shifted two trading sessions approximately, original publication dates not recoverable. Legacy liquidity excluded from signal.','errors':{},'rows':rows,'sources':{'legacyNetLiquidityAbs':'v3 mixed-basis reference only'}},Path(__file__).with_name('macro_data.json'))
