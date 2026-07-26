from datetime import date, timedelta

from extensions import db
from models import Drug, SupplyInfo, Tenant


def create_catalog_search_data(app):
    with app.app_context():
        drugs = [
            Drug(
                generic_name='阿莫西林',
                brand_name='阿莫西林胶囊',
                approval_number='H202600001',
                dosage_form='胶囊',
                specification='250mg*24粒',
                manufacturer='测试制药厂',
                category='抗生素',
                prescription_type='处方药'
            ),
            Drug(
                generic_name='阿莫西林克拉维酸钾',
                brand_name='复方阿莫西林片',
                approval_number='H202600002',
                dosage_form='片剂',
                specification='0.375g*12片',
                manufacturer='测试制药厂',
                category='抗生素',
                prescription_type='处方药'
            )
        ]
        tenant = Tenant(
            name='测试供应商',
            type='SUPPLIER',
            unified_social_credit_code='91310000202600001X',
            legal_representative='测试负责人',
            contact_person='测试联系人',
            contact_phone='13800138000',
            contact_email='supplier@example.com',
            address='上海市测试路1号',
            business_scope='药品批发'
        )

        db.session.add_all([*drugs, tenant])
        db.session.commit()

        supplies = [
            SupplyInfo(
                tenant_id=tenant.id,
                drug_id=drugs[0].id,
                available_quantity=100,
                unit_price=10.5,
                valid_until=date.today() + timedelta(days=30),
                min_order_quantity=1,
                status='ACTIVE'
            ),
            SupplyInfo(
                tenant_id=tenant.id,
                drug_id=drugs[1].id,
                available_quantity=80,
                unit_price=25.0,
                valid_until=date.today() + timedelta(days=30),
                min_order_quantity=1,
                status='ACTIVE'
            )
        ]
        db.session.add_all(supplies)
        db.session.commit()


def test_drug_search_uses_paginated_response(client, app):
    create_catalog_search_data(app)

    response = client.get('/api/catalog/drugs/search?q=阿莫&page=1&per_page=1')

    assert response.status_code == 200
    data = response.get_json()
    assert data['success'] is True
    assert len(data['items']) == 1
    assert data['total'] == 2
    assert data['page'] == 1
    assert data['per_page'] == 1
    assert data['pages'] == 2


def test_price_compare_paginates_joined_supply_results(client, app):
    create_catalog_search_data(app)

    response = client.get('/api/catalog/price/compare?drug_name=阿莫&page=1&per_page=1')

    assert response.status_code == 200
    data = response.get_json()
    assert data['success'] is True
    assert len(data['items']) == 1
    assert data['total'] == 2
    assert data['page'] == 1
    assert data['per_page'] == 1
    assert data['pages'] == 2
    assert data['items'][0]['supplier_name'] == '测试供应商'


def test_price_compare_keeps_price_sorting(client, app):
    create_catalog_search_data(app)

    response = client.get(
        '/api/catalog/price/compare?drug_name=阿莫&sort=price_desc&page=1&per_page=2'
    )

    assert response.status_code == 200
    data = response.get_json()
    prices = [item['unit_price'] for item in data['items']]
    assert prices == [25.0, 10.5]
