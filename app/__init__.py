# -*- coding: utf-8 -*-
"""Фабрика web-приложения АИС «Учёт компьютерного времени и программных средств».

Реализована по шаблону «фабрика приложения» (application factory). Точкой
входа служит функция create_app(), которая инициализирует расширения,
регистрирует функциональные модули (blueprints) и при необходимости создаёт
структуру базы данных.
"""
from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

from config import Config

# Расширения создаются вне фабрики и инициализируются внутри неё.
db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Для доступа к системе выполните вход."
login_manager.login_message_category = "warning"


def create_app(config_class=Config):
    """Создать и сконфигурировать экземпляр Flask-приложения."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Инициализация расширений.
    db.init_app(app)
    login_manager.init_app(app)

    # Импорт моделей (после инициализации db) для регистрации в метаданных.
    from . import models  # noqa: F401

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(models.User, int(user_id))

    # Регистрация функциональных модулей (blueprints).
    from .blueprints.auth import auth_bp
    from .blueprints.main import main_bp
    from .blueprints.computers import computers_bp
    from .blueprints.employees import employees_bp
    from .blueprints.software import software_bp
    from .blueprints.sessions import sessions_bp
    from .blueprints.reports import reports_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(computers_bp)
    app.register_blueprint(employees_bp)
    app.register_blueprint(software_bp)
    app.register_blueprint(sessions_bp)
    app.register_blueprint(reports_bp)

    # Обработчики ошибок.
    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    # Доступ к вспомогательным значениям из всех шаблонов.
    @app.context_processor
    def inject_globals():
        from datetime import date
        return {"current_year": date.today().year}

    return app
