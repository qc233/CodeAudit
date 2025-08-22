from pygments.lexer import default

from app.extensions import db
from datetime import datetime

class LLMModel(db.Model):
    __tablename__ = 'model'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)       # 模型名，比如 llama2-7b
    provider = db.Column(db.String(50), nullable=False)                 # 接入方式，比如 ollama / vllm / openai
    param_size = db.Column(db.String(20), nullable=True)                # 参数量，比如 7B / 13B
    price_per_token = db.Column(db.Integer, nullable=False, default=0)  # 定价，比如 10 point / token
    endpoint_url = db.Column(db.String(255), nullable=True)             # 接口地址
    model_type = db.Column(db.String(50), nullable=True)                # 类型：chat / completion / code / embedding
    is_active = db.Column(db.Boolean, default=True)                     # 是否启用
    used_count = db.Column(db.Integer, default=0)                       # 使用次数
    description = db.Column(db.Text, nullable=True)                     # 描述
    speed = db.Column(db.Float, nullable=False, default=0)              # 生成速度
    rate = db.Column(db.Float, nullable=False, default=5)               # 评分
    cost = db.Column(db.Float, nullable=False, default=0)               # 资源消耗
    created_at = db.Column(db.DateTime, default=datetime.utcnow)        # 创建时间
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)  # 更新时间

    def __init__(self, name, provider, param_size=None, price_per_token=0, model_type=None, endpoint_url=None, description=None):
        self.name = name
        self.provider = provider
        self.param_size = param_size
        self.price_per_token = price_per_token
        self.model_type = model_type
        self.endpoint_url = endpoint_url
        self.description = description

    def to_dict(self):
        """返回可序列化的字典"""
        return {
            "id": self.id,
            "name": self.name,
            "provider": self.provider,
            "param_size": self.param_size,
            "speed": self.speed,
            "used_count": self.used_count,
            "rate": self.rate,
            "price_per_token": self.price_per_token,
            "endpoint_url": self.endpoint_url,
            "model_type": self.model_type,
            "is_active": self.is_active,
            "description": self.description,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }

    def __repr__(self):
        return f'<LLMModel {self.name}>'


class Prompt(db.Model):
    __tablename__ = 'prompt'

    id = db.Column(db.Integer, primary_key=True)
    creator_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False, unique=True)
    content = db.Column(db.Text, nullable=False)
    description = db.Column(db.String(255), nullable=False)
    tags = db.Column(db.String(255), default="")  # 多个标签用逗号分隔
    is_public = db.Column(db.Boolean, default=False)
    model = db.Column(db.String(64), default="")              # 对应模型，如 GPT-4
    lang = db.Column(db.String(10), default='zh') # 提示词语言
    used_count = db.Column(db.Integer, default=0)
    like_count = db.Column(db.Integer, default=0)
    forked_from = db.Column(db.Integer, db.ForeignKey('prompt.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# 收藏关系模型（多对多）
class PromptLike(db.Model):
    __tablename__ = 'prompt_like'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    prompt_id = db.Column(db.Integer, db.ForeignKey('prompt.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (db.UniqueConstraint('user_id', 'prompt_id', name='uq_user_prompt_like'),)