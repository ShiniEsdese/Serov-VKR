# -*- coding: utf-8 -*-
"""Модуль формирования аналитических отчётов и их выгрузки."""
import csv
import io
from datetime import datetime, date

from flask import (Blueprint, render_template, request, Response)
from flask_login import login_required
from sqlalchemy import func

from .. import db
from ..models import (WorkSession, Computer, Employee, Department, Software,
                      License, Installation)

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


def _period():
    """Определить период отчёта из параметров запроса."""
    d_from = request.args.get("from")
    d_to = request.args.get("to")
    today = date.today()
    try:
        date_from = datetime.strptime(d_from, "%Y-%m-%d").date() if d_from else today.replace(day=1)
    except ValueError:
        date_from = today.replace(day=1)
    try:
        date_to = datetime.strptime(d_to, "%Y-%m-%d").date() if d_to else today
    except ValueError:
        date_to = today
    return date_from, date_to


@reports_bp.route("/time")
@login_required
def time_report():
    """Отчёт по компьютерному времени в разрезе сотрудников и подразделений."""
    date_from, date_to = _period()
    group_by = request.args.get("group", "employee")

    base = (db.session.query(WorkSession)
            .filter(WorkSession.work_date >= date_from,
                    WorkSession.work_date <= date_to))

    rows = []
    if group_by == "department":
        q = (db.session.query(
                Department.name,
                func.count(WorkSession.id),
                func.coalesce(func.sum(WorkSession.duration_minutes), 0))
             .select_from(WorkSession)
             .join(Employee, WorkSession.employee_id == Employee.id)
             .join(Department, Employee.department_id == Department.id)
             .filter(WorkSession.work_date >= date_from,
                     WorkSession.work_date <= date_to)
             .group_by(Department.name)
             .order_by(func.sum(WorkSession.duration_minutes).desc()))
        rows = [(name, cnt, mins) for name, cnt, mins in q.all()]
    elif group_by == "computer":
        q = (db.session.query(
                Computer.hostname,
                func.count(WorkSession.id),
                func.coalesce(func.sum(WorkSession.duration_minutes), 0))
             .select_from(WorkSession)
             .join(Computer, WorkSession.computer_id == Computer.id)
             .filter(WorkSession.work_date >= date_from,
                     WorkSession.work_date <= date_to)
             .group_by(Computer.hostname)
             .order_by(func.sum(WorkSession.duration_minutes).desc()))
        rows = [(name, cnt, mins) for name, cnt, mins in q.all()]
    else:  # по сотрудникам
        q = (db.session.query(
                Employee.full_name,
                func.count(WorkSession.id),
                func.coalesce(func.sum(WorkSession.duration_minutes), 0))
             .select_from(WorkSession)
             .join(Employee, WorkSession.employee_id == Employee.id)
             .filter(WorkSession.work_date >= date_from,
                     WorkSession.work_date <= date_to)
             .group_by(Employee.full_name)
             .order_by(func.sum(WorkSession.duration_minutes).desc()))
        rows = [(name, cnt, mins) for name, cnt, mins in q.all()]

    total_minutes = base.with_entities(
        func.coalesce(func.sum(WorkSession.duration_minutes), 0)).scalar() or 0

    if request.args.get("export") == "csv":
        return _csv_response(
            ["Объект учёта", "Сеансов", "Время, ч:мм", "Время, мин"],
            [(n, c, f"{m // 60}:{m % 60:02d}", m) for n, c, m in rows],
            "time_report")

    return render_template("reports/time.html", rows=rows, group_by=group_by,
                           date_from=date_from, date_to=date_to,
                           total_minutes=total_minutes)


@reports_bp.route("/software")
@login_required
def software_report():
    """Отчёт по установленному ПО и лицензионной чистоте."""
    installations = Installation.query.all()
    # Сводка по статусам лицензионной чистоты.
    summary = {"licensed": 0, "free": 0, "unlicensed": 0, "expired": 0}
    for inst in installations:
        summary[inst.legal_status] += 1

    # Перечень нарушений (нелицензионное и просроченное проприетарное ПО).
    violations = [i for i in installations
                  if i.legal_status in ("unlicensed", "expired")]

    # Инвентаризация: количество установок по каждому продукту.
    inv = (db.session.query(Software, func.count(Installation.id))
           .outerjoin(Installation)
           .group_by(Software.id)
           .order_by(func.count(Installation.id).desc()).all())

    if request.args.get("export") == "csv":
        return _csv_response(
            ["Программный продукт", "Издатель", "Категория", "Тип лицензии", "Установок"],
            [(s.full_name, s.vendor, s.category_title, s.license_type_title, n)
             for s, n in inv],
            "software_report")

    return render_template("reports/software.html", summary=summary,
                           violations=violations, inventory=inv,
                           total=len(installations))


@reports_bp.route("/licenses")
@login_required
def license_report():
    """Отчёт по лицензиям: сроки действия и стоимость лицензионного фонда."""
    licenses = License.query.join(Software).order_by(License.expires_at).all()
    total_cost = sum(l.cost or 0 for l in licenses)
    expiring = [l for l in licenses
                if l.days_left is not None and 0 <= l.days_left <= 30]
    expired = [l for l in licenses if l.is_expired]

    if request.args.get("export") == "csv":
        return _csv_response(
            ["ПО", "Ключ/№", "Договор", "Приобретена", "Действует до", "Мест", "Стоимость, руб."],
            [(l.software.full_name, l.license_key, l.document,
              l.acquired_at, l.expires_at or "бессрочная", l.seats, l.cost)
             for l in licenses],
            "license_report")

    return render_template("reports/licenses.html", licenses=licenses,
                           total_cost=total_cost, expiring=expiring,
                           expired=expired)


def _csv_response(header, rows, filename):
    """Сформировать HTTP-ответ с выгрузкой в формате CSV (UTF-8 BOM для Excel)."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";")
    writer.writerow(header)
    writer.writerows(rows)
    data = "﻿" + buffer.getvalue()
    return Response(
        data, mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}.csv"})
