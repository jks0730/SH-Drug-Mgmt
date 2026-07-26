from datetime import date, datetime

from sqlalchemy import func

from extensions import db
from models import Drug, InventoryItem, Order


class SupplyService:
    """Validation and query helpers for supply information workflows."""

    CREATE_REQUIRED_FIELDS = ['drug_id', 'available_quantity', 'unit_price', 'valid_until']
    UPDATABLE_FIELDS = [
        'available_quantity',
        'unit_price',
        'valid_until',
        'min_order_quantity',
        'description',
        'status',
    ]
    PENDING_LOCKED_FIELDS = [
        'drug_id',
        'available_quantity',
        'unit_price',
        'min_order_quantity',
        'valid_until',
    ]
    VALID_STATUSES = {'ACTIVE', 'INACTIVE'}

    @staticmethod
    def get_available_inventory_quantity(tenant_id: int, drug_id: int) -> int:
        """Calculate available inventory quantity for one tenant and drug."""
        if not tenant_id or not drug_id:
            return 0

        total = (
            db.session.query(func.sum(InventoryItem.quantity))
            .filter(
                InventoryItem.tenant_id == tenant_id,
                InventoryItem.drug_id == drug_id,
                InventoryItem.quantity > 0,
            )
            .scalar()
        )
        return int(total or 0)

    @staticmethod
    def count_pending_orders(supply_id: int) -> int:
        """Count pending orders associated with a supply info row."""
        return Order.query.filter(
            Order.supply_info_id == supply_id,
            Order.status == 'PENDING',
        ).count()

    @classmethod
    def get_pending_order_state(cls, supply_id: int) -> dict:
        pending_orders = cls.count_pending_orders(supply_id)
        return {
            'pending_orders_count': pending_orders,
            'has_pending_orders': pending_orders > 0,
        }

    @classmethod
    def validate_create_payload(cls, data: dict, tenant_id: int):
        missing_fields = [field for field in cls.CREATE_REQUIRED_FIELDS if not data.get(field)]
        if missing_fields:
            return None, ({
                'msg': '缺少必填字段',
                'missing_fields': missing_fields,
            }, 400)

        try:
            drug_id = int(data.get('drug_id'))
            available_quantity = int(data.get('available_quantity'))
            unit_price = float(data.get('unit_price'))
            min_order_quantity = int(data.get('min_order_quantity', 1))
            valid_until = datetime.strptime(data.get('valid_until'), '%Y-%m-%d').date()
        except (ValueError, TypeError) as exc:
            return None, ({'msg': '数据格式错误', 'error': str(exc)}, 400)

        if available_quantity <= 0:
            return None, ({'msg': '可供应数量必须大于0'}, 400)
        if unit_price <= 0:
            return None, ({'msg': '单价必须大于0'}, 400)
        if min_order_quantity <= 0:
            return None, ({'msg': '最小起订量必须大于0'}, 400)
        if valid_until <= date.today():
            return None, ({'msg': '有效期必须晚于今天'}, 400)

        drug = Drug.query.get(drug_id)
        if not drug:
            return None, ({'msg': '药品不存在'}, 400)

        if not tenant_id:
            return None, ({'msg': '用户未关联企业，无法发布供应信息'}, 400)

        available_stock = cls.get_available_inventory_quantity(tenant_id, drug_id)
        if available_stock <= 0:
            return None, ({'msg': '当前库存中没有该药品，无法发布供应信息'}, 400)
        if available_quantity > available_stock:
            return None, ({
                'msg': f'可供应数量不能超过当前库存({available_stock})',
                'available_stock': available_stock,
            }, 400)

        return {
            'drug_id': drug_id,
            'available_quantity': available_quantity,
            'unit_price': unit_price,
            'valid_until': valid_until,
            'min_order_quantity': min_order_quantity,
            'description': data.get('description', ''),
        }, None

    @classmethod
    def validate_update_payload(cls, data: dict, tenant_id: int, drug_id: int):
        pending_updates = {}

        for field in cls.UPDATABLE_FIELDS:
            if field not in data:
                continue

            value = data[field]

            if field == 'valid_until' and value:
                try:
                    value = datetime.strptime(value, '%Y-%m-%d').date()
                except ValueError:
                    return None, ({'msg': f'{field} 日期格式错误，应为 YYYY-MM-DD'}, 400)

            if field in ['available_quantity', 'min_order_quantity'] and value is not None:
                try:
                    value = int(value)
                except (ValueError, TypeError) as exc:
                    return None, ({'msg': '数据格式错误', 'error': str(exc)}, 400)
                if value <= 0:
                    return None, ({'msg': f'{field} 必须大于0'}, 400)
            elif field == 'unit_price' and value is not None:
                try:
                    value = float(value)
                except (ValueError, TypeError) as exc:
                    return None, ({'msg': '数据格式错误', 'error': str(exc)}, 400)
                if value <= 0:
                    return None, ({'msg': '单价必须大于0'}, 400)
            elif field == 'status' and value not in cls.VALID_STATUSES:
                return None, ({'msg': '状态只能是 ACTIVE 或 INACTIVE'}, 400)

            pending_updates[field] = value

        if 'available_quantity' in pending_updates:
            available_stock = cls.get_available_inventory_quantity(tenant_id, drug_id)
            if available_stock <= 0:
                return None, ({'msg': '当前库存中没有该药品，无法设置供应数量'}, 400)
            if pending_updates['available_quantity'] > available_stock:
                return None, ({
                    'msg': f'可供应数量不能超过当前库存({available_stock})',
                    'available_stock': available_stock,
                }, 400)

        return pending_updates, None

    @classmethod
    def validate_pending_update_payload(cls, data: dict, pending_orders: int):
        """Return allowed updates for a supply row that has pending orders."""
        for field in cls.PENDING_LOCKED_FIELDS:
            if field in data:
                return None, ({
                    'msg': f'该供应信息有待确认订单，不能修改{field}字段。请先处理完所有待确认订单。',
                    'pending_orders_count': pending_orders,
                }, 400)

        if data.get('status') == 'INACTIVE':
            return None, ({
                'msg': '该供应信息有待确认订单，不能下架。请先处理完所有待确认订单。',
                'pending_orders_count': pending_orders,
            }, 400)

        if 'description' not in data:
            return None, ({
                'msg': '该供应信息有待确认订单，仅允许修改备注字段',
                'pending_orders_count': pending_orders,
            }, 400)

        return {'description': data['description']}, None
