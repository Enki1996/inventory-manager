"""BT 1.6: branch isolation, custom item deletion, and existing record protections."""
import os,tempfile,datetime as dt
from fastapi.testclient import TestClient
with tempfile.TemporaryDirectory() as tmp:
 os.environ['WAREHOUSE_DATA_DIR']=tmp;os.environ.pop('WAREHOUSE_PUBLIC_DEPLOY',None)
 from app import app,db,SCHEMA_VERSION,APP_RELEASE,BRANCHES
 from book_catalog import BOOKS_BY_BRANCH
 from unit_catalog import UNITS_BY_BRANCH
 def ok(r):
  assert r.status_code==200,(r.status_code,r.text[:500]);return r.json()
 with TestClient(app) as admin,TestClient(app) as staff,TestClient(app) as viewer:
  assert (SCHEMA_VERSION,APP_RELEASE)==(13,'BT 1.6')
  ok(admin.post('/api/login',json={'username':'enki','password':'123'}));h={'X-CSRF-Token':ok(admin.get('/api/me'))['csrf']}
  def product(branch,n):return dict(branch=branch,category=BOOKS_BY_BRANCH[branch][0],unit=UNITS_BY_BRANCH[branch][0],name=n,trade_name=n,annual_need=120)
  ids={b:ok(admin.post('/api/items',headers=h,json=product(b,b)))['id'] for b in BRANCHES}
  uid=ok(admin.post('/api/users',headers=h,json={'username':'staffmulti','full_name':'Staff Multi','password':'strong_password123','role':'operator','assigned_branches':list(BRANCHES[:2]),'custom_access':{'tabs':['inventory','reports','movements'],'actions':['receive','item_delete']}}))['id']
  ok(admin.post('/api/users',headers=h,json={'username':'viewer_multi','full_name':'Viewer Multi','password':'strong_password123','role':'viewer','assigned_branches':list(BRANCHES[:2])}))
  ok(staff.post('/api/login',json={'username':'staffmulti','password':'strong_password123'}));me=ok(staff.get('/api/me'));sh={'X-CSRF-Token':me['csrf']};assert me['assigned_branches']==list(BRANCHES[:2])
  ok(viewer.post('/api/login',json={'username':'viewer_multi','password':'strong_password123'}));vh={'X-CSRF-Token':ok(viewer.get('/api/me'))['csrf']}
  for cl in (staff,viewer):
   assert {r['branch'] for r in ok(cl.get('/api/items'))}==set(BRANCHES[:2])
   assert {r['branch'] for r in ok(cl.get('/api/positions'))['missing']}==set(BRANCHES[:2])
   assert cl.get(f'/api/items/{ids[BRANCHES[2]]}/history').status_code==404
   assert cl.get(f'/api/items/{ids[BRANCHES[2]]}/shipments').status_code==404
  def receipt(cl,head,b):return cl.post('/api/movements',headers=head,json={'kind':'IN','source':'Test','paper_ref':'TEST','lines':[{'item_id':ids[b],'batch_no':'A','expiry_date':'2035-01-01','qty':7,'price_dinars':1,'price_fils_component':0}]})
  moves=[ok(receipt(staff,sh,b)) for b in BRANCHES[:2]];assert receipt(staff,sh,BRANCHES[2]).status_code==403
  denied=ok(receipt(admin,h,BRANCHES[2]));assert viewer.get(f"/api/movements/{denied['id']}/voucher").status_code==404
  assert {r['id'] for r in ok(viewer.get('/api/movements'))}=={m['id'] for m in moves}
  assert ok(viewer.get('/api/movements-page'))['total']==2
  assert len(ok(viewer.get('/api/batches')))==2
  assert ok(viewer.get('/api/dashboard'))['stock']==14
  assert len(ok(viewer.get('/api/notifications'))['near_expiry'])==0
  day=dt.date.today().isoformat();assert viewer.get(f'/api/analytics?start={day}&end={day}&branch={BRANCHES[2]}').status_code==403
  assert all(r['branch'] in BRANCHES[:2] for r in ok(viewer.get(f'/api/analytics?start=2020-01-01&end=2030-01-01'))['rows'])
  unused=ok(admin.post('/api/items',headers=h,json=product(BRANCHES[1],'Unused')))['id']
  assert viewer.delete(f'/api/items/{unused}',headers=vh).status_code==403
  assert staff.delete(f'/api/items/{ids[BRANCHES[2]]}',headers=sh).status_code==403
  assert staff.delete(f'/api/items/{ids[BRANCHES[0]]}',headers=sh).status_code==409
  ok(staff.delete(f'/api/items/{unused}',headers=sh));assert unused not in {i['id'] for i in ok(admin.get('/api/items'))}
  ok(admin.patch(f'/api/users/{uid}',headers=h,json={'assigned_branches':[BRANCHES[0]]}));assert staff.get('/api/me').status_code==401
  with db(readonly=True) as c:assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok';assert not c.execute('PRAGMA foreign_key_check').fetchall();assert c.execute("SELECT COUNT(*) FROM audit_log WHERE action='ITEM_DELETED'").fetchone()[0]==1
 print('PASS BT 1.6 multi-branch access and denial, scoped reports/vouchers, audited deletion, history protection, session revocation, integrity')
