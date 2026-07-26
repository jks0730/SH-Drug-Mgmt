from datetime import datetime, date, timedelta
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required
from sqlalchemy import or_, desc
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import Order, OrderItem, SupplyInfo, Drug, Tenant
from order_utils import OrderStatus, OrderStatusTransition, restore_supply_quantity
from supply_utils import update_supply_info_quantity
from order_inventory_helpers import sync_inventory_for_receipt, deduct_inventory_for_shipment
from utils.auth_helpers import get_authenticated_user, require_buyer_role, require_supplier_role

bp = Blueprint('orders', __name__, url_prefix='/api/orders')


def can_access_order(user, order):
    """检查用户是否有权限访问订单"""
    if user.role == 'admin':
        return True
    if user.role == 'pharmacy' and order.buyer_tenant_id == user.tenant_id:
        return True
    if user.role == 'supplier' and order.supplier_tenant_id == user.tenant_id:
        return True
    if user.role == 'logistics' and order.logistics_tenant_id == user.tenant_id:
        return True
    return False


@bp.route('', methods=['POST'])
@jwt_required()
@require_buyer_role
def create_order(current_user):
    """创建订单（下单）"""
    try:
        data = request.get_json() or {}
        required_fields = ['supply_info_id', 'quantity']
        missing_fields = [f for f in required_fields if not data.get(f)]
        if missing_fields:
            return jsonify({'msg': '缺少必填字段', 'missing_fields': missing_fields}), 400

        supply_info_id = data.get('supply_info_id')
        quantity = data.get('quantity')
        expected_delivery_date_str = data.get('expected_delivery_date')
        notes = data.get('notes', '')

        try:
            supply_info_id = int(supply_info_id)
            quantity = int(quantity)
            expected_delivery_date = None
            if expected_delivery_date_str:
                expected_delivery_date = datetime.strptime(expected_delivery_date_str, '%Y-%m-%d').date()
        except (ValueError, TypeError) as e:
            return jsonify({'msg': '数据格式错误', 'error': str(e)}), 400

        if quantity <= 0:
            return jsonify({'msg': '订购数量必须大于0'}), 400

        supply_info = SupplyInfo.query.with_for_update().get(supply_info_id)
        if not supply_info:
            return jsonify({'msg': '供应信息不存在'}), 404
        if supply_info.status != 'ACTIVE':
            return jsonify({'msg': '供应信息已下架，无法下单'}), 400
        if supply_info.valid_until <= date.today():
            return jsonify({'msg': '供应信息已过期，无法下单'}), 400
        if quantity > supply_info.available_quantity:
            return jsonify({'msg': '库存不足', 'available_quantity': supply_info.available_quantity, 'requested_quantity': quantity}), 400
        if quantity < supply_info.min_order_quantity:
            return jsonify({'msg': '订购数量不满足最小起订量要求', 'min_order_quantity': supply_info.min_order_quantity, 'requested_quantity': quantity}), 400
        if not current_user.tenant_id:
            return jsonify({'msg': '用户未关联企业，无法下单'}), 400
        if current_user.tenant_id == supply_info.tenant_id:
            return jsonify({'msg': '不能向自己的企业下单'}), 400

        order = Order(
            buyer_tenant_id=current_user.tenant_id,
            supplier_tenant_id=supply_info.tenant_id,
            supply_info_id=supply_info_id,
            expected_delivery_date=expected_delivery_date,
            notes=notes,
            status=OrderStatus.PENDING,
            created_by=current_user.id
        )
        order_item = OrderItem(drug_id=supply_info.drug_id, unit_price=supply_info.unit_price, quantity=quantity)
        order.items.append(order_item)
        db.session.add(order)
        db.session.flush()

        updated_supply_info = update_supply_info_quantity(
            supply_info.tenant_id, supply_info.drug_id, -quantity,
            f"订单{order.order_number}创建，预占库存", supply_info_id=supply_info.id
        )
        if not updated_supply_info:
            db.session.rollback()
            return jsonify({'msg': '供应信息数量不足，无法创建订单'}), 400

        db.session.commit()
        return jsonify({'msg': '订单创建成功', 'data': order.to_dict(include_relations=True)}), 201
    except IntegrityError as e:
        db.session.rollback()
        return jsonify({'msg': '数据库约束错误', 'error': str(e)}), 400
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'创建订单失败: {str(e)}')
        return jsonify({'msg': '创建订单失败', 'error': str(e)}), 500


@bp.route('', methods=['GET'])
@jwt_required()
def get_orders():
    """获取订单列表"""
    try:
        current_user = get_authenticated_user()
        if not current_user:
            return jsonify({'msg': '用户未登录'}), 401
        if current_user.role == 'logistics':
            return jsonify({'msg': '权限不足：物流用户请使用物流专用订单接口'}), 403

        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 20, type=int), 100)
        status = request.args.get('status', '').strip()
        role_filter = request.args.get('role_filter', '').strip()
        order_number = request.args.get('order_number', '').strip()
        drug_name = request.args.get('drug_name', '').strip()

        query = db.session.query(Order)

        if current_user.role == 'pharmacy':
            query = query.filter(Order.buyer_tenant_id == current_user.tenant_id)
        elif current_user.role == 'supplier':
            query = query.filter(Order.supplier_tenant_id == current_user.tenant_id)
        elif current_user.role not in ['admin', 'regulator']:
            return jsonify({'msg': '权限不足'}), 403

        if role_filter == 'my_purchases' and current_user.role == 'supplier':
            query = query.filter(Order.buyer_tenant_id == current_user.tenant_id)
        elif role_filter == 'my_sales' and current_user.role == 'pharmacy':
            query = query.filter(Order.supplier_tenant_id == current_user.tenant_id)

        valid_statuses = [
            OrderStatus.PENDING, OrderStatus.CONFIRMED, OrderStatus.SHIPPED, OrderStatus.IN_TRANSIT, OrderStatus.DELIVERED,
            OrderStatus.COMPLETED, OrderStatus.CANCELLED_BY_PHARMACY, OrderStatus.CANCELLED_BY_SUPPLIER, OrderStatus.EXPIRED_CANCELLED
        ]
        if status and status in valid_statuses:
            query = query.filter(Order.status == status)
        if order_number:
            query = query.filter(Order.order_number.ilike(f'%{order_number}%'))
        if drug_name:
            query = query.join(OrderItem).join(Drug).filter(
                or_(Drug.generic_name.ilike(f'%{drug_name}%'), Drug.brand_name.ilike(f'%{drug_name}%'))
            )

        query = query.order_by(desc(Order.created_at))
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        orders_list = [order.to_dict(include_relations=True) for order in pagination.items]

        return jsonify({
            'msg': '获取订单列表成功',
            'data': {
                'items': orders_list,
                'pagination': {
                    'page': pagination.page, 'per_page': pagination.per_page,
                    'total': pagination.total, 'pages': pagination.pages,
                    'has_next': pagination.has_next, 'has_prev': pagination.has_prev
                }
            }
        })
    except Exception as e:
        current_app.logger.error(f'获取订单列表失败: {str(e)}')
        return jsonify({'msg': '获取订单列表失败', 'error': str(e)}), 500


@bp.route('/<int:order_id>', methods=['GET'])
@jwt_required()
def get_order_detail(order_id):
    """获取订单详情"""
    try:
        current_user = get_authenticated_user()
        if not current_user:
            return jsonify({'msg': '用户未登录'}), 401
        order = Order.query.get(order_id)
        if not order:
            return jsonify({'msg': '订单不存在'}), 404
        if not can_access_order(current_user, order):
            return jsonify({'msg': '无权限访问此订单'}), 403
        return jsonify({'msg': '获取订单详情成功', 'data': order.to_dict(include_relations=True)})
    except Exception as e:
        current_app.logger.error(f'获取订单详情失败: {str(e)}')
        return jsonify({'msg': '获取订单详情失败', 'error': str(e)}), 500


@bp.route('/<int:order_id>/confirm', methods=['POST'])
@jwt_required()
@require_supplier_role
def confirm_order(current_user, order_id):
    """供应商确认/拒绝订单"""
    try:
        order = Order.query.get(order_id)
        if not order:
            return jsonify({'msg': '订单不存在'}), 404
        if order.supplier_tenant_id != current_user.tenant_id:
            return jsonify({'msg': '无权限确认此订单'}), 403
        if order.status != OrderStatus.PENDING:
            return jsonify({'msg': f'订单状态为 {order.status}，无法确认'}), 400

        data = request.get_json() or {}
        action = data.get('action', '').strip().lower()
        if action not in ['accept', 'reject']:
            return jsonify({'msg': 'action 必须是 accept 或 reject'}), 400

        if action == 'accept':
            order.status = OrderStatus.CONFIRMED
            order.confirmed_by = current_user.id
            order.confirmed_at = datetime.utcnow()
            message = '订单确认成功'
        else:
            reason = data.get('reason', '').strip()
            if not reason:
                return jsonify({'msg': '拒绝订单时必须提供原因'}), 400
            order.status = OrderStatus.CANCELLED_BY_SUPPLIER
            order.cancelled_by = current_user.id
            order.cancelled_at = datetime.utcnow()
            order.cancel_reason = reason
            restore_supply_quantity(order)
            message = '订单已拒绝'

        order.updated_at = datetime.utcnow()
        db.session.commit()
        return jsonify({'msg': message, 'data': order.to_dict(include_relations=True)})
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'确认订单失败: {str(e)}')
        return jsonify({'msg': '确认订单失败', 'error': str(e)}), 500


@bp.route('/<int:order_id>/cancel', methods=['POST'])
@jwt_required()
@require_buyer_role
def cancel_order(current_user, order_id):
    """药店取消待确认订单"""
    try:
        order = Order.query.get(order_id)
        if not order:
            return jsonify({'msg': '订单不存在'}), 404
        if order.buyer_tenant_id != current_user.tenant_id:
            return jsonify({'msg': '无权限取消此订单'}), 403
        if order.status != OrderStatus.PENDING:
            return jsonify({'msg': f'订单状态为 {order.status}，无法取消'}), 400

        data = request.get_json() or {}
        reason = data.get('reason', '').strip()
        order.status = OrderStatus.CANCELLED_BY_PHARMACY
        order.cancelled_by = current_user.id
        order.cancelled_at = datetime.utcnow()
        order.cancel_reason = reason if reason else '用户主动取消'
        order.updated_at = datetime.utcnow()
        restore_supply_quantity(order)
        db.session.commit()
        return jsonify({'msg': '订单取消成功', 'data': order.to_dict(include_relations=True)})
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'取消订单失败: {str(e)}')
        return jsonify({'msg': '取消订单失败', 'error': str(e)}), 500


@bp.route('/<int:order_id>/ship', methods=['POST'])
@jwt_required()
@require_supplier_role
def ship_order(current_user, order_id):
    """供应商发货"""
    try:
        order = Order.query.get(order_id)
        if not order:
            return jsonify({'msg': '订单不存在'}), 404
        if order.supplier_tenant_id != current_user.tenant_id:
            return jsonify({'msg': '无权限操作此订单'}), 403
        if order.status != OrderStatus.CONFIRMED:
            return jsonify({'msg': f'订单状态为 {order.status}，无法发货'}), 400

        data = request.get_json() or {}
        tracking_number = data.get('tracking_number', '').strip()
        logistics_tenant_id = data.get('logistics_tenant_id')
        if logistics_tenant_id:
            try:
                logistics_tenant_id = int(logistics_tenant_id)
                logistics_tenant = Tenant.query.get(logistics_tenant_id)
                if not logistics_tenant or logistics_tenant.type != 'LOGISTICS':
                    return jsonify({'msg': '无效的物流公司'}), 400
            except (ValueError, TypeError):
                return jsonify({'msg': '物流公司ID格式错误'}), 400

        deduct_inventory_for_shipment(order, current_user)
        order.status = OrderStatus.SHIPPED
        order.tracking_number = tracking_number
        order.logistics_tenant_id = logistics_tenant_id
        order.shipped_at = datetime.utcnow()
        order.updated_at = datetime.utcnow()
        db.session.commit()
        return jsonify({'msg': '发货成功', 'data': order.to_dict(include_relations=True)})
    except ValueError as e:
        db.session.rollback()
        return jsonify({'msg': str(e)}), 400
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'发货失败: {str(e)}')
        return jsonify({'msg': '发货失败', 'error': str(e)}), 500


@bp.route('/<int:order_id>/receive', methods=['POST'])
@jwt_required()
@require_buyer_role
def receive_order(current_user, order_id):
    """药店确认收货并完成订单"""
    try:
        order = Order.query.get(order_id)
        if not order:
            return jsonify({'msg': '订单不存在'}), 404
        if order.buyer_tenant_id != current_user.tenant_id:
            return jsonify({'msg': '无权限操作此订单'}), 403
        if order.status != OrderStatus.DELIVERED:
            return jsonify({'msg': f'订单状态为 {order.status}，无法确认收货'}), 400

        data = request.get_json() or {}
        notes = data.get('notes', '').strip()
        order.status = OrderStatus.COMPLETED
        order.received_confirmed_by = current_user.id
        order.received_at = datetime.utcnow()
        order.updated_at = datetime.utcnow()
        if notes:
            order.notes = (order.notes or '') + f'\n收货备注: {notes}'
        sync_inventory_for_receipt(order, current_user)
        db.session.commit()
        return jsonify({'msg': '确认收货成功，订单已完成', 'data': order.to_dict(include_relations=True)})
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'确认收货失败: {str(e)}')
        return jsonify({'msg': '确认收货失败', 'error': str(e)}), 500


@bp.route('/stats', methods=['GET'])
@jwt_required()
def get_order_stats():
    """获取订单统计信息"""
    try:
        current_user = get_authenticated_user()
        if not current_user:
            return jsonify({'msg': '用户未登录'}), 401
        if not current_user.tenant_id:
            return jsonify({'msg': '用户未关联企业'}), 400
        if current_user.role == 'logistics':
            return jsonify({'msg': '权限不足：物流用户无法访问订单统计'}), 403

        if current_user.role == 'pharmacy':
            query = Order.query.filter_by(buyer_tenant_id=current_user.tenant_id)
        elif current_user.role == 'supplier':
            query = Order.query.filter_by(supplier_tenant_id=current_user.tenant_id)
        else:
            return jsonify({'msg': '权限不足'}), 403

        stats = {
            'total': query.count(),
            'pending': query.filter_by(status=OrderStatus.PENDING).count(),
            'confirmed': query.filter_by(status=OrderStatus.CONFIRMED).count(),
            'shipped': query.filter_by(status=OrderStatus.SHIPPED).count(),
            'in_transit': query.filter_by(status=OrderStatus.IN_TRANSIT).count(),
            'delivered': query.filter_by(status=OrderStatus.DELIVERED).count(),
            'completed': query.filter_by(status=OrderStatus.COMPLETED).count(),
            'cancelled': query.filter(
                Order.status.in_([OrderStatus.CANCELLED_BY_PHARMACY, OrderStatus.CANCELLED_BY_SUPPLIER, OrderStatus.EXPIRED_CANCELLED])
            ).count()
        }
        this_month_start = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        stats['this_month'] = query.filter(Order.created_at >= this_month_start).count()

        return jsonify({'msg': '获取订单统计成功', 'data': stats})
    except Exception as e:
        current_app.logger.error(f'获取订单统计失败: {str(e)}')
        return jsonify({'msg': '获取订单统计失败', 'error': str(e)}), 500


@bp.route('/status/<int:order_id>', methods=['PATCH'])
@jwt_required()
def update_order_status(order_id):
    """更新订单状态（物流公司更新配送状态）"""
    try:
        current_user = get_authenticated_user()
        if not current_user:
            return jsonify({'msg': '用户未登录'}), 401
        order = Order.query.get(order_id)
        if not order:
            return jsonify({'msg': '订单不存在'}), 404
        new_status = request.get_json().get('status')
        if not new_status:
            return jsonify({'msg': '状态参数缺失'}), 400
        if not OrderStatusTransition.can_transition(order.status, new_status):
            return jsonify({'success': False, 'message': f'无效的状态转换: {order.status} -> {new_status}'}), 400
        if current_user.role == 'logistics':
            if order.logistics_tenant_id is not None and order.logistics_tenant_id != current_user.tenant_id:
                return jsonify({'success': False, 'message': '权限不足，只能更新分配给本公司的订单'}), 403
            if order.logistics_tenant_id is None:
                order.logistics_tenant_id = current_user.tenant_id
        elif current_user.role != 'admin':
            return jsonify({'success': False, 'message': '权限不足，需要物流公司或管理员角色'}), 403

        old_status = order.status
        order.status = new_status
        order.updated_at = datetime.utcnow()
        db.session.commit()
        current_app.logger.info(f'用户 {current_user.username} 将订单 {order_id} 状态从 {old_status} 更新为 {new_status}')
        return jsonify({
            'success': True, 'message': f'订单状态已更新为 {new_status}',
            'data': {'order_id': order.id, 'order_number': order.order_number, 'old_status': old_status, 'new_status': new_status}
        })
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'更新订单状态失败: {str(e)}')
        return jsonify({'success': False, 'message': '更新订单状态失败', 'error': str(e)}), 500
