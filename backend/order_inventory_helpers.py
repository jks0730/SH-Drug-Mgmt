from datetime import datetime, date, timedelta
from flask import current_app
from sqlalchemy import asc

from extensions import db
from models import InventoryItem, InventoryTransaction


def coerce_to_date(value):
    """将 datetime/date/None 转换为 date 对象"""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return datetime.utcnow().date()


def sync_inventory_for_receipt(order, current_user):
    """收货后自动将订单明细同步到买方库存"""
    if not order.buyer_tenant_id:
        raise ValueError('订单缺少买方企业，无法同步库存')

    if not order.items:
        current_app.logger.info(f'订单 {order.id} 无明细，跳过库存同步')
        return

    base_date = coerce_to_date(order.delivered_at or order.shipped_at or order.confirmed_at or order.created_at)
    default_expiry = base_date + timedelta(days=365)
    order_identifier = order.order_number or f'ORDER-{order.id}'

    for item in order.items:
        if not item.quantity or item.quantity <= 0:
            current_app.logger.warning(f'订单 {order.id} 明细 {item.id} 数量异常，跳过自动入库')
            continue

        batch_number = item.batch_number or f'AUTO-{order_identifier}-{item.id}'
        inventory_item = InventoryItem.query.filter_by(
            tenant_id=order.buyer_tenant_id,
            drug_id=item.drug_id,
            batch_number=batch_number
        ).first()

        incoming_qty = int(item.quantity)
        incoming_price = float(item.unit_price or 0)

        if inventory_item:
            total_quantity = inventory_item.quantity + incoming_qty
            if total_quantity <= 0:
                raise ValueError('库存数量即将变为负数，终止自动入库')

            current_total_value = (inventory_item.unit_price or 0) * inventory_item.quantity
            new_total_value = current_total_value + incoming_price * incoming_qty
            inventory_item.quantity = total_quantity
            if total_quantity > 0:
                inventory_item.unit_price = round(new_total_value / total_quantity, 2)
            inventory_item.updated_at = datetime.utcnow()
        else:
            inventory_item = InventoryItem(
                tenant_id=order.buyer_tenant_id,
                drug_id=item.drug_id,
                batch_number=batch_number,
                production_date=base_date,
                expiry_date=default_expiry,
                quantity=incoming_qty,
                unit_price=incoming_price
            )
            db.session.add(inventory_item)
            db.session.flush()

        transaction = InventoryTransaction(
            inventory_item_id=inventory_item.id,
            transaction_type='IN',
            quantity_delta=incoming_qty,
            source_tenant_id=order.supplier_tenant_id,
            related_order_id=order.id,
            notes=f'订单 {order_identifier} 收货自动入库',
            created_by=current_user.id
        )
        db.session.add(transaction)


def deduct_inventory_for_shipment(order, current_user):
    """发货时从供应商库存扣减相应药品"""
    if not order.supplier_tenant_id:
        raise ValueError('订单缺少供应商企业，无法扣减库存')

    if not order.items:
        current_app.logger.info(f'订单 {order.id} 无明细，跳过库存扣减')
        return

    order_identifier = order.order_number or f'ORDER-{order.id}'

    for item in order.items:
        required_qty = int(item.quantity or 0)
        if required_qty <= 0:
            continue

        query = InventoryItem.query.filter_by(
            tenant_id=order.supplier_tenant_id,
            drug_id=item.drug_id
        ).filter(InventoryItem.quantity > 0)

        if item.batch_number:
            query = query.filter(InventoryItem.batch_number == item.batch_number)

        inventory_entries = query.order_by(
            asc(InventoryItem.expiry_date),
            asc(InventoryItem.id)
        ).all()

        if not inventory_entries:
            if item.batch_number:
                raise ValueError(f'库存中未找到批次 {item.batch_number} 的药品，无法发货')
            raise ValueError('库存中没有可用的药品，无法发货')

        remaining = required_qty

        for inventory_item in inventory_entries:
            if remaining <= 0:
                break
            available = inventory_item.quantity or 0
            if available <= 0:
                continue

            deduction = min(available, remaining)
            inventory_item.quantity -= deduction
            inventory_item.updated_at = datetime.utcnow()

            transaction = InventoryTransaction(
                inventory_item_id=inventory_item.id,
                transaction_type='OUT',
                quantity_delta=-deduction,
                source_tenant_id=order.buyer_tenant_id,
                related_order_id=order.id,
                notes=f'订单 {order_identifier} 发货扣减库存',
                created_by=current_user.id
            )
            db.session.add(transaction)

            remaining -= deduction

        if remaining > 0:
            raise ValueError('库存不足，无法完成此次发货')
