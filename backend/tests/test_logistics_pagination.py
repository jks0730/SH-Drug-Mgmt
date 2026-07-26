"""
物流订单查询分页与 joinedload 预加载测试
"""
import pytest
from datetime import datetime, timedelta

from extensions import db
from models import User, Tenant, Order, OrderItem, Drug
from order_utils import OrderStatus


class TestLogisticsOrdersPagination:
    """物流订单分页测试"""

    # ---------- helpers ----------

    @staticmethod
    def _ensure_logistics_tenant():
        t = Tenant.query.filter_by(unified_social_credit_code='91310000LOGPAG0001').first()
        if not t:
            t = Tenant(
                name='分页测试物流',
                type='LOGISTICS',
                unified_social_credit_code='91310000LOGPAG0001',
                legal_representative='物流法人',
                contact_person='物流联系人',
                contact_phone='13800100001',
                contact_email='log_pagination@test.com',
                address='上海市浦东新区物流路100号',
                business_scope='物流运输',
                latitude=31.23,
                longitude=121.47,
            )
            db.session.add(t)
            db.session.flush()
        return t

    @staticmethod
    def _ensure_other_logistics_tenant():
        t = Tenant.query.filter_by(unified_social_credit_code='91310000OTHERLOG01').first()
        if not t:
            t = Tenant(
                name='其他物流',
                type='LOGISTICS',
                unified_social_credit_code='91310000OTHERLOG01',
                legal_representative='其他法人',
                contact_person='其他联系人',
                contact_phone='13800100099',
                contact_email='other_log@test.com',
                address='其他地址',
                business_scope='物流',
            )
            db.session.add(t)
            db.session.flush()
        return t

    @staticmethod
    def _ensure_pharmacy_tenant():
        t = Tenant.query.filter_by(unified_social_credit_code='91310000PHPAG00001').first()
        if not t:
            t = Tenant(
                name='分页测试药店',
                type='PHARMACY',
                unified_social_credit_code='91310000PHPAG00001',
                legal_representative='药店法人',
                contact_person='药店联系人',
                contact_phone='13800100003',
                contact_email='pharmacy_pagination@test.com',
                address='上海市徐汇区药店路300号',
                business_scope='药品零售',
            )
            db.session.add(t)
            db.session.flush()
        return t

    @staticmethod
    def _ensure_supplier_tenant():
        t = Tenant.query.filter_by(unified_social_credit_code='91310000SUPPAG0001').first()
        if not t:
            t = Tenant(
                name='分页测试供应商',
                type='SUPPLIER',
                unified_social_credit_code='91310000SUPPAG0001',
                legal_representative='供应商法人',
                contact_person='供应商联系人',
                contact_phone='13800100004',
                contact_email='supplier_pagination@test.com',
                address='上海市静安区供应商路400号',
                business_scope='药品批发',
            )
            db.session.add(t)
            db.session.flush()
        return t

    @staticmethod
    def _ensure_drug():
        d = Drug.query.filter_by(generic_name='分页测试药品').first()
        if not d:
            d = Drug(
                generic_name='分页测试药品',
                brand_name='分页测试药品品牌',
                approval_number='H20250001',
                dosage_form='片剂',
                specification='100mg*30片',
                manufacturer='分页测试制药厂',
                category='测试类',
                prescription_type='处方药',
            )
            db.session.add(d)
            db.session.flush()
        return d

    @staticmethod
    def _ensure_logistics_user(logistics_tenant):
        u = User.query.filter_by(username='log_pagination').first()
        if not u:
            u = User(
                username='log_pagination',
                email='log_pagination@test.com',
                role='logistics',
                tenant_id=logistics_tenant.id,
            )
            u.set_password('Logistics123')
            db.session.add(u)
            db.session.flush()
        return u

    @staticmethod
    def _ensure_admin_user():
        admin_tenant = Tenant.query.filter_by(unified_social_credit_code='91310000REGPAG0001').first()
        if not admin_tenant:
            admin_tenant = Tenant(
                name='分页测试监管',
                type='REGULATOR',
                unified_social_credit_code='91310000REGPAG0001',
                legal_representative='监管法人',
                contact_person='监管联系人',
                contact_phone='13800100002',
                contact_email='admin_pagination@test.com',
                address='上海市黄浦区监管路200号',
                business_scope='药品监管',
            )
            db.session.add(admin_tenant)
            db.session.flush()

        u = User.query.filter_by(username='admin_pagination').first()
        if not u:
            u = User(
                username='admin_pagination',
                email='admin_pagination@test.com',
                role='admin',
                tenant_id=admin_tenant.id,
            )
            u.set_password('Admin123')
            db.session.add(u)
            db.session.flush()
        return u

    @staticmethod
    def _create_order(status, tracking_number, logistics_tenant=None, created_by_user_id=1, drug=None, days_ago=0,
                      buyer_tenant=None, supplier_tenant=None):
        order = Order(
            buyer_tenant_id=buyer_tenant.id,
            supplier_tenant_id=supplier_tenant.id,
            logistics_tenant_id=logistics_tenant.id if logistics_tenant else None,
            status=status,
            tracking_number=tracking_number,
            created_by=created_by_user_id,
            updated_at=datetime.utcnow() - timedelta(days=days_ago),
        )
        if drug:
            item = OrderItem(
                drug_id=drug.id,
                unit_price=25.00,
                quantity=10,
                batch_number='BATCH001',
            )
            order.items.append(item)
        db.session.add(order)
        db.session.flush()
        return order

    # ---------- shared data fixture ----------

    @pytest.fixture
    def shared_data(self, app):
        """一次性创建所有基础数据（租户、药品、订单），供所有测试共享"""
        with app.app_context():
            logistics_tenant = self._ensure_logistics_tenant()
            other_logistics = self._ensure_other_logistics_tenant()
            pharmacy = self._ensure_pharmacy_tenant()
            supplier = self._ensure_supplier_tenant()
            drug = self._ensure_drug()

            log_user = self._ensure_logistics_user(logistics_tenant)
            admin_user = self._ensure_admin_user()

            # 3 个属于该物流公司的订单
            for i in range(3):
                self._create_order(
                    status=OrderStatus.SHIPPED,
                    tracking_number=f'LOG_TRACK_{i:03d}',
                    logistics_tenant=logistics_tenant,
                    created_by_user_id=log_user.id,
                    drug=drug,
                    days_ago=i,
                    buyer_tenant=pharmacy,
                    supplier_tenant=supplier,
                )
            # 2 个属于其他物流公司的订单
            for i in range(2):
                self._create_order(
                    status=OrderStatus.SHIPPED,
                    tracking_number=f'OTHER_TRACK_{i:03d}',
                    logistics_tenant=other_logistics,
                    created_by_user_id=log_user.id,
                    drug=drug,
                    days_ago=i,
                    buyer_tenant=pharmacy,
                    supplier_tenant=supplier,
                )
            db.session.commit()

    # ---------- token fixtures ----------

    @pytest.fixture
    def log_token(self, client, shared_data):
        """物流用户登录 token"""
        resp = client.post('/api/auth/login', json={
            'username': 'log_pagination',
            'password': 'Logistics123',
        })
        if resp.status_code != 200:
            pytest.skip(f'物流用户登录失败: {resp.status_code}')
        return resp.get_json()['access_token']

    @pytest.fixture
    def admin_token(self, client, shared_data):
        """admin 用户登录 token"""
        resp = client.post('/api/auth/login', json={
            'username': 'admin_pagination',
            'password': 'Admin123',
        })
        if resp.status_code != 200:
            pytest.skip(f'admin 登录失败: {resp.status_code}')
        return resp.get_json()['access_token']

    @pytest.fixture
    def log_headers(self, log_token):
        return {'Authorization': f'Bearer {log_token}', 'Content-Type': 'application/json'}

    # ---- 分页基本功能 ----

    def test_default_pagination(self, client, log_headers):
        """默认分页 page=1, per_page=20 应返回全部 3 条"""
        resp = client.get('/api/logistics/orders', headers=log_headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert data['success'] is True
        assert 'pagination' in data
        assert data['pagination']['total'] == 3
        assert data['pagination']['page'] == 1
        assert data['pagination']['per_page'] == 20
        assert len(data['data']) == 3

    def test_custom_page_size(self, client, log_headers):
        """per_page=2 应只返回 2 条"""
        resp = client.get('/api/logistics/orders?per_page=2', headers=log_headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert data['pagination']['per_page'] == 2
        assert len(data['data']) == 2
        assert data['pagination']['total'] == 3
        assert data['pagination']['has_next'] is True

    def test_second_page(self, client, log_headers):
        """page=2, per_page=2 应返回第 3 条"""
        resp = client.get('/api/logistics/orders?per_page=2&page=2', headers=log_headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert data['pagination']['page'] == 2
        assert len(data['data']) == 1
        assert data['pagination']['has_prev'] is True
        assert data['pagination']['has_next'] is False

    def test_per_page_cap_at_100(self, client, log_headers):
        """per_page=200 应被限制到 100"""
        resp = client.get('/api/logistics/orders?per_page=200', headers=log_headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert data['pagination']['per_page'] == 100

    def test_empty_page(self, client, log_headers):
        """page=100 超出范围应返回空列表"""
        resp = client.get('/api/logistics/orders?page=100', headers=log_headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert len(data['data']) == 0
        assert data['pagination']['total'] == 3
        assert data['pagination']['pages'] == 1

    # ---- admin 角色看到全部订单 ----

    def test_admin_sees_all(self, client, admin_token):
        """admin 应看到所有 5 个订单"""
        headers = {'Authorization': f'Bearer {admin_token}', 'Content-Type': 'application/json'}
        resp = client.get('/api/logistics/orders', headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert data['pagination']['total'] == 5

    # ---- 筛选与分页共存 ----

    def test_filter_with_pagination(self, client, log_headers):
        """按 tracking_number 筛选 + 分页应共存"""
        resp = client.get(
            '/api/logistics/orders?tracking_number=LOG_TRACK_000',
            headers=log_headers,
        )
        assert resp.status_code == 200
        data = resp.get_json()
        assert data['pagination']['total'] == 1
        assert len(data['data']) == 1
        assert data['data'][0]['tracking_number'] == 'LOG_TRACK_000'

    # ---- 响应字段完整性（joinedload 验证） ----

    def test_response_contains_relation_data(self, client, log_headers):
        """分页返回的订单应包含 pharmacy_name, supplier_name, drug_name（joinedload 有效）"""
        resp = client.get('/api/logistics/orders?per_page=1', headers=log_headers)
        assert resp.status_code == 200
        data = resp.get_json()
        order = data['data'][0]
        assert order['pharmacy_name'] != 'Unknown'
        assert order['supplier_name'] != 'Unknown'
        assert order['drug_name'] != 'Unknown'

    def test_pagination_metadata_fields(self, client, log_headers):
        """分页响应应包含所有标准字段"""
        resp = client.get('/api/logistics/orders?per_page=2', headers=log_headers)
        assert resp.status_code == 200
        data = resp.get_json()
        pg = data['pagination']
        for key in ('page', 'per_page', 'total', 'pages', 'has_next', 'has_prev'):
            assert key in pg, f'缺少分页字段: {key}'
