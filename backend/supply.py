from datetime import datetime, date
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required
from sqlalchemy import or_, and_
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import SupplyInfo, Drug, Tenant
from services.supply_service import SupplyService
from utils.auth_helpers import get_authenticated_user, require_supplier_role

bp = Blueprint('supply', __name__, url_prefix='/api/supply')


def _get_available_inventory_quantity(tenant_id: int, drug_id: int) -> int:
    """Backward-compatible wrapper for supply inventory checks."""
    return SupplyService.get_available_inventory_quantity(tenant_id, drug_id)

@bp.route('/info', methods=['POST'])
@jwt_required()
@require_supplier_role
def create_supply_info(current_user):
    """
    发布供应信息
    
    请求体参数:
    - drug_id: 药品ID
    - available_quantity: 可供应数量
    - unit_price: 单价
    - valid_until: 有效期至 (YYYY-MM-DD)
    - min_order_quantity: 最小起订量 (可选，默认1)
    - description: 备注说明 (可选)
    """
    try:
        data = request.get_json() or {}
        payload, validation_error = SupplyService.validate_create_payload(data, current_user.tenant_id)
        if validation_error:
            body, status_code = validation_error
            return jsonify(body), status_code
        
        # 创建供应信息
        supply_info = SupplyInfo(
            tenant_id=current_user.tenant_id,
            drug_id=payload['drug_id'],
            available_quantity=payload['available_quantity'],
            unit_price=payload['unit_price'],
            valid_until=payload['valid_until'],
            min_order_quantity=payload['min_order_quantity'],
            description=payload['description'],
            status='ACTIVE'
        )
        
        db.session.add(supply_info)
        db.session.commit()
        
        return jsonify({
            'msg': '供应信息发布成功',
            'data': supply_info.to_dict(include_relations=True)
        }), 201
        
    except IntegrityError as e:
        db.session.rollback()
        return jsonify({'msg': '数据库约束错误', 'error': str(e)}), 400
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'创建供应信息失败: {str(e)}')
        return jsonify({'msg': '创建供应信息失败', 'error': str(e)}), 500


@bp.route('/info', methods=['GET'])
@jwt_required()
def get_supply_info_list():
    """
    获取供应信息列表
    
    查询参数:
    - page: 页码 (默认1)
    - per_page: 每页数量 (默认20, 最大100)
    - drug_name: 药品名称搜索
    - supplier_name: 供应商名称搜索
    - status: 状态筛选 (ACTIVE/INACTIVE/EXPIRED)
    - only_mine: 只显示我的供应信息 (仅对供应商用户)
    - price_sort: 价格排序 (asc/desc)，如果提供则按价格排序，否则按创建时间排序
    """
    try:
        current_user = get_authenticated_user()
        if not current_user:
            return jsonify({'msg': '用户未登录'}), 401
        # 物流用户禁止访问供应信息列表
        if current_user.role == 'logistics':
            return jsonify({'msg': '权限不足：物流用户无法查看供应信息'}), 403
        
        # 获取查询参数
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 20, type=int), 100)
        drug_name = request.args.get('drug_name', '').strip()
        supplier_name = request.args.get('supplier_name', '').strip()
        status = request.args.get('status', '').strip()
        only_mine = request.args.get('only_mine', '').lower() == 'true'
        price_sort = request.args.get('price_sort', '').strip()
        
        # 构建查询
        query = db.session.query(SupplyInfo).join(Drug).join(Tenant)
        
        # 状态筛选
        if status and status in ['ACTIVE', 'INACTIVE', 'EXPIRED']:
            query = query.filter(SupplyInfo.status == status)
        else:
            # 默认只显示ACTIVE状态且未过期的
            query = query.filter(
                and_(
                    SupplyInfo.status == 'ACTIVE',
                    SupplyInfo.valid_until > date.today()
                )
            )
        
        # 药品名称搜索
        if drug_name:
            query = query.filter(
                or_(
                    Drug.generic_name.ilike(f'%{drug_name}%'),
                    Drug.brand_name.ilike(f'%{drug_name}%'),
                    Drug.specification.ilike(f'%{drug_name}%'),
                    Drug.manufacturer.ilike(f'%{drug_name}%'),
                    Drug.approval_number.ilike(f'%{drug_name}%')
                )
            )
        
        # 供应商名称搜索
        if supplier_name:
            query = query.filter(Tenant.name.ilike(f'%{supplier_name}%'))
        
        # 只显示我的供应信息
        if only_mine and current_user.role == 'supplier' and current_user.tenant_id:
            query = query.filter(SupplyInfo.tenant_id == current_user.tenant_id)
        
        # 排序：如果指定了价格排序，则按价格排序；否则按创建时间排序
        if price_sort == 'asc':
            query = query.order_by(SupplyInfo.unit_price.asc())
        elif price_sort == 'desc':
            query = query.order_by(SupplyInfo.unit_price.desc())
        else:
            query = query.order_by(SupplyInfo.created_at.desc())
        
        # 分页
        pagination = query.paginate(
            page=page, 
            per_page=per_page, 
            error_out=False
        )
        
        # 格式化数据
        supply_list = [item.to_dict(include_relations=True) for item in pagination.items]
        
        return jsonify({
            'msg': '获取供应信息列表成功',
            'data': {
                'items': supply_list,
                'pagination': {
                    'page': pagination.page,
                    'per_page': pagination.per_page,
                    'total': pagination.total,
                    'pages': pagination.pages,
                    'has_next': pagination.has_next,
                    'has_prev': pagination.has_prev
                }
            }
        })
        
    except Exception as e:
        current_app.logger.error(f'获取供应信息列表失败: {str(e)}')
        return jsonify({'msg': '获取供应信息列表失败', 'error': str(e)}), 500


@bp.route('/info/<int:supply_id>', methods=['GET'])
@jwt_required()
def get_supply_info_detail(supply_id):
    """获取供应信息详情"""
    try:
        current_user = get_authenticated_user()
        if not current_user:
            return jsonify({'msg': '用户未登录'}), 401
        # 物流用户禁止查看供应信息详情
        if current_user.role == 'logistics':
            return jsonify({'msg': '权限不足：物流用户无法查看供应信息详情'}), 403
        
        supply_info = SupplyInfo.query.get(supply_id)
        if not supply_info:
            return jsonify({'msg': '供应信息不存在'}), 404
        
        result_data = supply_info.to_dict(include_relations=True)
        
        # 如果是供应商用户，返回待确认订单信息
        if current_user.role == 'supplier' and supply_info.tenant_id == current_user.tenant_id:
            pending_state = SupplyService.get_pending_order_state(supply_id)
            
            current_app.logger.info(
                f'[GET] supply_id={supply_id}, pending_orders={pending_state["pending_orders_count"]}'
            )
            
            result_data.update(pending_state)
        
        return jsonify({
            'msg': '获取供应信息详情成功',
            'data': result_data
        })
        
    except Exception as e:
        current_app.logger.error(f'获取供应信息详情失败: {str(e)}')
        return jsonify({'msg': '获取供应信息详情失败', 'error': str(e)}), 500


@bp.route('/info/<int:supply_id>', methods=['PUT'])
@jwt_required()
@require_supplier_role
def update_supply_info(current_user, supply_id):
    """
    更新供应信息
    
    只能更新自己企业的供应信息
    
    业务规则：
    - 如果没有关联订单：可以修改所有字段
    - 如果有PENDING状态订单：只能修改备注字段
    - 如果有PENDING状态订单：不能下架（修改status为INACTIVE）
    """
    try:
        supply_info = SupplyInfo.query.get(supply_id)
        if not supply_info:
            return jsonify({'msg': '供应信息不存在'}), 404
        
        # 权限检查：只能更新自己企业的供应信息
        if supply_info.tenant_id != current_user.tenant_id:
            return jsonify({'msg': '无权限更新此供应信息'}), 403
        
        data = request.get_json() or {}
        
        # 检查是否有关联的PENDING状态订单
        pending_orders = SupplyService.count_pending_orders(supply_id)
        
        current_app.logger.info(f'[UPDATE] supply_id={supply_id}, pending_orders={pending_orders}')
        
        if pending_orders > 0:
            allowed_updates, validation_error = SupplyService.validate_pending_update_payload(
                data,
                pending_orders,
            )
            if validation_error:
                body, status_code = validation_error
                return jsonify(body), status_code

            for field, value in allowed_updates.items():
                setattr(supply_info, field, value)
            supply_info.updated_at = datetime.utcnow()
            db.session.commit()

            return jsonify({
                'msg': '备注更新成功（该供应信息有待确认订单，仅允许修改备注）',
                'data': supply_info.to_dict(include_relations=True),
                'pending_orders_count': pending_orders
            })
        
        # 没有待确认订单，可以修改所有字段
        pending_updates, validation_error = SupplyService.validate_update_payload(
            data,
            current_user.tenant_id,
            supply_info.drug_id,
        )
        if validation_error:
            body, status_code = validation_error
            return jsonify(body), status_code

        for field, value in pending_updates.items():
            setattr(supply_info, field, value)
        
        if pending_updates:
            supply_info.updated_at = datetime.utcnow()
            db.session.commit()
            
            return jsonify({
                'msg': '供应信息更新成功',
                'data': supply_info.to_dict(include_relations=True)
            })
        else:
            return jsonify({'msg': '没有需要更新的字段'}), 400
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'更新供应信息失败: {str(e)}')
        return jsonify({'msg': '更新供应信息失败', 'error': str(e)}), 500


@bp.route('/info/<int:supply_id>', methods=['DELETE'])
@jwt_required()
@require_supplier_role
def delete_supply_info(current_user, supply_id):
    """
    删除/下架供应信息
    
    只能删除自己企业的供应信息
    
    业务规则：
    - 如果有PENDING状态订单：不能删除/下架，必须先处理完所有待确认订单
    - 如果没有待确认订单：可以删除
    """
    try:
        supply_info = SupplyInfo.query.get(supply_id)
        if not supply_info:
            return jsonify({'msg': '供应信息不存在'}), 404
        
        # 权限检查
        if supply_info.tenant_id != current_user.tenant_id:
            return jsonify({'msg': '无权限删除此供应信息'}), 403
        
        # 检查是否有关联的PENDING状态订单
        pending_orders = SupplyService.count_pending_orders(supply_id)
        
        current_app.logger.info(f'[DELETE] supply_id={supply_id}, pending_orders={pending_orders}')
        
        if pending_orders > 0:
            current_app.logger.warning(f'[DELETE] 阻止删除: 有{pending_orders}个待确认订单')
            return jsonify({
                'msg': '该供应信息有待确认订单，不能删除。请先处理完所有待确认订单。',
                'pending_orders_count': pending_orders
            }), 400
        
        db.session.delete(supply_info)
        db.session.commit()
        
        return jsonify({'msg': '供应信息删除成功'})
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'删除供应信息失败: {str(e)}')
        return jsonify({'msg': '删除供应信息失败', 'error': str(e)}), 500


@bp.route('/drugs', methods=['GET'])
@jwt_required()
def get_drugs_list():
    """
    获取药品列表
    
    供发布供应信息时选择药品使用
    """
    try:
        current_user = get_authenticated_user()
        if not current_user:
            return jsonify({'msg': '用户未登录'}), 401
        # 物流用户禁止访问药品列表用于发布/编辑供应信息
        if current_user.role == 'logistics':
            return jsonify({'msg': '权限不足：物流用户无法查看药品列表'}), 403
        
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 50, type=int), 100)
        search = request.args.get('search', '').strip()
        
        query = Drug.query
        
        # 搜索功能
        if search:
            query = query.filter(
                or_(
                    Drug.generic_name.ilike(f'%{search}%'),
                    Drug.brand_name.ilike(f'%{search}%'),
                    Drug.approval_number.ilike(f'%{search}%')
                )
            )
        
        # 按通用名称排序
        query = query.order_by(Drug.generic_name)
        
        # 分页
        pagination = query.paginate(
            page=page, 
            per_page=per_page, 
            error_out=False
        )
        
        drugs_list = [drug.to_dict() for drug in pagination.items]
        
        return jsonify({
            'msg': '获取药品列表成功',
            'data': {
                'items': drugs_list,
                'pagination': {
                    'page': pagination.page,
                    'per_page': pagination.per_page,
                    'total': pagination.total,
                    'pages': pagination.pages,
                    'has_next': pagination.has_next,
                    'has_prev': pagination.has_prev
                }
            }
        })
        
    except Exception as e:
        current_app.logger.error(f'获取药品列表失败: {str(e)}')
        return jsonify({'msg': '获取药品列表失败', 'error': str(e)}), 500
