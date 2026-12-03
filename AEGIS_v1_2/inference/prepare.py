import joblib,numpy as np,pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import average_precision_score
from .generator import generate
from .live import transform
from pathlib import Path
P=Path(__file__).parent
cols,m=joblib.load(P/'models.joblib')['Full boosting'];train,val,test,shift=[generate(n,s) for n,s in [(1800,False),(600,False),(1200,False),(1200,True)]]
tr,va,te,sh=[transform(d[list('abcd')+['account','group','time','y','novel']].to_dict('records')) for d in (train,val,test,shift)];iso=IsolationForest(n_estimators=100,random_state=42,n_jobs=2).fit(tr.loc[tr.y==0,cols]);t=float(np.quantile(-iso.score_samples(va[cols]),.95));joblib.dump((cols,m,iso,t),P/'live_models.joblib');p=m.predict_proba(te[cols])[:,1];saved=pd.read_csv(P.parent/'data/test_scores.csv.gz')['Full boosting'];print('max score difference',np.max(np.abs(p-saved)));print('AP',average_precision_score(te.y,p));print('anomaly test alert rate',np.mean(-iso.score_samples(te[cols])>=t));print('shift novel anomaly recall',np.mean(-iso.score_samples(sh.loc[sh.novel,cols])>=t));print('shift novel supervised recall at .5',np.mean(m.predict_proba(sh.loc[sh.novel,cols])[:,1]>=.5))
