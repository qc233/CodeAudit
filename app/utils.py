from functools import wraps
from flask import jsonify
from flask_jwt_extended import verify_jwt_in_request, get_jwt

from app.models.result import Result
from app.models.user import User


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        # 先验证JWT是否存在和有效
        verify_jwt_in_request()
        role = User.query.filter_by(id=get_jwt()['sub']).first().role
        if role != 'admin':
            return jsonify(Result.fail('Access Denied')), 200
        return fn(*args, **kwargs)
    return wrapper
