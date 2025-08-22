from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

api_bp = Blueprint('api', __name__)

@api_bp.route('/hello', methods=['GET'])
@jwt_required()
def hello():
    user_id = get_jwt_identity()
    return jsonify(message=f"Hello User {user_id}")
