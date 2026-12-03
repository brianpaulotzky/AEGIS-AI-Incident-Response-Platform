import numpy as np,pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import PoissonRegressor
import statsmodels.api as sm
from pathlib import Path
P=Path(__file__).parent
rng=np.random.default_rng(42)
r=pd.read_csv(P/'replay_scores.csv.gz'); rate=(r['Full boosting']>=.5).mean()
n=420;t=np.arange(n); dow=t%7; exposure=rng.poisson(2400+1.8*t); risk=rng.normal(0,1,n); mu=exposure*rate*np.exp(.22*np.sin(2*np.pi*dow/7)+.16*risk); y=rng.negative_binomial(35,35/(35+mu)); pd.DataFrame(dict(day=pd.date_range('2025-01-01',periods=n),events=exposure,risk=risk,cases=y)).to_csv(P/'daily.csv',index=False)
X=np.column_stack([np.sin(2*np.pi*dow/7),np.cos(2*np.pi*dow/7),t/420,np.roll(exposure,1)/2400,np.roll(risk,1),np.roll(y,1)/250,np.roll(y,7)/250])[7:]; Y=y[7:]
rows=[]
for end in range(336,420):
 a=y[:end]; x=X[:end-7]; target=Y[:end-7]; z=X[end-7:end-6]; out={'Seasonal naive':a[-7]}
 out['ETS']=ExponentialSmoothing(a,trend='add',seasonal='add',seasonal_periods=7).fit().forecast(1)[0]
 out['SARIMA']=SARIMAX(a,order=(1,0,0),seasonal_order=(1,0,0,7),trend='c').fit(disp=False,maxiter=60).forecast(1)[0]
 for name,m in [('Poisson',PoissonRegressor(alpha=.1)),('Boosting',HistGradientBoostingRegressor(loss='poisson',max_iter=60,max_leaf_nodes=12,random_state=42))]:
  m.fit(x,target);out[name]=m.predict(z)[0]
 m=sm.GLM(target,sm.add_constant(x,has_constant='add'),family=sm.families.NegativeBinomial(alpha=1/35)).fit();out['Negative binomial']=m.predict(sm.add_constant(z,has_constant='add'))[0]
 for k,v in out.items():rows.append((end,k,y[end],max(0,v),'validation' if end<378 else 'test'))
p=pd.DataFrame(rows,columns=['day','model','actual','forecast','split']);p.to_csv(P/'predictions.csv',index=False);p['ae']=abs(p.actual-p.forecast);p['se']=p.ae**2
m=p.groupby(['split','model']).agg(MAE=('ae','mean'),RMSE=('se','mean')).reset_index();m.RMSE=m.RMSE**.5;m.to_csv(P/'metrics.csv',index=False);champ=m[m.split=='validation'].sort_values('MAE').iloc[0].model
v=p[(p.model==champ)&(p.split=='validation')];q=np.quantile(v.ae,.9,method='higher');test=p[(p.model==champ)&(p.split=='test')];print(m.to_string(index=False));print('champion',champ,'interval radius',q,'coverage',np.mean(test.ae<=q),'replay rate',rate)
errors=(v.actual-v.forecast).to_numpy(); demands=np.maximum(0,np.rint(test.forecast.to_numpy()[None,:]+rng.choice(errors,(2000,len(test))))).astype(int);results=[]
for staff in range(4,17):
 backlog=np.zeros(len(demands));anyback=np.zeros(len(demands),bool);peak=backlog.copy()
 for arrivals in demands.T:
  backlog=np.maximum(0,backlog+arrivals-staff*45);anyback|=backlog>0;peak=np.maximum(peak,backlog)
 results.append((staff,staff*45,anyback.mean(),backlog.mean(),np.quantile(peak,.95)))
s=pd.DataFrame(results,columns=['shifts','daily_capacity','prob_any_day_end_backlog','mean_final_backlog','p95_peak_backlog']);s.to_csv(P/'staffing.csv',index=False);print(s.to_string(index=False));assert len(p)==504 and s.prob_any_day_end_backlog.is_monotonic_decreasing
