import time

from flask import Blueprint, request, jsonify, Response, stream_with_context
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.audit import SYSTEM_PROMPT
from app.models.auditer import OllamaAudit, OpenaiAudit
from app.models.model import LLMModel, Prompt
from app.models.result import Result, AuditRecord

from app import db
from app.models.user import User

audit_bp = Blueprint('audit', __name__)


@audit_bp.route('/analyze', methods=['POST'])
@jwt_required()
def chat():
    data = request.get_json()
    audit_id = data['model']
    prompt_id = data['prompt']

    model_entity: LLMModel = LLMModel.query.filter_by(id=audit_id).first_or_404()
    prompt_entity: Prompt = Prompt.query.filter_by(id=prompt_id).first_or_404()
    user_entity: User = User.query.filter_by(id=get_jwt_identity()).first_or_404()

    if user_entity.point < 0:
        return jsonify(Result.fail('余额不足'))

    audit = None
    match model_entity.provider:
        case 'ollama' | 'vllm':
            audit = OllamaAudit(model_entity.name)
        case 'openai':
            audit = OpenaiAudit(model_entity.name, model_entity.endpoint_url)

    if audit is None:
        return jsonify(Result.fail('无效的ID'))

    # 开始时间
    start_time = time.time()
    output_log = []

    def generate():
        try:
            for chunk in audit.chat_stream(SYSTEM_PROMPT + prompt_entity.content, data['code']):
                output_log.append(chunk)
                yield chunk
        finally:
            duration = time.time() - start_time
            full_content = ''.join(output_log)
            print(f"[审计日志] 耗时: {duration:.2f}s, 返回内容长度: {len(full_content)}")
            # 你也可以写入数据库或文件：
            db.session.add(AuditRecord(
                model_name=model_entity.name,
                code=data['code'],
                user_id = get_jwt_identity(),
                cost_time=duration,
                result=full_content,
                token = int((len(data['code']) + len(full_content))/2.5),
            ))

            used = model_entity.used_count
            model_entity.speed = model_entity.speed * used / (used + 1) + len(full_content) / (used + 1) * duration * 2.5
            model_entity.used_count +=  1
            user_entity.point -= model_entity.price_per_token * int((len(data['code']) + len(full_content))/2.5)
            db.session.commit()

    return Response(stream_with_context(generate()), content_type="text/event-stream")

@audit_bp.route('/models', methods=['get'])
def get_models():
    page = request.args.get('page', 1, type=int)
    size = request.args.get('size', 10, type=int)

    models = LLMModel.query.paginate(page=page, per_page=size, error_out=False)
    result = {
        'code': 0,
        'data': [model.to_dict() for model in models.items],  # 转换每个模型为字典
        'msg': {
            'total': models.total,  # 总记录数
            'pages': models.pages,  # 总页数
            'current_page': page,  # 当前页
            'per_page': size,  # 每页显示记录数
        }
    }
    return jsonify(result), 200

# 修改模型
@audit_bp.route('/model/<int:model_id>', methods=['PUT'])
def edit_llm_model(model_id):
    model = LLMModel.query.get_or_404(model_id)
    data = request.get_json()

    model.name = data.get('name', model.name)
    model.provider = data.get('provider', model.provider)
    model.endpoint_url = data.get('endpoint_url', model.endpoint_url)
    model.param_size = data.get('param_size', model.param_size)
    model.price_per_token = data.get('price_per_token', model.price_per_token)
    model.model_type = data.get('model_type', model.model_type)

    try:
        db.session.commit()
        return jsonify(Result.success(None)), 200
    except Exception as e:
        db.session.rollback()
        return jsonify(Result.fail(f'修改失败: {e}')), 200

# 添加模型
@audit_bp.route('/model', methods=['POST'])
def add_llm_model():
    data = request.get_json()

    # 获取数据并创建模型
    name = data.get('name')
    provider = data.get('provider')
    endpoint_url = data.get('endpoint_url')
    param_size = data.get('param_size')
    price_per_token = data.get('price_per_token')
    model_type = data.get('model_type')

    new_model = LLMModel(name, provider, param_size, price_per_token, model_type, endpoint_url=endpoint_url)

    try:
        db.session.add(new_model)
        db.session.commit()
        return jsonify(Result.success(None)), 200
    except Exception as e:
        db.session.rollback()
        return jsonify(Result.fail(f'添加失败: {e}')), 200

# 禁用或恢复模型
@audit_bp.route('/model/<int:id>/status', methods=['PUT'])
def toggle_model_status(model_id):
    model = LLMModel.query.get_or_404(model_id)

    model.is_active = not model.is_active

    try:
        db.session.commit()
        return jsonify(Result.success(None)), 200
    except Exception as e:
        db.session.rollback()
        return jsonify(Result.fail(f'操作失败: {e}')), 200
