# -*- coding: utf-8 -*-
"""Главный модуль: информационная панель (дашборд) с показателями учёта."""
from datetime import date, timedelta

from flask import Blueprint, render_template, current_app
from flask_login import login_required
from sqlalchemy import func

from .. import db
from ..models import (Computer, Employee, Software, License, Installation,
                      WorkSession)

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
@login_required
def dashboard():
    """Сводная панель ключевых показателей системы учёта."""
    warn_days = current_app.config["LICENSE_WARN_DAYS"]
    today = date.today()
    month_start = today.replace(day=1)

    # Ключевые показатели (KPI).
    total_computers = Computer.query.count()
    active_computers = Computer.query.filter_by(status="active").count()
    total_employees = Employee.query.count()
    total_software = Software.query.count()
    total_installations = Installation.query.count()

    # Лицензии: всего, истекающие в ближайшие N дней, просроченные.
    licenses = License.query.filter(License.expires_at.isnot(None)).all()
    expiring = [l for l in licenses
                if l.days_left is not None and 0 <= l.days_left <= warn_days]
    expired = [l for l in licenses if l.is_expired]

    # Установки без лицензии (нелицензионное проприетарное ПО).
    unlicensed = [i for i in Installation.query.all()
                  if i.legal_status == "unlicensed"]

    # Суммарное компьютерное время за текущий месяц (часы).
    month_minutes = (db.session.query(func.coalesce(func.sum(
        WorkSession.duration_minutes), 0))
        .filter(WorkSession.work_date >= month_start).scalar())
    month_hours = round((month_minutes or 0) / 60, 1)

    # Данные для диаграммы «компьютерное время по дням за 14 суток».
    chart_days, chart_hours = [], []
    for i in range(13, -1, -1):
        d = today - timedelta(days=i)
        minutes = (db.session.query(func.coalesce(func.sum(
            WorkSession.duration_minutes), 0))
            .filter(WorkSession.work_date == d).scalar()) or 0
        chart_days.append(d.strftime("%d.%m"))
        chart_hours.append(round(minutes / 60, 1))

    # Данные для круговой диаграммы «структура ПО по категориям».
    cat_rows = (db.session.query(Software.category, func.count(Software.id))
                .group_by(Software.category).all())
    cat_labels = [Software.CATEGORY_TITLES.get(c, c) for c, _ in cat_rows]
    cat_values = [n for _, n in cat_rows]

    # Структура лицензионной чистоты установок.
    legal_counter = {"licensed": 0, "free": 0, "unlicensed": 0, "expired": 0}
    for inst in Installation.query.all():
        legal_counter[inst.legal_status] = legal_counter.get(inst.legal_status, 0) + 1

    return render_template(
        "main/dashboard.html",
        total_computers=total_computers, active_computers=active_computers,
        total_employees=total_employees, total_software=total_software,
        total_installations=total_installations,
        expiring=expiring, expired=expired, unlicensed=unlicensed,
        month_hours=month_hours, warn_days=warn_days,
        chart_days=chart_days, chart_hours=chart_hours,
        cat_labels=cat_labels, cat_values=cat_values,
        legal_counter=legal_counter,
    )
