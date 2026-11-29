"""TB 1.15 notifications and printable vouchers, isolated database."""
import os,tempfile,datetime as dt
from zoneinfo import ZoneInfo
from fastapi.testclient import TestClient
with tempfile.TemporaryDirectory() as tmp:
 os.environ['WAREHOUSE_DATA_DIR']=tmp
 os.environ.pop('WAREHOUSE_PUBLIC_DEPLOY',None)
 from app import app,db,SCHEMA_VERSION,APP_RELEASE
 def ok(r):
  assert r.status_code==200,(r.status_code,r.text[:700]);return r.json()
 with TestClient(app) as c, TestClient(app) as anon:
  assert SCHEMA_VERSION==12 and APP_RELEASE=='TB 1.15'
  assert anon.get('/api/notifications').status_code==401
  assert anon.get('/api/movements/1/voucher').status_code==401
  ok(c.post('/api/login',json={'username':'enki','password':'123'}));h={'X-CSRF-Token':ok(c.get('/api/me'))['csrf']}
  base={'branch':'medication','trade_name':'Shared medicine','name':'Same ingredient','category':'سجل الحبوب - قسم الصيدلة','unit':'حب','annual_need':120}
  a=ok(c.post('/api/items',headers=h,json=base))['id'];b=ok(c.post('/api/items',headers=h,json={**base,'category':'سجل الحياتية - قسم الصيدلة'}))['id']
  today=dt.datetime.now(ZoneInfo('Asia/Baghdad')).date(); exp=(today+dt.timedelta(days=100)).isoformat()
  def receive(i,book,qty):return ok(c.post('/api/movements',headers=h,json={'kind':'IN','source':'Test','paper_ref':'REF-IN','lines':[{'item_id':i,'book':book,'batch_no':'B-1','expiry_date':exp,'qty':qty,'price_dinars':2,'price_fils_component':500}]}))
  # Each book must be tracked separately, even with an identical product name.
  r=receive(a,base['category'],10);r2=receive(b,'سجل الحياتية - قسم الصيدلة',20)
  lots=ok(c.get('/api/batches'));bid=next(x['id'] for x in lots if x['item_id']==a)
  dep=ok(c.get('/api/departments'))[0]['id']
  out=ok(c.post('/api/movements',headers=h,json={'kind':'OUT','route':'department_issue','department_id':dep,'emergency_pending':True,'lines':[{'item_id':a,'book':base['category'],'batch_id':bid,'qty':10}]}))
  ok(c.patch(f'/api/batches/{bid}/status',headers=h,json={'active':False}))
  with db() as cx:
   old=(dt.datetime.now(dt.timezone.utc)-dt.timedelta(days=100)).isoformat(timespec='seconds')
   cx.execute('UPDATE items SET created_at=? WHERE id=?',(old,b))
   cx.execute('UPDATE movements SET created_at=? WHERE id=?',(old,r2['id']))
  n=ok(c.get('/api/notifications')); assert a in {x['item_id'] for x in n['missing']} and b not in {x['item_id'] for x in n['missing']}
  assert next(x for x in n['missing'] if x['item_id']==a)['category']==base['category']
  assert b in {x['item_id'] for x in n['near_expiry']} and a in {x['item_id'] for x in n['scarce']}
  assert b in {x['item_id'] for x in n['dormant']} and out['id'] in {x['id'] for x in n['pending']}
  for m in (r,r2,out):
   v=ok(c.get(f"/api/movements/{m['id']}/voucher")); assert v['code']==m['code'] and len(v['lines'])==1 and v['lines'][0]['book']
   assert ok(c.get(f"/api/movements/{m['id']}/voucher"))['code']==v['code']
  assert c.get('/api/movements/999999/voucher').status_code==404
  # Reversal of issue must be marked on voucher and replenish missing item.
  undo=ok(c.post('/api/recovery/undo',headers=h,json={'movement_id':out['id'],'reason':'Test reversing dispatch','password':'123','confirmation':'UNDO'}))
  assert ok(c.get(f"/api/movements/{out['id']}/voucher"))['lines'][0]['reversed']==1
  assert a not in {x['item_id'] for x in ok(c.get('/api/notifications'))['missing']}
  ok(c.post('/api/recovery/redo',headers=h,json={'undo_movement_id':undo['undo_movement_id'],'reason':'Test redoing dispatch','password':'123','confirmation':'REDO'}))
  assert ok(c.get(f"/api/movements/{out['id']}/voucher"))['lines'][0]['reversed']==0
  assert a in {x['item_id'] for x in ok(c.get('/api/notifications'))['missing']}
  with db(readonly=True) as cx:
   assert cx.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
   assert not cx.execute('PRAGMA foreign_key_check').fetchall()
  assert c.get('/static/print-voucher.html').status_code==200
 print('PASS TB 1.15: notification book identity, inactive lot depletion, expiry, scarcity, dormant, paperwork, authentication, stable voucher references, reversal state, SQLite integrity')
