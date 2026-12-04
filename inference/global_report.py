from .generator import generate
from .live import transform,models
from .explain import explain
from pathlib import Path
import pandas as pd,numpy as np
# Fresh synthetic cohort, not used for fitting. Full peer windows before sampling.
d=generate(300); x=transform(d.to_dict('records')).sample(1000,random_state=42)
e=explain(x); a=pd.DataFrame([{f['feature']:f['contribution'] for f in r['factors']} for r in e]); out=pd.DataFrame({'feature':a.columns,'mean_abs_shap':a.abs().mean().values,'mean_shap':a.mean().values}).sort_values('mean_abs_shap',ascending=False);out.to_csv(Path(__file__).parents[1]/'data/feature_importance.csv',index=False);print(out.head(10).to_string(index=False));print('n',len(e),'max residual',max(abs(r['residual']) for r in e))
