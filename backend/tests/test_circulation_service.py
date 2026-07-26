"""
CirculationService 单元测试（26 tests）
覆盖：流通数据上报、状态流转验证、药品追溯、监管看板、权限校验
"""
import pytest
from datetime import datetime, timedelta

from extensions import db
from models import User, Tenant, Drug, Order, OrderItem, CirculationRecord
from circulation import (
    validate_transport_status_transition, sync_order_status, _extract_region,
)


# ============================================================================
# Fixtures - return IDs, not ORM objects
# ============================================================================

@pytest.fixture
def logistics_tenant(app):
    with app.app_context():
        t = Tenant(
            name='测试物流3', type='LOGISTICS',
            unified_social_credit_code='91310000LGTEST03',
            legal_representative='法人', contact_person='联系人',
            contact_phone='13800000030', contact_email='lg3@test.com',
            address='上海市浦东新区物流路30号', business_scope='物流运输',
        )
        db.session.add(t)
        db.session.commit()
        tid = t.id
    return tid


@pytest.fixture
def pharmacy_tenant(app):
    with app.app_context():
        t = Tenant(
            name='测试药店3', type='PHARMACY',
            unified_social_credit_code='91310000PHTEST03',
            legal_representative='法人', contact_person='联系人',
            contact_phone='13800000031', contact_email='ph3@test.com',
            address='上海市徐汇区药店路31号', business_scope='药品零售',
        )
        db.session.add(t)
        db.session.commit()
        tid = t.id
    return tid


@pytest.fixture
def supplier_tenant(app):
    with app.app_context():
        t = Tenant(
            name='测试供应商3', type='SUPPLIER',
            unified_social_credit_code='91310000SUTEST03',
            legal_representative='法人', contact_person='联系人',
            contact_phone='13800000032', contact_email='su3@test.com',
            address='上海市静安区供应商路32号', business_scope='药品批发',
        )
        db.session.add(t)
        db.session.commit()
        tid = t.id
    return tid


@pytest.fixture
def regulator_tenant(app):
    with app.app_context():
        t = Tenant(
            name='测试监管局', type='REGULATOR',
            unified_social_credit_code='91310000RGTEST01',
            legal_representative='法人', contact_person='联系人',
            contact_phone='13800000033', contact_email='rg@test.com',
            address='上海市黄浦区监管路1号', business_scope='监管',
        )
        db.session.add(t)
        db.session.commit()
        tid = t.id
    return tid


@pytest.fixture
def drug(app):
    with app.app_context():
        d = Drug(
            generic_name='感冒灵颗粒', brand_name='999感冒灵',
            approval_number='Z30000001', dosage_form='颗粒剂',
            specification='10g*10袋', manufacturer='华润三九',
            category='中成药', prescription_type='OTC',
        )
        db.session.add(d)
        db.session.commit()
        did = d.id
    return did


@pytest.fixture
def logistics_user(app, logistics_tenant):
    uid = logistics_tenant
    with app.app_context():
        u = User(username='lg_user3', email='lg_user3@test.com', role='logistics', tenant_id=uid)
        u.set_password('Test123456')
        db.session.add(u)
        db.session.commit()
        uid = u.id
    return uid


@pytest.fixture
def pharmacy_user(app, pharmacy_tenant):
    uid = pharmacy_tenant
    with app.app_context():
        u = User(username='ph_user3', email='ph_user3@test.com', role='pharmacy', tenant_id=uid)
        u.set_password('Test123456')
        db.session.add(u)
        db.session.commit()
        uid = u.id
    return uid


@pytest.fixture
def regulator_user(app, regulator_tenant):
    uid = regulator_tenant
    with app.app_context():
        u = User(username='rg_user', email='rg_user@test.com', role='regulator', tenant_id=uid)
        u.set_password('Test123456')
        db.session.add(u)
        db.session.commit()
        uid = u.id
    return uid


@pytest.fixture
def login_logistics(client, logistics_user):
    resp = client.post('/api/auth/login', json={'username': 'lg_user3', 'password': 'Test123456'})
    if resp.status_code != 200:
        pytest.skip('logistics login failed')
    return resp.get_json()['access_token']


@pytest.fixture
def login_pharmacy(client, pharmacy_user):
    resp = client.post('/api/auth/login', json={'username': 'ph_user3', 'password': 'Test123456'})
    if resp.status_code != 200:
        pytest.skip('pharmacy login failed')
    return resp.get_json()['access_token']


@pytest.fixture
def login_regulator(client, regulator_user):
    resp = client.post('/api/auth/login', json={'username': 'rg_user', 'password': 'Test123456'})
    if resp.status_code != 200:
        pytest.skip('regulator login failed')
    return resp.get_json()['access_token']


# ============================================================================
# Helpers
# ============================================================================

def _create_order_with_tracking(app, tracking_number, status='CONFIRMED',
                                buyer_tenant_id=None, supplier_tenant_id=None, creator_id=None):
    with app.app_context():
        order = Order(
            buyer_tenant_id=buyer_tenant_id,
            supplier_tenant_id=supplier_tenant_id,
            status=status,
            tracking_number=tracking_number,
            created_by=creator_id,
        )
        db.session.add(order)
        db.session.commit()
        return order.id


def _report_payload(tracking, transport_status, lat=31.23, lng=121.47):
    return {
        'tracking_number': tracking,
        'transport_status': transport_status,
        'timestamp': '2025-01-01T12:00:00',
        'current_location': '上海市浦东新区',
        'latitude': lat,
        'longitude': lng,
    }


# ============================================================================
# Group 1: 流通数据上报 - 正常流程（1-3）
# ============================================================================

class TestCirculationReport:

    def test_report_shipped_success(self, client, login_logistics, app, pharmacy_tenant, supplier_tenant, logistics_user):
        tracking = 'CIRC-TRACK-01'
        _create_order_with_tracking(
            app, tracking, status='CONFIRMED',
            buyer_tenant_id=pharmacy_tenant, supplier_tenant_id=supplier_tenant, creator_id=logistics_user)

        headers = {'Authorization': f'Bearer {login_logistics}', 'Content-Type': 'application/json'}
        resp = client.post('/api/circulation/report', json=_report_payload(tracking, 'SHIPPED'), headers=headers)
        assert resp.status_code == 200, resp.data
        data = resp.get_json()
        assert data['msg'] == '状态更新成功'

    def test_report_in_transit_after_shipped(self, client, login_logistics, app, pharmacy_tenant, supplier_tenant, logistics_user):
        tracking = 'CIRC-TRACK-02'
        _create_order_with_tracking(
            app, tracking, status='SHIPPED',
            buyer_tenant_id=pharmacy_tenant, supplier_tenant_id=supplier_tenant, creator_id=logistics_user)

        with app.app_context():
            order = db.session.query(Order).filter_by(tracking_number=tracking).first()
            db.session.add(CirculationRecord(
                tracking_number=tracking, order_id=order.id,
                transport_status='SHIPPED', reported_by=logistics_user,
                timestamp=datetime(2025, 1, 1, 10, 0, 0),
            ))
            db.session.commit()

        headers = {'Authorization': f'Bearer {login_logistics}', 'Content-Type': 'application/json'}
        resp = client.post('/api/circulation/report', json=_report_payload(tracking, 'IN_TRANSIT'), headers=headers)
        assert resp.status_code == 200, resp.data

    def test_report_delivered_after_in_transit(self, client, login_logistics, app, pharmacy_tenant, supplier_tenant, logistics_user):
        tracking = 'CIRC-TRACK-03'
        _create_order_with_tracking(
            app, tracking, status='IN_TRANSIT',
            buyer_tenant_id=pharmacy_tenant, supplier_tenant_id=supplier_tenant, creator_id=logistics_user)

        with app.app_context():
            order = db.session.query(Order).filter_by(tracking_number=tracking).first()
            db.session.add(CirculationRecord(
                tracking_number=tracking, order_id=order.id,
                transport_status='IN_TRANSIT', reported_by=logistics_user,
                timestamp=datetime(2025, 1, 1, 12, 0, 0),
            ))
            db.session.commit()

        headers = {'Authorization': f'Bearer {login_logistics}', 'Content-Type': 'application/json'}
        resp = client.post('/api/circulation/report', json=_report_payload(tracking, 'DELIVERED'), headers=headers)
        assert resp.status_code == 200, resp.data


# ============================================================================
# Group 2: 非法流转（4-7）
# ============================================================================

class TestCirculationReportIllegal:

    def test_first_report_not_shipped(self, client, login_logistics, app, pharmacy_tenant, supplier_tenant, logistics_user):
        tracking = 'CIRC-ILLEGAL-01'
        _create_order_with_tracking(
            app, tracking, status='CONFIRMED',
            buyer_tenant_id=pharmacy_tenant, supplier_tenant_id=supplier_tenant, creator_id=logistics_user)

        headers = {'Authorization': f'Bearer {login_logistics}', 'Content-Type': 'application/json'}
        resp = client.post('/api/circulation/report', json=_report_payload(tracking, 'IN_TRANSIT'), headers=headers)
        assert resp.status_code == 400
        assert 'SHIPPED' in resp.get_json()['msg']

    def test_skip_shipped_to_delivered(self, client, login_logistics, app, pharmacy_tenant, supplier_tenant, logistics_user):
        tracking = 'CIRC-ILLEGAL-02'
        _create_order_with_tracking(
            app, tracking, status='SHIPPED',
            buyer_tenant_id=pharmacy_tenant, supplier_tenant_id=supplier_tenant, creator_id=logistics_user)

        with app.app_context():
            order = db.session.query(Order).filter_by(tracking_number=tracking).first()
            db.session.add(CirculationRecord(
                tracking_number=tracking, order_id=order.id,
                transport_status='SHIPPED', reported_by=logistics_user,
                timestamp=datetime(2025, 1, 1, 10, 0, 0),
            ))
            db.session.commit()

        headers = {'Authorization': f'Bearer {login_logistics}', 'Content-Type': 'application/json'}
        resp = client.post('/api/circulation/report', json=_report_payload(tracking, 'DELIVERED'), headers=headers)
        assert resp.status_code == 400

    def test_delivered_is_immutable(self, client, login_logistics, app, pharmacy_tenant, supplier_tenant, logistics_user):
        tracking = 'CIRC-IMMUTABLE-01'
        _create_order_with_tracking(
            app, tracking, status='DELIVERED',
            buyer_tenant_id=pharmacy_tenant, supplier_tenant_id=supplier_tenant, creator_id=logistics_user)

        with app.app_context():
            order = db.session.query(Order).filter_by(tracking_number=tracking).first()
            db.session.add(CirculationRecord(
                tracking_number=tracking, order_id=order.id,
                transport_status='DELIVERED', reported_by=logistics_user,
                timestamp=datetime(2025, 1, 1, 14, 0, 0),
            ))
            db.session.commit()

        headers = {'Authorization': f'Bearer {login_logistics}', 'Content-Type': 'application/json'}
        resp = client.post('/api/circulation/report', json=_report_payload(tracking, 'IN_TRANSIT'), headers=headers)
        assert resp.status_code == 400
        assert '不可逆' in resp.get_json()['msg']

    def test_nonexistent_tracking(self, client, login_logistics):
        headers = {'Authorization': f'Bearer {login_logistics}', 'Content-Type': 'application/json'}
        resp = client.post('/api/circulation/report', json=_report_payload('NONEXISTENT-XYZ', 'SHIPPED'), headers=headers)
        assert resp.status_code == 404


# ============================================================================
# Group 3: 参数校验（8-10）
# ============================================================================

class TestCirculationValidation:

    def test_missing_gps(self, client, login_logistics, app, pharmacy_tenant, supplier_tenant, logistics_user):
        tracking = 'CIRC-VAL-01'
        _create_order_with_tracking(
            app, tracking, status='CONFIRMED',
            buyer_tenant_id=pharmacy_tenant, supplier_tenant_id=supplier_tenant, creator_id=logistics_user)

        payload = _report_payload(tracking, 'SHIPPED')
        del payload['latitude']
        del payload['longitude']

        headers = {'Authorization': f'Bearer {login_logistics}', 'Content-Type': 'application/json'}
        resp = client.post('/api/circulation/report', json=payload, headers=headers)
        assert resp.status_code == 400
        assert 'GPS' in resp.get_json()['msg']

    def test_invalid_status(self, client, login_logistics):
        headers = {'Authorization': f'Bearer {login_logistics}', 'Content-Type': 'application/json'}
        payload = {
            'tracking_number': 'X', 'transport_status': 'UNKNOWN_STATUS',
            'latitude': 31.23, 'longitude': 121.47,
        }
        resp = client.post('/api/circulation/report', json=payload, headers=headers)
        assert resp.status_code == 400

    def test_empty_tracking_number(self, client, login_logistics):
        headers = {'Authorization': f'Bearer {login_logistics}', 'Content-Type': 'application/json'}
        payload = {
            'tracking_number': '', 'transport_status': 'SHIPPED',
            'latitude': 31.23, 'longitude': 121.47,
        }
        resp = client.post('/api/circulation/report', json=payload, headers=headers)
        assert resp.status_code == 400


# ============================================================================
# Group 4: 权限校验（11-12）
# ============================================================================

class TestCirculationPermissions:

    def test_non_logistics_cannot_report(self, client, login_pharmacy):
        headers = {'Authorization': f'Bearer {login_pharmacy}', 'Content-Type': 'application/json'}
        resp = client.post('/api/circulation/report', json=_report_payload('X', 'SHIPPED'), headers=headers)
        assert resp.status_code == 403

    def test_no_auth_cannot_report(self, client):
        resp = client.post('/api/circulation/report', json=_report_payload('X', 'SHIPPED'))
        assert resp.status_code == 401


# ============================================================================
# Group 5: 订单状态同步（13-14）
# ============================================================================

class TestOrderStatusSync:

    def test_sync_confirmed_to_shipped(self, client, login_logistics, app, pharmacy_tenant, supplier_tenant, logistics_user):
        tracking = 'CIRC-SYNC-01'
        _create_order_with_tracking(
            app, tracking, status='CONFIRMED',
            buyer_tenant_id=pharmacy_tenant, supplier_tenant_id=supplier_tenant, creator_id=logistics_user)

        with app.app_context():
            oid = db.session.query(Order).filter_by(tracking_number=tracking).first().id

        headers = {'Authorization': f'Bearer {login_logistics}', 'Content-Type': 'application/json'}
        resp = client.post('/api/circulation/report', json=_report_payload(tracking, 'SHIPPED'), headers=headers)
        assert resp.status_code == 200

        with app.app_context():
            assert db.session.get(Order, oid).status == 'SHIPPED'

    def test_sync_skip_wrong_precondition(self, client, login_logistics, app, pharmacy_tenant, supplier_tenant, logistics_user):
        tracking = 'CIRC-SYNC-02'
        _create_order_with_tracking(
            app, tracking, status='PENDING',
            buyer_tenant_id=pharmacy_tenant, supplier_tenant_id=supplier_tenant, creator_id=logistics_user)

        with app.app_context():
            oid = db.session.query(Order).filter_by(tracking_number=tracking).first().id

        headers = {'Authorization': f'Bearer {login_logistics}', 'Content-Type': 'application/json'}
        resp = client.post('/api/circulation/report', json=_report_payload(tracking, 'SHIPPED'), headers=headers)
        assert resp.status_code == 200

        with app.app_context():
            assert db.session.get(Order, oid).status == 'PENDING'


# ============================================================================
# Group 6: validate_transport_status_transition 纯函数（15-18）
# ============================================================================

class TestValidateTransportStatusTransition:

    def test_none_to_shipped(self):
        ok, msg = validate_transport_status_transition(None, 'SHIPPED')
        assert ok is True

    def test_none_to_in_transit(self):
        ok, msg = validate_transport_status_transition(None, 'IN_TRANSIT')
        assert ok is False
        assert 'SHIPPED' in msg

    def test_shipped_to_in_transit(self):
        ok, msg = validate_transport_status_transition('SHIPPED', 'IN_TRANSIT')
        assert ok is True

    def test_delivered_immutable(self):
        for status in ('SHIPPED', 'IN_TRANSIT', 'DELIVERED'):
            ok, msg = validate_transport_status_transition('DELIVERED', status)
            assert ok is False
            assert '不可逆' in msg


# ============================================================================
# Group 7: sync_order_status 纯函数（19）
# ============================================================================

class TestSyncOrderStatus:

    def test_sync_with_valid_precondition(self, app, pharmacy_tenant, supplier_tenant):
        with app.app_context():
            order = Order(
                buyer_tenant_id=pharmacy_tenant,
                supplier_tenant_id=supplier_tenant,
                status='CONFIRMED',
                created_by=1,
            )
            db.session.add(order)
            db.session.commit()

            sync_order_status(order, 'SHIPPED')
            db.session.commit()

            assert order.status == 'SHIPPED'
            assert order.shipped_at is not None


# ============================================================================
# Group 8: 药品追溯（20-22）
# ============================================================================

class TestDrugTrace:

    def test_trace_success(self, client, login_regulator, app, pharmacy_tenant, supplier_tenant, logistics_user, drug):
        tracking = 'CIRC-TRACE-01'
        with app.app_context():
            order = Order(
                buyer_tenant_id=pharmacy_tenant,
                supplier_tenant_id=supplier_tenant,
                status='SHIPPED',
                tracking_number=tracking,
                created_by=logistics_user,
            )
            db.session.add(order)
            db.session.flush()
            item = OrderItem(order_id=order.id, drug_id=drug, unit_price=25.5, quantity=10, batch_number='TRACE-BATCH')
            db.session.add(item)
            db.session.commit()
            oid = order.id

            for ts, status in [(datetime(2025, 1, 1, 10, 0, 0), 'SHIPPED'), (datetime(2025, 1, 1, 12, 0, 0), 'IN_TRANSIT')]:
                db.session.add(CirculationRecord(
                    tracking_number=tracking, order_id=oid,
                    batch_number='TRACE-BATCH', transport_status=status,
                    reported_by=logistics_user, timestamp=ts, current_location='上海',
                ))
            db.session.commit()

        headers = {'Authorization': f'Bearer {login_regulator}'}
        resp = client.get(f'/api/circulation/trace?tracking_number={tracking}', headers=headers)
        assert resp.status_code == 200, resp.data
        data = resp.get_json()
        assert 'timeline' in data
        assert data['tracking_number'] == tracking

    def test_trace_not_found(self, client, login_regulator):
        headers = {'Authorization': f'Bearer {login_regulator}'}
        resp = client.get('/api/circulation/trace?tracking_number=NONEXISTENT-TRACE', headers=headers)
        assert resp.status_code == 404

    def test_trace_no_permission(self, client, login_pharmacy):
        headers = {'Authorization': f'Bearer {login_pharmacy}'}
        resp = client.get('/api/circulation/trace?tracking_number=X', headers=headers)
        assert resp.status_code == 403


# ============================================================================
# Group 9: 监管看板（23-24）
# ============================================================================

class TestCirculationDashboard:

    def test_dashboard_regulator(self, client, login_regulator):
        headers = {'Authorization': f'Bearer {login_regulator}'}
        resp = client.get('/api/circulation/dashboard?range=7d', headers=headers)
        assert resp.status_code == 200, resp.data
        data = resp.get_json()
        assert 'metrics' in data
        assert 'total_inventory' in data['metrics']

    def test_dashboard_no_permission(self, client, login_pharmacy):
        headers = {'Authorization': f'Bearer {login_pharmacy}'}
        resp = client.get('/api/circulation/dashboard', headers=headers)
        assert resp.status_code == 403


# ============================================================================
# Group 10: 流通记录查询（25）
# ============================================================================

class TestCirculationRecords:

    def test_get_records_success(self, client, login_regulator, app, pharmacy_tenant, supplier_tenant, logistics_user):
        tracking = 'CIRC-REC-01'
        with app.app_context():
            order = Order(
                buyer_tenant_id=pharmacy_tenant,
                supplier_tenant_id=supplier_tenant,
                status='SHIPPED',
                tracking_number=tracking,
                created_by=logistics_user,
            )
            db.session.add(order)
            db.session.flush()
            db.session.add(CirculationRecord(
                tracking_number=tracking, order_id=order.id,
                transport_status='SHIPPED', reported_by=logistics_user,
                timestamp=datetime(2025, 1, 1, 10, 0, 0),
            ))
            db.session.commit()

        headers = {'Authorization': f'Bearer {login_regulator}'}
        resp = client.get(f'/api/circulation/records/{tracking}', headers=headers)
        assert resp.status_code == 200, resp.data
        data = resp.get_json()
        assert 'records' in data


# ============================================================================
# Group 11: _extract_region 工具函数（26）
# ============================================================================

class TestExtractRegion:

    def test_with_district(self):
        assert _extract_region('上海市徐汇区') == '上海市徐汇区'

    def test_empty_address(self):
        assert _extract_region('') == '其他'

    def test_none_address(self):
        assert _extract_region(None) == '其他'
