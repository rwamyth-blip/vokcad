from fastapi.testclient import TestClient
from app.main import app
client = TestClient(app)

def test_rectangle_preview_only():
    r = client.post('/api/v1/copilot/plan', json={'prompt':'rectangle 4000 by 5000 mm','discipline':'architecture','units':'mm'})
    assert r.status_code == 200
    assert r.json()['operations'][0]['operation'] == 'draw_rectangle'
    assert r.json()['execution_enabled'] is False

def test_approval_does_not_execute():
    p = client.post('/api/v1/copilot/plan', json={'prompt':'line 0 0 100 100'}).json()
    r = client.post('/api/v1/copilot/approve', json={'plan_id':p['plan_id'],'approved':True})
    assert r.status_code == 200 and r.json()['executed'] is False

def test_unknown_plan_404():
    assert client.post('/api/v1/copilot/approve', json={'plan_id':'missing','approved':True}).status_code == 404
