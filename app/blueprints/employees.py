# -*- coding: utf-8 -*-
"""Модуль учёта сотрудников и структурных подразделений."""
from flask import (Blueprint, render_template, redirect, url_for, request,
                   flash, abort)
from flask_login import login_required

from .. import db
from ..models import Employee, Department
from ..security import role_required

employees_bp = Blueprint("employees", __name__, url_prefix="/employees")


# --- Сотрудники -----------------------------------------------------------
@employees_bp.route("/")
@login_required
def list_employees():
    """Список сотрудников учреждения."""
    dep_id = request.args.get("department", type=int)
    query = Employee.query
    if dep_id:
        query = query.filter_by(department_id=dep_id)
    employees = query.order_by(Employee.full_name).all()
    departments = Department.query.order_by(Department.name).all()
    return render_template("employees/list.html", employees=employees,
                           departments=departments, dep_id=dep_id)


@employees_bp.route("/create", methods=["GET", "POST"])
@role_required("admin", "operator")
def create():
    if request.method == "POST":
        e = Employee(
            full_name=request.form["full_name"].strip(),
            position=request.form.get("position", "").strip(),
            personnel_number=request.form.get("personnel_number", "").strip(),
            email=request.form.get("email", "").strip(),
            department_id=request.form.get("department_id", type=int),
        )
        db.session.add(e)
        db.session.commit()
        flash("Сотрудник добавлен.", "success")
        return redirect(url_for("employees.list_employees"))
    return render_template("employees/form.html", e=None,
                           departments=Department.query.order_by(Department.name).all())


@employees_bp.route("/<int:eid>/edit", methods=["GET", "POST"])
@role_required("admin", "operator")
def edit(eid):
    e = db.session.get(Employee, eid) or abort(404)
    if request.method == "POST":
        e.full_name = request.form["full_name"].strip()
        e.position = request.form.get("position", "").strip()
        e.personnel_number = request.form.get("personnel_number", "").strip()
        e.email = request.form.get("email", "").strip()
        e.department_id = request.form.get("department_id", type=int)
        db.session.commit()
        flash("Сведения о сотруднике обновлены.", "success")
        return redirect(url_for("employees.list_employees"))
    return render_template("employees/form.html", e=e,
                           departments=Department.query.order_by(Department.name).all())


@employees_bp.route("/<int:eid>/delete", methods=["POST"])
@role_required("admin")
def delete(eid):
    e = db.session.get(Employee, eid) or abort(404)
    db.session.delete(e)
    db.session.commit()
    flash("Сотрудник удалён.", "info")
    return redirect(url_for("employees.list_employees"))


# --- Подразделения --------------------------------------------------------
@employees_bp.route("/departments")
@login_required
def list_departments():
    """Список структурных подразделений."""
    departments = Department.query.order_by(Department.name).all()
    return render_template("employees/departments.html", departments=departments)


@employees_bp.route("/departments/create", methods=["GET", "POST"])
@role_required("admin", "operator")
def create_department():
    if request.method == "POST":
        d = Department(
            name=request.form["name"].strip(),
            head=request.form.get("head", "").strip(),
            location=request.form.get("location", "").strip(),
        )
        db.session.add(d)
        db.session.commit()
        flash("Подразделение добавлено.", "success")
        return redirect(url_for("employees.list_departments"))
    return render_template("employees/department_form.html", d=None)


@employees_bp.route("/departments/<int:did>/edit", methods=["GET", "POST"])
@role_required("admin", "operator")
def edit_department(did):
    d = db.session.get(Department, did) or abort(404)
    if request.method == "POST":
        d.name = request.form["name"].strip()
        d.head = request.form.get("head", "").strip()
        d.location = request.form.get("location", "").strip()
        db.session.commit()
        flash("Сведения о подразделении обновлены.", "success")
        return redirect(url_for("employees.list_departments"))
    return render_template("employees/department_form.html", d=d)
