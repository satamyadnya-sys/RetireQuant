"""Read-only V3 evidence and bounded hypothetical experiments.

The baseline and interactive experiments are deliberately separated. No account
data, live prices, personalized recommendations or remote calls are used.
"""
from pathlib import Path
import json
import sys
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / 'results'
sys.path.insert(0, str(ROOT / 'src'))
from retire_sim import simulate, FAIL
from run_phase4 import generate, N as BASE_PATHS

NAMES = {
    'S1': 'Strategy 1 · Equity/debt',
    'S2': 'Strategy 2 · Bucket',
    'CTRL': '70:30 control',
    'MATCH': 'Matched-equity control',
}
SHORT_NAMES = {'S1':'Strategy 1','S2':'Strategy 2','CTRL':'70:30 control','MATCH':'Matched control'}
COLORS = {'S1':'#326AB0','S2':'#0D8179','CTRL':'#CF8942','MATCH':'#7B61A2'}
SCENARIOS = {'A':'Optimistic','B':'Moderate','C':'Pessimistic','D':'Early crash','E':'Stagnation','Drev':'Late crash (reversed)'}
STRATEGIES = tuple(NAMES)
METRIC_HELP = {
 'success':'Share of simulated paths with no year having a combined cash-need shortfall of ₹500 or more.',
 'real_med':'Median ending balance in year-zero purchasing power, net of accrued model tax.',
 'depleted':'Share with at least one combined annual cash-need shortfall of ₹500 or more.',
 'erosion_end':'Share ending with real wealth below ₹100 lakh in year-zero purchasing power.',
}

def load_saved(root=RESULTS):
    root=Path(root)
    return (
        json.loads((root/'phase4_base.json').read_text()),
        pd.DataFrame(json.loads((root/'phase4_sens.json').read_text())),
        json.loads((root/'phase5.json').read_text()),
        pd.read_csv(root/'retirement_phase3_annual.csv'),
        json.loads((root/'phase4_base_V2.json').read_text()),
    )

def metrics_table(base, horizon, strategies=STRATEGIES):
    return pd.DataFrame([
        {'key':k,'Strategy':SHORT_NAMES[k],
         'Funding success (%)':100*base['horizon'][k][str(horizon)]['success'],
         'Cash-need shortfall (%)':100*base['horizon'][k][str(horizon)]['depleted'],
         'Median real balance (₹ L)':base['horizon'][k][str(horizon)]['real_med'],
         '5th percentile (₹ L)':base['horizon'][k][str(horizon)]['real_p5'],
         '95th percentile (₹ L)':base['horizon'][k][str(horizon)]['real_p95'],
         'Real balance below ₹100 L (%)':100*base['horizon'][k][str(horizon)]['erosion_end']}
        for k in strategies
    ])

def depletion_frame(base, horizon=40, strategies=STRATEGIES):
    return pd.DataFrame([{'Year':i+1,'Strategy':SHORT_NAMES[k],'Cash-need shortfall (%)':100*x}
        for k in strategies for i,x in enumerate(base['depletion'][k][:horizon])])

def bands_frame(base, strategies=STRATEGIES):
    return pd.DataFrame([{'Year':i+1,'Strategy':SHORT_NAMES[k],'P5':p5,'Median':median,'P95':p95}
        for k in strategies for i,(p5,median,p95) in enumerate(zip(*base['bands'][k]))])

def fixed_scenario(annual, scenario, strategies):
    return annual[(annual.scenario==scenario)&annual.strategy.isin(strategies)].copy().assign(
        Strategy=lambda x:x.strategy.map(SHORT_NAMES))
    
def sensitivity_frame(sens, group, strategies, metric):
    data=sens[(sens.group==group)&sens.strategy.isin(strategies)].copy()
    data['Strategy']=data.strategy.map(SHORT_NAMES)
    data['Metric']=data[metric]*(100 if metric in ('success','depleted','erosion_end') else 1)
    return data

def experiment(*, corpus=200., expense=10., years=30, equity=.11, inflation=.06,
               volatility=.20, paths=250, seed=42, timing='annual'):
    """Same V3 model and generator; smaller first-N sample for research speed.

    The matched benchmark is not recalibrated interactively, so it is omitted.
    This is not a retirement planning service, and performs no optimization.
    """
    if paths not in (100,250,500,1000) or not 15<=years<=40:
        raise ValueError('Unsupported experiment size or horizon.')
    if not (50<=corpus<=500 and 2<=expense<=20 and .06<=equity<=.14 and .02<=inflation<=.10
            and .20<=volatility<=.30 and timing in ('annual','monthly')):
        raise ValueError('Experiment inputs outside defined research bounds.')
    P=generate(seed=seed,eq=equity,vol=volatility,infl=inflation,start=inflation)
    summary=[];curve=[];bands=[]
    for k in ('S1','S2','CTRL'):
        arr=np.empty((paths,years,11))
        for i in range(paths):
            path={name:P[name][i,:years].tolist() for name in ('eq','debt','liq','hyb','infl')}
            arr[i]=simulate(k,path,corpus0=corpus,expense0=expense,periods=1 if timing=='annual' else 12,record=False)
        failed=np.maximum.accumulate(arr[:,:,0]>=FAIL,axis=1)
        real=arr[:,:,2]
        lo,med,hi=np.percentile(real,[5,50,95],axis=0)
        summary.append({'Strategy':SHORT_NAMES[k],'Funding success (%)':100*(1-failed[:,-1].mean()),
            'Median real balance (₹ L)':med[-1],'5th percentile (₹ L)':lo[-1],'95th percentile (₹ L)':hi[-1]})
        for i in range(years):
            curve.append({'Year':i+1,'Strategy':SHORT_NAMES[k],'Cash-need shortfall (%)':100*failed[:,i].mean()})
            bands.append({'Year':i+1,'Strategy':SHORT_NAMES[k],'P5':lo[i],'Median':med[i],'P95':hi[i]})
    return pd.DataFrame(summary),pd.DataFrame(curve),pd.DataFrame(bands)
