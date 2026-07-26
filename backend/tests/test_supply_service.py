"""
SupplyService 单元测试（20 tests）
覆盖：供应信息创建/更新/删除/查询、待确认订单约束、数量管理、权限校验
"""
import pytest
from datetime import datetime, date, timedelta

from extensions import db
from models import User, Tenant, Drug, SupplyInfo, Order, OrderItem, InventoryItem
from services.supply_service import SupplyService
from supply import _get_available_inventory_quantity
from supply_utils import update_supply_info_quantity


# ============================================================================
# Fixtures - return IDs, not ORM objects
# ============================================================================

@pytest.fixture
def supplier_tenant(app):
    with app.app_context():
        t = Tenant(
            name='测试供应商', type='SUPPLIER',
            unified_social_credit_code='91310000SUTEST02',
            legal_representative='法人', contact_person='联系人',
            contact_phone='13800000010', contact_email='su2@test.com',
            address='上海市静安区供应商路10号', business_scope='药品批发',
        )
        db.session.add(t)
        db.session.commit()
        tid = t.id
    return tid


@pytest.fixture
def pharmacy_tenant(app):
    with app.app_context():
        t = Tenant(
            name='测试药店2', type='PHARMACY',
            unified_social_credit_code='91310000PHTEST02',
            legal_representative='法人', contact_person='联系人',
            contact_phone='13800000011', contact_email='ph2@test.com',
            address='上海市徐汇区药店路11号', business_scope='药品零售',
        )
        db.session.add(t)
        db.session.commit()
        tid = t.id
    return tid


@pytest.fixture
def drug(app):
    with app.app_context():
        d = Drug(
            generic_name='布洛芬缓释胶囊', brand_name='芬必得',
            approval_number='H20000001', dosage_form='胶囊剂',
            specification='300mg*20粒', manufacturer='中美史克',
            category='西药', prescription_type='OTC',
        )
        db.session.add(d)
        db.session.commit()
        did = d.id
    return did


@pytest.fixture
def supplier_user(app, supplier_tenant):
    tid = supplier_tenant
    with app.app_context():
        u = User(username='su_user2', email='su_user2@test.com', role='supplier', tenant_id=tid)
        u.set_password('Test123456')
        db.session.add(u)
        db.session.commit()
        uid = u.id
    return uid


@pytest.fixture
def pharmacy_user(app, pharmacy_tenant):
    tid = pharmacy_tenant
    with app.app_context():
        u = User(username='ph_user2', email='ph_user2@test.com', role='pharmacy', tenant_id=tid)
        u.set_password('Test123456')
        db.session.add(u)
        db.session.commit()
        uid = u.id
    return uid


@pytest.fixture
def login_supplier(client, supplier_user):
    resp = client.post('/api/auth/login', json={'username': 'su_user2', 'password': 'Test123456'})
    if resp.status_code != 200:
        pytest.skip('supplier login failed')
    return resp.get_json()['access_token']


@pytest.fixture
def login_pharmacy(client, pharmacy_user):
    resp = client.post('/api/auth/login', json={'username': 'ph_user2', 'password': 'Test123456'})
    if resp.status_code != 200:
        pytest.skip('pharmacy login failed')
    return resp.get_json()['access_token']


# ============================================================================
# Group 1: 创建供应信息（1-4）
# ============================================================================

class TestCreateSupplyInfo:

    def _create_inventory(self, app_ctx, tenant_id, drug_id, qty=500):
        with app_ctx:
            inv = InventoryItem(
                tenant_id=tenant_id, drug_id=drug_id,
                batch_number='INV-SUP-' + str(qty),
                production_date=date.today() - timedelta(days=30),
                expiry_date=date.today() + timedelta(days=365),
                quantity=qty, unit_price=20.0,
            )
            db.session.add(inv)
            db.session.commit()

    def test_create_supply_success(self, client, login_supplier, drug, supplier_tenant):
        self._create_inventory(client.application.app_context(), supplier_tenant, drug)
        headers = {'Authorization': f'Bearer {login_supplier}', 'Content-Type': 'application/json'}
        resp = client.post('/api/supply/info', json={
            'drug_id': drug, 'available_quantity': 100,
            'unit_price': 25.5, 'valid_until': (date.today() + timedelta(days=180)).isoformat(),
        }, headers=headers)
        assert resp.status_code == 201, resp.data
        data = resp.get_json()
        assert data['data']['status'] == 'ACTIVE'

    def test_create_supply_missing_fields(self, client, login_supplier):
        headers = {'Authorization': f'Bearer {login_supplier}', 'Content-Type': 'application/json'}
        resp = client.post('/api/supply/info', json={'drug_id': 1}, headers=headers)
        assert resp.status_code == 400
        assert '缺少必填字段' in resp.get_json()['msg']

    def test_create_supply_no_inventory(self, client, login_supplier, drug, supplier_tenant):
        headers = {'Authorization': f'Bearer {login_supplier}', 'Content-Type': 'application/json'}
        resp = client.post('/api/supply/info', json={
            'drug_id': drug, 'available_quantity': 100,
            'unit_price': 25.5, 'valid_until': (date.today() + timedelta(days=180)).isoformat(),
        }, headers=headers)
        assert resp.status_code == 400
        assert '库存' in resp.get_json()['msg']

    def test_create_supply_invalid_date(self, client, login_supplier, drug, supplier_tenant):
        self._create_inventory(client.application.app_context(), supplier_tenant, drug)
        headers = {'Authorization': f'Bearer {login_supplier}', 'Content-Type': 'application/json'}
        resp = client.post('/api/supply/info', json={
            'drug_id': drug, 'available_quantity': 100,
            'unit_price': 25.5, 'valid_until': (date.today() - timedelta(days=1)).isoformat(),
        }, headers=headers)
        assert resp.status_code == 400
        assert '有效期' in resp.get_json()['msg']


# ============================================================================
# Group 2: 查询供应信息（5-7）
# ============================================================================

class TestGetSupplyInfo:

    def test_get_supply_list_with_login(self, client, login_pharmacy, app, pharmacy_tenant, supplier_tenant, drug):
        with app.app_context():
            si = SupplyInfo(
                tenant_id=supplier_tenant, drug_id=drug,
                available_quantity=100, unit_price=25.5,
                valid_until=date.today() + timedelta(days=180),
                min_order_quantity=1, status='ACTIVE',
            )
            db.session.add(si)
            db.session.commit()

        headers = {'Authorization': f'Bearer {login_pharmacy}'}
        resp = client.get('/api/supply/info', headers=headers)
        assert resp.status_code == 200, resp.data
        data = resp.get_json()
        assert 'items' in data['data']

    def test_get_supply_list_matches_drug_metadata_keyword(self, client, login_pharmacy, app, supplier_tenant, drug):
        with app.app_context():
            si = SupplyInfo(
                tenant_id=supplier_tenant, drug_id=drug,
                available_quantity=100, unit_price=25.5,
                valid_until=date.today() + timedelta(days=180),
                min_order_quantity=1, status='ACTIVE',
            )
            db.session.add(si)
            db.session.commit()

        headers = {'Authorization': f'Bearer {login_pharmacy}'}
        resp = client.get('/api/supply/info?drug_name=中美史克&per_page=20', headers=headers)
        assert resp.status_code == 200, resp.data
        data = resp.get_json()
        assert data['data']['pagination']['per_page'] == 20
        assert data['data']['pagination']['total'] == 1
        assert data['data']['items'][0]['drug']['manufacturer'] == '中美史克'

    def test_get_supply_detail(self, client, login_pharmacy, app, pharmacy_tenant, supplier_tenant, drug):
        with app.app_context():
            si = SupplyInfo(
                tenant_id=supplier_tenant, drug_id=drug,
                available_quantity=100, unit_price=25.5,
                valid_until=date.today() + timedelta(days=180),
                min_order_quantity=1, status='ACTIVE',
            )
            db.session.add(si)
            db.session.commit()
            sid = si.id

        headers = {'Authorization': f'Bearer {login_pharmacy}'}
        resp = client.get(f'/api/supply/info/{sid}', headers=headers)
        assert resp.status_code == 200, resp.data
        data = resp.get_json()
        assert data['data']['id'] == sid

    def test_get_supply_detail_not_found(self, client, login_pharmacy):
        headers = {'Authorization': f'Bearer {login_pharmacy}'}
        resp = client.get('/api/supply/info/99999', headers=headers)
        assert resp.status_code == 404


# ============================================================================
# Group 3: 更新供应信息 - 待确认订单约束（8-11）
# ============================================================================

class TestUpdateSupplyInfoConstraints:

    def _create_supply_and_pending_order(self, app, supplier_tenant, pharmacy_tenant, pharmacy_user, drug):
        with app.app_context():
            si = SupplyInfo(
                tenant_id=supplier_tenant, drug_id=drug,
                available_quantity=100, unit_price=25.5,
                valid_until=date.today() + timedelta(days=180),
                min_order_quantity=1, status='ACTIVE',
            )
            db.session.add(si)
            db.session.commit()

            order = Order(
                buyer_tenant_id=pharmacy_tenant,
                supplier_tenant_id=supplier_tenant,
                status='PENDING',
                created_by=pharmacy_user,
                supply_info_id=si.id,
            )
            db.session.add(order)
            db.session.flush()
            item = OrderItem(order_id=order.id, drug_id=drug, unit_price=25.5, quantity=10)
            db.session.add(item)
            db.session.commit()
            return si.id

    def test_update_core_field_with_pending_order(self, client, login_supplier, app, supplier_tenant, pharmacy_tenant, pharmacy_user, drug):
        sid = self._create_supply_and_pending_order(
            app, supplier_tenant, pharmacy_tenant, pharmacy_user, drug)
        headers = {'Authorization': f'Bearer {login_supplier}', 'Content-Type': 'application/json'}
        resp = client.put(f'/api/supply/info/{sid}', json={'unit_price': 99.9}, headers=headers)
        assert resp.status_code == 400
        assert '待确认订单' in resp.get_json()['msg']

    def test_deactivate_with_pending_order(self, client, login_supplier, app, supplier_tenant, pharmacy_tenant, pharmacy_user, drug):
        sid = self._create_supply_and_pending_order(
            app, supplier_tenant, pharmacy_tenant, pharmacy_user, drug)
        headers = {'Authorization': f'Bearer {login_supplier}', 'Content-Type': 'application/json'}
        resp = client.put(f'/api/supply/info/{sid}', json={'status': 'INACTIVE'}, headers=headers)
        assert resp.status_code == 400
        assert '不能下架' in resp.get_json()['msg']

    def test_update_description_with_pending_order(self, client, login_supplier, app, supplier_tenant, pharmacy_tenant, pharmacy_user, drug):
        sid = self._create_supply_and_pending_order(
            app, supplier_tenant, pharmacy_tenant, pharmacy_user, drug)
        headers = {'Authorization': f'Bearer {login_supplier}', 'Content-Type': 'application/json'}
        resp = client.put(f'/api/supply/info/{sid}', json={'description': '新的备注信息'}, headers=headers)
        assert resp.status_code == 200, resp.data
        with app.app_context():
            si = db.session.get(SupplyInfo, sid)
            assert si.description == '新的备注信息'

    def test_update_no_pending_order(self, client, login_supplier, app, supplier_tenant, drug):
        with app.app_context():
            inv = InventoryItem(
                tenant_id=supplier_tenant, drug_id=drug,
                batch_number='INV-UPD',
                production_date=date.today() - timedelta(days=30),
                expiry_date=date.today() + timedelta(days=365),
                quantity=500, unit_price=20.0,
            )
            db.session.add(inv)
            db.session.commit()
            si = SupplyInfo(
                tenant_id=supplier_tenant, drug_id=drug,
                available_quantity=100, unit_price=25.5,
                valid_until=date.today() + timedelta(days=180),
                min_order_quantity=1, status='ACTIVE',
                description='原始备注',
            )
            db.session.add(si)
            db.session.commit()
            sid = si.id

        headers = {'Authorization': f'Bearer {login_supplier}', 'Content-Type': 'application/json'}
        resp = client.put(f'/api/supply/info/{sid}', json={'unit_price': 30.0, 'description': '新备注'}, headers=headers)
        assert resp.status_code == 200, resp.data
        with app.app_context():
            si = db.session.get(SupplyInfo, sid)
            assert float(si.unit_price) == 30.0


# ============================================================================
# Group 4: 删除供应信息（12-13）
# ============================================================================

class TestDeleteSupplyInfo:

    def test_delete_with_pending_order(self, client, login_supplier, app, supplier_tenant, pharmacy_tenant, pharmacy_user, drug):
        with app.app_context():
            si = SupplyInfo(
                tenant_id=supplier_tenant, drug_id=drug,
                available_quantity=100, unit_price=25.5,
                valid_until=date.today() + timedelta(days=180),
                min_order_quantity=1, status='ACTIVE',
            )
            db.session.add(si)
            db.session.commit()
            order = Order(
                buyer_tenant_id=pharmacy_tenant,
                supplier_tenant_id=supplier_tenant,
                status='PENDING',
                created_by=pharmacy_user,
                supply_info_id=si.id,
            )
            db.session.add(order)
            db.session.commit()
            sid = si.id

        headers = {'Authorization': f'Bearer {login_supplier}', 'Content-Type': 'application/json'}
        resp = client.delete(f'/api/supply/info/{sid}', headers=headers)
        assert resp.status_code == 400
        assert '待确认订单' in resp.get_json()['msg']

    def test_delete_no_pending_order(self, client, login_supplier, app, supplier_tenant, drug):
        with app.app_context():
            si = SupplyInfo(
                tenant_id=supplier_tenant, drug_id=drug,
                available_quantity=100, unit_price=25.5,
                valid_until=date.today() + timedelta(days=180),
                min_order_quantity=1, status='ACTIVE',
            )
            db.session.add(si)
            db.session.commit()
            sid = si.id

        headers = {'Authorization': f'Bearer {login_supplier}', 'Content-Type': 'application/json'}
        resp = client.delete(f'/api/supply/info/{sid}', headers=headers)
        assert resp.status_code == 200, resp.data
        with app.app_context():
            assert db.session.get(SupplyInfo, sid) is None


# ============================================================================
# Group 5: update_supply_info_quantity 工具函数（14-19）
# ============================================================================

class TestUpdateSupplyQuantity:

    def test_increase_quantity(self, app, supplier_tenant, drug):
        with app.app_context():
            si = SupplyInfo(
                tenant_id=supplier_tenant, drug_id=drug,
                available_quantity=100, unit_price=25.5,
                valid_until=date.today() + timedelta(days=180),
                min_order_quantity=1, status='ACTIVE',
            )
            db.session.add(si)
            db.session.commit()
            old_id = si.id

            update_supply_info_quantity(supplier_tenant, drug, +50, '测试增加')
            db.session.commit()

            si = db.session.get(SupplyInfo, old_id)
            assert si.available_quantity == 150

    def test_decrease_quantity(self, app, supplier_tenant, drug):
        with app.app_context():
            si = SupplyInfo(
                tenant_id=supplier_tenant, drug_id=drug,
                available_quantity=100, unit_price=25.5,
                valid_until=date.today() + timedelta(days=180),
                min_order_quantity=1, status='ACTIVE',
            )
            db.session.add(si)
            db.session.commit()
            old_id = si.id

            update_supply_info_quantity(supplier_tenant, drug, -30, '测试减少')
            db.session.commit()

            si = db.session.get(SupplyInfo, old_id)
            assert si.available_quantity == 70

    def test_decrease_below_zero(self, app, supplier_tenant, drug):
        with app.app_context():
            si = SupplyInfo(
                tenant_id=supplier_tenant, drug_id=drug,
                available_quantity=10, unit_price=25.5,
                valid_until=date.today() + timedelta(days=180),
                min_order_quantity=1, status='ACTIVE',
            )
            db.session.add(si)
            db.session.commit()

            result = update_supply_info_quantity(supplier_tenant, drug, -20, '测试超量减少')
            assert result is None

    def test_auto_activate_from_zero(self, app, supplier_tenant, drug):
        with app.app_context():
            si = SupplyInfo(
                tenant_id=supplier_tenant, drug_id=drug,
                available_quantity=0, unit_price=25.5,
                valid_until=date.today() + timedelta(days=180),
                min_order_quantity=1, status='INACTIVE',
            )
            db.session.add(si)
            db.session.commit()
            old_id = si.id

            update_supply_info_quantity(supplier_tenant, drug, +50, '测试恢复')
            db.session.commit()

            si = db.session.get(SupplyInfo, old_id)
            assert si.status == 'ACTIVE'

    def test_auto_deactivate_to_zero(self, app, supplier_tenant, drug):
        with app.app_context():
            si = SupplyInfo(
                tenant_id=supplier_tenant, drug_id=drug,
                available_quantity=50, unit_price=25.5,
                valid_until=date.today() + timedelta(days=180),
                min_order_quantity=1, status='ACTIVE',
            )
            db.session.add(si)
            db.session.commit()
            old_id = si.id

            update_supply_info_quantity(supplier_tenant, drug, -50, '测试耗尽')
            db.session.commit()

            si = db.session.get(SupplyInfo, old_id)
            assert si.status == 'INACTIVE'

    def test_supply_not_found(self, app):
        with app.app_context():
            result = update_supply_info_quantity(99999, 99999, +10, supply_info_id=99999)
            assert result is None


# ============================================================================
# Group 6: 权限校验（20）
# ============================================================================

class TestSupplyPermissions:

    def test_non_supplier_cannot_create(self, client, login_pharmacy):
        headers = {'Authorization': f'Bearer {login_pharmacy}', 'Content-Type': 'application/json'}
        resp = client.post('/api/supply/info', json={
            'drug_id': 1, 'available_quantity': 100,
            'unit_price': 25.5, 'valid_until': (date.today() + timedelta(days=180)).isoformat(),
        }, headers=headers)
        assert resp.status_code == 403

    def test_logistics_cannot_view(self, client, app):
        with app.app_context():
            t = Tenant(
                name='测试物流2', type='LOGISTICS',
                unified_social_credit_code='91310000LGTEST02',
                legal_representative='法人', contact_person='联系人',
                contact_phone='13800000020', contact_email='lg2@test.com',
                address='上海市浦东新区物流路20号', business_scope='物流运输',
            )
            db.session.add(t)
            db.session.commit()
            u = User(username='lg_user2', email='lg_user2@test.com', role='logistics', tenant_id=t.id)
            u.set_password('Test123456')
            db.session.add(u)
            db.session.commit()

        resp = client.post('/api/auth/login', json={'username': 'lg_user2', 'password': 'Test123456'})
        if resp.status_code != 200:
            pytest.skip('logistics login failed')
        token = resp.get_json()['access_token']

        headers = {'Authorization': f'Bearer {token}'}
        resp = client.get('/api/supply/info', headers=headers)
        assert resp.status_code == 403


# ============================================================================
# Group 7: _get_available_inventory_quantity（21-22）
# ============================================================================

class TestGetAvailableInventoryQuantity:

    def test_returns_total_quantity(self, app, supplier_tenant, drug):
        with app.app_context():
            inv1 = InventoryItem(
                tenant_id=supplier_tenant, drug_id=drug,
                batch_number='BATCH-A',
                production_date=date.today() - timedelta(days=30),
                expiry_date=date.today() + timedelta(days=365),
                quantity=100, unit_price=20.0,
            )
            inv2 = InventoryItem(
                tenant_id=supplier_tenant, drug_id=drug,
                batch_number='BATCH-B',
                production_date=date.today() - timedelta(days=60),
                expiry_date=date.today() + timedelta(days=300),
                quantity=200, unit_price=18.0,
            )
            db.session.add_all([inv1, inv2])
            db.session.commit()

            total = _get_available_inventory_quantity(supplier_tenant, drug)
            assert total == 300

    def test_returns_zero_for_no_inventory(self, app, supplier_tenant, drug):
        with app.app_context():
            total = _get_available_inventory_quantity(supplier_tenant, drug)
            assert total == 0


# ============================================================================
# Group 8: SupplyService validation helpers（23-26）
# ============================================================================

class TestSupplyServiceValidation:

    def test_validate_create_payload_success(self, app, supplier_tenant, drug):
        with app.app_context():
            inv = InventoryItem(
                tenant_id=supplier_tenant, drug_id=drug,
                batch_number='SVC-CREATE',
                production_date=date.today() - timedelta(days=30),
                expiry_date=date.today() + timedelta(days=365),
                quantity=120, unit_price=20.0,
            )
            db.session.add(inv)
            db.session.commit()

            payload, error = SupplyService.validate_create_payload({
                'drug_id': drug,
                'available_quantity': '80',
                'unit_price': '22.5',
                'valid_until': (date.today() + timedelta(days=90)).isoformat(),
                'min_order_quantity': '2',
                'description': '服务层校验',
            }, supplier_tenant)

            assert error is None
            assert payload['available_quantity'] == 80
            assert payload['min_order_quantity'] == 2
            assert payload['description'] == '服务层校验'

    def test_validate_create_payload_rejects_stock_overflow(self, app, supplier_tenant, drug):
        with app.app_context():
            inv = InventoryItem(
                tenant_id=supplier_tenant, drug_id=drug,
                batch_number='SVC-STOCK',
                production_date=date.today() - timedelta(days=30),
                expiry_date=date.today() + timedelta(days=365),
                quantity=20, unit_price=20.0,
            )
            db.session.add(inv)
            db.session.commit()

            payload, error = SupplyService.validate_create_payload({
                'drug_id': drug,
                'available_quantity': 30,
                'unit_price': 22.5,
                'valid_until': (date.today() + timedelta(days=90)).isoformat(),
            }, supplier_tenant)

            assert payload is None
            body, status_code = error
            assert status_code == 400
            assert body['available_stock'] == 20

    def test_validate_update_payload_rejects_invalid_number(self, app, supplier_tenant, drug):
        with app.app_context():
            payload, error = SupplyService.validate_update_payload(
                {'unit_price': 'bad-price'},
                supplier_tenant,
                drug,
            )

            assert payload is None
            body, status_code = error
            assert status_code == 400
            assert body['msg'] == '数据格式错误'

    def test_pending_order_state(self, app, supplier_tenant, pharmacy_tenant, pharmacy_user, drug):
        with app.app_context():
            si = SupplyInfo(
                tenant_id=supplier_tenant, drug_id=drug,
                available_quantity=100, unit_price=25.5,
                valid_until=date.today() + timedelta(days=180),
                min_order_quantity=1, status='ACTIVE',
            )
            db.session.add(si)
            db.session.commit()
            order = Order(
                buyer_tenant_id=pharmacy_tenant,
                supplier_tenant_id=supplier_tenant,
                status='PENDING',
                created_by=pharmacy_user,
                supply_info_id=si.id,
            )
            db.session.add(order)
            db.session.commit()

            state = SupplyService.get_pending_order_state(si.id)
            assert state == {'pending_orders_count': 1, 'has_pending_orders': True}

    def test_validate_pending_update_allows_description_only(self, app):
        with app.app_context():
            payload, error = SupplyService.validate_pending_update_payload(
                {'description': '仅更新备注'},
                pending_orders=2,
            )

            assert error is None
            assert payload == {'description': '仅更新备注'}

    def test_validate_pending_update_rejects_core_field_first(self, app):
        with app.app_context():
            payload, error = SupplyService.validate_pending_update_payload(
                {'unit_price': 40.0, 'description': '试图同时改价格'},
                pending_orders=2,
            )

            assert payload is None
            body, status_code = error
            assert status_code == 400
            assert '不能修改unit_price字段' in body['msg']
            assert body['pending_orders_count'] == 2
