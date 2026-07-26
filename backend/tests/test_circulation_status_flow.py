"""
流通监管状态流转测试
测试药品流通状态 SHIPPED → IN_TRANSIT → DELIVERED 的正确性，
以及 DELIVERED 不可逆、权限校验、订单状态同步等场景。
"""
import pytest
import json
from datetime import datetime

from extensions import db
from models import User, Tenant, Order, OrderItem, Drug, CirculationRecord


class TestCirculationStatusFlow:
    """流通状态流转测试类"""

    # ---------- helpers ----------

    @staticmethod
    def _ensure_tenants():
        """确保测试用租户存在，返回 (pharmacy_tenant, supplier_tenant)"""
        pharmacy = Tenant.query.filter_by(unified_social_credit_code='91310000PHARMTEST01').first()
        if not pharmacy:
            pharmacy = Tenant(
                name='测试药店',
                type='PHARMACY',
                unified_social_credit_code='91310000PHARMTEST01',
                legal_representative='药店法人',
                contact_person='药店联系人',
                contact_phone='13800000002',
                contact_email='pharmacy_test@test.com',
                address='上海市徐汇区药店路2号',
                business_scope='药品零售',
            )
            db.session.add(pharmacy)

        supplier = Tenant.query.filter_by(unified_social_credit_code='91310000SUPPTEST01').first()
        if not supplier:
            supplier = Tenant(
                name='测试供应商',
                type='SUPPLIER',
                unified_social_credit_code='91310000SUPPTEST01',
                legal_representative='供应商法人',
                contact_person='供应商联系人',
                contact_phone='13800000003',
                contact_email='supplier_test@test.com',
                address='上海市静安区供应商路3号',
                business_scope='药品批发',
            )
            db.session.add(supplier)

        db.session.flush()
        return pharmacy, supplier

    @staticmethod
    def _ensure_logistics_user():
        if User.query.filter_by(username='logistics_test').first():
            return User.query.filter_by(username='logistics_test').first()
        tenant = Tenant.query.filter_by(unified_social_credit_code='91310000LOGTEST01').first()
        if not tenant:
            tenant = Tenant(
                name='测试物流',
                type='LOGISTICS',
                unified_social_credit_code='91310000LOGTEST01',
                legal_representative='物流法人',
                contact_person='物流联系人',
                contact_phone='13800000001',
                contact_email='logistics_test@test.com',
                address='上海市浦东新区物流路1号',
                business_scope='物流运输',
            )
            db.session.add(tenant)
            db.session.flush()

        user = User(
            username='logistics_test',
            email='logistics_test@test.com',
            role='logistics',
            tenant_id=tenant.id,
        )
        user.set_password('Logistics123')
        db.session.add(user)
        db.session.flush()
        return user

    @staticmethod
    def _ensure_pharmacy_user():
        if User.query.filter_by(username='pharmacy_test').first():
            return User.query.filter_by(username='pharmacy_test').first()
        pharmacy, _ = TestCirculationStatusFlow._ensure_tenants()
        user = User(
            username='pharmacy_test',
            email='pharmacy_test_user@test.com',
            role='pharmacy',
            tenant_id=pharmacy.id,
        )
        user.set_password('Pharmacy123')
        db.session.add(user)
        db.session.flush()
        return user

    @staticmethod
    def _create_order(logistics_user, status='CONFIRMED', tracking_number='TRACK001'):
        pharmacy, supplier = TestCirculationStatusFlow._ensure_tenants()
        order = Order(
            buyer_tenant_id=pharmacy.id,
            supplier_tenant_id=supplier.id,
            status=status,
            tracking_number=tracking_number,
            created_by=logistics_user.id,
        )
        db.session.add(order)
        db.session.flush()
        return order

    @staticmethod
    def _build_report_payload(tracking_number, transport_status, latitude=31.23, longitude=121.47):
        return {
            'tracking_number': tracking_number,
            'transport_status': transport_status,
            'timestamp': '2025-01-01T12:00:00',
            'current_location': '测试位置',
            'latitude': latitude,
            'longitude': longitude,
        }

    # ---------- fixtures ----------

    @pytest.fixture
    def logistics_token(self, client):
        """创建物流用户并登录，返回 token"""
        with client.application.app_context():
            TestCirculationStatusFlow._ensure_tenants()
            TestCirculationStatusFlow._ensure_logistics_user()
            db.session.commit()

        resp = client.post('/api/auth/login', json={
            'username': 'logistics_test',
            'password': 'Logistics123',
        })
        if resp.status_code != 200:
            pytest.skip(f'物流用户登录失败: {resp.status_code} {resp.data}')
        return resp.get_json()['access_token']

    @pytest.fixture
    def pharmacy_token(self, client):
        """创建药店用户并登录，返回 token"""
        with client.application.app_context():
            TestCirculationStatusFlow._ensure_tenants()
            TestCirculationStatusFlow._ensure_pharmacy_user()
            db.session.commit()

        resp = client.post('/api/auth/login', json={
            'username': 'pharmacy_test',
            'password': 'Pharmacy123',
        })
        if resp.status_code != 200:
            pytest.skip(f'药店用户登录失败: {resp.status_code} {resp.data}')
        return resp.get_json()['access_token']

    @pytest.fixture
    def auth_headers(self, logistics_token):
        return {'Authorization': f'Bearer {logistics_token}', 'Content-Type': 'application/json'}

    # ---- 正常流转 ----

    def test_normal_flow_shipped_first(self, client, auth_headers):
        """首次上报 SHIPPED 应成功"""
        payload = self._build_report_payload('TRACK_NORMAL', 'SHIPPED')
        with client.application.app_context():
            logistics_user = User.query.filter_by(username='logistics_test').first()
            self._create_order(logistics_user, status='CONFIRMED', tracking_number='TRACK_NORMAL')
            db.session.commit()

        resp = client.post('/api/circulation/report', json=payload, headers=auth_headers)
        assert resp.status_code == 200, f'意外响应: {resp.status_code} {resp.data}'
        data = resp.get_json()
        assert data['msg'] == '状态更新成功'

    def test_normal_flow_in_transit(self, client, auth_headers):
        """SHIPPED → IN_TRANSIT 应成功"""
        tracking = 'TRACK_TRANSIT'
        with client.application.app_context():
            logistics_user = User.query.filter_by(username='logistics_test').first()
            order = self._create_order(logistics_user, status='SHIPPED', tracking_number=tracking)
            ship_record = CirculationRecord(
                tracking_number=tracking,
                order_id=order.id,
                transport_status='SHIPPED',
                reported_by=logistics_user.id,
                timestamp=datetime(2025, 1, 1, 10, 0, 0),
            )
            db.session.add(ship_record)
            db.session.commit()

        payload = self._build_report_payload(tracking, 'IN_TRANSIT')
        resp = client.post('/api/circulation/report', json=payload, headers=auth_headers)
        assert resp.status_code == 200, f'意外响应: {resp.status_code} {resp.data}'

    def test_normal_flow_delivered(self, client, auth_headers):
        """IN_TRANSIT → DELIVERED 应成功"""
        tracking = 'TRACK_DELIVERED'
        with client.application.app_context():
            logistics_user = User.query.filter_by(username='logistics_test').first()
            order = self._create_order(logistics_user, status='IN_TRANSIT', tracking_number=tracking)
            record = CirculationRecord(
                tracking_number=tracking,
                order_id=order.id,
                transport_status='IN_TRANSIT',
                reported_by=logistics_user.id,
                timestamp=datetime(2025, 1, 1, 12, 0, 0),
            )
            db.session.add(record)
            db.session.commit()

        payload = self._build_report_payload(tracking, 'DELIVERED')
        resp = client.post('/api/circulation/report', json=payload, headers=auth_headers)
        assert resp.status_code == 200, f'意外响应: {resp.status_code} {resp.data}'

    # ---- 非法流转 ----

    def test_illegal_first_non_shipped_in_transit(self, client, auth_headers):
        """无记录时首次上报 IN_TRANSIT 应失败"""
        tracking = 'TRACK_ILLEGAL_1'
        with client.application.app_context():
            logistics_user = User.query.filter_by(username='logistics_test').first()
            self._create_order(logistics_user, status='CONFIRMED', tracking_number=tracking)
            db.session.commit()

        payload = self._build_report_payload(tracking, 'IN_TRANSIT')
        resp = client.post('/api/circulation/report', json=payload, headers=auth_headers)
        assert resp.status_code == 400
        assert 'SHIPPED' in resp.get_json()['msg']

    def test_illegal_first_non_shipped_delivered(self, client, auth_headers):
        """无记录时首次上报 DELIVERED 应失败"""
        tracking = 'TRACK_ILLEGAL_2'
        with client.application.app_context():
            logistics_user = User.query.filter_by(username='logistics_test').first()
            self._create_order(logistics_user, status='CONFIRMED', tracking_number=tracking)
            db.session.commit()

        payload = self._build_report_payload(tracking, 'DELIVERED')
        resp = client.post('/api/circulation/report', json=payload, headers=auth_headers)
        assert resp.status_code == 400
        assert 'SHIPPED' in resp.get_json()['msg']

    def test_illegal_skip_shipped_to_delivered(self, client, auth_headers):
        """跳过 IN_TRANSIT：SHIPPED → DELIVERED 应失败"""
        tracking = 'TRACK_SKIP'
        with client.application.app_context():
            logistics_user = User.query.filter_by(username='logistics_test').first()
            order = self._create_order(logistics_user, status='SHIPPED', tracking_number=tracking)
            record = CirculationRecord(
                tracking_number=tracking,
                order_id=order.id,
                transport_status='SHIPPED',
                reported_by=logistics_user.id,
                timestamp=datetime(2025, 1, 1, 10, 0, 0),
            )
            db.session.add(record)
            db.session.commit()

        payload = self._build_report_payload(tracking, 'DELIVERED')
        resp = client.post('/api/circulation/report', json=payload, headers=auth_headers)
        assert resp.status_code == 400
        assert '非法' in resp.get_json()['msg']

    def test_illegal_reverse_delivered_to_in_transit(self, client, auth_headers):
        """逆向：DELIVERED → IN_TRANSIT 应失败"""
        tracking = 'TRACK_REVERSE_1'
        with client.application.app_context():
            logistics_user = User.query.filter_by(username='logistics_test').first()
            order = self._create_order(logistics_user, status='DELIVERED', tracking_number=tracking)
            record = CirculationRecord(
                tracking_number=tracking,
                order_id=order.id,
                transport_status='DELIVERED',
                reported_by=logistics_user.id,
                timestamp=datetime(2025, 1, 1, 14, 0, 0),
            )
            db.session.add(record)
            db.session.commit()

        payload = self._build_report_payload(tracking, 'IN_TRANSIT')
        resp = client.post('/api/circulation/report', json=payload, headers=auth_headers)
        assert resp.status_code == 400
        assert '不可逆' in resp.get_json()['msg']

    def test_illegal_reverse_in_transit_to_shipped(self, client, auth_headers):
        """逆向：IN_TRANSIT → SHIPPED 应失败"""
        tracking = 'TRACK_REVERSE_2'
        with client.application.app_context():
            logistics_user = User.query.filter_by(username='logistics_test').first()
            order = self._create_order(logistics_user, status='IN_TRANSIT', tracking_number=tracking)
            record = CirculationRecord(
                tracking_number=tracking,
                order_id=order.id,
                transport_status='IN_TRANSIT',
                reported_by=logistics_user.id,
                timestamp=datetime(2025, 1, 1, 12, 0, 0),
            )
            db.session.add(record)
            db.session.commit()

        payload = self._build_report_payload(tracking, 'SHIPPED')
        resp = client.post('/api/circulation/report', json=payload, headers=auth_headers)
        assert resp.status_code == 400
        assert '非法' in resp.get_json()['msg']

    def test_illegal_delivered_repeat(self, client, auth_headers):
        """DELIVERED → DELIVERED 重复上报应失败"""
        tracking = 'TRACK_REPEAT_DELIVERED'
        with client.application.app_context():
            logistics_user = User.query.filter_by(username='logistics_test').first()
            order = self._create_order(logistics_user, status='DELIVERED', tracking_number=tracking)
            record = CirculationRecord(
                tracking_number=tracking,
                order_id=order.id,
                transport_status='DELIVERED',
                reported_by=logistics_user.id,
                timestamp=datetime(2025, 1, 1, 14, 0, 0),
            )
            db.session.add(record)
            db.session.commit()

        payload = self._build_report_payload(tracking, 'DELIVERED')
        resp = client.post('/api/circulation/report', json=payload, headers=auth_headers)
        assert resp.status_code == 400
        assert '不可逆' in resp.get_json()['msg']

    # ---- IN_TRANSIT 重复上报（更新位置）应允许 ----

    def test_in_transit_repeat_report_allowed(self, client, auth_headers):
        """IN_TRANSIT → IN_TRANSIT 重复上报应成功（更新位置）"""
        tracking = 'TRACK_REPEAT_TRANSIT'
        with client.application.app_context():
            logistics_user = User.query.filter_by(username='logistics_test').first()
            order = self._create_order(logistics_user, status='IN_TRANSIT', tracking_number=tracking)
            record = CirculationRecord(
                tracking_number=tracking,
                order_id=order.id,
                transport_status='IN_TRANSIT',
                reported_by=logistics_user.id,
                timestamp=datetime(2025, 1, 1, 12, 0, 0),
            )
            db.session.add(record)
            db.session.commit()

        payload = self._build_report_payload(tracking, 'IN_TRANSIT', latitude=31.30, longitude=121.50)
        resp = client.post('/api/circulation/report', json=payload, headers=auth_headers)
        assert resp.status_code == 200, f'意外响应: {resp.status_code} {resp.data}'

    # ---- 权限校验 ----

    def test_permission_non_logistics(self, client, pharmacy_token):
        """非物流角色上报应返回 403"""
        tracking = 'TRACK_NO_PERM'
        payload = self._build_report_payload(tracking, 'SHIPPED')
        headers = {'Authorization': f'Bearer {pharmacy_token}', 'Content-Type': 'application/json'}

        with client.application.app_context():
            pharmacy_user = User.query.filter_by(username='pharmacy_test').first()
            if pharmacy_user:
                self._create_order(pharmacy_user, status='CONFIRMED', tracking_number=tracking)
                db.session.commit()

        resp = client.post('/api/circulation/report', json=payload, headers=headers)
        assert resp.status_code == 403

    def test_no_auth(self, client):
        """未登录上报应返回 401"""
        payload = self._build_report_payload('TRACK_NOAUTH', 'SHIPPED')
        resp = client.post('/api/circulation/report', json=payload)
        assert resp.status_code == 401

    # ---- 参数校验 ----

    def test_missing_gps(self, client, auth_headers):
        """缺少 GPS 坐标应返回 400"""
        tracking = 'TRACK_NOGPS'
        payload = self._build_report_payload(tracking, 'SHIPPED')
        del payload['latitude']
        del payload['longitude']

        resp = client.post('/api/circulation/report', json=payload, headers=auth_headers)
        assert resp.status_code == 400
        assert 'GPS' in resp.get_json()['msg']

    def test_invalid_tracking_number(self, client, auth_headers):
        """不存在的运单号应返回 404"""
        payload = self._build_report_payload('NONEXISTENT_TRACKING', 'SHIPPED')
        resp = client.post('/api/circulation/report', json=payload, headers=auth_headers)
        assert resp.status_code == 404

    # ---- 订单状态同步 ----

    def test_order_status_sync_confirmed_to_shipped(self, client, auth_headers):
        """order.status=CONFIRMED + 上报 SHIPPED → 订单变 SHIPPED"""
        tracking = 'TRACK_SYNC_OK'
        with client.application.app_context():
            logistics_user = User.query.filter_by(username='logistics_test').first()
            order = self._create_order(logistics_user, status='CONFIRMED', tracking_number=tracking)
            db.session.commit()
            order_id = order.id

        payload = self._build_report_payload(tracking, 'SHIPPED')
        resp = client.post('/api/circulation/report', json=payload, headers=auth_headers)
        assert resp.status_code == 200, f'意外响应: {resp.status_code} {resp.data}'

        with client.application.app_context():
            order = Order.query.get(order_id)
            assert order.status == 'SHIPPED'

    def test_order_status_sync_skip_when_wrong_precondition(self, client, auth_headers):
        """order.status=PENDING + 上报 SHIPPED → 记录创建成功但订单状态不变"""
        tracking = 'TRACK_SKIP_SYNC'
        with client.application.app_context():
            logistics_user = User.query.filter_by(username='logistics_test').first()
            order = self._create_order(logistics_user, status='PENDING', tracking_number=tracking)
            db.session.commit()
            order_id = order.id

        payload = self._build_report_payload(tracking, 'SHIPPED')
        resp = client.post('/api/circulation/report', json=payload, headers=auth_headers)
        # 流通记录创建成功（状态流转层面合法）
        assert resp.status_code == 200, f'意外响应: {resp.status_code} {resp.data}'

        with client.application.app_context():
            order = Order.query.get(order_id)
            # 订单因前置状态不匹配而不被同步
            assert order.status == 'PENDING'


class TestValidateTransitionUnit:
    """validate_transport_status_transition 纯函数测试（不依赖 Flask app）"""

    def _import_func(self):
        from circulation import validate_transport_status_transition
        return validate_transport_status_transition

    def test_none_to_shipped(self):
        fn = self._import_func()
        ok, msg = fn(None, 'SHIPPED')
        assert ok is True

    def test_none_to_in_transit(self):
        fn = self._import_func()
        ok, msg = fn(None, 'IN_TRANSIT')
        assert ok is False
        assert 'SHIPPED' in msg

    def test_none_to_delivered(self):
        fn = self._import_func()
        ok, msg = fn(None, 'DELIVERED')
        assert ok is False
        assert 'SHIPPED' in msg

    def test_shipped_to_in_transit(self):
        fn = self._import_func()
        ok, msg = fn('SHIPPED', 'IN_TRANSIT')
        assert ok is True

    def test_shipped_to_delivered_skip(self):
        fn = self._import_func()
        ok, msg = fn('SHIPPED', 'DELIVERED')
        assert ok is False

    def test_in_transit_to_delivered(self):
        fn = self._import_func()
        ok, msg = fn('IN_TRANSIT', 'DELIVERED')
        assert ok is True

    def test_in_transit_to_shipped_reverse(self):
        fn = self._import_func()
        ok, msg = fn('IN_TRANSIT', 'SHIPPED')
        assert ok is False

    def test_delivered_immutable(self):
        fn = self._import_func()
        for status in ('SHIPPED', 'IN_TRANSIT', 'DELIVERED'):
            ok, msg = fn('DELIVERED', status)
            assert ok is False, f'DELIVERED → {status} 不应被允许'
            assert '不可逆' in msg

    def test_in_transit_repeat(self):
        fn = self._import_func()
        ok, msg = fn('IN_TRANSIT', 'IN_TRANSIT')
        assert ok is True

    def test_shipped_repeat_rejected(self):
        fn = self._import_func()
        ok, msg = fn('SHIPPED', 'SHIPPED')
        assert ok is False
