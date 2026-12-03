import numpy as np, pandas as pd, joblib, json
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import precision_score, recall_score, f1_score, roc_auc_score, average_precision_score, confusion_matrix
from xgboost import XGBClassifier
from pathlib import Path
OUT=Path(__file__).resolve().parent
FEATURES=['request_rate','policy_signal','account_age','shared_indicator','error_rate','exposure_signal']
def generate(n=100000,seed=42):
 r=np.random.default_rng(seed); t=pd.date_range('2025-01-01',periods=n,freq='5min'); z=r.normal(size=n); drift=np.linspace(0,.35,n)
 x=pd.DataFrame({'request_rate':r.lognormal(2+.35*z,.8),'policy_signal':r.beta(2,5,n),'account_age':r.exponential(100,n),'shared_indicator':r.poisson(np.exp(.25*z)),'error_rate':r.beta(2,8,n),'exposure_signal':r.beta(1,8,n)})
 logit=-5+.045*x.request_rate+4*x.policy_signal-.004*x.account_age+.45*x.shared_indicator+2*x.error_rate+3*x.exposure_signal+drift+.4*z
 x['harmful']=r.binomial(1,1/(1+np.exp(-logit)))
 risk=2*x.exposure_signal+x.policy_signal+.015*x.request_rate+.15*x.shared_indicator+r.normal(0,.35,n)
 x['severity']=np.where(x.harmful==0,'P3',np.select([risk>2.3,risk>1.5],['P0','P1'],default='P2'))
 x.insert(0,'timestamp',t); return x

def evaluate(y,p,threshold):
 pred=p>=threshold
 return dict(precision=precision_score(y,pred,zero_division=0),recall=recall_score(y,pred),f1=f1_score(y,pred),roc_auc=roc_auc_score(y,p),pr_auc=average_precision_score(y,p),threshold=float(threshold),confusion=confusion_matrix(y,pred).tolist())
def main():
 d=generate(); d.to_csv(OUT/'synthetic_events.csv.gz',index=False); a,b,c=np.split(np.arange(len(d)),[60000,80000]); X=d[FEATURES]; y=d.harmful
 models={'logistic':make_pipeline(StandardScaler(),LogisticRegression(max_iter=500)), 'forest':RandomForestClassifier(n_estimators=80,max_depth=10,n_jobs=2,random_state=42), 'xgboost':XGBClassifier(n_estimators=100,max_depth=4,n_jobs=2,random_state=42)}
 results={}; thresholds={}
 for name,m in models.items():
  m.fit(X.iloc[a],y.iloc[a]); p=m.predict_proba(X.iloc[b])[:,1]; threshold=max(np.linspace(.05,.8,76),key=lambda t:f1_score(y.iloc[b],p>=t)); thresholds[name]=float(threshold); results[name]={'validation':evaluate(y.iloc[b],p,threshold),'test':evaluate(y.iloc[c],m.predict_proba(X.iloc[c])[:,1],threshold)}; joblib.dump(m,OUT/f'{name}.joblib')
 best=max(results,key=lambda k:results[k]['validation']['pr_auc']); severity=RandomForestClassifier(n_estimators=80,max_depth=10,n_jobs=2,random_state=42).fit(X.iloc[a],d.severity.iloc[a]); from sklearn.metrics import classification_report
 sev=classification_report(d.severity.iloc[c],severity.predict(X.iloc[c]),output_dict=True,zero_division=0); joblib.dump(severity,OUT/'severity.joblib')
 iso=IsolationForest(n_estimators=80,contamination=.05,random_state=42,n_jobs=2).fit(X.iloc[a][y.iloc[a]==0]); flags=iso.predict(X.iloc[c])==-1; joblib.dump(iso,OUT/'anomaly.joblib')
 importance=pd.DataFrame({'feature':FEATURES,'forest_importance':models['forest'].feature_importances_,'xgboost_importance':models['xgboost'].feature_importances_}); importance.to_csv(OUT/'feature_importance.csv',index=False)
 report={'models':results,'selected':best,'thresholds':thresholds,'severity':sev,'anomaly_flag_rate':float(flags.mean()),'anomaly_harmful_recall':float(flags[y.iloc[c].to_numpy()==1].mean()),'test_prevalence':float(y.iloc[c].mean()),'split':[len(a),len(b),len(c)]}; (OUT/'metrics.json').write_text(json.dumps(report,indent=2)); print(json.dumps(report,indent=2))
if __name__=='__main__': main()
