import numpy as np,pandas as pd,joblib
from pathlib import Path
from sklearn.ensemble import IsolationForest,HistGradientBoostingClassifier,ExtraTreesClassifier
from sklearn.neighbors import LocalOutlierFactor,NearestNeighbors
from sklearn.covariance import LedoitWolf
from sklearn.preprocessing import StandardScaler,QuantileTransformer,PolynomialFeatures
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score,roc_auc_score,precision_recall_curve,precision_score,recall_score,f1_score
import sys
P=Path(__file__).resolve().parent
D=pd.read_csv(sys.argv[1] if len(sys.argv)>1 else P/'synthetic_events.csv.gz').sort_values('timestamp'); X=D.iloc[:,1:7]; y=D.harmful.to_numpy(); tr=X.iloc[:60000]; va=X.iloc[60000:80000]; te=X.iloc[80000:]; normal=tr[y[:60000]==0]; scores={}; models={}
def add(n,m,kind,fitx,fity=None):
 m.fit(fitx) if fity is None else m.fit(fitx,fity)
 def s(x):
  if kind=='sup': return m.predict_proba(x)[:,1]
  if kind=='knn': return m.kneighbors(x)[0][:,-1]
  if kind=='cov': return m.mahalanobis(x)
  return -m.score_samples(x)
 scores[n]=(s(va),s(te)); models[n]=m
add('logistic',make_pipeline(StandardScaler(),LogisticRegression(max_iter=500)),'sup',tr,y[:60000])
add('polynomial_logistic',make_pipeline(StandardScaler(),PolynomialFeatures(2,include_bias=False),StandardScaler(),LogisticRegression(C=.05,max_iter=500)),'sup',tr,y[:60000])
add('hist_gradient_boosting',HistGradientBoostingClassifier(max_iter=100,max_leaf_nodes=15,l2_regularization=5,random_state=42),'sup',tr,y[:60000])
add('extra_trees',ExtraTreesClassifier(n_estimators=60,max_depth=12,min_samples_leaf=20,n_jobs=2,random_state=42),'sup',tr,y[:60000])
add('isolation_forest',IsolationForest(n_estimators=80,contamination=.05,n_jobs=2,random_state=42),'anomaly',normal)
add('quantile_isolation_forest',make_pipeline(QuantileTransformer(output_distribution='normal',random_state=42),IsolationForest(n_estimators=100,max_samples=1024,n_jobs=2,random_state=42)),'anomaly',normal)
sc=StandardScaler().fit(normal); sample=sc.transform(normal.sample(8000,random_state=42)); models['scaler']=sc
for n,m,k in [('local_outlier_factor',LocalOutlierFactor(n_neighbors=35,novelty=True,n_jobs=2),'lof'),('knn_distance',NearestNeighbors(n_neighbors=35,n_jobs=2),'knn'),('mahalanobis',LedoitWolf(),'cov')]:
 m.fit(sample); models[n]=m
 def s(x):
  z=sc.transform(x); return -m.score_samples(z) if k=='lof' else m.kneighbors(z)[0][:,-1] if k=='knn' else m.mahalanobis(z)
 scores[n]=(s(va),s(te))
def rank(v,t):
 ref=np.sort(v); return np.searchsorted(ref,v,side='right')/len(ref),np.searchsorted(ref,t,side='right')/len(ref)
for n,parts in [('anomaly_ensemble',{'isolation_forest':.25,'quantile_isolation_forest':.25,'local_outlier_factor':.25,'knn_distance':.25}),('hybrid_ensemble',{'logistic':.8,'isolation_forest':.1,'knn_distance':.1}),('supervised_ensemble',{'logistic':.8,'polynomial_logistic':.2})]:
 rr=[(w,rank(*scores[k])) for k,w in parts.items()]; scores[n]=tuple(sum(w*r[i] for w,r in rr) for i in (0,1))
rows=[]; yv=y[60000:80000]; ye=y[80000:]
for n,(v,t) in scores.items():
 pr,re,th=precision_recall_curve(yv,v); f=2*pr[:-1]*re[:-1]/np.maximum(pr[:-1]+re[:-1],1e-12); threshold=th[np.argmax(f)]; pred=t>=threshold
 rows.append(dict(model=n,validation_ap=average_precision_score(yv,v),test_ap=average_precision_score(ye,t),roc_auc=roc_auc_score(ye,t),precision=precision_score(ye,pred),recall=recall_score(ye,pred),f1=f1_score(ye,pred),threshold=threshold))
out=pd.DataFrame(rows).sort_values('validation_ap',ascending=False); out.to_csv(P/'results.csv',index=False); pd.DataFrame({'harmful':ye,**{k:v[1] for k,v in scores.items()}}).to_csv(P/'test_scores.csv.gz',index=False); joblib.dump(models,P/'models.joblib',compress=3); np.savez_compressed(P/'validation_scores.npz',**{k:v[0] for k,v in scores.items()}); print(out.to_string(index=False))
