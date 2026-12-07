# -*- coding: utf-8 -*-
"""Конфигурация приложения АИС «Учёт КВ и ПО»."""
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Базовая конфигурация web-приложения."""

    # Секретный ключ для подписи сессий и защиты форм от CSRF.
    SECRET_KEY = os.environ.get("SECRET_KEY", "lsp-odintsovo-uchet-2025-secret-key")

    # Параметры подключения к СУБД (SQLite, файл uchet.db в каталоге проекта).
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "sqlite:///" + os.path.join(BASE_DIR, "uchet.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Порог «скорого истечения» лицензии (в днях) для уведомлений на дашборде.
    LICENSE_WARN_DAYS = 30

    # Параметры пагинации списков.
    PER_PAGE = 25
