import numpy as np, pandas as pd, json, joblib
from pathlib import Path
from sklearn.ensemble import HistGradientBoostingClassifier, IsolationForest
from sklearn.metrics import average_precision_score,roc_auc_score,precision_score,recall_score
from graph_intel import analyze,FEATURES
ROOT=Path(__file__).parent

def cohort(seed):
 r=np.random.default_rng(seed); rows=[]; labels={}
 for group in range(80):
  n=int(r.integers(4,10)); campaign=r.random()<.22
  for j in range(n):
   a=f'{seed}-{group}-{j}'; y=int(r.random()<(.72 if campaign else .035)); labels[a]=y
   # benign households also share infrastructure; malicious actors sometimes rotate identifiers
   shared=r.random()<(.85 if campaign else .42)
   rows.append(dict(account=a,risk=float(r.beta(3 if y else 2,4 if y else 5)),device=f'd{group}-{0 if shared else j+1}',ip=f'i{group if shared else group*100+j+10000}'))
 f=pd.DataFrame(analyze(rows)['nodes']); f['y']=f.account.map(labels);return f

def run():
 train=pd.concat([cohort(s) for s in range(10,20)]); val=pd.concat([cohort(s) for s in range(20,23)]); test=pd.concat([cohort(s) for s in range(23,28)])
 results=[]; models={}
 for name,cols in [('account_only',['risk']),('graph_enhanced',FEATURES),('graph_only',FEATURES[1:])]:
  m=HistGradientBoostingClassifier(max_iter=80,max_leaf_nodes=15,random_state=42).fit(train[cols],train.y); models[name]=(m,cols)
  v=m.predict_proba(val[cols])[:,1]; p=m.predict_proba(test[cols])[:,1]; t=float(np.quantile(v,.85)); pred=p>=t
  results.append(dict(model=name,validation_ap=average_precision_score(val.y,v),test_ap=average_precision_score(test.y,p),roc_auc=roc_auc_score(test.y,p),precision=precision_score(test.y,pred),recall=recall_score(test.y,pred),alert_rate=float(pred.mean()),threshold=t))
 m=IsolationForest(n_estimators=100,random_state=42).fit(train.loc[train.y==0,FEATURES]);v=-m.score_samples(val[FEATURES]);p=-m.score_samples(test[FEATURES]);t=float(np.quantile(v,.85));pred=p>=t
 results.append(dict(model='graph_isolation_forest',validation_ap=average_precision_score(val.y,v),test_ap=average_precision_score(test.y,p),roc_auc=roc_auc_score(test.y,p),precision=precision_score(test.y,pred),recall=recall_score(test.y,pred),alert_rate=float(pred.mean()),threshold=t))
 out=dict(train=len(train),validation=len(val),test=len(test),prevalence=float(test.y.mean()),results=results); (ROOT/'data/graph_benchmark.json').write_text(json.dumps(out,indent=2));joblib.dump(models,ROOT/'data/graph_models.joblib');print(json.dumps(out,indent=2))
if __name__=='__main__':run()
