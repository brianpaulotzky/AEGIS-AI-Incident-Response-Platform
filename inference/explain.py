"""TreeSHAP for the frozen supervised model, in raw log-odds units."""
from functools import lru_cache
import numpy as np
import shap
from .live import models

@lru_cache(maxsize=1)
def explainer():
    return shap.TreeExplainer(models()[1], feature_perturbation='tree_path_dependent', model_output='raw')

def explain(frame):
    cols, model, _, _ = models()
    x = frame[cols]
    s = explainer()(x)
    raw = model.decision_function(x)
    probs = model.predict_proba(x)[:,1]
    out = []
    for i, values in enumerate(s.values):
        base = float(s.base_values[i]); residual = float(raw[i]-base-values.sum())
        if abs(residual)>1e-6: raise RuntimeError('SHAP additivity failure')
        factors = sorted([dict(feature=c,value=float(v) if np.isfinite(v) else None, contribution=float(a)) for c,v,a in zip(cols,x.iloc[i],values)],key=lambda z:abs(z['contribution']),reverse=True)
        out.append(dict(method='TreeSHAP',units='log_odds',baseline=base,raw_score=float(raw[i]),probability=float(probs[i]),residual=residual,factors=factors))
    return out

def summary(ex, event):
    positive=[f['feature'] for f in ex['factors'] if f['contribution']>0][:3]
    negative=[f['feature'] for f in ex['factors'] if f['contribution']<0][:3]
    return dict(risk_probability=ex['probability'],severity=event['severity'],critical_override=event['critical'],anomaly_flag=event['anomaly'],risk_increasing=positive,risk_decreasing=negative,note='Synthetic model associations, not causal findings. Verify telemetry and context before action. SHAP explains supervised score only; anomaly and critical routing are separate.')
