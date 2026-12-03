import numpy as np,pandas as pd,statsmodels.api as sm,statsmodels.formula.api as smf
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import proportion_effectsize
from scipy.special import expit
from scipy.stats import norm
import heapq
from pathlib import Path
P=Path(__file__).parent
rng=np.random.default_rng(20261202)
rows=[]
def record(name,fit,term):
 l,h=fit.conf_int().loc[term]; rows.append(dict(experiment=name,effect=fit.params[term],lower=l,upper=h,p=fit.pvalues[term],se=fit.bse[term]))
n=20000
x=rng.normal(size=n); t=rng.permutation(np.tile([0,1],n//2)); y=rng.binomial(1,expit(-2+.85*x-.23*t)); g=rng.binomial(1,expit(-3+.3*x+.08*t))
d=pd.DataFrame(dict(t=t,x=x,y=y,guardrail=g)); d.to_csv(P/'ab.csv',index=False)
for outcome in ['y','guardrail']:
 for adj in ['', '+x']:
  record(outcome+(' CUPED' if adj else ' unadjusted'),smf.ols(outcome+'~t'+adj,d).fit(cov_type='HC3'),'t')
# independent synthetic panel, group assignment and parallel trends by construction
panel=pd.DataFrame([(i,j) for i in range(80) for j in range(60)],columns=['group','day']); panel['treated']=(panel.group>=40).astype(int); panel['post']=(panel.day>=30).astype(int); panel['interaction']=panel.treated*panel.post
panel['outcome']=20+rng.normal(0,3,80)[panel.group]+.08*panel.day-2.5*panel.interaction+rng.normal(0,4,len(panel)); record('DiD',smf.ols('outcome~C(group)+C(day)+interaction',panel).fit(cov_type='cluster',cov_kwds={'groups':panel.group}),'interaction'); panel.to_csv(P/'panel.csv',index=False)
# interrupted series with autocorrelated noise and known level intervention
j=np.arange(180); e=np.zeros(180)
for k in range(1,180): e[k]=.5*e[k-1]+rng.normal(0,5)
its=pd.DataFrame(dict(day=j,post=(j>=90).astype(int),after=np.maximum(j-90,0),y=100+.1*j-8*(j>=90)+.04*np.maximum(j-90,0)+e)); f=smf.ols('y~day+post+after',its).fit(cov_type='HAC',cov_kwds={'maxlags':7}); record('ITS level',f,'post'); record('ITS slope',f,'after'); its.to_csv(P/'its.csv',index=False)
pd.DataFrame(rows).to_csv(P/'effects.csv',index=False)
power=NormalIndPower().solve_power(effect_size=abs(proportion_effectsize(.12,.10)),alpha=.05,power=.8,ratio=1); print('Power per arm',np.ceil(power)); print(pd.DataFrame(rows).to_string(index=False))
# retrospective threshold sensitivity, not a randomized experiment
s=pd.read_csv(P/'test_scores.csv.gz'); out=[]
for th in [.2,.3,.4,.5,.6,.7,.8]:
 a=s['Full boosting']>=th; y=s.y==1; tp=int((a&y).sum()); fp=int((a&~y).sum()); fn=int((~a&y).sum()); out.append(dict(threshold=th,tp=tp,fp=fp,fn=fn,precision=tp/max(1,tp+fp),recall=tp/y.sum(),illustrative_cost=8*(tp+fp)+100*fn))
pd.DataFrame(out).to_csv(P/'thresholds.csv',index=False)
# 24h continuous staffing, nonpreemptive priority queue, drain after midnight
counts=pd.read_csv(P/'daily.csv').cases.to_numpy(); out=[]
for servers in [2,3,4,5,6]:
 waits=[[] for _ in range(4)]; rr=np.random.default_rng(77)
 for rep in range(250):
  n=int(rr.choice(counts)); arr=np.sort(rr.uniform(0,1440,n)); sev=rr.choice(4,n,p=[.01,.10,.79,.10]); service=rr.lognormal(np.log(8)-.5*.5**2,.5,n); free=[0.]*servers; heapq.heapify(free); queue=[]; i=0
  while i<n or queue:
   now=heapq.heappop(free)
   if not queue and i<n: now=max(now,arr[i])
   while i<n and arr[i]<=now: heapq.heappush(queue,(sev[i],arr[i],i)); i+=1
   if not queue: break
   p,a,k=heapq.heappop(queue); waits[p].append(now-a); heapq.heappush(free,now+service[k])
 for p,w in enumerate(waits): out.append(dict(concurrent_servers=servers,severity='P'+str(p),n=len(w),sla_minutes=[15,60,240,1440][p],compliance=np.mean(np.array(w)<=[15,60,240,1440][p]),p95_wait=np.quantile(w,.95)))
pd.DataFrame(out).to_csv(P/'sla.csv',index=False)
assert len(rows)==7 and len(out)==20 and len(s)==28800
print('Checks passed'); print(pd.DataFrame(out).to_string(index=False))
