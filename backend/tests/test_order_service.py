"""
OrderService 单元测试（27 tests）
覆盖：OrderStatusTransition、订单创建/确认/取消/发货/收货、库存同步、权限校验
"""
import pytest
from datetime import datetime, date, timedelta

from extensions import db
from models import User, Tenant, Drug, SupplyInfo, Order, OrderItem, InventoryItem, InventoryTransaction
from order_utils import (
    OrderStatus, OrderStatusTransition, validate_order_status_change, restore_supply_quantity,
)
from order_inventory_helpers import sync_inventory_for_receipt, deduct_inventory_for_shipment


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def pharmacy_tenant(app):
    with app.app_context():
        t = Tenant(
            name='测试药店', type='PHARMACY',
            unified_social_credit_code='91310000PHTEST01',
            legal_representative='法人', contact_person='联系人',
            contact_phone='13800000001', contact_email='ph@test.com',
            address='上海市徐汇区药店路1号', business_scope='药品零售',
        )
        db.session.add(t)
        db.session.commit()
        tid = t.id
    return tid


@pytest.fixture
def supplier_tenant(app):
    with app.app_context():
        t = Tenant(
            name='测试供应商', type='SUPPLIER',
            unified_social_credit_code='91310000SUTEST01',
            legal_representative='法人', contact_person='联系人',
            contact_phone='13800000002', contact_email='su@test.com',
            address='上海市静安区供应商路2号', business_scope='药品批发',
        )
        db.session.add(t)
        db.session.commit()
        tid = t.id
    return tid


@pytest.fixture
def drug(app):
    with app.app_context():
        d = Drug(
            generic_name='阿司匹林片', brand_name='拜阿司匹林',
            approval_number='H10000001', dosage_form='片剂',
            specification='100mg*30片', manufacturer='拜耳医药',
            category='西药', prescription_type='OTC',
        )
        db.session.add(d)
        db.session.commit()
        did = d.id
    return did


@pytest.fixture
def pharmacy_user(app, pharmacy_tenant):
    tid = pharmacy_tenant
    with app.app_context():
        u = User(username='ph_user', email='ph_user@test.com', role='pharmacy', tenant_id=tid)
        u.set_password('Test123456')
        db.session.add(u)
        db.session.commit()
        uid = u.id
    return uid


@pytest.fixture
def supplier_user(app, supplier_tenant):
    tid = supplier_tenant
    with app.app_context():
        u = User(username='su_user', email='su_user@test.com', role='supplier', tenant_id=tid)
        u.set_password('Test123456')
        db.session.add(u)
        db.session.commit()
        uid = u.id
    return uid


@pytest.fixture
def login_pharmacy(client, pharmacy_user):
    resp = client.post('/api/auth/login', json={'username': 'ph_user', 'password': 'Test123456'})
    if resp.status_code != 200:
        pytest.skip('pharmacy login failed')
    return resp.get_json()['access_token']


@pytest.fixture
def login_supplier(client, supplier_user):
    resp = client.post('/api/auth/login', json={'username': 'su_user', 'password': 'Test123456'})
    if resp.status_code != 200:
        pytest.skip('supplier login failed')
    return resp.get_json()['access_token']


# ============================================================================
# Group 1: OrderStatusTransition 常量 & 方法（1-5）
# ============================================================================

class TestOrderStatusTransition:

    def test_pending_can_confirm(self):
        assert OrderStatusTransition.can_transition(OrderStatus.PENDING, OrderStatus.CONFIRMED) is True

    def test_pending_can_cancel_by_pharmacy(self):
        assert OrderStatusTransition.can_transition(OrderStatus.PENDING, OrderStatus.CANCELLED_BY_PHARMACY) is True

    def test_confirmed_can_ship(self):
        assert OrderStatusTransition.can_transition(OrderStatus.CONFIRMED, OrderStatus.SHIPPED) is True

    def test_completed_is_terminal(self):
        assert OrderStatusTransition.is_terminal_status(OrderStatus.COMPLETED) is True

    def test_cancelled_by_pharmacy_is_terminal(self):
        assert OrderStatusTransition.is_terminal_status(OrderStatus.CANCELLED_BY_PHARMACY) is True


# ============================================================================
# Group 2: validate_order_status_change（6-8）
# ============================================================================

class TestValidateOrderStatusChange:

    def test_none_order(self):
        ok, msg = validate_order_status_change(None, OrderStatus.CONFIRMED)
        assert ok is False
        assert '不存在' in msg

    def test_no_change(self, app, pharmacy_tenant, pharmacy_user):
        with app.app_context():
            order = Order(
                buyer_tenant_id=pharmacy_tenant,
                supplier_tenant_id=pharmacy_tenant,
                status=OrderStatus.PENDING,
                created_by=pharmacy_user,
            )
            ok, msg = validate_order_status_change(order, OrderStatus.PENDING)
            assert ok is False
            assert '未发生变化' in msg

    def test_valid_transition(self, app, pharmacy_tenant, pharmacy_user):
        with app.app_context():
            order = Order(
                buyer_tenant_id=pharmacy_tenant,
                supplier_tenant_id=pharmacy_tenant,
                status=OrderStatus.PENDING,
                created_by=pharmacy_user,
            )
            ok, msg = validate_order_status_change(order, OrderStatus.CONFIRMED)
            assert ok is True
            assert msg == ''


# ============================================================================
# Group 3: 创建订单 API（9-13）
# ============================================================================

class TestCreateOrder:

    def _make_supply(self, app_ctx, supplier_tenant, drug, qty=100, price=25.5, moq=10):
        with app_ctx:
            si = SupplyInfo(
                tenant_id=supplier_tenant, drug_id=drug,
                available_quantity=qty, unit_price=price,
                valid_until=date.today() + timedelta(days=180),
                min_order_quantity=moq, status='ACTIVE',
            )
            db.session.add(si)
            db.session.commit()
            return si.id

    def test_create_order_success(self, client, login_pharmacy, supplier_tenant, drug):
        sid = self._make_supply(client.application.app_context(), supplier_tenant, drug)
        headers = {'Authorization': f'Bearer {login_pharmacy}', 'Content-Type': 'application/json'}
        resp = client.post('/api/orders', json={
            'supply_info_id': sid, 'quantity': 10,
        }, headers=headers)
        assert resp.status_code == 201, resp.data
        data = resp.get_json()
        assert data['data']['status'] == 'PENDING'

    def test_create_order_exceeds_available(self, client, login_pharmacy, supplier_tenant, drug):
        sid = self._make_supply(client.application.app_context(), supplier_tenant, drug, qty=5)
        headers = {'Authorization': f'Bearer {login_pharmacy}', 'Content-Type': 'application/json'}
        resp = client.post('/api/orders', json={
            'supply_info_id': sid, 'quantity': 10,
        }, headers=headers)
        assert resp.status_code == 400
        assert '库存不足' in resp.get_json()['msg']

    def test_create_order_below_moq(self, client, login_pharmacy, supplier_tenant, drug):
        sid = self._make_supply(client.application.app_context(), supplier_tenant, drug, moq=20)
        headers = {'Authorization': f'Bearer {login_pharmacy}', 'Content-Type': 'application/json'}
        resp = client.post('/api/orders', json={
            'supply_info_id': sid, 'quantity': 5,
        }, headers=headers)
        assert resp.status_code == 400
        assert '最小起订量' in resp.get_json()['msg']

    def test_create_order_expired_supply(self, client, login_pharmacy, supplier_tenant, drug):
        with client.application.app_context():
            si = SupplyInfo(
                tenant_id=supplier_tenant, drug_id=drug,
                available_quantity=100, unit_price=25.5,
                valid_until=date.today() - timedelta(days=1),
                min_order_quantity=1, status='ACTIVE',
            )
            db.session.add(si)
            db.session.commit()
            sid = si.id
        headers = {'Authorization': f'Bearer {login_pharmacy}', 'Content-Type': 'application/json'}
        resp = client.post('/api/orders', json={
            'supply_info_id': sid, 'quantity': 10,
        }, headers=headers)
        assert resp.status_code == 400
        assert '过期' in resp.get_json()['msg']

    def test_create_order_self_tenant(self, client, login_pharmacy, drug):
        with client.application.app_context():
            t = db.session.query(Tenant).filter_by(unified_social_credit_code='91310000PHTEST01').first()
            si = SupplyInfo(
                tenant_id=t.id, drug_id=drug,
                available_quantity=100, unit_price=25.5,
                valid_until=date.today() + timedelta(days=180),
                min_order_quantity=1, status='ACTIVE',
            )
            db.session.add(si)
            db.session.commit()
            sid = si.id
        headers = {'Authorization': f'Bearer {login_pharmacy}', 'Content-Type': 'application/json'}
        resp = client.post('/api/orders', json={
            'supply_info_id': sid, 'quantity': 10,
        }, headers=headers)
        assert resp.status_code == 400
        assert '自己的企业' in resp.get_json()['msg']


# ============================================================================
# Group 4: 确认 / 取消 / 发货 / 收货（14-20）
# ============================================================================

class TestOrderConfirmCancelShipReceive:

    def test_confirm_accept(self, client, login_supplier, app, pharmacy_tenant, supplier_tenant, pharmacy_user, drug):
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
                status=OrderStatus.PENDING,
                created_by=pharmacy_user,
                supply_info_id=si.id,
            )
            db.session.add(order)
            db.session.flush()
            item = OrderItem(order_id=order.id, drug_id=drug, unit_price=25.5, quantity=10)
            db.session.add(item)
            db.session.commit()
            oid = order.id

        headers = {'Authorization': f'Bearer {login_supplier}', 'Content-Type': 'application/json'}
        resp = client.post(f'/api/orders/{oid}/confirm', json={'action': 'accept'}, headers=headers)
        assert resp.status_code == 200, resp.data
        with app.app_context():
            assert db.session.get(Order, oid).status == OrderStatus.CONFIRMED

    def test_confirm_reject(self, client, login_supplier, app, pharmacy_tenant, supplier_tenant, pharmacy_user, drug):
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
                status=OrderStatus.PENDING,
                created_by=pharmacy_user,
                supply_info_id=si.id,
            )
            db.session.add(order)
            db.session.flush()
            item = OrderItem(order_id=order.id, drug_id=drug, unit_price=25.5, quantity=10)
            db.session.add(item)
            db.session.commit()
            oid = order.id

        headers = {'Authorization': f'Bearer {login_supplier}', 'Content-Type': 'application/json'}
        resp = client.post(f'/api/orders/{oid}/confirm', json={'action': 'reject', 'reason': '库存不足'}, headers=headers)
        assert resp.status_code == 200, resp.data
        with app.app_context():
            o = db.session.get(Order, oid)
            assert o.status == OrderStatus.CANCELLED_BY_SUPPLIER

    def test_reject_without_reason(self, client, login_supplier, app, pharmacy_tenant, supplier_tenant, pharmacy_user):
        with app.app_context():
            order = Order(
                buyer_tenant_id=pharmacy_tenant,
                supplier_tenant_id=supplier_tenant,
                status=OrderStatus.PENDING,
                created_by=pharmacy_user,
            )
            db.session.add(order)
            db.session.commit()
            oid = order.id

        headers = {'Authorization': f'Bearer {login_supplier}', 'Content-Type': 'application/json'}
        resp = client.post(f'/api/orders/{oid}/confirm', json={'action': 'reject'}, headers=headers)
        assert resp.status_code == 400
        assert '原因' in resp.get_json()['msg']

    def test_pharmacy_cancel_pending(self, client, login_pharmacy, app, pharmacy_tenant, supplier_tenant, pharmacy_user):
        with app.app_context():
            order = Order(
                buyer_tenant_id=pharmacy_tenant,
                supplier_tenant_id=supplier_tenant,
                status=OrderStatus.PENDING,
                created_by=pharmacy_user,
            )
            db.session.add(order)
            db.session.commit()
            oid = order.id

        headers = {'Authorization': f'Bearer {login_pharmacy}', 'Content-Type': 'application/json'}
        resp = client.post(f'/api/orders/{oid}/cancel', json={'reason': '不需要了'}, headers=headers)
        assert resp.status_code == 200, resp.data
        with app.app_context():
            assert db.session.get(Order, oid).status == OrderStatus.CANCELLED_BY_PHARMACY

    def test_cancel_confirmed_fails(self, client, login_pharmacy, app, pharmacy_tenant, supplier_tenant, pharmacy_user):
        with app.app_context():
            order = Order(
                buyer_tenant_id=pharmacy_tenant,
                supplier_tenant_id=supplier_tenant,
                status=OrderStatus.CONFIRMED,
                created_by=pharmacy_user,
            )
            db.session.add(order)
            db.session.commit()
            oid = order.id

        headers = {'Authorization': f'Bearer {login_pharmacy}', 'Content-Type': 'application/json'}
        resp = client.post(f'/api/orders/{oid}/cancel', json={}, headers=headers)
        assert resp.status_code == 400

    def test_ship_order(self, client, login_supplier, app, pharmacy_tenant, supplier_tenant, pharmacy_user, drug):
        with app.app_context():
            inv = InventoryItem(
                tenant_id=supplier_tenant, drug_id=drug,
                batch_number='SHIP-BATCH',
                production_date=date.today() - timedelta(days=30),
                expiry_date=date.today() + timedelta(days=365),
                quantity=200, unit_price=25.0,
            )
            db.session.add(inv)
            db.session.commit()
            order = Order(
                buyer_tenant_id=pharmacy_tenant,
                supplier_tenant_id=supplier_tenant,
                status=OrderStatus.CONFIRMED,
                created_by=pharmacy_user,
            )
            db.session.add(order)
            db.session.flush()
            item = OrderItem(order_id=order.id, drug_id=drug, unit_price=25.0, quantity=10)
            db.session.add(item)
            db.session.commit()
            oid = order.id

        headers = {'Authorization': f'Bearer {login_supplier}', 'Content-Type': 'application/json'}
        resp = client.post(f'/api/orders/{oid}/ship', json={'tracking_number': 'SHIP001'}, headers=headers)
        assert resp.status_code == 200, resp.data
        with app.app_context():
            assert db.session.get(Order, oid).status == OrderStatus.SHIPPED

    def test_receive_order(self, client, login_pharmacy, app, pharmacy_tenant, supplier_tenant, pharmacy_user, drug):
        with app.app_context():
            order = Order(
                buyer_tenant_id=pharmacy_tenant,
                supplier_tenant_id=supplier_tenant,
                status=OrderStatus.DELIVERED,
                created_by=pharmacy_user,
                delivered_at=datetime.utcnow(),
            )
            db.session.add(order)
            db.session.flush()
            item = OrderItem(order_id=order.id, drug_id=drug, unit_price=25.5, quantity=50)
            db.session.add(item)
            db.session.commit()
            oid = order.id

        headers = {'Authorization': f'Bearer {login_pharmacy}', 'Content-Type': 'application/json'}
        resp = client.post(f'/api/orders/{oid}/receive', json={}, headers=headers)
        assert resp.status_code == 200, resp.data
        with app.app_context():
            assert db.session.get(Order, oid).status == OrderStatus.COMPLETED


# ============================================================================
# Group 5: sync_inventory_for_receipt（21-22）
# ============================================================================

class TestSyncInventoryForReceipt:

    def test_new_inventory_created(self, app, pharmacy_tenant, supplier_tenant, pharmacy_user, drug):
        with app.app_context():
            order = Order(
                buyer_tenant_id=pharmacy_tenant,
                supplier_tenant_id=supplier_tenant,
                status=OrderStatus.DELIVERED,
                created_by=pharmacy_user,
                delivered_at=datetime.utcnow(),
            )
            db.session.add(order)
            db.session.flush()
            item = OrderItem(order_id=order.id, drug_id=drug, unit_price=25.5, quantity=50)
            db.session.add(item)
            db.session.commit()

            sync_inventory_for_receipt(order, db.session.get(User, pharmacy_user))
            db.session.commit()

            inv = db.session.query(InventoryItem).filter_by(
                tenant_id=pharmacy_tenant, drug_id=drug,
            ).first()
            assert inv is not None
            assert inv.quantity == 50

    def test_existing_inventory_merged(self, app, pharmacy_tenant, supplier_tenant, pharmacy_user, drug):
        with app.app_context():
            inv = InventoryItem(
                tenant_id=pharmacy_tenant, drug_id=drug,
                batch_number='BATCH-MERGE',
                production_date=date.today() - timedelta(days=30),
                expiry_date=date.today() + timedelta(days=365),
                quantity=100, unit_price=20.0,
            )
            db.session.add(inv)
            db.session.commit()

            order = Order(
                buyer_tenant_id=pharmacy_tenant,
                supplier_tenant_id=supplier_tenant,
                status=OrderStatus.DELIVERED,
                created_by=pharmacy_user,
                delivered_at=datetime.utcnow(),
            )
            db.session.add(order)
            db.session.flush()
            item = OrderItem(order_id=order.id, drug_id=drug, unit_price=30.0, quantity=50, batch_number='BATCH-MERGE')
            db.session.add(item)
            db.session.commit()

            sync_inventory_for_receipt(order, db.session.get(User, pharmacy_user))
            db.session.commit()

            inv = db.session.query(InventoryItem).filter_by(
                tenant_id=pharmacy_tenant, drug_id=drug, batch_number='BATCH-MERGE',
            ).first()
            assert inv.quantity == 150
            assert round(inv.unit_price, 2) == 23.33


# ============================================================================
# Group 6: deduct_inventory_for_shipment（23-24）
# ============================================================================

class TestDeductInventoryForShipment:

    def test_deduct_success(self, app, pharmacy_tenant, supplier_tenant, pharmacy_user, supplier_user, drug):
        with app.app_context():
            inv = InventoryItem(
                tenant_id=supplier_tenant, drug_id=drug,
                batch_number='BATCH-OUT',
                production_date=date.today() - timedelta(days=30),
                expiry_date=date.today() + timedelta(days=365),
                quantity=200, unit_price=25.0,
            )
            db.session.add(inv)
            db.session.commit()

            order = Order(
                buyer_tenant_id=pharmacy_tenant,
                supplier_tenant_id=supplier_tenant,
                status=OrderStatus.CONFIRMED,
                created_by=pharmacy_user,
            )
            db.session.add(order)
            db.session.flush()
            item = OrderItem(order_id=order.id, drug_id=drug, unit_price=25.0, quantity=50)
            db.session.add(item)
            db.session.commit()

            deduct_inventory_for_shipment(order, db.session.get(User, supplier_user))
            db.session.commit()

            inv = db.session.query(InventoryItem).filter_by(tenant_id=supplier_tenant, drug_id=drug).first()
            assert inv.quantity == 150

    def test_insufficient_inventory(self, app, pharmacy_tenant, supplier_tenant, pharmacy_user, supplier_user, drug):
        with app.app_context():
            inv = InventoryItem(
                tenant_id=supplier_tenant, drug_id=drug,
                batch_number='BATCH-LOW',
                production_date=date.today() - timedelta(days=30),
                expiry_date=date.today() + timedelta(days=365),
                quantity=10, unit_price=25.0,
            )
            db.session.add(inv)
            db.session.commit()

            order = Order(
                buyer_tenant_id=pharmacy_tenant,
                supplier_tenant_id=supplier_tenant,
                status=OrderStatus.CONFIRMED,
                created_by=pharmacy_user,
            )
            db.session.add(order)
            db.session.flush()
            item = OrderItem(order_id=order.id, drug_id=drug, unit_price=25.0, quantity=50)
            db.session.add(item)
            db.session.commit()

            with pytest.raises(ValueError, match='库存不足'):
                deduct_inventory_for_shipment(order, db.session.get(User, supplier_user))


# ============================================================================
# Group 7: restore_supply_quantity（25）
# ============================================================================

class TestRestoreSupplyQuantity:

    def test_restore_on_cancel(self, app, supplier_tenant, pharmacy_tenant, pharmacy_user, drug):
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
                status=OrderStatus.PENDING,
                created_by=pharmacy_user,
                supply_info_id=si.id,
            )
            db.session.add(order)
            db.session.flush()
            item = OrderItem(order_id=order.id, drug_id=drug, unit_price=25.5, quantity=30)
            db.session.add(item)
            db.session.commit()

            si.available_quantity = 70
            db.session.commit()

            restore_supply_quantity(order)
            db.session.commit()

            si = db.session.get(SupplyInfo, si.id)
            assert si.available_quantity == 100


# ============================================================================
# Group 8: 订单列表 & 统计（26-27）
# ============================================================================

class TestOrderListAndStats:

    def test_get_orders_list_pharmacy(self, client, login_pharmacy, app, pharmacy_tenant, supplier_tenant, pharmacy_user):
        with app.app_context():
            order = Order(
                buyer_tenant_id=pharmacy_tenant,
                supplier_tenant_id=supplier_tenant,
                status=OrderStatus.PENDING,
                created_by=pharmacy_user,
            )
            db.session.add(order)
            db.session.commit()

        headers = {'Authorization': f'Bearer {login_pharmacy}', 'Content-Type': 'application/json'}
        resp = client.get('/api/orders', headers=headers)
        assert resp.status_code == 200, resp.data
        data = resp.get_json()
        assert 'items' in data['data']

    def test_get_order_stats(self, client, login_pharmacy, app, pharmacy_tenant, supplier_tenant, pharmacy_user):
        with app.app_context():
            order = Order(
                buyer_tenant_id=pharmacy_tenant,
                supplier_tenant_id=supplier_tenant,
                status=OrderStatus.PENDING,
                created_by=pharmacy_user,
            )
            db.session.add(order)
            db.session.commit()

        headers = {'Authorization': f'Bearer {login_pharmacy}', 'Content-Type': 'application/json'}
        resp = client.get('/api/orders/stats', headers=headers)
        assert resp.status_code == 200, resp.data
        stats = resp.get_json()['data']
        assert 'total' in stats
        assert stats['total'] >= 1
