import numpy as np,pandas as pd
rng=np.random.default_rng(20261205)
def generate(n,shift=False):
 a=np.repeat(np.arange(n),24); t=np.tile(np.arange(24),n); kind=rng.choice(4,n,p=[.78,.12,.07,.03]); k=kind[a]; active=(t>=8)&(k>0); novel=active&(k==3)&shift
 base=rng.normal(0,.7,n)[a]; x=rng.normal(size=(len(a),4)); x[:,0]+=base+active*(k==1)*1.3; x[:,1]+=base+active*(k==2)*1.4; x[:,2]+=active*(k==3)*(.3 if shift else 1.4); x[:,3]+=novel*1.5
 group=rng.integers(0,max(1,n//8),n)[a]; group=np.where((k==2)&active,n+ t%3,group)
 y=rng.binomial(1,np.where(active,.78,.035)); d=pd.DataFrame(x,columns=list('abcd')); d['account']=a;d['time']=t;d['group']=group;d['y']=y;d['novel']=novel
 for c in 'abcd':
  d[c+'_mean']=d.groupby('account')[c].transform(lambda s:s.rolling(5,min_periods=1).mean());d[c+'_delta']=d[c]-d.groupby('account')[c].transform(lambda s:s.shift().expanding().mean()).fillna(0)
 d['peer_count']=d.groupby(['time','group']).account.transform('nunique');return d
