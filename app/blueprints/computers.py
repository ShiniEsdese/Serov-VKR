# -*- coding: utf-8 -*-
"""Модуль учёта автоматизированных рабочих мест (АРМ) ЛВС."""
from datetime import datetime

from flask import (Blueprint, render_template, redirect, url_for, request,
                   flash, abort)
from flask_login import login_required

from .. import db
from ..models import Computer, Department, Employee
from ..security import role_required

computers_bp = Blueprint("computers", __name__, url_prefix="/computers")


def _parse_date(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date() if value else None
    except ValueError:
        return None


@computers_bp.route("/")
@login_required
def list_computers():
    """Список АРМ с фильтрацией по подразделению и статусу."""
    query = Computer.query
    dep_id = request.args.get("department", type=int)
    status = request.args.get("status")
    search = request.args.get("q", "").strip()
    if dep_id:
        query = query.filter_by(department_id=dep_id)
    if status:
        query = query.filter_by(status=status)
    if search:
        like = f"%{search}%"
        query = query.filter(db.or_(Computer.hostname.ilike(like),
                                    Computer.inventory_number.ilike(like),
                                    Computer.ip_address.ilike(like)))
    computers = query.order_by(Computer.hostname).all()
    departments = Department.query.order_by(Department.name).all()
    return render_template("computers/list.html", computers=computers,
                           departments=departments, dep_id=dep_id,
                           status=status, search=search,
                           status_titles=Computer.STATUS_TITLES)


@computers_bp.route("/<int:cid>")
@login_required
def detail(cid):
    """Карточка АРМ: характеристики, установленное ПО, сеансы работы."""
    computer = db.session.get(Computer, cid) or abort(404)
    sessions = sorted(computer.sessions, key=lambda s: s.login_time, reverse=True)[:20]
    return render_template("computers/detail.html", c=computer, sessions=sessions)


@computers_bp.route("/create", methods=["GET", "POST"])
@role_required("admin", "operator")
def create():
    """Регистрация нового АРМ в реестре."""
    if request.method == "POST":
        c = Computer(
            inventory_number=request.form["inventory_number"].strip(),
            hostname=request.form["hostname"].strip(),
            ip_address=request.form.get("ip_address", "").strip(),
            mac_address=request.form.get("mac_address", "").strip(),
            cpu=request.form.get("cpu", "").strip(),
            ram_gb=request.form.get("ram_gb", type=int),
            disk_gb=request.form.get("disk_gb", type=int),
            os_name=request.form.get("os_name", "").strip(),
            status=request.form.get("status", "active"),
            commissioned_at=_parse_date(request.form.get("commissioned_at")),
            department_id=request.form.get("department_id", type=int),
            responsible_id=request.form.get("responsible_id", type=int),
        )
        db.session.add(c)
        db.session.commit()
        flash("АРМ зарегистрировано в реестре.", "success")
        return redirect(url_for("computers.detail", cid=c.id))
    return render_template("computers/form.html", c=None,
                           departments=Department.query.order_by(Department.name).all(),
                           employees=Employee.query.order_by(Employee.full_name).all(),
                           status_titles=Computer.STATUS_TITLES)


@computers_bp.route("/<int:cid>/edit", methods=["GET", "POST"])
@role_required("admin", "operator")
def edit(cid):
    """Редактирование сведений об АРМ."""
    c = db.session.get(Computer, cid) or abort(404)
    if request.method == "POST":
        c.inventory_number = request.form["inventory_number"].strip()
        c.hostname = request.form["hostname"].strip()
        c.ip_address = request.form.get("ip_address", "").strip()
        c.mac_address = request.form.get("mac_address", "").strip()
        c.cpu = request.form.get("cpu", "").strip()
        c.ram_gb = request.form.get("ram_gb", type=int)
        c.disk_gb = request.form.get("disk_gb", type=int)
        c.os_name = request.form.get("os_name", "").strip()
        c.status = request.form.get("status", "active")
        c.commissioned_at = _parse_date(request.form.get("commissioned_at"))
        c.department_id = request.form.get("department_id", type=int)
        c.responsible_id = request.form.get("responsible_id", type=int)
        db.session.commit()
        flash("Сведения об АРМ обновлены.", "success")
        return redirect(url_for("computers.detail", cid=c.id))
    return render_template("computers/form.html", c=c,
                           departments=Department.query.order_by(Department.name).all(),
                           employees=Employee.query.order_by(Employee.full_name).all(),
                           status_titles=Computer.STATUS_TITLES)


@computers_bp.route("/<int:cid>/delete", methods=["POST"])
@role_required("admin")
def delete(cid):
    """Удаление АРМ из реестра (только администратор)."""
    c = db.session.get(Computer, cid) or abort(404)
    db.session.delete(c)
    db.session.commit()
    flash("АРМ удалено из реестра.", "info")
    return redirect(url_for("computers.list_computers"))
