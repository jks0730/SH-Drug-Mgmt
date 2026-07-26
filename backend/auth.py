from datetime import datetime, timedelta
import secrets
import string
import random

from flask import Blueprint, request, jsonify, current_app, g
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from flask_mail import Message
from sqlalchemy import or_
from werkzeug.security import generate_password_hash

from extensions import db, mail
from models import User
from audit import record_admin_action

bp = Blueprint('auth', __name__, url_prefix='/api/auth')

ALLOWED_ROLES = {'pharmacy', 'supplier', 'logistics', 'regulator', 'admin', 'unauth'}
CONTACT_CHANNELS = {'email', 'phone'}

# 临时存放验证码的字典（生产环境建议使用 Redis）
verification_codes = {}


def verification_key(purpose: str, channel: str, contact: str) -> str:
    normalized_contact = normalize_email(contact) if channel == 'email' else normalize_phone(contact)
    return f'{purpose}:{channel}:{normalized_contact}'


def generate_verification_code() -> str:
    return ''.join(secrets.choice(string.digits) for _ in range(6))


def normalize_email(email: str) -> str:
    return (email or '').strip().lower()


def normalize_phone(phone: str) -> str:
    digits = ''.join(ch for ch in (phone or '') if ch.isdigit())
    return digits


def validate_password_strength(password: str):
    password = password or ''
    errors = []
    if len(password) < 8:
        errors.append('密码长度至少8位')
    if not any(ch.islower() for ch in password):
        errors.append('至少包含一个小写字母')
    if not any(ch.isupper() for ch in password):
        errors.append('至少包含一个大写字母')
    if not any(ch.isdigit() for ch in password):
        errors.append('至少包含一个数字')
    return errors


def find_user_by_identifier(identifier: str):
    if not identifier:
        return None
    ident = identifier.strip()
    return User.query.filter(
        or_(
            User.username == ident,
            User.email == normalize_email(ident),
            User.phone == normalize_phone(ident)
        )
    ).first()


def get_authenticated_user():
    identity = get_jwt_identity()
    try:
        user_id = int(identity)
    except (TypeError, ValueError):
        return None
    return User.query.get(user_id)


def ensure_admin(user: User):
    return user and user.role == 'admin'


@bp.route('/send-email-code', methods=['POST'])
def send_email_code():
    """发送邮箱验证码"""
    data = request.get_json() or {}
    email = data.get('email', '').strip()
    
    # 1. 校验邮箱不能为空
    if not email:
        return jsonify({'msg': '邮箱不能为空'}), 400
    
    # 2. 简单的邮箱格式验证
    if '@' not in email or '.' not in email.split('@')[-1]:
        return jsonify({'msg': '邮箱格式不正确'}), 400
    
    # 3. 生成 6 位随机验证码
    code = str(random.randint(100000, 999999))
    
    # 4. 构造邮件内容
    msg = Message(
        subject='【SH-Drug-Mgmt】注册验证码',
        recipients=[email],
        body=f'您的注册验证码是：{code}，请在 5 分钟内完成注册。'
    )
    
    try:
        # 5. 发送邮件
        mail.send(msg)
        
        # 6. 存储验证码（带过期时间）
        verification_codes[email] = {
            'code': code,
            'expires_at': datetime.utcnow() + timedelta(minutes=5)
        }
        
        current_app.logger.info(f'已发送验证码给邮箱: {email}')
        
        # 在开发环境下返回验证码便于测试
        response = {'msg': '验证码发送成功'}
        if current_app.config.get('DEBUG'):
            response['debug_code'] = code
        
        return jsonify(response), 200
        
    except Exception as e:
        current_app.logger.error(f'邮件发送失败: {e}')
        return jsonify({'msg': '发送失败，请检查邮箱地址是否正确或稍后重试'}), 500


@bp.route('/verify-email-code', methods=['POST'])
def verify_email_code():
    """验证邮箱验证码"""
    data = request.get_json() or {}
    email = data.get('email', '').strip()
    code = data.get('code', '').strip()
    
    if not email or not code:
        return jsonify({'msg': '邮箱和验证码不能为空'}), 400
    
    # 检查验证码是否存在
    stored = verification_codes.get(email)
    if not stored:
        return jsonify({'msg': '验证码不存在或已过期，请重新获取'}), 400
    
    # 检查是否过期
    if datetime.utcnow() > stored['expires_at']:
        del verification_codes[email]
        return jsonify({'msg': '验证码已过期，请重新获取'}), 400
    
    # 验证码比对
    if stored['code'] != code:
        return jsonify({'msg': '验证码错误'}), 400
    
    # 验证成功，删除已使用的验证码
    del verification_codes[email]
    
    return jsonify({'msg': '验证成功'}), 200


@bp.route('/send-reset-code', methods=['POST'])
def send_reset_code():
    data = request.get_json() or {}
    identifier = data.get('identifier')
    channel = (data.get('channel') or '').lower()
    contact_raw = data.get('contact') or ''

    if not all([identifier, channel, contact_raw]):
        return jsonify({'msg': 'identifier, channel and contact are required'}), 400
    if channel not in CONTACT_CHANNELS:
        return jsonify({'msg': 'channel must be email or phone'}), 400

    user = find_user_by_identifier(identifier)
    if not user:
        return jsonify({'msg': '用户不存在'}), 404

    expected = normalize_email(user.email) if channel == 'email' else normalize_phone(user.phone or '')
    provided = normalize_email(contact_raw) if channel == 'email' else normalize_phone(contact_raw)
    if not expected:
        return jsonify({'msg': f'当前账户未绑定{channel}'}), 400
    if expected != provided:
        return jsonify({'msg': '绑定信息与账户不匹配'}), 400

    code = generate_verification_code()
    verification_codes[verification_key('reset_password', channel, provided)] = {
        'code': code,
        'user_id': user.id,
        'expires_at': datetime.utcnow() + timedelta(minutes=10)
    }

    if channel == 'email':
        try:
            mail.send(Message(
                subject='SH-Drug-Mgmt 密码重置验证码',
                recipients=[provided],
                body=f'您的密码重置验证码是：{code}，10分钟内有效。'
            ))
        except Exception as e:
            current_app.logger.error(f'Password reset email failed: {e}')
            return jsonify({'msg': '验证码发送失败，请稍后重试'}), 500
    else:
        current_app.logger.info(f'Password reset SMS code for {provided}: {code}')

    response = {'msg': '验证码已发送，有效期10分钟', 'expires_in': 600}
    if current_app.config.get('DEBUG') or current_app.config.get('TESTING'):
        response['debug_code'] = code
    return jsonify(response), 200


@bp.before_request
def enforce_reset_password_code():
    if request.endpoint != 'auth.reset_password':
        return None

    data = request.get_json(silent=True) or {}
    identifier = data.get('identifier')
    channel = (data.get('channel') or '').lower()
    contact_raw = data.get('contact') or ''
    code = (data.get('code') or '').strip()

    if not all([identifier, channel, contact_raw, code]):
        return jsonify({'msg': 'identifier, channel, contact and code are required'}), 400
    if channel not in CONTACT_CHANNELS:
        return jsonify({'msg': 'channel must be email or phone'}), 400

    user = find_user_by_identifier(identifier)
    if not user:
        return jsonify({'msg': '用户不存在'}), 404

    expected = normalize_email(user.email) if channel == 'email' else normalize_phone(user.phone or '')
    provided = normalize_email(contact_raw) if channel == 'email' else normalize_phone(contact_raw)
    if expected != provided:
        return jsonify({'msg': '绑定信息与账户不匹配'}), 400

    code_key = verification_key('reset_password', channel, provided)
    stored_code = verification_codes.get(code_key)
    if not stored_code:
        return jsonify({'msg': '验证码不存在或已过期，请重新获取'}), 400
    if datetime.utcnow() > stored_code['expires_at']:
        verification_codes.pop(code_key, None)
        return jsonify({'msg': '验证码已过期，请重新获取'}), 400
    if stored_code.get('user_id') != user.id or stored_code.get('code') != code:
        return jsonify({'msg': '验证码错误'}), 400

    g.reset_password_code_key = code_key
    return None


@bp.after_request
def consume_reset_password_code(response):
    if request.endpoint == 'auth.reset_password' and response.status_code < 400:
        code_key = getattr(g, 'reset_password_code_key', None)
        if code_key:
            verification_codes.pop(code_key, None)
    return response


@bp.route('/register', methods=['POST'])
def register():
    data = request.get_json() or {}
    username = (data.get('username') or '').strip()
    email_raw = data.get('email') or ''
    email = normalize_email(email_raw)
    phone_raw = data.get('phone') or ''
    phone = normalize_phone(phone_raw)
    password = data.get('password')
    role = 'unauth'

    if not username or not email or not password:
        return jsonify({'msg': '用户名、邮箱和密码均为必填项'}), 400

    if phone and (len(phone) < 6 or len(phone) > 20):
        return jsonify({'msg': '手机号格式不正确'}), 400

    password_errors = validate_password_strength(password)
    if password_errors:
        return jsonify({'msg': '密码不符合安全策略', 'errors': password_errors}), 400

    duplicate_filters = [User.username == username, User.email == email]
    if phone:
        duplicate_filters.append(User.phone == phone)

    if User.query.filter(or_(*duplicate_filters)).first():
        return jsonify({'msg': '用户名、邮箱或手机号已存在'}), 400

    user = User(username=username, email=email, phone=phone or None, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    return jsonify({'msg': 'user created', 'user': user.to_dict()}), 201

@bp.route('/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    identifier = data.get('username')
    password = data.get('password')

    if not identifier or not password:
        return jsonify({'msg': 'username and password are required'}), 400

    user = find_user_by_identifier(identifier)
    if not user or not user.check_password(password):
        return jsonify({'msg': 'bad username or password'}), 401
    if not user.is_active:
        return jsonify({'msg': '账户已被禁用'}), 403

    # 更新最后登录时间
    user.last_login_at = datetime.utcnow()
    db.session.commit()

    access_token = create_access_token(identity=str(user.id))
    return jsonify({
        'access_token': access_token, 
        'user': user.to_dict(include_relations=True)
    })

@bp.route('/me', methods=['GET'])
@jwt_required()
def me():
    user = get_authenticated_user()
    if not user:
        return jsonify({'msg': 'user not found'}), 404
    # 返回包含关联关系的用户信息（包含 tenant 与 enterprise_certification）
    return jsonify({'user': user.to_dict(include_relations=True)})


@bp.route('/change-password', methods=['POST'])
@jwt_required()
def change_password():
    user = get_authenticated_user()
    if not user:
        return jsonify({'msg': 'user not found'}), 404

    data = request.get_json() or {}
    old_password = data.get('old_password')
    new_password = data.get('new_password')

    if not old_password or not new_password:
        return jsonify({'msg': 'old_password and new_password are required'}), 400

    if not user.check_password(old_password):
        return jsonify({'msg': '旧密码验证失败'}), 400

    if old_password == new_password:
        return jsonify({'msg': '新密码不能与旧密码相同'}), 400

    password_errors = validate_password_strength(new_password)
    if password_errors:
        return jsonify({'msg': '新密码不符合安全策略', 'errors': password_errors}), 400

    user.set_password(new_password)
    db.session.commit()

    return jsonify({'msg': '密码修改成功，请重新登录'}), 200


@bp.route('/reset-password', methods=['POST'])
def reset_password():
    """简化版找回密码：通过账号和联系方式直接验证并重置密码"""
    data = request.get_json() or {}
    identifier = data.get('identifier')
    channel = (data.get('channel') or '').lower()
    contact_value_raw = data.get('contact') or ''
    new_password = data.get('newPassword') or data.get('new_password')  # 兼容两种参数名

    if not all([identifier, channel, contact_value_raw, new_password]):
        return jsonify({'msg': 'identifier, channel, contact, newPassword are required'}), 400

    if channel not in CONTACT_CHANNELS:
        return jsonify({'msg': 'channel must be email or phone'}), 400

    user = find_user_by_identifier(identifier)
    if not user:
        return jsonify({'msg': '用户不存在'}), 404

    expected = normalize_email(user.email) if channel == 'email' else normalize_phone(user.phone or '')
    provided = normalize_email(contact_value_raw) if channel == 'email' else normalize_phone(contact_value_raw)

    if not expected:
        return jsonify({'msg': f'当前账户未绑定{channel}，无法使用该方式找回密码'}), 400

    if expected != provided:
        return jsonify({'msg': '绑定信息与账户不匹配'}), 400

    password_errors = validate_password_strength(new_password)
    if password_errors:
        return jsonify({'msg': '新密码不符合安全策略', 'errors': password_errors}), 400

    user.set_password(new_password)
    db.session.commit()

    current_app.logger.info(f'Password reset successfully for user {user.username} via {channel}')
    return jsonify({'msg': '密码已重置，请使用新密码登录'}), 200


@bp.route('/admin/reset-user-password', methods=['POST'])
@jwt_required()
def admin_reset_user_password():
    admin_user = get_authenticated_user()
    if not ensure_admin(admin_user):
        return jsonify({'msg': '仅管理员可执行此操作'}), 403

    data = request.get_json() or {}
    user_id = data.get('user_id')
    identifier = data.get('identifier')
    new_password = data.get('new_password')

    if not new_password or not (user_id or identifier):
        return jsonify({'msg': 'user_id/identifier 与 new_password 为必填项'}), 400

    target_user = None
    if user_id is not None:
        try:
            target_user = User.query.get(int(user_id))
        except (TypeError, ValueError):
            return jsonify({'msg': 'user_id 必须为整数'}), 400

    if not target_user and identifier:
        target_user = find_user_by_identifier(identifier)

    if not target_user:
        return jsonify({'msg': '目标用户不存在'}), 404

    if target_user.id == admin_user.id:
        return jsonify({'msg': '无法通过此接口重置自身密码'}), 400

    password_errors = validate_password_strength(new_password)
    if password_errors:
        return jsonify({'msg': '新密码不符合安全策略', 'errors': password_errors}), 400

    target_user.set_password(new_password)
    target_user.updated_at = datetime.utcnow()
    db.session.flush()

    record_admin_action(
        admin_user,
        'reset_user_password',
        target_user_id=target_user.id,
        resource_type='user',
        resource_id=target_user.id,
        details={'identifier_used': identifier or user_id},
    )

    db.session.commit()

    current_app.logger.info('Admin %s reset password for user %s', admin_user.username, target_user.username)

    return jsonify({'msg': '用户密码已由管理员重置'}), 200
