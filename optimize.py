"""Independent synthetic cohort benchmark. No live model promotion."""
import json, joblib, numpy as np, pandas as pd
from pathlib import Path
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score, brier_score_loss, precision_score, recall_score
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from graph_benchmark import cohort
from graph_intel import FEATURES, analyze
import optuna
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier
from catboost import CatBoostClassifier
ROOT=Path(__file__).parent

def shifted(seed):
 r=np.random.default_rng(seed); rows=[]; labels={}
 for group in range(80):
  campaign=r.random()<.22
  for j in range(int(r.integers(4,10))):
   a=f'{seed}-{group}-{j}'; y=int(r.random()<(.72 if campaign else .035));labels[a]=y
   shared=r.random()<(.60 if campaign else .50)
   rows.append(dict(account=a,risk=float(r.beta(2.6 if y else 2.2,4 if y else 5)),device=f'd{group}-{0 if shared else j+1}',ip=f'i{group if shared else group*100+j+10000}'))
 f=pd.DataFrame(analyze(rows)['nodes']);f['y']=f.account.map(labels);return f

def run():
 optuna.logging.set_verbosity(optuna.logging.WARNING)
 def batch(seeds,fn=cohort):return pd.concat([fn(s) for s in seeds],ignore_index=True)
 tr,va,st,ca,sel,te,sh=[batch(s) for s in [range(100,112),range(112,116),range(116,120),range(120,124),range(124,128),range(128,134)]]+[batch(range(134,140),shifted)]
 def make(kind,p):
  common=dict(n_estimators=p['n'],learning_rate=p['lr'])
  if kind=='xgb':return XGBClassifier(**common,max_depth=p['depth'],subsample=.85,colsample_bytree=.9,n_jobs=1,random_state=42)
  if kind=='lgb':return LGBMClassifier(**common,num_leaves=2**p['depth'],max_depth=p['depth'],verbosity=-1,n_jobs=1,random_state=42)
  return CatBoostClassifier(iterations=p['n'],learning_rate=p['lr'],depth=p['depth'],verbose=False,thread_count=1,random_seed=42,allow_writing_files=False)
 models={'account_only':(HistGradientBoostingClassifier(max_iter=80,max_leaf_nodes=15,random_state=42).fit(tr[['risk']],tr.y),['risk']), 'graph_baseline':(HistGradientBoostingClassifier(max_iter=80,max_leaf_nodes=15,random_state=42).fit(tr[FEATURES],tr.y),FEATURES),'graph_logistic':(make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000)).fit(tr[FEATURES],tr.y),FEATURES)}
 trials={}
 for kind in ['xgb','lgb','cat']:
  def objective(t):
   p=dict(n=t.suggest_int('n',60,220),lr=t.suggest_float('lr',.015,.2,log=True),depth=t.suggest_int('depth',2,5));m=make(kind,p);m.fit(tr[FEATURES],tr.y);return average_precision_score(va.y,m.predict_proba(va[FEATURES])[:,1])
  study=optuna.create_study(direction='maximize',sampler=optuna.samplers.TPESampler(seed=42,n_startup_trials=4));study.optimize(objective,n_trials=12)
  trials[kind]={'best':study.best_params,'validation_ap':study.best_value,'trials':[{'params':t.params,'ap':t.value} for t in study.trials]};m=make(kind,study.best_params);m.fit(tr[FEATURES],tr.y);models[kind]=(m,FEATURES)
 names=['graph_baseline','graph_logistic','xgb','lgb','cat']
 def raw(n,f):m,c=models[n];return m.predict_proba(f[c])[:,1]
 def matrix(f):return np.column_stack([raw(n,f) for n in names])
 stack=LogisticRegression().fit(matrix(st),st.y)
 def score(n,f):return stack.predict_proba(matrix(f))[:,1] if n=='stack' else raw(n,f)
 candidates=list(models)+['stack']; champion=max(candidates,key=lambda n:average_precision_score(sel.y,score(n,sel)))
 def logit(p):p=np.clip(p,1e-6,1-1e-6);return np.log(p/(1-p)).reshape(-1,1)
 calibrator=LogisticRegression().fit(logit(score(champion,ca)),ca.y)
 def calibrated(f):return calibrator.predict_proba(logit(score(champion,f)))[:,1]
 results=[]; predictions={}
 for n in candidates+['calibrated_champion']:
  fn=calibrated if n=='calibrated_champion' else lambda f:score(n,f)
  v=fn(sel); threshold=float(np.quantile(v,.85)); cost_threshold=float(min(np.unique(v),key=lambda t:8*(v>=t).sum()+100*((v<t)&(sel.y==1)).sum()))
  for split,f in [('test',te),('shift',sh)]:
   p=fn(f);pred=p>=threshold;cp=p>=cost_threshold
   results.append(dict(model=n,split=split,selection_ap=float(average_precision_score(sel.y,v)),ap=float(average_precision_score(f.y,p)),auc=float(roc_auc_score(f.y,p)),brier=float(brier_score_loss(f.y,p)),precision=float(precision_score(f.y,pred,zero_division=0)),recall=float(recall_score(f.y,pred)),alert_rate=float(pred.mean()),threshold=threshold,cost_threshold=cost_threshold,cost=float(8*cp.sum()+100*((~cp)&(f.y==1)).sum()),budget_cost=float(8*pred.sum()+100*((~pred)&(f.y==1)).sum())))
   if split=='test':predictions[n]=p
 # paired bootstrap at synthetic snapshot level (six independent snapshots)
 rng=np.random.default_rng(42); groups=te.account.str.split('-').str[0].to_numpy(); unique=np.unique(groups); diffs=[]
 for _ in range(300):
  ix=np.concatenate([np.flatnonzero(groups==g) for g in rng.choice(unique,len(unique),replace=True)]);diffs.append(average_precision_score(te.y.iloc[ix],predictions[champion][ix])-average_precision_score(te.y.iloc[ix],predictions['graph_baseline'][ix]))
 out=dict(champion=champion,counts={k:len(f) for k,f in zip(['train','tune','stack','calibration','selection','test','shift'],[tr,va,st,ca,sel,te,sh])},prevalence={'test':float(te.y.mean()),'shift':float(sh.y.mean())},results=results,trials=trials,paired_snapshot_bootstrap_ci=np.quantile(diffs,[.025,.975]).tolist(),live_promoted=False)
 (ROOT/'data/optimization.json').write_text(json.dumps(out,indent=2));joblib.dump(dict(models=models,stack=stack,stack_names=names,calibrator=calibrator,champion=champion),ROOT/'data/optimization_models.joblib',compress=3);pd.DataFrame(results).to_csv(ROOT/'data/optimization.csv',index=False);pd.DataFrame(dict(account=te.account,y=te.y,**predictions)).to_csv(ROOT/'data/optimization_test_scores.csv.gz',index=False);print(json.dumps({k:v for k,v in out.items() if k!='trials'},indent=2))
if __name__=='__main__':run()
