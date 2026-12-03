import numpy as np,pandas as pd, torch, joblib
from torch import nn
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier,IsolationForest
from sklearn.metrics import average_precision_score,roc_auc_score,precision_score,recall_score
from pathlib import Path
P=Path(__file__).resolve().parent
rng=np.random.default_rng(42); torch.manual_seed(42); torch.set_num_threads(2)
# Independent accounts per split, chronological events within each account.
def generate(n,shift=False):
 a=np.repeat(np.arange(n),24); t=np.tile(np.arange(24),n); kind=rng.choice(4,n,p=[.78,.12,.07,.03]); k=kind[a]; active=(t>=8)&(k>0); novel=active&(k==3)&shift
 base=rng.normal(0,.7,n)[a]; x=rng.normal(size=(len(a),4)); x[:,0]+=base+active*(k==1)*1.3; x[:,1]+=base+active*(k==2)*1.4; x[:,2]+=active*(k==3)*(.3 if shift else 1.4); x[:,3]+=novel*1.5
 group=rng.integers(0,max(1,n//8),n)[a]; group=np.where((k==2)&active,n+ t%3,group)
 y=rng.binomial(1,np.where(active,.78,.035)); d=pd.DataFrame(x,columns=list('abcd')); d['account']=a;d['time']=t;d['group']=group;d['y']=y;d['novel']=novel
 for c in 'abcd':
  d[c+'_mean']=d.groupby('account')[c].transform(lambda s:s.rolling(5,min_periods=1).mean());d[c+'_delta']=d[c]-d.groupby('account')[c].transform(lambda s:s.shift().expanding().mean()).fillna(0)
 d['peer_count']=d.groupby(['time','group']).account.transform('nunique');return d
tr,va,te,ood=[generate(n,s) for n,s in [(2500,False),(700,False),(900,False),(900,True)]]
cols=list('abcd')+[c+'_'+z for c in 'abcd' for z in ['mean','delta']]+['peer_count'];sc=StandardScaler().fit(tr[cols]); X=[sc.transform(d[cols]) for d in [tr,va,te,ood]]; ys=[d.y.values for d in [tr,va,te,ood]]; scores={}; models={}
for name,m,ix in [('Event logistic',LogisticRegression(),slice(0,4)),('Behavior logistic',LogisticRegression(),slice(None)),('Behavior boosting',HistGradientBoostingClassifier(max_iter=100),slice(None))]:
 m.fit(X[0][:,ix],ys[0]); scores[name]=[m.predict_proba(x[:,ix])[:,1] for x in X[1:]];models[name]=m
m=IsolationForest(n_estimators=100,random_state=42,n_jobs=2).fit(X[0][ys[0]==0]);scores['Isolation Forest']=[-m.score_samples(x) for x in X[1:]];models['Isolation Forest']=m
# Sequence windows are causal and never cross account boundaries.
def seq(x):
 x=x[:,:4].reshape(-1,24,4); p=np.pad(x,((0,0),(4,0),(0,0)));return np.stack([p[:,i:i+5] for i in range(24)],1).reshape(-1,5,4).astype('float32')
S=[seq(x) for x in X]
class LSTM(nn.Module):
 def __init__(self):
  super().__init__();self.enc=nn.LSTM(4,12,batch_first=True);self.dec=nn.LSTM(12,12,batch_first=True);self.out=nn.Linear(12,4)
 def forward(self,x):
  _,(h,_)=self.enc(x);z,_=self.dec(h[-1][:,None,:].repeat(1,5,1));return self.out(z)
class VAE(nn.Module):
 def __init__(self):
  super().__init__();self.enc=nn.Sequential(nn.Linear(13,24),nn.ReLU());self.mu=nn.Linear(24,4);self.lv=nn.Linear(24,4);self.dec=nn.Sequential(nn.Linear(4,24),nn.ReLU(),nn.Linear(24,13))
 def forward(self,x):
  h=self.enc(x);m=self.mu(h);v=self.lv(h).clamp(-8,8);z=m+torch.randn_like(m)*torch.exp(v/2) if self.training else m;return self.dec(z),m,v
for name,net,arr in [('LSTM autoencoder',LSTM(),S),('VAE',VAE(),X),('Deep SVDD',nn.Sequential(nn.Linear(13,24,bias=False),nn.LeakyReLU(),nn.Linear(24,8,bias=False)),X)]:
 # Normal reference windows contain no active simulated campaign (using training-only metadata proxy: all labels in window benign for LSTM).
 mask=ys[0]==0
 if name=='LSTM autoencoder': mask=np.array([not ys[0][max(i-i%24,i-4):i+1].any() for i in range(len(mask))])
 z=torch.tensor(arr[0][mask],dtype=torch.float32);opt=torch.optim.Adam(net.parameters(),lr=.001);center=None
 if name=='Deep SVDD':
  with torch.no_grad(): center=net(z).mean(0);center=torch.where(center.abs()<.1,torch.where(center<0,-.1,.1),center)
 for epoch in range(8):
  net.train()
  for idx in torch.randperm(len(z)).split(512):
   b=z[idx];o=net(b)
   if name=='VAE': r,mu,lv=o;loss=((r-b)**2).mean()+.1*(-.5*(1+lv-mu**2-lv.exp())).mean()
   elif name=='Deep SVDD':loss=((o-center)**2).mean()
   else:loss=((o-b)**2).mean()
   opt.zero_grad();loss.backward();opt.step()
 net.eval(); ss=[]
 with torch.no_grad():
  for x in arr[1:]:
   b=torch.tensor(x,dtype=torch.float32);o=net(b)
   if name=='VAE':o=o[0]
   ss.append(((o-(center if name=='Deep SVDD' else b))**2).flatten(1).mean(1).numpy())
 scores[name]=ss;torch.save({'state':net.state_dict(),'center':center},P/(name.replace(' ','_')+'.pt'))
# Validation-only threshold: top 15% of validation scores, frozen for test.
rows=[]
for name,ss in scores.items():
 threshold=np.quantile(ss[0],.85)
 for j,split in enumerate(['validation','test','shift']):
  y=ys[j+1];s=ss[j];pred=s>=threshold;rows.append(dict(model=name,split=split,AP=average_precision_score(y,s),ROC=roc_auc_score(y,s),precision=precision_score(y,pred,zero_division=0),recall=recall_score(y,pred),alert_rate=pred.mean(),novel_recall=pred[ood.novel.values].mean() if j==2 else np.nan))
pd.DataFrame(rows).to_csv(P/'results.csv',index=False);joblib.dump((sc,models),P/'classical.joblib');
for name,d in zip(['train','validation','test','shift'],[tr,va,te,ood]):d.to_csv(P/(name+'.csv.gz'),index=False)
print(pd.DataFrame(rows).round(4).to_string(index=False))
