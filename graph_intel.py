"""Bounded, offline graph snapshots; shared infrastructure is not proof of abuse."""
import networkx as nx
import numpy as np
from collections import defaultdict

FEATURES=['risk','degree','weighted_degree','peer_risk','community_size','pagerank','device_degree','ip_degree']
def analyze(rows):
    if not 1<=len(rows)<=1000: raise ValueError('snapshot must contain 1–1000 accounts')
    g=nx.Graph(); entities=defaultdict(list); risks={}
    for r in rows:
        a=r['account']; risk=float(r['risk'])
        if a in risks or not np.isfinite(risk) or not 0<=risk<=1: raise ValueError('duplicate account or invalid risk')
        risks[a]=risk; g.add_node(a)
        for k in ('device','ip'):
            if r.get(k): entities[k,r[k]].append(a)
    counts=defaultdict(dict)
    for (kind,value), members in entities.items():
        for a in members: counts[a][kind]=len(members)-1
        # suppress common infrastructure and cap quadratic projection
        if len(members)>30: continue
        for i,a in enumerate(members):
            for b in members[i+1:]:
                w=(2 if kind=='device' else 1)/max(1,len(members)-1)
                if g.has_edge(a,b): g[a][b]['weight']+=w; g[a][b]['signals'].append(kind)
                else:g.add_edge(a,b,weight=w,signals=[kind])
    communities=nx.community.louvain_communities(g,seed=42,weight='weight') if g.number_of_edges() else [{a} for a in g]
    membership={a:(i,len(c)) for i,c in enumerate(communities) for a in c}
    pr=nx.pagerank(g,weight='weight',max_iter=300)
    nodes=[]
    for a in g:
        peers=list(g[a]); i,size=membership[a]
        nodes.append(dict(account=a,risk=risks[a],degree=len(peers),weighted_degree=g.degree(a,weight='weight'),peer_risk=float(np.mean([risks[b] for b in peers])) if peers else 0.,community=i,community_size=size,pagerank=pr[a],device_degree=counts[a].get('device',0),ip_degree=counts[a].get('ip',0)))
    return {'nodes':nodes,'edges':[dict(source=a,target=b,**d) for a,b,d in g.edges(data=True)],'communities':len(communities),'suppressed_entities':sum(len(m)>30 for m in entities.values()),'warning':'Shared infrastructure is not proof of coordination; no enforcement.'}
