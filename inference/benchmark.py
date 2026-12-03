import numpy as np,pandas as pd,joblib
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score,roc_auc_score,precision_score,recall_score
from .generator import generate
base=list('abcd')+[c+'_'+z for c in 'abcd' for z in ['mean','delta']]+['peer_count']
def features(d):
 d=d.copy(); g=d.groupby('account',sort=False)
 for c in 'abcd':
  for w in [3,8,16]: d[f'{c}_avg{w}']=g[c].transform(lambda s:s.rolling(w,min_periods=1).mean())
  h=g[c].transform(lambda s:s.shift().expanding().mean()).fillna(0)
  sd=g[c].transform(lambda s:s.shift().expanding().std()).fillna(1)
  d[c+'_z']=(d[c]-h)/sd.clip(lower=.5)
  d[c+'_ewm']=g[c].transform(lambda s:s.ewm(span=8).mean())
  d[c+'_contrast']=d[c+'_avg3']-d[c+'_avg16']
  d[c+'_peerdev']=d[c]-d.groupby(['time','group'])[c].transform('mean')
 d['peer_log']=np.log1p(d.peer_count);d['peer_change']=d.peer_log-d.groupby('account').peer_log.transform(lambda s:s.shift().expanding().mean()).fillna(0)
 for c in 'abcd': d[c+'_interaction']=d[c+'_avg8']*d.peer_log
 return d
if __name__=='__main__':
 ds=[features(generate(n,s)) for n,s in [(1800,False),(600,False),(1200,False),(1200,True)]]
 extra=[c for c in ds[0] if c not in base+['account','time','group','y','novel']]; temporal=[c for c in extra if 'peer' not in c and 'interaction' not in c];peer=[c for c in extra if c not in temporal]
 rows=[];models={};scores={}
 for name,cols,boost in [('Baseline logistic',base,0),('Baseline boosting',base,1),('Temporal logistic',base+temporal,0),('Peer logistic',base+peer,0),('Full logistic',base+extra,0),('Full boosting',base+extra,1)]:
  m=HistGradientBoostingClassifier(max_iter=80,max_leaf_nodes=15,random_state=42) if boost else make_pipeline(StandardScaler(),LogisticRegression(max_iter=500));m.fit(ds[0][cols],ds[0].y);ss=[m.predict_proba(d[cols])[:,1] for d in ds[1:]];models[name]=(cols,m);scores[name]=ss;t=np.quantile(ss[0],.85)
  for split,d,s in zip(['validation','test','shift'],ds[1:],ss):
   p=s>=t;rows.append(dict(model=name,split=split,features=len(cols),AP=average_precision_score(d.y,s),ROC=roc_auc_score(d.y,s),precision=precision_score(d.y,p),recall=recall_score(d.y,p),alert_rate=p.mean(),novel_recall=p[d.novel].mean() if split=='shift' else np.nan))
 out=pd.DataFrame(rows);out.to_csv('results.csv',index=False);champ=out[out.split=='validation'].sort_values('AP',ascending=False).iloc[0].model;print('Champion',champ);print(out.round(4).to_string(index=False));joblib.dump(models,'models.joblib')
 d=ds[2];a=scores[champ][1];b=scores['Baseline logistic'][1];y=d.y.to_numpy();g=np.arange(len(y)).reshape(-1,24);rng=np.random.default_rng(42);diff=[]
 for _ in range(200):
  ix=g[rng.integers(len(g),size=len(g))].ravel();diff.append(average_precision_score(y[ix],a[ix])-average_precision_score(y[ix],b[ix]))
 print('Paired CI',np.quantile(diff,[.025,.975]),'Prevalence',y.mean())
 for i,name in [(2,'test'),(3,'shift')]:
  d=ds[i][['account','time','y','novel']].copy()
  for k,v in scores.items():d[k]=v[i-1]
  d.to_csv(name+'_scores.csv.gz',index=False)
