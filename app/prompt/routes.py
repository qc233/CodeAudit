from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app import db
from app.models.model import Prompt, PromptLike
from app.models.result import Result

prompt_bp = Blueprint('prompt', __name__)


@prompt_bp.route('/', methods=['POST'])
@jwt_required()
def create_prompt():
    current_user = get_jwt_identity()
    data = request.get_json()
    prompt = Prompt(
        creator_id=current_user,
        name=data['name'],
        content=data['content'],
        description=data.get('description', ''),
        tags=','.join(data.get('tags', [])),
        is_public=data.get('is_public', False),
        model=data.get('model', 'gpt-4'),
        lang=data.get('lang', 'en'),
        forked_from=data.get('forked_from')
    )
    db.session.add(prompt)
    db.session.commit()
    return jsonify(Result.success(None)), 201

@prompt_bp.route('/{prompt_id}', methods=['PUT'])
@jwt_required()
def update_prompt(prompt_id):
    current_user = get_jwt_identity()
    prompt = Prompt.query.get_or_404(prompt_id)
    if prompt.creator_id != current_user:
        return jsonify(Result.fail('Unauthorized')), 403

    data = request.get_json()
    prompt.name = data.get('name', prompt.name)
    prompt.content = data.get('content', prompt.content)
    prompt.description = data.get('description', prompt.description)
    prompt.tags = ','.join(data.get('tags', prompt.tags.split(',')))
    prompt.is_public = data.get('is_public', prompt.is_public)
    prompt.model = data.get('model', prompt.model)
    prompt.lang = data.get('lang', prompt.lang)
    db.session.commit()
    return jsonify(Result.success(None)), 200

@prompt_bp.route('/{prompt_id}', methods=['DELETE'])
@jwt_required()
def delete_prompt(prompt_id):
    current_user = get_jwt_identity()
    prompt = Prompt.query.get_or_404(prompt_id)
    if prompt.creator_id != current_user:
        return jsonify(Result.fail('Unauthorized')), 403
    db.session.delete(prompt)
    db.session.commit()
    return jsonify(Result.success(None)), 200

@prompt_bp.route('/{prompt_id}', methods=['GET'])
@jwt_required()
def get_prompt(prompt_id):
    current_user = get_jwt_identity()
    prompt = Prompt.query.get_or_404(prompt_id)
    if not prompt.is_public and prompt.creator_id != current_user:
        return jsonify(Result.fail('Unauthorized')), 403
    return jsonify(Result.success({
        'id': prompt.id,
        'name': prompt.name,
        'content': prompt.content,
        'description': prompt.description,
        'tags': prompt.tags.split(','),
        'is_public': prompt.is_public,
        'model': prompt.model,
        'lang': prompt.lang,
        'creator_id': prompt.creator_id,
        'created_at': prompt.created_at.isoformat(),
        'used_count': prompt.used_count,
        'like_count': prompt.like_count,
        'forked_from': prompt.forked_from
    })), 200

@prompt_bp.route('/public', methods=['GET'])
def list_public_prompts():
    page = int(request.args.get('page', 1))
    size = int(request.args.get('size', 9))
    keyword = request.args.get('q', '')
    tag = request.args.get('tag', [])

    query = Prompt.query.filter_by(is_public=True)
    if keyword:
        query = query.filter(Prompt.description.ilike(f'%{keyword}%'))
    if tag:
        query = query.filter(Prompt.tags.like(f'%{tag}%'))

    pagination = query.order_by(Prompt.created_at.desc()).paginate(page=page, per_page=size)

    if not pagination.items:
        return jsonify(Result.fail('No results')), 200

    prompts = [{
        'id': p.id,
        'name': p.name,
        'description': p.description,
        'content': p.content,
        'tags': p.tags.split(','),
        'like_count': p.like_count,
        'used_count': p.used_count
    } for p in pagination.items]

    return jsonify(Result.success({
        'total': pagination.total,
        'prompts': prompts
    }))

@prompt_bp.route('/like/<prompt_id>', methods=['GET'])
@jwt_required()
def like_prompt(prompt_id):
    current_user = get_jwt_identity()
    existing = PromptLike.query.filter_by(user_id=current_user, prompt_id=prompt_id).first()
    if existing:
        return jsonify(Result.fail('Already liked')), 200
    like = PromptLike(user_id=current_user, prompt_id=prompt_id)
    db.session.add(like)
    Prompt.query.get(prompt_id).like_count += 1
    db.session.commit()
    return jsonify(Result.success(None)), 200

@prompt_bp.route('/unlike/<prompt_id>', methods=['GET'])
@jwt_required()
def unlike_prompt(prompt_id):
    current_user = get_jwt_identity()
    like = PromptLike.query.filter_by(user_id=current_user, prompt_id=prompt_id).first_or_404()
    db.session.delete(like)
    Prompt.query.get(prompt_id).like_count -= 1
    db.session.commit()
    return jsonify(Result.success(None)), 200

@prompt_bp.route('/mine', methods=['GET'])
@jwt_required()
def get_self_prompt():
    current_user = get_jwt_identity()

    page = int(request.args.get('page', 1))
    size = int(request.args.get('size', 50))

    pagination = (Prompt.query.filter_by(creator_id=current_user).order_by(Prompt.created_at.desc())
     .paginate(page=page, per_page=size))

    prompts = [{
        'id': p.id,
        'name': p.name,
        'description': p.description,
        'content': p.content,
        'tags': p.tags.split(','),
        'like_count': p.like_count,
        'used_count': p.used_count
    } for p in pagination.items]

    return jsonify(Result.success({
        'total': pagination.total,
        'prompts': prompts
    }))


@prompt_bp.route('/<prompt_id>/fork', methods=['POST'])
@jwt_required()
def fork_prompt(prompt_id):
    current_user = get_jwt_identity()

    target = Prompt.query.filter_by(id=prompt_id).first_or_404()

    prompt = Prompt(
        creator_id=current_user,
        name=target['name'],
        content=target['content'],
        description=target.get('description', ''),
        tags=','.join(target.get('tags', [])),
        is_public=False,
        model=target.get('model', 'gpt-4'),
        lang=target.get('lang', 'en'),
    )
    db.session.add(prompt)
    db.session.commit()

    Prompt.create(current_user)
    return jsonify(Result.success(None)), 200