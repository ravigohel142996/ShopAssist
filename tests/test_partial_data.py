from app.main import connect, eligibility
from tests.test_core import client


def test_partial_items_do_not_produce_eligibility(client):
    with connect() as db:
        row=db.execute("SELECT * FROM orders WHERE order_id IN (SELECT order_id FROM order_items GROUP BY order_id HAVING count(*)>1) LIMIT 1").fetchone()
        order=dict(row); order['status']='delivered'; order['delivered_at']='2026-12-19'
        assert 'preliminary' in eligibility(db,order).lower()
        db.execute('DELETE FROM order_items WHERE order_id=? AND line_no=1',(order['order_id'],))
        result=eligibility(db,order).lower()
        assert 'cannot determine' in result and 'incomplete' in result
        assert 'preliminary' not in result
        order['items']='malformed'
        assert 'cannot determine' in eligibility(db,order).lower()


def test_missing_shipment_does_not_invent_tracking(client):
    with connect() as db:
        row=db.execute('SELECT o.order_id,o.customer_email FROM orders o JOIN shipments s ON s.order_id=o.order_id LIMIT 1').fetchone()
        oid,email=row['order_id'],row['customer_email']
        db.execute('DELETE FROM shipments WHERE order_id=?',(oid,))
    response=client.post('/chat',json={'message':'Track my order','order_id':oid,'email':email})
    assert response.status_code==200
    data=response.json()
    assert 'no shipment record' in data['answer'].lower()
    assert not any(card['type']=='shipment' for card in data['cards'])
    wrong=client.post('/chat',json={'message':'Track my order','order_id':oid,'email':'wrong@example.com'}).json()
    assert 'could not verify' in wrong['answer'].lower()
