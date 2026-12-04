"""Frozen synthetic reference; descriptive drift and delayed-label evaluation."""
import json, hashlib
from pathlib import Path
from functools import lru_cache
import numpy as np
import pandas as pd
from scipy.stats import ks_2samp
from sklearn.metrics import average_precision_score, roc_auc_score, brier_score_loss
from .live import models, transform, score
P=Path(__file__).parent
MIN_N=200
@lru_cache(maxsize=1)
def reference():
    return pd.read_csv(P.parent/'data/monitor_reference.csv.gz')
@lru_cache(maxsize=1)
def version():
    return hashlib.sha256((P/'live_models.joblib').read_bytes()).hexdigest()
def metrics(y,p):
    if len(set(y))<2:return None
    return dict(ap=float(average_precision_score(y,p)),roc_auc=float(roc_auc_score(y,p)),brier=float(brier_score_loss(y,p)),prevalence=float(np.mean(y)))
def drift(a,b):
    a=np.asarray(a,float);b=np.asarray(b,float);a=a[np.isfinite(a)];b=b[np.isfinite(b)]
    if not len(a) or not len(b):return dict(psi=None,ks=None,status='unavailable')
    edges=np.r_[-np.inf,np.unique(np.quantile(a,np.arange(.1,1,.1))),np.inf]
    x=np.histogram(a,edges)[0]+.5;y=np.histogram(b,edges)[0]+.5;x=x/x.sum();y=y/y.sum()
    psi=float(np.sum((y-x)*np.log(y/x)));ks=float(ks_2samp(a,b).statistic)
    return dict(psi=psi,ks=ks,status='high' if psi>=.25 or ks>=.2 else 'warning' if psi>=.1 or ks>=.1 else 'stable',reference_n=len(a),current_n=len(b))
def setup(db):
    db.execute('CREATE TABLE IF NOT EXISTS monitor_labels(stream TEXT,time INTEGER,account TEXT,label INTEGER,PRIMARY KEY(stream,time,account))');db.commit()
def windows(db,stream):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='live_windows'").fetchone():return []
    return list(db.execute('SELECT time,raw,result FROM live_windows WHERE stream=? ORDER BY time',(stream,)))
def label(db,stream,time,account,y):
    setup(db)
    if not any(t==time and any(e['account']==account for e in json.loads(result)['events']) for t,raw,result in windows(db,stream)):raise ValueError('unknown event')
    old=db.execute('SELECT label FROM monitor_labels WHERE stream=? AND time=? AND account=?',(stream,time,account)).fetchone()
    if old and old[0]!=y:raise ValueError('conflicting label')
    with db:db.execute('INSERT OR IGNORE INTO monitor_labels VALUES(?,?,?,?)',(stream,time,account,y))
def report(db,stream):
    setup(db);w=windows(db,stream);ref=reference();base=metrics(ref.y,ref.risk_score);out=dict(stream=stream,model_sha256=version(),reference_n=len(ref),reference_metrics=base,n=0,features=[],performance=None,recommendation='collect more observations')
    if not w:return out
    raw=[e for _,r,_ in w for e in json.loads(r)];d=transform(raw);p,a,_=score(d);d['risk_score']=p;d['anomaly_score']=a;out['n']=len(d)
    if len(d)>=MIN_N:
        out['features']=[dict(feature=c,**drift(ref[c],d[c])) for c in list(models()[0])+['risk_score','anomaly_score']];out['recommendation']='investigate drift' if any(f['status']=='high' for f in out['features']) else 'continue monitoring'
    labels=pd.read_sql_query('SELECT time,account,label FROM monitor_labels WHERE stream=?',db,params=(stream,));observed=d.merge(labels,on=['time','account']);out['labeled_n']=len(observed);out['label_coverage']=len(observed)/len(d)
    if len(observed)>=MIN_N:
        perf=metrics(observed.label,observed.risk_score);out['performance']=perf
        if perf and base['ap']-perf['ap']>=.05:out['recommendation']='review retraining candidate; verify label coverage and prevalence'
    return out
