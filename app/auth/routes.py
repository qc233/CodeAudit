import platform
import time

import psutil
from flask import Blueprint, request, jsonify, Response
from sqlalchemy import func

from app.extensions import db, blacklist
from app.models.model import LLMModel, Prompt
from app.models.result import Result, AuditRecord
from app.models.user import User
from flask_jwt_extended import create_access_token, create_refresh_token, jwt_required, get_jwt_identity

from app.utils import admin_required

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    user = User(username=data['username'], role='user')  # 可指定角色
    user.set_password(data['password'])
    db.session.add(user)
    db.session.commit()
    return jsonify(Result.success(None)), 200

@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    user = User.query.filter_by(username=data['username']).first()
    if user and user.check_password(data['password']):
        access_token = create_access_token(identity=str(user.id))
        refresh_token = create_refresh_token(identity=str(user.id))
        return jsonify(Result.success(data={'access': access_token, 'refresh': refresh_token})), 200
    return jsonify(Result.fail('用户名或密码错误！')), 200

@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)  # 必须用refresh token
def refresh():
    identity = get_jwt_identity()
    access_token = create_access_token(identity=identity)
    return jsonify(Result.success( access_token)), 200

from flask_jwt_extended import get_jwt, jwt_required

@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    jti = get_jwt()['jti']  # 获取 token 的唯一标识
    blacklist.add(jti)
    return jsonify(Result.success(None)), 200

@auth_bp.route('/logout_refresh', methods=['POST'])
@jwt_required(refresh=True)
def logout_refresh():
    jti = get_jwt()['jti']
    blacklist.add(jti)
    return jsonify(Result.success(None)), 200

@auth_bp.route('/user', methods=['GET'])
@jwt_required()
def user_info():
    current_user = get_jwt_identity()
    user = User.query.filter_by(id=current_user).first_or_404()
    if user is None:
        return Response(Result.fail('无效用户')), 200
    else:
        print({
            'username': user.username,
            'role': user.role,
        })
        return jsonify(Result.success({
            'username': user.username,
            'role': user.role,
            'point': user.point,
        })), 200

@auth_bp.route('/password', methods=['put'])
@jwt_required()
def password():
    current_user = get_jwt_identity()
    data = request.get_json()
    user = User.query.filter_by(id=current_user).first_or_404()
    if user is None:
        return Response(Result.fail('无效用户')), 200
    else:
        user.set_password(data['password'])
        return jsonify(Result.success(None)), 200


@auth_bp.route('/users', methods=['GET'])
@admin_required
def get_users():
    page = request.args.get('page', 1, type=int)
    size = request.args.get('size', 10, type=int)
    users = User.query.paginate(page=page, per_page=size, error_out=False)
    result = {
        'code': 0,
        'data': [model.to_dict() for model in users.items],  # 转换每个模型为字典
        'msg': {
            'total': users.total,  # 总记录数
            'pages': users.pages,  # 总页数
            'current_page': page,  # 当前页
            'per_page': size,  # 每页显示记录数
        }
    }
    return jsonify(result), 200


@auth_bp.route('/record', methods=['GET'])
@jwt_required()
def get_record():
    page = request.args.get('page', 1, type=int)
    size = request.args.get('size', 10, type=int)
    records = AuditRecord.query.filter_by(id=get_jwt_identity()).paginate(page=page, per_page=size, error_out=False)
    result = {
        'code': 0,
        'data': [model.to_dict() for model in records.items],
        'msg': 'OK'
    }

    return jsonify(result), 200


@auth_bp.route('/rate', methods=['PUT'])
@jwt_required()
def put_rate():
    record_id = request.json.get('id')
    rate = request.json.get('rate')
    current_user = get_jwt_identity()

    record: AuditRecord = AuditRecord.query.filter_by(id=record_id).first()
    if int(record.user_id) != int(current_user):
        return jsonify(Result.fail('Access Denied')), 403
    record.rate = rate
    model = LLMModel.query.filter_by(id=int(record_id)).first()
    db.session.commit()
    avg = db.session.query(func.avg(AuditRecord.rate)).filter(AuditRecord.model_name == record.model_name).scalar()
    model.rate = avg
    db.session.commit()
    return jsonify(Result.success(None)), 200

@auth_bp.route('/dashboard_info', methods=['GET'])
@admin_required
def dashboard_info():
    # 1. 系统信息
    if platform.system() == 'Windows':
        cpu_load = psutil.cpu_percent(interval=1)  # 获取 CPU 使用率
    else:
        cpu_load = psutil.getloadavg()[0]  # 1分钟平均负载 # 1分钟平均负载
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage('/')
    boot_time = time.time() - psutil.boot_time()

    # 2. 数据库信息
    model_count = len(LLMModel.query.all())
    user_count = len(User.query.all())
    prompt_count = len(Prompt.query.all())
    record_count = len(AuditRecord.query.all())

    data = {
        "system": {
            "cpu_load": round(cpu_load, 2),
            "memory": {
                "total": memory.total,
                "used": memory.used,
                "percent": memory.percent
            },
            "disk": {
                "total": disk.total,
                "used": disk.used,
                "percent": disk.percent
            },
            "uptime_seconds": int(boot_time)
        },
        "database": {
            "model": model_count,
            "user_count": user_count,
            "prompt": prompt_count,
            "record": record_count,
        }
    }

    return jsonify(Result.success(data))