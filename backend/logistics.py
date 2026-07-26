from datetime import datetime
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required
from sqlalchemy import desc
from sqlalchemy.orm import joinedload

from extensions import db
from models import Order, Drug, Tenant, OrderItem
from order_utils import OrderStatus
from utils.auth_helpers import get_authenticated_user

logistics_bp = Blueprint('logistics', __name__, url_prefix='/api/logistics')


@logistics_bp.route('/companies', methods=['GET'])
@jwt_required()
def get_logistics_companies():
    """获取物流公司列表"""
    try:
        current_user = get_authenticated_user()
        if not current_user:
            return jsonify({'msg': '用户未登录'}), 401

        logistics_companies = Tenant.query.filter_by(type='LOGISTICS').all()

        companies_data = []
        for company in logistics_companies:
            companies_data.append({
                'id': company.id,
                'name': company.name,
                'type': company.type,
                'created_at': company.created_at.isoformat() if company.created_at else None
            })

        return jsonify({
            'success': True,
            'message': '获取物流公司列表成功',
            'data': companies_data
        })

    except Exception as e:
        current_app.logger.error(f'获取物流公司列表失败: {str(e)}')
        return jsonify({'success': False, 'message': '获取物流公司列表失败', 'error': str(e)}), 500


@logistics_bp.route('/orders', methods=['GET'])
@jwt_required()
def get_logistics_orders():
    """获取物流公司的订单列表，支持按订单号、运单号、状态、日期范围筛选，支持分页"""
    try:
        current_user = get_authenticated_user()
        if not current_user:
            return jsonify({'msg': '用户未登录'}), 401

        if current_user.role not in ['logistics', 'admin']:
            return jsonify({'msg': '权限不足，需要物流公司或管理员角色'}), 403

        # joinedload 预加载关联，消除 N+1
        query = db.session.query(Order).options(
            joinedload(Order.buyer_tenant),
            joinedload(Order.supplier_tenant),
            joinedload(Order.logistics_tenant),
            joinedload(Order.items).joinedload(OrderItem.drug),
        )

        if current_user.role == 'logistics':
            query = query.filter(Order.logistics_tenant_id == current_user.tenant_id)

        query = query.filter(Order.status.in_([OrderStatus.SHIPPED, OrderStatus.IN_TRANSIT, OrderStatus.DELIVERED]))

        order_no = request.args.get('order_no', '').strip()
        tracking_number = request.args.get('tracking_number', '').strip()
        status = request.args.get('status', '').strip()
        start_date = request.args.get('start_date', '').strip()
        end_date = request.args.get('end_date', '').strip()

        if order_no:
            query = query.filter(Order.order_number.like(f'%{order_no}%'))

        if tracking_number:
            query = query.filter(Order.tracking_number.like(f'%{tracking_number}%'))

        if status:
            query = query.filter(Order.status == status)

        if start_date:
            try:
                start = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
                query = query.filter(Order.updated_at >= start)
            except Exception as e:
                current_app.logger.warning(f'解析开始日期失败: {e}')

        if end_date:
            try:
                end = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
                query = query.filter(Order.updated_at <= end)
            except Exception as e:
                current_app.logger.warning(f'解析结束日期失败: {e}')

        # 分页参数
        page = max(request.args.get('page', 1, type=int), 1)
        per_page = min(request.args.get('per_page', 20, type=int), 100)

        query = query.order_by(desc(Order.updated_at))

        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        orders = pagination.items

        orders_data = []
        for order in orders:
            pharmacy = order.buyer_tenant
            pharmacy_name = pharmacy.name if pharmacy else 'Unknown'
            pharmacy_address = pharmacy.address if pharmacy else None

            supplier = order.supplier_tenant
            supplier_name = supplier.name if supplier else 'Unknown'

            batch_numbers = []
            drug_names = []
            total_quantity = 0

            for item in order.items:
                if item.batch_number:
                    batch_numbers.append(item.batch_number)

                if item.drug:
                    drug_names.append(f"{item.drug.generic_name or item.drug.brand_name}")

                total_quantity += item.quantity

            drug_name = ', '.join(drug_names) if drug_names else 'Unknown'
            batch_number = batch_numbers[0] if batch_numbers else None

            logistics_company_name = None
            if order.logistics_tenant:
                logistics_company_name = order.logistics_tenant.name

            orders_data.append({
                'id': order.id,
                'order_no': order.order_number,
                'tracking_number': order.tracking_number,
                'batch_number': batch_number,
                'status': order.status,
                'address': pharmacy_address,
                'updated_at': order.updated_at.isoformat() if order.updated_at else None,
                'pharmacy_name': pharmacy_name,
                'supplier_name': supplier_name,
                'drug_name': drug_name,
                'quantity': total_quantity,
                'total_amount': str(order.total_amount),
                'logistics_company_name': logistics_company_name,
                'created_at': order.created_at.isoformat() if order.created_at else None
            })

        return jsonify({
            'success': True,
            'message': '获取物流订单列表成功',
            'data': orders_data,
            'pagination': {
                'page': pagination.page,
                'per_page': pagination.per_page,
                'total': pagination.total,
                'pages': pagination.pages,
                'has_next': pagination.has_next,
                'has_prev': pagination.has_prev
            }
        })

    except Exception as e:
        current_app.logger.error(f'获取物流订单列表失败: {str(e)}')
        import traceback
        current_app.logger.error(traceback.format_exc())
        return jsonify({
            'success': False,
            'message': '获取物流订单列表失败',
            'error': str(e)
        }), 500
