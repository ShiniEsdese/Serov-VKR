# -*- coding: utf-8 -*-
"""Точка входа web-приложения АИС «Учёт компьютерного времени и ПО ЛВС».

Запуск:
    python run.py

При первом запуске автоматически создаётся структура базы данных SQLite
(uchet.db) и загружается демонстрационный набор данных. После старта
приложение доступно по адресу http://127.0.0.1:5000

Учётные записи по умолчанию:
    администратор  — логин admin / пароль admin
    оператор учёта — логин operator / пароль operator
"""
from app import create_app, db
from app.seed import seed_database

app = create_app()


@app.cli.command("init-db")
def init_db_command():
    """Создать таблицы и загрузить демонстрационные данные."""
    db.create_all()
    if seed_database():
        print("База данных создана и наполнена демонстрационными данными.")
    else:
        print("База данных уже содержит данные.")


def bootstrap():
    """Подготовить базу данных перед первым запуском."""
    with app.app_context():
        db.create_all()
        if seed_database():
            print(">> Создан демонстрационный набор данных "
                  "(admin/admin, operator/operator).")


if __name__ == "__main__":
    bootstrap()
    app.run(host="127.0.0.1", port=5000, debug=True)
