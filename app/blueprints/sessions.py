# -*- coding: utf-8 -*-
"""Модуль учёта компьютерного времени (сеансов работы на АРМ)."""
from datetime import datetime, date

from flask import (Blueprint, render_template, redirect, url_for, request,
                   flash, abort)
from flask_login import login_required

from .. import db
from ..models import WorkSession, Computer, Employee
from ..security import role_required

sessions_bp = Blueprint("sessions", __name__, url_prefix="/sessions")


def _parse_dt(value):
    for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(value, fmt)
        except (ValueError, TypeError):
            continue
    return None


@sessions_bp.route("/")
@login_required
def list_sessions():
    """Журнал сеансов работы с фильтрацией по дате, АРМ и сотруднику."""
    query = WorkSession.query
    comp_id = request.args.get("computer", type=int)
    emp_id = request.args.get("employee", type=int)
    d_from = request.args.get("from")
    d_to = request.args.get("to")
    if comp_id:
        query = query.filter_by(computer_id=comp_id)
    if emp_id:
        query = query.filter_by(employee_id=emp_id)
    if d_from:
        try:
            query = query.filter(WorkSession.work_date >= datetime.strptime(d_from, "%Y-%m-%d").date())
        except ValueError:
            pass
    if d_to:
        try:
            query = query.filter(WorkSession.work_date <= datetime.strptime(d_to, "%Y-%m-%d").date())
        except ValueError:
            pass
    sessions = query.order_by(WorkSession.login_time.desc()).limit(300).all()
    total_minutes = sum(s.duration_minutes or 0 for s in sessions)
    return render_template(
        "sessions/list.html", sessions=sessions,
        total_hhmm=f"{total_minutes // 60:02d}:{total_minutes % 60:02d}",
        computers=Computer.query.order_by(Computer.hostname).all(),
        employees=Employee.query.order_by(Employee.full_name).all(),
        comp_id=comp_id, emp_id=emp_id, d_from=d_from, d_to=d_to,
    )


@sessions_bp.route("/create", methods=["GET", "POST"])
@role_required("admin", "operator")
def create():
    """Регистрация сеанса работы (вручную через экранную форму)."""
    if request.method == "POST":
        login_time = _parse_dt(request.form.get("login_time"))
        logout_time = _parse_dt(request.form.get("logout_time"))
        s = WorkSession(
            computer_id=request.form.get("computer_id", type=int),
            employee_id=request.form.get("employee_id", type=int),
            login_time=login_time,
            logout_time=logout_time,
            work_date=login_time.date() if login_time else date.today(),
            note=request.form.get("note", "").strip(),
        )
        s.compute_duration()
        db.session.add(s)
        db.session.commit()
        flash("Сеанс работы зарегистрирован.", "success")
        return redirect(url_for("sessions.list_sessions"))
    return render_template(
        "sessions/form.html", s=None,
        computers=Computer.query.order_by(Computer.hostname).all(),
        employees=Employee.query.order_by(Employee.full_name).all(),
    )


@sessions_bp.route("/<int:sid>/edit", methods=["GET", "POST"])
@role_required("admin", "operator")
def edit(sid):
    s = db.session.get(WorkSession, sid) or abort(404)
    if request.method == "POST":
        s.computer_id = request.form.get("computer_id", type=int)
        s.employee_id = request.form.get("employee_id", type=int)
        s.login_time = _parse_dt(request.form.get("login_time"))
        s.logout_time = _parse_dt(request.form.get("logout_time"))
        s.work_date = s.login_time.date() if s.login_time else date.today()
        s.note = request.form.get("note", "").strip()
        s.compute_duration()
        db.session.commit()
        flash("Сеанс работы обновлён.", "success")
        return redirect(url_for("sessions.list_sessions"))
    return render_template(
        "sessions/form.html", s=s,
        computers=Computer.query.order_by(Computer.hostname).all(),
        employees=Employee.query.order_by(Employee.full_name).all(),
    )


@sessions_bp.route("/<int:sid>/delete", methods=["POST"])
@role_required("admin", "operator")
def delete(sid):
    s = db.session.get(WorkSession, sid) or abort(404)
    db.session.delete(s)
    db.session.commit()
    flash("Сеанс работы удалён.", "info")
    return redirect(url_for("sessions.list_sessions"))
