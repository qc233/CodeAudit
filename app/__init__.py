from flask import Flask
from config import Config
from app.extensions import db, jwt, migrate
from app.models.model import LLMModel

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # 初始化扩展
    db.init_app(app)
    jwt.init_app(app)
    migrate.init_app(app, db)

    # 注册蓝图
    from app.auth.routes import auth_bp
    from app.api.routes import api_bp
    from app.audit.routes import audit_bp
    from app.prompt.routes import prompt_bp

    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(api_bp, url_prefix='/api')
    app.register_blueprint(audit_bp, url_prefix='/audit')
    app.register_blueprint(prompt_bp, url_prefix='/prompt')

    return app
