import os, requests, pandas as pd, streamlit as st
st.set_page_config(page_title='AEGIS Incident Command',layout='wide')
BASE=os.getenv('AEGIS_API','http://127.0.0.1:8000')
if 'token' not in st.session_state:
 with st.form('login'):
  username=st.text_input('Username');password=st.text_input('Password',type='password');submit=st.form_submit_button('Sign in')
 if submit:
  r=requests.post(BASE+'/auth/login',json={'username':username,'password':password},timeout=15)
  if r.ok:st.session_state.token=r.json()['access_token'];st.rerun()
  else:st.error('Sign-in failed')
 st.stop()
if st.sidebar.button('Sign out'):del st.session_state.token;st.rerun()
def call(path,body=None):
 try:
  r=requests.get(BASE+path,timeout=15,headers={"Authorization":"Bearer "+st.session_state.token}) if body is None else requests.post(BASE+path,json=body,timeout=15,headers={"Authorization":"Bearer "+st.session_state.token});r.raise_for_status();return r.json()
 except requests.RequestException as e:st.error(str(e));st.stop()
st.title('AEGIS | Incident Command Center');st.caption('Local synthetic research demo • no real enforcement')
page=st.sidebar.radio('Workspace',['Executive','Cases','Intake','ML monitoring','Forecasting','Experiments'])
if page=='Executive':
 s=call('/summary');d=pd.DataFrame(s['severity']);a,b,c=st.columns(3);a.metric('Cases',int(d.total.sum()));b.metric('Closed',int(d.closed.sum()));c.metric('Triage SLA breached',int(d.breached.sum()));st.bar_chart(d.set_index('severity').total);st.dataframe(pd.DataFrame(s['owners']))
elif page=='Cases':
 severity=st.selectbox('Severity',['All','P0','P1','P2','P3']);offset=st.number_input('Offset',min_value=0,step=100); rows=call(f'/cases?offset={offset}'+('' if severity=='All' else '&severity='+severity));st.dataframe(rows);i=st.number_input('Case ID',min_value=1,step=1);d=call(f'/cases/{i}');st.json(d['case']);actor=st.text_input('Demo actor','analyst-a');
 if d['next'] and st.button('Advance to '+d['next'][0]):call(f'/cases/{i}/transition',{'status':d['next'][0],'actor':actor});st.rerun()
 with st.form('evidence'):
  content=st.text_area('Evidence (synthetic only)');submit=st.form_submit_button('Add evidence')
  if submit:call(f'/cases/{i}/evidence',{'content':content,'actor':actor});st.rerun()
 with st.form('action'):
  desc=st.text_input('Corrective action');submit=st.form_submit_button('Add action')
  if submit:call(f'/cases/{i}/actions',{'description':desc,'owner':actor});st.rerun()
 for a in d['actions']:
  if not a['done'] and st.button('Complete '+a['description'],key=a['id']):call(f"/actions/{a['id']}/complete",{'actor':actor});st.rerun()
 for t in ['evidence','actions','audit']:st.subheader(t.title());st.dataframe(d[t])
elif page=='Intake':
 with st.form('intake'):
  source=st.text_input('Unique source ID');account=st.text_input('Synthetic account');score=st.slider('Supplied risk score',0.,1.,.5);critical=st.checkbox('Critical override');anomaly=st.checkbox('Anomaly flag');submit=st.form_submit_button('Submit')
  if submit:st.json(call('/intake',dict(source=source,account=account,score=score,critical=critical,anomaly=anomaly)))
elif page=='ML monitoring':
 d=pd.DataFrame(call('/research/ml'));st.dataframe(d);st.bar_chart(d[d.split=='test'].set_index('model').AP);st.json(call('/drift'))
elif page=='Forecasting':
 st.dataframe(call('/research/metrics'));d=pd.DataFrame(call('/research/predictions'));m=st.selectbox('Model',d.model.unique());st.line_chart(d[d.model==m].set_index('day')[['actual','forecast']]);st.dataframe(call('/research/staffing'))
else:
 for t in ['effects','thresholds','sla']:st.subheader(t.title());st.dataframe(call('/research/'+t))
