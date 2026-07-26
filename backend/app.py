import os
from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException
from flask_cors import CORS
from config import DevelopmentConfig, ProductionConfig, TestingConfig
from extensions import db, migrate, jwt, mail
from auth import bp as auth_bp
from supply import bp as supply_bp
from catalog import bp as catalog_bp
from enterprise import bp as enterprise_bp
from admin import bp as admin_bp
from orders import bp as orders_bp
from logistics import logistics_bp
from inventory_warning import bp as inventory_warning_bp
from circulation import bp as circulation_bp
from compliance import bp as compliance_bp
from nearby import bp as nearby_bp
from home import bp as home_bp
from reminders import bp as reminders_bp
from dispatch import bp as dispatch_bp
from announcements import bp as announcements_bp
from regulator import bp as regulator_bp
from utils.response import normalize_json_body

def create_app(config_name=None):
    
    # 将 Flask 的 instance_path 指向 backend 目录下的 `instance`（即 backend/instance）
    instance_dir = os.path.join(os.path.dirname(__file__), 'instance')
    # 确保 backend/instance 目录存在
    os.makedirs(instance_dir, exist_ok=True)

    app = Flask(__name__, instance_path=instance_dir)
    
#    app = Flask(__name__)

    # 根据参数或环境变量选择配置
    if config_name:
        env = config_name
    else:
        env = os.getenv("FLASK_ENV", "development")
    
    if env == "production":
        app.config.from_object(ProductionConfig)
        print(">>> Using ProductionConfig")
    elif env == "testing":
        app.config.from_object(TestingConfig)
        print(">>> Using TestingConfig")
    else:
        app.config.from_object(DevelopmentConfig)
        print(">>> Using DevelopmentConfig")

    # 如果没有通过环境变量或配置类提供 SQLALCHEMY_DATABASE_URI，则使用 instance/data.db
    cur_db_uri = app.config.get('SQLALCHEMY_DATABASE_URI')
    if not cur_db_uri:
        db_file = os.path.join(app.instance_path, 'data.db')
        # SQLite URI: use forward slashes
        db_file_uri = 'sqlite:///' + db_file.replace('\\', '/')
        app.config['SQLALCHEMY_DATABASE_URI'] = db_file_uri
        print(f">>> SQLALCHEMY_DATABASE_URI set to {app.config['SQLALCHEMY_DATABASE_URI']}")

    # init CORS
    CORS(app, 
         origins=['http://localhost:5174', 'http://localhost:5173', 'http://127.0.0.1:5174', 'http://127.0.0.1:5173'],
         allow_headers=['Content-Type', 'Authorization'],
         methods=['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'])

    # init extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    mail.init_app(app)

    @app.after_request
    def normalize_api_response(response):
        if not response.is_json:
            return response

        body = response.get_json(silent=True)
        if body is None:
            return response

        normalized = normalize_json_body(body, response.status_code)
        response.set_data(jsonify(normalized).get_data())
        response.content_type = 'application/json'
        return response

    @app.errorhandler(HTTPException)
    def handle_http_exception(error):
        return jsonify({'success': False, 'msg': error.description, 'data': None}), error.code

    # register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(supply_bp)
    app.register_blueprint(catalog_bp)
    app.register_blueprint(enterprise_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(inventory_warning_bp)
    app.register_blueprint(circulation_bp)
    app.register_blueprint(compliance_bp)
    app.register_blueprint(nearby_bp)
    app.register_blueprint(home_bp)
    app.register_blueprint(reminders_bp)
    app.register_blueprint(dispatch_bp)
    app.register_blueprint(announcements_bp)
    app.register_blueprint(regulator_bp)
    
    app.register_blueprint(logistics_bp)

    @app.route('/')
    def index():
        return {'msg': 'Flask auth backend is running'}

    return app

app = create_app()

if __name__ == '__main__':
    app.run()
