"""
就近供应商推荐 API
提供基于地理位置的供应商查询和推荐功能
"""
import math

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import Tenant, User
from amap import AmapService
from services import AMapAdapter
from extensions import db

bp = Blueprint('nearby', __name__, url_prefix='/api/nearby')

map_service = AMapAdapter()


def _build_50km_bbox(longitude: float, latitude: float, radius_meters: float = 50000) -> dict:
    """Build a SQL-friendly bounding box for coarse location filtering."""
    latitude_delta = radius_meters / 111000.0
    latitude_radians = math.radians(latitude)
    longitude_scale = max(math.cos(latitude_radians), 0.01)
    longitude_delta = radius_meters / (111000.0 * longitude_scale)

    return {
        'min_longitude': longitude - longitude_delta,
        'max_longitude': longitude + longitude_delta,
        'min_latitude': latitude - latitude_delta,
        'max_latitude': latitude + latitude_delta,
    }


def _tenant_coordinates_available(tenant: Tenant) -> bool:
    """Check whether a tenant already has usable coordinates."""
    return tenant.longitude is not None and tenant.latitude is not None


def _choose_best_supply(supply_infos, tenant_id: int):
    """Pick the best-priced supply record for a tenant."""
    tenant_supplies = [item for item in supply_infos if item.tenant_id == tenant_id]
    if not tenant_supplies:
        return None
    return min(tenant_supplies, key=lambda item: float(item.unit_price))


def _route_distance_for_supplier(pharmacy_location, supplier_dict, use_api: bool) -> tuple[float, str]:
    """Calculate supplier distance with route-aware mode only for shortlisted candidates."""
    destination = {
        'longitude': supplier_dict['longitude'],
        'latitude': supplier_dict['latitude'],
    }
    distance = map_service.calculate_distance(
        origin={'longitude': pharmacy_location[0], 'latitude': pharmacy_location[1]},
        destination=destination,
        use_driving_distance=use_api,
    )

    if distance is None:
        distance = map_service.calculate_distance(
            origin={'longitude': pharmacy_location[0], 'latitude': pharmacy_location[1]},
            destination=destination,
            use_driving_distance=False,
        )

    if distance is None:
        return 0.0, '0m'

    return distance, AmapService.format_distance(distance)


@bp.route('/suppliers', methods=['POST'])
@jwt_required()
def get_nearby_suppliers():
    """
    根据药品名称获取有库存的就近供应商列表
    
    请求体:
    {
        "drug_name": "阿莫西林",    // 药品名称（必需，支持模糊搜索）
        "longitude": 116.470697,  // 药店经度（必需，如果不提供 address）
        "latitude": 40.000565,    // 药店纬度（必需，如果不提供 address）
        "address": "北京市朝阳区望京SOHO",  // 或者提供地址（会自动转换为坐标）
        "city": "北京市",          // 城市名称（配合 address 使用，提高精度）
        "max_distance": 50000,    // 最大搜索半径（米），可选，默认不限制
        "limit": 10,              // 返回结果数量，可选，默认10
        "use_api": false          // 是否使用高德 API 计算驾车距离，可选，默认 false（直线距离）
    }
    
    返回:
    {
        "success": true,
        "drug_name": "阿莫西林",
        "pharmacy_location": {
            "longitude": 116.470697,
            "latitude": 40.000565
        },
        "suppliers": [
            {
                "id": 1,
                "name": "供应商名称",
                "address": "供应商地址",
                "contact_person": "联系人",
                "contact_phone": "联系电话",
                "longitude": 116.480697,
                "latitude": 40.010565,
                "distance": 1289.45,        // 距离（米）
                "distance_text": "1.3km",   // 格式化的距离
                "inventory": {              // 库存信息
                    "quantity": 100,
                    "unit_price": 25.50
                }
            },
            ...
        ],
        "total": 5,
        "filtered": 3  // 过滤后的数量
    }
    """
    try:
        data = request.get_json()
        
        # 检查是否提供药品名称
        if 'drug_name' not in data or not data['drug_name']:
            return jsonify({
                'success': False,
                'message': '请提供药品名称'
            }), 400
        
        drug_name = data['drug_name'].strip()
        
        # 获取药店位置
        pharmacy_location = None
        
        # 方式1：直接提供经纬度
        if 'longitude' in data and 'latitude' in data:
            try:
                longitude = float(data['longitude'])
                latitude = float(data['latitude'])
                pharmacy_location = (longitude, latitude)
            except (ValueError, TypeError):
                return jsonify({
                    'success': False,
                    'message': '经纬度格式错误，必须是数字'
                }), 400
        
        # 方式2：提供地址，自动转换为坐标
        elif 'address' in data:
            address = data['address']
            city = data.get('city')
            
            geocode_result = AmapService.geocode_address(address, city)
            
            if not geocode_result:
                return jsonify({
                    'success': False,
                    'message': f'无法解析地址: {address}'
                }), 400
            
            pharmacy_location = (geocode_result['longitude'], geocode_result['latitude'])
        
        else:
            return jsonify({
                'success': False,
                'message': '请提供 longitude/latitude 或 address'
            }), 400
        
        # 获取查询参数
        max_distance = data.get('max_distance')  # 米
        limit = int(data.get('limit', 10))
        use_api = data.get('use_api', False)
        
        # 查找匹配的药品（支持模糊搜索：通用名或商品名）
        from models import Drug, SupplyInfo
        drugs = Drug.query.filter(
            db.or_(
                Drug.generic_name.like(f'%{drug_name}%'),
                Drug.brand_name.like(f'%{drug_name}%')
            )
        ).all()
        
        if not drugs:
            return jsonify({
                'success': False,
                'message': f'未找到药品: {drug_name}'
            }), 404
        
        drug_ids = [drug.id for drug in drugs]
        
        # 查询有这些药品库存的活跃供应商
        # 先拿到满足供应条件的供应记录，再用租户坐标做 50km SQL 粗筛，避免全量遍历
        supply_infos = SupplyInfo.query.filter(
            SupplyInfo.drug_id.in_(drug_ids),
            SupplyInfo.status == 'ACTIVE',
            SupplyInfo.available_quantity > 0
        ).all()
        
        if not supply_infos:
            return jsonify({
                'success': True,
                'drug_name': drug_name,
                'pharmacy_location': {
                    'longitude': pharmacy_location[0],
                    'latitude': pharmacy_location[1]
                },
                'suppliers': [],
                'total': 0,
                'filtered': 0,
                'params': {
                    'max_distance': max_distance,
                    'limit': limit,
                    'use_api': use_api
                },
                'message': f'没有供应商有 {drug_name} 的库存'
            })
        
        # 获取供应商租户信息，并附加库存信息
        tenant_ids = list(set([si.tenant_id for si in supply_infos]))
        tenants_query = Tenant.query.filter(
            Tenant.id.in_(tenant_ids),
            Tenant.type == 'SUPPLIER',
            Tenant.is_active == True,
        )

        bbox = _build_50km_bbox(pharmacy_location[0], pharmacy_location[1], radius_meters=50000)
        tenants = tenants_query.filter(
            Tenant.longitude.isnot(None),
            Tenant.latitude.isnot(None),
            Tenant.longitude >= bbox['min_longitude'],
            Tenant.longitude <= bbox['max_longitude'],
            Tenant.latitude >= bbox['min_latitude'],
            Tenant.latitude <= bbox['max_latitude'],
        ).all()
        
        # 构建供应商列表，包含库存信息
        suppliers = []
        geocode_failed_count = 0

        for tenant in tenants:
            best_supply = _choose_best_supply(supply_infos, tenant.id)
            if not best_supply:
                continue

            supplier_dict = tenant.to_dict()
            supplier_dict['inventory'] = {
                'supply_id': best_supply.id,
                'drug_id': best_supply.drug_id,
                'quantity': best_supply.available_quantity,
                'unit_price': float(best_supply.unit_price),
                'min_order_quantity': best_supply.min_order_quantity,
                'valid_until': best_supply.valid_until.isoformat() if best_supply.valid_until else None
            }

            drug = Drug.query.get(best_supply.drug_id)
            if drug:
                supplier_dict['inventory']['drug_info'] = {
                    'generic_name': drug.generic_name,
                    'brand_name': drug.brand_name,
                    'specification': drug.specification,
                    'manufacturer': drug.manufacturer
                }

            suppliers.append(supplier_dict)

        # 对坐标缺失的供应商，保留最小范围内的地址地理编码兜底，但不参与主排序路径
        if not suppliers:
            fallback_tenants = Tenant.query.filter(
                Tenant.id.in_(tenant_ids),
                Tenant.type == 'SUPPLIER',
                Tenant.is_active == True,
            ).all()

            for tenant in fallback_tenants:
                if _tenant_coordinates_available(tenant):
                    continue
                if not tenant.address:
                    geocode_failed_count += 1
                    continue

                geocode_result = AmapService.geocode_address(tenant.address)
                if not geocode_result:
                    geocode_failed_count += 1
                    continue

                best_supply = _choose_best_supply(supply_infos, tenant.id)
                if not best_supply:
                    continue

                supplier_dict = tenant.to_dict()
                supplier_dict['longitude'] = geocode_result['longitude']
                supplier_dict['latitude'] = geocode_result['latitude']
                supplier_dict['geocoded'] = True
                supplier_dict['inventory'] = {
                    'supply_id': best_supply.id,
                    'drug_id': best_supply.drug_id,
                    'quantity': best_supply.available_quantity,
                    'unit_price': float(best_supply.unit_price),
                    'min_order_quantity': best_supply.min_order_quantity,
                    'valid_until': best_supply.valid_until.isoformat() if best_supply.valid_until else None
                }
                drug = Drug.query.get(best_supply.drug_id)
                if drug:
                    supplier_dict['inventory']['drug_info'] = {
                        'generic_name': drug.generic_name,
                        'brand_name': drug.brand_name,
                        'specification': drug.specification,
                        'manufacturer': drug.manufacturer
                    }
                suppliers.append(supplier_dict)
        
        if not suppliers:
            # 检查是否有地理编码失败的情况
            if geocode_failed_count > 0:
                message = f'有 {drug_name} 库存的供应商中，{geocode_failed_count} 个无法获取位置信息（地址缺失或地理编码失败）'
            else:
                message = f'有 {drug_name} 库存的供应商未设置位置信息'
                
            return jsonify({
                'success': True,
                'drug_name': drug_name,
                'pharmacy_location': {
                    'longitude': pharmacy_location[0],
                    'latitude': pharmacy_location[1]
                },
                'suppliers': [],
                'total': 0,
                'filtered': 0,
                'geocode_failed': geocode_failed_count,
                'params': {
                    'max_distance': max_distance,
                    'limit': limit,
                    'use_api': use_api
                },
                'message': message
            })
        
        # 两阶段筛选：先用直线距离快速排序，再对少量候选做路线距离查询
        for supplier in suppliers:
            approx_distance = map_service.calculate_distance(
                origin={'longitude': pharmacy_location[0], 'latitude': pharmacy_location[1]},
                destination={'longitude': supplier['longitude'], 'latitude': supplier['latitude']},
                use_driving_distance=False,
            )
            supplier['approx_distance'] = approx_distance if approx_distance is not None else float('inf')

        suppliers.sort(key=lambda item: item['approx_distance'])

        shortlist_size = min(len(suppliers), max(limit * 2, 5), 10)
        shortlisted = suppliers[:shortlist_size]

        nearby_suppliers = []
        for supplier in shortlisted:
            distance, distance_text = _route_distance_for_supplier(pharmacy_location, supplier, use_api=use_api)

            if max_distance and distance > max_distance:
                continue

            supplier_result = supplier.copy()
            supplier_result['distance'] = round(distance, 2)
            supplier_result['distance_text'] = distance_text
            supplier_result.pop('approx_distance', None)
            nearby_suppliers.append(supplier_result)

        nearby_suppliers.sort(key=lambda item: item['distance'])
        nearby_suppliers = nearby_suppliers[:limit]
        
        return jsonify({
            'success': True,
            'drug_name': drug_name,
            'pharmacy_location': {
                'longitude': pharmacy_location[0],
                'latitude': pharmacy_location[1]
            },
            'suppliers': nearby_suppliers,
            'total': len(suppliers),
            'filtered': len(nearby_suppliers),
            'geocode_failed': geocode_failed_count,
            'params': {
                'max_distance': max_distance,
                'limit': limit,
                'use_api': use_api
            }
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'查询失败: {str(e)}'
        }), 500


@bp.route('/geocode', methods=['POST'])
@jwt_required()
def geocode():
    """
    地理编码：将地址转换为经纬度
    
    请求体:
    {
        "address": "北京市朝阳区望京SOHO",
        "city": "北京市"  // 可选，提高精度
    }
    
    返回:
    {
        "success": true,
        "result": {
            "longitude": 116.470697,
            "latitude": 40.000565,
            "formatted_address": "北京市朝阳区望京街道...",
            "province": "北京市",
            "city": "北京市",
            "district": "朝阳区",
            "adcode": "110105"
        }
    }
    """
    try:
        data = request.get_json()
        
        if 'address' not in data:
            return jsonify({
                'success': False,
                'message': '请提供 address'
            }), 400
        
        address = data['address']
        city = data.get('city')
        
        result = AmapService.geocode_address(address, city)
        
        if not result:
            return jsonify({
                'success': False,
                'message': f'无法解析地址: {address}'
            }), 400
        
        return jsonify({
            'success': True,
            'result': result
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'地理编码失败: {str(e)}'
        }), 500


@bp.route('/distance', methods=['POST'])
@jwt_required()
def calculate_distance():
    """
    计算两点之间的距离
    
    请求体:
    {
        "origin": {
            "longitude": 116.397128,
            "latitude": 39.916527
        },
        "destination": {
            "longitude": 116.427281,
            "latitude": 39.903738
        },
        "use_api": false  // 可选，是否使用高德 API（驾车距离），默认 false（直线距离）
    }
    
    返回:
    {
        "success": true,
        "distance": 2823.45,           // 距离（米）
        "distance_text": "2.8km",      // 格式化的距离
        "method": "haversine"          // 计算方法：haversine 或 api
    }
    """
    try:
        data = request.get_json()
        
        # 验证必需字段
        if 'origin' not in data or 'destination' not in data:
            return jsonify({
                'success': False,
                'message': '请提供 origin 和 destination'
            }), 400
        
        origin = data['origin']
        destination = data['destination']
        
        if 'longitude' not in origin or 'latitude' not in origin:
            return jsonify({
                'success': False,
                'message': 'origin 必须包含 longitude 和 latitude'
            }), 400
        
        if 'longitude' not in destination or 'latitude' not in destination:
            return jsonify({
                'success': False,
                'message': 'destination 必须包含 longitude 和 latitude'
            }), 400
        
        use_api = data.get('use_api', False)
        
        # 计算距离
        if use_api:
            distance = AmapService.calculate_distance_api(
                (origin['longitude'], origin['latitude']),
                (destination['longitude'], destination['latitude']),
                distance_type=1
            )
            method = 'api'
        else:
            distance = AmapService.calculate_distance_haversine(
                origin['longitude'], origin['latitude'],
                destination['longitude'], destination['latitude']
            )
            method = 'haversine'
        
        if distance is None:
            return jsonify({
                'success': False,
                'message': '距离计算失败'
            }), 500
        
        return jsonify({
            'success': True,
            'distance': distance,
            'distance_text': AmapService.format_distance(distance),
            'method': method
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'距离计算失败: {str(e)}'
        }), 500


@bp.route('/my-location', methods=['GET'])
@jwt_required()
def get_my_location():
    """
    获取当前登录用户所属租户的位置信息
    
    返回:
    {
        "success": true,
        "tenant": {
            "id": 1,
            "name": "药店名称",
            "type": "PHARMACY",
            "address": "详细地址",
            "longitude": 116.470697,
            "latitude": 40.000565,
            "has_location": true  // 是否已设置坐标
        }
    }
    """
    try:
        current_user_id = get_jwt_identity()
        # JWT identity 是字符串，需要转换为整数
        try:
            user_id = int(current_user_id)
        except (TypeError, ValueError):
            return jsonify({
                'success': False,
                'message': '无效的用户ID'
            }), 400
        
        user = User.query.get(user_id)
        
        if not user or not user.tenant_id:
            return jsonify({
                'success': False,
                'message': '用户未关联租户'
            }), 400
        
        tenant = Tenant.query.get(user.tenant_id)
        
        if not tenant:
            return jsonify({
                'success': False,
                'message': '租户不存在'
            }), 404
        
        tenant_dict = tenant.to_dict()
        tenant_dict['has_location'] = (tenant.longitude is not None and 
                                        tenant.latitude is not None)
        
        return jsonify({
            'success': True,
            'tenant': tenant_dict
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'查询失败: {str(e)}'
        }), 500


@bp.route('/all-suppliers', methods=['GET'])
@jwt_required()
def get_all_suppliers():
    """
    获取所有活跃供应商列表（用于地图显示）
    如果供应商没有坐标，会尝试通过地址进行地理编码
    
    返回:
    {
        "success": true,
        "suppliers": [
            {
                "id": 1,
                "name": "供应商名称",
                "address": "供应商地址",
                "longitude": 116.480697,
                "latitude": 40.010565,
                "contact_person": "联系人",
                "contact_phone": "联系电话",
                "geocoded": true  // 是否通过地址动态获取的坐标
            },
            ...
        ],
        "total": 5,
        "geocode_failed": 2  // 地理编码失败的数量
    }
    """
    try:
        # 查询所有活跃供应商
        suppliers = Tenant.query.filter(
            Tenant.type == 'SUPPLIER',
            Tenant.is_active == True
        ).all()
        
        supplier_list = []
        geocode_failed_count = 0
        
        for supplier in suppliers:
            supplier_dict = supplier.to_dict()
            
            # 如果供应商没有坐标，尝试通过地址获取坐标
            if supplier.longitude is None or supplier.latitude is None:
                if supplier.address:
                    # 使用高德API进行地理编码
                    geocode_result = AmapService.geocode_address(supplier.address)
                    if geocode_result:
                        supplier_dict['longitude'] = geocode_result['longitude']
                        supplier_dict['latitude'] = geocode_result['latitude']
                        supplier_dict['geocoded'] = True  # 标记为动态获取的坐标
                    else:
                        # 地理编码失败，跳过该供应商
                        geocode_failed_count += 1
                        continue
                else:
                    # 没有地址信息，跳过该供应商
                    geocode_failed_count += 1
                    continue
            
            supplier_list.append(supplier_dict)
        
        return jsonify({
            'success': True,
            'suppliers': supplier_list,
            'total': len(supplier_list),
            'geocode_failed': geocode_failed_count
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'查询失败: {str(e)}'
        }), 500


@bp.route('/update-location', methods=['PUT'])
@jwt_required()
def update_my_location():
    """
    更新当前登录用户所属租户的位置信息
    
    请求体:
    {
        "longitude": 116.470697,
        "latitude": 40.000565
    }
    或
    {
        "address": "北京市朝阳区望京SOHO",
        "city": "北京市"  // 可选
    }
    
    返回:
    {
        "success": true,
        "tenant": {
            "id": 1,
            "name": "药店名称",
            "longitude": 116.470697,
            "latitude": 40.000565
        },
        "message": "位置更新成功"
    }
    """
    try:
        current_user_id = get_jwt_identity()
        # JWT identity 是字符串，需要转换为整数
        try:
            user_id = int(current_user_id)
        except (TypeError, ValueError):
            return jsonify({
                'success': False,
                'message': '无效的用户ID'
            }), 400
        
        user = User.query.get(user_id)
        
        if not user or not user.tenant_id:
            return jsonify({
                'success': False,
                'message': '用户未关联租户'
            }), 400
        
        tenant = Tenant.query.get(user.tenant_id)
        
        if not tenant:
            return jsonify({
                'success': False,
                'message': '租户不存在'
            }), 404
        
        data = request.get_json()
        
        # 方式1：直接提供经纬度
        if 'longitude' in data and 'latitude' in data:
            try:
                tenant.longitude = float(data['longitude'])
                tenant.latitude = float(data['latitude'])
            except (ValueError, TypeError):
                return jsonify({
                    'success': False,
                    'message': '经纬度格式错误，必须是数字'
                }), 400
        
        # 方式2：提供地址，自动转换为坐标
        elif 'address' in data:
            address = data['address']
            city = data.get('city')
            
            geocode_result = AmapService.geocode_address(address, city)
            
            if not geocode_result:
                return jsonify({
                    'success': False,
                    'message': f'无法解析地址: {address}'
                }), 400
            
            tenant.longitude = geocode_result['longitude']
            tenant.latitude = geocode_result['latitude']
        
        else:
            return jsonify({
                'success': False,
                'message': '请提供 longitude/latitude 或 address'
            }), 400
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'tenant': {
                'id': tenant.id,
                'name': tenant.name,
                'longitude': tenant.longitude,
                'latitude': tenant.latitude
            },
            'message': '位置更新成功'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'更新失败: {str(e)}'
        }), 500


@bp.route('/drug-suggestions', methods=['GET'])
@jwt_required()
def get_drug_suggestions():
    """
    获取药品候选项（根据关键词搜索有位置的供应商供应的药品）
    
    查询参数:
    - keyword: 搜索关键词（药品通用名或商品名）
    - limit: 返回结果数量限制（默认10）
    
    返回:
    {
        "success": true,
        "drugs": [
            {
                "generic_name": "阿莫西林胶囊",
                "brand_name": "阿莫西林",
                "specification": "0.25g*24粒",
                "supplier_count": 5  // 有库存的供应商数量
            },
            ...
        ]
    }
    """
    try:
        keyword = request.args.get('keyword', '').strip()
        limit = int(request.args.get('limit', 10))
        
        if not keyword:
            return jsonify({
                'success': True,
                'drugs': []
            })
        
        # 导入所需模型
        from models import Drug, InventoryItem, SupplyInfo
        from sqlalchemy import func, or_
        
        # 查询有位置且有库存的供应商的药品
        # 方式1: 通过 InventoryItem 查询（库存管理）
        inventory_query = db.session.query(
            Drug.generic_name,
            Drug.brand_name,
            Drug.specification,
            func.count(func.distinct(Tenant.id)).label('supplier_count')
        ).join(
            InventoryItem, Drug.id == InventoryItem.drug_id
        ).join(
            Tenant, InventoryItem.tenant_id == Tenant.id
        ).filter(
            or_(
                Drug.generic_name.like(f'%{keyword}%'),
                Drug.brand_name.like(f'%{keyword}%')
            ),
            Tenant.longitude.isnot(None),
            Tenant.latitude.isnot(None),
            InventoryItem.quantity > 0
        ).group_by(
            Drug.generic_name,
            Drug.brand_name,
            Drug.specification
        )
        
        # 方式2: 通过 SupplyInfo 查询（B2B平台）
        supply_query = db.session.query(
            Drug.generic_name,
            Drug.brand_name,
            Drug.specification,
            func.count(func.distinct(Tenant.id)).label('supplier_count')
        ).join(
            SupplyInfo, Drug.id == SupplyInfo.drug_id
        ).join(
            Tenant, SupplyInfo.tenant_id == Tenant.id
        ).filter(
            or_(
                Drug.generic_name.like(f'%{keyword}%'),
                Drug.brand_name.like(f'%{keyword}%')
            ),
            Tenant.longitude.isnot(None),
            Tenant.latitude.isnot(None),
            SupplyInfo.available_quantity > 0,
            SupplyInfo.status == 'ACTIVE'
        ).group_by(
            Drug.generic_name,
            Drug.brand_name,
            Drug.specification
        )
        
        # 合并两个查询结果
        inventory_results = inventory_query.limit(limit).all()
        supply_results = supply_query.limit(limit).all()
        
        # 去重并合并供应商数量
        drug_map = {}
        for result in inventory_results + supply_results:
            key = f"{result.generic_name}|{result.brand_name}|{result.specification}"
            if key in drug_map:
                # 如果已存在，累加供应商数量（去重）
                drug_map[key]['supplier_count'] = max(
                    drug_map[key]['supplier_count'],
                    result.supplier_count
                )
            else:
                drug_map[key] = {
                    'generic_name': result.generic_name,
                    'brand_name': result.brand_name,
                    'specification': result.specification,
                    'supplier_count': result.supplier_count
                }
        
        # 转换为列表并按供应商数量排序
        drugs = sorted(
            drug_map.values(),
            key=lambda x: x['supplier_count'],
            reverse=True
        )[:limit]
        
        return jsonify({
            'success': True,
            'drugs': drugs
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'查询失败: {str(e)}'
        }), 500
