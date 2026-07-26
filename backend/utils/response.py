from flask import jsonify


DEFAULT_SUCCESS_MESSAGE = '操作成功'
DEFAULT_ERROR_MESSAGE = '操作失败'


def success_response(data=None, msg=DEFAULT_SUCCESS_MESSAGE, status_code=200, **extra):
    body = {
        'success': True,
        'msg': msg,
        'data': data,
    }
    body.update(extra)
    return jsonify(body), status_code


def error_response(msg=DEFAULT_ERROR_MESSAGE, status_code=400, data=None, **extra):
    body = {
        'success': False,
        'msg': msg,
        'data': data,
    }
    body.update(extra)
    return jsonify(body), status_code


def normalize_json_body(body, status_code=200):
    if not isinstance(body, dict):
        return {
            'success': 200 <= status_code < 400,
            'msg': DEFAULT_SUCCESS_MESSAGE if 200 <= status_code < 400 else DEFAULT_ERROR_MESSAGE,
            'data': body,
        }

    if isinstance(body.get('success'), bool) and 'msg' in body and 'data' in body:
        return body

    success = body.get('success')
    if not isinstance(success, bool):
        success = 200 <= status_code < 400

    msg = (
        body.get('msg')
        or body.get('message')
        or body.get('error')
        or (DEFAULT_SUCCESS_MESSAGE if success else DEFAULT_ERROR_MESSAGE)
    )

    if 'data' in body:
        data = body.get('data')
    else:
        data = {
            key: value
            for key, value in body.items()
            if key not in {'success', 'msg', 'message', 'error'}
        }
        if not data:
            data = None

    normalized = {
        'success': success,
        'msg': msg,
        'data': data,
    }

    for key, value in body.items():
        if key not in normalized and key not in {'message'}:
            normalized[key] = value

    return normalized
