from functools import wraps
from typing import Any, Callable, Iterable

from flask import current_app, jsonify
from flask_jwt_extended import get_jwt_identity

from models import User


BUYER_ALLOWED_ROLES = frozenset({'pharmacy', 'supplier', 'admin'})
SUPPLIER_ALLOWED_ROLES = frozenset({'supplier', 'admin'})


def _safe_log(level, message, *args):
    """Log only when Flask application context is available."""
    try:
        logger = current_app.logger
    except RuntimeError:
        return

    log_method = getattr(logger, level, None)
    if callable(log_method):
        log_method(message, *args)


def get_authenticated_user():
    """Return current authenticated user from JWT identity."""
    identity = get_jwt_identity()
    if not identity:
        _safe_log("warning", "Missing JWT identity")
        return None

    try:
        user_id = int(identity)
    except (TypeError, ValueError):
        _safe_log("error", "Failed to parse JWT identity: %s (type=%s)", identity, type(identity))
        return None

    user = User.query.get(user_id)
    if not user:
        _safe_log("error", "User not found by JWT identity: %s", user_id)
        return None

    if not getattr(user, 'is_active', True):
        _safe_log("warning", "Inactive user blocked by JWT identity: %s", user_id)
        return None

    _safe_log("info", "Authenticated user loaded: id=%s username=%s role=%s", user.id, user.username, user.role)
    return user


def require_roles(allowed_roles: Iterable[str], forbidden_message: str):
    """Return a decorator that enforces user role membership."""
    allowed = set(allowed_roles)

    def decorator(func: Callable[..., Any]):
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any):
            user = get_authenticated_user()
            if not user:
                return jsonify({'msg': '用户未登录'}), 401
            if user.role not in allowed:
                return jsonify({'msg': forbidden_message}), 403
            return func(user, *args, **kwargs)

        return wrapper

    return decorator


def require_buyer_role(func):
    """Decorator: requires pharmacy/supplier/admin roles."""
    return require_roles(BUYER_ALLOWED_ROLES, '权限不足，需要药店或供应商角色')(func)


def require_supplier_role(func):
    """Decorator: requires supplier/admin roles."""
    return require_roles(SUPPLIER_ALLOWED_ROLES, '权限不足，需要供应商角色')(func)


__all__ = [
    'BUYER_ALLOWED_ROLES',
    'SUPPLIER_ALLOWED_ROLES',
    'get_authenticated_user',
    'require_roles',
    'require_buyer_role',
    'require_supplier_role',
]