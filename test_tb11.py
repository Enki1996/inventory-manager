"""TB 1.1 targeted beta regression (isolated SQLite)."""
import os,tempfile,io,zipfile,json,sqlite3
from fastapi.testclient import TestClient
with tempfile.TemporaryDirectory() as tmp:
 os.environ['WAREHOUSE_DATA_DIR']=tmp
 os.environ.pop('WAREHOUSE_PUBLIC_DEPLOY',None)
 from app import app,db,SCHEMA_VERSION,APP_RELEASE
 def ok(r):
  assert r.status_code==200,(r.status_code,r.text[:800]);return r.json()
 with TestClient(app) as c, TestClient(app) as viewer:
  assert (SCHEMA_VERSION,APP_RELEASE)==(12,'TB 1.1')
  assert viewer.get('/login.html',follow_redirects=False).status_code==200
  ok(c.post('/api/login',json={'username':'enki','password':'123'}));h={'X-CSRF-Token':ok(c.get('/api/me'))['csrf']}
  assert c.get('/login.html',follow_redirects=False).headers['location']=='/dashboard.html'
  assert c.get('/').status_code==200 and c.get('/api/me').status_code==200
  base={'branch':'medication','trade_name':'Same medicine','name':'Same ingredient','category':'سجل الحبوب - قسم الصيدلة','unit':'حب','annual_need':120,'manufacturer':'Catalog company'}
  book=base['category']; other='سجل الحياتية - قسم الصيدلة'
  a=ok(c.post('/api/items',headers=h,json=base))['id']
  b=ok(c.post('/api/items',headers=h,json={**base,'category':other,'manufacturer':'Other company','annual_need':480}))['id']
  def item(i):return next(x for x in ok(c.get('/api/items')) if x['id']==i)
  def lots(i):return [x for x in ok(c.get('/api/batches')) if x['item_id']==i]
  assert (item(a)['active'],item(a)['auto_inactive'],item(a)['stock'])==(0,1,0)
  assert item(b)['category']==other and item(b)['annual_need']==480
  def receipt(i,book=book,qty=10,lot='NEW',exp='2035-01-01'):
   return c.post('/api/movements',headers=h,json={'kind':'IN','route':'purchase_receipt','source':'Test','paper_ref':'IN-1','lines':[{'item_id':i,'book':book,'batch_no':lot,'expiry_date':exp,'qty':qty,'price_dinars':10,'price_fils_component':0}]})
  assert receipt(a,other).status_code==422
  ok(receipt(a));bid=lots(a)[0]['id'];assert (item(a)['active'],item(a)['stock'])==(1,10)
  dep=ok(c.get('/api/departments'))[0]['id']
  def issue(qty,book=book):return c.post('/api/movements',headers=h,json={'kind':'OUT','route':'department_issue','paper_ref':'O-1','dispatch_ref':'D-1','department_id':dep,'lines':[{'item_id':a,'book':book,'batch_id':bid,'qty':qty}]})
  assert issue(1,other).status_code==422
  ok(c.patch(f'/api/batches/{bid}/status',headers=h,json={'active':False}));assert lots(a)[0]['active']==0
  assert issue(1).status_code==409
  ok(c.patch(f'/api/batches/{bid}/status',headers=h,json={'active':True}));move=ok(issue(10))
  assert (item(a)['active'],item(a)['auto_inactive'],item(a)['stock'])==(0,1,0)
  u=ok(c.post('/api/recovery/undo',headers=h,json={'movement_id':move['id'],'reason':'Test undo depleted stock','password':'123','confirmation':'UNDO'}));assert item(a)['active']==1
  ok(c.post('/api/recovery/redo',headers=h,json={'undo_movement_id':u['undo_movement_id'],'reason':'Test redo depleted stock','password':'123','confirmation':'REDO'}));assert item(a)['active']==0
  # Return to a record with no prior issues or recorded lots, with an expired lot.
  ret=ok(c.post('/api/movements',headers=h,json={'kind':'RETURN','route':'internal_return','department_id':dep,'dispatch_ref':'R-1','lines':[{'item_id':b,'book':other,'batch_no':'HISTORIC','expiry_date':'2020-01-01','qty':7,'price_dinars':5,'price_fils_component':0}]}))
  assert item(b)['stock']==7 and item(b)['active']==1 and lots(b)[0]['expiry_date']=='2020-01-01'
  ok(receipt(a));assert item(a)['active']==1
  ok(c.patch(f'/api/items/{a}',headers=h,json={**base,'stock_status':'manual'}));assert item(a)['auto_inactive']==0 and item(a)['active']==0
  assert receipt(a).status_code==422
  ok(c.post('/api/movements',headers=h,json={'kind':'IN','source':'Test','paper_ref':'MANUAL-1','lines':[{'item_id':a,'book':book,'include_inactive':True,'batch_no':'NEW','expiry_date':'2035-01-01','qty':1,'price_dinars':10,'price_fils_component':0}]}));assert item(a)['active']==0 and item(a)['auto_inactive']==0
  ok(c.patch(f'/api/items/{a}',headers=h,json={**base,'stock_status':'auto'}));assert item(a)['active']==1
  opened=ok(c.post('/api/items',headers=h,json={**base,'opening_balance':True,'opening_lots':[{'batch_no':'OPEN','expiry_date':'2035-01-01','opening_qty':3,'price_dinars':7,'price_fils_component':0,'manufacturer':'Lot-specific maker'}]}))
  assert lots(opened['id'])[0]['manufacturer']=='Lot-specific maker'
  assert item(opened['id'])['active']==1
  # Server-side branch and action enforcement.
  ok(c.post('/api/users',headers=h,json={'username':'testviewer','password':'strong_viewer_password','full_name':'Viewer','role':'viewer','branch':'medication'}))
  ok(viewer.post('/api/login',json={'username':'testviewer','password':'strong_viewer_password'}));vh={'X-CSRF-Token':ok(viewer.get('/api/me'))['csrf']}
  assert viewer.patch(f'/api/batches/{bid}/status',headers=vh,json={'active':False}).status_code==403
  with db(readonly=True) as cx:
   assert cx.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
   assert not cx.execute('PRAGMA foreign_key_check').fetchall()
   assert not cx.execute('SELECT b.id FROM batches b LEFT JOIN movement_lines l ON l.batch_id=b.id GROUP BY b.id HAVING b.on_hand<>COALESCE(SUM(l.qty*l.direction),0)').fetchall()
  exp=c.get('/api/backup/export');assert exp.status_code==200
  assert json.loads(zipfile.ZipFile(io.BytesIO(exp.content)).read('manifest.json'))['schema_version']==12
  today=__import__('datetime').datetime.now(__import__('zoneinfo').ZoneInfo('Asia/Baghdad')).date().isoformat()
  analytics=ok(c.get(f'/api/analytics?start={today}&end={today}&item={a}'));assert analytics['reconciliation']==0
  assert c.get(f'/api/analytics/export?start={today}&end={today}').status_code==200
  ok(c.post('/api/backup/restore',files={'backup':('demo.zip',exp.content,'application/zip')},headers={**h,'X-Restore-Confirmation':'RESTORE'}))
  ok(c.post('/api/login',json={'username':'enki','password':'123'}));assert item(b)['stock']==7
 print('PASS TB 1.1 stock lifecycle, independent book records, lot disable, expired historical return, undo/redo, opening manufacturer, sessions, permissions, ledger, export and restore')
