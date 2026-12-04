from .monitor import P,models,transform,score
from . import generator
import numpy as np
generator.rng=np.random.default_rng(2026120314)
d=transform(generator.generate(600).to_dict('records'));p,a,_=score(d);d['risk_score']=p;d['anomaly_score']=a
d[list(models()[0])+['risk_score','anomaly_score','y']].to_csv(P.parent/'data/monitor_reference.csv.gz',index=False)
print('reference rows',len(d))
