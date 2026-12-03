import numpy as np,pandas as pd, torch, joblib
from torch import nn
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier,IsolationForest
from sklearn.metrics import average_precision_score,roc_auc_score,precision_score,recall_score
from pathlib import Path
P=Path(__file__).resolve().parent
rng=np.random.default_rng(42); torch.manual_seed(42); torch.set_num_threads(2)
# Independent accounts per split, chronological events within each account.
def generate(n,shift=False):
 a=np.repeat(np.arange(n),24); t=np.tile(np.arange(24),n); kind=rng.choice(4,n,p=[.78,.12,.07,.03]); k=kind[a]; active=(t>=8)&(k>0); novel=active&(k==3)&shift
 base=rng.normal(0,.7,n)[a]; x=rng.normal(size=(len(a),4)); x[:,0]+=base+active*(k==1)*1.3; x[:,1]+=base+active*(k==2)*1.4; x[:,2]+=active*(k==3)*(.3 if shift else 1.4); x[:,3]+=novel*1.5
 group=rng.integers(0,max(1,n//8),n)[a]; group=np.where((k==2)&active,n+ t%3,group)
 y=rng.binomial(1,np.where(active,.78,.035)); d=pd.DataFrame(x,columns=list('abcd')); d['account']=a;d['time']=t;d['group']=group;d['y']=y;d['novel']=novel
 for c in 'abcd':
  d[c+'_mean']=d.groupby('account')[c].transform(lambda s:s.rolling(5,min_periods=1).mean());d[c+'_delta']=d[c]-d.groupby('account')[c].transform(lambda s:s.shift().expanding().mean()).fillna(0)
 d['peer_count']=d.groupby(['time','group']).account.transform('nunique');return d
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import brier_score_loss
rng=np.random.default_rng(20261202)
sc,models=joblib.load(P/'classical.joblib'); cols=list(sc.feature_names_in_)
ds=[generate(n,s) for n,s in [(900,False),(700,False),(900,False),(1200,False),(1200,True)]]
def scores(d):
 x=sc.transform(d[cols]);return np.column_stack([models['Behavior logistic'].predict_proba(x)[:,1],models['Behavior boosting'].predict_proba(x)[:,1],-models['Isolation Forest'].score_samples(x)])
A=list(map(scores,ds)); stack=LogisticRegression().fit(A[0],ds[0].y); raw=[stack.predict_proba(a)[:,1] for a in A]; iso=IsotonicRegression(out_of_bounds='clip').fit(raw[1],ds[1].y); platt=LogisticRegression().fit(raw[1].reshape(-1,1),ds[1].y)
ref=np.sort(A[2],axis=0); R=[np.column_stack([np.searchsorted(ref[:,j],a[:,j],side='right')/len(ref) for j in range(3)]) for a in A]
c={'Behavior logistic':[a[:,0] for a in A],'Behavior boosting':[a[:,1] for a in A],'Isolation Forest':[a[:,2] for a in A],'Stack':raw,'Isotonic':[iso.predict(s) for s in raw],'Platt':[platt.predict_proba(s.reshape(-1,1))[:,1] for s in raw]}
for w in [.0,.1,.2,.3,.4,.5]:c[f'Fusion {w}']=[(1-w)*np.maximum(r[:,0],r[:,1])+w*r[:,2] for r in R]
for w in [.1,.2,.3]:c[f'Independent {w}']=[np.maximum(r[:,0],1-(1-r[:,2])/w) for r in R]
rows=[]; thresholds={}; boot=np.random.default_rng(17)
for name,ss in c.items():
 t=np.quantile(ss[2],.85);thresholds[name]=t
 for i in [2,3,4]:
  d=ds[i];y=d.y.to_numpy();s=ss[i];p=s>=t; row=dict(model=name,split=['fit','cal','validation','test','shift'][i],AP=average_precision_score(y,s),ROC=roc_auc_score(y,s),precision=precision_score(y,p),recall=recall_score(y,p),alert_rate=p.mean(),novel_recall=p[d.novel.to_numpy()].mean() if i==4 else np.nan,brier=brier_score_loss(y,s) if name in ['Behavior logistic','Behavior boosting','Stack','Isotonic','Platt'] else np.nan)
  if i==3:
   g=np.arange(len(y)).reshape(-1,24); vals=[]
   for _ in range(60):
    ix=g[boot.integers(0,len(g),len(g))].ravel();vals.append(average_precision_score(y[ix],s[ix]))
   row['AP_low'],row['AP_high']=np.quantile(vals,[.025,.975])
  rows.append(row)
out=pd.DataFrame(rows);out.to_csv(P/'results.csv',index=False); champion=out[out.split=='validation'].sort_values('AP',ascending=False).iloc[0].model
joblib.dump(dict(stack=stack,iso=iso,platt=platt,reference=ref,thresholds=thresholds,champion=champion),P/'fusion.joblib')
for i in [3,4]:
 d=ds[i][['account','time','y','novel']].copy()
 for name,ss in c.items():d[name]=ss[i]
 d.to_csv(P/(['fit','cal','validation','test','shift'][i]+'_scores.csv.gz'),index=False)
print('Champion:',champion);print(out.round(4).to_string(index=False))
